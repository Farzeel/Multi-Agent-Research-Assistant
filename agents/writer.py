"""
Writer agent: topic + sub-questions (+ research notes) in -> report out.
Step 2: writes from memory.  Step 3: writes only from research notes.
Step 4: can also revise a previous draft using the Critic's feedback.
"""
from mainLLM import call_llm

BASE_RULES = """Write a short report in Markdown with:
- a title
- a 2-3 sentence introduction
- one section per sub-question (use the question as the heading)
- a short conclusion"""

SYSTEM_PROMPT_NO_NOTES = f"""You are a clear, careful report writer.
{BASE_RULES}
Keep it factual. If you are unsure about something, say so instead of guessing."""

SYSTEM_PROMPT_WITH_NOTES = f"""You are a clear, careful report writer.
You will receive research notes. Each fact has a source URL.
{BASE_RULES}

Rules:
- Use ONLY facts from the research notes. Do not add facts from memory.
- After every factual claim, add its source as a Markdown link, like [source](URL).
- If the notes say "No reliable information found" for a question, say that
  this could not be answered from the research. Do not invent an answer.
- End with a "Sources" list of all URLs you used.
- If you are given a previous draft and reviewer feedback, fix every problem
  listed and return the complete improved report."""


def write(
    topic: str,
    sub_questions: list[str],
    research_notes: list[dict] | None = None,
    feedback: list[str] | None = None,
    previous_draft: str | None = None,
) -> str:
    if research_notes is None:
        questions = "\n".join(f"- {q}" for q in sub_questions)
        user_message = f"Topic: {topic}\n\nSub-questions to cover:\n{questions}"
        return call_llm(SYSTEM_PROMPT_NO_NOTES, user_message)

    blocks = [f"Question: {item['question']}\nNotes:\n{item['notes']}" for item in research_notes]
    user_message = f"Topic: {topic}\n\nResearch notes:\n\n" + "\n\n".join(blocks)

    if feedback and previous_draft:
        problems = "\n".join(f"- {issue}" for issue in feedback)
        user_message += (
            f"\n\nYour previous draft:\n{previous_draft}\n\n"
            f"A reviewer found these problems. Fix all of them:\n{problems}"
        )
    return call_llm(SYSTEM_PROMPT_WITH_NOTES, user_message)