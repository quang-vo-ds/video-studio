import asyncio
import time

import numpy as np
from PIL import Image
from pytest import mark

from video_studio.frame_insight_extractor import FrameInsightExtractorFactory


FRAME_PATH = "data/chunks/d9cd0886c00e4c5fb997bcd9d33a7011/frames/00007.jpg"
PROMPTS = ["building", "person", "text"]
N_CONCURRENT_REQUESTS = 2


@mark.asyncio
async def test_owl_paddle_extractor():
    extractor = FrameInsightExtractorFactory.create("owl_paddle")()

    # Load image as numpy array
    image = Image.open(FRAME_PATH).convert("RGB")
    image_arr = np.array(image)

    start_time = time.time()

    # Create concurrent requests
    tasks = [
        extractor.extract(image_arr, PROMPTS)
        for _ in range(N_CONCURRENT_REQUESTS)
    ]

    # Execute all requests concurrently
    responses = await asyncio.gather(*tasks)
    end_time = time.time()

    # Print results (responses is now list[list[Object]])
    print([obj.model_dump() for obj in responses[0]])
    print("---")

    assert isinstance(responses[0], list)

    print(
        f"Time taken for {N_CONCURRENT_REQUESTS} concurrent requests: {end_time - start_time} seconds"
    )


if __name__ == "__main__":
    asyncio.run(test_owl_paddle_extractor())



