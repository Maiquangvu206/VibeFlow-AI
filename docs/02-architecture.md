# Kiến trúc hệ thống
Modular monolith, backend chạy nền độc lập UI. Một Ollama runtime phục vụ nhiều PM logic; mỗi phiên có project context riêng. Không cần microservices, Redis hoặc Kubernetes trong MVP.

```mermaid
flowchart TD
 D[Desktop Tauri] --> A[FastAPI authenticated gateway]
 P[PWA LAN/Tailscale] --> A
 A --> C[Client and project services]
 C --> O[Director / PM / scheduler]
 O --> R[Runtime and provider adapters]
 O --> G[Policy and execution gateway]
 G --> S[Isolated sandbox per project/task]
 C --> DB[(SQLite)]
 O --> DB
 G --> DB
```

| Layer | Stack đề xuất |
|---|---|
| UI | Tauri 2, Rust, React, TypeScript, Tailwind, shadcn/ui, i18next |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic, asyncio |
| Data | SQLite WAL, FTS5; LanceDB/embedding sau khi cần |
| AI | Ollama adapter, LiteLLM hoặc provider adapter; state machine tự phát triển |
| Execution | OCI/Docker adapter, Git CLI/worktree, VM adapter mở rộng |
| Remote | PWA, REST, WebSocket, HTTPS, Tailscale |
| Test | pytest, Vitest, Playwright, GitHub Actions |

## Repository đề xuất
```
apps/desktop/          # Tauri shell
apps/web/              # React PWA
packages/ui/           # UI dùng chung
packages/contracts/    # OpenAPI/generated TS types
backend/vibeflow/
  api/ company/ projects/ requirements/
  agents/ providers/ policies/ scheduler/
  execution/ security/ memory/ storage/
  notifications/ reporting/
backend/tests/
profiles/ schemas/ docs/ scripts/ .github/workflows/
```
## Ranh giới
UI không truy cập database/secret trực tiếp. Backend sở hữu trạng thái và scheduler. Provider chỉ nhận context đã lọc, không có quyền thực thi. Tool gateway kiểm tra quyền và sandbox. Worker không được đọc credential store. SQLite một writer logic, transaction ngắn, busy timeout; event outbox lưu cùng transaction. Adapter platform cho keyring, đường dẫn, process lifecycle. Backend loopback mặc định; remote gateway tách cấu hình và bật chủ động. Chạy nền user-level, không cần quyền admin thường xuyên. M0 xác minh phiên bản toolchain và đóng gói sidecar trên cả ba OS.

## Kiến trúc đã triển khai ở M1

- Shell React dùng chung. Tauri chỉ có một command quản trị security giới hạn main, scheme và host local. Tham số --managed bật bridge.rs. Python là tiến trình con độc lập. Kênh stdio cha–con xử lý tuần tự các operation trong danh sách cho phép. Web không có quyền quản trị. FastAPI vẫn chỉ có GET health.
- control.py tiếp nhận request Pydantic, kiểm tra phiên, quản lý một project đang active trong một bản cài. ID project và owner do backend tạo, không do WebView gửi. Store và các engine hỗ trợ nhiều scope trong test. Chưa có chọn, import hoặc giao diện nghiệp vụ đa dự án.
- storage.py, migration_001.py và workspace.py quản lý SQLite, backup và file. SQLAlchemy Core, migration programmatic dùng Alembic Operations, phiên bản 001_secure_foundation. Chỉ hỗ trợ khởi tạo mới và mở đúng schema hiện tại, không có downgrade. SQLite WAL, timeout 5s, foreign_keys ON mỗi transaction, BEGIN IMMEDIATE, khóa cùng tiến trình. Không tự sửa dữ liệu sai cấu trúc.
- policy.py và ledger.py phân quyền, ghim phiên bản, cấp approval một lần và kiểm tra băm audit. Khi phát hiện chuỗi sai, gateway từ chối dispatch và resume, recovery từ chối cấp bản sao và kích hoạt đích. Stop vẫn hoạt động. identity.py chỉ chọn backend native của OS.
- Desktop mặc định dùng BlockedProvider. Chỉ supervisor thử nghiệm Linux mới truyền DockerProvider vào SandboxGateway. Quyền EXECUTE, scope, hạn mức và approval được kiểm tra trước khi khởi chạy. Target phải bằng project_id, hash phải khớp mã worker và chế độ cố định. Không nhận lệnh từ WebView, workspace hay plugin. Worker chỉ ghi vào tmpfs riêng. Không nhập dữ liệu dự án.
- Gateway lưu lease oci trước khi chạy. Một luồng cho mỗi lease kiểm tra thời gian đơn điệu, trạng thái container và hạn trong DB sau mỗi lần chờ 250 ms. Thao tác Docker có timeout 10 giây mỗi lệnh nên độ trễ thu hồi có thể dài hơn. Worker tự đặt alarm. Stop ghi trạng thái trước khi xóa container. Sau crash, recover tìm container theo nhãn và tên UUID, xóa theo ID đầy đủ, sau đó đánh dấu interrupted. Supervisor thiếu Docker không được tự xác nhận đã thu hồi. Mỗi installation chỉ hỗ trợ một supervisor.
- Security Center có 10 mục. Quyền, phê duyệt chờ và trạng thái vault là chế độ xem. Không gửi API key qua React. Không tự phục hồi công việc đang chạy. Xem M1-VALIDATION để biết giới hạn kiểm thử.
- secure_files.py kiểm tra đường dẫn, giữ descriptor thư mục trên POSIX và handle trên Windows. recovery.py sao lưu một dự án khi không có lease chạy. Lệnh backup tạo checkpoint rồi ghi SQLite và blob của toàn bộ checkpoint vào thư mục UUID.backup riêng. Chỉ dùng bản sao đã tạo xong receipt. Giữ SHA-256 của DB cùng scope ở nơi tin cậy tách khỏi bản sao.
- Phục hồi toàn bộ là thao tác offline nội bộ qua recovery.recover(bundle, target, scope, trusted_receipt). Dùng thư mục cha riêng, đích chưa tồn tại, nguồn không có người ghi. Xác minh DB và blob trước khi ghi active, hủy approval và khóa thực thi. Loại bỏ thủ công đích dở dang nếu lỗi. Restore trên UI vẫn chỉ tạo bản sao checkpoint. Không phục hồi keyring hoặc thư mục rỗng. Giới hạn đọc DB 16 MiB và mỗi checkpoint tối đa 1.000 file, 16 MiB. Cần đủ dung lượng cho toàn bộ lịch sử.
- Trước khi ghi receipt, backup đọc lại danh sách và hash tệp so với checkpoint. Vẫn cần vùng riêng không có writer ngoài ứng dụng vì không có snapshot nguyên tử xuyên SQLite và filesystem.

## M2 · Client Portal

Trong Desktop managed, React gọi command security qua bridge, truyền JSON một dòng có tiền tố portal. Backend xác thực phiên pipe trước khi đọc Input. Chủ vùng M1 xem danh mục dự án con của mình. SQLite revision 002 ràng buộc lịch sử vào cặp project_id và client. Trigger chặn UPDATE và DELETE thông thường. Proposal và change yêu cầu phiên bản hiện tại. Quyết định chỉ áp dụng với hash của đề xuất đang chờ. Chat lưu tin nhắn người dùng, chưa kết nối PM.

Blob nằm dưới documents/<client UUID>/<event UUID> trong workspace, không dùng tên đầu vào làm đường dẫn. ExitStack giữ ngữ cảnh tạo độc quyền qua commit SQLite, dọn file mới khi giao dịch lỗi nếu danh tính vẫn khớp. Không có giao dịch nguyên tử xuyên DB và filesystem sau mất nguồn. Không tự xóa blob cũ không rõ nguồn. SEC-03 và SEC-05 vẫn mở. Tài liệu chưa được tin cậy, chưa trích xuất hoặc đưa vào prompt.
