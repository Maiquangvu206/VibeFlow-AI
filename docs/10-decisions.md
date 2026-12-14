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
