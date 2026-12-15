# M1 · Secure Foundation · 15/12/2026

**PASS · nghiệm thu M1** tại 91eb15b304c2d85effa77b7a10ee635f77653ab3. [Run 49329860897](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49329860897) kết thúc success. Đã mở ZIP, so SHA status.txt, XML và log. Mỗi OS PASS 30 pytest, 3 Vitest, 2 Rust, không bỏ qua test, build release và instrumented, sidecar health/stop, WebView online/offline và managed Security Center shutdown.

| Job | Artifact | Bằng chứng |
|---|---|---|
| macOS 152309182145 | 16848858570 | PASS Keychain |
| Windows 152309182185 | 16848794033 | PASS Credential Manager |
| Ubuntu 152309181739 | 16848349627 | PASS Secret Service và Docker 4/4 |
| Security 152309184825 | 16848637219 | PASS Gitleaks, npm, pip và Cargo 378 dependency |

vault.txt xác nhận ghi, đọc, cách ly project, sai owner, xóa. OCI chỉ áp dụng Ubuntu, đủ pressure, expiration, Stop và cleanup sau supervisor exit. Ubuntu lần 2 từng FAIL managed, lần 3 PASS cùng SHA, chưa rõ nguyên nhân gián đoạn. Gate isolation, policy, recovery và deny host đạt trong phạm vi ADR-011. [Rủi ro mở](../SECURITY_BACKLOG.md) vẫn giới hạn phát hành và workload. Mở M2.

## Lịch sử lần đầu

**BLOCKED tại cổng M1 do thiếu runner macOS.** [Run 49329860897](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49329860897) lần 1 trên main, SHA 91eb15b304c2d85effa77b7a10ee635f77653ab3, kết luận chung FAIL. Chỉ dùng log và ZIP của SHA này. Đã đối chiếu SHA trong từng status.txt, pytest.xml, vitest.xml, vault.txt và oci.txt khi có. Chưa mở M2.

| Job | pytest / Vitest / Rust | Build native, WebView, Security Center, sidecar và shutdown | Vault | Artifact |
|---|---|---|---|---|
| [Ubuntu](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49329860897/job/151795733760) | PASS 30 / 3 / 2 | PASS | PASS Secret Service | 16776537851 |
| [Windows](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49329860897/job/151795733853) | PASS 30 / 3 / 2 | PASS | PASS Credential Manager | 16776773947 |
| [macOS](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49329860897/job/151795733959) | NOT_RUN | NOT_RUN | NOT_RUN Keychain | Không có |

Ubuntu và Windows không bỏ qua test trong XML. Log Rust ghi 0 filtered. Build release và instrumented, HTTP health, online/offline, managed shutdown đều PASS. Hai vault dùng dữ liệu giả để ghi, đọc, cách ly project, từ chối sai owner và xóa. [Security](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49329860897/job/151795733077) PASS, artifact 16775269227. Gitleaks sạch, npm 0, pip-audit không phát hiện lỗ hổng đã biết, Cargo audit 378 dependency.

### Docker qua gateway trên Ubuntu

oci.txt PASS 4/4. Đối chiếu backend/oci_smoke.py và vibeflow/oci.py tại SHA trên. Windows bỏ qua OCI theo ADR-011.

- PASS pressure với CPU 0,5 bị throttle, trần 8 PID, OOMKilled 137 ở 128 MiB.
- PASS lease 5 giây, xác nhận tiến trình con và thu hồi container. Worker chỉ có loopback, root chỉ đọc, tmpfs riêng, không mount project, host hoặc socket, không fallback host.
- PASS Emergency Stop giữ khóa và xóa container có tiến trình con.
- PASS sau khi supervisor thoát, recover xóa container và ghi interrupted. Chưa thử mất điện hoặc daemon hỏng.

### Phân loại theo Threat Model và ADR-011

- **Milestone blocker** duy nhất là macOS. [Annotation GitHub](https://api.github.com/repos/Maiquangvu206/VibeFlow-AI/check-runs/151795733959/annotations) xác nhận runner hosted không nhận job sau nhiều lần thử, có cảnh báo thiếu năng lực arm64. Không có bước nào chạy, log 404, chưa có căn cứ kết luận Keychain lỗi. Tích hợp bị từ chối chạy lại với HTTP 403. Người có quyền Actions write cần chạy lại job macOS của đúng run khi có runner. Kiểm tra SHA, XML, log và vault.txt trước khi mở M2.
- **Release blocker đề xuất** cho phân phối hoặc dữ liệu thật gồm xác minh chữ ký toàn bộ sidecar, bảo vệ backup chưa mã hóa và ngăn đổi đường dẫn đồng thời trước khi mở workspace cho bên không tin cậy. Cần quyết định của chủ sản phẩm trước khi phát hành.
- **Accepted limitation** chỉ ghi nhận phạm vi đã quy định tại ADR-011 gồm hai workload cố định và desktop mặc định chặn. Không phê duyệt ngoại lệ bảo mật mới.
- **Future enhancement** đề xuất neo audit độc lập để phát hiện cắt đuôi hoặc tính lại chuỗi và thử phục hồi khi daemon hoặc máy chủ mất đột ngột. Chưa xác nhận khả năng chống sửa audit bởi quản trị viên.

## Lịch sử trước cổng 15/12/2026

**BLOCKED · chưa nghiệm thu M1.** M0 đã nghiệm thu. Cổng M1 theo [roadmap](../08-roadmap.md) yêu cầu cách ly, policy, phục hồi và từ chối chạy trên host. Chưa có bằng chứng native cho bản sửa mới, vault thật và tích hợp sandbox. Giữ nguyên Definition of Done. Chưa triển khai M2.

## Security Completion · trạng thái hiện tại đến b16aa61

### Xác minh sau 0b84b10

[CI 49326768041](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49326768041) trên 74aa10a62e9a92d25f5d0df619f68b23310beffd PASS 4/4. Đã soát từng bước, log và metadata artifact. Chỉ bỏ qua prerequisite của OS khác. Mỗi OS có 27 pytest, 3 Vitest, 1 Rust, build release và instrumented, sidecar health và stop, WebView online/offline, Security Center managed và shutdown. Bao gồm sửa đường dẫn, approval, kiểm tra backup + blob tại 0b84b10. Chưa có test gateway Docker và vault native trong SHA này.

| Hệ điều hành và job | Build | Hồi quy | Sidecar và WebView | Artifact |
|---|---|---|---|---|
| [Windows](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49326768041/job/151784646144) | PASS | PASS | PASS | 16776371233 |
| [Ubuntu](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49326768041/job/151784646612) | PASS | PASS | PASS | 16776855426 |
| [macOS](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49326768041/job/151784646098) | PASS | PASS | PASS | 16775027426 |

[Security](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49326768041/job/151784645535) PASS, artifact 16774359666. Gitleaks sạch, npm 0, pip-audit không phát hiện lỗ hổng đã biết, Cargo audit 378 dependency. Lockfile không thay đổi ở bản sửa mới.

### Bản sửa sau 74aa10a

| Kiểm tra | Windows | Linux local cách ly | macOS |
|---|---|---|---|
| Backend, Ruff, mypy | NOT_RUN | PASS 30 pytest, 31 file mypy | NOT_RUN |
| Biome, TypeScript, Vitest và Vite | NOT_RUN | PASS 3 test và build | NOT_RUN |
| Rust bridge, sidecar đóng gói, HTTP, stop, IPC | NOT_RUN | PASS 2 test Rust và smoke | NOT_RUN |
| Native Tauri/WebView | NOT_RUN | NOT_RUN | NOT_RUN |
| Vault native trong tài khoản thử | BLOCKED | BLOCKED | BLOCKED |
| Worker Docker độc lập | NOT_RUN | PASS | NOT_RUN |
| Docker qua gateway, Stop, crash và cleanup | NOT_RUN | BLOCKED | NOT_RUN |

- bea3edd và b16aa61 bổ sung DockerProvider, giới hạn digest, scope, CPU, RAM, swap, PID, tmpfs, alarm và scheduler. Linux Docker thật chạy đúng WORKER từ oci.py. Lượt đầu chạy detached với stdin không nhận EOF, đã dừng container thử và chạy lại bằng python -I -c. Chế độ pressure ghi CPU_PID_OK sau khi cgroup ghi nhận throttle ở 0,5 CPU và từ chối tạo thêm tiến trình tại 8 PID. Cấp phát 144 MiB trong cgroup 128 MiB trả exit 137 và OOMKilled=true. Chế độ hold in READY rồi thoát 124 sau 3 giây. Kiểm tra UID, capability, no-new-privileges, root chỉ đọc, tmpfs riêng, chỉ loopback, không truyền secret hay mount host. Chưa thử workspace chứa dữ liệu thật.
- Scheduler mock PASS kiểm tra hết hạn, từ chối digest lạ và ngăn nhận việc khi có lease chưa thu hồi. Chưa chạy trọn backend/oci_smoke.py tại local vì supervisor thử cũng bị cách ly khỏi daemon, không mount socket hoặc chạy mã sinh trên laptop. Không dùng PASS worker để công nhận gateway.
- 1fe7a3f kiểm tra lỗi save/load/remove không lộ giá trị giả. Local thiếu tài khoản vault dùng một lần, image Linux không có D-Bus và gnome-keyring. Native NOT_RUN trên CI mới.
- 241482e kiểm tra lại file và active, từ chối backup thay đổi giữa chừng, chặn audit hỏng. 045de6f giới hạn môi trường sidecar, reparse Windows và hardlink Unix. Còn rủi ro tác nhân cùng quyền đổi đường dẫn, audit mất đuôi, backup chưa mã hóa và thiếu chữ ký toàn bộ onedir. Chưa thử phục hồi sau mất máy.
- actionlint, CSP và capabilities PASS. npm audit và pip-audit local không báo lỗ hổng đã biết. Cargo audit mới NOT_RUN. PyInstaller cảnh báo hai driver tùy chọn pysqlite2 và MySQLdb, smoke sqlite3 vẫn hoạt động.

### Điều kiện còn thiếu

1. Sau khi chủ repo push thủ công lên main, chạy [workflow](../../.github/workflows/m0.yml) trên GitHub-hosted runner tạm. Không dùng PR để xác nhận các bước giới hạn cho main. Soát SHA, status.txt, pytest.xml, vitest.xml và log WebView trên từng OS. Yêu cầu đủ 30 pytest, 3 Vitest, 2 Rust, security audit và không bỏ qua bước bắt buộc.
2. Ubuntu riêng cần /usr/bin/docker, daemon Unix cục bộ, cgroup v2 và quyền tải image ghim digest. Kiểm tra oci.txt đủ bốn kết quả gồm áp lực tài nguyên, hết hạn, Stop và phục hồi sau khi supervisor thoát. Cần xác minh xóa cả container có tiến trình con. Không cấp socket cho worker.
3. Cần WinVault, Keychain và Secret Service có phiên mở khóa trên tài khoản runner thử. Xác minh vault.txt từng OS ghi nhận ghi, đọc, sai owner, cách ly và xóa. Không cần khóa thật. Nếu thiếu dịch vụ, giữ BLOCKED.
4. Đối chiếu các rủi ro với [Threat Model](../06-security.md) và [ADR-011](../10-decisions.md). Giữ UI tự động mỗi milestone, kiểm tra thủ công sau MVP. M1 chưa đạt cổng, chưa sang M2.

---

## Lịch sử kiểm tra trước Security Completion

### Bằng chứng CI trước bản sửa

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
