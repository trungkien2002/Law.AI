# LAW.AI — Trợ lý pháp luật Việt Nam

Web nhóm: **https://lawai-eight.vercel.app**

Dùng giao diện từ [hoangthang183204/Law.AI](https://github.com/hoangthang183204/Law.AI), giữ lịch sử Git và thông tin tác giả gốc. Bản này kết nối model **nic-luat-lao-dong-5278:latest + RAG** qua backend FastAPI, lưu lịch sử bằng SQLite trên máy chủ.

## Sử dụng

- Vào web và hỏi ngay, không bắt buộc đăng nhập. API đã cấu hình sẵn, không cần nhập URL hoặc khóa.
- Lịch sử khách tự động lưu trên máy chủ. Mở lại bằng cùng trình duyệt sẽ thấy lại; xóa dữ liệu trang hoặc dùng trình duyệt khác sẽ không còn phiên khách đó. Đăng nhập/đăng ký để xem lịch sử trên nhiều thiết bị.
- Khi đăng nhập hoặc tạo tài khoản, các cuộc chat khách trong phiên hiện tại được chuyển vào tài khoản. Đăng xuất tạo một phiên khách mới, không để lộ lịch sử tài khoản.
- Trong lúc chờ, web hiển thị hàng đợi hoặc trạng thái AI đang xử lý, thời gian đã chờ; khi xong có thời gian trả lời. Tải lại trang vẫn tiếp tục xem trạng thái và nhận đáp án đã lưu.
- Cài đặt chỉ có tài khoản, giao diện, giọng nói và thông tin tự lưu lịch sử. Không có mục nhập API, chuyển chế độ giả lập hoặc xóa toàn bộ chat. Menu từng cuộc chat vẫn có đổi tên/ẩn cuộc chat.
- Có nhập giọng nói và đọc câu trả lời nếu trình duyệt hỗ trợ; đánh giá hữu ích/chưa hữu ích gửi và lưu trên backend thật.

Model nền [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) không xuất luồng thinking riêng. Giao diện chỉ hiển thị trạng thái/thời gian thực, không dựng nội dung suy nghĩ hoặc phần trăm tiến độ giả. Việc kết nối thành công không chứng nhận tính đúng pháp lý của đáp án.

## Vận hành trên máy có model

Nhấp **Start-Team-Test.cmd** để bật/reuse backend, bridge RAG và tunnel cho Vercel. Máy/GPU, Ollama, mạng, backend và tunnel phải hoạt động trong lúc nhóm test. Tunnel hiện là bản tạm; chưa phải dịch vụ 24/7. Khi tunnel đổi địa chỉ, launcher cập nhật rewrite và redeploy Vercel.

Cài lần đầu, dùng Node24/Python3.12+:

```powershell
./scripts/Setup-Backend.ps1
npm ci
npm run build
./scripts/Start-Backend.ps1
```

Mở http://127.0.0.1:8000 . Phát triển frontend bằng `npm run dev` dùng proxy `/api` tới backend8000. `.env.example` và `.env.production` chỉ cần `VITE_API_BASE_URL=/api`; toàn bộ xử lý chạy thật, không còn mock/local-history fallback.

Vercel: dự án **lawai**, framework **Vite**, Node **24.x**, build `npm run build`, output `dist`; GitHub main tự deploy. `vercel.json` chuyển `/api` sang backend và các route SPA về index.html. `.vercelignore` không upload backend/database/model/runtime.

## Lưu trữ và kiểm thử

Database: `backend/data/lawai.sqlite3`. Giữ cả câu hỏi, đáp án, nguồn, trạng thái/thời gian và đánh giá; bản đã ẩn vẫn được lưu. Có backup nhất quán và lệnh export quản trị local. Chi tiết về phiên khách/tài khoản, giới hạn truy cập và vận hành: [backend/README.md](backend/README.md).

```powershell
backend/.venv/Scripts/python.exe -m pytest backend/tests -q --basetemp=backend/data/test-run -p no:cacheprovider
npm run build
```

Không đưa database, nội dung hội thoại, mật khẩu/phiên, cache hoặc trọng số lên GitHub/Vercel. Mọi biến `VITE_` đều công khai trong bundle, không chứa bí mật model.
