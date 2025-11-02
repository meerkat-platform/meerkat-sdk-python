"""
OpenAI Direct API Example

This example demonstrates Meerkat with the OpenAI SDK directly (without LangChain).

Requirements:
    pip install meerkat-ai[all]
    export OPENAI_API_KEY=your_key_here
"""

import meerkat

# Initialize before OpenAI import
meerkat.init()

from openai import OpenAI


def example_chat_completion():
    """Example 1: Simple chat completion."""
    print("\n=== Example 1: Chat Completion ===\n")

    client = OpenAI()

    # Automatically traced!
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What is Python?"},
        ],
        temperature=0.7,
        max_tokens=150,
    )

    print(f"Response: {response.choices[0].message.content}\n")
    print(f"Tokens: {response.usage.total_tokens}")
    print("✓ API call traced automatically")


def example_streaming():
    """Example 2: Streaming responses."""
    print("\n=== Example 2: Streaming ===\n")

    client = OpenAI()

    print("Streaming response: ", end="", flush=True)

    # Streaming is also traced!
    stream = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "Count from 1 to 5"}],
        stream=True,
    )

    full_response = ""
    for chunk in stream:
        if chunk.choices[0].delta.content:
            content = chunk.choices[0].delta.content
            print(content, end="", flush=True)
            full_response += content

    print("\n\n✓ Streaming response traced")
    print("✓ Complete response captured in trace")


def example_function_calling():
    """Example 3: Function calling."""
    print("\n=== Example 3: Function Calling ===\n")

    client = OpenAI()

    # Define function
    functions = [
        {
            "name": "get_weather",
            "description": "Get the current weather in a location",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "The city and state, e.g. San Francisco, CA",
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                    },
                },
                "required": ["location"],
            },
        }
    ]

    # Call with function
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "What's the weather in Tokyo?"}],
        functions=functions,
        function_call="auto",
    )

    message = response.choices[0].message

    if message.function_call:
        print(f"Function called: {message.function_call.name}")
        print(f"Arguments: {message.function_call.arguments}\n")
        print("✓ Function call captured in trace")
    else:
        print(f"Response: {message.content}")


def example_manual_trace_with_openai():
    """Example 4: Manual trace around OpenAI calls."""
    print("\n=== Example 4: Manual Trace ===\n")

    mk_client = meerkat.get_client()
    openai_client = OpenAI()

    # Create custom trace
    trace_id = mk_client.trace(
        name="multi-step-analysis",
        input_data={"task": "analyze and summarize"},
        tags=["openai", "analysis"],
    )

    try:
        # Step 1: Generate analysis
        analysis = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Analyze: AI is transforming industries"}],
            max_tokens=100,
        )

        # Step 2: Summarize
        summary = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "user", "content": f"Summarize in 10 words: {analysis.choices[0].message.content}"}
            ],
            max_tokens=20,
        )

        # Update trace
        mk_client.update_trace(
            trace_id=trace_id,
            output_data={
                "analysis": analysis.choices[0].message.content,
                "summary": summary.choices[0].message.content,
            },
            metadata={
                "total_tokens": analysis.usage.total_tokens
                + summary.usage.total_tokens
            },
        )

        print(f"Summary: {summary.choices[0].message.content}\n")
        print(f"✓ Multi-step workflow traced under ID: {trace_id[:16]}...")

    except Exception as e:
        mk_client.update_trace(trace_id=trace_id, error=str(e))
        raise


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("OpenAI Direct API Examples")
    print("=" * 60)

    example_chat_completion()
    example_streaming()
    example_function_calling()
    example_manual_trace_with_openai()

    # Flush traces
    meerkat.flush()

    print("\n" + "=" * 60)
    print("View traces: meerkat ui")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
