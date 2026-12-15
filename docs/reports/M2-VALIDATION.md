# M2 · Client Portal · 15/12/2026

**PASS · nghiệm thu M2** tại d34cdd740be6486e496081ca15f367da305a05c7. [Run 49482543333](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49482543333) PASS 4/4. Đã mở bốn ZIP và so SHA, XML, status và log. Mỗi OS PASS 34 pytest, 4 Vitest không skip, 2 Rust không lọc, release, sidecar, WebView, shutdown, vault. Portal IPC và Portal WebView PASS gồm hai dự án, upload, chat, duyệt, từ chối, xung đột, cách ly, đọc DB và blob sau shutdown. Đạt cổng hai dự án độc lập và lịch sử bất biến trong phạm vi M2.

| Job | Artifact | Bằng chứng riêng |
|---|---|---|
| Windows 152329344722 | 16852207112 | Credential Manager |
| Ubuntu 152329344470 | 16852167090 | Secret Service và OCI 4/4 |
| macOS 152329344545 | 16851644687 | Keychain |
| Security 152329344173 | 16851644291 | Gitleaks, npm, pip và Cargo 378 dependency |

OCI chỉ áp dụng Ubuntu. SEC-01 đến SEC-05 vẫn mở. Mở M3.

## Lịch sử trước nghiệm thu

**BLOCKED chờ CI native** cho thay đổi 06d8160 và 5170481. M1 PASS tại 91eb15b. Chưa mở M3.

## Bằng chứng theo SHA

[Run 49480673985](https://github.com/Maiquangvu206/VibeFlow-AI/actions/runs/49480673985) PASS 4/4 trên bf88c252bfdaddf1b2748e4a4096bf30e79c6873. Đã đọc log và ZIP, đối chiếu SHA status.txt. XML không có test bỏ qua. Cả ba OS PASS Tauri release và instrumented, sidecar health, Portal IPC, WebView online/offline, Security Center, shutdown và vault. WebView lần này chưa thao tác Portal.

| Runner | Job | Artifact | Kết quả |
|---|---|---|---|
| Windows | 152323090636 | 16850473864 | PASS 32 pytest, 4 Vitest, 2 Rust |
| Ubuntu | 152323090641 | 16851933086 | PASS 32 pytest, 4 Vitest, 2 Rust, OCI 4/4 |
| macOS | 152323090381 | 16851723672 | PASS 32 pytest, 4 Vitest, 2 Rust |
| Security | 152323090643 | 16851791538 | PASS Gitleaks, npm, pip, Cargo 378 dependency |

06d8160 dọn blob mới khi rollback. Trigger thử gây lỗi ghi, xác nhận lịch sử và file cũ còn nguyên. Không suy ra khả năng phục hồi sau mất điện. 5170481 thêm smoke trên profile tạm, kiểm tra trực tiếp lịch sử SQLite và bytes sau khi đóng. Docker Linux PASS 34 pytest, Ruff, mypy 34 file, 4 Vitest, Biome, tsc, build Vite, 2 test Rust bridge, node --check. Sidecar đóng gói PASS HTTP, stop và Portal IPC. rustfmt BLOCKED do image thiếu component.

Native và Security trên revision mới NOT_RUN. Sau khi chủ repo push, xác minh đúng SHA mới, đủ các bước trên và log Portal WebView PASS. Mã lỗi 50 khởi tạo, 51 tạo và chat, 52 upload, 53 baseline, 54 từ chối và duyệt thay đổi, 55 cách ly và xung đột, 56 mở lại. Kiểm thử fixture của hàm kiểm tra DB không thay thế WebView thật.

## Hồ sơ triển khai ban đầu

Đã triển khai cục bộ. Chờ kiểm tra native đúng revision. Không dùng CI M1 để kết luận M2.

- 486d726 thêm migration 002 và Portal. Dự án khách hàng thuộc vùng riêng đã khởi tạo của chủ cài đặt M1. Truy vấn theo scope và ID dự án con. Cùng chủ thấy danh sách tên. Không giả định hỗ trợ nhiều tài khoản. Mỗi tài liệu nằm ở documents/<UUID dự án>/<UUID sự kiện> trong workspace. Chỉ lưu blob và hash, không mở hoặc thực thi tài liệu.
- 31c6f40 thêm giao diện vi/en/ja. 7b7baef dùng pipe Desktop --managed, không mở API mạng. Khởi tạo vùng riêng trong Quản trị, sau đó tạo hoặc mở dự án ở Khách hàng. Chỉ dùng fixture. Chat lưu tin nhắn người dùng, PM tự động thuộc M3. Tác động thay đổi do người gửi mô tả. Duyệt riêng theo hash nội dung và phiên bản. Từ chối giữ nguyên phiên bản. Không gọi AI hoặc cấp thực thi.
- Giới hạn mỗi tệp 1 MiB, tổng 12 MiB trong vùng, 500 sự kiện mỗi dự án. TXT/MD UTF-8, PDF kiểm tra dấu đầu/cuối, DOCX kiểm tra container và hạn mức. Chưa kiểm chứng đầy đủ cấu trúc tài liệu, chưa quét malware. Lỗi DB sau tạo file có thể để lại blob chưa tham chiếu. Lịch sử chống UPDATE/DELETE trong luồng SQL thông thường, không chống chủ máy sửa DB. Đọc [backlog](../SECURITY_BACKLOG.md) trước khi dùng dữ liệu thật.
- Docker Linux PASS migration từ 001 giữ Stop, hai dự án độc lập, sai scope, upload, duyệt sai dự án, replay, phiên bản cũ sau mở lại và chặn xóa. UI Vitest với control mô phỏng kiểm tra chuyển dự án. Smoke PyInstaller kiểm tra IPC thật với token sai và tên tiếng Việt. Rust kiểm tra từ chối chèn dòng.
- Native Windows/Linux/macOS NOT_RUN trên SHA M2. Khi CI chạy, kiểm tra pytest.xml, vitest.xml, log Portal IPC PASS, Rust, managed shutdown, vault, OCI và security. Smoke WebView hiện kiểm tra Security Center. Chưa có bằng chứng tự động toàn tuyến cho thao tác tạo và duyệt qua WebView. Chưa chuyển M3.
