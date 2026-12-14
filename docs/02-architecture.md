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
