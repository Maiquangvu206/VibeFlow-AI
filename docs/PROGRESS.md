# Nhật ký triển khai
M0 đang triển khai từ 14/12/2026. Xem git log --oneline để đối chiếu từng nhóm file.

| Task | Status | Evidence | Blocker |
|---|---|---|---|
| M0-01 | đã khóa | ADR-009, npm install --ignore-scripts, uv lock, cargo generate-lockfile đạt trong Linux | Xác minh native qua CI |
| M0-02 | đạt Linux | backend/vibeflow/api.py, sidecar.py, tests. Ruff, mypy, pytest 2/2, --check đạt | 2 cảnh báo deprecation Starlette/httpx và OpenTelemetry. Chờ đóng gói |
| M0-03 | web đạt | apps/web, packages, apps/desktop. npm run lint, typecheck, npm test 2/2 và npm run build đạt sau sửa effect | Chờ Tauri native và kiểm tra kết nối thực |
| M0-04 | đạt Linux | backend/vibeflow/adapters.py và tests/test_adapters.py. Ruff, mypy 6 file, pytest 4/4 | Chỉ mô phỏng FR-08/10, mặc định deny |
| M0-05 | todo | — | — |

Mỗi phiên cập nhật: ngày, task ID, file, test command/result, commit SHA nếu có, hạn chế và bước tiếp theo.
