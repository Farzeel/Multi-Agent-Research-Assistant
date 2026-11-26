"""
Tools the agents can use. Right now: web search (via Tavily).
Two parts:
  1. SEARCH_TOOL: a description that tells the AI the tool exists.
  2. web_search(): the real Python function that does the work.
"""
import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

# 1. What the AI sees. It reads this description to decide when to use the tool.
SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for current, factual information about a topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "A short, specific search query."}
            },
            "required": ["query"],
        },
    },
}


# 2. What actually runs when the AI asks for it.
def web_search(query: str, max_results: int = 5) -> list[dict]:
    try:
        client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
        response = client.search(query=query, max_results=max_results)
        return [
            {
                "title": r["title"],
                "url": r["url"],
                # Cut long text so we do not fill the AI's context with junk.
                "content": r["content"][:600],
            }
            for r in response["results"]
        ]
    except Exception as e:
        # A broken search must not crash the whole pipeline.
        print(f"      [web_search] failed: {e}")
        return []