from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.mongodb import close_mongo_connection, connect_to_mongo
from app.routers import auth, chat, report, transcribe, upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(upload.router)
app.include_router(chat.router)
app.include_router(transcribe.router)
app.include_router(report.router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "env": settings.APP_ENV,
    }

import os
import tempfile

from fastapi import FastAPI, UploadFile, File, HTTPException

from app.services.ai.diagnosis_service import diagnose_crop

app = FastAPI(
    title="KrishiMitra AI API",
    description="Crop disease identification and agricultural AI services",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to KrishiMitra AI Backend",
        "status": "Running"
    }


@app.post("/api/diagnose")
async def diagnose(image: UploadFile = File(...)):

    allowed_types = ["image/jpeg", "image/png", "image/webp"]

    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WEBP images are allowed"
        )

    content = await image.read()

    if not content:
        raise HTTPException(status_code=400, detail="Empty image")

    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image exceeds 20 MB")

    suffix = os.path.splitext(image.filename or "")[1].lower()

    if suffix not in [".jpg", ".jpeg", ".png", ".webp"]:
        raise HTTPException(status_code=400, detail="Invalid image extension")

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name

        result = diagnose_crop(temp_path)
        return result

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Image analysis failed. Check server logs."
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
