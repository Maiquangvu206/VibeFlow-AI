# Roadmap, milestone và kiểm thử
Mỗi milestone có gate; không triển khai tất cả trong một lượt. M0–M1 là ưu tiên hiện tại.
| Mốc | Công việc | Gate |
|---|---|---|
| M0 | scaffold monorepo, health API, UI shell, i18n, fake adapter, lint/test, CI 3 OS | build/test cơ bản, hướng dẫn chạy, không secret |
| M1 | SQLite migration, project scope, policy resolver, audit, sandbox gateway fail-closed, credential adapter | test isolation, policy, recovery, deny host |
| M2 | Client Portal, upload, chat history, baseline, change request, approval | hai dự án độc lập, lịch sử bất biến |
| M3 | Ollama PM, feasibility, proposal, structured output | fake + smoke local opt-in, chưa duyệt không execute |
| M4 | provider adapters, free-only router, Director, dynamic roles, scheduler | 429/fallback/quota/fairness tests |
| M5 | sandbox patch/test/review, Git, checkpoint, handover | dự án mẫu hoàn chỉnh, crash recovery, security tests |
| M6 | remote PWA, pairing, LAN/Tailscale, preview | mobile/tablet test, revoke, isolation |
| M7 | profile UI, knowledge sharing, extension contracts | import validation, no cross-project leak |
| M8 | installer/portable, docs, license, release CI | 3 OS smoke install/uninstall, checksum, release checklist |

## M0 task chi tiết
- M0-01: kiểm tra môi trường, ghi ADR toolchain, tạo cấu trúc thư mục và lockfiles.
- M0-02: FastAPI health + pytest; backend chỉ loopback; cấu hình dev rõ ràng.
- M0-03: React shell Client/Admin, i18n vi/en/ja, Vitest; Tauri shell kết nối health.
- M0-04: interface LocalRuntime, Provider, Executor với fake adapter; executor mặc định deny.
- M0-05: CI matrix Windows/Linux/macOS, lint/typecheck/unit/build; README chạy dev, progress.
## M1 task chi tiết
- M1-01: migration projects/events, repository scope, transaction và backup smoke.
- M1-02: policy schema/resolver, versioning, conflict tests.
- M1-03: auth local/session, credential adapter, audit redaction.
- M1-04: sandbox capability probe và gateway; fake test + opt-in integration sandbox thật.
- M1-05: scheduler lease skeleton, persistent emergency stop, crash/restart test.

## Test strategy
Unit: policy, state machine, router, quota, path validation. Integration: SQLite/migrations, API auth, fake providers, sandbox opt-in. E2E: create → chat → approval → task → handover; change request; two projects; remote reconnect. Security: docs/06 matrix. CI không dùng API key thật; không chạy workload không tin cậy trên runner có secret. Benchmark ghi OS/CPU/RAM/GPU/model, latency, peak RAM, slots, quota. Không công bố hỗ trợ OS chỉ vì build thành công; cần smoke test cài/chạy/gỡ.

## Xác minh M0.1 theo ADR-009
Trên từng OS ghi riêng compilation, build, kiểm tra executable độc lập, khởi động và dừng sidecar, health, WebView online và offline. Chỉ tính kết quả đã chạy cho đúng revision. Xem [báo cáo](reports/M0-VALIDATION.md). Xác thực và vòng đời ứng dụng thuộc M1, Installer và Portable thuộc M8.
