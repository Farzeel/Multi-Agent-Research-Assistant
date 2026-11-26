"""
Step 4: the full loop with LangGraph.
Run:    python step4_run_graph.py "impact of electric cars on the environment"
Extra:  add --graph to also print the graph as a Mermaid diagram
"""
import sys
from graph import build_graph, new_state, MAX_DRAFTS

args = [a for a in sys.argv[1:] if not a.startswith("--")]
topic = " ".join(args) or "impact of electric cars on the environment"

app = build_graph()

if "--graph" in sys.argv:
    print(app.get_graph().draw_mermaid())
    print("(paste the text above into https://mermaid.live to see the picture)\n")

print(f"TOPIC: {topic}\n")

state = new_state(topic)

# stream() gives us one update every time a node finishes.
# This is exactly how we will send live progress to the website in Step 7.
for update in app.stream(state, stream_mode="updates"):
    for node, changes in update.items():
        state.update(changes)

        if node == "plan":
            print("PLANNER: sub-questions")
            for i, q in enumerate(changes["sub_questions"], 1):
                print(f"   {i}. {q}")
        elif node == "research":
            print(f"RESEARCHER: finished {len(changes['notes'])} questions")
        elif node == "research_more":
            print(f"RESEARCHER: added extra research (now {len(changes['notes'])} note sets)")
        elif node == "write":
            print(f"WRITER: draft #{changes['iteration']} written")
        elif node == "critic":
            c = changes["critique"]
            print(f"CRITIC: {c['verdict'].upper()}")
            for issue in c["issues"]:
                print(f"   - {issue}")

approved = state["critique"]["verdict"] == "approved"
status = "approved by the Critic" if approved else f"stopped at the {MAX_DRAFTS}-draft limit (best effort)"

filename = "reports/step4_report.md"
with open(filename, "w", encoding="utf-8") as f:
    f.write(state["draft"])

print("\n" + "=" * 60)
print(state["draft"][:200])
print("=" * 60)
print(f"\nStatus: {status} after {state['iteration']} draft(s)")
print(f"Saved to {filename}")