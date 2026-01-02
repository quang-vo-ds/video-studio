"""Tools for the insights agent."""

import base64
import logging
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from ...pipeline import VideoRetrievalPipeline
from ...pipeline.retrieval import RetrievalResult
from ...storage import MinioStorage

logger = logging.getLogger(__name__)


def format_retrieval_results_multimodal(
    results: list[RetrievalResult],
    storage: MinioStorage | None = None,
    max_images_per_chunk: int = 1,
) -> list[dict[str, Any]]:
  """Format retrieval results into multimodal content blocks (text + images).

  Returns a list of content blocks that can be used directly with Gemini:
  - {"type": "text", "text": "..."} for text content
  - {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,..."}} for images
  """
  if not results:
    return [{"type": "text", "text": "No relevant video chunks found."}]

  content_blocks: list[dict[str, Any]] = []

  for i, r in enumerate(results, 1):
    chunk = r.chunk_info

    # Build text description for this chunk
    text_parts = [f"[{i}] Chunk: {chunk.chunk_id} (score: {r.score:.3f})"]
    text_parts.append(f"    Time: {chunk.start_time} - {chunk.end_time}")

    # Add transcripts
    if chunk.transcripts:
      texts = [t.text for t in chunk.transcripts if t.text]
      if texts:
        text_parts.append(f"    Transcript: {' '.join(texts)}")

    # Add frame insights (objects detected from keyframes)
    if chunk.keyframes:
      all_objects = []
      for frame in chunk.keyframes:
        for obj in frame.objects:
          label = obj.label
          if obj.text:
            label += f" ({obj.text})"
          all_objects.append(label)
      if all_objects:
        text_parts.append(f"    Objects: {', '.join(set(all_objects))}")

    # Add text block
    content_blocks.append({"type": "text", "text": "\n".join(text_parts)})

    # Add keyframe images if storage is available
    if storage and chunk.keyframes:
      images_added = 0
      for frame in chunk.keyframes[:max_images_per_chunk]:
        try:
          # Download image from MinIO
          image_bytes = storage.download_bytes(frame.path)
          image_base64 = base64.b64encode(image_bytes).decode("utf-8")

          # Add image block in LangChain multimodal format
          content_blocks.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"},
          })
          images_added += 1
        except Exception as e:
          logger.warning(f"Failed to fetch keyframe {frame.path}: {e}")

      if images_added > 0:
        content_blocks.append({
          "type": "text",
          "text": f"    [Above: {images_added} keyframe(s) from chunk {i}]"
        })

  return content_blocks


def format_retrieval_results(results: list[RetrievalResult]) -> str:
  """Format retrieval results into a readable string (text-only fallback)."""
  if not results:
    return "No relevant video chunks found."

  formatted = []
  for i, r in enumerate(results, 1):
    chunk = r.chunk_info
    parts = [f"[{i}] Chunk: {chunk.chunk_id} (score: {r.score:.3f})"]
    parts.append(f"    Time: {chunk.start_time} - {chunk.end_time}")

    # Add transcripts
    if chunk.transcripts:
      texts = [t.text for t in chunk.transcripts if t.text]
      if texts:
        parts.append(f"    Transcript: {' '.join(texts)}")

    # Add frame insights (objects detected from keyframes)
    if chunk.keyframes:
      all_objects = []
      for frame in chunk.keyframes:
        for obj in frame.objects:
          label = obj.label
          if obj.text:
            label += f" ({obj.text})"
          all_objects.append(label)
      if all_objects:
        parts.append(f"    Objects: {', '.join(set(all_objects))}")

    formatted.append("\n".join(parts))

  return "\n\n".join(formatted)


class RetrieveVideoChunksInput(BaseModel):
  """Input schema for retrieve_video_chunks tool."""

  query: str = Field(description="The search query to find relevant video content")
  limit: int = Field(default=5, description="Maximum number of results to return")
  score_threshold: float = Field(default=0.1, description="Minimum similarity score")


def create_retrieval_tool(
    pipeline: VideoRetrievalPipeline,
    user_id: str,
    video_ids: list[str] | None = None,
    storage: MinioStorage | None = None,
) -> StructuredTool:
  """Create a retrieval tool bound to a specific pipeline with filters.

  Args:
      pipeline: The retrieval pipeline to use.
      user_id: User ID to filter results.
      video_ids: Optional list of video IDs to filter.
      storage: MinIO storage for fetching keyframe images. If provided,
               the tool returns multimodal content (text + images).
  """

  async def retrieve_video_chunks(
      query: str,
      limit: int = 5,
      score_threshold: float = 0.1,
  ) -> list[dict[str, Any]] | str:
    """Search for relevant video chunks based on a text query.

    Returns multimodal content including text descriptions and keyframe images
    when storage is available.
    """
    filters = {"user_id": user_id}
    if video_ids:
      filters["video_id"] = video_ids

    results = await pipeline.retrieve_text(
        text=query,
        limit=limit,
        score_threshold=score_threshold,
        filters=filters,
    )

    # Return multimodal content if storage is available
    if storage:
      return format_retrieval_results_multimodal(results, storage)
    else:
      return format_retrieval_results(results)

  return StructuredTool.from_function(
      coroutine=retrieve_video_chunks,
      name="retrieve_video_chunks",
      description=(
          "Search for relevant video chunks based on a text query. "
          "Use this tool to find video segments that match the user's question. "
          "The results include transcripts, keyframe images, detected objects, and timestamps."
      ),
      args_schema=RetrieveVideoChunksInput,
  )
