
import os
import base64
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from PIL import Image

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")

if not API_KEY:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(api_key=API_KEY)

VISION_MODEL = "qwen/qwen3.8-27b"


def analyze_crop_image(image_path: str):

    image_path = Path(image_path)

    # Check image existence
    if not image_path.exists():
        raise FileNotFoundError("Image file not found")

    # Check supported image format
    allowed_formats = [".jpg", ".jpeg", ".png", ".webp"]

    if image_path.suffix.lower() not in allowed_formats:
        raise ValueError("Unsupported image format")

    # Check image size (maximum 20 MB)
    if image_path.stat().st_size > 20 * 1024 * 1024:
        raise ValueError("Image size must be below 20 MB")

    # Validate image readability
    try:
        with Image.open(image_path) as image:
            image.verify()
    except Exception:
        raise ValueError("Invalid or corrupted image")

    # Encode image into Base64
    with open(image_path, "rb") as file:
        encoded_image = base64.b64encode(file.read()).decode("utf-8")

    extension = image_path.suffix.lower()

    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp"
    }

    mime_type = mime_types[extension]

    image_url = f"data:{mime_type};base64,{encoded_image}"

    prompt = """
    You are an agricultural crop image analysis assistant.

    Examine the uploaded crop leaf image.

    Provide the following information:

    1. Visible crop or plant identification.
    2. Visible leaf symptoms.
    3. Possible disease or condition.
    4. Other possible causes.
    5. Confidence level: Low, Medium or High.
    6. Additional information needed for confirmation.

    Important rules:
    - Do not claim a disease is confirmed from an image alone.
    - If the image is unclear, mention that.
    - Do not invent symptoms that are not visible.
    - Give cautious, understandable observations.
    - Recommend expert confirmation before treatment.
    """

    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url
                        }
                    }
                ]
            }
        ],
        max_completion_tokens=1024
    )

    return response.choices[0].message.content
