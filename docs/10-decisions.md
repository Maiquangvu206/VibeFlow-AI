# ADR và vấn đề mở
| ID | Quyết định đề xuất | Lý do / trạng thái |
|---|---|---|
| ADR-001 | Modular monolith, backend độc lập UI | đơn giản vận hành local; đề xuất |
| ADR-002 | Tauri/React/Python/FastAPI/SQLite | đa nền tảng, AI ecosystem; cần spike build |
| ADR-003 | State machine tự phát triển trước LangGraph | kiểm soát state/lease; đề xuất |
| ADR-004 | OCI sandbox + VM adapter | fail closed; cần test theo OS |
| ADR-005 | FTS5 trước vector DB | giảm tài nguyên; đề xuất |
| ADR-006 | PWA + LAN/Tailscale | không cần server trung tâm; cần TLS spike |
| ADR-007 | Free-only mặc định | không tự phát sinh phí; custom provider phải xác minh policy |
| ADR-008 | Profile versioned, system safety bất biến | traceability; đề xuất |

## Vấn đề cần xác minh bằng spike, không tự coi là đã chốt
- Toolchain và dependency versions, Rust/Python sidecar packaging, Linux distro/CPU support.
- Local model mặc định, RAM/VRAM tối thiểu, số task song song.
- Free API provider/model hiện còn miễn phí, quota và điều khoản dữ liệu.
- Sandbox thực tế trên từng OS, disk quota, GPU limits, network isolation.
- TLS LAN/Tailscale, background lifecycle, signing/notarization và chi phí.
- Plugin SDK trust model, cơ chế cài đặt và quyền; không chạy plugin tùy ý trong MVP.
- Tên VibeFlow AI chưa kiểm tra trùng tên/thương hiệu.

Mọi ADR mới ghi ngày, context, options, decision, consequences, status. Quyết định ảnh hưởng baseline cần người dùng duyệt.

## ADR-009 · 14/12/2026 · Toolchain M0 (đã nghiệm thu M0 tại 1754217)
Cần một shell dùng chung cho web và desktop. Chọn npm workspaces thay cho nhiều bộ dependency riêng, Node 24 cho CI, TypeScript strict, React 19, Vite, Vitest, i18next và Tauri 2. Backend Python 3.13, uv, FastAPI, Pydantic 2, Uvicorn, pytest, mypy strict và Ruff. Giữ backend độc lập. Thử PyInstaller onedir thay cho yêu cầu Python trên máy đích. Đổi lại cần build theo OS và kiểm tra binary trước phát hành.
Máy Windows x64 có Node 24.16.0, npm 11.13.0, Python 3.13.7, Docker CLI 29.9.2, thiếu Cargo/rustc trong PATH. Dùng container Linux cho kiểm thử cục bộ. Không suy ra hỗ trợ native từ kết quả Linux.
Baseline 1, 12, 14, 15 định hướng nền tảng, giấy phép, ngôn ngữ và phạm vi. Giữ 2–6, 9–11 ở ranh giới dịch vụ và adapter cho các mốc sau. 7–8 chờ M6, 13 chờ M8. Chưa cần SQLite, AI, remote hay phân phối trong M0.
Quyết định M0.1 ngày 14/12/2026 theo xác nhận của chủ sản phẩm
- M0 kiểm tra executable độc lập và kết nối từ Tauri qua health trên Windows, Linux, macOS. Bộ test quản lý hai tiến trình trong runner cách ly, chỉ dùng loopback nội bộ khi smoke. Không cấp quyền shell cho WebView.
- M1 hoàn thiện bảo mật, xác thực và quản lý vòng đời tiến trình. Health M0 không chứng minh danh tính backend.
- M8 đóng gói chính thức sidecar trong Installer và Portable. Không nhúng hoặc tự khởi động sidecar ở bản desktop M0.

## ADR-010 · 14/12/2026 · Kênh quản trị M1 (native PASS tại 74aa10a, chờ kiểm tra bản sửa)
Cần xác thực mà không đưa bearer token vào WebView hoặc vào một listener giả trên cổng cố định. Đã cân nhắc HTTP quản trị và pipe ẩn danh. Chọn pipe riêng do Tauri mở tới sidecar onedir trong cùng thư mục build được tin cậy. Health HTTP vẫn tối thiểu. Hệ quả là phải mở desktop với --managed, chưa quản trị từ trình duyệt, không tự tìm binary trong PATH. Không đổi mốc đóng gói M8. Cần kiểm tra native và tính toàn vẹn bản phân phối trước sử dụng thực.

## ADR-011 · M1 · Xác minh Docker và vault trên runner tạm

Chọn supervisor Linux tách khỏi desktop, chỉ chạy hai workload lành tính qua gateway. Không gắn socket vào container, không chạy code project trên host. Giữ mặc định từ chối nếu thiếu provider. Chưa cho phép workload tổng quát. Mỗi job main kiểm tra vault native bằng giá trị giả trong tài khoản tạm, Linux dùng phiên D-Bus riêng. Không đưa quyền này vào PR. Kết quả skipped không đủ nghiệm thu. Kiểm thử UI tự động từng milestone, kiểm tra thủ công sau MVP theo quyết định người dùng.
