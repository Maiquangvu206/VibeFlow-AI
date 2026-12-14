# M1 · Secure Foundation · 14/12/2026

**BLOCKED — chưa nghiệm thu M1.** M0 PASS ở 1754217, [CI 49299856633](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49299856633), commit nghiệm thu 46f6243. M1 kiểm tra cục bộ qua f12d1ce. Không dùng kết quả M0 để xác nhận M1. Chưa push hoặc triển khai M2.

## Thay đổi và bằng chứng

| Phạm vi | Commit | Bằng chứng và giới hạn |
|---|---|---|
| M1-01 DB | baa745a, 6d1818f | PASS Linux cho khởi tạo Alembic 001, mở lại SQLite, FK, rollback, ghi đồng thời, backup, phục hồi đích mới, từ chối schema khác hoặc ghi đè. Chưa có migration từ phiên bản phát hành trước. |
| M1-01 workspace | 2d6497e, 6d1818f | PASS Linux cho scope A/B, sai owner, traversal, ổ đĩa và ADS, symlink, hardlink, đổi thư mục gốc, kiểm tra blob và restore sang bản sao. Junction Windows NOT_RUN. |
| M1-02 rule và approval | 89cd295 | PASS test deny mặc định, conflict, hạn chế secret, network cần duyệt, tự duyệt, sai dự án, sai target, hết hạn, đổi version, replay. System, company, user, project, agent, task nằm trong policy.py. Tạo policy và approval qua dịch vụ nội bộ, chưa có trình sửa policy. |
| M1-03 audit | 89cd295, 5bc27e4 | PASS tìm theo project, phân trang, loại payload, phát hiện thay đổi bản ghi. ID event là correlation ID. Audit không bảo đảm chống xóa toàn bộ hoặc người toàn quyền. Thao tác quản trị thất bại trước khi có scope chưa có audit dự án. |
| M1-03 session và vault | 24bbf2a | PASS token sai, hết hạn, thu hồi và mô phỏng vault lỗi, không fallback. Driver OS có trong adapter. Đọc/ghi kho thật NOT_RUN. |
| M1-03 desktop | 5bc27e4 | PASS Linux binary PyInstaller, loopback, collision, phiên qua pipe, thu hồi, tắt qua EOF. Bridge Rust thực chạy với sidecar Linux độc lập. Tauri M1 chưa build tại local. |
| M1-04 sandbox | 4e245c0 | PASS deny OCI/VM khi chưa xác minh. Mock có kiểm tra network, mount, privileged. BLOCKED thực thi thật. Không có đường fallback host. |
| M1-05 tài nguyên và khôi phục | 4e245c0, f12d1ce | PASS test giới hạn, task lease, timeout, pause, hủy, cờ stop bền vững, mở lại DB và xác nhận resume. Mẫu host thật từ psutil. Tải vượt ngưỡng, hủy cây và crash lease dùng mô phỏng. Chưa cưỡng chế quota OS cho worker thật. |
| Security Center | 6e6b17d, f12d1ce | PASS build và jsdom, 10 mục vi/en/ja, test xóa dữ liệu hiển thị khi IPC thất bại. UI dùng dữ liệu snapshot, làm mới thủ công. Một project active. Quyền, vault và yêu cầu chờ là các màn hình xem. Chưa có quản trị khóa hoặc duyệt chi tiết từ UI. |
| CI | 40863b5 | PASS actionlint và rustfmt. Workflow M1 có native smoke cũ và bài Security Center với sidecar tự quản lý trong hồ sơ tạm. Chờ CI đúng SHA. |

## Kiểm thử cục bộ

Docker Linux x64 trên Windows, non-root, giới hạn tài nguyên, tắt mạng ngoài khi test, không publish port. Python 3.13.18, uv 0.9.17, SQLAlchemy 2.1.10, Alembic 1.20.1, keyring 25.7.0, psutil 7.2.2, Node 20.20.2, Rust 1.92.0. Không có API AI hoặc credential thật.

| Lệnh hoặc bài kiểm tra | Kết quả |
|---|---|
| python -m pytest -q | PASS 21/21, hai deprecation Starlette/httpx và OpenTelemetry |
| Ruff và mypy strict | PASS 23 file Python, mypy với platform win32 cũng được kiểm tra trước nhóm sửa cuối. Kiểm tra kiểu không tương đương runtime Windows. |
| python scripts/test_desktop_policy.py -v | PASS 2/2 CSP và quyền |
| rustc --edition 2021 --test bridge.rs | PASS 1/1, chặn operation tùy ý và newline |
| npm run lint, npm run typecheck, npm test, npm run build | PASS 3/3 Vitest và 34 module Vite |
| PyInstaller 6.17.0 onedir, python smoke.py và python managed_smoke.py | PASS, có cảnh báo optional hidden imports pysqlite2 và MySQLdb, dùng sqlite3 chuẩn. |
| Chương trình kiểm tra tạm thời biên dịch bridge.rs trong container, đặt cạnh thư mục vibeflow-api rồi chạy trong container Linux khác | PASS, Rust and Python IPC PASS cho status, initialize, stop, resume, revoke và từ chối sau revoke. Không chứa WebView. |
| npm audit gói registry công khai và pip-audit 2.10.0 trên dependency registry trong uv.lock | PASS không phát hiện. Kiểm tra lại toàn workspace trong CI. |
| Gitleaks 8.28.0 git --redact --log-opts=--all | PASS 28 commit qua f12d1ce, không phát hiện. |
| cargo audit M1, cargo clippy M1, upload artifact M1 | NOT_RUN tại local. |

## Ma trận chờ nghiệm thu

| Kiểm tra đúng revision M1 | Windows | Linux | macOS |
|---|---|---|---|
| Backend, frontend và sidecar riêng | NOT_RUN | PASS | NOT_RUN |
| Tauri release, WebView online/offline và managed | NOT_RUN | NOT_RUN | NOT_RUN |
| Thử credential store thật trong tài khoản thử | NOT_RUN | NOT_RUN | NOT_RUN |
| Sandbox thật cho workload | BLOCKED | BLOCKED | BLOCKED |

Không có test bị bỏ qua để lấy PASS. Nhánh junction chỉ chạy trên Windows, symlink chạy trên POSIX. Không gọi chức năng launch ứng dụng native từ host người dùng.

## Tái lập và điều kiện tiếp theo

1. Theo [README](../../README.md) trong VM riêng. Soát [ADR-010](../10-decisions.md), [kiến trúc](../02-architecture.md) và [threat model](../06-security.md). Chạy test và build sau khi khóa dependency. pytest dùng tmp_path, không dùng dữ liệu thật.
2. Để kiểm thử WebView, build Rust với --features smoke,tauri/custom-protocol sau web, chạy python backend/smoke.py --desktop rồi python backend/managed_smoke.py --desktop. Trên Linux dùng dbus-run-session -- xvfb-run -a trước từng lệnh. Kỳ vọng mã nội bộ 41, 42 và 43. Launcher Python trả 0 khi đạt.
3. Chủ repo quyết định push thủ công. Kiểm tra [workflow M1 Secure Foundation](../../.github/workflows/m0.yml) và bốn artifact m1 cho đúng SHA, kiểm tra Windows junction, quản trị qua pipe, xung đột cổng và tiến trình còn lại sau crash. Chưa có bằng chứng native M1 từ GitHub.
4. Cần môi trường OS thử được cấp quyền trước khi ghi/xóa dữ liệu thử trong vault thật. Cần phê duyệt riêng nếu muốn chạy thử sandbox thật với image, workspace và ngân sách xác định. Không yêu cầu key thật, quyền admin hoặc Docker socket cho worker.
5. Trước khi cho phép workload, xác minh chống đổi đường dẫn đồng thời, enforce quota, thu hồi process tree và chứng minh không rò rỉ. Không sử dụng dữ liệu khách hàng trước khi thử phục hồi DB kèm blob trên bản sao độc lập. Không tự động chuyển sang M2.
