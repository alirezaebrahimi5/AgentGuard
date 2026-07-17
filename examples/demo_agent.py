"""End-to-end demo: instrument a toy agent, record runs, and replay one.

Prereqs:
    1. Start the backend:  cd backend && uvicorn app.main:app --reload
    2. In another shell:   python examples/demo_agent.py

Uses the seeded demo API key. No LLM keys required — the "agent" is a stub.
"""

from __future__ import annotations

import os

import agentguard
from agentguard import Policy, secure_agent, track_tool

agentguard.configure(
    api_key=os.getenv("AGENTGUARD_API_KEY", "agk_demo_local_key"),
    api_url=os.getenv("AGENTGUARD_API_URL", "http://localhost:8000"),
)


@secure_agent(
    policies=[Policy.no_pii(), Policy.max_tool_calls(3), Policy.cost_guard(max_usd=0.50)],
    agent_name="demo-research-agent",
    model="gpt-4o-mini",
    block=False,  # warn but don't crash the demo
)
def research_agent(question: str) -> str:
    with track_tool("web_search", query=question):
        pass
    with track_tool("summarizer"):
        pass
    return f"Here is a concise answer to: {question}"


@secure_agent(policies=[Policy.no_pii()], agent_name="leaky-agent", block=False)
def leaky_agent(question: str) -> str:
    return "Sure — email the report to alice@example.com and call 415-555-0199."


def ensure_server_policies() -> None:
    """Register policies on the backend so server-side evaluation is meaningful.

    SDK-local policies (in the decorator) enforce in-process; the backend evaluates
    the policies registered for your account. Register both for full coverage.
    """
    client = agentguard.get_client()
    existing = {p["type"] for p in client.list_policies()}
    for policy in [Policy.no_pii(), Policy.max_tool_calls(3), Policy.cost_guard(max_usd=0.50)]:
        if policy.type not in existing:
            client.create_policy(policy.to_dict())


def main() -> None:
    client = agentguard.get_client()
    print("Backend:", client.ping())
    ensure_server_policies()

    print("\n1) Clean run:")
    print("  ->", research_agent("What is retrieval-augmented generation?"))

    print("\n2) Policy-violating run (PII leak):")
    print("  ->", leaky_agent("How do I share the report?"))

    runs = client.list_runs(limit=5)
    print(f"\n3) Recent runs ({runs['total']} total):")
    for r in runs["items"]:
        flag = "OK " if r["policy_passed"] else "BLOCKED"
        print(f"  [{flag}] {r['id']}  status={r['status']}  violations={r['violation_count']}")

    if runs["items"]:
        latest = runs["items"][0]["id"]
        print(f"\n4) Replaying {latest} with new_model=gpt-4o:")
        result = agentguard.replay(latest, new_model="gpt-4o")
        print("  diffs:", [d["field"] for d in result["diffs"]])


if __name__ == "__main__":
    main()
