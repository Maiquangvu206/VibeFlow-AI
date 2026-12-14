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
- policy.py và ledger.py phân quyền, ghim phiên bản, cấp approval một lần và kiểm tra băm audit. gateway.py quản lý lease và chặn mọi workload thật. identity.py chọn duy nhất backend OS tương ứng. Các lớp này thuộc miền tin cậy, không nạp module từ project.
- Security Center có 10 mục. Quyền, phê duyệt chờ và trạng thái vault là chế độ xem. Không gửi API key qua React. Không tự phục hồi công việc đang chạy. Xem M1-VALIDATION để biết giới hạn kiểm thử.
