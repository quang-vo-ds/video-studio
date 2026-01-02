"""Integration tests for insights API."""

import asyncio
import httpx
from pytest import mark

BASE_URL = "http://localhost:8080/api/v1"


@mark.asyncio
async def test_insights_chat():
  async with httpx.AsyncClient() as client:
    response = await client.post(
        f"{BASE_URL}/insights",
        json={
            "user_id": "test_user",
            "video_ids": ["test_video_001"],
            "message": "What objects appear in the video?",
            "thread_id": "test-thread",
        },
        timeout=120.0,
    )

  print(f"Status: {response.status_code}")
  if response.status_code == 200:
    data = response.json()
    print(f"Response: {data}")
    assert "answer" in data
    assert "thread_id" in data
  else:
    print(f"Error: {response.text}")
    assert False, f"Expected 200, got {response.status_code}"


@mark.asyncio
async def test_insights_stream():
  async with httpx.AsyncClient() as client:
    async with client.stream(
        "POST",
        f"{BASE_URL}/insights/stream",
        json={
            "user_id": "test_user",
            "video_ids": ["test_video_001"],
            "message": "Summarize the video content",
            "thread_id": "stream-test",
        },
        timeout=120.0,
    ) as response:
      print(f"Status: {response.status_code}")

      if response.status_code != 200:
        text = await response.aread()
        print(f"Error: {text.decode()}")
        assert False, f"Expected 200, got {response.status_code}"

      chunks = []
      async for line in response.aiter_lines():
        if line.startswith("data: "):
          chunks.append(line)
          print(line)

      assert len(chunks) > 0


async def main():
  print("=== test_insights_chat ===")
  await test_insights_chat()
  print("\n=== test_insights_stream ===")
  await test_insights_stream()
  print("\nAll insights tests passed!")


if __name__ == "__main__":
  asyncio.run(main())
