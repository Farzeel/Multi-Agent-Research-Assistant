"""
Researcher agent: one sub-question in -> notes with sources out.
This agent has a tool (web_search) and decides itself when to use it.
"""
import json
from mainLLM import call_llm_with_tools
from tools import web_search, SEARCH_TOOL

MAX_SEARCHES = 2  # safety limit so the agent can never loop forever

SYSTEM_PROMPT = """You are a careful researcher.
Use the web_search tool to find information that answers the question.
You may search up to 3 times, with different queries if needed.

When you are done, reply with 3 to 5 bullet points in exactly this format:
- <fact written in your own words> (source: <full URL>)

Rules:
- Only use facts that appear in the search results.
- Only use URLs that appear in the search results.
- If the results do not answer the question, reply: No reliable information found."""


def research(question: str) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    found_sources = {}  # url -> title (the real URLs we saw, used for evals later)
    searches_done = 0

    while True:
        # After the limit, we switch tools off so the AI must write its answer.
        allow_tools = searches_done < MAX_SEARCHES
        message = call_llm_with_tools(messages, [SEARCH_TOOL], allow_tools)

        # Case 1: no tool requested -> this is the final answer.
        if not message.tool_calls:
            return {
                "question": question,
                "notes": message.content,
                "sources": list(found_sources),
            }

        # Case 2: the AI asked us to run a tool. Remember what it asked...
        messages.append(message)

        # ...run each requested search, and send the results back.
        for call in message.tool_calls:
            try:
                args = json.loads(call.function.arguments)
            except json.JSONDecodeError:
                args = {}
            query = args.get("query", question)

            print(f"      searching: {query}")
            results = web_search(query)
            searches_done += 1

            for r in results:
                found_sources[r["url"]] = r["title"]

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(results),
                }
            )