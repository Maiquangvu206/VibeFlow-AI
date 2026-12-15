# Rủi ro bảo mật còn mở

Các mốc dưới đây là đề xuất xử lý. Chưa phê duyệt ngoại lệ. Không chạy mã AI tùy ý. ADR-011 chỉ cho phép hai workload thử đã xác định.

| ID | Rủi ro | Mức | Mốc | Điều kiện đóng | Giới hạn trong khi mở |
|---|---|---|---|---|---|
| SEC-01 | Giả mạo sidecar | Cao | M8 | Kiểm chứng chữ ký và manifest toàn bộ onedir trên ba OS, từ chối binary và thư viện bị thay | Chỉ chạy bản build trong vùng tin cậy, chưa phát hành |
| SEC-02 | Lộ backup | Cao | M5 trước bàn giao | Mã hóa xác thực DB và blob, khóa ngoài bản sao, test sai khóa, sửa dữ liệu và phục hồi | Chỉ dùng dữ liệu thử trong vùng riêng, không xuất backup nhạy cảm |
| SEC-03 | Đổi đường dẫn đồng thời | Cao | M5 trước cấp workspace | Test đổi liên kết, mount và reparse khi đọc ghi trên ba OS, không thoát root | Không cho worker truy cập workspace thật hoặc dùng thư mục có writer không tin cậy |
| SEC-04 | Cắt đuôi hoặc viết lại audit | Cao | M5 | Neo độc lập theo project, phát hiện xóa đuôi, rollback và tính lại chuỗi | Không dùng audit nội bộ làm bằng chứng chống quản trị viên |
| SEC-05 | Mất điện, daemon crash | Cao | M5 | Ngắt daemon và VM thử giữa các pha lease và backup, restart không orphan, không replay, chỉ kích hoạt snapshot hợp lệ | Không chạy workload không giám sát, giữ khóa khi chưa thu hồi |
