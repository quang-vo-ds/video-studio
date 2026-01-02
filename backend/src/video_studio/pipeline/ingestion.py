import asyncio
import logging
import random
import shutil
import time
import uuid
from pathlib import Path
from dataclasses import dataclass

import cv2
import numpy as np

from ..config import settings
from ..models import Video, ChunkInfo, Frame
from ..stream_handler.base import BaseStreamHandler
from ..demux.base import BaseDemux
from ..transcriptor.base import BaseTranscriptor
from ..keyframe_extractor.base import BaseKeyframeExtractor
from ..frame_insight_extractor.base import BaseFrameInsightExtractor
from ..object_tracker.base import BaseObjectTracker
from ..embedder.base import BaseEmbedder
from ..vector_store import QdrantClient
from ..storage import MinioStorage

logger = logging.getLogger(__name__)

# Local temp directory for processing (avoids /tmp space issues)
PROCESSING_DIR = Path("/opt/app-root/processing")


@dataclass
class VideoIngestionPipeline:
    stream_handler: BaseStreamHandler
    demux: BaseDemux
    transcriptor: BaseTranscriptor
    keyframe_extractor: BaseKeyframeExtractor
    frame_insight_extractor: BaseFrameInsightExtractor
    embedder: BaseEmbedder
    vector_store: QdrantClient
    storage: MinioStorage | None = None
    object_tracker: BaseObjectTracker | None = None

    async def ingest(
        self,
        video: Video,
        user_id: str,
        output_dir: str,  # Used when storage is not available
        chunk_length: float = 30.0,
        overlap: float = 5.0,
        prompts: list[str] | None = None,
    ) -> list[ChunkInfo]:
        """Ingest a video: chunk, extract info, store in vector DB."""
        prompts = prompts or []
        start_time = time.time()

        # Ensure vector store collection exists
        await self.vector_store.create_col(
            vector_size=self.vector_store.embedding_model_dims,
            on_disk=False,
        )

        # Create a unique work directory for this processing job
        if self.storage:
            job_id = uuid.uuid4().hex[:8]
            work_dir = PROCESSING_DIR / f"job_{job_id}"
            work_dir.mkdir(parents=True, exist_ok=True)
        else:
            work_dir = Path(output_dir)
            work_dir.mkdir(parents=True, exist_ok=True)

        try:
            # 1. Split video into chunks
            logger.info(f"[1/3] Splitting video {video.id} into chunks...")
            stream_result = await self.stream_handler.process_videos_into_chunks(
                video, str(work_dir), chunk_length, overlap
            )
            total_chunks = len(stream_result.video_chunks)
            logger.info(f"[1/3] Created {total_chunks} chunks in {time.time() - start_time:.1f}s")

            # 2. Process each chunk with limited concurrency
            max_concurrent = settings.pipeline.MAX_CONCURRENT_CHUNKS
            logger.info(f"[2/3] Processing {total_chunks} chunks (max {max_concurrent} concurrent)...")
            processed_count = 0
            chunk_start_time = time.time()
            semaphore = asyncio.Semaphore(max_concurrent)

            async def process_with_progress(idx: int, chunk: Video) -> tuple[ChunkInfo, list[np.ndarray]]:
                nonlocal processed_count
                async with semaphore:
                    result = await self._process_chunk(video.id, user_id, chunk, str(work_dir), prompts)
                    processed_count += 1
                    elapsed = time.time() - chunk_start_time
                    avg_time = elapsed / processed_count
                    remaining = (total_chunks - processed_count) * avg_time
                    logger.info(
                        f"[2/3] Chunk {processed_count}/{total_chunks} done "
                        f"({elapsed:.1f}s elapsed, ~{remaining:.1f}s remaining)"
                    )
                    return result

            results = await asyncio.gather(*[
                process_with_progress(idx, chunk)
                for idx, chunk in enumerate(stream_result.video_chunks)
            ])
            chunk_infos = [r[0] for r in results]
            all_keyframe_images = [r[1] for r in results]  # list of lists
            logger.info(f"[2/3] All chunks processed in {time.time() - chunk_start_time:.1f}s")

            # 3. Embed and store in vector DB
            logger.info(f"[3/3] Embedding and storing {len(chunk_infos)} chunks...")
            embed_start = time.time()

            # Embed transcripts
            texts = [" ".join(t.text for t in c.transcripts) for c in chunk_infos]
            transcript_embeddings = await self.embedder.embed_text(texts)

            # Embed keyframes: sample N random images per chunk and compute mean embedding
            max_keyframes = settings.pipeline.MAX_KEYFRAMES_FOR_EMBEDDING

            # First, sample and flatten images with their chunk indices
            flat_images: list[np.ndarray] = []
            chunk_to_image_indices: list[list[int]] = []
            for chunk_idx, images in enumerate(all_keyframe_images):
                # Sample N random images if we have more than N
                if max_keyframes and len(images) > max_keyframes:
                    sampled_images = random.sample(images, max_keyframes)
                else:
                    sampled_images = images

                indices = []
                for img in sampled_images:
                    indices.append(len(flat_images))
                    flat_images.append(img)
                chunk_to_image_indices.append(indices)

            if flat_images:
                # Embed sampled images at once
                all_image_embeddings = await self.embedder.embed_image(flat_images)

                # Average embeddings per chunk
                keyframe_embeddings: list[list[float] | None] = []
                for chunk_idx in range(len(chunk_infos)):
                    indices = chunk_to_image_indices[chunk_idx]
                    if indices:
                        # Average the embeddings for this chunk's sampled keyframes
                        chunk_embs = [all_image_embeddings[i] for i in indices]
                        avg_emb = np.mean(chunk_embs, axis=0).tolist()
                        keyframe_embeddings.append(avg_emb)
                    else:
                        keyframe_embeddings.append(None)
            else:
                keyframe_embeddings = [None] * len(chunk_infos)

            # For chunks without keyframes, use zero vector
            zero_vector = [0.0] * len(transcript_embeddings[0])
            final_keyframe_embeddings = [
                emb if emb is not None else zero_vector
                for emb in keyframe_embeddings
            ]

            payloads = [c.model_dump(mode="json") for c in chunk_infos]

            # Insert with named vectors
            await self.vector_store.insert(
                vectors={
                    "transcript": transcript_embeddings,
                    "keyframe": final_keyframe_embeddings,
                },
                payloads=payloads,
            )
            logger.info(f"[3/3] Stored in {time.time() - embed_start:.1f}s")

            total_time = time.time() - start_time
            logger.info(f"Pipeline complete! Total time: {total_time:.1f}s")

            return chunk_infos

        finally:
            # Always cleanup, even if an error occurred
            if self.storage:
                # Clean up work directory
                if work_dir.exists():
                    try:
                        shutil.rmtree(work_dir)
                        logger.info(f"Cleaned up work directory: {work_dir}")
                    except Exception as e:
                        logger.warning(f"Failed to cleanup work directory: {e}")

                # Clean up uploaded video file
                try:
                    video_file = Path(video.path)
                    if video_file.exists():
                        video_file.unlink()
                        logger.info(f"Cleaned up uploaded video: {video.path}")
                except Exception as e:
                    logger.warning(f"Failed to cleanup video file: {e}")

    async def _process_chunk(
        self,
        video_id: str,
        user_id: str,
        chunk: Video,
        output_dir: str,
        prompts: list[str],
    ) -> tuple[ChunkInfo, list[np.ndarray]]:
        """Process a chunk and return ChunkInfo with all keyframe images for embedding."""
        chunk_dir = Path(output_dir) / chunk.id
        chunk_dir.mkdir(parents=True, exist_ok=True)

        # Demux: extract frames and audio
        demux_result = await self.demux.demux_video_chunks(
            chunk,
            output_frames_dir=str(chunk_dir / "frames"),
            output_audio_path=str(chunk_dir / "audio.wav"),
        )

        # Transcribe audio
        transcript_result = await self.transcriptor.transcribe(demux_result.audio)

        # Extract keyframes
        keyframes = await self.keyframe_extractor.extract(demux_result.frames)

        # Extract frame insights and merge into keyframes
        # Also capture all keyframe images for embedding
        keyframe_images: list[np.ndarray] = []
        for frame in keyframes:
            img = cv2.imread(frame.path)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            keyframe_images.append(img)
            frame.objects = await self.frame_insight_extractor.extract(img, prompts)

        # Track objects across keyframes (assign consistent IDs)
        if self.object_tracker:
            keyframes = self.object_tracker.track(keyframes)

        # Upload keyframes to MinIO and update paths
        uploaded_keyframes = []
        if self.storage:
            for frame in keyframes:
                # Upload keyframe to MinIO
                object_name = f"keyframes/{user_id}/{video_id}/{chunk.id}/{Path(frame.path).name}"
                try:
                    self.storage.upload_file(
                        file_path=frame.path,
                        object_name=object_name,
                        content_type="image/jpeg",
                    )
                    # Create new frame with MinIO path
                    uploaded_keyframes.append(Frame(
                        id=frame.id,
                        path=object_name,  # Store MinIO object path
                        number=frame.number,
                        time=frame.time,
                        objects=frame.objects,
                    ))
                except Exception as e:
                    logger.warning(f"Failed to upload keyframe {frame.id}: {e}")
                    uploaded_keyframes.append(frame)  # Keep local path on failure
        else:
            uploaded_keyframes = keyframes

        chunk_info = ChunkInfo(
            chunk_id=chunk.id,
            video_id=video_id,
            user_id=user_id,
            start_time=chunk.start_time,
            end_time=chunk.end_time,
            transcripts=transcript_result.transcripts,
            keyframes=uploaded_keyframes,
        )
        return chunk_info, keyframe_images
