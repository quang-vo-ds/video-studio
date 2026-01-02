"""File management router for video uploads and retrieval."""

import uuid
import aiofiles
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ...config import settings
from ...storage import MinioStorage

router = APIRouter(prefix="/files", tags=["files"])

# Allowed video extensions
ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


class UploadResponse(BaseModel):
    video_id: str
    video_path: str
    output_dir: str
    message: str


@lru_cache
def _get_storage() -> MinioStorage:
    return MinioStorage()


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    user_id: str = Form(...),
    storage: MinioStorage = Depends(_get_storage),
):
    """Upload a video file to MinIO storage."""
    # Validate file extension
    file_ext = Path(file.filename or "").suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # Generate video ID and paths
    video_id = uuid.uuid4().hex
    object_name = f"uploads/{user_id}/{video_id}{file_ext}"

    # Local paths for processing
    local_upload_dir = Path(settings.UPLOAD_DIR) / user_id
    local_upload_dir.mkdir(parents=True, exist_ok=True)
    local_video_path = local_upload_dir / f"{video_id}{file_ext}"
    local_output_dir = Path(settings.OUTPUT_DIR) / user_id / video_id

    # Save the uploaded file locally first
    try:
        async with aiofiles.open(local_video_path, "wb") as out_file:
            while content := await file.read(1024 * 1024):  # Read 1MB chunks
                await out_file.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Upload to MinIO
    try:
        content_type = file.content_type or "video/mp4"
        storage.upload_file(
            file_path=local_video_path,
            object_name=object_name,
            content_type=content_type,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload to storage: {str(e)}")

    return UploadResponse(
        video_id=video_id,
        video_path=str(local_video_path),  # Local path for processing
        output_dir=str(local_output_dir),  # Local path for processing
        message="Video uploaded successfully",
    )


@router.get("/video/{user_id}/{video_id}")
async def stream_video(
    user_id: str,
    video_id: str,
    storage: MinioStorage = Depends(_get_storage),
):
    """Stream a video file from MinIO storage with proper Content-Length for HTML5 video."""
    # Try to find video in MinIO with different extensions
    object_name = None
    for ext in ALLOWED_EXTENSIONS:
        candidate = f"uploads/{user_id}/{video_id}{ext}"
        if storage.object_exists(candidate):
            object_name = candidate
            break

    if not object_name:
        raise HTTPException(status_code=404, detail="Video not found")

    # Download and stream from MinIO with Content-Length header
    try:
        data = storage.download_bytes(object_name)
        return StreamingResponse(
            iter([data]),
            media_type="video/mp4",
            headers={
                "Content-Disposition": f"inline; filename={video_id}.mp4",
                "Content-Length": str(len(data)),
                "Accept-Ranges": "bytes",
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stream video: {str(e)}")


@router.get("/keyframe/{object_path:path}")
async def get_keyframe(
    object_path: str,
    storage: MinioStorage = Depends(_get_storage),
):
    """Get a keyframe image from MinIO storage."""
    if not storage.object_exists(object_path):
        raise HTTPException(status_code=404, detail="Keyframe not found")

    try:
        data = storage.download_bytes(object_path)
        # Determine content type based on extension
        ext = Path(object_path).suffix.lower()
        content_types = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
        }
        content_type = content_types.get(ext, "image/jpeg")
        
        return StreamingResponse(
            iter([data]),
            media_type=content_type,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get keyframe: {str(e)}")

