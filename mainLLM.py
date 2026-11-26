"""
One place for talking to the AI.
Every agent uses call_llm(), so later we can add retries, logging
and token counting here once, instead of in every agent.
"""
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def call_llm(system: str, user: str, json_mode: bool = False) -> str:
    """Send a system prompt + user message, return the reply text."""
    kwargs = {}
    if json_mode:
        # Forces the model to return valid JSON.
        # (OpenAI requires the word "JSON" to appear in the prompt.)
        kwargs["response_format"] = {"type": "json_object"}

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        **kwargs,
    )
    return response.choices[0].message.content


def call_llm_with_tools(messages: list, tools: list, allow_tools: bool = True):
    """
    Like call_llm, but the AI may ask us to run a tool.
    Returns the full message. If message.tool_calls is not empty,
    the AI is asking us to run something.
    """
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice="auto" if allow_tools else "none",
    )
    return response.choices[0].message