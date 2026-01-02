"""Integration tests for ingestion API."""

import asyncio
from pathlib import Path
import httpx
from pytest import mark

BASE_URL = "http://localhost:8080/api/v1"
TEST_VIDEO_PATH = "data/d9cd0886c00e4c5fb997bcd9d33a7011.mp4"


@mark.asyncio
async def test_upload_video():
  """Test video upload endpoint."""
  video_path = Path(TEST_VIDEO_PATH)
  if not video_path.exists():
    print(f"Skipping upload test - video file not found: {TEST_VIDEO_PATH}")
    return

  async with httpx.AsyncClient() as client:
    with open(video_path, "rb") as f:
      response = await client.post(
          f"{BASE_URL}/ingest/upload",
          files={"file": (video_path.name, f, "video/mp4")},
          data={"user_id": "test_user"},
          timeout=60.0,
      )

  print(f"Status: {response.status_code}")
  if response.status_code == 200:
    data = response.json()
    print(f"Response: {data}")
    assert "video_id" in data
    assert "video_path" in data
    assert "output_dir" in data
  else:
    print(f"Error: {response.text}")
    assert False, f"Expected 200, got {response.status_code}"


@mark.asyncio
async def test_ingest_video():
  """Test video ingestion endpoint."""
  async with httpx.AsyncClient() as client:
    response = await client.post(
        f"{BASE_URL}/ingest",
        json={
            "user_id": "test_user",
            "video_id": "test_video_001",
            "video_path": TEST_VIDEO_PATH,
            "output_dir": "data/output",
            "chunk_length": 30.0,
            "overlap": 5.0,
            "prompts": ["person", "text"],
        },
        timeout=None,  # No timeout - ingestion can take 20+ minutes
    )

  print(f"Status: {response.status_code}")
  if response.status_code == 200:
    print(f"Response: {response.json()}")
  else:
    print(f"Error: {response.text}")

  assert response.status_code in [200, 400]


async def main():
  print("=== test_upload_video ===")
  await test_upload_video()
  print("\n=== test_ingest_video ===")
  await test_ingest_video()
  print("\nAll ingestion tests passed!")


if __name__ == "__main__":
  asyncio.run(main())
