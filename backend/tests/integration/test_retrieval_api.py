"""Integration tests for retrieval API."""

import asyncio
import httpx
from pytest import mark

BASE_URL = "http://localhost:8080/api/v1"


@mark.asyncio
async def test_retrieve_chunks():
  async with httpx.AsyncClient() as client:
    response = await client.post(
        f"{BASE_URL}/retrieve",
        json={
            "user_id": "test_user",
            "query": "person speaking",
            "limit": 5,
            "score_threshold": 0.1,
        },
        timeout=30.0,
    )

  print(f"Status: {response.status_code}")
  if response.status_code == 200:
    data = response.json()
    print(f"Response: {data}")
    assert "results" in data
    assert "total" in data
  else:
    print(f"Error: {response.text}")
    assert False, f"Expected 200, got {response.status_code}"


@mark.asyncio
async def test_retrieve_with_video_filter():
  async with httpx.AsyncClient() as client:
    response = await client.post(
        f"{BASE_URL}/retrieve",
        json={
            "user_id": "test_user",
            "video_ids": ["test_video_id"],
            "query": "text on screen",
            "limit": 3,
        },
        timeout=30.0,
    )

  print(f"Status: {response.status_code}")
  if response.status_code == 200:
    print(f"Response: {response.json()}")
  else:
    print(f"Error: {response.text}")

  assert response.status_code == 200


@mark.asyncio
async def test_retrieve_all_chunks():
  """Test listing all chunks with empty query."""
  async with httpx.AsyncClient() as client:
    response = await client.post(
        f"{BASE_URL}/retrieve",
        json={
            "user_id": "test_user",
            "query": "",
            "limit": 10,
        },
        timeout=30.0,
    )

  print(f"Status: {response.status_code}")
  if response.status_code == 200:
    data = response.json()
    print(f"Response: {data}")
    assert "results" in data
    assert "total" in data
  else:
    print(f"Error: {response.text}")
    assert False, f"Expected 200, got {response.status_code}"


async def main():
  print("=== test_retrieve_chunks ===")
  await test_retrieve_chunks()
  print("\n=== test_retrieve_with_video_filter ===")
  await test_retrieve_with_video_filter()
  print("\n=== test_retrieve_all_chunks ===")
  await test_retrieve_all_chunks()
  print("\nAll retrieval tests passed!")


if __name__ == "__main__":
  asyncio.run(main())
