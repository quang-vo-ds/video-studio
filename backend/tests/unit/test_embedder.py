import asyncio
import time

import numpy as np
from pytest import mark

from video_studio.embedder import EmbedderFactory


N_CONCURRENT_REQUESTS = 2


@mark.asyncio
async def test_jina_clip_text_embedder():
    embedder = EmbedderFactory.create("jina_clip")

    start_time = time.time()

    tasks = []
    for i in range(N_CONCURRENT_REQUESTS):
        task = embedder.embed_text(["hello world", "video content"])
        tasks.append(task)

    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    print(f"Embeddings shape: {len(responses[0])} x {len(responses[0][0])}")
    print("---")

    assert len(responses[0]) == 2
    assert len(responses[0][0]) == 768

    print(f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds")


@mark.asyncio
async def test_jina_clip_image_embedder():
    embedder = EmbedderFactory.create("jina_clip")

    image = np.zeros((224, 224, 3), dtype=np.uint8)

    start_time = time.time()

    tasks = []
    for i in range(N_CONCURRENT_REQUESTS):
        task = embedder.embed_image([image])
        tasks.append(task)

    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    print(f"Embeddings shape: {len(responses[0])} x {len(responses[0][0])}")
    print("---")

    assert len(responses[0]) == 1
    assert len(responses[0][0]) == 768

    print(f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds")


if __name__ == "__main__":
    asyncio.run(test_jina_clip_text_embedder())
    asyncio.run(test_jina_clip_image_embedder())
