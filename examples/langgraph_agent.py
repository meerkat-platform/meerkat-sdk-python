"""
LangGraph Agent Example

This example shows how Meerkat traces LangGraph agents.

Requirements:
    pip install meerkat-ai[langchain]
    export OPENAI_API_KEY=your_key_here
"""

import meerkat

# Initialize before LangGraph import
meerkat.init()

from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langchain.llms import OpenAI


# Define state
class AgentState(TypedDict):
    """State for our agent."""

    messages: list
    next_action: str


def should_continue(state: AgentState) -> str:
    """Decide whether to continue or end."""
    if len(state["messages"]) >= 3:
        return "end"
    return "continue"


def agent_node(state: AgentState) -> AgentState:
    """Agent reasoning node."""
    llm = OpenAI(temperature=0.7)
    response = llm(f"Continue this conversation: {state['messages'][-1]}")

    return {
        "messages": state["messages"] + [response],
        "next_action": "processed",
    }


def action_node(state: AgentState) -> AgentState:
    """Action execution node."""
    # Simulate action
    action_result = f"Action completed: {len(state['messages'])} messages processed"

    return {
        "messages": state["messages"] + [action_result],
        "next_action": "done",
    }


def create_graph():
    """Create and compile the agent graph."""
    # Create graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("action", action_node)

    # Add edges
    workflow.set_entry_point("agent")
    workflow.add_edge("agent", "action")
    workflow.add_conditional_edges(
        "action",
        should_continue,
        {
            "continue": "agent",
            "end": END,
        },
    )

    return workflow.compile()


def main():
    """Run the LangGraph agent."""
    print("\n" + "=" * 60)
    print("LangGraph Agent Example")
    print("=" * 60 + "\n")

    # Create and run graph
    app = create_graph()

    initial_state = {
        "messages": ["Hello, I need help planning a trip"],
        "next_action": "start",
    }

    print("Running agent graph...")
    print(f"Initial message: {initial_state['messages'][0]}\n")

    # Run - automatically traced!
    result = app.invoke(initial_state)

    print("\nResults:")
    for i, msg in enumerate(result["messages"], 1):
        print(f"{i}. {msg}")

    print("\n✓ Agent graph execution traced")
    print("✓ Each node traced as separate span")
    print("✓ State transitions captured")

    # Flush traces
    meerkat.flush()

    print("\nView traces: meerkat ui")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
