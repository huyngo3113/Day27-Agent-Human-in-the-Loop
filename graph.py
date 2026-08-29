import json
import os
from datetime import datetime, timezone
from typing import TypedDict, Optional

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from models import AuditEntry

AUDIT_LOG_PATH = os.path.join(os.path.dirname(__file__), "audit_log.json")
AGENT_ID = "churn-risk-agent"
CONFIDENCE_THRESHOLD = 0.85


class GraphState(TypedDict):
    customer_id: str
    proposed_action: str
    confidence_score: float
    reasoning: str
    human_decision: Optional[str]
    reviewer_id: Optional[str]


# Mock customer profiles keyed by customer_id. Real system would call an LLM here.
MOCK_CUSTOMERS = {
    "CUST001": {"churn_probability": 0.81, "toi": 12_000_000},
    "CUST002": {"churn_probability": 0.35, "toi": 4_000_000},
}
DEFAULT_CUSTOMER = {"churn_probability": 0.5, "toi": 6_000_000}


def append_audit_entry(entry: AuditEntry) -> None:
    entries = []
    if os.path.exists(AUDIT_LOG_PATH):
        with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if content:
                entries = json.loads(content)
    entries.append(json.loads(entry.model_dump_json()))
    with open(AUDIT_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def evaluate_customer(state: GraphState) -> dict:
    profile = MOCK_CUSTOMERS.get(state["customer_id"], DEFAULT_CUSTOMER)
    churn = profile["churn_probability"]

    if churn >= 0.7:
        proposed_action = "increase_credit_limit"
        confidence_score = 0.96
        reasoning = (
            f"Customer has high churn probability ({churn}). "
            "Increasing credit limit may improve retention."
        )
    else:
        proposed_action = "send_email"
        confidence_score = 0.90 if churn < 0.5 else 0.82
        reasoning = (
            f"Customer has churn probability {churn}. "
            "Retention email is sufficient, no high-risk financial action needed."
        )

    return {
        "proposed_action": proposed_action,
        "confidence_score": confidence_score,
        "reasoning": reasoning,
    }


def route_action(state: GraphState) -> str:
    # Rule 1 - Policy Override: high-risk action always needs human review,
    # confidence score cannot bypass this.
    if state["proposed_action"] == "increase_credit_limit":
        return "execute_high_risk_action"

    # Rule 2 - Auto-Execute for confident low-risk actions.
    if state["confidence_score"] >= CONFIDENCE_THRESHOLD:
        return "execute_low_risk_action"

    # Rule 3 - Escalate low-confidence actions to human review.
    return "execute_high_risk_action"


def execute_low_risk_action(state: GraphState) -> dict:
    # Auto-executed, no human in the loop for this branch.
    append_audit_entry(
        AuditEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent_id=AGENT_ID,
            action=state["proposed_action"],
            confidence=state["confidence_score"],
            reviewer_id="system",
            decision="auto_approve",
        )
    )
    return {}


def execute_high_risk_action(state: GraphState) -> dict:
    decision = state.get("human_decision") or "reject"
    reviewer_id = state.get("reviewer_id") or "unknown"

    append_audit_entry(
        AuditEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent_id=AGENT_ID,
            action=state["proposed_action"],
            confidence=state["confidence_score"],
            reviewer_id=reviewer_id,
            decision=decision,
        )
    )

    if decision in ("approve", "edit"):
        return {}
    # reject -> abort, no state change beyond the audit entry already written
    return {}


def build_graph():
    builder = StateGraph(GraphState)
    builder.add_node("evaluate_customer", evaluate_customer)
    builder.add_node("execute_low_risk_action", execute_low_risk_action)
    builder.add_node("execute_high_risk_action", execute_high_risk_action)

    builder.set_entry_point("evaluate_customer")
    builder.add_conditional_edges(
        "evaluate_customer",
        route_action,
        {
            "execute_low_risk_action": "execute_low_risk_action",
            "execute_high_risk_action": "execute_high_risk_action",
        },
    )
    builder.add_edge("execute_low_risk_action", END)
    builder.add_edge("execute_high_risk_action", END)

    memory = MemorySaver()
    return builder.compile(
        checkpointer=memory,
        interrupt_before=["execute_high_risk_action"],
    )
