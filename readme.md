# Multi-Agent Research and Report Assistant

A system where four AI agents work together to research a topic and write a report:

- **Planner** breaks the topic into sub-questions
- **Researcher** searches the web and takes notes with sources
- **Writer** drafts the report from the notes
- **Critic** reviews the draft and sends it back for fixes (max 3 rounds)

**Stack:** Python, LangGraph, FastAPI, OpenAI API, React

---

## Progress

- [x] Step 0: Setup
- [x] Step 1: First AI call
- [x] Step 2: Planner + Writer
- [x] Step 3: Researcher with web search
- [ ] Step 4: Critic + revision loop (LangGraph)
- [ ] Step 5: Logging every step
- [ ] Step 6: Evaluations
- [ ] Step 7: FastAPI backend with streaming
- [ ] Step 8: React frontend

---

## How to run

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then put your real API key inside .env
python main.py

```

---

## Learning log

### Step 0: Setup
**What we did:** created the project folder, a virtual environment, and stored the API key in a `.env` file.

**What I learned:**
- A **virtual environment** keeps this project's libraries separate from other projects.
- **API keys are secrets.** They go in `.env`, and `.env` is listed in `.gitignore` so it never gets uploaded to GitHub.
- `.env.example` shows other people which variables are needed, without the real values.

### Step 1: First AI call
**What we did:** sent one message to the OpenAI API from Python and printed the reply.

**What I learned:**
- An API call has 3 main parts: the **model**, the **system message** (the role/instructions), and the **user message** (what the user says).
- `max_tokens` limits the length of the reply, which also limits cost.
- The reply comes as a list of **choices**. The answer text is in `response.choices[0].message.content`.
- **Tokens** are what we pay for. `response.usage` tells us how many were used (`prompt_tokens` in, `completion_tokens` out). We will log this in Step 5.
- Each agent in this project will be this same call with a different system prompt.

*(Add your own notes and any errors you hit here.)*

### Step 2: Planner + Writer
**What we did:** built two agents and connected them in a small pipeline: `topic -> Planner -> sub-questions -> Writer -> report`.

**New files:**
- `llm.py`: one `call_llm()` function that every agent uses. Later we add retries, logging and token counting here once.
- `agents/planner.py`, `agents/writer.py`: one file per agent.
- `step2_planner_writer.py`: runs the pipeline from the terminal.

**What I learned:**
- An **agent is just a function** that calls the AI with a specific system prompt.
- **JSON mode** makes the AI return structured data (a list of questions) that code can use, instead of free text.
- **Never trust AI output blindly.** The Planner checks the JSON and has a fallback if it is broken. This is the start of failure handling.
- **Centralizing** the AI call in `llm.py` keeps the agents small and makes later upgrades easy.
- **Limitation I noticed:** the Writer writes from memory, so it can be wrong and has no sources. Step 3 fixes this with a Researcher.

*(Add your own notes here after running it.)*

### Step 3: Researcher with web search (tool calling)
**What we did:** gave an agent a tool. The Researcher searches the web for each sub-question and returns notes with source URLs. The Writer now writes only from those notes.

**New files:**
- `tools.py`: the tool description the AI sees (`SEARCH_TOOL`) and the real function that runs (`web_search`).
- `agents/researcher.py`: the tool-calling loop.
- `step3_with_research.py`: runs Planner -> Researcher -> Writer.

**What I learned:**
- **Tool calling:** the AI does not run the search. It asks for it, my code runs it, and I send the results back. The AI then continues with that new information.
- **The tool loop:** ask AI -> if it requests a tool, run it and send the result -> ask again -> repeat until it gives a final answer.
- **Loop limits:** `MAX_SEARCHES = 3` stops the agent from searching forever. After the limit, tools are switched off.
- **Grounding:** telling the Writer "use only the notes" and "cite every claim" reduces made-up facts.
- **Failure handling:** if a search fails, `web_search` returns an empty list instead of crashing, and the Researcher says "No reliable information found."
- **Context control:** search results are cut to 600 characters each so we do not overload the AI.
- **Tracking sources:** the Researcher keeps the real URLs it saw. In Step 6 we use them to check if the Writer made up any links.

*(Add your own notes here after running it.)*

### Step 4: Critic + revision loop (LangGraph)
**What we did:** added a Critic agent and moved the whole pipeline into a LangGraph graph. If the Critic rejects a draft, it goes back to the Writer (or to the Researcher if facts are missing), up to 3 drafts.

**New files:**
- `agents/critic.py`: reviews the draft against the research notes.
- `graph.py`: the shared state, the nodes, and the routing logic.
- `step4_run_graph.py`: runs the graph and prints live progress.

**What I learned:**
- **Shared state:** one `ResearchState` object (topic, sub-questions, notes, draft, critique, iteration). Agents never call each other. Each node reads the state and returns updates.
- **Nodes and edges:** a node is a function. An edge says what runs next. A **conditional edge** (`route_after_critic`) chooses the next step based on the state.
- **Loop limit:** `MAX_DRAFTS = 3` guarantees the loop ends. Without it, a picky Critic could loop forever.
- **Fail-safe:** if the Critic returns broken JSON, we approve and finish instead of crashing or looping.
- **Mixing code and AI checks:** `find_unknown_urls()` is plain code that catches invented links. It is cheaper and more reliable than asking the AI.
- **Targeted feedback:** the Critic names who must fix the problem (writer or researcher), and gives specific issues, so the revision is focused.
- **Streaming:** `app.stream(...)` gives one update per finished node. In Step 7 we send these updates to the website.

*(Add your own notes here after running it.)*