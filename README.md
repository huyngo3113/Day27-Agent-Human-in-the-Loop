# Day27 — Agent Human-in-the-Loop (HITL)

LangGraph workflow đánh giá churn risk khách hàng, kết hợp confidence
routing, hard policy rule và human approval qua Streamlit.

## Cài dependency

```
pip install -r requirements.txt
```

## Chạy LangGraph workflow (test nhanh, không UI)

```python
from graph import build_graph

graph = build_graph()
config = {"configurable": {"thread_id": "CUST001"}}
graph.invoke(
    {
        "customer_id": "CUST001",
        "proposed_action": "",
        "confidence_score": 0.0,
        "reasoning": "",
        "human_decision": None,
        "reviewer_id": "operator_01",
    },
    config,
)
print(graph.get_state(config))
```

## Chạy Streamlit UI

```
streamlit run app.py
```

Nhập Customer ID, bấm **Evaluate customer**. Nếu action là low-risk và
confidence đủ cao, action tự chạy (auto-execute). Nếu bị escalate, action
card hiện ra với 3 nút: **Approve**, **Reject**, **Edit & Approve**.

## Confidence threshold

`CONFIDENCE_THRESHOLD = 0.85` (định nghĩa trong `graph.py`).

- `confidence_score >= 0.85` và action low-risk → auto-execute.
- `confidence_score < 0.85` → escalate, chờ human review.

## Hard policy rule

`proposed_action == "increase_credit_limit"` luôn luôn route tới
`execute_high_risk_action` và bị `interrupt_before` chặn lại để chờ người
duyệt, bất kể `confidence_score` bằng bao nhiêu. Rule này được kiểm tra
trước threshold, confidence không override được.

## Approve / Reject / Edit

Khi graph dừng trước `execute_high_risk_action`:

- **Approve** — `graph.update_state(config, {"human_decision": "approve", ...})`
  rồi `graph.invoke(None, config)` để resume, action được thực thi.
- **Reject** — decision `"reject"`, resume graph, action bị abort (không có
  side effect ngoài audit entry).
- **Edit & Approve** — cập nhật `proposed_action` bằng giá trị người dùng
  sửa trong ô input, đồng thời set decision `"edit"`, resume graph, action
  đã sửa được thực thi.

Mỗi lần resume dùng `thread_id = customer_id` để `MemorySaver` khôi phục
đúng state đã lưu.

## Audit log

Lưu tại [audit_log.json](audit_log.json) (append-only, đọc — nối — ghi lại
toàn bộ list mỗi lần, không overwrite lịch sử cũ). Mỗi entry là một
`AuditEntry` (`models.py`): `timestamp`, `agent_id`, `action`, `confidence`,
`reviewer_id`, `decision`.

Trong production nên thay bằng append-only database (vd. PostgreSQL) thay
vì file JSON cục bộ.

## Reflection & Evaluation

- Trả lời 3 câu hỏi suy ngẫm cuối bài: [REFLECTION.md](REFLECTION.md)
- Kết quả test, checklist tự đánh giá: [EVALUATION.md](EVALUATION.md)
