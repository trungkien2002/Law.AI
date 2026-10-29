# LAW.AI — Thông tin dự án

## Mục tiêu và phạm vi

- Dùng giao diện LAW.AI để thành viên nhóm hỏi AI pháp luật và xem lại lịch sử cho cả khách lẫn tài khoản. Đăng nhập là tùy chọn theo yêu cầu cập nhật29/10/2026. Web: https://lawai-eight.vercel.app . Người dùng yêu cầu triển khai backend và Vercel ngày 29/10/2026, sau khi model train xong.
- Checkout: `F:/NIC/Law.AI`; origin https://github.com/trungkien2002/Law.AI (private), upstream https://github.com/hoangthang183204/Law.AI . Giữ lịch sử/tác giả gốc. Không đưa dữ liệu hội thoại, mật khẩu/phiên, cache, binary cloudflared hoặc trọng số lên GitHub/Vercel.

## Model và kiến trúc

- Đã đọc chat **Đánh giá ý tưởng AI lĩnh vực luật**, đối chiếu cấu hình và dịch vụ thực tế ngày 29/10: dùng `nic-luat-lao-dong-5278:latest` + RAG. Model nền Qwen3-4B-Instruct-2507, Q8_0, học nối từ bản 460; 460 chỉ là bản đối chiếu. Không nối quality_v10 hoặc 9B; không train/chỉnh trọng số.
- Frontend Vue/Vite ở Vercel; `/api` rewrite sang HTTPS tunnel; backend FastAPI trên máy người dùng cổng loopback 8000; gọi bridge RAG hiện có 11435; bridge gọi Ollama 11434. Không mở model/bridge trực tiếp ra Internet.
- Frontend chỉ có API thật `/api`, tự khởi tạo phiên khách nếu chưa đăng nhập; không còn cờ bật demo/local-history/cookie mode, code mock/Google local fallback hay ô nhập/ghi đè API. Tài khoản email vẫn tùy chọn để đồng bộ nhiều thiết bị. Chỉ biến VITE_API_BASE_URL do người vận hành cấu hình, người dùng không thiết lập API.
- Hợp đồng async: POST chat với request_id → 202/assistant processing → GET chat/:id. 5worker, tối đa30lượt chưa xong gồm5running+25queued, mỗi tài khoản tối đa một công việc đang xử lý; việc chạy tiếp khi trình duyệt dừng chờ/đóng trang. Khởi động lại backend tiếp tục FIFO các lượt processing có request_id trên cùng bản ghi; legacy không request_id chuyển lỗi có thể thử lại.
- Runtime hiện là intent-document-scoped-v2 (xem mục sau); giữ model5278, không chèn lời dẫn kỹ thuật vào đáp án. Metadata kiểm tra hẹp vẫn được lưu. Smoke kết nối không chứng minh đúng pháp lý.

## Dữ liệu và tài khoản

- SQLite `backend/data/lawai.sqlite3`: users (có is_guest), sessions (token hash), conversations, messages (câu hỏi/đáp án/nguồn/quality/lỗi/đánh giá và started_at/completed_at), audit/rate_limits. Mỗi khách có owner và capability256-bit riêng; chỉ token khách lưu localStorage, văn bản chat lưu server. Không dùng guest_id chung. Tài khoản xem lại lịch sử trên trình duyệt khác; khách xem lại bằng cùng trình duyệt khi còn token.
- Giữ toàn bộ hội thoại, kể cả các lượt lỗi. Menu từng chat vẫn cho ẩn cuộc chat, không xóa DB; thông báo ở hộp thoại. Đã bỏ mục xóa toàn bộ chat và cấu hình API khỏi Cài đặt. Demo local cũ không tự nhập vào DB.
- Backup SQLite nhất quán khi khởi động, dừng bình thường, mỗi 24 giờ đang chạy; quản trị local `python -m backend.manage backup|export`. Export không có password hash/session; backup có dữ liệu nhạy cảm, giữ riêng trên máy chủ. Chưa có endpoint quản trị công khai.
- Khách không cần mật khẩu; session khách tối đa365ngày/idle365ngày. Login/register với guest_token hợp lệ sẽ chuyển toàn bộ hội thoại khách vào tài khoản trong transaction và thu hồi token khách. Đăng nhập sai không chuyển dữ liệu; token tài khoản không được dùng để claim. Đăng xuất tạo khách mới, không để khách xem lịch sử tài khoản. Xóa dữ liệu trang mất khả năng nhận diện khách; database vẫn giữ nội dung.
- Mật khẩu tài khoản 15–128 ký tự, so danh sách phổ biến, hash scrypt N=131072/r=8/p=1 với salt ngẫu nhiên. Session opaque CSPRNG 256-bit, DB lưu SHA256; tối đa 7 ngày/idle 24 giờ/5 phiên. Logout thu hồi; đổi mật khẩu cần mật khẩu cũ và thu hồi phiên cũ. Chưa MFA, xác minh email hoặc recovery.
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
- Đã làm theo https://vercel.com/get-started.md: cài plugin vercel@openai-curated user scope, lệnh status/deploy hiện có trên đĩa; thêm MCP shared https://mcp.vercel.com và OAuth thành công. Công cụ MCP đã được nạp và đã gọi search_vercel_documentation thành công; list_teams trả danh sách rỗng, không suy đoán quyền project từ kết quả này. Thao tác dự án vẫn dùng CLI đã xác thực đúng account/scope. Không ghi token/OAuth URL vào hồ sơ.
- Backend commit b9c822e đã push main và GitHub tự deploy production dpl_5oD3FyAQdAhhzUW3UgJ6hDbJ482p READY từ đúng SHA. Đã kiểm đăng nhập/lịch sử/chat thật/reload trên tên miền public; bản docs/readiness sau đó ghi trong progress.md.

## Hiển thị xử lý và kiểm thử khách —29/10/2026

- Worker ghi started_at khi thực nhận việc và completed_at khi xong/lỗi. API trả queued/generating, queue_position từ các lượt đang chờ trước trong DB, elapsed_seconds và duration_seconds; không dựng phần trăm/ETA hay thinking giả. Model nền Qwen3-4B-Instruct-2507 là non-thinking theo model card chính thức.
- Giữ màu/khung Vue/Tailwind hiện có; TypingIndicator hiển thị spinner + trạng thái, đồng hồ Đã chờ, thông báo khi lâu; đáp án xong hiện Thời gian trả lời. Thời gian còn sau reload vì có timestamp server.
- Tất cả16regression backend đạt, gồm nâng cấp schema cũ, khách/IDOR, login/signup claim, session cũ bị thu hồi và queue/timing. TypeScript/Vite build đạt. Trình duyệt local: khách hỏi model5278, timer chạy00:02/00:04, reload giữ hội thoại, đáp án có duration00:10; login giữ chat và logout sang khách trống. Cài đặt không có API/demo/xóa toàn bộ.
- Trước nâng cấp live đã backup. Hash ID/content/status/metadata của6tin có sẵn trước/sau migration khớp; chỉ thêm cột, không drop bảng. Bằng chứng output/verification/before-guest-migration.json và output/playwright/guest-processing.png, guest-settings.png.

- Bản khách/timer đã deploy production READY tại dpl_7YHQRV5k1w9mSfKWViVnCyS7hjjw, https://lawai-eight.vercel.app. Browser public mới chưa login vào/chat, gửi câu hỏi nhận model5278/nguồn, reload giữ chat và duration00:05. Cài đặt public không có API/demo/xóa toàn bộ; đăng ký từ khách giữ nguyên chat và xóa capability khách đã thu hồi. Console0error/0warning; smoke tài khoản cũ vẫn đọc4tin.


## Khả dụng hàng đợi —29/10/2026
- Backend5worker; các request đang xử lý có request_id được tiếp tục FIFO khi restart, dùng lại bản ghi user/assistant thay vì tạo tin mới. Bản ghi cũ không có request_id giữ trạng thái lỗi có thể thử lại.
- RAG dùng model5278, giới hạn1024token/lần sinh và timeout90giây/lần gọi Ollama, tối đa2lần (repair1); web chờ tối đa210giây cho lời gọi bridge. Không thay trọng số/nguồn luật. Áp dụng giới hạn tài nguyên theo ASVS15.2.2.


## Baseline đánh giá chat nhóm trước sửa —29/10/2026
- Đã đánh giá thủ công24lượt ngoài QA đã nhận diện (18pháp lý,6chào/alo/gõ nhầm),11hội thoại,18câu hỏi phân biệt theo chuỗi không phân biệt hoa/thường. Kết quả theo mức đáp ứng:5đạt phần chính/12một phần/7không đạt; riêng pháp lý2/10/6. Không diễn giải thành tỷ lệ chính xác chung hoặc chứng nhận pháp lý.
- Bằng chứng code/log: Retriever chỉ nạp LAW_BLLD18_2026; nguồn nghị định ngoài phạm vi truy hồi. select_case giữ active cũ khi current trống; log các câu hỏi nghị định/alo giữ overtime/discipline. Nhánh termination có thể loại contract_expiry. Bộ tính chỉ xử lý mẫu làm thêm đêm nghỉ tuần đã xác định/đơn giá giờ, không bao phủ câu lương tháng.
-18/24lượt có nhãn supported_checks_passed_not_certified, gồm cả7lượt chấm Không đạt: nhãn kiểm nguồn không đo việc trả lời đủ và đúng ý.
- Nghiên cứu pháp lý phát hiện NĐ283/2026 hiệu lực10/09/2026 thay NĐ12/2022; đề xuất kho cần version/transition metadata, không mặc định mức phạt cũ. NĐ145 Điều70/80 và Điều55 là nguồn còn thiếu cho các câu nhóm hỏi.
- Đề xuất chưa triển khai: đánh giá hồi quy → nhận diện ý định/phạm vi hội thoại → bổ sung nguồn có hiệu lực → truy hồi/áp dụng theo trình tự → công cụ tính → kiểm đủ vế/căn cứ → cải thiện văn phong; chỉ cân nhắc fine-tune sau thử nghiệm tách yếu tố. Báo cáo và nguyên văn chat chỉ lưu local output/reports/team-answer-review-20261029, không public.

- Sổ lỗi thống nhất đã nhận cả feedback ảnh nhóm: giọng giống phán quyết, thiếu nguồn nghị định/trả lệch văn bản, không giải bài tính; có riêng sự cố hàng đợi toàn nhóm đã sửa. output/reports/team-answer-review-20261029/so-loi-va-feedback.md ghi14nhóm (13mở,1đã sửa/đang theo dõi), phân biệt phản ánh với lỗi được xác nhận; không nhân đôi cùng lỗi theo số feedback.


## Bản phục vụ hiện tại — runtime v2 sau feedback
- Đã triển khai scope/intent, sourcepack chọn lọc và công cụ quy tắc/tính, cổng kiểm đủ vế/nguồn và link allowlist. Backend giữ tên/số nghị định; frontend lời tham khảo trung tính. Không đổi weights5278 hoặc tựtrain.
-19unit+6compatibility modelproject,18APItests và build đạt. Replay24ca/16variants đạt điều kiện workflow;5ca trùng đầu vào tái sử dụng,6dòng model/18dòng tool/clarify. Không gọi số này là độ chính xác pháp lý hoặc holdout độc lập.
- Publicsmoke5lượt: nguồn nghị định đúng, hỏi thiếu rồi tính909.091đồng, đổi chủ đề trả lương gọi model thật2,6giây, alo an toàn. Reload10tin;68tin trước nâng cấp khớp hash. QA mới có title QA runtime v2 29/10, cần loại khi đếm chat thật về sau.
- Mức phạt tổ chức theo NĐ283 thuộc Điều7, hiệu lực Điều66 và chuyển tiếp Điều67. Bản báo cáo trước ghi Điều6 đã sửa. Nguồn lịch sử theo chủ thể còn thiếu, runtime nêu giới hạn thay vì tựáp dụng luật mới cho quá khứ.
- Sổ lỗi có trạng thái sau sửa; không coi14nhóm đã xử lý ở ca đối chiếu là bảo đảm mọi tình huống tương lai. Evidence/release code ở F:/NIC/NIC Finetune AI/outputs/team_fixes_20261029; web ở output/verification/public-runtime-v2.json.


##5người đồng thời hiện tại
- max_concurrent5/max_pending30bao gồm running+waiting; mỗi principal1pending. Bridge CapacityGate5, tokenizer/log khóa hẹp; Ollama5slots, context8192mỗi slot, FlashAttention/KVq8_0/max_loaded1. Trọng số5278khôngđổi. Start-Team-Test dùng launcherOllama-NoTray/cấu hình đã xác minh để giữ5luồng qua lần khởi động sau.
-19backendtests và3bridgetests đạt; public5guest/5câu model thực cùng lúc, slots0–4,-np5/-c40960. Warm2,6–4,1giây;peak8866MiB/12227MiB; người6queued;92tin cũ khớp hash. Không khẳng địnhmọicâu đủ/đúng luật:1câu lương tháng needs_review, control riêngcũngvậy. Evidenceoutput/verification/parallel5-live.json; modelprojectoutputs/parallel5_20261029/report.md.
