# LAW.AI — Tiến độ

## Trạng thái hiện tại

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
