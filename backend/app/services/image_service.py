import io
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings

ALLOWED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}


async def save_uploaded_image(file: UploadFile) -> str:
    """Validate uploaded file bytes as a safe raster image and write with a generated UUID filename."""
    settings = get_settings()
    max_bytes = settings.max_upload_bytes

    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    try:
        with Image.open(io.BytesIO(data)) as img:
            img_format = (img.format or "").upper()
            if img_format not in ALLOWED_FORMATS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only JPEG, PNG, and WebP images are allowed.",
                )
            img.verify()

        # Re-open and re-save safely to strip embedded EXIF/metadata and normalize encoding
        with Image.open(io.BytesIO(data)) as clean_img:
            clean_img.thumbnail((1600, 1600))
            ext = ALLOWED_FORMATS[img_format]
            filename = f"{uuid.uuid4().hex}{ext}"
            target_path: Path = settings.upload_path / filename

            if img_format == "JPEG" and clean_img.mode not in ("RGB", "L"):
                clean_img = clean_img.convert("RGB")
            clean_img.save(target_path, format=img_format)
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file.",
        )

    return f"/uploads/{filename}"
