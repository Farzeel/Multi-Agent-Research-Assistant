"""
Planner agent: topic in -> list of sub-questions out.
It has no tools. Its only job is to think about structure.
"""
import json
from mainLLM import call_llm

SYSTEM_PROMPT = """You are a research planner.
Given a topic, break it into 3 to 5 specific sub-questions that together
cover the topic well. Each question must be answerable by research.

Respond with JSON only, in exactly this format:
{"sub_questions": ["question 1", "question 2", "question 3"]}
"""


def plan(topic: str) -> list[str]:
    raw = call_llm(SYSTEM_PROMPT, f"Topic: {topic}", json_mode=True)

    # Never trust the AI's output blindly. Check it before using it.
    try:
        data = json.loads(raw)
        questions = data["sub_questions"]
        if not isinstance(questions, list) or not questions:
            raise ValueError("sub_questions is empty or not a list")
        return [str(q) for q in questions]
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        # Simple fallback so the pipeline does not crash.
        print(f"[Planner] Bad output ({e}). Using the topic as a single question.")
        return [topic]