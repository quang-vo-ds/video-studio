import asyncio
import datetime
import time
import os

from pytest import mark

from video_studio.keyframe_extractor import KeyframeExtractorFactory
from video_studio.models import Frame

# Create test frames for testing
test_frames = [
    Frame(
        id="frame_00001",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00001.jpg",
        number=1,
        time=datetime.timedelta(seconds=0),
    ),
    Frame(
        id="frame_00002",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00002.jpg",
        number=2,
        time=datetime.timedelta(seconds=0.5),
    ),
    Frame(
        id="frame_00003",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00003.jpg",
        number=3,
        time=datetime.timedelta(seconds=0.9),
    ),
    Frame(
        id="frame_00499",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00499.jpg",
        number=4,
        time=datetime.timedelta(seconds=2),
    ),
    Frame(
        id="frame_00500",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00500.jpg",
        number=5,
        time=datetime.timedelta(seconds=2.5),
    ),
    Frame(
        id="frame_00501",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00501.jpg",
        number=5,
        time=datetime.timedelta(seconds=2.9),
    ),
    Frame(
        id="frame_00888",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00888.jpg",
        number=4,
        time=datetime.timedelta(seconds=10),
    ),
    Frame(
        id="frame_00889",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00889.jpg",
        number=5,
        time=datetime.timedelta(seconds=10.2),
    ),
    Frame(
        id="frame_00890",
        path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00890.jpg",
        number=5,
        time=datetime.timedelta(seconds=10.5),
    ),
]

N_CONCURRENT_REQUESTS = 1


# Test DBScan keyframe extractor
@mark.asyncio
async def test_image_quality_keyframe_extractor():
    extractor = KeyframeExtractorFactory.create("image_quality")(time_window=1)

    start_time = time.time()

    # Create concurrent requests
    tasks = []
    for i in range(N_CONCURRENT_REQUESTS):
        task = extractor.extract(test_frames)
        tasks.append(task)

    # Execute all requests concurrently
    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    # Print results for each response
    for i, response in enumerate(responses):
        print(f"Response {i}:")
        print(f"Number of keyframes extracted: {len(response)}")

        print(f"Keyframes: {response}")
        print("---")

        # Assert that we get some keyframes back (clustering should reduce the number)
        assert len(response) > 0
        assert len(response) <= len(
            test_frames
        )  # Should not have more keyframes than input frames

    print(
        f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds"
    )


# Test DBScan keyframe extractor
@mark.asyncio
async def test_dbscankeyframe_extractor():
    extractor = KeyframeExtractorFactory.create("dbscan")(eps=0.1, min_samples=2)

    start_time = time.time()

    # Create concurrent requests
    tasks = []
    for i in range(N_CONCURRENT_REQUESTS):
        task = extractor.extract(test_frames)
        tasks.append(task)

    # Execute all requests concurrently
    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    # Print results for each response
    for i, response in enumerate(responses):
        print(f"Response {i}:")
        print(f"Number of keyframes extracted: {len(response)}")

        print(f"Keyframes: {response}")
        print("---")

        # Assert that we get some keyframes back (clustering should reduce the number)
        assert len(response) > 0
        assert len(response) <= len(
            test_frames
        )  # Should not have more keyframes than input frames

    print(
        f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds"
    )


if __name__ == "__main__":
    asyncio.run(test_image_quality_keyframe_extractor())
