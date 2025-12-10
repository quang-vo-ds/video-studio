import asyncio
import datetime
import time

from pytest import mark

from video_studio import Video
from video_studio.demux import DemuxFactory

video = Video(
    id="d9cd0886c00e4c5fb997bcd9d33a7011_raw_chunk_00000067",
    path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/raw_chunk_00000067.mp4",
    start_time=datetime.timedelta(seconds=4 * 30),
)

OUTPUT_FRAMES_DIR = "data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames"
OUTPUT_AUDIO_PATH = "data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/audio.wav"
N_CONCURRENT_REQUESTS = 2


# Test ffmpeg
@mark.asyncio
async def test_demux_video():
    start_time = time.time()
    demux = DemuxFactory.create("ffmpeg")()

    # Create concurrent requests
    tasks = []
    for i in range(N_CONCURRENT_REQUESTS):
        task = demux.demux_video_chunks(video, OUTPUT_FRAMES_DIR, OUTPUT_AUDIO_PATH)
        tasks.append(task)

    # Execute all requests concurrently
    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    # Print results for each response
    for i, response in enumerate(responses):
        print(f"Response {i}:")
        print(f"First frame: {response.frames[0].model_dump()}")
        print(f"Last frame: {response.frames[-1].model_dump()}")
        print(f"Audio: {response.audio.model_dump()}")
        print("---")

        assert response.frames is not None
        assert response.audio is not None

    print(
        f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds"
    )


if __name__ == "__main__":
    asyncio.run(test_demux_video())
