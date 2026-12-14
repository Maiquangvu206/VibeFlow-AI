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

## Threat model M1 · 14/12/2026

Chỉ tin cậy tài khoản hệ điều hành đang sử dụng, thư mục cài đặt và thư mục dữ liệu riêng, backend điều khiển và mã UI đóng gói đã kiểm tra. Không coi tên file, output công cụ, project hoặc nội dung sinh bởi AI là có quyền. Không chạy worker thật. Mọi thử nghiệm dùng VM/container cô lập và dữ liệu thử.

| Nguy cơ | Kiểm soát đã triển khai | Giới hạn cần xác minh |
|---|---|---|
| Giả mạo backend, chiếm port | bind 127.0.0.1 trước handshake, Windows exclusive, pipe ẩn danh. Token 32 byte ngẫu nhiên, backend giữ SHA-256, so sánh constant-time, TTL tuyệt đối 900s và revoke | Không chạy sidecar --managed ngoài native parent. Health không xác thực. Token thô cần tồn tại trong RAM của Rust, không bảo vệ trước debug cùng quyền. |
| UI bị chiếm quyền | command cố định kiểm tra label và URL local, CSP cấm frame, không shell plugin. Không chuyển token cho JS. | UI đóng gói là thành phần tin cậy. Phiên chỉ xác thực kênh cha–con, không xác minh lại danh tính người dùng OS. Confirmation trong UI không chống được UI đã bị thay thế. |
| Thay thế binary | Đường dẫn cố định cạnh desktop, không tìm PATH, từ chối symlink trực tiếp, chạy opt-in | Chưa có chữ ký hoặc xác minh toàn bộ thư mục onedir, không chạy từ nơi nhiều người ghi. |
| Sai scope hoặc đổi file | Kiểm tra owner/project trước truy vấn, ID workspace sinh ngẫu nhiên. Kiểm tra lstat từng thành phần, reparse, canonical path, hardlink và danh tính file mở | Chưa bảo đảm chống mọi thay đổi đồng thời, mount cùng thiết bị hoặc reparse của tác nhân cùng quyền. Không cấp cây này cho worker thật. |
| Lộ dữ liệu qua backup | Kho xác thực dùng WinVaultKeyring, macOS Keyring, Linux SecretService. Không cho phép plaintext fallback. Chặn .env và một số tên nhạy cảm. Phục hồi offline kiểm tra hash DB lưu riêng và hash blob trong manifest. | DB và blob chưa mã hóa. Không đưa secret vào bộ nhớ dự án hay workspace. Không có DLP cho mọi tên file. Receipt lưu cùng bản sao có thể bị thay thế. Chưa thử keyring native và mất máy thật. |
| Lạm quyền | Company phải khai báo hành động, system cấm secret của worker, giới hạn agent/task, kiểm tra policy hiện tại và approval theo hash, TTL tối đa 900s, single-use | Owner service là bên duy nhất được phép gọi API nội bộ. Không xuất các hàm Python hoặc connection trực tiếp cho plugin. Chưa có workflow phê duyệt từ UI. |
| Sửa dấu vết | Audit chỉ ghi trường định danh, kết quả và mã lỗi. UUID sự kiện dùng đối chiếu, SHA-256 theo project. Kiểm tra sửa bản ghi và lọc bằng scope. | Không có neo bên ngoài nên mất đuôi chuỗi hoặc tính lại toàn bộ có thể không phát hiện. Không chống quản trị viên máy. Các thao tác file và audit chưa atomic cùng nhau. |
| Lạm dụng tài nguyên hoặc crash | Mặc định chặn. Docker thử nghiệm Linux giới hạn CPU, RAM, swap, PID, tmpfs, mạng và deadline cho hai workload cố định. Stop ghi trước hủy. Lease cũ phải thu hồi trước khi nhận việc. | psutil chỉ kiểm soát đầu vào. Cần xác minh gateway và daemon cùng nhau. Không dùng Docker làm ranh giới cho mã tùy ý. VM vẫn chặn. |
| Chiếm Docker daemon | Chỉ supervisor trên runner riêng dùng CLI cố định và socket Unix cục bộ. Image ghim digest, worker UID 1000, root chỉ đọc, bỏ capabilities, no-new-privileges, không mount host hay socket. | Supervisor có quyền Docker mạnh. Không cấp cho PR, ứng dụng desktop, worker hay runner dùng chung. Hết hạn khi daemon lỗi vẫn phụ thuộc alarm và thu hồi sau khi kết nối lại. |
| Rò môi trường hoặc thay thế executable | Rust xóa môi trường kế thừa rồi chỉ cấp biến hệ thống cần thiết. Từ chối reparse Windows và hardlink executable Unix. | Không chống thay đổi giữa kiểm tra và spawn, thay thư viện đi kèm hoặc giả mạo thư mục cha. Cần vùng cài đặt tin cậy. |

Không mở LAN, không thiết lập remote và không gọi AI. CORS chỉ cho health GET từ origin dev và Tauri đã định. Không cung cấp session cho HTTP. Bản sao dữ liệu phải ở vùng riêng, kiểm tra schema và integrity trước phục hồi, không ghi đè file hiện có.
