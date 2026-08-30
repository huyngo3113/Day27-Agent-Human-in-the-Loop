# Reflection Questions

## Câu 1 — interrupt_before hay interrupt_after?

Dùng `interrupt_after=["generate_email"]`, không phải `interrupt_before`.

Mục tiêu là để người rewrite email đã được generate, tức cần email đã tồn
tại trong state trước khi con người thấy nó. `interrupt_before` dừng
**trước** khi node chạy, node generate_email chưa chạy thì chưa có nội dung
gì để sửa. `interrupt_after` dừng **sau** khi node generate_email chạy
xong, state đã có email draft, con người mới rewrite được rồi mới cho graph
đi tiếp sang node routing kế tiếp.

Ngược lại, `interrupt_before` đúng cho trường hợp của bài (chặn
`execute_high_risk_action`) vì mục tiêu là ngăn action **chưa xảy ra** side
effect nào cả, không phải sửa kết quả của nó.

## Câu 2 — Chống Alert Fatigue khi 500 email/ngày bị kẹt ở 0.82

Vấn đề gốc: threshold cứng 0.85 tạo ra cliff, một agent hơi thiếu tự tin
(0.82) bị đối xử y hệt agent rất kém tự tin (0.30), reviewer phải xử lý
khối lượng review giống hệt trường hợp thật sự rủi ro. Cách xử lý:

- **Batch review thay vì review từng cái**: gom toàn bộ `send_email` pending
  trong ngày thành 1 danh sách, cho reviewer approve hàng loạt (bulk
  approve) thay vì click Approve 500 lần trên 500 màn hình riêng.
- **Risk-tiered threshold cho từng loại action**: `send_email` là action
  reversible, rủi ro thấp hơn hẳn `increase_credit_limit` — threshold review
  của nó nên thấp hơn (vd 0.75) hoặc bỏ hẳn review bắt buộc, chỉ log lại
  audit và cho phép reviewer sample-check ngẫu nhiên thay vì review 100%.
- **Sampling thay vì toàn bộ**: chỉ đẩy lên review N% ngẫu nhiên (vd 10%)
  các case biên (0.80–0.85) để đo lường độ chính xác của agent theo thời
  gian, không bắt review hết.
- **Calibrate lại agent/threshold**: nếu phần lớn action bị kẹt sát ngay
  dưới ngưỡng, đó là dấu hiệu threshold đặt sai hoặc agent bị underconfident
  có hệ thống — nên đo lại bằng dữ liệu approve/reject thực tế (xem câu 3)
  rồi dịch ngưỡng, không nên giữ nguyên 0.85 cố định mãi.
- **Auto-escalate theo priority, không theo volume**: chỉ escalate email có
  nội dung/khách hàng đặc biệt (VIP, khiếu nại, số tiền lớn...), còn lại
  auto-execute có audit log để hậu kiểm.

## Câu 3 — Vì sao không nên tin confidence LLM tự báo, và cách calibrate

Confidence agent tự báo (self-reported confidence) là một con số agent
**tự đánh giá độ chắc chắn của chính nó**, không phải xác suất được đo bằng
dữ liệu thực tế. LLM thường overconfident có hệ thống — nó có thể rất "tự
tin" (0.95) về một suy luận sai vì cách nó tạo ra số điểm này không hề gắn
với accuracy lịch sử, mà gắn với "câu trả lời nghe có vẻ chắc chắn". Trường
hợp trong câu hỏi — agent luôn báo 0.95 khi đề xuất `increase_credit_limit`
nhưng lại hay sai về thu nhập thực — là ví dụ điển hình: confidence cao
không tương quan với correctness thực tế, nếu để routing tin hoàn toàn vào
số này thì action rủi ro cao (thay đổi hạn mức tín dụng dựa trên thu nhập
sai) có thể bị auto-execute nhầm.

Cách calibrate trước bước routing:

1. **Verify input data trước khi cho agent reason**: nếu agent dựa vào thu
   nhập khách hàng, số đó nên lấy từ core banking / KYC record đã verify,
   không phải để LLM tự suy đoán hay agent tự "nhớ" — giảm nguồn sai gốc.
2. **Calibration curve thực nghiệm (temperature scaling / Platt scaling)**:
   thu thập lịch sử (confidence agent báo, kết quả review đúng/sai của con
   người) rồi fit một hàm ánh xạ confidence thô sang confidence đã hiệu
   chỉnh, thay vì dùng thẳng con số agent trả về.
3. **Ensemble / cross-check**: chạy lại đánh giá bằng một model hoặc rule
   engine độc lập thứ hai (vd kiểm tra thu nhập khai báo với dữ liệu core
   banking), nếu hai nguồn lệch nhau nhiều thì hạ confidence xuống bất kể
   agent tự báo bao nhiêu.
4. **Policy override luôn thắng confidence** (đã áp dụng trong Lab này):
   với action rủi ro cao như `increase_credit_limit`, không để confidence
   quyết định route dù đã calibrate — luôn bắt buộc human review, vì hậu
   quả sai quá lớn để chấp nhận rủi ro dù nhỏ.
