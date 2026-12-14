# VibeFlow AI — Bộ đặc tả khởi động
Baseline sản phẩm 1.0 | Trạng thái: M0 chờ xác minh native | Apache-2.0 cho mã nguồn.

Công ty phần mềm AI cá nhân, local-first, đa nền tảng. Người dùng là khách hàng; Local PM tiếp nhận yêu cầu, đánh giá và điều phối AI Member qua API miễn phí.

## Bắt đầu với Codex
1. Sao chép toàn bộ thư mục này vào repository mới hoặc repository đã kiểm tra sạch. Không ghi đè tài liệu hiện hữu nếu chưa đối chiếu.
2. Đọc AGENTS.md, docs/00-baseline.md và toàn bộ tài liệu theo thứ tự.
3. Dùng CODEX_START.md làm prompt khởi động. Chỉ triển khai milestone M0 trước, sau đó M1 theo điều kiện nghiệm thu.
4. Không cần cài Ollama, Docker hay cấp API key để chạy kiểm thử nền tảng bằng adapter giả lập.

## Tài liệu
- 00: Baseline và phạm vi MVP
- 01: Yêu cầu và tiêu chí nghiệm thu
- 02: Kiến trúc và công nghệ
- 03: Vòng đời dự án và AI orchestration
- 04: Dữ liệu và API
- 05: Policy, profile và bộ nhớ
- 06: Bảo mật, sandbox và quyền riêng tư
- 07: UI/UX và truy cập từ xa
- 08: Roadmap và kiểm thử
- 09: Phát hành mã nguồn mở
- 10: Quyết định kiến trúc và vấn đề mở

Các lựa chọn kỹ thuật chi tiết là đề xuất triển khai, không phải kết quả benchmark. Backend M0 chỉ có health. Không có AI thật.

## Chạy M0 trong môi trường phát triển cách ly
Dùng checkout sạch trong VM dùng một lần, không chia sẻ home, secret hay Docker socket. Cần Python 3.13, uv 0.9.17, Node 24 và npm. Để build desktop cần Rust stable, WebView2 và MSVC trên Windows, Xcode CLI trên macOS hoặc WebKitGTK 4.1 trên Linux. PyInstaller Linux cần binutils. Không dùng lại node_modules hay .venv từ OS khác.

Từ thư mục gốc, chỉ cho phép tải dependency trong bước chuẩn bị từ npm, PyPI và crates.io đã duyệt. Kiểm tra thay đổi lockfile trước khi chạy. Không cần API key, model, Ollama hoặc dịch vụ bên ngoài.

```sh
npm ci --ignore-scripts --no-audit --no-fund
uv sync --directory backend --locked
cargo fetch --locked --manifest-path apps/desktop/src-tauri/Cargo.toml
```

Ngắt mạng ngoài trước khi test. Có thể bỏ qua Cargo nếu chỉ kiểm tra web và backend.

```sh
npm run lint
npm run typecheck
npm test
npm run build
cd backend
uv run --offline --locked ruff check vibeflow tests sidecar.py
uv run --offline --locked mypy vibeflow tests sidecar.py
uv run --offline --locked python -m pytest -q
uv run --offline --locked python sidecar.py --check
uv run --offline --locked pyinstaller --onedir --name vibeflow-api sidecar.py
cd ..
```

Bản độc lập ở backend/dist/vibeflow-api/. Chạy binary vibeflow-api (.exe trên Windows) với --check để kiểm tra khởi động không mở cổng. Kỳ vọng {"status":"ok"}. Build desktop sau web bằng npm run desktop. Chưa nhúng hay tự chạy sidecar.

### Chạy tương tác tùy chọn trong VM
Chỉ khi chủ động cho phép loopback, chạy từ gốc trong hai terminal riêng. Dừng từng tiến trình bằng Ctrl+C. Không forward cổng.

```sh
uv run --directory backend --offline --locked python sidecar.py
npm exec --offline -- vite apps/web --host 127.0.0.1 --port 5173 --strictPort
```

Mở http://127.0.0.1:5173 hoặc bản desktop đã build. Chọn vi/en/ja, đổi Khách hàng và Quản trị, kiểm tra trạng thái trước và sau khi dừng backend rồi bấm kiểm tra lại. Shell chỉ GET http://127.0.0.1:8765/api/v1/health với timeout 3 giây, không gửi cookie. Health chỉ xác nhận API phản hồi, không xác thực danh tính tiến trình. CORS không thay thế xác thực. Không có dữ liệu dự án, quyền admin thật hoặc thực thi lệnh.

CI dùng runner tạm thời, chỉ đọc repo, không cần secret. Bước Linux chuẩn bị thư viện WebKit trên runner. Xem docs/PROGRESS.md để phân biệt kết quả local và trạng thái CI.

## Xác minh M0.1
Xem [ma trận nghiệm thu, lệnh smoke và cách kích hoạt CI](docs/reports/M0-VALIDATION.md). ADR-009 đã chốt sidecar độc lập kết nối qua health ở M0. Runner kiểm thử quản lý tiến trình, bản desktop chưa tự chạy sidecar. Xác thực và quản lý vòng đời thuộc M1, đóng gói Installer và Portable thuộc M8.
