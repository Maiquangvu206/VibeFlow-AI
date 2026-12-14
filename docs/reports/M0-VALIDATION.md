# Nghiệm thu M0 · 14/12/2026

## Kết luận cuối cùng · PASS · 1754217

[CI 49299856633](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49299856633) xác nhận đúng SHA trên main, đạt gate M0 và ADR-009.

| Runner | Backend, web, Rust, Tauri release | Binary, HTTP, dừng sidecar | WebView online và offline | Artifact ID |
|---|---|---|---|---|
| Windows | PASS | PASS | PASS | 16759187330 |
| Ubuntu 24.04 | PASS | PASS | PASS | 16760181223 |
| macOS | PASS | PASS | PASS | 16757348950 |

Security PASS gồm Gitleaks, npm, pip và Cargo audit, artifact 16757632218. Kiểm tra metadata bốn artifact có dung lượng và chưa hết hạn, đối chiếu log gốc từng job, không giải nén ZIP. Mỗi OS có 8 pytest PASS, 2 cảnh báo deprecation. Chỉ các bước chuẩn bị riêng cho OS khác SKIPPED. Không còn BLOCKED trong M0. Installer và Portable NOT_RUN, thuộc M8. Các phần bên dưới là lịch sử trước nghiệm thu.

## M0 · Khắc phục CI Windows sau eb8df66

[Lượt 49296641691](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49296641691) trên main, đối chiếu trực tiếp từng bước trước khi sửa.

| Job tại eb8df66 | Backend và binary --check | Smoke HTTP | Rust, Tauri và WebView online/offline |
|---|---|---|---|
| [Windows](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49296641691/job/151677696244) | PASS | FAIL | NOT_RUN |
| [Ubuntu 24.04](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49296641691/job/151677696679) | PASS | PASS | PASS |
| [macOS](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49296641691/job/151677696697) | PASS | PASS | PASS |

[Security](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49296641691/job/151677696639) PASS cho Gitleaks, npm audit, pip-audit và Cargo audit.

**Nguyên nhân** — Bước 13 `Sidecar HTTP and process smoke` chạy `python backend/smoke.py` bằng Git Bash và Python 3.13.17. Tại dòng 39 bản cũ, trước Popen, reachable() gọi HTTPConnection.request ở dòng 20. TCP connect tới 127.0.0.1:8765 hết hạn 2 giây, socket.py:853 ném TimeoutError và script thoát 1 vì chỉ bắt ConnectionRefusedError. Log không chứng minh nguyên nhân hệ điều hành chậm trả lời hoặc cổng thực sự bận.

PowerShell kiểm tra MSVC và WebView2, toolchain, cài dependency, PyInstaller và --check đều PASS. Bash chạy đúng script. Không thấy lỗi đường dẫn, executable, encoding hoặc CRLF. Chưa đến bước quản lý tiến trình, Rust build hay WebView. Giữ nguyên shell, đường dẫn, thời hạn, phiên bản công cụ dự án và quyền bảo mật.

**Bản sửa** — Trước khi khởi động và sau khi dừng, từ chối cổng có listener. Nếu TCP timeout thì phải bind được đúng địa chỉ, dùng SO_EXCLUSIVEADDRUSE trên Windows rồi đóng socket, không listen. Khi đợi khởi động chỉ thử lại lỗi kết nối bị từ chối hoặc timeout lúc connect trong vòng chờ 30 giây. HTTP timeout sau kết nối, phản hồi sai, lỗi bind và quá hạn vẫn làm test thất bại.

**Kiểm tra lại** — Docker Linux cách ly, chạy từ backend sau khi chuẩn bị dependency theo README. Ruff, mypy strict và pytest 8/8 PASS, gồm bốn test mới mô phỏng lỗi socket, cổng bận, HTTP timeout và dọn tiến trình khi quá hạn. `mypy --platform win32 smoke.py tests/test_smoke.py` PASS là kiểm tra kiểu. PyInstaller onedir và hai lần `python smoke.py` liên tiếp PASS. Kiểm tra policy desktop 2/2 PASS. Windows thật và các job GitHub sau sửa NOT_RUN. M0 BLOCKED chờ CI đúng SHA.

**Runtime Actions** — Cảnh báo Node 20 độc lập với lỗi socket. Đã kiểm tra tag chính thức, đối chiếu SHA bằng git ls-remote và xác minh runs.using trong action.yml ở từng SHA là node24. Ghim SHA đầy đủ cho [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1), [setup-node v7.2.0](https://github.com/actions/setup-node/releases/tag/v7.2.0) và [setup-python v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0). Giữ [upload-artifact v7.0.2](https://github.com/actions/upload-artifact/releases/tag/v7.0.2), không bật cache tự động. actionlint 1.7.12 PASS. Sau push thủ công kiểm tra đủ bốn job, đặc biệt bước 13 và WebView Windows, cùng cảnh báo runtime trong log. Các mục dưới đây lưu kết quả lịch sử.

## M0.2 · Kiểm tra trước push

**Sẵn sàng push để chạy CI. Nghiệm thu M0 vẫn BLOCKED.** Kiểm tra tại d7ba31d, trên nền 51c519e. Mục M0.1 bên dưới là hồ sơ lịch sử. Không lấy kết quả revision cũ thay cho build hoặc runtime của mã mới.

### Cảnh báo đã xử lý

| Gói | Phiên bản và mã lỗi | Ảnh hưởng và xử lý |
|---|---|---|
| i18next | 25.10.10 → 26.7.2, [CVE-2026-63402 / GHSA-6jcc-5g8w-32mx](https://github.com/advisories/GHSA-6jcc-5g8w-32mx) | Bản vá từ 26.3.4. Trộn sâu dữ liệu dịch không tin cậy có thể làm hỏng đối tượng dùng chung và gây gián đoạn. M0 chỉ dùng tài nguyên đóng gói. Đã kiểm tra chuyển vi/en/ja và tương thích TypeScript. |
| pytest | 8.3.5 → 9.0.3, [CVE-2025-71176 / GHSA-6w46-j5rx-g56g](https://github.com/advisories/GHSA-6w46-j5rx-g56g), [PYSEC-2026-1845](https://osv.dev/vulnerability/PYSEC-2026-1845) | Bản vá từ 9.0.3. Lỗi thư mục tạm trên Unix có thể dẫn đến từ chối dịch vụ hoặc leo quyền cục bộ. Chỉ là dependency dev, test chạy non-root và dùng tmp riêng. Hai dòng cùng ID trong lần quét cũ là một lỗi. |

Đã khóa chính xác trong packages/ui/package.json, package-lock.json, backend/pyproject.toml và backend/uv.lock. Chỉ thay hai dependency trực tiếp, bỏ @babel/runtime và thêm Pygments theo bộ giải phụ thuộc. Không dùng audit fix --force.

### Bằng chứng M0.2

| Hạng mục | Trạng thái | Kết quả |
|---|---|---|
| Cài đặt sạch và khóa | PASS | npm ci --ignore-scripts --no-audit --no-fund trong tmpfs, npm ls i18next xác nhận 26.7.2. uv lock và uv sync --locked thành công. |
| Web Linux | PASS | Biome, tsc, Vitest 2/2 kèm JUnit, Vite build 31 module. |
| Backend Linux | PASS | Ruff, mypy 7 file, pytest 4/4 kèm JUnit, sidecar --check. PyInstaller onedir và python smoke.py xác nhận HTTP rồi dừng listener trong container không nối mạng ngoài. |
| Chính sách desktop | PASS | python scripts/test_desktop_policy.py -v, 2/2. |
| npm audit | PASS | Không có phát hiện trên danh sách phiên bản npm công khai từ lockfile, loại bỏ liên kết workspace nội bộ. CI chạy lại trên toàn workspace. |
| pip-audit 2.10.0 | PASS | Không có phát hiện trên các phiên bản registry trong uv.lock. Quét lại trên requirements.txt từ uv export --frozen --no-emit-project cũng đạt. |
| Git và secret | PASS | Gitleaks 8.28.0 git --redact --log-opts=--all qua d7ba31d, 14 commit, không có phát hiện. Checkout đầy đủ. git diff --check đạt. |
| Workflow | PASS | actionlint 1.7.12 kiểm tra cú pháp. GitHub mới xác minh được upload. |
| Windows, Linux và macOS native | NOT_RUN | Cần build lại và xác minh cả hai trạng thái WebView ở đúng SHA M0.2. |
| Cargo audit M0.2 và tải artifact | NOT_RUN | Cần lượt GitHub mới. Cargo.lock không đổi từ M0.1. |

Dùng cùng toolchain Linux như M0.1 trừ hai bản nâng nêu trên. Còn cảnh báo deprecation của Starlette/httpx và OpenTelemetry. [Job security M0.1](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49295391909/job/151673297368) đã qua Gitleaks và cargo audit trên 378 dependency nhưng thất bại npm và pip với hai phiên bản cũ. Khi cài cargo-audit 0.22.1 có cảnh báo pin-project-lite 0.2.16 bị rút khỏi registry trong lockfile của công cụ. Lockfile ứng dụng dùng 0.2.19. Không tắt kiểm tra nào.

### Phạm vi dữ liệu và Git

- Rà tên file toàn lịch sử, quét mẫu khóa, token, mật khẩu, email, đường dẫn cá nhân và dữ liệu local. Không thấy .env, database, file khóa hoặc thông tin tài khoản trong file đã theo dõi theo các mẫu này. Không cam kết phát hiện mọi dữ liệu riêng tư. **Metadata commit có email tác giả không phải noreply**, đã có ở origin/main. Giữ nguyên lịch sử. Kiểm tra thông tin tác giả trước khi công khai.
- git check-ignore xác nhận 10 mẫu, ví dụ .env, .npmrc, khóa, DB và ci-reports. Không có file tracked bị ignore. [LICENSE](../../LICENSE) từ [Apache](https://www.apache.org/licenses/LICENSE-2.0.txt), SHA-256 nguồn cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30.
- Nhánh main bắt đầu trùng origin/main ở 51c519e. Các commit c10e40d vá dependency, cbf3f3d cập nhật giấy phép và quy tắc ignore, d7ba31d cải thiện CI, tiếp theo là commit báo cáo này. Dùng git log --oneline 51c519e..HEAD để xem cả SHA cuối. Chưa push, chưa tạo release.

### Push thủ công và kiểm tra

Từ thư mục gốc, kiểm tra đúng remote, trạng thái sạch, tên và email tác giả. Nếu origin/main đã thay đổi, dừng để đối chiếu trước khi push.

```sh
git fetch origin
git status -sb
git log --oneline origin/main..HEAD
git log -1 --format=fuller
git diff --check origin/main..HEAD
git push origin main
```

Sau push vào main, mở [Actions → M0](https://github.com/Maiquangvu206/VibeFlow-AI/actions/workflows/m0.yml) và đối chiếu SHA. Workflow cũng hỗ trợ pull_request và workflow_dispatch. Không chạy tay lần nữa nếu push đã kích hoạt. Kiểm tra ba job check (Windows, Ubuntu, macOS) và security (Gitleaks, npm audit, pip-audit, cargo audit). Job build tối đa 45 phút mỗi OS, security 25 phút, quyền contents: read, hủy lượt cũ trùng nhóm. Kiểm tra bốn artifact `m0-<runner hoặc security>-<lần chạy>` trong vòng 7 ngày. Mỗi artifact có status.txt theo SHA. Các runner có thêm pytest.xml và vitest.xml nếu test đã chạy. Không tải log thô, binary hoặc toàn bộ workspace. Nếu có lỗi, xem bước cụ thể, giữ BLOCKED cho tới khi có đủ bằng chứng.

## Hồ sơ gốc M0.1 · 14/12/2026

**BLOCKED** — chưa có lượt CI cho 81f4311, còn cảnh báo dependency. Không chuyển M1. Áp dụng M0-02/03/05, FR-18, NFR-01/02/03 và ADR-009. Chỉ tính PASS khi có lệnh chạy thành công. FAIL là đã chạy có lỗi hoặc phát hiện, BLOCKED là thiếu điều kiện, NOT_RUN là chưa chạy.

## M0.1 · 81f4311

| Kiểm tra | Windows | Linux x64 Docker | macOS |
|---|---|---|---|
| Ruff, mypy, pytest | NOT_RUN | PASS | NOT_RUN |
| Biome, tsc, Vitest, Vite build | NOT_RUN | PASS | NOT_RUN |
| Rust compile và Clippy | BLOCKED | BLOCKED | BLOCKED |
| Tauri release | BLOCKED | BLOCKED | BLOCKED |
| PyInstaller và chạy executable --check | NOT_RUN | PASS | NOT_RUN |
| Khởi động sidecar, GET health thật | NOT_RUN | PASS | NOT_RUN |
| Dừng tiến trình và xác nhận đóng cổng | NOT_RUN | PASS | NOT_RUN |
| Khởi động Tauri có feature smoke | BLOCKED | BLOCKED | BLOCKED |
| WebView hiển thị online qua HTTP | NOT_RUN | NOT_RUN | NOT_RUN |
| WebView hiển thị offline khi backend dừng | NOT_RUN | NOT_RUN | NOT_RUN |

Không có runner Windows/macOS cách ly cho revision mới. Container Rust slim cục bộ thiếu pkg-config và môi trường WebKitGTK. Máy Windows x64 có Node 24.16.0, npm 11.13.0, Python 3.13.7, Docker CLI 29.9.2, thiếu Cargo/rustc trên PATH. Không cài hệ thống. Kết quả local dùng Node 20.20.2, npm 10.8.2, Vite 7.3.8, Vitest 4.1.12, TypeScript 5.9.3, Python 3.13.18, uv 0.9.17, pytest 8.3.5, Ruff 0.14.8, mypy 1.19.0, PyInstaller 6.17.0. Rust 1.92.0 chỉ dùng kiểm tra metadata ở M0.

Bằng chứng theo nhóm file không thay đổi sau khi chạy
- Backend 0db9a03, Ruff PASS, mypy 7 file PASS, pytest 4/4 PASS với hai cảnh báo deprecation Starlette/httpx và OpenTelemetry. PyInstaller onedir trong tmpfs với objdump và objcopy. Binary trả JSON khi --check. Log smoke có `Sidecar and HTTP health PASS`, `Sidecar stop PASS`. Container non-root, --network none, không publish cổng. Không giữ binary sau test.
- Web 4b26e45, lint và typecheck PASS, Vitest 2/2 PASS, Vite 31 module PASS. jsdom giả lập fetch, không chứng minh WebView thật.
- Workflow 81f4311, actionlint 1.7.12 PASS. Chưa chạy bản workflow mới trên GitHub.

## Đối chứng M0 · c3aba14

[Lượt 49292593753](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49292593753) có sẵn trên origin. Backend chạy pytest, PyInstaller 6.17.0 rồi executable --check. Web bao gồm Vite build. Desktop chạy fmt, clippy, cargo test và cargo build release. Không khởi động GUI hoặc server HTTP.

| Runner và log | Node / Python / rustc | Web | Sidecar --check | Rust compile | Tauri release | Runtime GUI |
|---|---|---|---|---|---|---|
| [Windows](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49292593753/job/151663614465) | 24.23.0 / 3.13.17 / 1.100.1 | PASS | PASS | PASS | PASS | NOT_RUN |
| [Ubuntu 24.04](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49292593753/job/151663615217) | 24.22.3 / 3.13.18 / 1.100.1 | PASS | PASS | PASS | PASS | NOT_RUN |
| [macOS](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49292593753/job/151663615081) | 24.23.0 / 3.13.17 / 1.100.1 | PASS | PASS | PASS | PASS | NOT_RUN |

## Bảo mật

| Kiểm tra | Trạng thái | Bằng chứng và việc còn lại |
|---|---|---|
| npm audit | FAIL | Quét tên và phiên bản gói công khai từ package-lock, bỏ workspace nội bộ. Từ 5 mục xuống 1 moderate sau cập nhật Vite, Vitest, i18next và esbuild. [GHSA-6jcc-5g8w-32mx](https://github.com/advisories/GHSA-6jcc-5g8w-32mx) còn ở i18next 25.10.10. Chỉ dùng bản dịch đóng gói. Đánh giá riêng 26.3.4 trở lên. |
| pip-audit 2.10.0 | FAIL | Các gói registry trong uv.lock, --disable-pip --no-deps. [PYSEC-2026-1845](https://osv.dev/vulnerability/PYSEC-2026-1845) xuất hiện hai lần cùng ID cho pytest 8.3.5. Giữ tmp riêng trong container, đánh giá pytest 9.0.3 trở lên. |
| cargo audit | NOT_RUN | Đã thêm job với cargo-audit 0.22.1, chờ runner. |
| OSV-Scanner | NOT_RUN | Chưa quét bổ sung ngoài công cụ theo hệ sinh thái. |
| Gitleaks 8.28.0 | PASS | git --redact --log-opts=--all qua 81f4311, 10 commit, không phát hiện. Không chứng minh không có mọi dạng secret. |
| CORS và loopback | PASS | test_health kiểm tra origin Tauri, origin lạ, chỉ GET, tham số bind 127.0.0.1. Smoke kiểm tra HTTP Linux. |
| CSP, capabilities và quyền | PASS | test_desktop_policy.py 2/2, kiểm tra tĩnh cấu hình nguồn. connect-src self và loopback 8765, không cấp shell, không khai báo externalBin. Script test chỉ gọi binary từ đường dẫn build cố định, không qua shell. |
| Xác thực Desktop–Backend | NOT_RUN | Chưa có theo ADR-009. CORS và health không xác minh tiến trình. Không gửi secret hoặc dữ liệu dự án. |

## Tái lập và kích hoạt

1. Trong VM dùng một lần theo [README](../../README.md), dùng checkout sạch đúng SHA, thực hiện chuẩn bị dependency, test, build web và PyInstaller. Chạy thêm `python scripts/test_desktop_policy.py -v` và `python backend/smoke.py` từ gốc. Cần loopback nội bộ 8765 trống. Script từ chối dịch vụ đang chạy, đợi tối đa 30 giây để khởi động và 10 giây để dừng. Windows terminate không chứng minh shutdown mềm.
2. Theo [điều kiện Tauri 2](https://v2.tauri.app/start/prerequisites/), kiểm tra MSVC/WebView2, WebKitGTK 4.1 hoặc Xcode/WebKit. Trong apps/desktop/src-tauri chạy các bước Rust trong [workflow](../../.github/workflows/m0.yml), gồm `cargo build --frozen --release --features tauri/custom-protocol` và `cargo build --frozen --features smoke,tauri/custom-protocol`.
3. Từ gốc chạy `python backend/smoke.py --desktop`, trên Linux dùng `dbus-run-session -- xvfb-run -a python backend/smoke.py --desktop`. [WebDriver trực tiếp không hỗ trợ WKWebView](https://v2.tauri.app/develop/tests/webdriver/). Bản debug có feature smoke quan sát DOM rồi báo trạng thái qua navigation nội bộ bị Rust chặn. Hai lần mở cần mã thoát 41 online và 42 offline, timeout 45 giây mỗi lần. Bản release không chứa hook này. Chưa kiểm tra đóng gói installer, tự quản lý vòng đời hoặc phục hồi sự cố.
4. Chạy các lệnh job security trong runner cách ly. Audit cần registry hoặc cơ sở advisory, kết quả thay đổi theo ngày. Không dùng audit fix --force. CI quét lockfile trực tiếp và không bỏ qua lỗi.
5. Khi chủ repo đưa revision lên GitHub, push hoặc PR sẽ kích hoạt workflow. Nếu đã có trên nhánh mặc định, chọn Actions → M0 → Run workflow và nhánh tương ứng. Kiểm tra SHA, từng bước và log của cả ba runner cùng job security. Chỉ cập nhật PASS theo log thực tế. Không có push hoặc release trong M0.1.
