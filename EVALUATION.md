# Evaluation Report

## Phạm vi test

Test thực hiện bằng script Python gọi trực tiếp `build_graph()` (không qua
UI), cover đủ 3 rule trong `route_action` + 5 mock customer.

### Unit test route_action (input giả lập trực tiếp, không cần state đầy đủ)

| Input | Expected | Kết quả |
|---|---|---|
| `increase_credit_limit`, confidence 0.99 | `execute_high_risk_action` (hard rule override, confidence không được bypass) | PASS |
| `send_email`, confidence 0.90 | `execute_low_risk_action` (auto-execute) | PASS |
| `send_email`, confidence 0.82 | `execute_high_risk_action` (escalate vì dưới threshold 0.85) | PASS |

### End-to-end 5 customer (evaluate_customer -> route -> interrupt/execute)

| Customer | churn_probability | proposed_action | confidence | Kết quả route |
|---|---|---|---|---|
| CUST001 | 0.81 | increase_credit_limit | 0.96 | PENDING (interrupt trước execute_high_risk_action) |
| CUST002 | 0.35 | send_email | 0.90 | auto-done (execute_low_risk_action) |
| CUST003 | 0.70 | increase_credit_limit | 0.96 | PENDING |
| CUST004 | 0.20 | send_email | 0.90 | auto-done |
| CUST005 | 0.60 | send_email | 0.82 | PENDING (escalate, dưới threshold dù low-risk) |

Với 2 case PENDING đã test resume: `update_state(..., {"human_decision":
"approve"})` rồi `invoke(None, config)` — graph resume đúng, `next` rỗng
sau đó, audit entry được ghi với `decision: "approve"`.

### Audit log

Sau đợt test, `audit_log.json` có đủ 5 entry tương ứng, không entry nào bị
mất hay bị ghi đè (đọc — append — ghi lại toàn bộ list mỗi lần). File được
reset về `[]` trước khi commit lên repo để không mang dữ liệu test rác.

### Chưa test

- Chưa click thủ công trên Streamlit UI thật (`streamlit run app.py`) —
  logic Approve/Reject/Edit trong `app.py` gọi đúng `update_state` +
  `invoke(None, config)` giống hệt script test đã pass, nhưng chưa xác nhận
  bằng mắt trên browser.
- Nhánh **Reject** và **Edit** chưa chạy qua test script này (mới test
  Approve) — logic trong `execute_high_risk_action` xử lý cả 3 decision
  (`approve`/`edit` → thực thi, còn lại → abort) nhưng nên bổ sung test cho
  đủ 2 nhánh còn lại nếu cần độ tin cậy cao hơn.

## Tự đánh giá theo checklist bài Lab 27

| Hạng mục | Trạng thái |
|---|---|
| GraphState đủ 5 field | Đạt |
| AuditEntry đủ 6 field | Đạt |
| evaluate_customer trả proposed_action/confidence/reasoning | Đạt |
| route_action: Policy Override, Auto-Execute, Escalate | Đạt, có unit test |
| MemorySaver + interrupt_before | Đạt, có test resume |
| Streamlit UI: hiện proposal + Approve/Reject/Edit | Đạt (code), chưa test tay trên browser |
| Audit log append-only, không overwrite | Đạt, verify bằng test thực tế |
| README (cài đặt, chạy, threshold, hard rule, audit location) | Đạt |
| Reflection Questions | Đạt, xem [REFLECTION.md](REFLECTION.md) |
| Không lộ secret/credential | Đạt (repo chỉ có code + mock data) |

**Điểm tự đánh giá: ~9/10.** Trừ điểm vì chưa xác nhận UI bằng thao tác tay
thật trên browser và chưa có automated test cho nhánh Reject/Edit.
