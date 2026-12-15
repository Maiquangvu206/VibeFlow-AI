# Nhật ký triển khai
14/12/2026 · M0 PASS tại 1754217. Xem các mục cuối cho trạng thái hiện hành. Xem git log --oneline để đối chiếu từng nhóm file.

| Task | Status | Evidence | Blocker |
|---|---|---|---|
| M0-01 | đã khóa | ADR-009, npm install --ignore-scripts, uv lock, cargo generate-lockfile đạt trong Linux | Xác minh native qua CI |
| M0-02 | đạt Linux | backend/vibeflow/api.py, sidecar.py, tests. Ruff, mypy, pytest 2/2, --check đạt | 2 cảnh báo deprecation Starlette/httpx và OpenTelemetry. Xem M0-05 về đóng gói |
| M0-03 | web đạt | apps/web, packages, apps/desktop. npm run lint, typecheck, npm test 2/2 và npm run build đạt sau sửa effect | Chờ Tauri native và kiểm tra kết nối thực |
| M0-04 | đạt Linux | backend/vibeflow/adapters.py và tests/test_adapters.py. Ruff, mypy 6 file, pytest 4/4 | Chỉ mô phỏng FR-08/10, mặc định deny |
| M0-05 | chờ CI | README, .github/workflows/m0.yml. actionlint 1.7.12 đạt. PyInstaller onedir và binary --check trả ok trên Linux sau khi bổ sung objdump và objcopy vào image Python | Chưa xác minh native ba OS, xem dưới |

Mỗi phiên cập nhật: ngày, task ID, file, test command/result, commit SHA nếu có, hạn chế và bước tiếp theo.

## Bằng chứng và giới hạn
- M0-01 2e54790, M0-02 56dbad0, M0-03 e175af7, M0-04 168b132. Tra SHA M0-05 bằng git log -1 -- .github/workflows/m0.yml.
- FR-18 mới có shell và workflow. Linux x64 trong Docker trên Windows, Node 20.20.2, Python 3.13.18, Rust 1.92.0. Test không mạng, non-root, không mở cổng. Health qua ASGI, UI qua jsdom và fetch giả. Chưa đo kết nối WebView thật.
- cargo metadata --no-deps --offline --locked đạt. Image rust slim thiếu pkg-config, chưa xác minh WebKitGTK và chưa build Tauri. CI chọn Node 24, chưa chạy GitHub Actions. Không có runner macOS hoặc Windows cách ly trong phiên.
- git diff --check đạt. git grep không thấy mẫu private key, token GitHub, sk- hoặc URL chứa mật khẩu đã kiểm tra. Chưa quét chuyên dụng hay đánh giá CVE.
- Trước nghiệm thu cần kết quả build desktop, sidecar và smoke trên cả ba OS, kiểm tra trạng thái khi dừng dịch vụ, chốt câu hỏi ADR-009. Sau nghiệm thu mới đề xuất M1-01 (SQLite, scope dự án, backup).

## M0.1 · 14/12/2026

- ADR-009 đã chốt, thay câu hỏi tại M0. git status sạch lúc bắt đầu ở c3aba14. Đã đối chiếu roadmap và lịch sử, chờ smoke.

- Smoke Linux x64 trong Docker --network none với PyInstaller, python smoke.py PASS cho HTTP, dừng và đóng listener. Ruff, mypy 7 file, pytest 4/4 PASS. Feature smoke còn chờ native.

- npm audit trên gói công khai từ 5 còn 1 moderate i18next. esbuild 0.28.2 trong khoảng Vite hỗ trợ. npm run lint, typecheck, npm test và build PASS. pip-audit báo PYSEC-2026-1845. Chưa nâng major.

- actionlint 1.7.12 PASS. python scripts/test_desktop_policy.py -v PASS 2/2. Gitleaks 8.28.0 PASS qua 4b26e45. Chờ GitHub Actions cho M0.1 và cargo audit.

- Báo cáo docs/reports/M0-VALIDATION.md. Run 49292593753 của c3aba14 build release và sidecar --check PASS cả ba OS. Gitleaks 10 commit PASS qua 81f4311. M0.1 BLOCKED do thiếu runtime WebView, CI revision mới và audit chưa sạch. Không sang M1.

## M0.2 · 14/12/2026

- i18next 26.7.2 và pytest 9.0.3. npm audit gói công khai và pip-audit uv.lock PASS. Linux cách ly PASS lint, typecheck, pytest 4/4, Vitest 2/2, policy 2/2, Vite, PyInstaller và smoke HTTP. Còn 2 cảnh báo deprecation.

- LICENSE lấy từ Apache, README đã đối chiếu. git check-ignore kiểm tra 10 đường dẫn, .env.example vẫn được phép. Gitleaks 11 commit đầu PASS. Kiểm tra tên file và nội dung các revision không phát hiện dữ liệu nhạy cảm theo mẫu. Metadata Git chứa email tác giả.

- actionlint 1.7.12 PASS, tạo JUnit pytest và Vitest trong Linux PASS. CI chỉ đọc, giới hạn job 45/25 phút, giữ báo cáo 7 ngày. Chờ xác minh upload trên GitHub. Run 49295391909 của 51c519e xác nhận Gitleaks và cargo audit PASS, npm và pip FAIL với phiên bản cũ.

- Báo cáo M0.2 cập nhật sau c10e40d, cbf3f3d, d7ba31d. npm ci sạch PASS, uv export và pip-audit PASS, Gitleaks 14 commit trước báo cáo PASS. main dự kiến đi trước origin/main 4 commit gồm báo cáo. Chờ push thủ công và CI đúng SHA. Vẫn dừng ở M0.

## M0 · Sửa lỗi CI Windows sau eb8df66 · 14/12/2026

- Job 151677696244 bước 13 FAIL do TimeoutError khi kiểm tra cổng trước Popen. Tách kiểm tra cổng và HTTP. Docker Linux PASS Ruff, mypy 8 file, pytest 8/8, policy 2/2, PyInstaller và smoke hai lần. mypy --platform win32 PASS. Chưa chạy native Windows mới.

- Đối chiếu release và action.yml, ghim checkout v7.0.1, setup-node v7.2.0, setup-python v7.1.0. upload-artifact v7.0.2 đã chạy Node 24. actionlint PASS. Xem docs/reports/M0-VALIDATION.md. Chờ chạy lại đủ 4 job sau push thủ công, chưa sang M1.

## Nghiệm thu cuối M0

- 1754217, CI 49299856633 PASS 4/4, kiểm tra log WebView, sidecar và metadata 4 artifact. SKIPPED chỉ bước khác OS. Đạt DoD M0, chuyển M1 theo yêu cầu.

## M1 · 14/12/2026

- M1-01 Store và migration 001. pytest 10/10, Ruff và mypy 11 file PASS Linux. SQLite backup API, restore sang file mới. Chờ thử native và workspace.

- M1-01 workspace. Linux pytest 11/11, Ruff, mypy 13 file PASS. Kiểm tra symlink, hardlink, traversal và blob bị đổi. Junction Windows NOT_RUN. Chỉ dùng cây riêng tin cậy, chưa cho worker ghi đồng thời.

- M1-02/03 pytest 13/13, Ruff, mypy 16 file PASS Linux. Không chia sẻ approval, chống replay, kiểm tra băm audit. Chưa có neo tin cậy ngoài DB, quyền owner từ kênh quản trị nội bộ.

- M1-04/05 Gateway và ResourceManager, lease, pause, cancel, stop, recover. Linux pytest 15/15, mypy 18 file và Ruff PASS. psutil lấy mẫu thật, chỉ fake có tác vụ, OCI/VM BLOCKED, chưa cưỡng chế cây tiến trình thật.

- M1-03 phiên 256 bit, TTL 15 phút, revoke. Keyring native theo nền tảng, không fallback. Linux pytest 17/17, Ruff, mypy 20 file PASS. Test vault bằng mock, kho OS thật NOT_RUN.

- M1-03/05 Linux pytest 19/19, Ruff, mypy 23 file, rustfmt, Rust bridge 1 test, policy 2/2 và actionlint PASS. PyInstaller với keyring, smoke.py và managed_smoke.py PASS gồm lỗi trùng cổng và revoke. Chưa build Tauri M1. Chỉ chạy quản trị khi bật --managed.

- Security Center 10 mục, IPC trạng thái thực, snapshot thủ công, dừng, pause, sao lưu và khôi phục bản sao. npm run lint, typecheck, Vitest 3/3, Vite build PASS. IPC giả trong jsdom, chưa xác minh giao diện native M1.

- Bổ sung job step managed cho Windows, Ubuntu, macOS trong workflow M1. PASS actionlint, rustfmt, policy 2/2, Ruff và mypy --platform win32 23 file. Native mới NOT_RUN.

- M1-01 kiểm tra định danh gốc, hardlink DB, schema và cờ stop trước restore. Linux pytest 21/21, Ruff và mypy 23 file PASS. Kiểm tra không loại trừ mọi race trên cây do tiến trình cùng quyền sửa đồng thời.

- M1-05 resume qua kênh owner, giao diện hỏi xác nhận, không chạy lại lease cũ. Linux pytest 21/21, Ruff, mypy, rustfmt, test Rust 1/1, lint, tsc, Vitest 3/3 và Vite PASS.

- M1 BLOCKED. Xem docs/reports/M1-VALIDATION.md cho SHA theo nhóm. Linux IPC Rust và binary thật PASS, Gitleaks qua f12d1ce, npm audit, pip-audit PASS. Chờ runner native và OS vault. OCI/VM chỉ deny. Không push hoặc sang M2.

## M1 · Xác minh bảo mật · 14/12/2026

- M1-01. CI 49307909465 của 6ef3f86 PASS 4 job. Bổ sung kiểm tra đổi thư mục sau xác thực, tên riêng tư và tạo độc quyền. Linux pytest workspace 4/4, Ruff, mypy và mypy --platform win32 cho adapter PASS. Chưa thử handle mới trên Windows thật.

- M1-04/05 Docker Linux local không mount host, stdin fixture lành tính. PASS cgroup v2 CPU 0,5, RAM 128 MiB, PID 16, tmpfs 8 MiB, chỉ loopback, không capability, timeout và SIGTERM nhóm tiến trình. Chưa có provider thực, không suy ra an toàn workload.

- M1 kiểm tra UUID, SHA-256, từ chối tự duyệt và policy cũ, chỉ chủ cài đặt mở lại sau Stop, hủy quyền cũ của dự án. Docker Linux PASS 25 pytest, Ruff, mypy 25 file. Chưa xác thực lại qua OS.

- M1-04/05. Probe lỗi trả BLOCKED, không đưa chẩn đoán vào audit. Fake xác minh Stop giữ khóa khi hủy lỗi và thử lại được. Linux PASS 27 pytest, Ruff và mypy trên cây làm việc gồm recovery. Chưa tích hợp hủy workload thật.

- M1-01 Linux PASS 27 pytest, Ruff, mypy 27 file, IPC Rust, sidecar, health, stop. UI vi/en/ja cập nhật phạm vi backup. Lỗi Biome khác OS được xử lý bằng npm ci trong tmpfs Linux, PASS lint, typecheck, 3 Vitest và build. Chưa thử máy khác.

- Đối chiếu CI 49307909465 với mã mới đến 0b84b10. Gitleaks 34 commit sạch, npm và pip không báo lỗ hổng, CSP và capabilities PASS. Cargo audit PASS trên CI cũ, chưa chạy lại. M1 BLOCKED chờ native mới, vault và tích hợp sandbox. Không push, chưa M2.

- M1-04/05. DockerProvider qua gateway chỉ nhận hai workload cố định. Linux PASS 28 pytest, Ruff, mypy 30 file. Worker thật độc lập bị throttle, chạm trần 8 PID và OOMKilled 137 ở 128 MiB. Scheduler mock PASS. Tích hợp daemon qua gateway NOT_RUN cho đến khi có runner Linux riêng.

- M1-03. actionlint PASS sau sửa vị trí các bước. Linux 28 pytest, Ruff và mypy 31 file PASS, gồm xử lý lỗi đọc/xóa. Vault native BLOCKED local vì thiếu môi trường thử tách biệt. CI main lưu vault.txt và oci.txt.

- M1-01/03 Linux PASS 30 pytest, Ruff, mypy 31 file. Bảo vệ active, kiểm tra lại file khi đọc và đối chiếu workspace trước cấp receipt. Chặn dispatch, resume và sao lưu khi audit sai. Chưa có neo audit ngoài DB.

- M1-03 Docker Linux PASS 2 Rust test, PyInstaller, HTTP, stop, managed và IPC. Native CI 74aa10a trước sửa PASS 4 job, cần chạy lại native cho allowlist môi trường và reparse Windows.

- M1-05. Worker thật tự thoát 124 sau 3 giây, pressure trả CPU_PID_OK và OOMKilled 137. Sau sửa lease, PASS 30 pytest, Ruff, mypy 31 file. Chờ test supervisor qua Docker trên CI main.

- M1 BLOCKED. CI 49326768041 PASS tại 74aa10a. Đến b16aa61 Linux PASS 30 pytest, 3 Vitest, 2 Rust, build web, smoke managed, CSP, capabilities, npm và pip audit. Cần runner main cho gateway Docker, vault và native mới. Chỉ kiểm tra UI tự động đến hết MVP. Chưa M2.

## 15/12/2026 · Cổng M1 BLOCKED

Run 49329860897, SHA 91eb15b. Đã đọc 3 ZIP. Windows và Ubuntu PASS 30 pytest, 3 Vitest, 2 Rust, native, WebView, shutdown, vault. Ubuntu OCI PASS 4/4. Security PASS. macOS NOT_RUN vì runner hosted không nhận job. Rerun bị GitHub từ chối 403. Cần Actions write chạy lại macOS cùng SHA. Xem docs/reports/M1-VALIDATION.md. Chưa M2.

- 15/12/2026 M1 PASS SHA 91eb15b, run 49329860897. Native ba OS, vault, OCI, security đạt. Không cấp ngoại lệ. Bắt đầu M2.

- M2 FR-02/04/05. Migration 002, project con trong scope cài đặt, kiểm tra hash và chống replay. Docker Linux 32 pytest, Ruff, mypy 34 file PASS. Tài liệu chỉ lưu, chưa phân tích nội dung.

- M2 giao diện vi/en/ja trên Desktop managed. Docker Linux PASS Biome, tsc, Vitest 4/4 gồm đổi project và bỏ nội dung duyệt cũ, Vite build. UI dùng mock trong Vitest, chờ kiểm tra native.

- M2 IPC. Rust 2 test PASS, từ chối chèn dòng. Sidecar đóng gói Linux PASS health, stop, handshake, phiên sai, tạo dự án tiếng Việt, revoke, port conflict và shutdown. 32 pytest, Ruff và mypy PASS.

- M2 review. Chặn tên thiếu đuôi, tài liệu sai định dạng, dành chỗ cho quyết định. PASS 32 pytest, Ruff, mypy 34 file, Biome, tsc, 4 Vitest và build. M2 chờ CI native, xem docs/reports/M2-VALIDATION.md. Chưa M3.

- M2 rollback. Giữ handle qua commit, chỉ dọn đúng file mới khi lỗi. Test trigger ép INSERT lỗi, bảo toàn blob cũ và lịch sử. Linux PASS 33 pytest, Ruff, mypy 34 file. SEC-03/05 còn mở.

- M2 thêm --portal-smoke trong build smoke và profile tạm. Linux PASS node --check, 34 pytest, Ruff, mypy, 2 Rust bridge, 4 Vitest, Biome, tsc, Vite, sidecar và Portal IPC. Kiểm tra hậu điều kiện bằng fixture. Native mới NOT_RUN, rustfmt thiếu trong image.

- M2 run 49480673985 PASS 4 job tại bf88c25, đọc đủ ZIP. M2 BLOCKED chờ push thủ công và CI mới cho 06d8160 và 5170481. SEC-01 đến SEC-05 còn mở. Chưa M3.

- M2 PASS d34cdd7, CI 49482543333 đủ bốn ZIP và Portal WebView trên cả ba OS. Bắt đầu M3.

- M3 runtime. Linux Docker 35 pytest, Ruff, mypy 36 file PASS. Kiểm tra offline, timeout, hủy và context bằng hợp đồng. Không có listener 127.0.0.1:11434, smoke suy luận thật BLOCKED.

- M3 advisory. PASS 37 pytest, Ruff, mypy 39 file Linux. PM giả kiểm tra cách ly project, FTS5, không tự duyệt, cấm chu trình, hạ verdict thiếu evidence. Không có bằng chứng suy luận thật.
