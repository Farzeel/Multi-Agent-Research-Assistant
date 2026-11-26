"""
The LangGraph "manager". It wires the agents together.

  START -> plan -> research -> write -> critic --(approved)--> END
                                ^         |
                                |         +--(fix wording)--> write
                                |         +--(facts missing)--> research_more --> write
                                +---------------------------------------------+

The loop is capped by MAX_DRAFTS so it can never run forever.
"""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

from agents.planner import plan
from agents.researcher import research
from agents.writer import write
from agents.critic import review

MAX_DRAFTS = 2


# The shared "notebook". Every node reads from it and returns updates to it.
class ResearchState(TypedDict):
    topic: str
    sub_questions: list[str]
    notes: list[dict]
    draft: str
    critique: dict | None
    iteration: int  # how many drafts have been written


# ---- Nodes: each one is a small function: state in, updates out ----

def plan_node(state: ResearchState) -> dict:
    return {"sub_questions": plan(state["topic"])}


def research_node(state: ResearchState) -> dict:
    return {"notes": [research(q) for q in state["sub_questions"]]}


def write_node(state: ResearchState) -> dict:
    critique = state.get("critique")
    draft = write(
        state["topic"],
        state["sub_questions"],
        state["notes"],
        feedback=critique["issues"] if critique else None,
        previous_draft=state["draft"] if critique else None,
    )
    return {"draft": draft, "iteration": state["iteration"] + 1}


def critic_node(state: ResearchState) -> dict:
    return {"critique": review(state["topic"], state["draft"], state["notes"])}


def research_more_node(state: ResearchState) -> dict:
    extra = state["critique"]["extra_questions"][:3]  # limit extra work
    new_notes = [research(q) for q in extra]
    return {"notes": state["notes"] + new_notes}


# ---- The decision: where do we go after the Critic? ----

def route_after_critic(state: ResearchState) -> str:
    critique = state["critique"]
    if critique["verdict"] == "approved":
        return "end"
    if state["iteration"] >= MAX_DRAFTS:  # loop limit reached
        return "end"
    if critique["target"] == "researcher" and critique["extra_questions"]:
        return "research_more"
    return "write"


def build_graph():
    g = StateGraph(ResearchState)

    g.add_node("plan", plan_node)
    g.add_node("research", research_node)
    g.add_node("write", write_node)
    g.add_node("critic", critic_node)
    g.add_node("research_more", research_more_node)

    g.add_edge(START, "plan")
    g.add_edge("plan", "research")
    g.add_edge("research", "write")
    g.add_edge("write", "critic")
    g.add_conditional_edges(
        "critic",
        route_after_critic,
        {"write": "write", "research_more": "research_more", "end": END},
    )
    g.add_edge("research_more", "write")

    return g.compile()


def new_state(topic: str) -> ResearchState:
    return {
        "topic": topic,
        "sub_questions": [],
        "notes": [],
        "draft": "",
        "critique": None,
        "iteration": 0,
    }