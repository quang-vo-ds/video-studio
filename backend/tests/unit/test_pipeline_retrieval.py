import asyncio

import cv2
from pytest import mark

from video_studio.pipeline import VideoRetrievalPipeline
from video_studio.embedder import EmbedderFactory
from video_studio.vector_store import QdrantClient


TEST_IMAGE_PATH = "data/chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00005.jpg"


@mark.asyncio
async def test_retrieval_by_text():
    pipeline = VideoRetrievalPipeline(
        embedder=EmbedderFactory.create("jina_clip"),
        vector_store=QdrantClient(collection_name="test_pipeline", embedding_model_dims=768),
    )

    results = await pipeline.retrieve_text("top number one location")
    
    print(f"Found {len(results)} results")
    for r in results:
        print(f"  - chunk {r.chunk_info.chunk_id}: score={r.score:.3f}")

    assert len(results) > 0


@mark.asyncio
async def test_retrieval_by_image():
    pipeline = VideoRetrievalPipeline(
        embedder=EmbedderFactory.create("jina_clip"),
        vector_store=QdrantClient(collection_name="test_pipeline", embedding_model_dims=768),
    )

    image = cv2.imread(TEST_IMAGE_PATH)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = await pipeline.retrieve_image(image)
    
    print(f"Found {len(results)} results")
    for r in results:
        print(f"  - chunk {r.chunk_info.chunk_id}: score={r.score:.3f}")

    assert len(results) > 0


@mark.asyncio
async def test_retrieval():
    pipeline = VideoRetrievalPipeline(
        embedder=EmbedderFactory.create("jina_clip"),
        vector_store=QdrantClient(collection_name="test_pipeline", embedding_model_dims=768),
    )

    # Mixed text and image query
    image = cv2.imread(TEST_IMAGE_PATH)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = await pipeline.retrieve(
        texts=["top number one location", "text on screen"],
        images=[image],
        limit=10,
    )
    
    print(f"Found {len(results)} results")
    for r in results:
        print(f"  - chunk {r.chunk_info.chunk_id}: score={r.score:.3f}")

    assert len(results) > 0


if __name__ == "__main__":
    asyncio.run(test_retrieval_by_text())

