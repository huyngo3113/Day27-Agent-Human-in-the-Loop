import streamlit as st

from graph import build_graph

st.set_page_config(page_title="HITL Churn Risk Agent", layout="centered")
st.title("Churn Risk Agent — Human-in-the-Loop")

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()

graph = st.session_state.graph

customer_id = st.text_input("Customer ID", value="CUST001")
reviewer_id = st.text_input("Reviewer ID", value="operator_01")

config = {"configurable": {"thread_id": customer_id}}

if st.button("Evaluate customer"):
    initial_state = {
        "customer_id": customer_id,
        "proposed_action": "",
        "confidence_score": 0.0,
        "reasoning": "",
        "human_decision": None,
        "reviewer_id": reviewer_id,
    }
    graph.invoke(initial_state, config)

snapshot = graph.get_state(config)

if snapshot.values.get("proposed_action"):
    st.subheader("Agent proposal")
    st.write(f"**Customer ID:** {snapshot.values['customer_id']}")
    st.write(f"**Proposed action:** {snapshot.values['proposed_action']}")
    st.write(f"**Confidence:** {snapshot.values['confidence_score']}")
    st.write(f"**Reasoning:** {snapshot.values['reasoning']}")

    is_pending = bool(snapshot.next)  # non-empty when interrupted before a node

    if is_pending:
        st.warning("High-risk action pending human review.")

        edited_action = st.text_input(
            "Edit proposed action (optional)",
            value=snapshot.values["proposed_action"],
        )

        col1, col2, col3 = st.columns(3)

        if col1.button("Approve"):
            graph.update_state(
                config,
                {"human_decision": "approve", "reviewer_id": reviewer_id},
            )
            graph.invoke(None, config)
            st.rerun()

        if col2.button("Reject"):
            graph.update_state(
                config,
                {"human_decision": "reject", "reviewer_id": reviewer_id},
            )
            graph.invoke(None, config)
            st.rerun()

        if col3.button("Edit & Approve"):
            graph.update_state(
                config,
                {
                    "proposed_action": edited_action,
                    "human_decision": "edit",
                    "reviewer_id": reviewer_id,
                },
            )
            graph.invoke(None, config)
            st.rerun()
    else:
        st.success("Action resolved (auto-executed or human-reviewed). Check audit_log.json.")

st.divider()
st.subheader("Audit log")
try:
    with open("audit_log.json", "r", encoding="utf-8") as f:
        st.json(f.read())
except FileNotFoundError:
    st.info("No audit entries yet.")
