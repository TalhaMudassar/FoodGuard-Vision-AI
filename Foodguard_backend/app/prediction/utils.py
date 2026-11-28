import io
import os
import base64
from PIL import Image
from fastapi import HTTPException, status, UploadFile

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # Strict 10 MB upload ceiling
TARGET_MAX_DIMENSION = 512  # Aggressively limits Base64 string length to cut text tokens


async def read_and_validate_image_upload(file: UploadFile, max_size_bytes: int = MAX_FILE_SIZE) -> tuple[bytes, str]:
    """
    Safely reads and validates uploaded image in chunks without loading oversized files into RAM.
    1. Checks Content-Length header when available.
    2. Streams file in 64 KB chunks, enforcing strict 10 MB limit.
    3. Validates actual image binary content and structure (PIL.Image.verify).
    4. Downscales and converts to optimized JPEG base64 payload.
    Returns (raw_bytes, base64_image_url).
    """
    # 1. Preliminary check on Content-Length / size attribute if provided by client/server
    if file.size is not None and file.size > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Image file exceeds 10 MB maximum upload limit."
        )

    # 2. Chunked streaming read enforcing max_size_bytes
    chunks: list[bytes] = []
    total_bytes = 0
    chunk_size = 64 * 1024  # 64 KB chunks

    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > max_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Image file exceeds 10 MB maximum upload limit."
            )
        chunks.append(chunk)

    raw_bytes = b"".join(chunks)
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    # 3. Content and format validation via Image inspection (not just extension/content-type)
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
            format_name = (img.format or "").upper()
            if format_name not in ("JPEG", "PNG", "WEBP"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported image format: {format_name}. Only JPEG, PNG, and WebP are allowed."
                )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted or invalid image file. Header bytes do not match a valid image."
        )

    # 4. Generate optimized JPEG base64 payload
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            
            # Downscale strictly to 512x512
            img.thumbnail((TARGET_MAX_DIMENSION, TARGET_MAX_DIMENSION), Image.Resampling.LANCZOS)
            
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=75, optimize=True)
            encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
            return raw_bytes, f"data:image/jpeg;base64,{encoded}"
            
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Failed to compress image. Please upload a valid photo.",
        )


async def process_image_to_base64(file: UploadFile) -> str:
    """Backward-compatible wrapper enforcing secure chunked reading and validation."""
    _, base64_url = await read_and_validate_image_upload(file)
    return base64_url