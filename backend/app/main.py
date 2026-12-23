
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
