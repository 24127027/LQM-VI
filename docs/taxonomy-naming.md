# Quy ước đặt tên tiêu chí LQM-VI

Tên tiếng Việt mới dùng để hiển thị và hướng dẫn người đánh giá. Mã định danh, tên LQM gốc, định nghĩa, phạm vi và cấu trúc phân cấp giữ nguyên.

Ứng dụng đọc nội dung từ `web/taxonomy.json`. Bảng này phục vụ tra cứu và đối chiếu trong nghiên cứu. Khi đổi tên, cập nhật cả `web/taxonomy.json` và bảng này.

| Mã định danh | Cấp phân loại | Tên LQM gốc | Tên tiếng Việt cũ | Tên tiếng Việt mới |
| --- | --- | --- | --- | --- |
| SOC | Category | Sociolinguistics | Ngôn ngữ học xã hội | Văn phong và cách xưng hô |
| language-register | Error Type | Language Register | Ngữ vực | Mức độ trang trọng và xưng hô |
| SOC01 | Subcategory | Register Mismatch | Sai ngữ vực | Sai văn phong hoặc cách xưng hô |
| PRA | Category | Pragmatics | Ngữ dụng | Ý định giao tiếp và ngữ cảnh |
| use-context | Error Type | Use, Context, Cultural Appropriateness | Cách dùng, ngữ cảnh và văn hóa | Cách hiểu lời nói theo tình huống |
| PRA01 | Subcategory | MWEs/Proverbs | Cụm cố định, thành ngữ và tục ngữ | Dịch sai cụm cố định, thành ngữ hoặc tục ngữ |
| PRA02 | Subcategory | Speech Acts/Illocutionary Force | Hành động lời nói và ý định giao tiếp | Dịch sai ý định giao tiếp |
| PRA03 | Subcategory | Discourse Marker Mismatch | Sai dấu hiệu diễn ngôn | Sai từ nối hoặc từ dẫn lời |
| SEM | Category | Semantics | Ngữ nghĩa | Nghĩa và nội dung bản dịch |
| lexical-semantics | Error Type | Lexical Semantics | Ngữ nghĩa từ vựng | Nghĩa của từ và cách diễn đạt |
| SEM01 | Subcategory | Named Entity | Sai tên hoặc thực thể | Sai tên riêng hoặc đối tượng được nêu tên |
| SEM07 | Subcategory | Unintelligible | Không thể hiểu | Bản dịch không thể hiểu |
| SEM08 | Subcategory | Measurement Units | Sai đơn vị đo | Sai cách trình bày đơn vị đo |
| SEM09 | Subcategory | Polysemy Failure | Chọn sai nghĩa của từ đa nghĩa | Sai nghĩa của từ đa nghĩa |
| propositional-semantics | Error Type | Propositional Semantics | Ngữ nghĩa mệnh đề | Thêm, thiếu hoặc sai lệch nội dung |
| discourse-semantics | Error Type | Discourse Semantics | Ngữ nghĩa diễn ngôn | Đại từ và tham chiếu |
| MOR | Category | Morphosyntax | Hình thái và cú pháp | Ngữ pháp |
| grammar | Error Type | Grammar | Ngữ pháp | Cách dùng động từ và cụm danh từ |
| MOR01 | Subcategory | Verbal Features | Sai đặc trưng động từ | Sai thời, thể hoặc thức của động từ |
| MOR02 | Subcategory | Nominal Features | Sai đặc trưng danh từ | Sai cách biểu đạt danh ngữ hoặc loại từ |
| ORT | Category | Orthography/Writing Conventions | Chính tả và quy ước viết | Chính tả và định dạng |
| ORT02 | Error Type | Unconventional Spelling | Cách viết phi chuẩn | Cách viết không theo chuẩn |
| surface-mechanics | Error Type | Surface Mechanics | Quy ước định dạng | Định dạng số, tiền tệ và giờ |
| ORT05 | Subcategory | Time format | Sai định dạng thời gian | Sai định dạng giờ |
| GRA | Category | Graphetics | Ký tự | Ký tự bị lỗi |
| GRA01 | Error Type | Character Encoding | Lỗi mã hóa ký tự | Ký tự hỏng do lỗi mã hóa |
| SPECIAL | Category | Trường hợp đặc biệt | Trường hợp đặc biệt | Lỗi khác / Không chắc chắn |
| OTHER | Error Type | Other/Unmapped | Lỗi ngoài bộ nhãn | Lỗi khác |
| UNCERTAIN | Error Type | Uncertain | Chưa đủ căn cứ xác định lỗi | Không chắc chắn |
