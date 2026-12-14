# Hướng dẫn bắt buộc cho coding agent
## Nguồn sự thật
Đọc docs/00-baseline.md đến docs/10-decisions.md. Baseline là yêu cầu sản phẩm; ADR và đặc tả chi tiết là đề xuất kỹ thuật. Khi mâu thuẫn, dừng phần việc liên quan và ghi câu hỏi vào docs/10-decisions.md. Không tự mở rộng phạm vi.

## Quy trình mỗi task
- Kiểm tra git status, đọc mã hiện có, xác định milestone và mã yêu cầu. Không xóa thay đổi của người dùng.
- Lập kế hoạch ngắn, nêu file dự kiến sửa, rủi ro và test. Triển khai lát cắt nhỏ chạy được.
- Viết test cho hành vi mới, chạy lint/typecheck/test phù hợp. Không tuyên bố test pass nếu chưa chạy.
- Cập nhật tài liệu và docs/PROGRESS.md: task, kết quả lệnh, hạn chế, bước tiếp theo.
- Commit thay đổi thực tế theo nhóm chức năng nếu được phép; không tạo commit rỗng, giả lịch sử hoặc tự push. Không force push/reset phá hủy.

## Git convention của repository VibeFlow (không áp đặt cho dự án khách hàng)
`type(scope): mô tả tiếng Việt` với type feat, fix, docs, test, refactor, chore, build, ci, perf, style. Ví dụ `feat(project): bổ sung lưu hồ sơ dự án`. Mỗi commit có một mục đích; test đi cùng chức năng. Không đưa secret, dữ liệu khách hàng, model, database, log thật lên Git.

## Ràng buộc kỹ thuật
- Windows/Linux/macOS; dùng adapter cho filesystem, process, credential store và sandbox.
- TypeScript strict, Python type hints, Pydantic ở biên API; migration có kiểm thử.
- Không hard-code provider/model, đường dẫn máy cá nhân hoặc ngôn ngữ UI. Dùng i18n vi/en/ja.
- Mọi truy vấn dữ liệu dự án phải có project_id và kiểm tra quyền; mọi tool call đi qua gateway xác định bằng code.
- Không chạy code sinh bởi AI trên host; không cấp Docker socket, privileged container, host network hoặc mount home. Sandbox không khả dụng => chỉ tư vấn/đề xuất patch.
- Không tự cài phần mềm hệ thống, sửa firewall, bật remote, gửi dữ liệu ra API, push/deploy hoặc dùng API trả phí.
- Dùng fake provider và fake executor cho test; phân biệt rõ mô phỏng với hoạt động thật.
- Không ghi API key vào log, prompt, database hoặc file cấu hình xuất khẩu.

## Definition of Done
Có tiêu chí nghiệm thu, test thực tế hoặc lý do chưa chạy, không có lỗi nghiêm trọng đã biết, cập nhật tài liệu, diff được review. Không đánh dấu milestone hoàn tất nếu còn blocker. Dừng ở cổng nghiệm thu mỗi milestone.
