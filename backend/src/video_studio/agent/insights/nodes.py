"""Node functions for the insights agent workflow."""

from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import ToolNode

from .state import InsightsState


SYSTEM_PROMPT = """You are a video insights assistant with access to a video \
database. You MUST use the retrieve_video_chunks tool to answer ANY question \
about video content.

IMPORTANT RULES:
1. ALWAYS call retrieve_video_chunks tool FIRST before answering any question
2. Do NOT ask for clarification - just search with the user's query directly
3. After getting search results, analyze both the text AND images provided
4. Describe what you see in the keyframe images when relevant to the question
5. Cite chunk IDs and timestamps when referencing specific content
6. If no results found, say so and suggest the user try different keywords

You have access to transcripts, keyframe images, detected objects, and timestamps \
from videos. The tool returns both text descriptions and actual keyframe images \
from the video chunks. Use the visual information from keyframes to provide \
richer, more accurate answers about what appears in the videos."""


async def agent_node(state: InsightsState, config: RunnableConfig) -> dict:
  """The agent node that decides whether to use tools or respond."""
  model = config["configurable"]["model"]
  tools = config["configurable"]["tools"]

  model_with_tools = model.bind_tools(tools)

  messages = state["messages"]
  if not messages or not isinstance(messages[0], SystemMessage):
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)

  response = await model_with_tools.ainvoke(messages)

  return {"messages": [response]}


async def generate_node(state: InsightsState, config: RunnableConfig) -> dict:
  """Generate final response after tool execution."""
  model = config["configurable"]["model"]

  messages = state["messages"]
  if not messages or not isinstance(messages[0], SystemMessage):
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)

  response = await model.ainvoke(messages)

  return {"messages": [response]}


async def dynamic_tool_node(state: InsightsState, config: RunnableConfig) -> dict:
  """Execute tools dynamically from config."""
  tools = config["configurable"]["tools"]
  tool_node = ToolNode(tools)
  return await tool_node.ainvoke(state, config)
