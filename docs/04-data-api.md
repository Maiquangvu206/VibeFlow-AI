# Dữ liệu và API
## Mô hình logic (UUID, UTC timestamps)
| Entity | Trường chính |
|---|---|
| projects | id, name, source_kind, workspace_ref, status, active_baseline_id |
| conversations/messages | id, project_id, conversation_id, role, content, created_at |
| documents/document_versions | id, project_id, document_id, storage_ref, sha256, mime, version |
| requirements/requirement_versions | id, project_id, requirement_id, revision, text, acceptance |
| baselines/baseline_items | id, project_id, revision, requirement_version_id |
| change_requests/assessments | id, project_id, base_baseline_id, status, impact_json |
| proposals/decisions/approvals | id, project_id, target_id, target_hash, actor, verdict, rationale |
| profiles/policy_versions | id, scope, project_id nullable, revision, config_json, hash |
| roles/agents | id, role_id, capabilities, provider_ref, status |
| providers/quota_events | id, credential_ref, model, usage, limit_source, reset_at |
| tasks/task_dependencies | id, project_id, baseline_id, policy_id, status, dependency_id |
| task_runs/checkpoints | id, project_id, task_id, lease_until, attempt, artifact_ref, status |
| artifacts/git_records | id, project_id, task_id, sha256, commit_sha, type |
| events/audit_logs | id, project_id nullable, seq, actor, action, redacted_payload |
| devices/sessions | id, device_id, token_hash, expiry, revoked_at |
| knowledge_entries | id, scope, project_id nullable, provenance, approved, content |

FK composite (project_id,id) cho quan hệ thuộc dự án; unique revision theo entity; index project_id/status, event seq, message timestamp. Không lưu secret thật. File blob ngoài DB theo ID sinh bởi hệ thống, kiểm tra hash; không dùng tên file upload làm đường dẫn. Migration Alembic; backup DB nhất quán + manifest blobs; restore kiểm tra hash và schema. Xóa dự án cần xác nhận, dừng task và xử lý retention.

## REST /api/v1
| Method | Path | Ý nghĩa |
|---|---|---|
| GET | /health | readiness tối thiểu, không lộ secret |
| GET/POST | /projects | danh sách/tạo |
| GET | /projects/{id} | chi tiết |
| GET/POST | /projects/{id}/messages | lịch sử/gửi PM |
| POST | /projects/{id}/documents | upload có giới hạn |
| GET | /projects/{id}/baselines | phiên bản |
| GET/POST | /projects/{id}/changes | change request |
| POST | /projects/{id}/approvals | duyệt target hash |
| GET | /projects/{id}/tasks | tiến độ |
| POST | /projects/{id}/actions | pause/resume/cancel |
| GET/PUT | /projects/{id}/policy | xem/tạo revision |
| GET/POST | /providers | metadata/cấu hình secret qua kênh admin |
| POST | /system/emergency-stop | dừng toàn bộ |
| GET | /events?after=seq | replay sự kiện được phép |
| WS | /ws | realtime có auth và reconnect |

Response lỗi: code, message, request_id, details đã lọc. 401 chưa auth, 403 thiếu quyền, 404 không tồn tại/ngoài scope, 409 revision conflict, 422 validation, 429 rate limit. Mutation có idempotency key khi phù hợp; optimistic concurrency bằng revision. Event gồm seq, type, project_id, timestamp, payload; client deduplicate và replay sau reconnect. Không truyền token trong URL. OpenAPI sinh từ FastAPI, TS client sinh từ contract. Đây là thiết kế logic, chưa phải migration hoặc API đã chạy.

## Phần đã triển khai M1
Schema 001 gồm control, projects, workspaces, profiles, memory, policies, approvals, audit, checkpoints và leases. ID chính dùng UUID, seq audit là thứ tự phân trang. created theo UTC, expires theo Unix time. Các quan hệ approval, lease và policy dùng khóa ghép theo project. Bảng audit kiêm lịch sử sự kiện M1, chưa có outbox phát sự kiện ra client.
HTTP chỉ public health trên loopback. Các operation quản trị nội bộ gồm status, initialize, backup, checkpoint, restore, pause, stop, resume và revoke. Restore tạo bản sao checkpoint mới nhất. Lệnh snapshot(source,target) trong storage chỉ dùng nội bộ để sao lưu hoặc phục hồi DB sang đích chưa tồn tại. Không chạy lệnh từ payload.
