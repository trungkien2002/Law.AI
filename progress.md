# LAW.AI — Tiến độ

## Trạng thái hiện tại

- 29/10/2026: backend đã kết nối model nic-luat-lao-dong-5278:latest + RAG, lưu lịch sử SQLite theo tài khoản; web Vercel hoạt động qua HTTPS tunnel. Code backend b9c822e và bản kiểm readiness 2eec6b9 đã push main, GitHub tự deploy production. 10 regression đạt, build/frontend/browser/public smoke đạt; runtime đang chạy, dữ liệu được giữ.
- Bước tiếp: nhóm đăng ký tài khoản và thử; cần giữ máy/model/backend/tunnel chạy. Nếu muốn hoạt động liên tục, chốt domain/tunnel cố định hoặc máy chủ GPU. Chưa triển khai dịch vụ 24/7, Google, xác minh email/recovery.

## 29/10/2026 — Kết nối AI, lưu lịch sử và triển khai Vercel

- Đọc chat Đánh giá ý tưởng AI lĩnh vực luật; xác minh config, tags Ollama và health bridge đều model5278. Bridge ban đầu nạp bản answer_presentation cũ, đã dùng launcher sở hữu dự án để reload khi không busy; hash helper mới 88cd648e..., giữ nguyên trọng số/dữ liệu/prompt.
- Triển khai FastAPI/SQLite riêng, auth/register/login/logout/me/password, hội thoại CRUD (xóa=archive), async chat polling, idempotency, hàng đợi 1 worker, feedback, backup/export local. SQLite giữ tin nhắn/error/quality và thông tin nguồn; câu hỏi được commit trước inference. Không dùng SQLite trong Vercel ephemeral runtime.
- Frontend chuyển sang auth thật/history API; đọc phân trang đầy đủ, tiếp tục lấy câu trả lời sau reload, bỏ fallback Google local, khóa ghi đè API production, thêm đổi mật khẩu/giải thích lưu trữ và ẩn Google chưa cấu hình. Không đổi phong cách giao diện.
- 8 API regression đạt: auth/IDOR, session revocation, history/restart/follow-up, idempotency, feedback/archive, background/disconnect, inference failure/retry, validation/CORS/body size/rate limits, đổi mật khẩu, 105 hội thoại phân trang và phục hồi lượt bị gián đoạn. Có cảnh báo TestClient/httpx deprecated từ Starlette, không lỗi kiểm thử. TypeScript + Vite build đạt.
- Browser local: đăng ký QA, gửi câu hỏi giữ bằng, reload khi đang chờ, nhận đáp án/nguồn từ5278; hỏi tiếp, lưu đủ4tin. Restart backend và smoke vẫn đọc đúng4tin; logout token cũ bị từ chối.
- Vercel: cài CLI65.7.0/plugin user scope/MCP OAuth, link lawai, deploy production READY (dpl_cndzvMRmcprdaGZi28HnXGFN4Tbv), health public model5278/rag_ready=true. CLI có quyền account trungkien2002, MCP tools chờ nạp ở phiên sau; chưa xác nhận list_teams qua MCP.
- Browser production đăng nhập cùng QA thấy lại hội thoại local; gửi câu hỏi Điều25/thử việc trên Vercel, reload trong khi chờ rồi nhận đáp án/nguồn. Smoke public xác nhận4tin cũ và2tin mới, đúng nic_model_used5278, không chèn lời dẫn nguồn kỹ thuật, tokenlogout bị thu hồi. Console không có lỗi/cảnh báo. Bằng chứng tại output/verification và output/playwright/production-chat.png (không commit dữ liệu người dùng).
- Smoke này chỉ chứng minh đường truyền/model/lưu lịch sử; câu trả lời model còn có lỗi nội dung/diễn đạt như các đánh giá trước, không sửa model hoặc chứng nhận đúng pháp lý trong công việc backend.
- Cloudflared2026.10.5 được tải chính thức và kiểm SHA256 khớp release. Tunnel chỉ tới8000, không mở11434/11435. Đã kiểm launcher Start-Team-Test tái sử dụng dịch vụ/tunnel mà không deploy lặp.
- Tất cả runtime/DB/QA/session/binary/cache/log đều bị .gitignore; .vercelignore loại backend/scripts/runtime khỏi upload Vercel. README cập nhật hướng dẫn vận hành và giới hạn. Đã push b9c822e, remote SHA khớp, Vercel dpl_5oD3FyAQdAhhzUW3UgJ6hDbJ482p READY với meta.githubCommitSha khớp; bản public đã ẩn Google chưa cấu hình.
- Kiểm tra SQLite integrity=ok, export6tin không có password hash/session, public smoke sau restart vẫn đọc đáp án/model5278. Health còn kiểm tags Ollama thật để không báo RAG sẵn sàng khi kho model chưa bật/chọn sai; có regression từ chối model460/bridge chọn sai, không fallback.
- Kiểm cuối: 10 regression đạt (12,76giây), public health rag_ready=true sau restart; script PowerShell parse đạt và launcher Start-Team-Test chạy lại không gây deploy lặp. Working tree sạch sau đồng bộ code; commit2eec6b9 xác nhận remote. Bản cập nhật hồ sơ này không đổi runtime.
