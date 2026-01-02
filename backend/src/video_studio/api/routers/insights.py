"""Insights agent router."""

import json
from functools import lru_cache
from typing import AsyncGenerator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field

from ...agent import create_insights_agent
from ...config import settings

router = APIRouter(prefix="/insights", tags=["insights"])


class ChatMessage(BaseModel):
  role: str = Field(..., description="Role: 'user' or 'assistant'")
  content: str


class InsightsRequest(BaseModel):
  user_id: str = Field(..., description="User ID for filtering")
  video_ids: list[str] | None = Field(default=None, description="Video IDs to query")
  message: str = Field(..., description="User message/question")
  thread_id: str = Field(
      default="default", description="Thread ID for conversation memory"
  )
  history: list[ChatMessage] = Field(
      default_factory=list, description="Previous conversation history"
  )


class InsightsResponse(BaseModel):
  answer: str
  thread_id: str


@lru_cache
def _get_insights_agent():
  """Get cached insights agent (graph and model are cached internally)."""
  return create_insights_agent()


def get_insights_agent():
  """Dependency to get the cached insights agent."""
  return _get_insights_agent()


# Default collection config from settings
DEFAULT_COLLECTION_NAME = settings.vector_store.COLLECTION_NAME
DEFAULT_EMBEDDING_DIMS = settings.jina_clip_settings.EMBEDDING_DIM


def _build_messages(request: InsightsRequest) -> list:
  """Build messages list from request."""
  messages = []
  for msg in request.history:
    if msg.role == "user":
      messages.append(HumanMessage(content=msg.content))
    else:
      messages.append(AIMessage(content=msg.content))
  messages.append(HumanMessage(content=request.message))
  return messages


async def _stream_response(
    agent,
    messages: list,
    thread_id: str,
    collection_name: str,
    embedding_model_dims: int,
    user_id: str,
    video_ids: list[str] | None,
) -> AsyncGenerator[str, None]:
  """Generate SSE stream from agent."""
  async for event in agent.astream_tokens(
      messages=messages,
      thread_id=thread_id,
      collection_name=collection_name,
      embedding_model_dims=embedding_model_dims,
      user_id=user_id,
      video_ids=video_ids,
  ):
    # Format as SSE
    data = json.dumps(event)
    yield f"data: {data}\n\n"

  # Send done event
  yield "data: [DONE]\n\n"


@router.post("/stream")
async def stream_chat_with_agent(
    request: InsightsRequest,
    agent=Depends(get_insights_agent),
):
  """Stream chat with the insights agent using Server-Sent Events."""
  messages = _build_messages(request)

  return StreamingResponse(
      _stream_response(
          agent,
          messages,
          request.thread_id,
          DEFAULT_COLLECTION_NAME,
          DEFAULT_EMBEDDING_DIMS,
          request.user_id,
          request.video_ids,
      ),
      media_type="text/event-stream",
      headers={
          "Cache-Control": "no-cache",
          "Connection": "keep-alive",
          "X-Accel-Buffering": "no",
      },
  )


@router.post("", response_model=InsightsResponse)
async def chat_with_agent(
    request: InsightsRequest,
    agent=Depends(get_insights_agent),
):
  """Chat with the insights agent (non-streaming)."""
  messages = _build_messages(request)

  result = await agent.ainvoke(
      messages=messages,
      thread_id=request.thread_id,
      collection_name=DEFAULT_COLLECTION_NAME,
      embedding_model_dims=DEFAULT_EMBEDDING_DIMS,
      user_id=request.user_id,
      video_ids=request.video_ids,
  )

  # Extract the last AI message
  response_messages = result.get("messages", [])
  answer = ""
  for msg in reversed(response_messages):
    if isinstance(msg, AIMessage) and msg.content:
      answer = msg.content
      break

  return InsightsResponse(
      answer=answer,
      thread_id=request.thread_id,
  )
