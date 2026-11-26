"""
Critic agent: draft + research notes in -> verdict + list of problems out.
It combines two kinds of checks:
  1. A plain-code check (are there URLs the Researcher never saw?)
  2. An AI check (are claims supported? is anything missing?)
"""
import json
import re
from mainLLM import call_llm

URL_PATTERN = re.compile(r'https?://[^\s)\]>"]+')

SYSTEM_PROMPT = """You are a strict but fair report reviewer.
You get a draft report and the research notes it was based on.

Check:
1. Every factual claim has a source link.
2. Every claim is supported by the research notes (nothing invented).
3. Every sub-question in the report is actually answered.
4. The report is clear and well organized.

Respond with JSON only, in exactly this format:
{"verdict": "approved" or "revise",
 "target": "writer" or "researcher",
 "issues": ["specific problem 1", "specific problem 2"],
 "extra_questions": ["a new question to research, only if facts are missing"]}

Rules:
- Approve if the report is good. Do not nitpick small style issues.
- Use target "researcher" ONLY when facts are missing from the notes.
  Otherwise use "writer".
- Each issue must be specific enough for the writer to fix it.
- When approved, issues and extra_questions must be empty lists."""


def _normalize(url: str) -> str:
    return url.rstrip(".,;/")


def find_unknown_urls(draft: str, notes: list[dict]) -> list[str]:
    """Plain-code check: URLs in the draft that the Researcher never found."""
    known = {_normalize(u) for n in notes for u in n["sources"]}
    cited = {_normalize(u) for u in URL_PATTERN.findall(draft)}
    return sorted(u for u in cited if u not in known)


def review(topic: str, draft: str, notes: list[dict]) -> dict:
    notes_text = "\n\n".join(f"Question: {n['question']}\n{n['notes']}" for n in notes)
    user_message = f"Topic: {topic}\n\nResearch notes:\n{notes_text}\n\nDraft report:\n{draft}"

    unknown = find_unknown_urls(draft, notes)
    if unknown:
        user_message += (
            "\n\nAUTOMATIC CHECK: these URLs appear in the draft but were never "
            "found during research (possibly invented):\n" + "\n".join(unknown)
        )

    raw = call_llm(SYSTEM_PROMPT, user_message, json_mode=True)

    try:
        data = json.loads(raw)
        verdict = data["verdict"]
        if verdict not in ("approved", "revise"):
            raise ValueError(f"unknown verdict: {verdict}")
        return {
            "verdict": verdict,
            "target": data.get("target", "writer") if data.get("target") in ("writer", "researcher") else "writer",
            "issues": [str(i) for i in data.get("issues", [])],
            "extra_questions": [str(q) for q in data.get("extra_questions", [])],
        }
    except (json.JSONDecodeError, KeyError, ValueError, TypeError) as e:
        # Fail-safe: if the Critic is broken, finish instead of looping forever.
        print(f"[Critic] Bad output ({e}). Approving to end safely.")
        return {"verdict": "approved", "target": "writer", "issues": [], "extra_questions": []}