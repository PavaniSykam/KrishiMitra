import logging
from typing import Optional

import certifi
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings

logger = logging.getLogger(__name__)

_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongo() -> None:
    """Initialize the async MongoDB connection without blocking startup on failure."""
    global _client, _database

    uri = settings.MONGODB_URI.strip()
    if not uri:
        logger.warning(
            "MONGODB_URI is not configured; continuing startup without MongoDB."
        )
        _client = None
        _database = None
        return

    client: Optional[AsyncIOMotorClient] = None
    try:
        client = AsyncIOMotorClient(
            uri,
            tlsCAFile=certifi.where(),
            serverSelectionTimeoutMS=8000,
        )
        await client.admin.command("ping")
        _client = client
        _database = client[settings.MONGODB_DB_NAME]
        logger.info("Connected to MongoDB database '%s'.", settings.MONGODB_DB_NAME)
        try:
            await _database["users"].create_index("identifier", unique=True)
            logger.info("Ensured unique index on users.identifier.")
        except Exception as index_exc:
            logger.warning(
                "Could not create unique index on users.identifier: %s",
                index_exc,
            )
    except Exception as exc:
        logger.warning(
            "Failed to connect to MongoDB; continuing startup without MongoDB. Error: %s",
            exc,
        )
        if client is not None:
            client.close()
        _client = None
        _database = None


async def close_mongo_connection() -> None:
    """Close the active MongoDB client connection if one exists."""
    global _client, _database

    if _client is not None:
        _client.close()
        logger.info("Closed MongoDB connection.")
    _client = None
    _database = None


def get_database() -> Optional[AsyncIOMotorDatabase]:
    """Return the active MongoDB database instance, or None if unavailable."""
    return _database