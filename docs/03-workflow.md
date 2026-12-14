# Vòng đời dự án và AI orchestration
## State machine
Project: draft → discovery → feasibility → awaiting_approval → planned → active → review → delivered → accepted. Nhánh paused, blocked, rejected, archived. Chỉ approval hợp lệ mới chuyển planned. Change request độc lập: submitted → assessing → proposed → approved/rejected/deferred → applied. Áp dụng baseline mới bằng transaction; task bị ảnh hưởng được đánh dấu stale, không merge kết quả cũ khi chưa review.
Task: queued → leased → running → reviewing → passed → done; nhánh retry_wait, blocked, failed, cancelled. Lease có heartbeat/expiry; retry giới hạn và exponential backoff có jitter. Sau crash đối soát artifact/commit trước khi chạy lại. Không giả định exactly-once với side effect ngoài DB.

## Vai trò
Director phân bổ slot theo ưu tiên, fairness và quota; PM quyết định kế hoạch trong baseline; BA/Architect/Developer/Tester/Reviewer là role logic tạo theo nhu cầu. Agent không được tự tăng quyền. Member có capability, provider/model, task lease, context budget. Chuyển dự án phải xóa context phiên cũ. Reviewer độc lập về phiên và không tự duyệt kết quả mình tạo.

## Hợp đồng kết quả PM
JSON có schema_version, project_id, baseline_id, verdict (accept/conditional/clarify/alternative/defer/reject), rationale, assumptions, questions, risks, proposed_scope, acceptance_criteria, estimated_resources. Kết quả không hợp lệ retry hữu hạn rồi blocked. Không tự suy diễn approval từ câu chat mơ hồ.
## Task contract
Task có id, project_id, requirement_version_ids, policy_version_id, dependencies, role, allowed_paths, allowed_tools, acceptance_checks, resource_budget, retry_limit. Kết quả gồm patch/artifacts, test evidence, warnings, status, usage. Scheduler kiểm tra DAG không chu trình, dependency đã đạt, lease và quota trước dispatch.
## Router
Lọc model theo capability, consent, free-only allowlist và quota; chọn theo availability/latency. 429: tôn trọng Retry-After; 401/403: disable đến khi sửa cấu hình; lỗi tạm thời retry hữu hạn; hết quota chuyển provider được phép hoặc local hoặc chờ. Không vượt giới hạn nhà cung cấp. Không chuyển dữ liệu sang provider mới nếu chưa được phép.
## Git và bàn giao
Mỗi task có branch/worktree hoặc bản sao cách ly; kiểm tra diff, test, review, merge có kiểm soát; conflict chuyển PM. Không reset phá hủy thay đổi người dùng. Bàn giao gắn commit SHA, baseline, policy, báo cáo test và known issues. Khách hàng nghiệm thu riêng.
