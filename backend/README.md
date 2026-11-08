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

Mở http://127.0.0.1:8000 và hỏi ngay. Backend tự tạo phiên khách riêng, không cần tài khoản. Đăng ký/đăng nhập là tùy chọn để đồng bộ lịch sử giữa thiết bị; không có mật khẩu mặc định.

Để nhóm dùng web Vercel, nhấp **Start-Team-Test.cmd**. Script khởi động bridge dự án và backend, tái sử dụng tunnel đang chạy; nếu tunnel đã mất, tạo tunnel mới, cập nhật rewrite và deploy Vercel. Cần đăng nhập Vercel CLI sẵn. Nếu kho Ollama dự án chưa hoạt động, mở tool/model service dự án trước; script không tự chọn kho model khác.

Quick Tunnel dành cho test: không bảo đảm uptime, địa chỉ thay đổi khi tiến trình dừng. Máy/GPU, mạng, Ollama, bridge, backend và tunnel phải chạy để web trả lời. Đóng cửa sổ launcher không tắt các tiến trình nền. Cho nhu cầu liên tục, chuyển sang named tunnel/domain cố định hoặc máy chủ GPU; không coi cấu hình hiện tại là dịch vụ 24/7.

Đặt cấu hình backend trong `backend/.env` bằng cách chép `.env.example`. `LAWAI_ALLOWED_EMAILS` là danh sách email được phép tự đăng ký; để trống cho phép đăng ký thử nghiệm. Đây là giới hạn tên tài khoản, chưa xác minh sở hữu email. `LAWAI_REGISTRATION=false` khóa đăng ký mới. Gửi email xác minh, OAuth và khôi phục mật khẩu chưa triển khai; giao diện không có nút đăng nhập giả. Cấu hình đăng ký chỉ áp dụng tài khoản, không ngăn khách hỏi.

Frontend chỉ dùng API thật và history máy chủ, không còn mock hoặc fallback local. Biến công khai duy nhất cần thiết là `VITE_API_BASE_URL=/api`; API URL không được nhập/ghi đè trong Cài đặt. File `.vercelignore` loại backend/runtime/data khỏi upload Vercel.

## Lịch sử và dữ liệu

- SQLite: `backend/data/lawai.sqlite3`, WAL và giao dịch ghi nguyên tử. Tài khoản, hội thoại, từng câu hỏi/đáp án, nguồn, metadata kiểm tra, lỗi, thời gian và đánh giá được lưu. Không tự xóa lịch sử theo thời gian.
- Mỗi tài khoản hoặc khách chỉ đọc/sửa/ẩn hội thoại của chính mình. Khách có capability ngẫu nhiên256-bit, chỉ hash lưu ở DB; token lưu localStorage để nhận diện lại cùng trình duyệt, không lưu văn bản chat ở browser. Phiên khách tồn tại tối đa365ngày, không dùng chung một guest_id toàn cục. Xóa dữ liệu trang mất capability, lịch sử DB vẫn còn; đăng nhập cần thiết để mở lại trên thiết bị khác.
- Login/register nhận guest_token tùy chọn, xác minh phiên khách còn hiệu lực rồi chuyển toàn bộ hội thoại (kể cả đã ẩn) sang tài khoản trong cùng transaction và thu hồi phiên khách. Token tài khoản không được dùng để claim dữ liệu người khác. Đăng nhập sai không chuyển dữ liệu. Đăng xuất tạo khách mới, không cho khách mới xem lịch sử tài khoản.
- Nút xóa thực hiện **ẩn/lưu trữ**; bản gốc vẫn nằm trong DB, phù hợp yêu cầu giữ toàn bộ lịch sử thử nghiệm. Nội dung này được thông báo trong hộp thoại của menu từng chat. Mục xóa toàn bộ chat và điều khiển API đã được bỏ khỏi Cài đặt. Chưa có cơ chế xóa vĩnh viễn qua web.
- Câu hỏi và placeholder đáp án được commit trước khi gọi AI. POST trả 202 và mã công việc; web thăm dò kết quả. Đóng/tải lại trang hoặc dừng chờ không hủy việc lưu. Mở lại hội thoại đang xử lý sẽ tiếp tục chờ. Nếu backend bị tắt đột ngột, giữ câu hỏi và đánh dấu lỗi khi khởi động lại; người dùng có thể thử lại.
-5worker AI, tối đa30lượt chưa xong gồm5đang xử lý và25chờ; mỗi tài khoản/khách1lượt chưa xong. Bridge5slot vàOllama5luồng; desktop cùng bridge dùng chung hạn mức. Mỗi poll ngắn, bridge timeout210giây/lượt gọi; inference90giây/lần vàtối đa1repair. Câu hỏi vẫn lưu khi người dùng dừng chờ.
- Lưu toàn bộ lịch sử nhưng chỉ cấp tối đa 40 tin gần nhất/95.000 ký tự cho pipeline RAG; pipeline còn giới hạn token riêng. Không gửi toàn bộ database vào context và không xóa lịch sử cũ để giới hạn context.
- Có backup SQLite nhất quán khi khởi động, dừng bình thường và mỗi 24 giờ đang chạy; không tự xóa backup. Ổ đĩa/hệ thống quyền của máy chủ phải bảo vệ cả database, logs RAG và backup.

Lệnh quản trị **chỉ trên máy chủ**, không cung cấp endpoint public:

```powershell
backend/.venv/Scripts/python.exe -m backend.manage backup
backend/.venv/Scripts/python.exe -m backend.manage export
```

Export JSON gồm tài khoản (không mật khẩu), hội thoại kể cả đã ẩn, tin nhắn/metadata/đánh giá. Không export session hoặc password hash. Backup SQLite chứa cả hash mật khẩu/phiên, cần giữ riêng, không đưa lên GitHub. Khôi phục khi backend đã dừng, từ backup SQLite nhất quán; giữ bản DB cũ để đối chiếu và không tái dùng WAL/SHM của DB khác.

## API

`POST auth/guest`, `POST auth/register`, `POST auth/login`, `GET auth/me`, `POST auth/logout`, `POST auth/password`; `GET/POST conversations`, `GET/PATCH/DELETE conversations/:id`; `POST chat`, `GET chat/:assistantId`, `POST feedback`; prefix `/api`. Chat gửi `{conversation_id, message, request_id}`. Cùng request_id/cùng nội dung trả cùng công việc; nội dung khác bị 409. Lỗi validation không echo dữ liệu đầu vào.

## Bảo vệ và giới hạn thử nghiệm

Áp dụng các yêu cầu liên quan từ [OWASP ASVS 5.0.0](https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en): 1.2.4 truy vấn tham số hóa; 2.2 kiểm tra schema/độ dài; 6.2.1/6.2.4 mật khẩu 15–128 ký tự, đối chiếu danh sách 10.000 mật khẩu phổ biến; 11.4.2 scrypt N=131072/r=8/p=1 và salt ngẫu nhiên; 7.2/7.4 token CSPRNG 256-bit, DB chỉ lưu SHA-256 và logout thu hồi; 8.2.2 phân quyền theo owner; 12.2 HTTPS public; 13.2.4 upstream cố định loopback; 14.3.2 no-store; 16.5 lỗi ngoài dự kiến không lộ nội bộ. Đây là các biện pháp triển khai, không phải chứng nhận đạt toàn bộ ASVS.

Session tài khoản tối đa7ngày/idle24giờ; session khách tối đa365ngày/idle365ngày; tối đa 5 phiên/tài khoản, phiên lâu nhất bị thu hồi khi thêm phiên thứ sáu. Đổi mật khẩu yêu cầu mật khẩu hiện tại và thu hồi mọi phiên cũ. Không có MFA/email recovery; dùng trong đợt test nhóm. Bearer lưu sessionStorage; ghi nhớ đăng nhập mới dùng localStorage theo frontend có sẵn.

Rate limit lưu SQLite: tạo phiên khách120/IP/giờ và chat khách thêm120/IP/giờ để tránh tạo phiên liên tục vượt hạn mức; đăng ký 10/IP/giờ; đăng nhập 60/IP/15 phút và 10/IP+email/15 phút; chat 60/tài khoản/giờ; tạo hội thoại 120/tài khoản/giờ; đổi mật khẩu 5/tài khoản/15 phút. Sau tunnel tất cả request có thể dùng cùng IP loopback; không tin X-Forwarded-For từ client để tránh giả IP. Không đặt khóa model trong biến VITE_. Chỉ `dist/assets`, favicon và các route SPA đã cho phép được phục vụ; không mount root repository. API docs public tắt.

Danh sách mật khẩu: [SecLists 10k-most-common.txt](https://github.com/danielmiessler/SecLists/blob/master/Passwords/Common-Credentials/10k-most-common.txt), dùng để chặn mật khẩu phổ biến; không phải dữ liệu người dùng của dự án.

Tham khảo triển khai: [FastAPI CORS](https://fastapi.tiangolo.com/tutorial/cors/), [lifespan](https://fastapi.tiangolo.com/advanced/events/), [testing](https://fastapi.tiangolo.com/tutorial/testing/), [Vercel Vite SPA](https://vercel.com/docs/frameworks/frontend/vite), [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

## Kiểm thử

```powershell
backend/.venv/Scripts/python.exe -m pytest backend/tests -q --basetemp=backend/data/test-run -p no:cacheprovider
npm run build
```

API regression dùng dịch vụ giả để kiểm hành vi lưu trữ/phân quyền/lỗi/đổi mật khẩu/idempotency. Smoke với model thật và kiểm trình duyệt được ghi trong progress.md; không dùng smoke để kết luận chất lượng pháp lý.

## Trạng thái và thời gian phản hồi

Messages có started_at/completed_at. API trả processing.phase queued/generating, queue_position và elapsed_seconds; duration_seconds được lưu và trả cả khi tải lại lịch sử. Worker đặt started_at khi thực sự nhận việc; số câu trước là số lượt processing có thứ tự trước trong DB. Không dựng phần trăm/ETA hoặc giả luồng thinking. Model nền chỉ non-thinking theo model card chính thức; không bật model khác để tạo suy nghĩ.

Migration chỉ thêm is_guest vào users và started_at/completed_at vào messages, không drop hay tạo lại bảng. Đã kiểm hash nội dung6tin thật trước/sau nâng cấp khớp.


## Runtime pháp lý v2 —29/10/2026

Bridge hiện chạy intent-document-scoped-v2 trong dự án NIC Finetune AI: phân loại ý định/phạm vi trước truy hồi, nguồn có văn bản+điều/hiệu lực, công cụ tính Decimal và cổng kiểm đáp ứng. Model5278/trọng số không đổi. Luồng tra quy tắc/làm rõ/tính khai báo nic_model_called=false; backend giữ document_name/document_number đúng của nghị định thay vì gán mọi nguồn là Bộ luật.

Các điều nghị định được chọn lọc, không phải corpus toàn bộ pháp luật. Câu sinh không qua kiểm tra sau1repair không được phát như đáp án đã kiểm; raw giữ trong log model. Cổng vẫn không chứng nhận mọi lập luận pháp lý đúng. Kho nguồn lịch sử chưa đủ quy tắc chủ thể để chốt mọi mức phạt quá khứ; runtime nêu rõ phần chưa xác định.

Kiểm nguồn/provenance backend18tests và build đạt. Modelproject có19unit+6compatibility,24replay/16variants; chỉ là hồi quy phát triển. Public5lượt và tải lại10tin đạt;68tin trước cập nhật giữ nguyên hash. Evidence chỉ local output/verification/public-runtime-v2.json, không commit transcript/token/database.


## Cấu hình5người đồng thời —29/10/2026

Start-Team-Test.cmd gọi launcherOllama của modelproject với-NoTray; configs/ollama_serving.json áp dụng trong process:5parallel, context8192/slot, KVcacheq8_0, FlashAttention, tối đa1model nạp cùng lúc. Không đổi trọng số5278. Nếu serverđang chạy nhưng chưa xác minh cấu hình, launcher yêu cầu Reconfigure khiidle thay vì tựdừng.

Backend19tests vàbridge3tests đạt. Public5modelrequests đồng thời (5guest riêng): warm2,6–4,1giây,peak8866MiB,runner-np5/-c40960vàslot0–4; người6queued.92tin trước sửa khớp hash. Có1câu needs_review vì thiếu bảng kê; control gửi riêngcũngneeds_review, không gọiđó là lỗiHTTP. Evidenceoutput/verification/parallel5-live.json vàparallel5-single-control.json. Thời gian/VRAM là mẫu đo, không bảo đảm mọi độ dài câu hỏi hoặc mạng đều giống.

## Tái tạo từ bản GitHub — 08/11/2026

Model và RAG hiện được phát hành tại https://github.com/trungkien2002/model-AI-law . Làm theo BACKEND_INTEGRATION.md trong repo model để tải đúng GGUF5278, nạp alias nic-luat-lao-dong-5278 và chạy bridge11435, sau đó chạy Setup-Backend/Start-Backend tại repo này. Backend kiểm đúng tên model, không tự fallback. Launcher Start-Team-Test dành cho bố cục NIC gốc, không phải quy trình cài hai bản clone độc lập.

Luồng: Vue/Vite → FastAPI/SQLite8000 → RAG11435 → Ollama11434. Trọng số 4.280.403.360 byte; SHA256 `28198f43d38a50f7c122ca53fef60e209c765b9a3d606fdadc77fbff42ff643b`. Các bản sửa thông báo lỗi chất lượng422/quá tải429 đã đồng bộ. Database, session, .env thật và log không đưa lên GitHub. Upload mã nguồn không đồng nghĩa dịch vụ GPU đã online hoặc Vercel đã được triển khai lại.
