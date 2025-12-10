import asyncio
import time

from pytest import mark

from video_studio.transcriptor import TranscriptorFactory
from video_studio import Audio

audio = Audio(
    id="d9cd0886c00e4c5fb997bcd9d33a7011_raw_chunk_00000004",
    path="data/test_chunks/d9cd0886c00e4c5fb997bcd9d33a7011/audio.wav",
    duration=None,
)

N_CONCURRENT_REQUESTS = 2


# Test whisper
@mark.asyncio
async def test_whisper_transcriptor():
    transcriptor = TranscriptorFactory.create("whisper")()

    start_time = time.time()

    # Create concurrent requests
    tasks = []
    for i in range(N_CONCURRENT_REQUESTS):
        task = transcriptor.transcribe(audio)
        tasks.append(task)

    # Execute all requests concurrently
    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    # Print results
    print(responses[0].model_dump())
    print("---")

    assert responses[0].transcripts is not None

    print(
        f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds"
    )


if __name__ == "__main__":
    asyncio.run(test_whisper_transcriptor())
