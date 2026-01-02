import asyncio

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from pytest import mark

# Load .env before importing modules that need API keys
load_dotenv()

from video_studio.agent import create_insights_agent


# Test constants
TEST_COLLECTION = "test_pipeline"
TEST_EMBEDDING_DIMS = 768
TEST_USER_ID = "test_user"


@mark.asyncio
async def test_insights_agent():
  agent = create_insights_agent()

  result = await agent.ainvoke(
      messages=[HumanMessage(content="What is shown in the video?")],
      thread_id="test-thread",
      collection_name=TEST_COLLECTION,
      embedding_model_dims=TEST_EMBEDDING_DIMS,
      user_id=TEST_USER_ID,
  )

  print(f"Agent response: {result}")
  assert "messages" in result
  assert len(result["messages"]) > 0


@mark.asyncio
async def test_insights_agent_memory():
  agent = create_insights_agent()

  thread_id = "memory-test-thread"

  # First message
  result1 = await agent.ainvoke(
      messages=[HumanMessage(content="Find videos about locations")],
      thread_id=thread_id,
      collection_name=TEST_COLLECTION,
      embedding_model_dims=TEST_EMBEDDING_DIMS,
      user_id=TEST_USER_ID,
  )

  # Second message (should remember context)
  result2 = await agent.ainvoke(
      messages=[HumanMessage(content="Tell me more about the first one")],
      thread_id=thread_id,
      collection_name=TEST_COLLECTION,
      embedding_model_dims=TEST_EMBEDDING_DIMS,
      user_id=TEST_USER_ID,
  )

  print(f"First response: {result1}")
  print(f"Second response: {result2}")

  assert "messages" in result1
  assert "messages" in result2


@mark.asyncio
async def test_insights_agent_streaming():
  agent = create_insights_agent()

  tokens = []
  events = []

  async for event in agent.astream_tokens(
      messages=[HumanMessage(content="What is shown in the video?")],
      thread_id="stream-test-thread",
      collection_name=TEST_COLLECTION,
      embedding_model_dims=TEST_EMBEDDING_DIMS,
      user_id=TEST_USER_ID,
  ):
    events.append(event)
    if event["type"] == "token":
      tokens.append(event["content"])
      print(event["content"], end="", flush=True)
    else:
      print(f"\n[{event['type']}] {event.get('name', '')}")

  print("\n---")
  print(f"Total events: {len(events)}")
  print(f"Total tokens: {len(tokens)}")

  assert len(events) > 0


if __name__ == "__main__":
  asyncio.run(test_insights_agent_streaming())

