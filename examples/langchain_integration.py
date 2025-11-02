"""
LangChain Integration Example

This example demonstrates how to use Meerkat with LangChain.
Auto-instrumentation traces all LangChain operations automatically.

Requirements:
    pip install meerkat-ai[langchain]
    export OPENAI_API_KEY=your_key_here
"""

import meerkat

# Initialize Meerkat BEFORE importing LangChain
# This enables auto-instrumentation
meerkat.init()

# Now import LangChain - operations will be automatically traced
from langchain.llms import OpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain, SequentialChain


def example_simple_chain():
    """Example 1: Simple LLM chain with auto-tracing."""
    print("\n=== Example 1: Simple Chain ===\n")

    # Create a simple chain
    llm = OpenAI(temperature=0.7)
    prompt = PromptTemplate(
        input_variables=["topic"],
        template="Write a haiku about {topic}",
    )
    chain = LLMChain(llm=llm, prompt=prompt)

    # Run the chain - automatically traced!
    result = chain.run(topic="artificial intelligence")
    print(f"Result: {result}\n")
    print("✓ Chain execution traced automatically")


def example_sequential_chain():
    """Example 2: Sequential chain with multiple steps."""
    print("\n=== Example 2: Sequential Chain ===\n")

    llm = OpenAI(temperature=0.7)

    # First chain: Generate a company name
    prompt1 = PromptTemplate(
        input_variables=["product"],
        template="What is a good name for a company that makes {product}?",
    )
    chain1 = LLMChain(llm=llm, prompt=prompt1, output_key="company_name")

    # Second chain: Write a catchphrase
    prompt2 = PromptTemplate(
        input_variables=["company_name"],
        template="Write a catchy slogan for {company_name}",
    )
    chain2 = LLMChain(llm=llm, prompt=prompt2, output_key="slogan")

    # Combine into sequential chain
    overall_chain = SequentialChain(
        chains=[chain1, chain2],
        input_variables=["product"],
        output_variables=["company_name", "slogan"],
    )

    # Run - each step traced as separate spans
    result = overall_chain({"product": "eco-friendly water bottles"})
    print(f"Company: {result['company_name']}")
    print(f"Slogan: {result['slogan']}\n")
    print("✓ Each chain step traced as separate span")


def example_manual_trace():
    """Example 3: Manual trace with LangChain inside."""
    print("\n=== Example 3: Manual Trace Around LangChain ===\n")

    client = meerkat.get_client()

    # Create trace manually
    trace_id = client.trace(
        name="custom-langchain-workflow",
        input_data={"task": "generate creative content"},
        tags=["langchain", "custom"],
    )

    try:
        # LangChain operations inside manual trace
        llm = OpenAI(temperature=0.9)
        prompt = PromptTemplate(
            input_variables=["style"],
            template="Write a creative opening line in a {style} style",
        )
        chain = LLMChain(llm=llm, prompt=prompt)

        result = chain.run(style="noir detective")

        # Update trace with result
        client.update_trace(
            trace_id=trace_id,
            output_data={"generated_text": result},
            metadata={"model": "text-davinci-003", "temperature": 0.9},
        )

        print(f"Result: {result}\n")
        print(f"✓ Custom trace ID: {trace_id[:16]}...")

    except Exception as e:
        # Handle errors
        client.update_trace(trace_id=trace_id, error=str(e))
        raise


def example_callback_handler():
    """Example 4: Using explicit callback handler."""
    print("\n=== Example 4: Explicit Callback Handler ===\n")

    from meerkat.auto.langchain import MeerkatCallbackHandler

    client = meerkat.get_client()
    callback = MeerkatCallbackHandler(client)

    llm = OpenAI(temperature=0.5)
    prompt = PromptTemplate(
        input_variables=["question"],
        template="Answer this question concisely: {question}",
    )
    chain = LLMChain(llm=llm, prompt=prompt)

    # Pass callback explicitly
    result = chain.run(
        question="What is the meaning of life?",
        callbacks=[callback],
    )

    print(f"Result: {result}\n")
    print("✓ Trace created via explicit callback")


def example_batch_operations():
    """Example 5: Batch operations with tracing."""
    print("\n=== Example 5: Batch Operations ===\n")

    llm = OpenAI(temperature=0.3)
    prompt = PromptTemplate(
        input_variables=["number"],
        template="What is {number} squared?",
    )
    chain = LLMChain(llm=llm, prompt=prompt)

    # Run multiple chains - each traced separately
    numbers = [5, 12, 23]
    results = []

    for num in numbers:
        result = chain.run(number=num)
        results.append(result)
        print(f"{num}² = {result.strip()}")

    print(f"\n✓ {len(numbers)} operations traced separately")


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("LangChain Integration Examples")
    print("=" * 60)

    # Run examples
    example_simple_chain()
    example_sequential_chain()
    example_manual_trace()
    example_callback_handler()
    example_batch_operations()

    # Flush to ensure all traces are saved
    meerkat.flush()

    # Show traces
    print("\n" + "=" * 60)
    print("View traces:")
    print("  CLI: meerkat list")
    print("  UI:  meerkat ui  (then open http://localhost:3333)")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
