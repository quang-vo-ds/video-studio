import asyncio
import time

from pytest import mark

from video_studio import Video
from video_studio.stream_handler import StreamHandlerFactory


OUTPUT_BASE_DIR = "data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011"
N_CONCURRENT_REQUESTS = 2

video = Video(
    id="d9cd0886c00e4c5fb997bcd9d33a7011",
    path="data/d9cd0886c00e4c5fb997bcd9d33a7011.mp4",
)


# Test ffmpeg_multiprocessor
@mark.asyncio
async def test_split_video_into_chunks():
    start_time = time.time()
    stream_handler = StreamHandlerFactory.create("ffmpeg_multiprocessor")()

    # Create concurrent requests
    tasks = []
    for i in range(N_CONCURRENT_REQUESTS):
        task = stream_handler.process_videos_into_chunks(
            video, OUTPUT_BASE_DIR, chunk_length=30, overlap=5
        )
        tasks.append(task)

    # Execute all requests concurrently
    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    # Print results for each response
    for i, response in enumerate(responses):
        print(f"Response {i}:")
        # response is a list[StreamHandlerResult]
        if len(response.video_chunks) == 0:
            continue
        print("Video:", response.video_id)
        print("Video chunk 0:", response.video_chunks[0].model_dump())
        print("Start time:", str(response.video_chunks[0].start_time))
        print("End time:", str(response.video_chunks[0].end_time))
        print("Path:", response.video_chunks[0].path)
        print("---")

        assert len(response.video_chunks) > 0

    print(
        f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds"
    )


if __name__ == "__main__":
    asyncio.run(test_split_video_into_chunks())
