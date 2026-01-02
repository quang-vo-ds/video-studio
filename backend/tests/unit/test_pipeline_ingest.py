import asyncio
import tempfile
import time

from pytest import mark

from video_studio.models import Video
from video_studio.pipeline import VideoIngestionPipeline
from video_studio.stream_handler import StreamHandlerFactory
from video_studio.demux import DemuxFactory
from video_studio.transcriptor import TranscriptorFactory
from video_studio.keyframe_extractor import KeyframeExtractorFactory
from video_studio.frame_insight_extractor import FrameInsightExtractorFactory
from video_studio.object_tracker import ObjectTrackerFactory
from video_studio.embedder import EmbedderFactory
from video_studio.vector_store import QdrantClient


TEST_VIDEO_PATH = "data/d9cd0886c00e4c5fb997bcd9d33a7011.mp4"


@mark.asyncio
async def test_pipeline_ingest():
    pipeline = VideoIngestionPipeline(
        stream_handler=StreamHandlerFactory.create("ffmpeg_multiprocessor")(),
        demux=DemuxFactory.create("ffmpeg")(),
        transcriptor=TranscriptorFactory.create("whisper")(),
        keyframe_extractor=KeyframeExtractorFactory.create("image_quality")(),
        frame_insight_extractor=FrameInsightExtractorFactory.create("owl_paddle")(),
        object_tracker=ObjectTrackerFactory.create("bytetrack")(),
        embedder=EmbedderFactory.create("jina_clip"),
        vector_store=QdrantClient(collection_name="test_pipeline", embedding_model_dims=768),
    )

    video = Video(id="test_video", path=TEST_VIDEO_PATH)

    with tempfile.TemporaryDirectory() as tmp_dir:
        start_time = time.time()

        result = await pipeline.ingest(
            video,
            user_id="test_user",
            output_dir=tmp_dir,
            chunk_length=30.0,
            overlap=5.0,
            prompts=["person", "text"],
        )
        end_time = time.time()

        print(f"Ingested {len(result)} chunks")
        print(f"Time taken: {end_time - start_time:.2f} seconds")

        assert len(result) > 0
        assert result[0].video_id == "test_video"
        assert result[0].user_id == "test_user"


if __name__ == "__main__":
    asyncio.run(test_pipeline_ingest())
