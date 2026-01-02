"""State definition for the insights agent."""

from typing import Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class InsightsState(TypedDict):
  """State for the insights agent workflow."""

  messages: Annotated[list[BaseMessage], add_messages]

