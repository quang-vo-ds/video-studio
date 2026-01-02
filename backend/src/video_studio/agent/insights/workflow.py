"""LangGraph workflow for the insights agent."""

from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from ...config import settings
from ...embedder import EmbedderFactory
from ...pipeline import VideoRetrievalPipeline
from ...storage import MinioStorage
from ...vector_store import QdrantClient
from .edges import should_continue
from .nodes import agent_node, dynamic_tool_node, generate_node
from .state import InsightsState
from .tools import create_retrieval_tool


@lru_cache
def _get_retrieval_pipeline(
    collection_name: str,
    embedding_model_dims: int,
) -> VideoRetrievalPipeline:
  """Get cached retrieval pipeline by collection config."""
  return VideoRetrievalPipeline(
      embedder=EmbedderFactory.create(settings.pipeline.EMBEDDER),
      vector_store=QdrantClient(
          collection_name=collection_name,
          embedding_model_dims=embedding_model_dims,
          vector_names=[
              settings.vector_store.TRANSCRIPT_VECTOR_NAME,
              settings.vector_store.KEYFRAME_VECTOR_NAME,
          ],
      ),
      transcript_vector_name=settings.vector_store.TRANSCRIPT_VECTOR_NAME,
      keyframe_vector_name=settings.vector_store.KEYFRAME_VECTOR_NAME,
  )


@lru_cache
def _get_storage() -> MinioStorage:
  """Get cached MinIO storage client."""
  return MinioStorage()


@lru_cache
def _get_model(model_name: str) -> ChatGoogleGenerativeAI:
  """Get cached LLM model."""
  return ChatGoogleGenerativeAI(model=model_name)


@lru_cache
def _get_compiled_graph():
  """Get cached compiled graph (without tools baked in)."""
  # Build the graph
  workflow = StateGraph(InsightsState)

  # Add nodes - tools node now reads tools from config dynamically
  workflow.add_node("agent", agent_node)
  workflow.add_node("tools", dynamic_tool_node)
  workflow.add_node("generate", generate_node)

  # Set entry point
  workflow.set_entry_point("agent")

  # Add edges
  workflow.add_conditional_edges(
      "agent",
      should_continue,
      {
          "tools": "tools",
          "end": END,
      },
  )
  workflow.add_edge("tools", "generate")
  workflow.add_conditional_edges(
      "generate",
      should_continue,
      {
          "tools": "tools",
          "end": END,
      },
  )

  # Add memory for short-term conversation history
  memory = MemorySaver()

  # Compile with config
  return workflow.compile(checkpointer=memory)


class InsightsAgent:
  """Wrapper for the insights agent with dynamic tool configuration."""

  def __init__(self, model_name: str | None = None):
    self.graph = _get_compiled_graph()
    self.model = _get_model(model_name or settings.insights.MODEL_NAME)

  def _create_tools(
      self,
      collection_name: str,
      embedding_model_dims: int,
      user_id: str,
      video_ids: list[str] | None = None,
  ):
    """Create tools with the given collection config and filters."""
    pipeline = _get_retrieval_pipeline(collection_name, embedding_model_dims)
    storage = _get_storage()
    return [create_retrieval_tool(
        pipeline,
        user_id=user_id,
        video_ids=video_ids,
        storage=storage,
    )]

  def _build_config(
      self,
      thread_id: str,
      collection_name: str,
      embedding_model_dims: int,
      user_id: str,
      video_ids: list[str] | None = None,
  ) -> dict:
    """Build config with tools for the given collection and filters."""
    tools = self._create_tools(collection_name, embedding_model_dims, user_id, video_ids)
    return {
        "configurable": {
            "thread_id": thread_id,
            "model": self.model,
            "tools": tools,
        }
    }

  async def ainvoke(
      self,
      messages: list,
      thread_id: str,
      collection_name: str,
      embedding_model_dims: int,
      user_id: str,
      video_ids: list[str] | None = None,
  ):
    """Invoke the agent with messages."""
    config = self._build_config(
        thread_id, collection_name, embedding_model_dims, user_id, video_ids
    )
    return await self.graph.ainvoke({"messages": messages}, config=config)

  async def astream(
      self,
      messages: list,
      thread_id: str,
      collection_name: str,
      embedding_model_dims: int,
      user_id: str,
      video_ids: list[str] | None = None,
  ):
    """Stream the agent response events."""
    config = self._build_config(
        thread_id, collection_name, embedding_model_dims, user_id, video_ids
    )
    async for event in self.graph.astream(
        {"messages": messages}, config=config
    ):
      yield event

  async def astream_tokens(
      self,
      messages: list,
      thread_id: str,
      collection_name: str,
      embedding_model_dims: int,
      user_id: str,
      video_ids: list[str] | None = None,
  ):
    """Stream tokens from the agent response."""
    config = self._build_config(
        thread_id, collection_name, embedding_model_dims, user_id, video_ids
    )
    async for event in self.graph.astream_events(
        {"messages": messages},
        config=config,
        version="v2",
    ):
      kind = event.get("event")
      # Stream tokens from chat model
      if kind == "on_chat_model_stream":
        chunk = event.get("data", {}).get("chunk")
        if chunk and hasattr(chunk, "content") and chunk.content:
          yield {"type": "token", "content": chunk.content}
      # Notify when tool is called
      elif kind == "on_tool_start":
        tool_name = event.get("name", "")
        yield {"type": "tool_start", "name": tool_name}
      # Notify when tool completes
      elif kind == "on_tool_end":
        tool_name = event.get("name", "")
        yield {"type": "tool_end", "name": tool_name}


def create_insights_agent(model_name: str | None = None) -> InsightsAgent:
  """Create an insights agent.

  Args:
      model_name: Name of the Google Gemini model to use. Defaults to config value.

  Returns:
      An InsightsAgent instance with cached graph and model.
  """
  return InsightsAgent(model_name=model_name or settings.insights.MODEL_NAME)

