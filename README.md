# VibeFlow AI
Baseline sản phẩm 1.0 | Trạng thái: M0 đã nghiệm thu, M1 chờ xác minh | [Apache-2.0](LICENSE) cho mã nguồn.

Công ty phần mềm AI cá nhân, local-first, đa nền tảng. Người dùng là khách hàng; Local PM tiếp nhận yêu cầu, đánh giá và điều phối AI Member qua API miễn phí.

## Bắt đầu với Codex
1. Kiểm tra git status và đọc docs/PROGRESS.md trước khi sửa checkout hiện có.
2. Đọc AGENTS.md, docs/00-baseline.md và toàn bộ tài liệu theo thứ tự.
3. Dùng CODEX_START.md làm prompt khởi động. M0 đã đạt ở 1754217. Dừng ở M1 trước khi triển khai M2.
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

## Chạy nền tảng trong môi trường phát triển cách ly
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
uv run --offline --locked ruff check vibeflow tests sidecar.py smoke.py managed_smoke.py
uv run --offline --locked mypy vibeflow tests sidecar.py smoke.py managed_smoke.py
uv run --offline --locked python -m pytest -q
uv run --offline --locked python sidecar.py --check
uv run --offline --locked pyinstaller --collect-submodules keyring.backends --onedir --name vibeflow-api sidecar.py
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

## Xác minh M0.2
Xem [ma trận nghiệm thu, lệnh smoke và cách kích hoạt CI](docs/reports/M0-VALIDATION.md). ADR-009 đã chốt sidecar độc lập kết nối qua health ở M0. Runner kiểm thử quản lý tiến trình, bản desktop chưa tự chạy sidecar. Xác thực và quản lý vòng đời thuộc M1, đóng gói Installer và Portable thuộc M8.

## M1 · Security Center

Xem [báo cáo M1](docs/reports/M1-VALIDATION.md) và [ranh giới tin cậy](docs/06-security.md). Chỉ dùng dữ liệu thử và bản build tự kiểm tra trong VM riêng. M1 không có AI thật, LAN, plugin hay thực thi lệnh dự án.

1. Thực hiện các bước chuẩn bị và build phía trên. Không dùng lại venv hoặc sidecar khác OS. Các bài kiểm tra mở loopback nội bộ cần cổng 8765 trống.
2. Từ gốc chạy python scripts/test_desktop_policy.py -v, python backend/smoke.py rồi python backend/managed_smoke.py trong VM. Bước cuối tạo hồ sơ tạm và thử dừng, thu hồi phiên, xung đột cổng.
3. Để chạy tương tác sau build desktop, đặt nguyên thư mục backend/dist/vibeflow-api cạnh executable vibeflow trong thư mục riêng chỉ người dùng kiểm soát. Không trỏ đến symlink, ổ dùng chung hoặc binary tải ngoài. Không khởi động sidecar riêng trong chế độ này.
4. Chạy executable desktop với tham số --managed. Vào Quản trị, mở Tổng quan và chọn khởi tạo nếu muốn tạo vùng dự án. Xem ID trước thao tác. Dùng Làm mới để cập nhật mẫu tài nguyên và nhật ký. Sau thu hồi, timeout 15 phút, crash hoặc xung đột cổng, kiểm tra tiến trình và mở lại ứng dụng. Không tự khởi động lại nhiệm vụ.
5. Web hoặc desktop mặc định không có kênh quản trị. Health có thể online khi phiên quản trị không khả dụng. Không chạy trực tiếp sidecar --managed hoặc chuyển hướng stdout vào log.

Dữ liệu nằm trong thư mục VibeFlowAI thuộc LOCALAPPDATA (Windows), Library/Application Support (macOS), XDG_DATA_HOME hoặc .local/share trong home (Linux). Chỉ dùng thư mục mới riêng cho thử nghiệm. Bản sao database tên UUID.db không chứa blob workspace. Checkpoint và bản phục hồi nằm dưới storage với tên UUID mới. Không thay thế dữ liệu đang dùng.
