# LAW.AI — Tiến độ

## Trạng thái hiện tại

- 08/11/2026: đã push model/runtime993e8db và backend0886f8f; release model-AI-law/v1.0.1;20kiểm thử backend và frontend build đạt; trọng số5278 không đổi.

- 30/10/2026: đã nạp sửa phản hồi mới nhất trên4B5278;8lượt QA public,478tin cũ giữ nguyên; xem bản ghi cuối.

- 30/10/2026: đã sửa tách câu độc lập/câu tiếp nối; kiểm lại chuỗi luật→viết văn→rút gọn quaAPI,396tin cũ nguyênhash. Giữ5278/5lượt/giao diện luật.

- 30/10/2026: model-first-v3 đang phục vụ: mở phản hồi ngoài luật, model chọn nguồn cho luật, giữ nhãn chuyên luật lao động/5278/5lượt. Đã kiểm luồng; chất lượng áp dụng luật còn giới hạn (xem cuối).

- 30/10/2026: đã khôi phục backend/RAG/Ollama và tunnel mới, cập nhật Vercel; sửa thông báo không tìm thấy giả khi lỗi kết nối. Web/API đã kiểm,376tin cũ nguyênhash.

- 30/10/2026: đã rà66lượt mới vàfeedback50câu, xácnhận lỗirouter/template/fallback/checklist vànhãnfeedback; chỉbáocáo,chưasửa. Xem bản ghi cuối.

- 29/10/2026: đã nạp sửa phần1–2–3 (router/nguồn/citation), giữ5lượt; phần4–5 hoãn theo user. Xem bản ghi cuối.

- 29/10/2026: đã sửa nguồn Điều 8 NĐ145 và nhánh trợ cấp, tách dữ kiện câu mới; 17+19 kiểm thử và 5 ca public đạt; giữ 5 lượt song song. Xem mục sửa trợ cấp ở cuối.

-29/10/2026: đã kích hoạt5lượt model đồng thời ởbackend/bridge/Ollama; kiểm thực5guest,92tin cũ nguyênhash;19backend+3bridge tests đạt. Một ca nội dung vẫnneeds_review, đã phân biệt với kết quả vận hành.

- 29/10/2026: runtimev2 đã chạy trên bridge/backend,18APItests+build đạt;19unit/6compatibility và24ca/16variants có bằng chứng. Public5lượt đạt,68tin cũ giữ nguyên. Sổ lỗi đã cập nhật kết quả và giới hạn; mã đã push và frontend production READY, đã kiểm asset chứa lời tham khảo mới.

- 29/10/2026: hoàn tất báo cáo24lượt chat nhóm (18pháp lý); đã đối chiếu nguồn chính thức và phân tích lỗi RAG/router/kiểm chất lượng. Chỉ tạo báo cáo, chưa sửa hệ thống theo đề xuất; chờ quyết định triển khai.

- 29/10/2026: đã sửa web dùng API thật tự động, khách vào là hỏi được và lưu lịch sử server. Tài khoản tùy chọn; login/signup giữ chat khách. Cài đặt đã bỏ xóa toàn bộ/API/demo; có trạng thái xử lý, hàng đợi và đồng hồ thời gian thật. Backend live đã nâng cấp,16regression và build đạt; frontend production READY trên Vercel, browser public đã kiểm khách hỏi thật/reload/đăng ký giữ lịch sử. Đã chuẩn bị đồng bộ mã nguồn qua main.
- Bước tiếp: nhóm mở web hỏi ngay, đăng nhập nếu cần đồng bộ nhiều thiết bị. Khách cần giữ dữ liệu trình duyệt để mở lại phiên. Máy/model/backend/tunnel vẫn phải chạy; chưa dịch vụ24/7 hoặc luồng thinking riêng.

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


## 29/10/2026 — Hỏi ngay không đăng nhập, bỏ demo và hiển thị thời gian

- Yêu cầu mới: cấu hình API sẵn, bỏ xóa chat trong Cài đặt, bỏ chức năng demo thay bằng thực, cho cả khách/tài khoản hỏi và lưu, thêm thinking hoặc thời gian xử lý. Dùng component/bộ màu Vue3/Tailwind4 sẵn có, không đổi giao diện tổng thể.
- Migration thêm users.is_guest và messages.started_at/completed_at; phiên khách capability256-bit riêng365ngày. Auth/login/register claim đúng phiên khách còn hiệu lực trong transaction và thu hồi phiên cũ; đăng xuất tạo khách mới. Có Web Locks cho bootstrap nhiều tab và không xóa token tài khoản mới bởi một request guest cũ.
- Xóa code/banner/mock backend, Google/profile local fallback, local-history, connection override và các cờ demo. Chỉ gọi API thật; account tùy chọn. Bỏ nguyên khối API/kỹ thuật/xóa hàng loạt trong Cài đặt, giữ giao diện/giọng nói/tài khoản và mô tả tự lưu. Menu từng chat vẫn đổi tên/ẩn.
- API trả phase queued/generating, số lượt trước, elapsed và duration; UI spinner+đồng hồ, completion time. Model non-thinking được đối chiếu model card Qwen3-4B-Instruct-2507; không tạo nội dung thinking hoặc phần trăm giả.
- 16APIregression đạt (25,60giây), TypeScript/Vite build đạt. Trước/sau migration live:6tin giữ nguyên SHA256 nội dung; đã backup riêng. Browser khách local vào/chat không login, hỏi model thật, chụp timer00:04, reload nhận đáp án/time00:10. Login QA giữ chat khách, logout trở lại/chat trống; browser khách khác không thấy chat người khác. Cài đặt được assert không có API/backend/demo/xóa toàn bộ. Không có console error (chỉ verbose gợi ý autocomplete của trình duyệt).
- Hồ sơ bằng chứng local trong output/playwright/guest-processing.png, guest-settings.png và output/verification; không commit token/QA/database. Không thay model/trọng số/RAG. README hướng dẫn đã cập nhật theo luồng thực tế.

- Production CLI deploy dpl_7YHQRV5k1w9mSfKWViVnCyS7hjjw READY. Browser public mới vào/chat không login, hỏi model5278 có nguồn và timestamp server07:55:12→07:55:17, duration00:05; reload giữ chat. Đăng ký mới từ guest giữ nguyên hội thoại và thu hồi guest token. Cài đặt public clean; console không error/warning; tài khoản QA cũ vẫn đọc4tin qua public smoke. Bằng chứng output/playwright/public-guest-processing.png và output/verification/guest-real-model.json.
- MCP Vercel đã nạp: search documentation thành công, list_teams trả0team; không dùng kết quả này để suy đoán quyền project hoặc thay đổi cấu hình. Deploy vẫn qua CLI đã xác thực scope trungkien2002s-projects.


## 29/10/2026 15:03 — Đối chiếu các chat mới sau triển khai

- Kiểm snapshot SQLite read-only và log RAG theo yêu cầu kiểm lưu hội thoại: 4 cuộc chat mới từ14:57 đến15:01, gồm5câu hỏi+5đápán, đều thuộc phiênkhách và hoàn tất. Mỗi request có đúng1user+1assistant;5/5 đápán và metadata nguồn khớp nguyênvăn logRAG, model5278; timestamp đúng thứtự, thời gian2,284–6,685giây.
- Toàn DB tại snapshot:8cuộc/20tin (gồm QA trước đó); quick_check=ok, không lỗi foreign key, không orphan và không trùng conversation/request/role. Nội dung trùng câu hỏi ở các lượt có request_id riêng không phải ghi lặp cùng một yêu cầu. Không phát hiện lỗi lưu trong phạm vi các lượt đã nhận ở máy chủ.
- Báo cáo không chứa token/mật khẩu hoặc nguyên văn hội thoại: output/verification/chat-storage-audit-20261029.json. Không thay dữ liệu/source hoặc gửi câu hỏi mới để kiểm; chưa đối chiếu màn hình trình duyệt người dùng hoặc các câu chưa được máy chủ nhận.


## 29/10/2026 16:27 — Đếm lịch sử và tiếp nhận feedback nhóm

- Snapshot SQLite read-only lúc16:27:53 giờ Việt Nam:14hội thoại,52bản ghi tin nhắn;26câu hỏi,23đáp án complete,3assistant processing (1đã started_at,2chưa bắt đầu). Không có hội thoại archived; quick_check=ok, foreign_key_check không lỗi; mỗi request có đúng2bản ghi user/assistant. Số liệu bao gồm các cuộc QA trước đó, không suy ra số người từ số hội thoại.
- Đối chiếu ảnh feedback với lịch sử: câu16:03 về lương10triệu/tháng và8giờ Chủ nhật nhận giải thích chung nhưng không phép tính/kết quả hay câu hỏi làm rõ đầu vào; câu16:20 hỏi rõ Nghị định145/2020/NĐ-CP về thông báo họp kỷ luật lại nhận nguồn Điều122 Bộ luật Lao động, thiếu số ngày thông báo. Xác nhận thiếu đáp ứng yêu cầu từ nội dung đã lưu; chưa kiểm chứng pháp lý đầy đủ.
- Feedback thành viên cần xử lý: giọng văn giống phán quyết, thiếu giải quyết bài toán số, lệch phạm vi văn bản/nghị định. Hai lỗi sau có ví dụ đã lưu; nhận xét giọng văn là đánh giá trải nghiệm của thành viên. Cờ kiểm tra nguồn đạt trong metadata không chứng minh đáp án đầy đủ/đúng ý người hỏi.
- Chưa sửa model/prompt/RAG hay triển khai bản mới. Bước đề xuất: dùng các lượt này làm ca hồi quy, kiểm nguồn nghị định và xử lý yêu cầu tính toán/hỏi thiếu dữ kiện trước khi cân nhắc train tiếp. Có3lượt chưa hoàn tất tại thời điểm đếm; chưa kết luận chúng bị mất hoặc lỗi.


## 29/10/2026 16:35 — Khắc phục hàng đợi bị chặn
- Xác định request16:23 giữ bridge busy, GPU90%,3lượt không hoàn tất; Vercel/tunnel/API health200. Cấu hình num_predict=-1 không giới hạn và timeout600giây/lần, web1250giây khiến một lượt kéo dài chặn worker duy nhất. Chưa khẳng định vì sao riêng nội dung này sinh kéo dài do không có bản stream trước khi hủy.
- Đã backup SQLite, dừng đúng process web/bridge và runner model5278 bị kẹt, giữ Ollama server và tunnel. Giới hạn sinh1024token, timeout90giây/lần; backend210giây. Restart tiếp tục pending FIFO theo request_id không nhân bản tin.
- Cả3lượt cũ đã complete: trả lời lần lượt khoảng11,4giây;0,04giây;7,1giây sau khôi phục. Public smoke qua lawai-eight.vercel.app tạo khách/gửi câu hỏi/đọc đáp án: complete4giây,1252ký tự; bằng chứng không token tại output/verification/queue-recovery-20261029.json.
- Kiểm thử17/17đạt, gồm tiếp tục2request FIFO qua restart không trùng bản ghi; tương thích bản ghi legacy không request_id. Backend đã restart nạp bản cuối; bridge health đúng codehash hiện tại.


## 29/10/2026 18:58 — Chỉ kiểm tra số lượng và chất lượng đáp án
- Theo yêu cầu chưa can thiệp: truy vấn SQLite read-only, không gọi sinh câu trả lời, không đổi code/cấu hình/dữ liệu chat hoặc restart. Snapshot16hội thoại/56tin:28câu hỏi+28đáp án complete,0processing/error,0archived; quick_check=ok. Trừ5cuộc QA (4cuộc tài khoản example.test và1public smoke phục hồi):11cuộc/22câu hỏi thực tế.
- Đọc18cặp hỏi–đáp gần nhất (có1QA), đánh giá mức đáp ứng yêu cầu, không xác nhận pháp lý toàn bộ. Lượt tester mới nhất16:38 hỏi ngưỡng lao động nữ bắt buộc phòng vắt/trữ sữa: đáp án không nêu ngưỡng, yêu cầu người hỏi cung cấp điều kiện nghị định. Chưa có lượt mới hơn tại snapshot.
- Vẫn có lỗi lệch ý/ngữ cảnh: hỏi trả lương chung nhận bồi thường chấm dứt; hỏi nghị định quan trọng nhận lương Chủ nhật/tuổi hưu; Alo nhận kỷ luật sa thải. Câu tiền làm thêm không thực hiện phép tính; câu Nghị định145 thiếu thời hạn thông báo. Đáp án thử việc và phân biệt hợp đồng có nội dung bám câu hỏi hơn, nhưng khuôn nhiều tiêu đề/chỉ dẫn nội bộ còn lộ vào thân bài.
- Tách thành công vận hành (mọi lượt đã hoàn tất) với chất lượng nội dung (nhiều lượt chưa đáp ứng). Metadata supported_checks_passed_not_certified không phải điểm đúng pháp lý/đúng ý. Chưa đưa tỷ lệ chính xác vì chưa chấm đầy đủ theo bộ tiêu chí và đối chiếu nguồn pháp luật.


## 29/10/2026 — Tổng hợp toàn bộ24lượt và đối chiếu pháp luật
- SQLite snapshot read-only:24lượt ngoài6lượt QA/5hội thoại QA đã nhận diện,11hội thoại; có2tin mới19:43–19:44. Không xác định tên thành viên từ phiênkhách. Giữ đầy đủ lượt trùng câu hỏi vì đáp án khác nhau.
- Đọc nguyên văn24đáp án, đối chiếu BLLĐ hợp nhất18/2026, NĐ145 Điều55/70/80 và bản ký số NĐ283/2026 (đã render/đọc trang5–6,15–16), cùng trả lời của Bộ Nội vụ và thông tin chính thức. Sửa quan niệm chỉ cần NĐ12/2022: tại thời điểm này có NĐ283/2026, phải xét hiệu lực/chuyển tiếp.
- Kết quả đánh giá thủ công: toàn bộ5đạt phần chính/12một phần/7không đạt;18câu pháp lý2/10/6. Có18nhãn supported_checks_passed_not_certified, cả7câu không đạt cũng có nhãn đó. Không coi số này là benchmark chung.
- Báo cáo đủ24nhận xét/đề xuất: output/reports/team-answer-review-20261029/bao-cao.md; nguyên văn hoi-dap-goc.md; dữ liệu review-data.json. Đã kiểm số dòng/ID và thống kê nhóm khớp. Không chứa token hoặc tên/email người test; nội dung chat chỉ ở output ignored.
- Chỉ đọc DB/code/log, nghiên cứu web và ghi báo cáo/hồ sơ. Không chạy model, không sửa câu trả lời cũ, code, prompt, nguồn RAG, weights, deployment hoặc restart. Các bước sửa trong báo cáo là đề xuất chưa thực hiện.


## 29/10/2026 — Bổ sung đầy đủ feedback thành viên vào sổ lỗi
- Theo yêu cầu bổ sung feedback, liên kết3nhóm nhận xét trong hai ảnh với ca hỏi đáp và bổ sung báo lỗi hàng đợi. Ghi cả phản hồi tích cực/câu hỏi cách dùng dưới ghi chú, không đếm thành lỗi.
- Tạo so-loi-va-feedback.md và issue-register.json:14nhóm lỗi thống nhất,13mở và1sự cố vận hành đã sửa/đang theo dõi. Mỗi nhóm có bằng chứng, mức xác nhận, trạng thái, ưu tiên, hướng xử lý; cập nhật liên kết trong báo cáo chính. Không thay code/model/web hoặc chạy câu hỏi mới.


## 29/10/2026 — Sửa feedback và triển khai runtimev2
- Model5278giữ nguyên; cập nhật bridge, nativeGUI và backend về intent-document-scoped-v2. Scope chỉ kế thừa có dấu nối tiếp; nguồn có key văn bản+điều, selected NĐ145/283 và nguồn lịch sử; thêm12điều BLLĐ index cũ thiếu. Tool tính/hỏi dữ kiện không mơ hồ; schema JSON và cổng kiểm chặn lỗi,1repair; không hiển thị nháp chưa kiểm như đạt.
- Đã sửa báo cáo: hệ số tổ chức NĐ283 Điều7, không phải6; hiệu lực66/chuyển tiếp67. Đây là sửa tài liệu đối chiếu, không sửa nguyên văn đáp án cũ.
- Kiểm thử modelproject19unit+6compatibility vàlegacycase scope đạt.24replay có5đầu vào giống tái dùng,6dòng model/18tool/clarify;16variants đạtworkflow nhưng đã dùng trong phát triển, không gọi độc lập hay chính xác pháp lý.
- Backend18tests đạt; Vite/TypeScript build đạt. Backup trước cập nhật20261029-134731.sqlite3. Publicsmoke source nghị định, missinginputs, bổ sung176giờ tính909.091đồng, đổi câu trả lương model5278thật2,6giây, alo:5complete/reload10tin.68tin cũ giữ nguyên hashrole/content/status/metadata; không xoá/chuyển chủ dữ liệu. Evidenceoutput/verification/public-runtime-v2.json.
- Runtime nguồn chọn lọc và kiểm hẹp vẫn có giới hạn; mức phạt chủ thể theo lịch sử chưa đủ nguồn thì báo rõ, không tựdùngNĐ283choquákhứ. Chưa fine-tune; bản mãmodel giữ ở outputs/team_fixes_20261029/release vàmanifest, giữ data/weights/privatechats ngoài GitHub.

- Mã web/backend đã push main bcabab3; Vercel production dpl_97JffYw6GarJXcSHKq5nTuc6FMdM READY, alias lawai-eight.vercel.app. Đã xác nhận bundle production chứa lời tham khảo mới và publichealth200/rag_ready=true. Bridgehealthruntimev2 với mọi loadedcodehash khớp file hiện tại.


##29/10/2026 — Tăng5lượt để người dùng test
- Theo yêu cầu, tăngbackend ThreadPool5, bridgeBoundedSemaphore5; giữmaxpending30/mỗi principal1pending. Giữ tokenizer/log thread-safe. Thêm configs/ollama_serving.json, launcherprocess-only/NoTray, kiểm process vàmodel trước Reconfigure; Start-Team-Test kiểm cấu hình Ollama trước RAG.
- Backup20261029-142159.sqlite3, dừng lúc0pending. Ollama5parallel,KVq8_0/FlashAttention/context8192/max_loaded1; bridge/backend reload. Runner-np5/-c40960vàslot0–4,bridgepeakactive5được quan sát.
-19backendtests đạt (5inflight,người6queued,idempotency/owner isolation/lỗi vẫn nhảworker) và3gate/HTTP/JSONLtests đạt. Public tải đầu cold5câu complete12–14giây;assertchất lượng gây scriptdừng vì1ca needs_review, khôngphảilỗiHTTP. Lầnwarm2,6–4,1giây,peak8866MiB,6phiênmỗi2tin và92tin trướcsửa khớp hash.
- Câu lương tháng thiếu bảng kê bịneeds_review; gửi riêng2,9giây vẫn cùngkếtquả. Giữ cổng vàraw, không nới để đếm5/5đúng luật. Evidenceoutput/verification/parallel5-live.json vàparallel5-single-control.json; modelprojectoutputs/parallel5_20261029/report.md có cấu hình vàgiới hạn đo.


##29/10/2026 — Ca thiếuĐiều8NĐ145
- Giải thích ảnh21:33: modelkhôngđượcgọi vìpackND145thiếuĐiều8vàroutergomtrợcấpmấtviệcvàotermination; strictdocguardtrảthiếunguồn. Khoản2Điều8nguồnCôngbáođãđốichiếuchomức02thánglươngtheođiềukiệnhưởng. Cập nhật sổlỗiE02/E07; không sửa code/nguồn/dịch vụ trong lượt chỉ hỏi nguyên nhân.


## 29/10/2026 — Sửa nguồn và xử lý trợ cấp mất việc/thôi việc

- Đã bổ sung nguyên văn Điều 8 Nghị định 145/2020/NĐ-CP vào source pack đã kiểm (22 mục), liên kết PDF chính thức trang 8; không thay trọng số model.
- Thêm nhánh employment_allowance và allowance_rule_lookup: phân biệt điều kiện làm thường xuyên từ đủ 12 tháng với thời gian tính trợ cấp sau khấu trừ; mức sàn mất việc 02 tháng chỉ áp dụng khi đủ điều kiện, thôi việc không có sàn này. Tính số tháng lương và làm tròn theo dữ kiện; nêu thiếu dữ kiện thay vì tự kết luận.
- Sửa nhận diện số nghị định để không nhầm số Bộ luật/ngày tháng; không thay nghị định được yêu cầu bằng văn bản khác. Sửa câu hỏi độc lập cùng chủ đề và ưu tiên mốc thời gian mới trong câu hỏi tiếp, tránh lẫn 15 tháng với 11 tháng.
- Kiểm thử: 17 ca trợ cấp + 19 hồi quy đạt. Đã nạp bridge thực tế; 5 ca qua API Vercel trong cùng hội thoại đạt (15/<24; căn cứ 06 tháng lương; 11 tháng; so sánh hai trợ cấp; 36 tháng tính = 3 tháng lương). Giữ 5 lượt song song. 148 tin nhắn trước kiểm tra cuối nguyên hash, kể cả QA thất bại trước khi sửa; không chỉnh lịch sử cũ.
- Bằng chứng riêng tại Law.AI/output/verification/allowance-public-20261029.json và verify-allowance.py. Ca QA so sánh ban đầu dừng vì phép kiểm chờ chuỗi 0,5 trong khi đáp án đúng dùng 1/2; đã sửa phép kiểm, không sửa đáp án để khớp kiểm thử.
- Phạm vi: sửa các nhánh trợ cấp này, không chứng nhận toàn bộ nội dung luật. Lỗi câu trả lương hàng tháng needs_review đã ghi trước vẫn cần xử lý riêng. Hội thoại QA không được tính là feedback thành viên.


## 29/10/2026 — Feedback 5 ảnh lúc 22:19–22:21: chẩn đoán, chưa sửa

- Đối chiếu trực tiếp SQLite: câu nghỉ việc riêng, BHXH nam có vợ sinh mổ, nội quy lao động, hợp đồng người cao tuổi đều nic_route=unknown, nic_model_called=false, sources=[]; câu hỏi rõ nhưng bị trả mẫu yêu cầu làm rõ. Router request_scope/case_context hiện thiếu các chủ đề này, không phải lỗi người hỏi thiếu thông tin.
- Câu giàn giáo có model_called=true nhưng route=discipline; nguồn công bố rỗng, citation_check=true. Code legal_runtime_v2.answer lọc citation sau validate theo số điều xuất hiện trong văn bản và required_citations; có thể xóa hết ids nhưng không kiểm lại trạng thái đạt. Cờ này không chứng minh đúng luật/có nguồn. Nhánh an toàn lao động chưa được tách đúng.
- Kết luận: vá nhánh trợ cấp trước chỉ giải quyết phạm vi hẹp; còn thiếu bao phủ chủ đề, định tuyến đa ý và bảo toàn nguồn sau xử lý. Đề xuất ưu tiên router tổng quát có retrieval fallback, nguồn an toàn/BHXH đúng hiệu lực, kiểm bao phủ từng vế và bất biến đáp án pháp lý đạt phải còn nguồn sau lọc; thêm ca diễn đạt khác và chuyển chủ đề. Chưa thay code/dịch vụ hoặc nội dung lịch sử trong lượt chẩn đoán này.


## 29/10/2026 — Đã áp dụng sửa phần1–2–3, hoãn4–5

User chỉ yêu cầu sửa nhận diện/fallback, chọn nguồn và trích dẫn. Đã thêm5nhóm, fallback có ngưỡng/hiệu lực,6điềuBHXH/an toàn từPDFchínhthức, bảo toàn citation/kiểm sốhiệu vàlinkcuối. Nạp lại bridge+backend khi hếtpending, giữ5lượt/model5278/lịch sử. Kiểm cơ bản cúpháp/prepare/citationidentity đạt; smoke qua Vercel cuối đúng nhánh occupational_safety và nguồn ATVSLD6; hashcodeđangnạpkhớp. Lượt smoke đầu sốluật45/2015 sai được giữ trong QA, đã thêm check và sửa payloadmetadata trước lượtcuối. Chưa triển khai phần4/5; đápáncuối chưađủvếlương/kỷluật, không kếtluận độbao phủnộidungđãđạt. Bằngchứng outputs/routing_fix_20261029 ởmodelproject. Khôngtrain/đổiVRAM/frontend/Vercel.


## 30/10/2026 — Rà66lượt mới và gộp feedback50câu

- Hoàn tất chẩn đoán chỉđọc SQLite/log; chụp132tinseq215–346/7hội thoại khôngQA, đốichiếu50/50prompt workbook. DBmốcchụp62hội thoại346tin (cảQA/cũ), khôngsuy sốthànhviên.66đápáncomplete nhưng8needs_review,39model-checkpass/19direct không chứng minh đúngpháplý.
- Xácnhận các lỗi template/routing/chủthể, fallbackfalsepositive/negative doSTOPtiếngrời vàscorethiênđoạndài, checklistkhôngsátyêu cầu, suy sai điều/khoản, thiếu nguồnBHXH/chếtài vàmetadatafallback. Khôngcó chứngcứcachechoTEST40/41/46; prior=[]/model_called=false. Hashsourceđangnạpkhớpcodeđãđọc,5lượtgiữnguyên.
- Đọc workbook quaZIP/XML vìstylefillTypekhôngtươngthíchreader; giữgốchaiinputnguyênhash. Header19/50/4.78khôngkhớpdòng23/26/1/TB5.40; benchmark/nhãn12/14/17/28/47 vàcácmốcluậtcầnchỉnhtrướclàmchuẩn. Chưa chấmlạiaccuracyđộclậptoànbộ.
- Đãlưubáocáo vàbảng50ca: modelprojectoutputs/latest_chat_review_20261030/bao-cao.md, doi-chieu-feedback.md; evidencegiữriêngkhôngGitHub. Khôngsửacode/dịchvụ/DB, khônginference/train/testmới; phần4–5vẫnhoãn. Bướctiếplàsửarouter/template/truyxuấttheođúngmụcđích, chờuserchốt.


## 30/10/2026 — Sửa lỗi web báo máy chủ sự cố/không tìm thấy hội thoại

- Nguyên nhân quan sát: không có listener8000/11435/11434; Vercel/api/health502DNS_HOSTNAME_NOT_FOUND tạiQuickTunnel cũ. Không suy đoán chắc máy reboot hoặc lịch sử bị xóa.
- ChạyStart-Team-Test khôi phục model5278,5lượt/backend/tunnel; chuyển rewrite sang gaps-gcc-neon-towns.trycloudflare.com. Production cuối dpl_H8VYDgpyNxiYavcT1K4JTRh4pfY6 READY.
- SửaChatView: chỉ kết luận missing khi phiên/danh sách khônglỗi; xử lýauth.error/loadError trước và cóThửlại, tiêu đề“Chưa tải được hội thoại”. npmrunbuild/typecheckđạt. Không đổi nghiệp vụmodel hoặc các lỗi luật đanghoãn.
- Xác minh quaAPIpublic: health200,RAGready,guest+history200; QA recovery30/10 gửiXin chào complete và reload2messages.376tin cótrước nguyênhash. Trìnhduyệt tabchatreload thấywelcome+ônhập, khôngcònlỗi. Screenshot/bằngchứng output/verification/outage-20261030/giữriêng.
- Máy vàcácdịchvụcầnđangchạy; chưaautostartWindows hoặcđổiQuickTunnelthànhtunnelcốđịnh.


## 30/10/2026 — Rà ca mới seq379–386 (chỉ chẩn đoán)

Cuộc chat alo alo có4lượt: chào đúng; hỏi cho tiền/hát bị trả mẫu thiếu nguồn thay vì nhận diện giao tiếp/ngoài phạm vi. Ca cuối hỏi điều chuyển45ngày nhưng route disciplinary_procedure -> verified_rule_lookup, model_called=false, prior_user_facts=[], chỉ122BLLD/70NĐ145. Không phải bằng chứng model suy sai/cache trong ca này. Đối chiếu PDFBLLD chính thức: trọng tâmĐiều29/28; thiếu phân tích thông báo1ngày so với tối thiểu3ngày làm việc, giới hạn60ngày làm việc cộng dồn/năm, căn cứ nhu cầuSXKD/nội quy, công việc/phạm viđịađiểm. Không tự kết luận sai chỉ vì không có văn bản (Điều29 không bắt buộc mọi thông báo bằng văn bản; vượt60ngày cần đồng ý bằng văn bản). Không sửa code/dịch vụ hoặc đáp án lịch sử.


## 30/10/2026 — Áp dụng model-first và mở rộng phản hồi

- User đổi phạmvi: phản hồi ngoài luật, đểmodelhiểutìnhhuống thaykeyword/mẫu; sauđóchốtgiữnhãn/giaodiệnChuyênluậtlaođộng nhưcũ. Đãtriểnkhai model-first-v3 quaentrypoint/bridge/config/launcher, giữ5278/5lượt/DB.
- General gọi model bằng hội thoại tự nhiên, legalmodelchọnnguồn+trảlời; oldscope/templates/calculator không còn là tuyếntrảlờimặcđịnh. KiểmID/điều/sốhiệu/link còn; nguồnthiếuđượcgiảithíchkháiquátcógiớihạn. ThửplannerJSON/lờinhắckhôngđạtgiữriêng, chưalênweb.
- 8kiểm kỹthuậthẹpđạt, build/typecheckđạt; 3QApublic tiền/bàihát/nguyênvănđiềuchuyển complete/model_calledtrue/reload6tin.386tin cũ nguyênhash.Production dpl_4m37hu9jM2kLGKnFxnqCKhUeMGXV READY. Sourcecode/runtimecodehash khớp.
- Giớihạn đãnóirõ: điều chuyển vềđúng29nhưngvẫnbỏmấu chốt1ngày/3ngàylàmviệc; chưađúngđủtoànvụ. Khôngtuyênbốaccuracytăng/đủmọiluật, chưatrain/pairedbenchmark/tải5lượt mới. Báocáomodeloutputs/model_first_20261030/report.md; QAevidenceởLaw.AI/output/verification/model-first-20261030/khôngđẩyGitHub.


## 30/10/2026 — Phát hiện lỗi chuyển từ câu luật sang giao tiếp (chưa sửa)

- Lượt16:40:53 giờVN, seq395 hỏi “bạn có thể viết văn không”, seq396 trả Điều154 và tình huống điều chuyển cũ. Log model-first-v3: planner LEGAL; selector {ids:[BLLD:154],use_history:true}; prior_user_facts chứa nguyên vụ điều chuyển trước; model_called=true. Đây là lỗi phân loại và chọn kế thừa trong luồng mới, khác lỗi canned-template trước đó.
- Code đưa các lời user trước vào bước phân loại ngay từ đầu, làm ngữ cảnh luật cũ chi phối câu giao tiếp độc lập; sau đó model chọn nguồn không liên quan. Kiểm nguồn chỉ xác nhận ID/link/điều có trong ngữ cảnh được cấp, chưa kiểm nguồn có hỗ trợ yêu cầu hiện tại. Đáp án bị ghép cả luật người nước ngoài và câu chuyện cũ.
- Ba ca public trước chạy giao tiếp -> sáng tác -> luật, chưa bao phủ chiều luật -> giao tiếp. Kết quả trước không chứng minh tách chủ đề ổn định. Không quy lỗi chỉ cho fine-tune; có lỗi điều phối đã xác nhận và model đã chọn sai.
- Đề xuất: xác định mục đích câu hiện tại độc lập trước; chỉ lấy lịch sử khi xác định đây là câu tiếp nối; kiểm độ liên quan nguồn. Lượt này chỉ chẩn đoán, không sửa code/dịch vụ hoặc lịch sử.


## 30/10/2026 — Đã sửa lẫn ngữ cảnh khi đổi chủ đề

- Tách phân loại câu hiện tại khỏi lịch sử; thêm nhánh FOLLOWUP để chỉ lấy ngữ cảnh khi thực sự cần. General độc lập không gửi lịch sử vụ luật vào prompt; selector không thể tự đảo quyết định không kế thừa.
-11kiểm kỹ thuật đạt. Thử model thật với lịch sử seq393–394: hỏi viết văn và viết mùa thu đều general/không kế thừa.4lượt cùngQA quaVercel luật→hỏi viết văn→viết mùa thu→rút gọn2câu complete; hai câu mới uses_history=false, câu rút gọntrue và giữ văn trước. Reload8tin;396tin cũ nguyênhash. Đã nạp dịch vụ, codehashkhớp, giữ5lượt/5278/nhãnChuyênluậtlaođộng.
- Không sửa chất lượng áp dụng luật của câu điều chuyển, không train/fullbenchmark hoặc frontend. Đáp án sai cũ giữ nguyên để truy vết. Báo cáo model outputs/topic_switch_fix_20261030/report.md; QAweboutput/verification/topic-switch-20261030/giữriêng.


## 30/10/2026 — Rà câu phân biệt ngày làm việc cộng dồn/ngày lịch (seq417–418)

- Chỉ chẩn đoán. Log nhận đầy đủ câu hỏi, LEGAL, focus giữ cả yêu cầu phân biệt và ý nghĩa quyền lợi; uses_history=false/prior=[], nguồn đúngBLLD29đủ1784ký tự. Generationprompt1095token/output320, done_reason=stop; không có bằng chứng rơi mất lịch sử, cắt token hoặc timeout ở ca này.
- Đáp án nhắc lại Điều29 và các nghĩa vụ phụ, không thực hiện so sánh hai cách đếm/nguyên tắc cộng các đợt, không có ví dụ giải thích. Đây là lỗi bám yêu cầu/sinh phân tích, khác lỗi đổi chủ đề vừa sửa.
- Model trả answered_requests bằng cách chép nguyên prompt dù nội dung chưa giải quyết đủ; checker chỉ xét nguồn/điều/số hiệu/hoàn tất, không kiểm thực chất các yêu cầu nên vẫn source_linked_not_certified. Chưa đủ bằng chứng tách tác động prompt với trọng số hoặc kết luận fine-tune làm giảm năng lực; cần đối chứng base/fine cùng prompt và nguồn để xác định. Chưa sửa code hoặc train.


## 30/10/2026 — sửa trả lời, giữ model4B
Backend phân biệt lỗi kiểm tra nội dung/nguồn (422) với quá tải; đã nạp lại. Model web vẫn nic-luat-lao-dong-5278:latest, không chuyển9B. Đối chứng9B đã dừng. 20 kiểm backend đạt;5phiên khách public hoàn tất/lưu chat trong9,94–12,28giây;446tin cũ nguyênhash. Không phải5/5 đúng luật: ca mở rộng437/439 vẫn sai áp dụng, cần sửa chất lượng4B tiếp. Chi tiết ../NIC Finetune AI/outputs/three_browser_fix_20261030/report.md; không khẳng định triệt để.


## 30/10/2026 — áp dụng sửa phản hồi mới nhất
Runtime bên dự án model đã nạp sửa chữ rời/chuyển ngữ cảnh, đáp án chỉ nhắc lại, cặp văn bản–điều và marker. Với ca chấm dứt rõ giả thiết, model4B sinh từng quyền lợi và kiểm đủ theo khoản1Điều41.25kiểm kỹ thuật runtime;8lượt QA public gồm3đồng thời hoàn tất/lưu lịch sử,478tin cũ nguyênhash. Giữ4B5278 và giao diện chuyên luật lao động; không đổi model/trọng số. Không đồng nghĩa mọi câu luật được chứng nhận đúng. Xem ../NIC Finetune AI/outputs/response_contract_fix_20261030/report.md.

## 2026-11-08 — Đồng bộ model/backend lên GitHub

- Kiểm cấu hình thực, hashGGUF local và digest3asset GitHub khớp; model5278 vẫn4B/Q8_0. Model đã có trên model-AI-law/v1.0.0.
- Cập nhật snapshot RAG từ nguồn hiện tại:20module phụ thuộc, thêm response_contracts/bridge/capacity; không sửa runtime gốc. Bổ sung hướng dẫn kết nối repo model và Law.AI. Đồng bộ sửa phân loại lỗi422/429 và20test backend.
- Kiểm tra:20/20pytest đạt (1cảnh báo deprecationStarlette), TypeScript/Vite build đạt; gói Python riêng nạp bridge/ChatService và23hashfile, capacity5. Chưa chạy lại inferenceGPU hoặc triển khaiVercel.
- Đã push và đối chiếu SHA remote: model-AI-law993e8db8d8cfb70219ae8b95e5ad3c177bf10f1c; Law.AI0886f8fa086d88bce66435e6666788b362082b7a. Đã tạo prerelease https://github.com/trungkien2002/model-AI-law/releases/tag/v1.0.1, dùng lại trọng sốv1.0.0. Bằng chứng ở F:/NIC/NIC Finetune AI/outputs/github_sync_20261108.
- Quét149tệp Git tracked ở hai repo không thấy các mẫu credential được kiểm hoặc đường dẫn runtime/database/trọng số bị cấm; đây là kiểm tra có giới hạn, không phải audit toàn diện. Không chạy launcher public/tunnel hoặc lệnh deployVercel; Git push có thể kích hoạt build tự động của dịch vụ đã liên kết.
- Bước tiếp nếu cần vận hành: khởi động Ollama/RAG/backend và xác minh health/inference với dịch vụ thực. Máy hiện tắt dịch vụ nên upload thành công không đồng nghĩa backend đang online.
