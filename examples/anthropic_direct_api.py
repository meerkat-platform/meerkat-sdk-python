"""
Anthropic/Claude Direct API Example

This example demonstrates Meerkat with the Anthropic SDK.

Requirements:
    pip install meerkat-ai[all]
    export ANTHROPIC_API_KEY=your_key_here
"""

import meerkat

# Initialize before Anthropic import
meerkat.init()

from anthropic import Anthropic


def example_basic_message():
    """Example 1: Basic message completion."""
    print("\n=== Example 1: Basic Message ===\n")

    client = Anthropic()

    # Automatically traced!
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=150,
        messages=[{"role": "user", "content": "Explain quantum computing in one sentence"}],
    )

    print(f"Response: {message.content[0].text}\n")
    print(f"Tokens: {message.usage.input_tokens + message.usage.output_tokens}")
    print("✓ Anthropic API call traced")


def example_streaming():
    """Example 2: Streaming responses."""
    print("\n=== Example 2: Streaming ===\n")

    client = Anthropic()

    print("Streaming response: ", end="", flush=True)

    # Streaming traced!
    with client.messages.stream(
        model="claude-3-5-sonnet-20241022",
        max_tokens=100,
        messages=[{"role": "user", "content": "Count from 1 to 5"}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)

    print("\n\n✓ Streaming response traced")


def example_system_prompt():
    """Example 3: System prompt and conversation."""
    print("\n=== Example 3: System Prompt ===\n")

    client = Anthropic()

    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=200,
        system="You are a pirate. Always respond in pirate speak.",
        messages=[{"role": "user", "content": "Tell me about the ocean"}],
    )

    print(f"Response: {message.content[0].text}\n")
    print("✓ System prompt captured in trace")


def example_tool_use():
    """Example 4: Tool use (function calling)."""
    print("\n=== Example 4: Tool Use ===\n")

    client = Anthropic()

    # Define tools
    tools = [
        {
            "name": "get_stock_price",
            "description": "Get the current stock price for a company",
            "input_schema": {
                "type": "object",
                "properties": {
                    "ticker": {
                        "type": "string",
                        "description": "The stock ticker symbol (e.g. AAPL for Apple)",
                    }
                },
                "required": ["ticker"],
            },
        }
    ]

    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=300,
        tools=tools,
        messages=[{"role": "user", "content": "What's the stock price of Apple?"}],
    )

    print(f"Stop reason: {message.stop_reason}")

    if message.stop_reason == "tool_use":
        tool_use = next((block for block in message.content if block.type == "tool_use"), None)
        if tool_use:
            print(f"Tool called: {tool_use.name}")
            print(f"Arguments: {tool_use.input}\n")
            print("✓ Tool use captured in trace")
    else:
        print(f"Response: {message.content[0].text}")


def example_manual_trace():
    """Example 5: Manual trace with Claude."""
    print("\n=== Example 5: Manual Trace ===\n")

    mk_client = meerkat.get_client()
    anthropic_client = Anthropic()

    # Create trace
    trace_id = mk_client.trace(
        name="claude-analysis-workflow",
        input_data={"topic": "climate change"},
        tags=["anthropic", "analysis"],
    )

    try:
        # Step 1: Generate analysis
        analysis = anthropic_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=200,
            messages=[{"role": "user", "content": "Analyze the impact of climate change"}],
        )

        # Step 2: Extract key points
        summary = anthropic_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=100,
            messages=[
                {
                    "role": "user",
                    "content": f"Extract 3 key points: {analysis.content[0].text}",
                }
            ],
        )

        # Update trace
        mk_client.update_trace(
            trace_id=trace_id,
            output_data={
                "analysis": analysis.content[0].text,
                "key_points": summary.content[0].text,
            },
            metadata={
                "total_tokens": analysis.usage.input_tokens
                + analysis.usage.output_tokens
                + summary.usage.input_tokens
                + summary.usage.output_tokens
            },
        )

        print(f"Key points: {summary.content[0].text}\n")
        print(f"✓ Multi-step workflow traced: {trace_id[:16]}...")

    except Exception as e:
        mk_client.update_trace(trace_id=trace_id, error=str(e))
        raise


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("Anthropic/Claude Direct API Examples")
    print("=" * 60)

    example_basic_message()
    example_streaming()
    example_system_prompt()
    example_tool_use()
    example_manual_trace()

    # Flush traces
    meerkat.flush()

    print("\n" + "=" * 60)
    print("View traces: meerkat ui")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
