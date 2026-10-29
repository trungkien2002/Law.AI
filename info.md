# LAW.AI — Thông tin dự án

## Mục tiêu và phạm vi

- Dùng giao diện LAW.AI để thành viên nhóm hỏi AI pháp luật và xem lại toàn bộ lịch sử theo tài khoản. Web: https://lawai-eight.vercel.app . Người dùng yêu cầu triển khai backend và Vercel ngày 29/10/2026, sau khi model train xong.
- Checkout: `F:/NIC/Law.AI`; origin https://github.com/trungkien2002/Law.AI (private), upstream https://github.com/hoangthang183204/Law.AI . Giữ lịch sử/tác giả gốc. Không đưa dữ liệu hội thoại, mật khẩu/phiên, cache, binary cloudflared hoặc trọng số lên GitHub/Vercel.

## Model và kiến trúc

- Đã đọc chat **Đánh giá ý tưởng AI lĩnh vực luật**, đối chiếu cấu hình và dịch vụ thực tế ngày 29/10: dùng `nic-luat-lao-dong-5278:latest` + RAG. Model nền Qwen3-4B-Instruct-2507, Q8_0, học nối từ bản 460; 460 chỉ là bản đối chiếu. Không nối quality_v10 hoặc 9B; không train/chỉnh trọng số.
- Frontend Vue/Vite ở Vercel; `/api` rewrite sang HTTPS tunnel; backend FastAPI trên máy người dùng cổng loopback 8000; gọi bridge RAG hiện có 11435; bridge gọi Ollama 11434. Không mở model/bridge trực tiếp ra Internet.
- Production dùng `/api`, mock=false, auth=bearer, require_auth=true, history=api. Disable ghi đè API trong trình duyệt production để không gửi phiên tới địa chỉ khác. Google chưa cấu hình, không dùng hồ sơ local làm phiên server.
- Hợp đồng async: POST chat với request_id → 202/assistant processing → GET chat/:id. Một worker, hàng đợi tối đa 30, mỗi tài khoản tối đa một công việc đang xử lý; việc chạy tiếp khi trình duyệt dừng chờ/đóng trang. Khởi động lại backend giữ câu hỏi, đánh dấu lượt dang dở là lỗi có thể thử lại.
- Dùng nguyên pipeline RAG và cách trình bày nguồn hiện có; không chèn các lời dẫn kỹ thuật đã được người dùng yêu cầu bỏ trong chat model. Metadata kiểm tra hẹp vẫn được lưu. Smoke kết nối không chứng minh đúng pháp lý.

## Dữ liệu và tài khoản

- SQLite `backend/data/lawai.sqlite3`: users, sessions (token hash), conversations, messages (câu hỏi/đáp án/nguồn/quality/lỗi/đánh giá), audit và rate_limits. Lịch sử riêng theo owner, có lại sau đăng nhập từ trình duyệt khác; không lưu hội thoại production bằng localStorage.
- Giữ toàn bộ hội thoại, kể cả các lượt lỗi. Nút xóa chỉ ẩn khỏi danh sách, không xóa DB; đã thông báo trong Cài đặt/hộp thoại. Demo local cũ không tự nhập vào DB.
- Backup SQLite nhất quán khi khởi động, dừng bình thường, mỗi 24 giờ đang chạy; quản trị local `python -m backend.manage backup|export`. Export không có password hash/session; backup có dữ liệu nhạy cảm, giữ riêng trên máy chủ. Chưa có endpoint quản trị công khai.
- Mật khẩu 15–128 ký tự, so danh sách phổ biến, hash scrypt N=131072/r=8/p=1 với salt ngẫu nhiên. Session opaque CSPRNG 256-bit, DB lưu SHA256; tối đa 7 ngày/idle 24 giờ/5 phiên. Logout thu hồi; đổi mật khẩu cần mật khẩu cũ và thu hồi phiên cũ. Chưa MFA, xác minh email hoặc recovery.
- Mặc định mở đăng ký thử nghiệm có rate limit; có thể giới hạn tên email qua LAWAI_ALLOWED_EMAILS hoặc khóa đăng ký mới LAWAI_REGISTRATION=false trong backend/.env. Chưa xác minh sở hữu email. Không có tài khoản/mật khẩu mặc định.
- Bảo vệ bằng owner checks, validation/SQL tham số hóa, allowlist origin, upstream cố định loopback, no-store và lỗi không echo bí mật. Tham chiếu ASVS chính thức đã đọc, không chứng nhận tuân thủ đầy đủ.

## Vận hành và giới hạn

- `Start-Backend.cmd` mở dịch vụ local. `Start-Team-Test.cmd` khởi động/reuse bridge/backend/tunnel; nếu tunnel đổi thì cập nhật rewrite và redeploy bằng Vercel CLI đã đăng nhập. Script không đổi model hoặc kho Ollama.
- Model/máy, mạng, backend và tunnel phải bật trong lúc nhóm test. Cloudflare Quick Tunnel là tạm thời, không bảo đảm uptime, hostname thay đổi khi tiến trình mất. Định tuyến đang lưu trong vercel.json; endpoint runtime trong backend/data/public-endpoint.json. Chưa có domain backend cố định hoặc dịch vụ tự khởi động theo Windows.
- Có script Stop-Backend.ps1 kiểm tra process ownership và từ chối dừng khi còn lượt đang xử lý; không tắt Ollama/tunnel. Khi thay mã backend phải restart dịch vụ này riêng.
- Giữ mọi tin trong DB, chỉ cấp 40 tin gần nhất/tối đa 95.000 ký tự và ngân sách UTF-8 <200 KB cho inference; pipeline có ngân sách token riêng. Không xóa dữ liệu để giảm context.
- Chi tiết API/rate limit/setup/backup: backend/README.md. Tài khoản QA và bằng chứng thật ở backend/data, output/verification, output/playwright, đều bị ignore.

## Vercel đã xác minh

- CLI 65.7.0, authenticated `trungkien2002`; dự án lawai trong trungkien2002s-projects, Vite/Node24, Git main nối đúng repository tài khoản người dùng.
- Đã làm theo https://vercel.com/get-started.md: cài plugin vercel@openai-curated user scope, lệnh status/deploy hiện có trên đĩa; thêm MCP shared https://mcp.vercel.com và OAuth thành công. Công cụ MCP mới chưa được nạp trong turn hiện tại nên chưa gọi search_vercel_documentation/list_teams; thao tác dự án dùng CLI đã xác thực. Không ghi token/OAuth URL vào hồ sơ.
- Backend commit b9c822e đã push main và GitHub tự deploy production dpl_5oD3FyAQdAhhzUW3UgJ6hDbJ482p READY từ đúng SHA. Đã kiểm đăng nhập/lịch sử/chat thật/reload trên tên miền public; bản docs/readiness sau đó ghi trong progress.md.
