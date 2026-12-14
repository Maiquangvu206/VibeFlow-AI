# Yêu cầu chức năng và nghiệm thu
| ID | Yêu cầu | Tiêu chí nghiệm thu |
|---|---|---|
| FR-01 | Tạo/import/clone dự án | ID riêng, workspace riêng; import sao chép mặc định; không sửa nguồn gốc |
| FR-02 | Chat PM và tài liệu | Lưu lịch sử theo project; PDF/DOCX/TXT/MD; file lỗi báo rõ |
| FR-03 | Phân tích khả thi | PM trả kết luận, giả định, rủi ro, câu hỏi, phương án; chưa duyệt không chạy code |
| FR-04 | Baseline yêu cầu | Duyệt tạo snapshot bất biến; task tham chiếu phiên bản |
| FR-05 | Change request | Có impact analysis, quyết định, phiên bản mới; giữ bản cũ |
| FR-06 | Policy cá nhân/dự án | Resolve có nguồn gốc, phát hiện xung đột, kiểm tra commit và công nghệ |
| FR-07 | Director và nhân sự động | Tạo vai trò logic, gán task theo năng lực/quota; không tạo tài khoản API |
| FR-08 | Provider | Adapter Ollama và ít nhất một free API đã xác minh; fake adapter test; custom endpoint có kiểm soát |
| FR-09 | Scheduler | Hai project độc lập, giới hạn slot, retry hữu hạn, lỗi A không dừng B |
| FR-10 | Execution | Patch trong workspace, test trong sandbox, chặn đường dẫn ngoài phạm vi |
| FR-11 | Git | Commit thực tế theo policy, không tự push; liên kết task/commit |
| FR-12 | Recovery | Restart không mất trạng thái đã commit; task dang dở được đối soát |
| FR-13 | Remote | Ghép thiết bị, xem tiến độ/chat/duyệt/dừng; thu hồi phiên có hiệu lực |
| FR-14 | Preview | Proxy preview riêng dự án, xác thực, không lộ host port tùy ý |
| FR-15 | Handover | Xuất source, hướng dẫn, test report, lỗi còn tồn tại; không kèm secret |
| FR-16 | Admin | Cấu hình runtime, API, quota, profile, tài nguyên, audit, emergency stop |
| FR-17 | Mở rộng | Manifest có version/capabilities; adapter mẫu, plugin không tự chạy khi import |
| FR-18 | Phân phối | Build/test trên 3 OS, installer/portable, UI vi/en/ja |

## Phi chức năng
NFR-01: không chạy mã không tin cậy trên host. NFR-02: secret lưu OS keyring, không log. NFR-03: local-first, telemetry tắt, gửi cloud phải theo policy. NFR-04: free-only mặc định, model không xác minh giá bị chặn. NFR-05: giới hạn CPU/RAM/disk/slot/time, không hứa giới hạn GPU nếu runtime không hỗ trợ. NFR-06: dữ liệu bền vững, migration và backup/restore có test. NFR-07: accessibility mục tiêu WCAG 2.2 AA, keyboard và responsive. NFR-08: benchmark ghi cấu hình máy, không đặt số hiệu năng giả định thành cam kết.
