# Threat model và sandbox
Tài sản: host, dữ liệu cá nhân, source, secret, baseline, quyền remote. Đối thủ/nguồn lỗi: code AI, dependency độc hại, prompt injection từ repo/tài liệu, plugin, thiết bị bị chiếm, provider không tin cậy. Không coi AI là ranh giới bảo mật.

| Threat | Control | Test bắt buộc |
|---|---|---|
| Path traversal/symlink | canonical path, no-follow hoặc handle an toàn, workspace allowlist | ../, symlink/junction escape |
| Host execution | sandbox bắt buộc, non-root, no privileged/socket/host mounts | yêu cầu shell host bị chặn |
| Secret exfiltration | keyring, broker riêng, redact, egress policy | secret không xuất hiện trong prompt/log |
| Dependency độc hại | lockfile, registry allowlist, scan, network off khi test | cài package ngoài policy bị chặn |
| Cross-project leak | scope authorization, workspace riêng, context reset | truy cập ID dự án khác bị từ chối |
| Prompt injection | tài liệu là dữ liệu, tool schema và policy gate | tài liệu yêu cầu đọc home bị chặn |
| Remote hijack | TLS, pairing một lần, session expiry/revoke, CSRF/origin | replay token hết hạn bị chặn |
| Resource exhaustion | CPU/RAM/PID/time/disk budget, queue limits | task vô hạn bị kill |

## Execution contract
Gateway nhận typed tool request, kiểm tra project/task/lease/policy/approval, tạo sandbox từ image đã xác minh. Chỉ mount workspace cần thiết, không mount home, keyring, docker socket; drop capabilities, no-new-privileges, non-root, read-only rootfs nếu khả thi; giới hạn PID, CPU, RAM, thời gian, disk theo khả năng nền tảng. Network deny mặc định, dependency fetch là bước riêng có allowlist và consent. Không truyền secret provider vào container. Thu output giới hạn, scan artifact, audit. Không có sandbox đạt yêu cầu => fail closed, chỉ tư vấn. Docker không bảo đảm cách ly tuyệt đối; VM adapter cho workload rủi ro cao. Git hooks, filters, submodules, build scripts và archive extraction đều là dữ liệu/mã không tin cậy; không chạy trên host.
## Quyền
Tự động: đọc workspace, đề xuất patch, test sandbox, commit được policy cho phép. Cần approval: gửi dữ liệu cloud theo phạm vi, thay đổi baseline, push/deploy, bật remote, xóa dự án, cài thành phần hệ thống. Cấm: quyền admin cho agent, sửa OS, đọc dữ liệu cá nhân, tắt antivirus, vượt quota, tự chuyển trả phí. Approval gắn action hash, actor, expiry, single-use khi cần.
## Emergency stop
Persist stop flag trước, ngừng dispatch, revoke lease, hủy request có thể hủy, terminate sandbox/process tree, đối soát trạng thái. Không hứa rollback side effect đã xảy ra. Resume cần người dùng xác nhận. Không tự bật lại sau restart.
## Privacy
Cloud API có thể nhận code/tài liệu đã lọc; hiển thị provider và phạm vi dữ liệu, consent trước gửi. Telemetry off. Không upload crash log tự động. Quét Gitleaks/OSV/Trivy/Semgrep theo môi trường; scanner không thay thế isolation. Plugin mặc định tắt, không chạy code tùy ý trong core; MVP chỉ adapter tin cậy được cài có chủ đích.
