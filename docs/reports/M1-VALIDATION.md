# M1 · Secure Foundation · 14/12/2026

**BLOCKED · chưa nghiệm thu M1.** M0 đã nghiệm thu. Cổng M1 theo [roadmap](../08-roadmap.md) yêu cầu cách ly, policy, phục hồi và từ chối chạy trên host. Chưa có bằng chứng native cho bản sửa mới, vault thật và tích hợp sandbox. Giữ nguyên Definition of Done. Chưa triển khai M2.

## Bằng chứng CI trước bản sửa

[Run 49307909465](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49307909465) tại 6ef3f8627cf4894324c630179172d0d2e8b6338f. Đã đối chiếu bước, log, mã kiểm thử và metadata artifact khác rỗng. Chưa giải nén artifact. Các bước SKIPPED chỉ là chuẩn bị môi trường của OS khác. Log không báo bỏ qua test.

| Runner | Compile Rust, build React và Tauri | pytest / Vitest / Rust | Sidecar, health và stop | WebView online, offline, Security Center managed và shutdown | Artifact |
|---|---|---|---|---|---|
| [Windows](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49307909465/job/151717263167) | PASS | PASS 21 / 3 / 1 | PASS | PASS | 16764285045 |
| [Ubuntu 24.04](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49307909465/job/151717263125) | PASS | PASS 21 / 3 / 1 | PASS | PASS | 16763107417 |
| [macOS](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49307909465/job/151717263279) | PASS | PASS 21 / 3 / 1 | PASS | PASS | 16760823996 |

pytest bao gồm migration 001, rollback, scope A/B, sai owner, policy, audit, phiên hết hạn và thu hồi, Stop qua restart. Windows thử junction, POSIX thử symlink. managed_smoke.py kiểm tra handshake, initialize, stop, từ chối sau revoke, xung đột port và thoát khi đóng pipe. Smoke không chứng minh mọi thao tác trên UI.

[Security](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49307909465/job/151717262438) PASS, artifact 16763196451. Gitleaks sạch, npm 0, pip-audit không phát hiện lỗ hổng đã biết, Cargo audit 378 dependency. Cảnh báo yanked pin-project-lite 0.2.16 khi cài công cụ cargo-audit 0.22.1 thuộc toolchain, lock của ứng dụng dùng 0.2.19. Theo dõi bản công cụ mới. pip-audit --no-deps phụ thuộc danh sách đầy đủ từ lock, chưa kiểm chứng nguồn gói bằng hash trong bước scan. Cảnh báo deprecation TestClient/httpx và telemetry cần theo dõi khi cập nhật. Windows copy thay hardlink ảnh hưởng thời gian cài.

## Blocker ban đầu và xử lý

| Vấn đề và nguyên nhân | Thay đổi và mức xác minh |
|---|---|
| Thiếu kết quả native và junction | PASS ở 6ef3f86 theo bảng trên. NOT_RUN trên mã mới. |
| Đổi cây sau khi kiểm tra đường dẫn | f04d078 giữ descriptor POSIX hoặc handle Windows, so danh tính file, từ chối redirect, hardlink, tên riêng tư và ghi đè. PASS Linux khi thay thư mục bằng symlink giữa kiểm tra và mở. Chưa bảo đảm trước cùng UID, mount cùng thiết bị hoặc đổi thư mục cha dữ liệu SQLite. |
| Approval cũ, tự duyệt, mở Stop sai chủ | 039d958 kiểm tra UUID, digest, TTL, phiên bản đang áp dụng và quyền chủ cài đặt. Resume hủy grant cũ trong scope. PASS Linux. Phiên pipe không xác minh lại người dùng OS. |
| Lỗi probe hoặc hủy, quota chỉ khai báo | f730a50 trả BLOCKED nếu probe lỗi, kiểm tra Stop còn hiệu lực khi hủy lỗi và cho phép thử hủy lại. Fake chỉ chứng minh contract. expire cần được gọi, chưa có scheduler cưỡng chế liên tục. |
| Provider OCI/VM chưa thực thi workload | fa4bdab PASS fixture Docker Linux riêng. Gateway sản phẩm vẫn BLOCKED, không fallback host. Chưa chứng minh cách ly workload, chặn đọc secret, quota và thu hồi cả cây qua gateway sau crash. |
| Backup SQLite thiếu blob | 0b84b10 PASS Linux. Sao lưu một project, xác minh DB bằng receipt lưu riêng, kiểm tra mọi blob, phục hồi sang đích mới ở trạng thái Stop và pause. Test sai owner, nhiều project, DB và blob bị sửa, đích tồn tại. Chưa thử mất máy thật. Xem [giới hạn](../02-architecture.md). |
| Vault thật chưa có tài khoản thử | NOT_RUN trên ba OS. Adapter không fallback plaintext. Chỉ kiểm tra contract, không ghi khóa thật. DB và backup không mã hóa, tên file không thay thế DLP. |
| Giới hạn mô hình tin cậy | Audit chưa có neo độc lập chống cắt đuôi hoặc tính lại hash. UI tin cậy, một project active, phê duyệt và vault chỉ xem. Chưa kiểm chứng chữ ký toàn bộ sidecar. |

## Hồi quy đến 0b84b10

| Kiểm tra | Windows | Linux Docker | macOS |
|---|---|---|---|
| Backend M0/M1, Ruff, mypy | NOT_RUN | PASS 27 test, 27 file typecheck | NOT_RUN |
| Biome, tsc, Vitest và Vite | NOT_RUN | PASS 3 test và build | NOT_RUN |
| Rust bridge, sidecar PyInstaller, health, stop, managed và IPC | NOT_RUN | PASS 1 Rust và smoke | NOT_RUN |
| Tauri release và runtime WebView mới | NOT_RUN | NOT_RUN | NOT_RUN |
| Vault native | NOT_RUN | NOT_RUN | NOT_RUN |
| Sandbox qua gateway với workload thật | BLOCKED | BLOCKED | BLOCKED |

FAIL ban đầu do dùng node_modules Windows thiếu Biome Linux và mypy không suy được kiểu hàng SQLite. PASS sau npm ci --ignore-scripts trong tmpfs và kiểm tra kiểu ở recovery.py. PyInstaller báo thiếu pysqlite2 và MySQLdb tùy chọn, smoke sử dụng sqlite3 thành công.

Kiểm tra local PASS actionlint, hai test CSP và capabilities, npm audit trên dependency công khai trong lock, pip-audit theo uv.lock và Gitleaks 8.28.0 --all --redact trên 34 commit đến 0b84b10. Cargo audit local NOT_RUN, Cargo.lock không đổi. Health công khai chỉ GET trên 127.0.0.1:8765, CORS chỉ cho origin dev loopback và hai origin Tauri. API quản trị qua pipe, session có TTL và revoke. Không cấp quyền shell cho WebView.

### Tái lập và điều kiện nghiệm thu

Trong runner tách biệt chạy [workflow](../../.github/workflows/m0.yml) với đúng SHA sau khi chủ repo push. Kiểm tra XML đủ 27 pytest, 3 Vitest, log Rust, sidecar, WebView managed và shutdown, bốn artifact, audit mới và junction với handle Windows. Thử vault ghi, đọc và xóa giá trị giả trong tài khoản dùng một lần trên từng OS. Kiểm tra khôi phục [theo kiến trúc](../02-architecture.md) trên bản sao độc lập.

Fixture dưới đây chỉ dùng khi có sẵn Docker Linux cgroup v2 và image đã xác minh. Chạy từ PowerShell ở gốc repo.

```powershell
Get-Content -Raw scripts/oci_fixture.py | docker run --rm --pull never -i --network none --read-only --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --memory 128m --memory-swap 128m --cpus 0.5 --pids-limit 16 --tmpfs /tmp:rw,noexec,nosuid,nodev,size=8m python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 python -I -
```

PASS UID 1000, root chỉ đọc, không capability, no-new-privileges, chỉ loopback, không mount host hay socket. Đọc cgroup thực CPU 0,5, RAM 128 MiB, PID 16 và tmpfs 8 MiB. Timeout 0,3 giây và SIGTERM dừng nhóm cha/con thử. Chưa thử tải vượt hạn mức. Trước khi nghiệm thu cần xác minh provider cô lập qua gateway bằng fixture lành tính, không secret thật, chỉ workspace thử, kiểm tra quota, từ chối mạng, timeout, Stop và thu hồi sau crash. Không mở quyền host để chạy thử.

---

## Hồ sơ lịch sử trước CI tại f12d1ce

Các trạng thái và hướng dẫn chờ CI bên dưới là ghi nhận cũ. Dùng các bảng trên cho quyết định hiện tại.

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
