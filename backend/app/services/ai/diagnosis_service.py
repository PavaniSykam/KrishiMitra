
from app.services.ai.vision_service import analyze_crop_image


def diagnose_crop(image_path: str):
    """
    Analyze a crop image and return the AI observations.
    """

    analysis = analyze_crop_image(image_path)

    return {
        "status": "success",
        "module": "Crop Image Disease Identification",
        "analysis": analysis,
        "note": "AI-generated preliminary assessment. Expert confirmation is required."
    }
