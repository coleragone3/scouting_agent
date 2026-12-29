"""LLM tool-calling loop for the baseball scouting agent."""

import time
from openai import OpenAI

from .config import OPENAI_API_KEY, MODEL, MAX_ITERATIONS
from .tools import TOOL_SCHEMAS, execute_tool
from .db import get_all_schemas, get_connection


SYSTEM_PROMPT = """You are a baseball scouting assistant with access to 2024 MLB season statistics.

You have access to the following data:
{schema}

Guidelines:
1. Always cite specific numbers when answering questions (e.g., "Ohtani hit .310 with 44 HR")
2. When you don't have data to answer a question, clearly say so (e.g., "I don't have minor league data" or "I only have 2024 regular season data")
3. Note data freshness: responses are based on 2024 season data
4. For player comparisons, highlight the key differences
5. Use the run_sql tool for complex queries like leaderboards or filtering

Data limitations:
- Only 2024 MLB regular season data
- No minor league, playoff, or historical data
- No real-time or in-season updates
- Player names must match exactly (use full names like "Aaron Judge" not just "Judge")
"""


def create_agent():
    """Create an agent instance with OpenAI client."""
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not set. Please create a .env file with your API key.")

    client = OpenAI(api_key=OPENAI_API_KEY)

    # Get database schema for the system prompt
    conn = get_connection()
    try:
        schema = get_all_schemas(conn)
    finally:
        conn.close()

    system_prompt = SYSTEM_PROMPT.format(schema=schema)

    return client, system_prompt


def run_agent(query: str, verbose: bool = False) -> str:
    """Run the agent with a user query.

    Args:
        query: User's question
        verbose: If True, print tool calls and results

    Returns:
        The agent's final response
    """
    client, system_prompt = create_agent()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": query}
    ]

    for iteration in range(MAX_ITERATIONS):
        if verbose:
            print(f"\n--- Iteration {iteration + 1} ---")

        # Call the LLM
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOL_SCHEMAS,
            )
        except Exception as e:
            # Retry with exponential backoff
            if iteration < 2:
                wait_time = 2 ** iteration
                if verbose:
                    print(f"API error, retrying in {wait_time}s: {e}")
                time.sleep(wait_time)
                continue
            else:
                raise

        msg = response.choices[0].message

        # Check if the model wants to call tools
        if msg.tool_calls:
            # Add the assistant's message with tool calls
            messages.append(msg)

            # Execute each tool call
            for tool_call in msg.tool_calls:
                tool_name = tool_call.function.name
                tool_args = tool_call.function.arguments

                if verbose:
                    print(f"Tool: {tool_name}")
                    print(f"Args: {tool_args}")

                # Execute the tool
                result = execute_tool(tool_name, tool_args)

                if verbose:
                    # Truncate long results for display
                    display_result = result[:500] + "..." if len(result) > 500 else result
                    print(f"Result: {display_result}")

                # Add tool result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })
        else:
            # No tool calls - this is the final answer
            return msg.content

    # If we hit max iterations, return what we have
    return "I was unable to complete the analysis within the allowed number of steps. Please try a simpler question."


if __name__ == "__main__":
    # Test the agent
    test_query = "What was Aaron Judge's batting average in 2024?"
    print(f"Query: {test_query}")
    print("-" * 40)
    response = run_agent(test_query, verbose=True)
    print("-" * 40)
    print(f"Response: {response}")
