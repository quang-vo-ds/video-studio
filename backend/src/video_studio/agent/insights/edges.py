"""Edge functions for the insights agent workflow."""

from typing import Literal

from langchain_core.messages import AIMessage

from .state import InsightsState


def should_continue(state: InsightsState) -> Literal["tools", "end"]:
  """Determine if we should continue to tools or end the conversation."""
  messages = state["messages"]
  last_message = messages[-1]

  # If the LLM made a tool call, route to the tools node
  if isinstance(last_message, AIMessage) and last_message.tool_calls:
    return "tools"

  # Otherwise, end the conversation
  return "end"

