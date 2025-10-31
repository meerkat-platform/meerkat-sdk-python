"""
Basic usage example for Meerkat SDK.

This example demonstrates:
1. Initializing Meerkat in local mode
2. Using the @trace decorator
3. Manual tracing with context manager
4. Using auto-instrumentation with LangChain
"""

import meerkat

# Initialize Meerkat (local mode - no config needed!)
meerkat.init()


# Example 1: Using decorator
@meerkat.trace(name="greeting", tags=["example"])
def greet_user(name: str) -> str:
    """Simple function traced with decorator."""
    return f"Hello, {name}!"


# Example 2: Context manager
def process_query(query: str) -> str:
    """Function using context manager for tracing."""
    with meerkat.trace_context("process_query") as trace_id:
        print(f"Processing query in trace: {trace_id}")

        # Simulate some processing
        result = query.upper()

        return result


# Example 3: Manual client usage
def manual_tracing_example():
    """Example of manual tracing using client directly."""
    client = meerkat.get_client()

    # Create a trace
    trace_id = client.trace(
        name="manual_operation",
        input_data={"operation": "data_processing"},
        tags=["manual", "example"],
    )

    try:
        # Do some work
        result = {"status": "success", "data": [1, 2, 3]}

        # Update trace with result
        client.update_trace(trace_id=trace_id, output_data=result)

    except Exception as e:
        # Capture error
        client.update_trace(trace_id=trace_id, error=str(e))
        raise


# Example 4: LangChain auto-instrumentation
def langchain_example():
    """
    Example with LangChain auto-instrumentation.

    This requires langchain to be installed:
    pip install meerkat-ai[langchain]
    """
    try:
        from langchain.chains import LLMChain
        from langchain.llms.fake import FakeListLLM
        from langchain.prompts import PromptTemplate

        # Create a simple chain
        prompt = PromptTemplate(
            input_variables=["product"],
            template="What is a good name for a company that makes {product}?",
        )

        # Use FakeListLLM for testing (no API key needed)
        llm = FakeListLLM(responses=["TechVision Inc.", "InnovateCorp"])

        chain = LLMChain(llm=llm, prompt=prompt)

        # This will be automatically traced by Meerkat!
        result = chain.run("AI software")

        print(f"LangChain result: {result}")

    except ImportError:
        print("LangChain not installed. Install with: pip install meerkat-ai[langchain]")


# Example 5: LangGraph auto-instrumentation
def langgraph_example():
    """
    Example with LangGraph auto-instrumentation.

    This requires langgraph to be installed:
    pip install meerkat-ai[langgraph]
    """
    try:
        from typing import TypedDict

        from langgraph.graph import END, StateGraph

        # Define state
        class State(TypedDict):
            count: int

        # Define nodes
        def increment(state: State) -> State:
            return {"count": state["count"] + 1}

        def double(state: State) -> State:
            return {"count": state["count"] * 2}

        # Create graph
        graph = StateGraph(State)
        graph.add_node("increment", increment)
        graph.add_node("double", double)
        graph.add_edge("increment", "double")
        graph.add_edge("double", END)
        graph.set_entry_point("increment")

        # Compile and run - automatically traced!
        app = graph.compile()
        result = app.invoke({"count": 1})

        print(f"LangGraph result: {result}")

    except ImportError:
        print("LangGraph not installed. Install with: pip install meerkat-ai[langgraph]")


def main():
    """Run all examples."""
    print("🦊 Meerkat SDK - Basic Usage Examples\n")

    print("1. Decorator example:")
    result1 = greet_user("Alice")
    print(f"   Result: {result1}\n")

    print("2. Context manager example:")
    result2 = process_query("hello world")
    print(f"   Result: {result2}\n")

    print("3. Manual tracing example:")
    manual_tracing_example()
    print("   Done!\n")

    print("4. LangChain auto-instrumentation:")
    langchain_example()
    print()

    print("5. LangGraph auto-instrumentation:")
    langgraph_example()
    print()

    # Flush to ensure all traces are saved
    meerkat.flush()

    print("✅ All examples completed!")
    print("📊 View traces with: meerkat ui")


if __name__ == "__main__":
    main()
