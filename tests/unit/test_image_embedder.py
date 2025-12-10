import asyncio
import time

from pytest import mark

from video_studio.keyframe_extractor.image_embedder import ImageEmbedder

IMAGE_PATHS = [
    "data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011_raw_chunk_00000004/frames/00001.jpg",
    "data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011_raw_chunk_00000004/frames/00002.jpg",
]


# Test ffmpeg
@mark.asyncio
async def test_image_embedder():
    embedder = ImageEmbedder()

    start_time = time.time()
    response = await embedder.encode(IMAGE_PATHS)
    end_time = time.time()

    print(response[0].model_dump())
    print(f"Time taken: {end_time - start_time} seconds")

    assert len(response) > 0


if __name__ == "__main__":
    asyncio.run(test_image_embedder())
