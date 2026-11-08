# LAW.AI — Thông tin dự án

## Mục tiêu và phạm vi

- Dùng giao diện LAW.AI để thành viên nhóm hỏi AI pháp luật và xem lại lịch sử cho cả khách lẫn tài khoản. Đăng nhập là tùy chọn theo yêu cầu cập nhật29/10/2026. Web: https://lawai-eight.vercel.app . Người dùng yêu cầu triển khai backend và Vercel ngày 29/10/2026, sau khi model train xong.
- Checkout: `F:/NIC/Law.AI`; origin https://github.com/trungkien2002/Law.AI (private), upstream https://github.com/hoangthang183204/Law.AI . Giữ lịch sử/tác giả gốc. Không đưa dữ liệu hội thoại, mật khẩu/phiên, cache, binary cloudflared hoặc trọng số lên GitHub/Vercel.

## Model và kiến trúc

- Đã đọc chat **Đánh giá ý tưởng AI lĩnh vực luật**, đối chiếu cấu hình và dịch vụ thực tế ngày 29/10: dùng `nic-luat-lao-dong-5278:latest` + RAG. Model nền Qwen3-4B-Instruct-2507, Q8_0, học nối từ bản 460; 460 chỉ là bản đối chiếu. Không nối quality_v10 hoặc 9B; không train/chỉnh trọng số.
- Frontend Vue/Vite ở Vercel; `/api` rewrite sang HTTPS tunnel; backend FastAPI trên máy người dùng cổng loopback 8000; gọi bridge RAG hiện có 11435; bridge gọi Ollama 11434. Không mở model/bridge trực tiếp ra Internet.
- Frontend chỉ có API thật `/api`, tự khởi tạo phiên khách nếu chưa đăng nhập; không còn cờ bật demo/local-history/cookie mode, code mock/Google local fallback hay ô nhập/ghi đè API. Tài khoản email vẫn tùy chọn để đồng bộ nhiều thiết bị. Chỉ biến VITE_API_BASE_URL do người vận hành cấu hình, người dùng không thiết lập API.
- Hợp đồng async: POST chat với request_id → 202/assistant processing → GET chat/:id. 5worker, tối đa30lượt chưa xong gồm5running+25queued, mỗi tài khoản tối đa một công việc đang xử lý; việc chạy tiếp khi trình duyệt dừng chờ/đóng trang. Khởi động lại backend tiếp tục FIFO các lượt processing có request_id trên cùng bản ghi; legacy không request_id chuyển lỗi có thể thử lại.
- Runtime hiện là model-first-v3 (30/10/2026; xem quyết định mới ở cuối); giữ model5278, không chèn lời dẫn kỹ thuật vào đáp án. Metadata kiểm tra hẹp vẫn được lưu. Smoke kết nối không chứng minh đúng pháp lý.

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


## Quy tắc trợ cấp đang phục vụ (29/10/2026)

Source pack có Điều 8 NĐ145 (ngoài 55/57/70/80), tổng22 mục. Nhánh employment_allowance trả lời theo nguồn đã kiểm, model_called=false cho phép tra/tính này; giữ nguồn Điều34/46/47/8 theo nội dung thực sự viện dẫn. Phân biệt điều kiện đủ12 tháng làm thường xuyên, thời gian tính sau khấu trừ, mức sàn mất việc2 tháng, thôi việc1/2 tháng/năm, làm tròn và tiền lương bình quân6 tháng liền kề. Không tự xác nhận đủ điều kiện vụ việc hoặc đồng nhất BHTN với trợ cấp mất việc. Câu hỏi độc lập không tự kế thừa dữ kiện chỉ vì bắt đầu bằng “Tôi làm”; câu tiếp ưu tiên dữ kiện mới. Đã xác minh qua API public; không thay model/trọng số, không sửa đáp án lịch sử, vẫn5 lượt song song. Chỉ bao phủ nguồn và nhánh đã triển khai.


### Giới hạn đã xác nhận từ feedback 22:19–22:21 ngày29/10
Router còn thiếu nghỉ việc riêng, thai sản BHXH của chồng, nội quy và hợp đồng người cao tuổi: bị unknown trước khi gọi model. An toàn giàn giáo bị định tuyến kỷ luật. Lọc nguồn sau validate có thể làm nguồn rỗng mà cờ citation_check vẫn true; cờ này không bảo đảm có trích dẫn thực sự. Các lỗi đang mở, mới chẩn đoán, chưa sửa trong lượt feedback này.


## Runtime sau sửa phần1–2–3 (29/10/2026)

Đã thay trạng thái chẩn đoán trước: router có nhánh nghỉ việc riêng/nội quy/lao động cao tuổi/BHXH thai sản/an toàn, fallback lexical có ngưỡng và lọc hiệu lực trên kho đã kiểm; không có nguồn thì báo giới hạn nguồn. Nguồn bổ sung6điều tại domain_reviewed_provisions.json (BHXH50/53/58/59/140 bản hợp nhất19/2026; ATVSLD6 hợp nhất14/2024), ngoài22mục pack cũ. Điều53 phiên bản này từ01/07/2026; câu hỏi ngày trước hoặc luậtBHXH2014 chưa có nguồn lịch sử thì không áp thay. Nguồn theo nhóm riêng, tránh từ kỷ luật hút câu an toàn sang122. Không tuyên bố đủ toàn bộ luậtBHXH/an toàn.

Citations hợp lệ giữ dù prose không viết số điều; kiểm links cuối, đối chiếu số hiệu QH/NĐ và đưa document_number vào prompt. citation_check không true cho chào/unknown không nguồn. Đã nạp phục vụ web, giữ5lượt. Theo yêu cầu user: hoãn phần4 kiểm đủ từngvế và phần5 bộkiểmthử mở rộng. Lượt smoke cuối nguồn đúng nhưng nội dung vẫn chưa đủ vế lương/kỷluật; không coi việc sửa nguồn là bảo đảm đủ nội dung. Báo cáo model: outputs/routing_fix_20261029/report.md.


## Log mới và feedback đã đối chiếu (30/10/2026)

Chỉ rà/báo cáo, chưa sửa tiếp hoặc triển khai phần4–5. Snapshot seq215–346 gồm66lượt/7hội thoại khôngQA (23:10:55 ngày29/10–00:13:49 ngày30/10 giờVN); 50/50prompt workbook tìm thấy. 66complete,39model-checkpass/19application-route/8needs_review; không đồng nghĩa66đáp án đúng. Source cuối không có ca citation_check=true màrỗng trong snapshot, nhưng link đúng vẫn có thể sai ý nghĩa.

Nguyên nhân xác nhận: template hardcode chọn quá rộng (không bằng chứng cache); chuỗi hop/phat vi/tinh bắt nhầm hợp đồng/xử phạt vi phạm/được tính từ; không tách bên chấm dứt35 với36; STOP/NOISE xóa cụm pháp lý khiến20/204có nguồn vẫn bị chặn; fallback mới thiên đoạn dài, chọnND145:D8cho non-compete/tai nạn; checklist nhánh chặn câu đúng ởĐiều97nhưng không đủ phát hiện suy sai khoản/ngoại lệ. NhánhBHXH chỉthai sản, chưa nạpĐiều2phạm vithamgia. Có “45/QH14” lọt kiểm sốhiệu và nic_fallback_used=false dù route=retrieval_fallback.

Feedback chưa phải gold labels: header19/50,4.78không khớp23đạt/26chưađạt/1mộtphần vàTB5.40 từ50dòng; bảngMD27mãkhôngphải31. TEST12botviện128đúng (benchmark129sai); TEST14/17/47đạt vẫn có lỗi; TEST13cần nhánh200/210; mốcBHXH/văn bản chế tài cần xét hiệu lực. Không train theo nhãn này hoặc giảmguardrail đại trà khi chưa rà. Báo cáo gốc model outputs/latest_chat_review_20261030/bao-cao.md, doi-chieu-feedback.md. Tệp feedback gốc nguyênhash, khôngchỉnh.


## Khôi phục sự cố kết nối30/10/2026

Backend8000/RAG11435/Ollama11434 từng tắt, tunnel cũ throughout-produce-expression-middle không phân giải được từVercel (502DNS_HOSTNAME_NOT_FOUND). Đã khởi động lại bằng scripts/Start-Team-Test.ps1; endpoint hiện tại gaps-gcc-neon-towns.trycloudflare.com, vercel.json đã cập nhật và production READY. ChatView chỉ hiển thị không tìm thấy khi có phiên và tải danh sách thành công; lỗi phiên/loadError hiển thị “Chưa tải được hội thoại” cùngThửlại. Không xóa token hoặc DB để chữa lỗi mạng.

Xác minh: build/typecheck đạt; publichealth200/rag_readytrue, guest/history200; QA chào được trả lời và tải lại2tin;376tin cũ nguyênhash. Đãreload tabtrìnhduyệt thấy màn hình hỏi đáp. Nguồn bằngchứng riêng output/verification/outage-20261030/. Kiến trúc vẫn cần máy/backend/tunnel hoạt động; QuickTunnel đổiURL sau khi tạo mới cần chạy lại launcher cập nhậtVercel. Chưa cấu hình tựkhởiđộngWindows hoặc chuyển hạ tầng thường trực.


### Ca điều chuyển tạm thời đã đối chiếu30/10

seq385–386 xác nhận câu cuối về điều chuyển bị chi tiết sa thải/hợp đồng kéo sang mẫu họp kỷ luật, không gọi model. Căn cứ cầnĐiều29 vàđối chiếuđịađiểmĐiều28; phân biệt3ngày làmviệc báo trước,60ngày làmviệc cộngdồn/năm, đồngývănbản khi vượt60 và hìnhthức thôngbáo thôngthường khôngtựáp yêu cầu giấy. Chỉ kết luận vi phạm nghĩa vụ báo trước từ dữ kiện1ngày; chưa đủ dữ kiện kết luận toàn bộ lýdo/nộiquy/địađiểm. Ca còn mở, chưa sửa.


## Quyết định mới: model-first, giữ thương hiệu luật lao động (30/10/2026)

User cho phép phản hồi nhiều chủ đề ngoài luật; không chặn bằng keyword hoặc xuất mẫu thay phân tích. Đồng thời user yêu cầu giữ nhãn Chuyên luật lao động và giao diện luật như cũ. Runtime mặc định hiện model-first-v3 (thay v2): model phân biệt CHAT/LEGAL; general hội thoại tự nhiên; legal tìm ứng viên, model chọn nguồn và sinh đáp án, không dùng nhánh canned/calculator/rule_lookup cũ để thay câu trả lời. Trọng số5278 và5lượt giữ nguyên. Thiếu nguồn cho phép giải thích khái quát có nhãn chưa đối chiếu, không tự gắn luật/URL giả. Frontend answerScope phân biệt để không gắn cảnh báo nguồn pháp lý lên giao tiếp thường.

8kiểm kỹ thuật hẹp và3public đạt luồng/kết nối,386tin cũ nguyênhash; không phải xác nhận mọi đáp án đúng. Ca điều chuyển hiện dẫn29đúng chủđề nhưng vẫn bỏ điểm1ngày báo trước, chưa được coi đúng hoàn toàn. Model nhận câu không có trongtrain không đồng nghĩa suy luận pháp lý luôn đúng. Chưa train/đổi model, chưa pairedbenchmark hoặc reruntải5lượt. Chi tiết model outputs/model_first_20261030/report.md.


Lỗi chuyển chủ đề seq395–396 phát hiện16:40 ngày30/10 đã được sửa: classifier chỉ nhận câu hiện tại; chỉ FOLLOWUP mới lấy lịch sử. Câu độc lập không gửi lịch sử vào model trả lời, bộ chọn nguồn không được tự bật kế thừa.11kiểm kỹ thuật và chuỗi4lượt public luật→hỏi viết văn→viết văn→rút gọn đạt;396tin cũ nguyênhash. Không khẳng định đúng mọi nội dung pháp lý hoặc mọi cách chuyển chủ đề. Bằng chứng model outputs/topic_switch_fix_20261030/report.md.


Ca seq417–418 ngày30/10 cho thấy lỗi còn ở thực hiện yêu cầu phân biệt/giải thích: nhận đủ câu và nguồn29, không dùng lịch sử/cắt token, nhưng chỉ tóm tắt luật. answered_requests chép prompt không chứng minh đủ nội dung; kiểm ID/link chưa đánh giá tuân thủ tác vụ. Chưa xác định nguyên nhân do prompt hay suy giảm sau fine-tune vì chưa có đối chứng cùng điều kiện.


## 30/10/2026 — sửa trả lời, giữ model4B
Backend phân biệt lỗi kiểm tra nội dung/nguồn (422) với quá tải; đã nạp lại. Model web vẫn nic-luat-lao-dong-5278:latest, không chuyển9B. Đối chứng9B đã dừng. 20 kiểm backend đạt;5phiên khách public hoàn tất/lưu chat trong9,94–12,28giây;446tin cũ nguyênhash. Không phải5/5 đúng luật: ca mở rộng437/439 vẫn sai áp dụng, cần sửa chất lượng4B tiếp. Chi tiết ../NIC Finetune AI/outputs/three_browser_fix_20261030/report.md; không khẳng định triệt để.


## 30/10/2026 — áp dụng sửa phản hồi mới nhất
Runtime bên dự án model đã nạp sửa chữ rời/chuyển ngữ cảnh, đáp án chỉ nhắc lại, cặp văn bản–điều và marker. Với ca chấm dứt rõ giả thiết, model4B sinh từng quyền lợi và kiểm đủ theo khoản1Điều41.25kiểm kỹ thuật runtime;8lượt QA public gồm3đồng thời hoàn tất/lưu lịch sử,478tin cũ nguyênhash. Giữ4B5278 và giao diện chuyên luật lao động; không đổi model/trọng số. Không đồng nghĩa mọi câu luật được chứng nhận đúng. Xem ../NIC Finetune AI/outputs/response_contract_fix_20261030/report.md.

## Đồng bộ GitHub — 08/11/2026

- Người dùng yêu cầu kiểm tra model/backend mới nhất và đưa lên GitHub. Duy trì model-AI-law công khai, Law.AI riêng tư; không thay quyền truy cập.
- Cấu hình nguồn và backend vẫn chọn nic-luat-lao-dong-5278:latest (Qwen3-4B-Instruct-2507 fine-tune), Q8_0, context8192. Trọng số4.280.403.360byte, SHA25628198f43d38a50f7c122ca53fef60e209c765b9a3d606fdadc77fbff42ff643b khớp bản release v1.0.0; không train/đổi9B.
- Kiến trúc Vue/Vite → FastAPI/SQLite8000 → RAG bridge11435 → Ollama11434. Gói GitHub model cập nhật runtime cuối30/10, response_contracts, bridge/capacity và cấu hình phục vụ; BACKEND_INTEGRATION.md hướng dẫn hai clone, alias model và chạy thủ công. Launcher gốc vẫn cần bố cục NIC đầy đủ.
- Dữ liệu người dùng, database, log, credentials và trọng số không đưa vào Git source; GGUF tiếp tục phân phối bằng3asset v1.0.0 đã xác minh digest. V1.0.1 là cập nhật mã RAG/tài liệu, không phải model mới huấn luyện.
- Các dịch vụ8000/11435/11434 đều không truy cập được tại thời điểm rà; upload GitHub không xác nhận web online hoặc deploy lạiVercel.

- Kết quả phát hành08/11: https://github.com/trungkien2002/model-AI-law/releases/tag/v1.0.1 (prerelease runtime/source). Backend đã push main0886f8f; model main993e8db, SHA remote xác minh.
