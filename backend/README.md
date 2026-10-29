# LAW.AI backend — thử nghiệm nhóm

Web: https://lawai-eight.vercel.app . Mã backend chạy trên máy có model, không đưa trọng số hoặc SQLite lên Vercel.

Luồng: trình duyệt → `/api` trên Vercel → HTTPS tunnel → FastAPI `127.0.0.1:8000` → bridge RAG `127.0.0.1:11435` → Ollama `127.0.0.1:11434`.

## Model được kết nối

Đã đối chiếu chat **Đánh giá ý tưởng AI lĩnh vực luật** và `../NIC Finetune AI/configs/chat_runtime.json`: `nic-luat-lao-dong-5278:latest`, Qwen3-4B-Instruct-2507 fine-tune học nối từ 460, Q8_0. Backend chỉ gọi alias RAG chính và kiểm tra đúng model; không dùng 460 hoặc model khác làm fallback. Không train hoặc đổi trọng số trong công việc này.

Dùng lại pipeline truy xuất, giới hạn nguồn, repair một lần, nội dung trả lời và link metadata hiện có. Không thêm lời dẫn kỹ thuật vào đáp án. Chất lượng pháp lý không được chứng nhận bởi việc tích hợp web. Chỉ metadata kiểm tra hẹp được lưu, không gán nhãn đúng luật từ việc API chạy thành công.

## Khởi động

Máy Windows có Python 3.12+ và Node 24:

```powershell
./scripts/Setup-Backend.ps1
npm ci
npm run build
./scripts/Start-Backend.ps1
```

Mở http://127.0.0.1:8000 . Đăng ký tài khoản riêng; không có tài khoản/mật khẩu mặc định.

Để nhóm dùng web Vercel, nhấp **Start-Team-Test.cmd**. Script khởi động bridge dự án và backend, tái sử dụng tunnel đang chạy; nếu tunnel đã mất, tạo tunnel mới, cập nhật rewrite và deploy Vercel. Cần đăng nhập Vercel CLI sẵn. Nếu kho Ollama dự án chưa hoạt động, mở tool/model service dự án trước; script không tự chọn kho model khác.

Quick Tunnel dành cho test: không bảo đảm uptime, địa chỉ thay đổi khi tiến trình dừng. Máy/GPU, mạng, Ollama, bridge, backend và tunnel phải chạy để web trả lời. Đóng cửa sổ launcher không tắt các tiến trình nền. Cho nhu cầu liên tục, chuyển sang named tunnel/domain cố định hoặc máy chủ GPU; không coi cấu hình hiện tại là dịch vụ 24/7.

Đặt cấu hình backend trong `backend/.env` bằng cách chép `.env.example`. `LAWAI_ALLOWED_EMAILS` là danh sách email được phép tự đăng ký; để trống cho phép đăng ký thử nghiệm. Đây là giới hạn tên tài khoản, chưa xác minh sở hữu email. `LAWAI_REGISTRATION=false` khóa đăng ký mới. Google/OAuth, gửi email xác minh và khôi phục mật khẩu chưa triển khai; nút Google ẩn trên bản production.

Production frontend: `VITE_USE_MOCK=false`, `VITE_AUTH_MODE=bearer`, `VITE_REQUIRE_AUTH=true`, `VITE_HISTORY_MODE=api`, `VITE_API_BASE_URL=/api`; đã có trong `.env.production`. Không sửa API URL bằng Cài đặt ở production để tránh chuyển token sang máy chủ khác. File `.vercelignore` loại toàn bộ backend/runtime/data khỏi upload Vercel.

## Lịch sử và dữ liệu

- SQLite: `backend/data/lawai.sqlite3`, WAL và giao dịch ghi nguyên tử. Tài khoản, hội thoại, từng câu hỏi/đáp án, nguồn, metadata kiểm tra, lỗi, thời gian và đánh giá được lưu. Không tự xóa lịch sử theo thời gian.
- Mỗi tài khoản chỉ đọc/sửa/ẩn hội thoại của mình. Đăng nhập từ trình duyệt khác vẫn nhận lịch sử cùng tài khoản. Không dùng localStorage làm nơi lưu lịch sử production. Các hội thoại demo cũ ở localStorage không tự nhập vào database.
- Nút xóa thực hiện **ẩn/lưu trữ**; bản gốc vẫn nằm trong DB, phù hợp yêu cầu giữ toàn bộ lịch sử thử nghiệm. Nội dung này được thông báo trong Cài đặt. Chưa có cơ chế xóa vĩnh viễn qua web.
- Câu hỏi và placeholder đáp án được commit trước khi gọi AI. POST trả 202 và mã công việc; web thăm dò kết quả. Đóng/tải lại trang hoặc dừng chờ không hủy việc lưu. Mở lại hội thoại đang xử lý sẽ tiếp tục chờ. Nếu backend bị tắt đột ngột, giữ câu hỏi và đánh dấu lỗi khi khởi động lại; người dùng có thể thử lại.
- Một worker AI, tối đa 30 lượt chờ, mỗi tài khoản tối đa một lượt đang xử lý. Khi bridge đang dùng bởi desktop, trả lỗi có thể thử lại, không gọi model dự phòng. Mỗi HTTP poll ngắn; inference timeout 1250 giây vì pipeline có thể sinh/repair hai lần. Web chờ tối đa 45 phút gồm thời gian hàng đợi.
- Lưu toàn bộ lịch sử nhưng chỉ cấp tối đa 40 tin gần nhất/95.000 ký tự cho pipeline RAG; pipeline còn giới hạn token riêng. Không gửi toàn bộ database vào context và không xóa lịch sử cũ để giới hạn context.
- Có backup SQLite nhất quán khi khởi động, dừng bình thường và mỗi 24 giờ đang chạy; không tự xóa backup. Ổ đĩa/hệ thống quyền của máy chủ phải bảo vệ cả database, logs RAG và backup.

Lệnh quản trị **chỉ trên máy chủ**, không cung cấp endpoint public:

```powershell
backend/.venv/Scripts/python.exe -m backend.manage backup
backend/.venv/Scripts/python.exe -m backend.manage export
```

Export JSON gồm tài khoản (không mật khẩu), hội thoại kể cả đã ẩn, tin nhắn/metadata/đánh giá. Không export session hoặc password hash. Backup SQLite chứa cả hash mật khẩu/phiên, cần giữ riêng, không đưa lên GitHub. Khôi phục khi backend đã dừng, từ backup SQLite nhất quán; giữ bản DB cũ để đối chiếu và không tái dùng WAL/SHM của DB khác.

## API

`POST auth/register`, `POST auth/login`, `GET auth/me`, `POST auth/logout`, `POST auth/password`; `GET/POST conversations`, `GET/PATCH/DELETE conversations/:id`; `POST chat`, `GET chat/:assistantId`, `POST feedback`; prefix `/api`. Chat gửi `{conversation_id, message, request_id}`. Cùng request_id/cùng nội dung trả cùng công việc; nội dung khác bị 409. Lỗi validation không echo dữ liệu đầu vào.

## Bảo vệ và giới hạn thử nghiệm

Áp dụng các yêu cầu liên quan từ [OWASP ASVS 5.0.0](https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en): 1.2.4 truy vấn tham số hóa; 2.2 kiểm tra schema/độ dài; 6.2.1/6.2.4 mật khẩu 15–128 ký tự, đối chiếu danh sách 10.000 mật khẩu phổ biến; 11.4.2 scrypt N=131072/r=8/p=1 và salt ngẫu nhiên; 7.2/7.4 token CSPRNG 256-bit, DB chỉ lưu SHA-256 và logout thu hồi; 8.2.2 phân quyền theo owner; 12.2 HTTPS public; 13.2.4 upstream cố định loopback; 14.3.2 no-store; 16.5 lỗi ngoài dự kiến không lộ nội bộ. Đây là các biện pháp triển khai, không phải chứng nhận đạt toàn bộ ASVS.

Session tối đa 7 ngày, idle 24 giờ; tối đa 5 phiên/tài khoản, phiên lâu nhất bị thu hồi khi thêm phiên thứ sáu. Đổi mật khẩu yêu cầu mật khẩu hiện tại và thu hồi mọi phiên cũ. Không có MFA/email recovery; dùng trong đợt test nhóm. Bearer lưu sessionStorage; ghi nhớ đăng nhập mới dùng localStorage theo frontend có sẵn.

Rate limit lưu SQLite: đăng ký 10/IP/giờ; đăng nhập 60/IP/15 phút và 10/IP+email/15 phút; chat 60/tài khoản/giờ; tạo hội thoại 120/tài khoản/giờ; đổi mật khẩu 5/tài khoản/15 phút. Sau tunnel tất cả request có thể dùng cùng IP loopback; không tin X-Forwarded-For từ client để tránh giả IP. Không đặt khóa model trong biến VITE_. Chỉ `dist/assets`, favicon và các route SPA đã cho phép được phục vụ; không mount root repository. API docs public tắt.

Danh sách mật khẩu: [SecLists 10k-most-common.txt](https://github.com/danielmiessler/SecLists/blob/master/Passwords/Common-Credentials/10k-most-common.txt), dùng để chặn mật khẩu phổ biến; không phải dữ liệu người dùng của dự án.

Tham khảo triển khai: [FastAPI CORS](https://fastapi.tiangolo.com/tutorial/cors/), [lifespan](https://fastapi.tiangolo.com/advanced/events/), [testing](https://fastapi.tiangolo.com/tutorial/testing/), [Vercel Vite SPA](https://vercel.com/docs/frameworks/frontend/vite), [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

## Kiểm thử

```powershell
backend/.venv/Scripts/python.exe -m pytest backend/tests -q --basetemp=backend/data/test-run -p no:cacheprovider
npm run build
```

API regression dùng dịch vụ giả để kiểm hành vi lưu trữ/phân quyền/lỗi/đổi mật khẩu/idempotency. Smoke với model thật và kiểm trình duyệt được ghi trong progress.md; không dùng smoke để kết luận chất lượng pháp lý.
