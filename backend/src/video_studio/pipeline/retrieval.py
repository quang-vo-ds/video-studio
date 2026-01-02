import logging
from dataclasses import dataclass

import numpy as np

from ..embedder.base import BaseEmbedder
from ..vector_store import QdrantClient
from ..models import ChunkInfo

logger = logging.getLogger(__name__)


@dataclass
class RetrievalResult:
    """Result from a retrieval query."""
    chunk_info: ChunkInfo
    score: float


@dataclass
class VideoRetrievalPipeline:
    embedder: BaseEmbedder
    vector_store: QdrantClient
    transcript_vector_name: str = "transcript"
    keyframe_vector_name: str = "keyframe"

    async def retrieve(
        self,
        texts: list[str] | None = None,
        images: list[np.ndarray] | None = None,
        limit: int | None = None,
        score_threshold: float = 0.1,
        filters: dict | None = None,
    ) -> list[RetrievalResult]:
        """
        Retrieve video chunks by text and/or image queries.

        Searches both transcript and keyframe vectors, then merges and deduplicates
        results before returning the top `limit` results.

        Args:
            texts: List of text queries.
            images: List of image queries (numpy arrays).
            limit: Maximum number of results. None for no limit.
            score_threshold: Minimum similarity score.
            filters: Optional filters to apply.

        Returns:
            List of retrieval results sorted by score.
        """
        if not texts and not images:
            raise ValueError("At least one of texts or images must be provided")

        all_results: list[RetrievalResult] = []
        seen_ids: dict[str, float] = {}  # chunk_id -> best score

        # Embed text queries and search both vector types
        if texts:
            logger.info(f"Embedding {len(texts)} text queries...")
            text_embeddings = await self.embedder.embed_text(texts)

            for embedding in text_embeddings:
                # Search transcript vectors
                transcript_hits = await self.vector_store.search(
                    vectors=embedding,
                    limit=limit,
                    score_threshold=score_threshold,
                    filters=filters,
                    using=self.transcript_vector_name,
                )
                self._collect_results(transcript_hits, seen_ids, all_results)

                # Search keyframe vectors
                keyframe_hits = await self.vector_store.search(
                    vectors=embedding,
                    limit=limit,
                    score_threshold=score_threshold,
                    filters=filters,
                    using=self.keyframe_vector_name,
                )
                self._collect_results(keyframe_hits, seen_ids, all_results)

        # Embed image queries and search both vector types
        if images:
            logger.info(f"Embedding {len(images)} image queries...")
            image_embeddings = await self.embedder.embed_image(images)

            for embedding in image_embeddings:
                # Search transcript vectors
                transcript_hits = await self.vector_store.search(
                    vectors=embedding,
                    limit=limit,
                    score_threshold=score_threshold,
                    filters=filters,
                    using=self.transcript_vector_name,
                )
                self._collect_results(transcript_hits, seen_ids, all_results)

                # Search keyframe vectors
                keyframe_hits = await self.vector_store.search(
                    vectors=embedding,
                    limit=limit,
                    score_threshold=score_threshold,
                    filters=filters,
                    using=self.keyframe_vector_name,
                )
                self._collect_results(keyframe_hits, seen_ids, all_results)

        # First sort by score to pick top results, then sort by time for chronological order
        all_results.sort(key=lambda x: x.score, reverse=True)
        top_results = all_results[:limit] if limit else all_results
        # Sort final results by start_time for chronological order
        top_results.sort(key=lambda x: x.chunk_info.start_time)
        return top_results

    def _collect_results(
        self,
        hits: list,
        seen_ids: dict[str, float],
        all_results: list[RetrievalResult],
    ) -> None:
        """Collect hits into results, keeping the best score for each chunk."""
        for hit in hits:
            chunk_id = hit.payload.get("chunk_id")
            score = hit.score

            if chunk_id in seen_ids:
                # Update score if this one is better
                if score > seen_ids[chunk_id]:
                    seen_ids[chunk_id] = score
                    # Find and update the existing result
                    for r in all_results:
                        if r.chunk_info.chunk_id == chunk_id:
                            r.score = score
                            break
            else:
                seen_ids[chunk_id] = score
                chunk_info = ChunkInfo.model_validate(hit.payload)
                all_results.append(RetrievalResult(
                    chunk_info=chunk_info,
                    score=score,
                ))

    async def retrieve_text(
        self,
        text: str,
        limit: int | None = None,
        score_threshold: float = 0.1,
        filters: dict | None = None,
    ) -> list[RetrievalResult]:
        """Convenience method for single text query."""
        return await self.retrieve(
            texts=[text],
            limit=limit,
            score_threshold=score_threshold,
            filters=filters,
        )

    async def retrieve_image(
        self,
        image: np.ndarray,
        limit: int | None = None,
        score_threshold: float = 0.1,
        filters: dict | None = None,
    ) -> list[RetrievalResult]:
        """Convenience method for single image query."""
        return await self.retrieve(
            images=[image],
            limit=limit,
            score_threshold=score_threshold,
            filters=filters,
        )

    async def list_chunks(
        self,
        limit: int | None = None,
        filters: dict | None = None,
    ) -> list[RetrievalResult]:
        """List chunks without semantic search (returns all matching filters)."""
        logger.info(f"Listing chunks (limit={limit})...")
        hits = await self.vector_store.scroll(
            limit=limit,
            filters=filters,
        )

        results = []
        for hit in hits:
            chunk_info = ChunkInfo.model_validate(hit.payload)
            results.append(RetrievalResult(
                chunk_info=chunk_info,
                score=1.0,  # No similarity score for list operation
            ))

        return results

