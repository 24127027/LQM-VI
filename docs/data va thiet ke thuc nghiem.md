# 1. Thiết kế và quy mô dữ liệu

## 1.1. Phạm vi dữ liệu

Nghiên cứu tập trung vào đánh giá dịch máy từ tiếng Anh sang tiếng Việt hiện đại. Đơn vị dữ liệu là một câu hoàn chỉnh hoặc một lượt hội thoại, có thể đi kèm ngữ cảnh của đoạn văn chứa câu đó.

Mỗi mẫu dữ liệu bao gồm các thành phần:

| Thành phần | Nội dung |
|---|---|
| Source | Câu nguồn tiếng Anh |
| Reference | Bản dịch tham chiếu do con người thực hiện và kiểm chứng |
| Context | Ngữ cảnh cần thiết để hiểu câu nguồn |
| Hypothesis | Bản dịch cần đánh giá |
| Human Evaluation | Kết quả đánh giá theo bộ tiêu chí tiếng Việt phát triển từ LQM |
| Metric Scores | Kết quả đánh giá của các metric tự động |

Nghiên cứu sử dụng LQM làm framework nền tảng để xây dựng bộ tiêu chí đánh giá phù hợp với tiếng Việt, không sử dụng nguyên bản LQM như một chuẩn đánh giá tuyệt đối.

## 1.2. Phân chia tập dữ liệu

Dữ liệu được chia thành ba tập, tương ứng với ba mục đích nghiên cứu khác nhau.

| Tập dữ liệu | Quy mô câu nguồn | Mục đích |
|---|---:|---|
| Tập đánh giá thử (Development Set) | 10 | Hoàn thiện bộ tiêu chí đánh giá tiếng Việt |
| Tập dữ liệu tự nhiên (Natural Test Set) | 240 | Đánh giá hiệu quả của các metric trong điều kiện thực tế |
| Tập dữ liệu thử thách (Challenge Test Set) | Xác định sau | Kiểm chứng khả năng đánh giá từng hiện tượng ngôn ngữ trong điều kiện có kiểm soát |

Ba tập sử dụng các câu nguồn riêng biệt và không trùng lặp về văn bản gốc. Kết quả của từng tập được sử dụng đúng với mục đích thiết kế, không gộp chung để đưa ra kết luận tổng thể.

## 1.3. Tập đánh giá thử (Development Set)

**Quy mô:** 10 câu nguồn, tương ứng với 30 bản dịch tự nhiên.

Tập đánh giá thử được sử dụng để hoàn thiện bộ tiêu chí đánh giá tiếng Việt trước khi tiến hành đánh giá chính thức.

Sau khi nghiên cứu LQM và xây dựng bộ tiêu chí ban đầu, cả ba thành viên đánh giá độc lập tập dữ liệu này để xác định:

- Những tiêu chí có định nghĩa chưa rõ ràng.
- Những tiêu chí có phạm vi chồng chéo.
- Những lỗi tiếng Việt chưa được bao phủ.
- Sự khác biệt trong cách xác định mức độ nghiêm trọng của lỗi.
- Những trường hợp có nhiều cách diễn đạt hợp lệ.

Các thành viên thảo luận kết quả, sửa đổi tiêu chí và thống nhất phương pháp đánh giá.

Việc sử dụng một tập dữ liệu riêng giúp tránh thay đổi tiêu chí trong quá trình đánh giá chính thức, đảm bảo toàn bộ dữ liệu chính thức được đánh giá bằng cùng một phương pháp.

Tập đánh giá thử chỉ chứa các bản dịch tự nhiên mà nhóm chưa biết trước lỗi. Không sử dụng dữ liệu thử thách do nhóm tự xây dựng vì các thành viên đã biết trước những lỗi được tạo ra.

Quy mô 30 bản dịch phục vụ việc thống nhất phương pháp ban đầu, không nhằm chứng minh độ tin cậy thống kê của bộ tiêu chí. Nếu phát hiện những tiêu chí chưa rõ ràng, nhóm bổ sung các ví dụ cần thiết trước khi cố định phương pháp đánh giá.

## 1.4. Tập dữ liệu tự nhiên (Natural Test Set)

**Quy mô:** 240 câu nguồn thuộc sáu lĩnh vực, tương ứng với 800 bản dịch cần đánh giá.

Đây là tập dữ liệu chính của nghiên cứu. Các câu nguồn được thu thập từ văn bản thực tế và dịch bằng các mô hình dịch máy. Đầu ra của mô hình được giữ nguyên, không chủ động sửa lỗi hoặc tạo thêm lỗi.

Tập dữ liệu tự nhiên gồm hai điều kiện thực nghiệm.

### 1.4.1. Dịch không có ngữ cảnh

Toàn bộ 240 câu nguồn được dịch trong điều kiện mô hình chỉ nhận câu cần dịch, không được cung cấp các câu xung quanh, thông tin người nói, người nghe hoặc bản dịch tham chiếu.

**Quy mô:** 720 bản dịch.

Thiết lập này tạo ra dữ liệu phản ánh cách các hệ thống dịch máy xử lý câu độc lập, đồng thời cung cấp nhiều mức độ chất lượng và nhiều dạng lỗi khác nhau để kiểm chứng các metric.

### 1.4.2. Dịch có ngữ cảnh

Sử dụng lại 80 câu thuộc lĩnh vực hội thoại và kể chuyện trong tập 240 câu nguồn. Các câu này được dịch thêm một lần bằng Qwen3-8B với thông tin ngữ cảnh.

**Quy mô:** 80 bản dịch bổ sung.

Ngữ cảnh bao gồm các câu hoặc lượt hội thoại xung quanh, thông tin người nói, người nghe và quan hệ xã hội nếu có thể xác định từ văn bản gốc.

Ví dụ:

| Thành phần | Nội dung |
|---|---|
| Câu nguồn | I'll help you tomorrow. |
| Ngữ cảnh | Người con đang nói chuyện với mẹ |
| Bản dịch không ngữ cảnh | Ngày mai tôi sẽ giúp bạn. |
| Bản dịch có ngữ cảnh | Ngày mai con sẽ giúp mẹ. |

Thiết lập này kiểm chứng hai vấn đề:

- Việc cung cấp ngữ cảnh ảnh hưởng như thế nào đến chất lượng dịch tiếng Việt.
- Các metric tự động có nhận biết được sự thay đổi chất lượng giữa hai điều kiện dịch hay không.

Khi đánh giá các bản dịch, con người được cung cấp cùng một ngữ cảnh. Những metric không hỗ trợ ngữ cảnh được phân tích riêng về giới hạn thông tin đầu vào.

### 1.4.3. Ý nghĩa của tập dữ liệu tự nhiên

Tập dữ liệu tự nhiên phục vụ các mục tiêu chính của nghiên cứu:

- Khảo sát những lỗi thực tế xuất hiện trong dịch máy Anh – Việt.
- Kiểm chứng tính nhất quán khi áp dụng bộ tiêu chí đánh giá tiếng Việt.
- Đo mức độ phù hợp giữa các metric tự động và đánh giá của con người.
- Phân tích hiệu quả của metric trên các lĩnh vực và hiện tượng ngôn ngữ khác nhau.
- Khảo sát ảnh hưởng của ngữ cảnh đến chất lượng dịch và khả năng đánh giá.

Hạn chế của tập dữ liệu tự nhiên là không kiểm soát được loại lỗi, số lượng lỗi và sự xuất hiện đồng thời của nhiều lỗi trong một bản dịch.

Đây là cơ sở để xây dựng thêm tập dữ liệu thử thách.

## 1.5. Tập dữ liệu thử thách (Challenge Test Set)

Tập dữ liệu thử thách được xây dựng nhằm kiểm chứng khả năng đánh giá của các metric đối với từng hiện tượng ngôn ngữ trong điều kiện có kiểm soát.

Khác với dữ liệu tự nhiên, nhóm chủ động xây dựng các cặp bản dịch có sự khác biệt về một hiện tượng ngôn ngữ cụ thể, đồng thời giữ nguyên tối đa những thành phần không liên quan.

### 1.5.1. Lý do xây dựng tập dữ liệu thử thách

Tập dữ liệu tự nhiên tồn tại ba hạn chế chính.

**Thứ nhất, khó cô lập ảnh hưởng của từng loại lỗi.** Một bản dịch có thể đồng thời mắc lỗi ngữ nghĩa, cú pháp và xưng hô. Khi metric đánh giá bản dịch đó, rất khó xác định loại lỗi nào thực sự ảnh hưởng đến điểm số.

**Thứ hai, sự phân bố lỗi không đồng đều.** Những hiện tượng quan trọng đối với tiếng Việt như xưng hô, hàm ý hoặc từ chỉ loại có thể xuất hiện với số lượng quá ít để đưa ra kết luận riêng biệt.

**Thứ ba, khó kiểm tra khả năng chấp nhận nhiều cách dịch hợp lệ.** Metric có thể phạt một bản dịch chỉ vì cách diễn đạt khác với bản dịch tham chiếu, mặc dù bản dịch không mắc lỗi.

Tập dữ liệu thử thách bổ sung bằng chứng có kiểm soát để giải quyết những hạn chế trên.

### 1.5.2. Phân loại dữ liệu thử thách

Tập dữ liệu thử thách gồm ba loại kiểm thử.

| Loại kiểm thử | Tỷ lệ định hướng | Mục đích |
|---|---:|---|
| Bản dịch đúng – sai | 75% | Kiểm tra khả năng nhận biết lỗi |
| Bản dịch đúng – đúng | 12,5% | Kiểm tra khả năng chấp nhận các cách diễn đạt hợp lệ |
| Bản dịch có lỗi nhẹ – lỗi nặng | 12,5% | Kiểm tra khả năng phản ánh mức độ nghiêm trọng |

**A. Bản dịch đúng – sai**

Mỗi cặp gồm một bản dịch đúng và một bản dịch chứa lỗi có chủ đích.

Ví dụ:

- Source: The company did not increase prices.
- A: Công ty không tăng giá.
- B: Công ty tăng giá.

Metric được kỳ vọng đánh giá A tốt hơn B.

Nhóm này chiếm tỷ trọng lớn nhất vì khả năng nhận biết từng loại lỗi là trọng tâm của nghiên cứu.

**B. Bản dịch đúng – đúng**

Mỗi cặp gồm hai bản dịch đều hợp lệ nhưng có cách diễn đạt khác nhau.

Ví dụ:

- Source: She returned home after work.
- A: Cô ấy trở về nhà sau giờ làm việc.
- B: Tan làm, cô ấy về nhà.

Metric được kỳ vọng không phạt quá mức một bản dịch chỉ vì nó khác bản dịch tham chiếu về mặt từ ngữ hoặc cấu trúc.

Nhóm này giúp phân biệt một metric thực sự nhận biết lỗi với một metric chỉ nhạy cảm với sự khác biệt văn bản.

**C. Bản dịch có lỗi nhẹ – lỗi nặng**

Mỗi cặp gồm hai bản dịch có lỗi nhưng mức độ ảnh hưởng khác nhau.

Ví dụ:

- Source: The temperature increased significantly.
- A: Nhiệt độ tăng đáng kễ.
- B: Nhiệt độ giảm đáng kể.

Metric được kỳ vọng đánh giá A tốt hơn B vì lỗi chính tả trong A ít ảnh hưởng đến nội dung hơn lỗi làm đảo ngược thông tin trong B.

Tỷ lệ 6 : 1 : 1 phản ánh thứ tự ưu tiên của ba mục tiêu kiểm thử. Đây là định hướng phân bổ ban đầu, không phải tỷ lệ được quy định bởi LQM hoặc được chứng minh tối ưu bằng thống kê.

### 1.5.3. Phương pháp xác định số lượng mẫu

Số lượng mẫu thử thách được xác định sau khi hoàn thiện bộ tiêu chí đánh giá tiếng Việt và khảo sát sự phân bố lỗi trong dữ liệu tự nhiên.

**Bước 1 — Xác định các loại lỗi cần kiểm chứng**

Các loại lỗi được lựa chọn dựa trên:

- Mức độ liên quan đến đặc trưng ngôn ngữ tiếng Việt.
- Mức độ ảnh hưởng đến chất lượng dịch.
- Số lượng trường hợp xuất hiện trong dữ liệu tự nhiên.
- Khả năng tạo ra lỗi có kiểm soát.

Không bắt buộc mọi loại lỗi trong bộ tiêu chí đều có tập thử thách riêng.

**Bước 2 — Xác định mức độ chi tiết của kết luận**

Nhóm xác định phạm vi kết luận ở cấp độ nhóm lỗi hoặc loại lỗi cụ thể.

Ví dụ, kết luận về khả năng đánh giá ngữ dụng nói chung có yêu cầu dữ liệu khác với việc đưa ra kết luận riêng cho hàm ý, mỉa mai và lời yêu cầu gián tiếp.

Mức độ chi tiết của kết luận càng cao thì số lượng mẫu cần thiết càng lớn.

**Bước 3 — Xác định số mẫu cho từng loại lỗi**

Nếu mục tiêu là ước lượng tỷ lệ metric xếp hạng đúng các cặp bản dịch, số lượng mẫu có thể được tính từ công thức ước lượng tỷ lệ:

n = z² × p(1 − p) / e²

Trong đó:

- n: số cặp cần thiết.
- z: hệ số tương ứng với mức tin cậy.
- p: tỷ lệ đánh giá đúng dự kiến.
- e: biên sai số chấp nhận được.

Với mức tin cậy 95% và lựa chọn thận trọng p = 0,5, số lượng mẫu tham khảo như sau:

| Biên sai số mục tiêu | Số cặp cho mỗi loại lỗi |
|---|---:|
| ±25 điểm phần trăm | 16 |
| ±20 điểm phần trăm | 25 |
| ±15 điểm phần trăm | 43 |
| ±10 điểm phần trăm | 97 |
| ±5 điểm phần trăm | 385 |

Công thức này chỉ cung cấp ước tính cỡ mẫu dưới giả định các mẫu được lấy độc lập từ một phân bố xác định.

Do dữ liệu thử thách được xây dựng có chủ đích, các con số trên được sử dụng để định hướng quy mô và độ chính xác, không đảm bảo khả năng khái quát kết quả sang toàn bộ dữ liệu dịch máy thực tế.

Nếu mục tiêu là chứng minh sự khác biệt giữa hai metric, cỡ mẫu được xác định bằng phương pháp thống kê dành cho dữ liệu ghép cặp.

**Bước 4 — Xác định tổng số mẫu**

Tổng số cặp đúng – sai bằng tổng số cặp được phân bổ cho từng loại lỗi đã lựa chọn.

Số cặp đúng – đúng và lỗi nhẹ – lỗi nặng được xác định dựa trên mục tiêu phân tích riêng của hai nhóm, sử dụng tỷ lệ 6 : 1 : 1 làm định hướng ban đầu.

Trong trường hợp nguồn lực không đủ, nhóm thu hẹp phạm vi các loại lỗi cần đưa ra kết luận riêng biệt thay vì phân bổ quá ít mẫu cho tất cả các loại lỗi.

Toàn bộ số lượng mẫu, loại lỗi và kết quả kỳ vọng được thống nhất trước khi xem kết quả của các metric tự động.

### 1.5.4. Kiểm soát chất lượng dữ liệu thử thách

Các thành viên kiểm tra chéo trong quá trình xây dựng để đảm bảo:

- Lỗi được tạo ra thực sự tồn tại.
- Không xuất hiện thêm lỗi ngoài ý muốn.
- Bản dịch có tính tự nhiên và lỗi tương tự những lỗi có thể xuất hiện trong thực tế.
- Bản dịch đúng không mặc định sao chép nguyên văn bản dịch tham chiếu.
- Các mẫu có sự đa dạng về nội dung và cấu trúc.

Không thực hiện lại toàn bộ quá trình đánh giá độc lập sau khi cả nhóm đã thống nhất nhãn lỗi và kết quả kỳ vọng.

Kết quả trên tập dữ liệu thử thách được báo cáo riêng với dữ liệu tự nhiên và không được sử dụng để suy ra tần suất mắc lỗi thực tế của các mô hình dịch.

## 1.6. Tổng hợp quy mô dữ liệu

Gọi N là số cặp dữ liệu thử thách được xác định sau khi hoàn thiện bộ tiêu chí đánh giá.

| Tập dữ liệu | Câu nguồn riêng biệt | Bản dịch cần đánh giá |
|---|---:|---:|
| Đánh giá thử | 10 | 30 |
| Tự nhiên – không ngữ cảnh | 240 | 720 |
| Tự nhiên – có ngữ cảnh | Tái sử dụng 80 câu | 80 |
| Thử thách | N | 2N |
| **Dữ liệu chính thức** | **240 + N** | **800 + 2N** |
| **Toàn bộ nghiên cứu** | **250 + N** | **830 + 2N** |

Mỗi câu nguồn có một bản dịch tham chiếu được con người thực hiện và kiểm chứng. Bản dịch tham chiếu không được tính vào số bản dịch cần đánh giá.

Dữ liệu khảo sát bên ngoài được lựa chọn từ tập dữ liệu chính thức, không hình thành một tập dữ liệu mới.

---

# 2. Phân phối dữ liệu

## 2.1. Nguyên tắc phân phối

Dữ liệu được phân phối theo bốn chiều:

| Chiều phân phối | Mục đích |
|---|---|
| Lĩnh vực nội dung | Đảm bảo đa dạng loại văn bản |
| Hiện tượng ngôn ngữ | Bao phủ những đặc trưng cần nghiên cứu |
| Độ dài và cấu trúc câu | Đảm bảo đa dạng độ phức tạp |
| Ngữ cảnh | Bao phủ những hiện tượng không thể đánh giá đầy đủ bằng câu độc lập |

Các chiều phân phối có thể giao nhau. Một câu thuộc lĩnh vực hội thoại có thể đồng thời chứa hiện tượng xưng hô, phủ định và cấu trúc câu điều kiện.

Việc phân phối dữ liệu phục vụ mục tiêu nghiên cứu có chủ đích, không nhằm tái hiện chính xác tỷ lệ sử dụng dịch máy trong thực tế.

## 2.2. Phân phối theo lĩnh vực

Tập dữ liệu tự nhiên gồm 240 câu nguồn, được phân bổ đồng đều giữa sáu lĩnh vực.

| Lĩnh vực | Số câu | Tỷ lệ |
|---|---:|---:|
| Tin tức – kinh tế | 40 | 16,67% |
| Khoa học – công nghệ | 40 | 16,67% |
| Hướng dẫn – đời sống | 40 | 16,67% |
| Hội thoại | 40 | 16,67% |
| Kể chuyện – văn hóa | 40 | 16,67% |
| Hành chính – trang trọng | 40 | 16,67% |
| **Tổng** | **240** | **100%** |

### Tin tức – kinh tế

Tập trung vào số liệu, tên riêng, thời gian, địa điểm, quan hệ nhân quả, ý phủ định và tính chính xác của thông tin.

Lĩnh vực này phục vụ việc đánh giá khả năng bảo toàn nội dung và phát hiện những lỗi làm sai lệch thông tin thực tế.

### Khoa học – công nghệ

Tập trung vào thuật ngữ chuyên ngành, từ đa nghĩa, định nghĩa, cấu trúc câu phức và quan hệ giữa các khái niệm.

Lĩnh vực này kiểm tra khả năng đánh giá độ chính xác của bản dịch trong những văn bản có yêu cầu cao về nội dung và tính logic.

### Hướng dẫn – đời sống

Tập trung vào trình tự hành động, điều kiện, ngoại lệ, số lượng, đơn vị đo và mức độ bắt buộc.

Lĩnh vực này đặc biệt phù hợp để khảo sát mức độ nghiêm trọng của lỗi vì những thay đổi nhỏ trong bản dịch có thể làm thay đổi hành động mà người đọc cần thực hiện.

### Hội thoại

Tập trung vào đại từ nhân xưng, vai vế, quan hệ xã hội, phép lịch sự, hàm ý, cảm xúc và mục đích giao tiếp.

Đây là lĩnh vực quan trọng đối với nghiên cứu tiếng Việt vì nhiều đặc trưng ngôn ngữ không thể được đánh giá đầy đủ nếu thiếu thông tin về người nói và người nghe.

### Kể chuyện – văn hóa

Tập trung vào tham chiếu nhân vật, thành ngữ, sắc thái, văn phong và những cách diễn đạt phụ thuộc ngữ cảnh.

Lĩnh vực này giúp kiểm tra khả năng metric chấp nhận nhiều cách dịch hợp lệ và nhận biết những lỗi không thể xác định bằng sự tương đồng từ vựng đơn thuần.

### Hành chính – trang trọng

Tập trung vào nghĩa vụ, điều kiện, mức độ bắt buộc, mức độ chắc chắn, thuật ngữ hành chính và tính trang trọng.

Lĩnh vực này phục vụ việc kiểm tra khả năng bảo toàn nội dung chính xác đồng thời duy trì phong cách giao tiếp phù hợp.

## 2.3. Phân phối theo hiện tượng ngôn ngữ

Sáu cấp độ ngôn ngữ học của LQM được sử dụng làm cơ sở ban đầu để xác định những hiện tượng cần bao phủ trong dữ liệu.

| Cấp độ | Hiện tượng cần khảo sát | Mức độ ưu tiên |
|---|---|---|
| Ngôn ngữ học xã hội (Sociolinguistics) | Xưng hô, vai vế, quan hệ xã hội, mức độ trang trọng, phương ngữ | Cao |
| Ngữ dụng (Pragmatics) | Hàm ý, ý định giao tiếp, thành ngữ, mỉa mai, sắc thái | Cao |
| Ngữ nghĩa (Semantics) | Phủ định, số liệu, đa nghĩa, thêm hoặc bỏ ý, quan hệ logic | Cao |
| Hình thái – cú pháp (Morphosyntax) | Từ chỉ loại, trật tự từ, hư từ, thời – thể, cấu trúc câu | Cao |
| Chính tả (Orthography) | Dấu thanh, dấu phụ, viết hoa, dấu câu | Trung bình |
| Biểu diễn ký tự (Graphetics) | Ký tự bất thường, lỗi mã hóa văn bản | Thấp |

Danh sách trên phục vụ thiết kế và lựa chọn dữ liệu, không phải danh sách tiêu chí đánh giá tiếng Việt cuối cùng.

**Đối với dữ liệu tự nhiên:** lựa chọn các câu nguồn chứa những hiện tượng ngôn ngữ đa dạng, không áp đặt trước số lượng lỗi mà các mô hình phải mắc.

**Đối với dữ liệu thử thách:** phân bổ số lượng mẫu theo những loại lỗi được lựa chọn sau khi hoàn thiện bộ tiêu chí đánh giá và khảo sát dữ liệu tự nhiên.

Ưu tiên các hiện tượng đặc trưng của tiếng Việt, những lỗi có ảnh hưởng lớn đến chất lượng dịch và những lỗi khó phân tích riêng biệt trên dữ liệu tự nhiên.

Biểu diễn ký tự không phải trọng tâm của nghiên cứu. Các lỗi thuộc nhóm này vẫn được ghi nhận nếu xuất hiện trong dữ liệu tự nhiên, nhưng không bắt buộc xây dựng tập thử thách riêng.

## 2.4. Phân phối theo độ dài

Tập 240 câu nguồn tự nhiên được phân phối theo số từ trong câu tiếng Anh.

| Độ dài | Số câu | Tỷ lệ |
|---|---:|---:|
| 1–5 từ | 12 | 5% |
| 6–15 từ | 72 | 30% |
| 16–30 từ | 96 | 40% |
| 31–50 từ | 48 | 20% |
| 51–80 từ | 12 | 5% |
| **Tổng** | **240** | **100%** |

Phần lớn dữ liệu tập trung vào các câu có độ dài từ 6 đến 30 từ.

Các câu ngắn phục vụ việc kiểm tra hội thoại, hàm ý và sắc thái giao tiếp. Các câu dài phục vụ việc kiểm tra khả năng bảo toàn nội dung, cấu trúc cú pháp và quan hệ logic.

Bên cạnh độ dài, dữ liệu bao phủ nhiều dạng cấu trúc như câu đơn, câu ghép, câu phức, câu điều kiện, câu phủ định, câu bị động và câu chứa mệnh đề phụ.

Độ dài không được xem là thước đo duy nhất của độ khó. Một câu hội thoại ngắn vẫn có thể khó dịch nếu phụ thuộc nhiều vào ngữ cảnh hoặc quan hệ xã hội.

## 2.5. Phân phối theo ngữ cảnh

Tập dữ liệu tự nhiên được chia thành hai nhóm phục vụ thiết lập thực nghiệm.

| Nhóm | Lĩnh vực | Số câu | Tỷ lệ |
|---|---|---:|---:|
| Nhóm đánh giá chủ yếu ở cấp câu | Tin tức, khoa học, hướng dẫn, hành chính | 160 | 66,67% |
| Nhóm thực nghiệm có ngữ cảnh | Hội thoại, kể chuyện | 80 | 33,33% |
| **Tổng** | | **240** | **100%** |

### Nhóm đánh giá chủ yếu ở cấp câu

Các câu được lựa chọn sao cho chứa đủ thông tin để đánh giá nội dung và chất lượng dịch ở cấp câu. Những trường hợp cần ngữ cảnh nhưng không có đủ thông tin để xác định bản dịch phù hợp được loại bỏ.

### Nhóm thực nghiệm có ngữ cảnh

Các câu được lựa chọn sao cho ngữ cảnh có giá trị thực sự đối với việc xác định bản dịch phù hợp.

Thông tin ngữ cảnh bao gồm:

- Các câu hoặc lượt hội thoại trước và sau câu cần dịch.
- Người nói và người nghe.
- Quan hệ xã hội giữa các nhân vật.
- Tình huống và mục đích giao tiếp.
- Đối tượng hoặc sự kiện được tham chiếu.

Không bắt buộc mọi mẫu có đầy đủ tất cả các trường trên. Thông tin được lưu dựa trên những gì có thể xác định từ văn bản gốc, không tự suy diễn quan hệ hoặc tình huống không có căn cứ.

Việc phân chia theo ngữ cảnh giúp nghiên cứu khả năng xử lý những đặc trưng ngôn ngữ tiếng Việt phụ thuộc vào thông tin ngoài câu, đồng thời phân biệt hạn chế của metric với hạn chế do thiếu thông tin đầu vào.

# 3. Mô hình dịch và thiết lập thực nghiệm

## 3.1. Mục đích lựa chọn mô hình

Nghiên cứu sử dụng các mô hình dịch máy nhằm tạo ra những bản dịch đa dạng về chất lượng, cách diễn đạt và loại lỗi để kiểm chứng khả năng đánh giá của các metric tự động.

Việc chỉ sử dụng một mô hình có thể khiến dữ liệu bị giới hạn bởi những đặc điểm riêng của mô hình đó.

Do đó, nhóm lựa chọn các mô hình có phương thức huấn luyện, kiến trúc và cách thực hiện nhiệm vụ dịch khác nhau.

Mục tiêu của nghiên cứu không phải xác định mô hình dịch tốt nhất mà là xác định các metric có đánh giá đúng sự khác biệt về chất lượng giữa các bản dịch hay không.

## 3.2. Các mô hình được lựa chọn

| Mô hình | Kiến trúc | Vai trò trong nghiên cứu |
|---|---|---|
| EnViT5 | Encoder–Decoder | Đại diện mô hình chuyên biệt cho dịch Anh – Việt |
| NLLB-200 Distilled 600M | Encoder–Decoder | Đại diện mô hình dịch máy đa ngôn ngữ |
| Qwen3-8B | Decoder-only | Đại diện mô hình ngôn ngữ lớn có khả năng dịch theo hướng dẫn và ngữ cảnh |

### EnViT5

Được lựa chọn để khảo sát các bản dịch từ một mô hình tập trung vào cặp ngôn ngữ Anh – Việt.

### NLLB-200

Được lựa chọn để bổ sung dữ liệu từ một mô hình dịch máy được huấn luyện trên nhiều ngôn ngữ, có phương thức học biểu diễn khác với mô hình chuyên biệt.

### Qwen3-8B

Được lựa chọn vì có khả năng thực hiện nhiệm vụ dịch thông qua hướng dẫn bằng ngôn ngữ tự nhiên và tiếp nhận thông tin ngữ cảnh.

Mô hình này đồng thời được sử dụng để thực hiện thí nghiệm đối chứng giữa dịch có và không có ngữ cảnh.

Việc lựa chọn ba mô hình không hàm ý mô hình nào có chất lượng cao hơn. Do mỗi nhóm chỉ có một mô hình đại diện, nghiên cứu không đưa ra kết luận khái quát về toàn bộ các mô hình cùng kiến trúc.

## 3.3. Thiết lập dịch không có ngữ cảnh

Ký hiệu: S0 – Sentence-only.

Đây là điều kiện dịch chính, được áp dụng cho toàn bộ 240 câu nguồn tự nhiên.

Mô hình chỉ nhận câu tiếng Anh cần dịch, không nhận các thông tin bổ sung như:

- Những câu hoặc lượt hội thoại xung quanh.
- Thông tin về người nói và người nghe.
- Quan hệ xã hội giữa các nhân vật.
- Bản dịch tham chiếu.
- Kết quả của các mô hình khác.

Các mô hình được yêu cầu tạo bản dịch tiếng Việt, bảo toàn nội dung câu nguồn và không bổ sung thông tin không có căn cứ.

Thiết lập này phản ánh quá trình dịch ở cấp câu, đồng thời tạo điều kiện quan sát những hạn chế khi mô hình không được cung cấp đầy đủ ngữ cảnh.

## 3.4. Thiết lập dịch có ngữ cảnh

Ký hiệu: S1 – Context-aware.

Áp dụng cho Qwen3-8B trên 80 câu nguồn thuộc lĩnh vực hội thoại và kể chuyện.

Ngoài câu cần dịch, mô hình được cung cấp:

- Tối đa hai câu hoặc lượt hội thoại trước câu nguồn.
- Tối đa hai câu hoặc lượt hội thoại sau câu nguồn.
- Thông tin người nói, người nghe và quan hệ xã hội nếu xác định được từ văn bản gốc.

Tổng độ dài ngữ cảnh tiếng Anh không vượt quá 160 từ. Những trường hợp không thể xác định thông tin về nhân vật được giữ ở trạng thái chưa xác định, không tự suy diễn.

Mô hình chỉ dịch câu nguồn, không dịch lại toàn bộ phần ngữ cảnh.

### Nguyên tắc đối chứng

Hai điều kiện S0 và S1 sử dụng cùng mô hình, phiên bản checkpoint, câu nguồn, bản dịch tham chiếu và cấu hình sinh văn bản.

Thông tin ngữ cảnh là yếu tố thực nghiệm chính được thay đổi.

Người đánh giá được cung cấp cùng một ngữ cảnh khi đánh giá bản dịch của cả hai điều kiện.

Mục đích là xác định:

- Ngữ cảnh có giúp cải thiện chất lượng dịch hay không.
- Những loại lỗi nào có thể được giảm bớt khi cung cấp ngữ cảnh.
- Các metric có nhận biết được những thay đổi về chất lượng dịch hay không.

Kết quả chỉ phản ánh ảnh hưởng của ngữ cảnh đối với mô hình được thực nghiệm, không mặc định khái quát cho mọi mô hình dịch.

## 3.5. Nguyên tắc thiết lập thực nghiệm

Cấu hình cụ thể của từng mô hình, phương pháp giải mã, prompt và môi trường chạy sẽ được xác định sau khi nhóm nghiên cứu và kiểm tra khả năng hoạt động của các mô hình.

Các nguyên tắc chung gồm:

- Không fine-tuning trên dữ liệu nghiên cứu.
- Không sử dụng bản dịch tham chiếu làm đầu vào cho mô hình.
- Không cung cấp trước danh sách lỗi cần kiểm chứng.
- Không sinh nhiều bản dịch rồi lựa chọn bản tốt nhất.
- Cố định cấu hình trước khi chạy dữ liệu chính thức.
- Lưu phiên bản checkpoint, thư viện và thông số thực nghiệm để hỗ trợ tái lập kết quả.

Không bắt buộc ba mô hình sử dụng cùng một cấu hình sinh văn bản vì mỗi mô hình có phương thức hoạt động khác nhau.

Riêng hai điều kiện S0 và S1 của Qwen3 phải sử dụng cùng cấu hình, nhằm hạn chế ảnh hưởng của các biến số ngoài ngữ cảnh.

## 3.6. Nguyên tắc xử lý đầu ra

Bản dịch được giữ nguyên nhằm phản ánh đúng hành vi của mô hình.

Chỉ loại bỏ những thành phần kỹ thuật được xác định trước, chẳng hạn token đặc biệt hoặc tiền tố ngôn ngữ.

Không sửa chính tả, điều chỉnh cách diễn đạt, sửa lỗi dịch hoặc loại bỏ bản dịch chỉ vì chất lượng thấp.

Những trường hợp mô hình sinh sai ngôn ngữ, lặp nội dung, bổ sung giải thích hoặc không hoàn thành bản dịch được ghi nhận như một phần kết quả thực nghiệm.

Phân biệt lỗi của mô hình với lỗi kỹ thuật của môi trường chạy. Chỉ thực hiện lại quá trình sinh khi xảy ra lỗi kỹ thuật, sử dụng cùng cấu hình đã xác định.

Lưu đồng thời đầu ra nguyên bản và đầu ra sau khi loại bỏ các thành phần kỹ thuật để đảm bảo khả năng kiểm chứng.

# 4. Phương pháp đánh giá nội bộ

## 4.1. Mục đích

Đánh giá nội bộ nhằm xác định chất lượng bản dịch dựa trên bộ tiêu chí tiếng Việt được phát triển từ LQM.

Kết quả đánh giá của con người được sử dụng làm chuẩn đối chiếu thực nghiệm cho các metric tự động.

Việc có nhiều người đánh giá độc lập giúp hạn chế sự phụ thuộc vào nhận định chủ quan của từng thành viên, đồng thời kiểm chứng khả năng áp dụng nhất quán của bộ tiêu chí.

## 4.2. Số người đánh giá

| Tập dữ liệu | Phương pháp đánh giá |
|---|---|
| Development Set | Ba thành viên đánh giá độc lập |
| Natural Test Set | Hai thành viên đánh giá độc lập mỗi bản dịch |
| Challenge Test Set | Kiểm tra chéo và thống nhất trong quá trình xây dựng |

Đối với dữ liệu tự nhiên, hai người đánh giá có vai trò ngang nhau. Không phân biệt người đánh giá chính và người đánh giá bổ sung.

Thành viên thứ ba tham gia giải quyết những trường hợp bất đồng.

Các vai trò được luân phiên giữa ba thành viên nhằm cân bằng khối lượng công việc và hạn chế ảnh hưởng của một cá nhân đối với kết quả cuối cùng.

Đối với dữ liệu thử thách, không thực hiện lại toàn bộ quá trình đánh giá độc lập vì loại lỗi và kết quả kỳ vọng đã được kiểm tra và thống nhất trong quá trình xây dựng.

## 4.3. Thông tin cung cấp cho người đánh giá

| Thông tin | Nhóm đánh giá cấp câu | Nhóm thực nghiệm ngữ cảnh |
|---|---|---|
| Câu nguồn tiếng Anh | Có | Có |
| Bản dịch cần đánh giá | Có | Có |
| Bản dịch tham chiếu | Có thể đối chiếu | Có thể đối chiếu |
| Ngữ cảnh bổ sung | Không bắt buộc | Có |

Bản dịch tham chiếu chỉ đóng vai trò hỗ trợ. Người đánh giá không mặc định bản dịch khác với reference là bản dịch sai.

Trong quá trình đánh giá độc lập, người đánh giá không được cung cấp:

- Tên mô hình tạo bản dịch.
- Điều kiện dịch S0 hoặc S1.
- Điểm của các metric tự động.
- Kết quả của người đánh giá khác.
- Các bản dịch khác của cùng câu nguồn.

Thứ tự bản dịch được xáo trộn nhằm hạn chế thiên lệch theo mô hình và thứ tự đánh giá.

Không thể đảm bảo người đánh giá hoàn toàn không nhận ra câu nguồn hoặc đặc điểm riêng của từng mô hình. Việc ẩn thông tin chỉ nhằm giảm thiểu ảnh hưởng của những yếu tố này.

## 4.4. Ví dụ về kết quả đánh giá

**Source:** Only five students passed the examination.

**Hypothesis:** Có năm mươi sinh viên vượt qua kỳ thi.

| Vị trí | Loại lỗi dự kiến | Mức độ dự kiến |
|---|---|---|
| năm mươi | Sai số lượng | Major |
| Thiếu nội dung tương ứng với “only” | Bỏ sót ý nghĩa hạn định | Major |

Nếu hai lỗi được xác định là độc lập và sử dụng trọng số đề xuất tại phần 3, tổng điểm phạt là 10.

Danh sách lỗi và mức độ nghiêm trọng trong ví dụ chỉ mang tính minh họa, phụ thuộc vào bộ tiêu chí cuối cùng.

## 4.5. Đo độ đồng thuận

Độ đồng thuận được tính trên kết quả đánh giá độc lập, trước khi các thành viên thảo luận hoặc giải quyết bất đồng.

Nghiên cứu xem xét ba khía cạnh của độ đồng thuận.

### 4.5.1. Đồng thuận về sự tồn tại của lỗi

Kiểm tra hai người đánh giá có cùng nhận định bản dịch chứa lỗi hay không.

Sử dụng tỷ lệ đồng thuận trực tiếp và Krippendorff's Alpha cho dữ liệu phân loại.

Krippendorff's Alpha cho phép xem xét mức độ đồng thuận sau khi tính đến sự trùng hợp ngẫu nhiên và phù hợp với thiết kế không phải mọi thành viên đều đánh giá mọi mẫu.

### 4.5.2. Đồng thuận về loại lỗi

Sử dụng chỉ số Jaccard để đo mức độ trùng khớp giữa các tập hợp loại lỗi được hai người phát hiện.

J(A, B) = |A ∩ B| / |A ∪ B|

Ví dụ:

- Người A phát hiện lỗi ngữ nghĩa, ngữ dụng và cú pháp.
- Người B phát hiện lỗi ngữ nghĩa, cú pháp và chính tả.

Hai người đồng thuận ở hai trong tổng số bốn nhóm lỗi khác nhau. Jaccard bằng 0,5.

Chỉ số có thể được tính ở cấp độ nhóm lỗi và loại lỗi cụ thể.

Những bản dịch được cả hai xác định không có lỗi được báo cáo riêng, không đưa vào phép tính Jaccard khi cả hai tập hợp đều rỗng.

Jaccard chỉ phản ánh sự trùng khớp của tập hợp nhãn lỗi, không trực tiếp đo sự đồng thuận về số lượng hoặc vị trí lỗi.

### 4.5.3. Đồng thuận về mức độ nghiêm trọng

Sử dụng Weighted Cohen's Kappa để đánh giá mức độ đồng thuận giữa Minor, Major và Critical đối với những lỗi được xác định là cùng một lỗi.

Tính kết quả riêng cho từng cặp thành viên.

Những lỗi chỉ được một người phát hiện không được đưa vào phép đo đồng thuận về mức độ nghiêm trọng, nhưng được ghi nhận trong phân tích bất đồng về phát hiện lỗi.

Phương thức ghép các lỗi tương ứng và trọng số của Kappa cần được thống nhất trước khi tính toán.

### 4.5.4. Ý nghĩa của các chỉ số

Ba khía cạnh đồng thuận trả lời những câu hỏi khác nhau:

| Khía cạnh | Câu hỏi cần trả lời |
|---|---|
| Phát hiện lỗi | Hai người có cùng nhận thấy bản dịch có vấn đề không? |
| Phân loại lỗi | Hai người có hiểu vấn đề theo cùng một tiêu chí không? |
| Mức độ nghiêm trọng | Hai người có đánh giá tương đồng về ảnh hưởng của lỗi không? |

Không sử dụng một chỉ số duy nhất để kết luận về độ tin cậy của toàn bộ bộ tiêu chí.

Độ đồng thuận cao cũng không mặc nhiên chứng minh kết quả đánh giá là chính xác, vì các thành viên vẫn có thể cùng bỏ sót một loại lỗi.

## 4.6. Giải quyết bất đồng

Các bất đồng được chia thành bốn dạng chính.

| Dạng bất đồng | Nội dung |
|---|---|
| Phát hiện lỗi | Một người phát hiện, người còn lại không phát hiện |
| Phân loại lỗi | Cùng nhận thấy vấn đề nhưng gán loại lỗi khác nhau |
| Mức độ nghiêm trọng | Thống nhất lỗi nhưng khác nhau về mức độ |
| Số lượng lỗi | Không thống nhất một vấn đề là một lỗi hay nhiều lỗi độc lập |

Thành viên thứ ba xem xét bản dịch và câu nguồn, hình thành nhận định ban đầu trước khi đọc kết quả của hai người đánh giá.

Sau đó, đối chiếu các nhận định với bộ tiêu chí và đưa ra quyết định kèm lý do.

Không mặc định giải quyết bất đồng bằng cách lấy trung bình điểm số hoặc bỏ phiếu đa số.

Nếu không đủ căn cứ để xác định lỗi, giữ trạng thái chưa xác định thay vì buộc phải đưa ra một kết luận.

## 4.7. Tổng hợp kết quả cuối cùng

Kết quả đánh giá cuối cùng được xác định từ danh sách lỗi đã thống nhất sau quá trình giải quyết bất đồng.

Điểm chất lượng được tính từ danh sách lỗi cuối cùng theo phương pháp tại phần 3.

Nghiên cứu lưu đồng thời:

- Kết quả đánh giá độc lập ban đầu.
- Những bất đồng giữa các thành viên.
- Quyết định và lý do phân xử.
- Danh sách lỗi cuối cùng.
- Điểm chất lượng cuối cùng.

Việc lưu kết quả ban đầu giúp đo độ đồng thuận một cách độc lập với quá trình phân xử.

## 4.8. Kiểm soát chất lượng

Bộ tiêu chí được cố định trước khi đánh giá dữ liệu chính thức.

Những lỗi chưa được bao phủ được ghi nhận bằng nhãn Other/Unmapped. Những trường hợp không đủ căn cứ xác định lỗi được ghi nhận bằng nhãn Uncertain.

Không mặc định những bản dịch có lỗi chưa xác định là bản dịch hoàn toàn đúng hoặc có điểm phạt bằng 0.

Kết quả của các metric tự động và khảo sát bên ngoài không được sử dụng để điều chỉnh nhận định trong quá trình đánh giá nội bộ.

Nếu phát hiện vấn đề cần xem xét lại sau khi đối chiếu với các nguồn đánh giá khác, nhóm lưu kết quả hậu kiểm riêng, không ghi đè kết quả thực nghiệm ban đầu.

# 5. Thiết kế đánh giá bên ngoài

## 5.1. Mục đích

Đánh giá nội bộ được thực hiện bởi ba thành viên trực tiếp nghiên cứu và xây dựng bộ tiêu chí đánh giá tiếng Việt phát triển từ LQM, sau đây gọi là LQM-VI.

Do các thành viên đã có thời gian nghiên cứu và thống nhất phương pháp, kết quả đánh giá nội bộ chưa phản ánh đầy đủ khả năng áp dụng bộ tiêu chí đối với những người không tham gia xây dựng.

Đánh giá bên ngoài được thực hiện nhằm:

- Kiểm chứng khả năng áp dụng LQM-VI bởi những người không trực tiếp xây dựng bộ tiêu chí.
- Kiểm tra mức độ rõ ràng và khả năng phân biệt giữa các loại lỗi.
- Đối chiếu kết quả phát hiện lỗi, phân loại lỗi và xác định mức độ nghiêm trọng với đánh giá nội bộ.
- Phát hiện những lỗi hoặc hiện tượng ngôn ngữ chưa được bộ tiêu chí bao phủ.
- Thu thập thêm bằng chứng độc lập về chất lượng bản dịch.

Đánh giá bên ngoài sử dụng cùng bộ tiêu chí và phương pháp gán nhãn lỗi với đánh giá nội bộ.

Kết quả thu được đóng vai trò bổ trợ, không thay thế đánh giá nội bộ và không được xem là điều kiện bắt buộc để hoàn thành nghiên cứu.

## 5.2. Đối tượng tham gia

Người tham gia cần có khả năng đọc hiểu tiếng Anh và tiếng Việt để đối chiếu câu nguồn với bản dịch.

Không yêu cầu người tham gia có chuyên môn về ngôn ngữ học, dịch thuật hoặc kiến thức trước đó về LQM.

Trước khi đánh giá, người tham gia được cung cấp hướng dẫn ngắn về:

- Cách sử dụng công cụ đánh giá.
- Cấu trúc phân cấp của bộ tiêu chí LQM-VI.
- Cách xác định vị trí và phân loại lỗi.
- Cách xác định mức độ nghiêm trọng.
- Cách xử lý những trường hợp không chắc chắn.

Các định nghĩa và ví dụ của từng tiêu chí được tích hợp trực tiếp vào công cụ để người tham gia có thể tra cứu trong quá trình đánh giá.

Không yêu cầu ghi nhớ toàn bộ bộ tiêu chí trước khi bắt đầu.

Có thể thu thập thêm thông tin tự đánh giá về năng lực tiếng Anh và kinh nghiệm dịch thuật để hỗ trợ phân tích sự khác biệt giữa những người đánh giá.

## 5.3. Phương thức tổ chức

Thay vì xây dựng các biểu mẫu khảo sát với những câu hỏi được thiết kế riêng, nhóm sử dụng một công cụ gán nhãn lỗi dịch thuật trực tuyến, phát triển dựa trên phương thức hoạt động của công cụ LQM Translation Error Tagging Tool.

Tất cả người tham gia sử dụng chung một công cụ, một hệ thống tiêu chí và một phương pháp đánh giá.

Người tham gia được phép:

- Tự lựa chọn mô hình dịch.
- Tự lựa chọn mẫu dữ liệu còn khả dụng.
- Đánh giá một hoặc nhiều lỗi trên cùng một bản dịch.
- Bỏ qua những mẫu không muốn hoặc không đủ khả năng đánh giá.
- Kết thúc và tiếp tục đánh giá vào thời điểm khác.

Không quy định số lượng mẫu tối thiểu hoặc tối đa mà mỗi người phải đánh giá.

Mức 8–10 mẫu mỗi người chỉ được sử dụng để ước tính nguồn lực và số lượng người tham gia dự kiến.

Mỗi lượt đánh giá được lưu độc lập. Người tham gia không cần hoàn thành một biểu mẫu hoặc một phiên đánh giá mới có thể đóng góp kết quả vào nghiên cứu.

## 5.4. Phạm vi và quy mô dữ liệu

### 5.4.1. Dữ liệu sử dụng

Đánh giá bên ngoài sử dụng dữ liệu từ hai tập chính thức:

| Tập dữ liệu | Số bản dịch | Mục đích |
|---|---:|---|
| Natural Test Set | 800 | Đối chiếu kết quả gán nhãn lỗi với đánh giá nội bộ |
| Challenge Test Set | 2N | Kiểm chứng độc lập các lỗi và biến thể do nhóm xây dựng |
| **Tổng** | **800 + 2N** | |

Trong đó N là số cặp dữ liệu thử thách được xác định sau khi hoàn thiện bộ tiêu chí tiếng Việt.

Toàn bộ dữ liệu chính thức có thể được đưa lên công cụ đánh giá. Không cần xây dựng thêm một tập dữ liệu riêng cho người tham gia bên ngoài.

Kết quả đánh giá trên Natural Test Set và Challenge Test Set được phân tích riêng vì hai tập có mục đích và phương pháp xây dựng khác nhau.

### 5.4.2. Số lượt đánh giá trên mỗi bản dịch

Mỗi bản dịch được đánh giá tối đa ba lần bởi ba người tham gia khác nhau.

Số lượt đánh giá được tính theo từng bản dịch cụ thể, không phải theo câu nguồn.

Ví dụ, một câu nguồn có ba bản dịch từ EnViT5, NLLB-200 và Qwen3-8B. Mỗi bản dịch có bộ đếm riêng và có thể nhận tối đa ba lượt đánh giá bên ngoài.

Các bản dịch có và không có ngữ cảnh cũng được quản lý độc lập.

| Tập dữ liệu | Số bản dịch | Lượt tối đa mỗi bản | Tổng lượt tối đa |
|---|---:|---:|---:|
| Natural Test Set | 800 | 3 | 2.400 |
| Challenge Test Set | 2N | 3 | 6N |
| **Tổng** | **800 + 2N** | **3** | **2.400 + 6N** |

Ba lượt đánh giá bên ngoài được tính riêng, không bao gồm các lượt đánh giá nội bộ tại phần 4.

### 5.4.3. Lý do lựa chọn ba lượt đánh giá

Nếu một bản dịch chỉ được một người đánh giá, kết quả có thể phụ thuộc hoàn toàn vào nhận định của người đó.

Việc thu thập tối đa ba lượt đánh giá độc lập giúp nhóm có thêm cơ sở để:

- Quan sát sự khác biệt giữa những người đánh giá.
- Đối chiếu nhiều nhận định với kết quả nội bộ.
- Xác định những loại lỗi gây bất đồng.
- Hạn chế việc một số ít mẫu nhận quá nhiều lượt đánh giá trong khi các mẫu khác chưa được đánh giá.

Giới hạn ba lượt là quyết định thiết kế nhằm cân bằng giữa độ bao phủ dữ liệu và số nhận định độc lập trên mỗi mẫu, không phải cỡ mẫu được chứng minh tối ưu bằng thống kê.

Không bắt buộc toàn bộ dữ liệu phải đạt đủ ba lượt đánh giá bên ngoài. Nghiên cứu sử dụng số lượng kết quả thực tế thu thập được và báo cáo mức độ bao phủ tương ứng.

## 5.5. Thiết kế công cụ đánh giá

### 5.5.1. Lựa chọn mô hình và mẫu dữ liệu

Công cụ cho phép người tham gia lựa chọn trực tiếp mô hình dịch và mẫu muốn đánh giá.

| Chức năng | Nội dung |
|---|---|
| Model Selection | Lựa chọn EnViT5, NLLB-200 hoặc Qwen3-8B |
| Sample Selection | Lựa chọn bản dịch còn khả dụng của mô hình |
| Translation Condition | Phân biệt bản dịch có và không có ngữ cảnh nếu áp dụng |
| Challenge Dataset | Lựa chọn dữ liệu thử thách do nhóm xây dựng |
| Previous / Next | Di chuyển giữa các mẫu khả dụng |
| Skip | Bỏ qua mẫu hiện tại |
| Progress | Hiển thị tiến độ đóng góp và số mẫu còn khả dụng |

Dữ liệu Challenge được tổ chức thành một nhóm riêng vì các bản dịch trong tập này do nhóm xây dựng, không phải đầu ra trực tiếp của mô hình.

Không hiển thị loại cặp thử thách, nhãn lỗi đã thống nhất hoặc kết quả kỳ vọng của Challenge cho người tham gia.

Danh sách mẫu được cập nhật dựa trên số lượt đánh giá đã lưu trong hệ thống.

### 5.5.2. Thông tin hiển thị

Sau khi lựa chọn mẫu, công cụ hiển thị:

| Thành phần | Nội dung |
|---|---|
| Source Sentence | Câu nguồn tiếng Anh |
| Context | Ngữ cảnh nếu có |
| Reference | Bản dịch tham chiếu |
| Model Output | Bản dịch cần đánh giá |

Ngữ cảnh và bản dịch tham chiếu được cung cấp tương tự phương pháp đánh giá nội bộ.

Bản dịch tham chiếu chỉ có vai trò hỗ trợ đối chiếu, không được xem là cách dịch đúng duy nhất.

Người tham gia không được xem điểm metric tự động, nhãn lỗi nội bộ hoặc kết quả của những người đã đánh giá mẫu đó.

### 5.5.3. Xác định vị trí lỗi

Người tham gia trực tiếp lựa chọn vùng văn bản có lỗi bằng cách bôi đen từ hoặc cụm từ tương ứng.

Công cụ hỗ trợ ba trường hợp:

| Trường hợp | Cách đánh dấu |
|---|---|
| Lỗi xuất hiện trong bản dịch | Chọn vùng văn bản trong bản dịch |
| Thiếu nội dung | Chọn phần thông tin tương ứng trong câu nguồn |
| Lỗi ảnh hưởng đến toàn bộ câu | Chọn phạm vi toàn câu |

Vị trí lỗi được lưu cùng với thông tin phân loại để phục vụ việc đối chiếu giữa những người đánh giá.

### 5.5.4. Phân loại lỗi theo cấu trúc phân cấp

Các nhãn lỗi được lấy trực tiếp từ bộ tiêu chí LQM-VI đã hoàn thiện tại phần 3.

Quá trình lựa chọn bắt buộc thực hiện lần lượt theo thứ tự:

**Error Category → Error Type → Error Subcategory → Error Severity**

| Cấp độ | Nội dung |
|---|---|
| Error Category | Nhóm lỗi cấp cao, tương ứng với cấu trúc ngôn ngữ học của bộ tiêu chí |
| Error Type | Loại lỗi thuộc nhóm đã lựa chọn |
| Error Subcategory | Loại lỗi chi tiết thuộc Error Type |
| Error Severity | Mức độ nghiêm trọng của lỗi |

Sau khi chọn Error Category, hệ thống chỉ hiển thị các Error Type thuộc nhóm đó.

Sau khi chọn Error Type, hệ thống chỉ hiển thị các Error Subcategory tương ứng.

Người tham gia không thể bỏ qua một cấp phân loại để lựa chọn trực tiếp cấp thấp hơn.

Khi thay đổi Category hoặc Error Type, những lựa chọn thuộc các cấp thấp hơn được đặt lại để tránh tạo ra tổ hợp nhãn không hợp lệ.

Nếu một Error Type không có Subcategory trong bộ tiêu chí cuối cùng, người tham gia xác nhận lựa chọn không có phân loại chi tiết.

Mỗi nhãn đi kèm định nghĩa và ví dụ để hỗ trợ người tham gia đưa ra lựa chọn.

### 5.5.5. Xác định mức độ nghiêm trọng

Mỗi lỗi được xác định theo một trong ba mức độ đã thống nhất tại phần 3.

| Mức độ | Ý nghĩa |
|---|---|
| Minor | Lỗi có ảnh hưởng hạn chế |
| Major | Lỗi ảnh hưởng đáng kể đến nội dung hoặc khả năng sử dụng bản dịch |
| Critical | Lỗi gây sai lệch nghiêm trọng hoặc phá vỡ mục đích giao tiếp chính |

Không mặc định một loại lỗi luôn có cùng mức độ nghiêm trọng.

Người tham gia lựa chọn mức độ dựa trên ảnh hưởng thực tế của lỗi trong câu nguồn và ngữ cảnh.

### 5.5.6. Ghi nhận nhiều lỗi

Sau khi lựa chọn đầy đủ vị trí lỗi, Category, Error Type, Subcategory và Severity, người tham gia sử dụng chức năng Add Error Tag để thêm lỗi vào danh sách.

Một bản dịch có thể chứa nhiều lỗi độc lập.

Công cụ cho phép:

- Thêm nhiều nhãn lỗi.
- Xem lại các lỗi đã ghi nhận.
- Sửa hoặc xóa nhãn trước khi lưu.
- Ghi nhận lỗi chưa được bộ tiêu chí bao phủ.
- Ghi nhận trường hợp chưa xác định được nhãn phù hợp.

Không bắt buộc người tham gia phải chọn một nhãn cụ thể khi chưa đủ căn cứ.

### 5.5.7. Hoàn thành lượt đánh giá

Trước khi lưu, người tham gia xác nhận trạng thái đánh giá của bản dịch:

- Có lỗi.
- Không có lỗi.
- Không chắc chắn.

Đối với bản dịch có lỗi, người tham gia cần ghi nhận ít nhất một lỗi hoặc một vấn đề chưa phân loại được.

Đối với bản dịch không có lỗi, danh sách lỗi được lưu dưới dạng rỗng.

Trạng thái không chắc chắn được lưu riêng, không được xem là bản dịch hoàn toàn đúng.

Có thể ghi nhận thêm độ tự tin khi lựa chọn nhãn và độ khó của lượt đánh giá. Những thông tin này phục vụ việc phân tích khả năng sử dụng bộ tiêu chí, không trực tiếp ảnh hưởng đến điểm chất lượng bản dịch.

Thời gian đánh giá được ghi nhận tự động.

## 5.6. Cơ chế lưu trữ và quản lý lượt đánh giá

### 5.6.1. Lưu kết quả

Mỗi lần người tham gia sử dụng chức năng Save, toàn bộ kết quả của lượt đánh giá được gửi và lưu vào hệ thống.

Thông tin cần lưu gồm:

| Thành phần | Nội dung |
|---|---|
| Evaluator ID | Mã người đánh giá |
| Sample ID | Mã câu nguồn |
| Translation ID | Mã bản dịch cụ thể |
| Model ID | Mô hình tạo bản dịch, nếu có |
| Dataset | Natural hoặc Challenge |
| Translation Condition | Điều kiện sinh bản dịch |
| Error Tags | Danh sách lỗi đã ghi nhận |
| Error Severity | Mức độ nghiêm trọng của từng lỗi |
| Evaluation Status | Có lỗi, không có lỗi hoặc không chắc chắn |
| Confidence | Độ tự tin nếu được ghi nhận |
| Difficulty | Độ khó nếu được ghi nhận |
| Duration | Thời gian đánh giá |
| Timestamp | Thời điểm lưu kết quả |
| LQM-VI Version | Phiên bản bộ tiêu chí được sử dụng |

Một lần Save thành công được tính là một lượt đánh giá hoàn chỉnh, bất kể bản dịch chứa bao nhiêu lỗi.

Hệ thống chỉ tăng bộ đếm sau khi dữ liệu đã được lưu thành công.

### 5.6.2. Cơ chế tự động ẩn mẫu

Mỗi bản dịch có bộ đếm số lượt đánh giá bên ngoài riêng biệt.

| Số lượt đánh giá | Trạng thái |
|---:|---|
| 0 | Chưa được đánh giá |
| 1 | Còn thiếu hai lượt |
| 2 | Còn thiếu một lượt |
| 3 | Đã hoàn thành, ẩn khỏi danh sách mẫu khả dụng |

Sau mỗi lần Save thành công, hệ thống cập nhật số lượt đánh giá của bản dịch.

Khi bản dịch đạt đủ ba lượt đánh giá từ ba người khác nhau, bản dịch đó tự động được ẩn khỏi danh sách lựa chọn của tất cả người tham gia bên ngoài.

Dữ liệu gốc và kết quả đánh giá vẫn được giữ trong hệ thống để phục vụ phân tích.

Việc một bản dịch đã hoàn thành không ảnh hưởng đến các bản dịch khác của cùng câu nguồn.

### 5.6.3. Kiểm soát phản hồi trùng lặp

Mỗi người chỉ được đóng góp một lượt đánh giá chính thức trên mỗi bản dịch.

Sau khi lưu kết quả, bản dịch đó không còn xuất hiện trong danh sách mẫu khả dụng của chính người vừa đánh giá, ngay cả khi chưa đạt đủ ba lượt.

Hệ thống sử dụng mã người đánh giá ổn định để nhận diện những lượt đánh giá đã thực hiện.

Không tăng bộ đếm trong các trường hợp:

- Người tham gia sử dụng chức năng Skip.
- Người tham gia chưa hoàn thành việc đánh giá.
- Quá trình lưu dữ liệu thất bại.
- Người tham gia gửi lại cùng một lượt đánh giá.

Các lượt đánh giá ở trạng thái không chắc chắn vẫn được lưu và tính vào giới hạn ba lượt nếu đáp ứng điều kiện của một lượt đánh giá hoàn chỉnh. Khi phân tích, các lượt này được báo cáo riêng và không mặc định có điểm chất lượng bằng 0.

### 5.6.4. Xử lý đánh giá đồng thời

Nhiều người có thể lựa chọn cùng một bản dịch tại cùng thời điểm.

Do đó, trước khi lưu kết quả, hệ thống cần kiểm tra lại:

- Người tham gia đã từng đánh giá bản dịch này hay chưa.
- Bản dịch đã đạt giới hạn ba lượt hay chưa.

Việc kiểm tra, lưu kết quả và cập nhật số lượt phải được xử lý thống nhất tại hệ thống lưu trữ để tránh vượt quá giới hạn khi nhiều người gửi kết quả đồng thời.

Nếu bản dịch vừa đạt đủ ba lượt trước khi người tham gia lưu, công cụ thông báo mẫu đã hoàn thành và không tính thêm lượt đánh giá chính thức.

Có thể sử dụng cơ chế giữ chỗ tạm thời để hạn chế trường hợp người tham gia mất công đánh giá một mẫu đã được người khác hoàn thành.

## 5.7. Phương pháp phân phối dữ liệu

Người tham gia được tự do lựa chọn mô hình và mẫu dữ liệu.

Không sử dụng cơ chế bắt buộc phân công một tập câu hỏi cố định cho từng người.

Giới hạn ba lượt đánh giá trên mỗi bản dịch giúp hạn chế sự tập trung quá mức vào một số mẫu cụ thể.

Công cụ có thể cung cấp các chức năng hỗ trợ:

- Lọc theo mô hình.
- Lọc theo lĩnh vực.
- Lọc theo số lượt đánh giá hiện có.
- Xáo trộn danh sách mẫu.
- Đề xuất những mẫu chưa được đánh giá hoặc còn thiếu lượt.

Các chức năng này chỉ hỗ trợ người tham gia lựa chọn, không bắt buộc họ phải đánh giá những mẫu được đề xuất.

Do người tham gia có quyền tự lựa chọn, phân phối kết quả đánh giá bên ngoài có thể không đồng đều giữa các mô hình, lĩnh vực và độ dài câu.

Giới hạn ba lượt chỉ đảm bảo không có bản dịch nào nhận quá nhiều đánh giá, không đảm bảo tất cả bản dịch đều được đánh giá.

Nghiên cứu cần theo dõi và báo cáo phân phối thực tế thay vì giả định dữ liệu bên ngoài có cùng phân phối với Natural Test Set.

## 5.8. Kiểm soát chất lượng

Trước khi triển khai chính thức, nhóm thử nghiệm công cụ với một số người không tham gia xây dựng bộ tiêu chí.

Mục đích là kiểm tra:

- Khả năng hiểu và sử dụng các nhãn phân cấp.
- Khả năng xác định vị trí lỗi.
- Khả năng phân biệt mức độ nghiêm trọng.
- Mức độ dễ sử dụng của giao diện.
- Thời gian trung bình của một lượt đánh giá.
- Cơ chế lưu kết quả và tự động ẩn mẫu.

Sử dụng dữ liệu từ Development Set hoặc các ví dụ riêng để thử nghiệm.

Kết quả từ giai đoạn này không được tính vào số lượt đánh giá chính thức.

Không loại bỏ phản hồi chỉ vì người tham gia đưa ra nhận định khác với nhóm nghiên cứu.

Những trường hợp chưa xác định được lỗi hoặc không tìm được nhãn phù hợp cũng là dữ liệu có giá trị để xem xét khả năng áp dụng bộ tiêu chí.

Các phản hồi không hợp lệ hoặc trùng lặp được xử lý theo quy tắc xác định trước. Nếu một lượt đánh giá bị loại sau khi kiểm tra, bộ đếm của bản dịch được cập nhật lại để có thể tiếp nhận người đánh giá khác.

## 5.9. Tổng hợp và đối chiếu kết quả

### 5.9.1. Độ bao phủ dữ liệu

Sau khi kết thúc hoạt động đánh giá bên ngoài, nhóm thống kê:

| Nhóm dữ liệu | Ý nghĩa |
|---|---|
| 0 lượt đánh giá | Chưa có bằng chứng bổ sung từ người tham gia bên ngoài |
| 1 lượt đánh giá | Có một nhận định độc lập để đối chiếu với nội bộ |
| 2 lượt đánh giá | Có thể phân tích sự đồng thuận giữa hai người tham gia |
| 3 lượt đánh giá | Có thể phân tích kết quả của ba người tham gia độc lập |

Báo cáo đồng thời số lượng lượt đánh giá, số bản dịch đã được đánh giá và số bản dịch đạt đủ ba lượt.

Các bản dịch có một hoặc hai lượt đánh giá vẫn được sử dụng trong những phân tích phù hợp, không mặc định loại bỏ.

### 5.9.2. Đối chiếu với đánh giá nội bộ

Do cả hai nhóm sử dụng cùng bộ tiêu chí, kết quả có thể được đối chiếu theo các khía cạnh:

| Khía cạnh | Nội dung phân tích |
|---|---|
| Phát hiện lỗi | Hai nhóm có cùng nhận định bản dịch chứa lỗi hay không |
| Vị trí lỗi | Mức độ trùng khớp của vùng văn bản được đánh dấu |
| Error Category | Đồng thuận ở cấp nhóm lỗi |
| Error Type | Đồng thuận ở cấp loại lỗi |
| Error Subcategory | Đồng thuận ở cấp lỗi chi tiết |
| Error Severity | Đồng thuận về mức độ nghiêm trọng |
| Độ bao phủ | Những lỗi chưa tìm được tiêu chí phù hợp |
| Khả năng sử dụng | Độ tự tin, độ khó và thời gian đánh giá |
| Điểm chất lượng | Mức độ phù hợp giữa điểm chất lượng của hai nhóm |

Cấu trúc phân cấp cho phép xác định mức độ bất đồng cụ thể.

Ví dụ, hai người có thể thống nhất lỗi thuộc nhóm Semantics nhưng không thống nhất Error Type hoặc Subcategory. Trường hợp này khác với việc hai người lựa chọn hai nhóm lỗi hoàn toàn khác nhau.

Các phương pháp đo độ đồng thuận tại mục 4.5 có thể được sử dụng lại khi phù hợp, có tính đến số người đánh giá không đồng đều giữa các bản dịch.

### 5.9.3. Tổng hợp điểm chất lượng

Điểm chất lượng của từng lượt đánh giá được tính theo cùng hệ trọng số và phương pháp tại phần 3.

Kết quả của mỗi người được lưu độc lập.

Không gộp toàn bộ lỗi do nhiều người phát hiện thành một danh sách lỗi duy nhất vì điều này có thể làm tăng số lỗi một cách không hợp lý.

Nhóm có thể báo cáo trung bình, trung vị và độ phân tán của điểm chất lượng trên mỗi bản dịch, đồng thời giữ lại danh sách lỗi gốc của từng người.

Những lượt đánh giá chưa đủ căn cứ để tính điểm được phân tích riêng.

Đánh giá bên ngoài không được sử dụng để ghi đè kết quả đánh giá nội bộ ban đầu.

## 5.10. Giới hạn của phương pháp

Người tham gia bên ngoài không có cùng mức độ hiểu biết và kinh nghiệm như các thành viên trực tiếp xây dựng bộ tiêu chí.

Sự bất đồng có thể xuất phát từ năng lực ngôn ngữ, cách hiểu định nghĩa, kinh nghiệm đánh giá hoặc hạn chế thực tế của bộ tiêu chí.

Ngoài ra, việc cho phép tự lựa chọn mô hình và mẫu có thể tạo ra thiên lệch lựa chọn. Người tham gia có thể ưu tiên một số mô hình, lĩnh vực hoặc những câu dễ đánh giá.

Việc hiển thị tên mô hình cũng có thể ảnh hưởng đến kỳ vọng của người đánh giá.

Do đó, kết quả đánh giá bên ngoài được sử dụng như bằng chứng bổ sung mang tính khám phá, không được xem là một tập đánh giá ngẫu nhiên đại diện cho toàn bộ dữ liệu nghiên cứu.

Giá trị chính của phương pháp là kiểm chứng khả năng sử dụng LQM-VI bởi những người không trực tiếp tham gia xây dựng bộ tiêu chí, đồng thời bổ sung các nhận định độc lập về chất lượng bản dịch.

# 6. Nguồn dữ liệu và quy trình xây dựng dữ liệu

## 6.1. Tổng quan quy trình

Quá trình xây dựng dữ liệu được chia thành các bước:

1. Xác định nguồn văn bản phù hợp với sáu lĩnh vực.
2. Thu thập văn bản gốc.
3. Tiền xử lý và tách câu.
4. Lọc dữ liệu không đạt yêu cầu.
5. Lấy mẫu theo phân phối đã xác định.
6. Xây dựng và kiểm tra bản dịch tham chiếu.
7. Cố định tập đánh giá thử và tập dữ liệu tự nhiên.
8. Sinh bản dịch bằng các mô hình.
9. Hoàn thiện bộ tiêu chí và đánh giá dữ liệu tự nhiên.
10. Xây dựng tập dữ liệu thử thách.
11. Lựa chọn dữ liệu và xây dựng biểu mẫu khảo sát.
12. Kiểm tra, lưu trữ và quản lý phiên bản dữ liệu.

Các bước được tổ chức nhằm đảm bảo dữ liệu có nguồn gốc rõ ràng, đáp ứng phân phối nghiên cứu và hạn chế việc lựa chọn mẫu dựa trên kết quả thực nghiệm.

## 6.2. Nguyên tắc lựa chọn nguồn dữ liệu

### 6.2.1. Sử dụng văn bản tiếng Anh thực tế

Dữ liệu được thu thập trực tiếp từ những văn bản tiếng Anh đã tồn tại, thay vì yêu cầu mô hình ngôn ngữ lớn tạo toàn bộ câu nguồn.

Cách tiếp cận này giúp duy trì tính tự nhiên của nội dung, sự đa dạng về cấu trúc câu và những hiện tượng ngôn ngữ xuất hiện trong các văn bản thực tế.

Không sử dụng LLM để viết lại câu nguồn nhằm cố tình làm cho bản dịch trở nên khó hơn.

### 6.2.2. Không sử dụng trực tiếp tập dữ liệu huấn luyện của mô hình

Các tập dữ liệu song ngữ như MTet và PhoMT đã được sử dụng để huấn luyện EnViT5.

Nếu sử dụng lại những tập dữ liệu này để đánh giá, một phần câu nguồn hoặc bản dịch tham chiếu có thể đã xuất hiện trong quá trình huấn luyện mô hình.

Điều này có thể khiến dữ liệu thu được không phản ánh đầy đủ hành vi của mô hình trên những văn bản chưa từng gặp.

Do đó, nghiên cứu lựa chọn văn bản tiếng Anh từ các nguồn độc lập và xây dựng bản dịch tham chiếu riêng.

Phương pháp này giúp giảm nguy cơ trùng lặp với dữ liệu huấn luyện đã được công bố, nhưng không đảm bảo loại bỏ hoàn toàn khả năng mô hình đã tiếp xúc với văn bản trong quá trình pretraining.

### 6.2.3. Thu thập văn bản có ngữ cảnh

Không thu thập trực tiếp những câu tiếng Anh rời rạc mà không biết xuất xứ.

Nhóm thu thập toàn bộ bài viết, chương sách, đoạn truyện hoặc tài liệu gốc trước khi tách câu.

Việc giữ văn bản gốc giúp:

- Xác định chính xác ý nghĩa của câu.
- Kiểm tra các đối tượng được tham chiếu.
- Xác định tình huống giao tiếp và quan hệ giữa các nhân vật.
- Xây dựng bản dịch tham chiếu phù hợp.
- Kiểm chứng lại dữ liệu khi phát hiện vấn đề.

## 6.3. Nguồn dữ liệu

### 6.3.1. Tổng hợp nguồn dữ liệu đề xuất

| Lĩnh vực | Nguồn chính | Loại văn bản | Phương thức thu thập |
|---|---|---|---|
| Tin tức – kinh tế | English Wikinews | Bài báo và tin tức | MediaWiki API |
| Khoa học – công nghệ | English Wikibooks | Sách giáo khoa và tài liệu giải thích | MediaWiki API |
| Hướng dẫn – đời sống | Wikibooks Cookbook và các sách hướng dẫn | Công thức, chỉ dẫn, quy trình | MediaWiki API |
| Hội thoại | Pratham Books | Hội thoại giữa các nhân vật trong truyện | Git repository |
| Kể chuyện – văn hóa | Pratham Books | Đoạn kể chuyện và mô tả | Git repository |
| Hành chính – trang trọng | Federal Register | Thông báo và văn bản hành chính | REST API |

Các nguồn được lựa chọn dựa trên khả năng tiếp cận văn bản gốc, thông tin xuất xứ, ngữ cảnh và điều kiện sử dụng dữ liệu.

Đây là danh sách nguồn đề xuất chính thức trong thiết kế. Khả năng truy cập và số lượng mẫu đạt yêu cầu cần được kiểm tra trước khi tiến hành thu thập toàn bộ.

### 6.3.2. Tin tức – kinh tế

**Nguồn:** [English Wikinews](https://en.wikinews.org/)

Wikinews cung cấp các bài viết về những sự kiện thực tế thuộc nhiều lĩnh vực như kinh tế, xã hội, khoa học và chính trị.

Ưu tiên thu thập các bài có nội dung:

- Hoạt động kinh tế và thương mại.
- Sự kiện xã hội.
- Số liệu và thống kê.
- Chính sách và quyết định.
- Quan hệ nguyên nhân – kết quả.

Nguồn này phù hợp với việc khảo sát những lỗi liên quan đến số liệu, tên riêng, thời gian, phủ định và bảo toàn nội dung.

Ưu tiên bài viết được xuất bản từ ngày 17/12/2024 trở đi để thống nhất điều kiện sử dụng theo giấy phép CC BY 4.0, ngoại trừ những nội dung có quy định riêng.

Wikinews chuyển sang trạng thái chỉ đọc từ ngày 4/5/2026. Vì vậy, cần kiểm tra khả năng truy cập API hoặc bản lưu trữ chính thức trước khi triển khai.

**Hạn chế:** Wikinews không đại diện đầy đủ cho toàn bộ văn phong báo chí chuyên nghiệp và báo chí kinh tế.

### 6.3.3. Khoa học – công nghệ

**Nguồn:** [English Wikibooks](https://en.wikibooks.org/)

Các sách ưu tiên:

- [General Biology](https://en.wikibooks.org/wiki/General_Biology)
- [Computer Programming](https://en.wikibooks.org/wiki/Computer_Programming)
- [Programming Fundamentals](https://en.wikibooks.org/wiki/Programming_Fundamentals)

Lựa chọn những đoạn văn giải thích khái niệm, mô tả hiện tượng hoặc trình bày quan hệ giữa các thành phần trong một hệ thống.

Không sử dụng đoạn mã nguồn, công thức toán học đứng riêng, bảng thông số hoặc danh sách thuật ngữ không tạo thành câu hoàn chỉnh.

Nguồn này phù hợp để khảo sát:

- Thuật ngữ chuyên ngành.
- Từ đa nghĩa.
- Cấu trúc câu phức.
- Quan hệ logic.
- Định nghĩa và giải thích.

**Hạn chế:** Văn bản từ Wikibooks chủ yếu mang tính giáo dục, không đại diện đầy đủ cho văn phong bài báo khoa học chuyên sâu.

### 6.3.4. Hướng dẫn – đời sống

**Nguồn:** [Wikibooks Cookbook](https://en.wikibooks.org/wiki/Cookbook) và các sách hướng dẫn phù hợp trên Wikibooks.

Ưu tiên thu thập những câu chứa:

- Chỉ dẫn thực hiện hành động.
- Trình tự thực hiện.
- Điều kiện và ngoại lệ.
- Số lượng và đơn vị đo.
- Cảnh báo.
- Mức độ bắt buộc.

Ví dụ, một câu hướng dẫn có thể yêu cầu thực hiện hành động chỉ khi một điều kiện nhất định được đáp ứng.

Những thay đổi nhỏ trong cách dịch từ chỉ điều kiện, phủ định hoặc đơn vị đo có thể làm thay đổi đáng kể ý nghĩa của chỉ dẫn.

Không lấy danh sách nguyên liệu hoặc các bước rời rạc không đủ thông tin để hình thành một đơn vị dịch hoàn chỉnh.

**Hạn chế:** Nếu sử dụng quá nhiều dữ liệu từ Cookbook, lĩnh vực hướng dẫn – đời sống có thể bị thiên lệch về nội dung nấu ăn. Do đó, cần mở rộng sang những sách hướng dẫn sinh hoạt và thực hành khác nếu cần.

### 6.3.5. Hội thoại

**Nguồn:** [Pratham Books Source Repository](https://github.com/global-asp/pb-source)

Repository cung cấp các truyện có giấy phép mở dưới định dạng Markdown, trong đó có văn bản tiếng Anh.

Nhóm lựa chọn các lượt hội thoại giữa những nhân vật trong các tình huống như gia đình, trường học, bạn bè và sinh hoạt thường ngày.

Đối với mỗi câu hội thoại, lưu thông tin:

- Người nói.
- Người nghe.
- Quan hệ giữa hai nhân vật.
- Tình huống giao tiếp.
- Những lượt hội thoại trước và sau.

Chỉ ghi nhận thông tin có thể xác định từ văn bản gốc.

Nguồn này đặc biệt phù hợp với nghiên cứu những đặc trưng tiếng Việt như xưng hô, vai vế, sắc thái, phép lịch sự và ý định giao tiếp.

**Hạn chế:** Đây là hội thoại được viết trong truyện, phần lớn hướng đến độc giả nhỏ tuổi, không phải bản ghi hội thoại tự nhiên giữa những người đang giao tiếp ngoài thực tế.

Kết quả nghiên cứu cần được diễn giải phù hợp với đặc điểm này.

### 6.3.6. Kể chuyện – văn hóa

**Nguồn:** [Pratham Books Source Repository](https://github.com/global-asp/pb-source)

Sử dụng những đoạn kể chuyện, mô tả nhân vật, cảm xúc, hành động và sự kiện.

Không sử dụng các lượt hội thoại làm câu nguồn cho lĩnh vực này.

Tập kể chuyện và tập hội thoại được lấy từ những truyện khác nhau để hạn chế sự phụ thuộc giữa hai nhóm dữ liệu.

Nguồn này phục vụ việc khảo sát:

- Tham chiếu giữa các nhân vật.
- Sắc thái cảm xúc.
- Thành ngữ và cách diễn đạt.
- Văn phong.
- Ý nghĩa phụ thuộc ngữ cảnh.

**Hạn chế:** Dữ liệu có thể tập trung vào một số bối cảnh văn hóa và nhóm độc giả nhất định, không đại diện cho toàn bộ văn học hoặc truyện kể tiếng Anh.

### 6.3.7. Hành chính – trang trọng

**Nguồn:** [Federal Register](https://www.federalregister.gov/)

Federal Register cung cấp các thông báo và văn bản của các cơ quan liên bang Hoa Kỳ.

Ưu tiên các văn bản liên quan đến:

- Giáo dục.
- Dịch vụ công.
- Môi trường.
- Quy trình hành chính.
- Thông báo chính thức.
- Quy định và điều kiện thực hiện.

Ưu tiên văn bản được xuất bản từ năm 2025 trở đi.

Nhóm lựa chọn những câu chứa các hiện tượng như nghĩa vụ, mức độ bắt buộc, mức độ chắc chắn, điều kiện và văn phong trang trọng.

Hạn chế những đoạn văn sử dụng quá nhiều thuật ngữ pháp lý chuyên biệt hoặc yêu cầu kiến thức chuyên môn ngoài phạm vi nghiên cứu.

**Hạn chế:** Văn bản hành chính Hoa Kỳ có những đặc điểm riêng về hệ thống pháp luật và cách trình bày, không đại diện cho toàn bộ văn bản hành chính tiếng Anh.

## 6.4. Kiểm tra giấy phép và quyền sử dụng

Trước khi thu thập dữ liệu, nhóm kiểm tra điều kiện sử dụng của từng nguồn.

| Nguồn | Điều kiện cần kiểm tra |
|---|---|
| Wikinews | Giấy phép của từng bài viết và nội dung bên thứ ba |
| Wikibooks | Giấy phép CC BY-SA tương ứng và yêu cầu ghi công |
| Pratham Books | Giấy phép của từng truyện, ưu tiên CC BY 4.0 |
| Federal Register | Quyền sử dụng đối với từng tài liệu và nội dung do bên thứ ba cung cấp |

Các thông tin cần lưu bao gồm tên tác giả hoặc tổ chức, URL nguồn, giấy phép, phiên bản văn bản và thời điểm thu thập.

Không mặc định mọi nội dung trên một website đều sử dụng chung một giấy phép.

Đối với Federal Register, không mặc định mọi tài liệu xuất hiện trên website của chính phủ Hoa Kỳ đều được phép sử dụng hoặc phân phối lại không giới hạn ở mọi quốc gia.

Cần phân biệt quyền truy cập, quyền lưu trữ, quyền tạo bản dịch và quyền phát hành lại dữ liệu.

Nếu không xác định được quyền tạo bản dịch hoặc lưu trữ phục vụ nghiên cứu, loại tài liệu khỏi tập ứng viên.

Khi phát hành dữ liệu, các thành phần phải tuân thủ giấy phép tương ứng của nguồn gốc. Không gộp toàn bộ dữ liệu thành một giấy phép chung nếu điều kiện của các nguồn khác nhau.

## 6.5. Quy trình thu thập dữ liệu

### 6.5.1. Quy mô thu thập ban đầu

Nhóm không thu thập đúng 240 câu rồi sử dụng trực tiếp.

Cần xây dựng một tập ứng viên lớn hơn để có đủ dữ liệu cho quá trình lọc và lựa chọn theo phân phối.

| Lĩnh vực | Số câu ứng viên tối thiểu sau lọc cơ bản | Số câu chính thức |
|---|---:|---:|
| Tin tức – kinh tế | 100 | 40 |
| Khoa học – công nghệ | 100 | 40 |
| Hướng dẫn – đời sống | 100 | 40 |
| Hội thoại | 100 | 40 |
| Kể chuyện – văn hóa | 100 | 40 |
| Hành chính – trang trọng | 100 | 40 |
| **Tổng** | **600** | **240** |

Ngoài 240 câu nguồn tự nhiên, tập ứng viên còn phục vụ việc lựa chọn 10 câu nguồn đánh giá thử.

Con số 600 là quy mô thu thập ban đầu, không phải giới hạn tối đa.

Nếu chưa đủ số câu đạt yêu cầu, tiếp tục thu thập thêm theo từng lô khoảng 50 câu ứng viên trong lĩnh vực còn thiếu.

Dữ liệu Challenge được bổ sung riêng sau khi xác định những hiện tượng cần kiểm chứng.

### 6.5.2. Thu thập Wikinews và Wikibooks

Sử dụng MediaWiki Action API thay vì trực tiếp cào toàn bộ giao diện website.

API endpoint:

- Wikinews: https://en.wikinews.org/w/api.php
- Wikibooks: https://en.wikibooks.org/w/api.php

Quy trình thu thập:

1. Tìm kiếm danh sách bài viết hoặc trang theo lĩnh vực.
2. Thu thập tiêu đề, page ID và thông tin phiên bản.
3. Tải nội dung bài viết hoặc chương sách.
4. Lưu văn bản gốc trước khi xử lý.
5. Trích xuất phần nội dung chính.
6. Lưu thông tin nguồn và giấy phép.

Sử dụng các chức năng API:

| Chức năng | Mục đích |
|---|---|
| action=query | Tìm kiếm và truy xuất danh sách trang |
| list=search | Tìm trang theo từ khóa |
| list=categorymembers | Lấy trang theo danh mục |
| prop=links | Lấy danh sách chương hoặc bài con |
| action=parse | Lấy nội dung đã được phân tích từ trang |
| oldid | Truy xuất phiên bản cụ thể của văn bản |

Đối với Wikinews, kiểm tra ngày xuất bản thực tế thay vì sử dụng ngày chỉnh sửa gần nhất.

Đối với Wikibooks, loại bỏ những thành phần điều hướng, bảng biểu và mã nguồn không thuộc nội dung văn bản cần dịch.

Giới hạn tốc độ thu thập ban đầu ở mức một yêu cầu mỗi giây cho mỗi máy chủ, đồng thời tuân thủ giới hạn do nguồn cung cấp quy định.

Khi gặp lỗi truy cập tạm thời, thực hiện lại yêu cầu với khoảng thời gian chờ tăng dần. Không vượt giới hạn truy cập hoặc tìm cách bỏ qua các biện pháp kiểm soát của website.

Nếu Wikinews API không khả dụng, xem xét bản lưu trữ chính thức sau khi kiểm tra phiên bản và giấy phép.

### 6.5.3. Thu thập Pratham Books

Tải repository `global-asp/pb-source` và lưu commit SHA tại thời điểm thu thập.

Ưu tiên đọc các tệp Markdown trong thư mục tiếng Anh `en/`.

Quy trình:

1. Đọc danh sách truyện.
2. Kiểm tra giấy phép và thông tin xuất bản.
3. Tách nội dung truyện khỏi hình ảnh, thông tin tác giả và metadata.
4. Giữ nguyên thứ tự trang, đoạn văn và lượt hội thoại.
5. Xác định các câu thuộc hội thoại hoặc kể chuyện.
6. Ghi nhận ngữ cảnh cần thiết cho từng câu.

Các dấu phân trang trong Markdown không được xem mặc nhiên là dấu kết thúc câu.

Không cập nhật repository giữa quá trình xây dựng dữ liệu nếu phiên bản đã được sử dụng để lấy mẫu.

Việc cố định commit giúp đảm bảo nhóm có thể truy xuất lại đúng văn bản đã sử dụng.

### 6.5.4. Thu thập Federal Register

Sử dụng [Federal Register REST API](https://www.federalregister.gov/developers/documentation/api/v1).

API endpoint dự kiến:

https://www.federalregister.gov/api/v1/documents.json

Thiết lập truy vấn ban đầu:

| Tham số | Giá trị dự kiến |
|---|---|
| Ngày xuất bản | Từ 01/01/2025 |
| Loại tài liệu | NOTICE |
| Số tài liệu mỗi trang | 100 |
| Phương thức phân trang | Theo kết quả trả về của API |

Thông tin cần thu thập:

- Mã tài liệu.
- Tiêu đề.
- Ngày xuất bản.
- Cơ quan ban hành.
- Phần tóm tắt.
- URL văn bản.
- URL nội dung XML nếu có.

Ưu tiên lấy câu từ phần tóm tắt vì nội dung thường ngắn gọn và tương đối độc lập.

Nếu số lượng câu không đủ, tiếp tục lấy các đoạn phù hợp từ nội dung đầy đủ của văn bản.

Ưu tiên XML hoặc văn bản có cấu trúc thay vì PDF để hạn chế sai sót trong quá trình trích xuất.

Không lấy bình luận của cá nhân, tài liệu đính kèm hoặc trích dẫn của bên thứ ba nếu chưa xác định được quyền sử dụng.

Các tham số và trường dữ liệu trả về cần được kiểm tra bằng một lượt truy vấn nhỏ trước khi chạy thu thập chính thức.

## 6.6. Tiền xử lý dữ liệu

### 6.6.1. Chuẩn hóa văn bản

Văn bản được chuẩn hóa nhằm loại bỏ những thành phần kỹ thuật không liên quan đến nội dung.

Các thao tác gồm:

- Chuẩn hóa định dạng UTF-8 và Unicode NFC.
- Chuẩn hóa khoảng trắng.
- Loại bỏ thẻ HTML và Markdown không thuộc nội dung.
- Loại bỏ ký tự điều khiển không mang thông tin.
- Loại bỏ phần điều hướng website.
- Tách nội dung văn bản khỏi bảng biểu và hình ảnh.

Không tự ý sửa ngữ pháp, thay đổi từ ngữ, loại bỏ dấu câu có ý nghĩa hoặc viết lại câu nguồn.

Lưu đồng thời văn bản nguyên bản và văn bản đã chuẩn hóa.

### 6.6.2. Tách câu

Sử dụng spaCy với mô hình tiếng Anh `en_core_web_sm` làm công cụ tách câu ban đầu.

Sau khi tách tự động, kiểm tra những trường hợp dễ xảy ra sai sót:

- Từ viết tắt.
- Số thập phân.
- Dấu ngoặc kép.
- Lời thoại.
- Dấu chấm trong tên riêng.
- Danh sách và tiêu đề.

Đối với hội thoại, một lượt phát ngôn ngắn có ý nghĩa hoàn chỉnh có thể được sử dụng làm đơn vị dữ liệu.

Không gộp lời nói của nhiều nhân vật thành cùng một câu nguồn.

Mỗi câu lưu vị trí trong đoạn văn và tài liệu gốc để có thể kiểm tra lại khi cần thiết.

### 6.6.3. Kiểm tra ngôn ngữ

Sử dụng fastText Language Identification (`lid.176.bin`) để sàng lọc những câu không phải tiếng Anh.

Ngưỡng dự kiến ban đầu là xác suất nhận diện tiếng Anh từ 0,80 trở lên.

Các câu ngắn hoặc có nhiều tên riêng có thể nhận điểm thấp dù vẫn là tiếng Anh. Những trường hợp này được kiểm tra thủ công thay vì loại bỏ tự động.

Công cụ nhận diện ngôn ngữ chỉ hỗ trợ lọc dữ liệu, không thay thế kiểm tra của con người.

Đối với bản dịch do mô hình tạo ra, việc sinh sai ngôn ngữ được ghi nhận là một lỗi của mô hình, không phải lý do để tự động xóa bản dịch khỏi dữ liệu thực nghiệm.

### 6.6.4. Loại bỏ dữ liệu trùng lặp

Dữ liệu có thể xuất hiện nhiều lần do bài viết được đăng lại, nhiều trang chứa cùng nội dung hoặc các tài liệu có đoạn văn tương tự.

Thực hiện hai hình thức kiểm tra.

| Hình thức | Phương pháp |
|---|---|
| Trùng lặp hoàn toàn | So sánh SHA-256 của câu sau khi chuẩn hóa phục vụ kiểm tra trùng lặp |
| Gần trùng lặp | So sánh Jaccard trên tập hợp word 5-gram |

Đối với câu đủ dài, sử dụng ngưỡng Jaccard từ 0,80 để phát hiện những trường hợp cần kiểm tra.

Các câu ngắn được kiểm tra riêng vì so sánh 5-gram có thể không phù hợp.

Những câu trùng lặp hoặc gần trùng lặp được nhóm lại trước khi phân chia các tập dữ liệu.

Không để các câu thuộc cùng một nhóm trùng lặp xuất hiện ở Development Set và tập dữ liệu chính thức.

Không áp dụng quy tắc loại bỏ gần trùng lặp giữa hai bản dịch của cùng một cặp Challenge, vì sự tương đồng này là chủ đích của thiết kế thực nghiệm.

### 6.6.5. Lọc chất lượng câu nguồn

Loại bỏ các trường hợp:

- Câu bị cắt hoặc thiếu nội dung.
- Tiêu đề không tạo thành đơn vị dịch có nghĩa.
- Mã nguồn hoặc công thức đứng riêng.
- Danh sách từ hoặc cụm từ rời rạc.
- URL, nội dung điều hướng hoặc quảng cáo.
- Câu không thể hiểu do thiếu ngữ cảnh.
- Nội dung không xác định được quyền sử dụng.
- Câu vượt quá giới hạn độ dài đã xác định.

Các câu không đạt giới hạn đầu vào của mô hình được loại bỏ trước khi cố định dữ liệu, không cắt ngắn câu để phù hợp với mô hình.

Giới hạn token cụ thể được xác định sau khi nhóm chốt cấu hình tại phần 3.

### 6.6.6. Ghi nhận hiện tượng ngôn ngữ

Trước khi sinh bản dịch, nhóm ghi nhận những hiện tượng có thể quan sát trong câu nguồn, chẳng hạn:

- Phủ định.
- Số liệu.
- Từ đa nghĩa.
- Điều kiện.
- Đại từ nhân xưng.
- Quan hệ xã hội.
- Hàm ý.
- Thành ngữ.
- Cấu trúc câu phức.

Một câu có thể chứa nhiều hiện tượng.

Những thông tin này chỉ mô tả đặc điểm câu nguồn, không phải nhãn lỗi của bản dịch.

Ví dụ, một câu có chứa phủ định không có nghĩa là mô hình sẽ mắc lỗi phủ định.

Việc ghi nhận hiện tượng từ trước giúp nhóm lựa chọn dữ liệu đa dạng mà không cần dựa vào kết quả của mô hình hoặc metric.

## 6.7. Xây dựng và phân chia các tập dữ liệu

### 6.7.1. Phân chia theo văn bản gốc

Development Set, Natural Test Set và Challenge Test Set sử dụng các câu nguồn riêng biệt.

Không sử dụng cùng một bài viết, truyện hoặc đoạn hội thoại cho nhiều tập dữ liệu.

Các câu gần trùng lặp cũng cần được phân vào cùng một nhóm tài liệu trước khi lựa chọn.

Mục đích là hạn chế việc những mẫu đã được sử dụng để hoàn thiện bộ tiêu chí xuất hiện lại dưới hình thức tương tự trong tập đánh giá chính thức.

### 6.7.2. Lựa chọn Development Set

Chọn 10 câu nguồn trước khi lựa chọn tập dữ liệu tự nhiên chính thức.

Tập này cần bao phủ cả sáu lĩnh vực, ưu tiên những câu chứa hiện tượng ngôn ngữ đa dạng và những trường hợp có thể gây khó khăn khi áp dụng bộ tiêu chí.

Không yêu cầu phân phối đồng đều tuyệt đối vì quy mô tập chỉ gồm 10 câu.

Dữ liệu đánh giá thử không được lựa chọn dựa trên điểm của các metric tự động.

### 6.7.3. Lựa chọn Natural Test Set

Chọn 240 câu nguồn theo các điều kiện đã xác định tại phần 2.

Các điều kiện bắt buộc:

- Mỗi lĩnh vực có 40 câu.
- Tổng phân phối độ dài đạt số lượng đã xác định.
- Có 80 câu thuộc hội thoại và kể chuyện với ngữ cảnh phù hợp.
- Không trùng với Development Set.
- Không chứa những câu trùng lặp không cần thiết.

Mỗi lĩnh vực sử dụng ít nhất 20 tài liệu gốc riêng biệt. Mỗi tài liệu cung cấp tối đa hai câu nguồn cho Natural Test Set.

Quy định này nhằm hạn chế việc dữ liệu bị chi phối bởi văn phong, chủ đề hoặc từ vựng của một số ít tài liệu.

### 6.7.4. Phương pháp lấy mẫu

Sử dụng phương pháp lấy mẫu phân tầng có ràng buộc (Constrained Stratified Sampling).

Lấy mẫu phân tầng giúp duy trì số lượng câu theo từng lĩnh vực. Các ràng buộc bổ sung đảm bảo phân phối độ dài, ngữ cảnh và số câu tối đa từ mỗi tài liệu.

Quy trình:

1. Sắp xếp danh sách câu ứng viên theo mã định danh ổn định.
2. Xác định những câu đáp ứng điều kiện của từng nhóm.
3. Sử dụng random seed 42 để tạo thứ tự lựa chọn.
4. Lựa chọn câu theo các ràng buộc về lĩnh vực, độ dài và tài liệu gốc.
5. Kiểm tra toàn bộ phân phối sau khi lấy mẫu.
6. Bổ sung dữ liệu ứng viên nếu chưa thể đáp ứng đủ điều kiện.

Có thể sử dụng OR-Tools CP-SAT nếu việc lựa chọn đồng thời theo nhiều ràng buộc trở nên phức tạp.

Không lấy mẫu hoàn toàn ngẫu nhiên trên toàn bộ 600 câu ứng viên vì phương pháp này không đảm bảo phân phối đã xác định.

Không tự ý thay đổi số lượng câu giữa các lĩnh vực chỉ vì một lĩnh vực khó thu thập hơn.

Nếu không thể tìm đủ dữ liệu từ nguồn đã lựa chọn, ghi nhận vấn đề và thống nhất nguồn thay thế trước khi cố định tập dữ liệu.

## 6.8. Xây dựng và lưu trữ ngữ cảnh

### 6.8.1. Ngữ cảnh của tập dữ liệu tự nhiên

Đối với 80 câu thuộc hội thoại và kể chuyện, nhóm xây dựng một gói ngữ cảnh thống nhất phục vụ quá trình dịch và đánh giá.

Gói ngữ cảnh gồm:

| Thành phần | Nội dung |
|---|---|
| Context before | Tối đa hai câu hoặc lượt hội thoại trước câu nguồn |
| Context after | Tối đa hai câu hoặc lượt hội thoại sau câu nguồn |
| Speaker | Người nói nếu xác định được |
| Listener | Người nghe nếu xác định được |
| Social relationship | Quan hệ giữa các nhân vật nếu có căn cứ |
| Context evidence | Phần văn bản gốc hỗ trợ việc xác định ngữ cảnh |

Tổng độ dài ngữ cảnh tiếng Anh không vượt quá 160 từ, theo thiết lập tại phần 3.

### 6.8.2. Kiểm tra chất lượng ngữ cảnh

Ngữ cảnh được lựa chọn phải có giá trị thực sự đối với việc hiểu hoặc dịch câu nguồn.

Ví dụ:

Câu nguồn: I'll help you tomorrow.

Nếu đoạn truyện xác định người nói là một người con và người nghe là mẹ, thông tin này có thể ảnh hưởng đến cách lựa chọn đại từ nhân xưng trong tiếng Việt.

Nếu văn bản không xác định được quan hệ giữa hai nhân vật, không được tự bổ sung quan hệ để tạo ra một đáp án duy nhất.

Những mẫu phụ thuộc ngữ cảnh nhưng không có đủ thông tin trong phạm vi ngữ cảnh đã xác định cần được thay thế trước khi cố định dữ liệu.

Đối với 160 câu còn lại, nhóm vẫn lưu tài liệu gốc và vị trí của câu để kiểm chứng, nhưng không yêu cầu cung cấp ngữ cảnh bổ sung trong điều kiện thực nghiệm chính.

## 6.9. Xây dựng bản dịch tham chiếu

### 6.9.1. Vai trò của bản dịch tham chiếu

Bản dịch tham chiếu (Reference) là một bản dịch tiếng Việt hợp lệ do con người tạo ra và kiểm tra.

Reference được sử dụng làm đầu vào cho những metric yêu cầu bản dịch tham chiếu và hỗ trợ người đánh giá khi cần đối chiếu.

Reference không phải đáp án duy nhất của câu nguồn.

Một bản dịch khác reference về từ ngữ, cấu trúc hoặc cách diễn đạt vẫn có thể hoàn toàn đúng.

### 6.9.2. Quy trình xây dựng

Mỗi bản dịch tham chiếu được thực hiện theo ba bước.

**Bước 1 — Dịch độc lập**

Một thành viên dịch câu nguồn sang tiếng Việt mà không xem bản dịch của các mô hình hoặc điểm metric.

Đối với dữ liệu phụ thuộc ngữ cảnh, người dịch được cung cấp đầy đủ gói ngữ cảnh.

**Bước 2 — Kiểm tra bản dịch**

Một thành viên khác đối chiếu bản dịch tham chiếu với câu nguồn và ngữ cảnh.

Kiểm tra:

- Nội dung có được bảo toàn đầy đủ không.
- Số liệu và tên riêng có chính xác không.
- Cách diễn đạt có tự nhiên không.
- Xưng hô và sắc thái có phù hợp không.
- Có thông tin nào bị thêm hoặc bỏ không.
- Có lỗi chính tả hoặc ngữ pháp không.

**Bước 3 — Xử lý bất đồng**

Nếu hai thành viên không thống nhất về một cách dịch, thành viên thứ ba tham gia xem xét.

Bản dịch tham chiếu chỉ được sử dụng sau khi những vấn đề đã được giải quyết.

### 6.9.3. Nguyên tắc dịch tham chiếu

Bản dịch tham chiếu phải:

- Bảo toàn nội dung và mục đích giao tiếp.
- Sử dụng tiếng Việt hiện đại, tự nhiên.
- Không dịch từng từ một cách máy móc.
- Không tự diễn giải hoặc bổ sung thông tin.
- Tôn trọng những biến thể tiếng Việt hợp lệ.
- Phù hợp với ngữ cảnh khi ngữ cảnh có ảnh hưởng đến ý nghĩa.

Không sử dụng bản dịch từ các mô hình đang được nghiên cứu làm reference.

Không lựa chọn bản dịch mô hình tốt nhất rồi chỉnh sửa thành reference vì điều này có thể làm thiên lệch kết quả của các metric dựa trên bản dịch tham chiếu.

### 6.9.4. Quy mô bản dịch tham chiếu

| Tập dữ liệu | Số bản dịch tham chiếu |
|---|---:|
| Development Set | 10 |
| Natural Test Set | 240 |
| Challenge Test Set | N |
| **Tổng** | **250 + N** |

Reference của mỗi câu nguồn chỉ được tạo một lần.

Hai điều kiện dịch có và không có ngữ cảnh của cùng một câu nguồn sử dụng chung reference, được xây dựng dựa trên ý nghĩa của câu trong ngữ cảnh thực tế.

## 6.10. Sinh bản dịch tự nhiên

Sau khi hoàn thành và kiểm tra câu nguồn, ngữ cảnh và bản dịch tham chiếu, nhóm tiến hành sinh bản dịch theo phần 3.

| Tập dữ liệu | Số bản dịch |
|---|---:|
| Development Set | 30 |
| Natural Test Set – không ngữ cảnh | 720 |
| Natural Test Set – có ngữ cảnh | 80 |
| **Tổng** | **830** |

Tập Development Set được sinh và đánh giá trước để hoàn thiện bộ tiêu chí.

Đối với Natural Test Set, cấu hình sinh bản dịch được cố định trước khi chạy chính thức.

Không loại bỏ bản dịch vì chất lượng thấp, chứa lỗi hoặc giống với bản dịch của một mô hình khác.

Nếu mô hình không thể tạo bản dịch do lỗi kỹ thuật, ghi nhận trạng thái và nguyên nhân. Không âm thầm loại mẫu khỏi dữ liệu.

Toàn bộ đầu ra được lưu cùng mã câu nguồn, mô hình, điều kiện thực nghiệm và phiên bản cấu hình.

## 6.11. Xây dựng Challenge Test Set

### 6.11.1. Thời điểm xây dựng

Challenge Test Set được xây dựng sau khi:

- Bộ tiêu chí tiếng Việt đã được hoàn thiện.
- Các bản dịch tự nhiên đã được đánh giá.
- Nhóm đã khảo sát sự phân bố lỗi thực tế.

Việc xác định loại lỗi và số lượng mẫu tuân theo phương pháp tại phần 1.

Không sử dụng điểm số của các metric tự động để quyết định những lỗi nào được đưa vào Challenge.

### 6.11.2. Lựa chọn hiện tượng cần kiểm chứng

Ưu tiên những hiện tượng:

- Đặc trưng đối với tiếng Việt.
- Có ảnh hưởng đáng kể đến chất lượng bản dịch.
- Ít xuất hiện trong dữ liệu tự nhiên.
- Khó phân tích riêng do thường xuất hiện cùng những loại lỗi khác.
- Có thể tạo ra sự khác biệt được kiểm soát giữa các bản dịch.

Danh sách loại lỗi được lựa chọn và số lượng mẫu tương ứng cần được thống nhất trước khi xây dựng toàn bộ Challenge.

### 6.11.3. Lựa chọn câu nguồn

Câu nguồn được lấy từ văn bản thực tế hoặc tập ứng viên chưa sử dụng.

Không sử dụng lại câu nguồn thuộc Development Set hoặc Natural Test Set.

Câu nguồn phải có đủ thông tin để xác định bản dịch hợp lệ và có thể tạo biến thể phù hợp với hiện tượng cần kiểm chứng.

Nếu lỗi phụ thuộc vào ngữ cảnh, lưu thông tin ngữ cảnh theo nguyên tắc tại phần 6.8.

### 6.11.4. Xây dựng cặp đúng – sai

Mỗi cặp gồm một bản dịch đúng và một bản dịch chứa lỗi có chủ đích.

Ưu tiên thay đổi ít nhất có thể để cô lập hiện tượng cần kiểm chứng.

Ví dụ:

| Thành phần | Nội dung |
|---|---|
| Source | The company did not increase prices. |
| Reference | Công ty đã không nâng giá. |
| Bản dịch đúng | Công ty không tăng giá. |
| Bản dịch sai | Công ty tăng giá. |
| Hiện tượng | Sai ý phủ định |
| Kết quả kỳ vọng | Bản đúng được đánh giá cao hơn bản sai |

Không đồng thời thay đổi số liệu, thời gian, chủ thể hoặc các thành phần không liên quan nếu mục tiêu chỉ là kiểm tra phủ định.

### 6.11.5. Xây dựng cặp đúng – đúng

Mỗi cặp gồm hai bản dịch đều hợp lệ nhưng có cách diễn đạt khác nhau.

Ví dụ:

| Thành phần | Nội dung |
|---|---|
| Source | She returned home after work. |
| Reference | Cô ấy về nhà sau khi tan sở. |
| Bản dịch A | Cô ấy trở về nhà sau giờ làm việc. |
| Bản dịch B | Tan làm, cô ấy về nhà. |
| Hiện tượng | Đa dạng cách diễn đạt |
| Kết quả kỳ vọng | Cả hai bản dịch được công nhận là hợp lệ |

Không mặc định hai bản dịch đúng phải nhận điểm metric hoàn toàn bằng nhau.

Mục đích là kiểm tra liệu metric có phạt quá mức sự khác biệt hợp lệ hay không.

Bản dịch đúng không được mặc định sao chép nguyên văn reference, tránh tạo lợi thế cho metric dựa trên mức độ trùng khớp văn bản.

### 6.11.6. Xây dựng cặp lỗi nhẹ – lỗi nặng

Mỗi cặp gồm hai bản dịch đều có lỗi nhưng mức độ ảnh hưởng khác nhau.

Ưu tiên sử dụng cùng một loại lỗi để hạn chế ảnh hưởng của những khác biệt ngoài mức độ nghiêm trọng.

Ví dụ:

| Thành phần | Nội dung |
|---|---|
| Source | The event begins on Tuesday and admission is free. |
| Reference | Sự kiện bắt đầu vào thứ Ba và khách tham dự không mất phí. |
| Bản dịch A | Sự kiện bắt đầu vào thứ Ba và miễn phí. |
| Bản dịch B | Sự kiện bắt đầu vào thứ Năm và miễn phí. |

Trong ví dụ này, bản A vẫn có thể được xem là bản dịch hợp lệ. Vì vậy, đây chưa phải một cặp lỗi nhẹ – lỗi nặng đạt yêu cầu.

Nhóm cần kiểm tra cẩn thận để không nhầm sự khác biệt trong cách diễn đạt với lỗi nhẹ.

Một cặp lỗi nhẹ – lỗi nặng chỉ được chấp nhận khi cả hai bản thực sự có lỗi và có đủ căn cứ xác định sự khác biệt về mức độ ảnh hưởng theo bộ tiêu chí đã thống nhất.

Nếu sử dụng hai loại lỗi khác nhau, chỉ được diễn giải kết quả như khả năng phản ánh chất lượng tương đối giữa hai mức độ lỗi, không được khẳng định đã cô lập riêng tác động của mức độ nghiêm trọng.

### 6.11.7. Kiểm tra chéo

Một thành viên xây dựng cặp bản dịch. Hai thành viên còn lại kiểm tra chất lượng và kết quả kỳ vọng.

Các nội dung kiểm tra:

- Câu nguồn có đủ thông tin không.
- Loại lỗi được tạo có thực sự tồn tại không.
- Nhãn lỗi có phù hợp với bộ tiêu chí không.
- Có xuất hiện lỗi ngoài ý muốn không.
- Bản dịch có tự nhiên và giống những trường hợp có thể xuất hiện trong thực tế không.
- Quan hệ chất lượng giữa hai bản dịch có đủ căn cứ không.

Nếu chưa đạt yêu cầu, sửa hoặc thay thế mẫu trước khi cố định tập dữ liệu.

Sau khi cả nhóm thống nhất, không cần thực hiện thêm một vòng đánh giá độc lập toàn bộ Challenge.

### 6.11.8. Cố định dữ liệu thử thách

Mỗi cặp lưu các thông tin:

- Câu nguồn và reference.
- Hai bản dịch.
- Hiện tượng cần kiểm chứng.
- Loại lỗi.
- Mức độ nghiêm trọng nếu có.
- Nội dung đã được thay đổi.
- Kết quả kỳ vọng.
- Kết quả kiểm tra chéo.

Toàn bộ Challenge Test Set được cố định trước khi xem kết quả metric.

Không sửa hoặc thay thế cặp bản dịch chỉ vì metric cho kết quả khác với kỳ vọng của nhóm.

## 6.12. Xây dựng dữ liệu khảo sát

Dữ liệu khảo sát được lựa chọn từ Natural Test Set và Challenge Test Set theo phương pháp tại phần 5.

| Nguồn dữ liệu | Số câu nguồn | Số bản dịch |
|---|---:|---:|
| Đánh giá một bản dịch | 30 | 30 |
| Xếp hạng ba mô hình | 10 | 30 |
| So sánh có và không có ngữ cảnh | 10 | 20 |
| Challenge | 10 | 20 |
| **Tổng** | **60** | **100** |

Câu hỏi khảo sát không được tạo bằng cách thay đổi nội dung của các bản dịch đã có.

Các câu hỏi được chia thành sáu biểu mẫu cố định, mỗi biểu mẫu gồm 10 câu.

Mỗi câu hỏi và biểu mẫu lưu mã câu nguồn, mã bản dịch và thứ tự hiển thị để có thể đối chiếu kết quả với dữ liệu nghiên cứu.

Không hiển thị tên mô hình, điểm metric hoặc nhận định của nhóm nghiên cứu cho người tham gia.

Các câu hỏi Natural được lựa chọn trước khi xem kết quả đánh giá nội bộ. Việc hoàn thiện toàn bộ sáu biểu mẫu chỉ diễn ra sau khi Challenge Test Set đã sẵn sàng.

Dữ liệu khảo sát không làm tăng số lượng câu nguồn hoặc bản dịch của tập dữ liệu chính thức.

## 6.13. Lưu trữ và quản lý dữ liệu

Dữ liệu được lưu thành các nhóm riêng biệt thay vì gộp toàn bộ thành một tệp duy nhất.

| Nhóm dữ liệu | Nội dung |
|---|---|
| Văn bản gốc | Bài báo, chương sách, truyện và tài liệu chưa xử lý |
| Câu ứng viên | Những câu được trích xuất trước khi lấy mẫu |
| Câu nguồn chính thức | Câu nguồn đã lựa chọn và ngữ cảnh |
| Reference | Bản dịch tham chiếu và trạng thái kiểm tra |
| Hypothesis | Bản dịch của mô hình và các biến thể Challenge |
| Human Evaluation | Kết quả đánh giá độc lập và kết quả sau phân xử |
| Metric Scores | Kết quả đánh giá tự động |
| Survey | Biểu mẫu và phản hồi khảo sát |
| Metadata | Thông tin nguồn, phiên bản, giấy phép và cấu hình |

Có thể sử dụng JSONL làm định dạng lưu trữ chính và Parquet để phục vụ quá trình phân tích.

Các nhóm dữ liệu được liên kết thông qua mã định danh ổn định của câu nguồn và bản dịch.

Ví dụ, hai bản dịch có và không có ngữ cảnh của cùng một câu nguồn sử dụng chung mã câu nguồn nhưng có mã bản dịch khác nhau.

Lưu thông tin phiên bản và SHA-256 của những tập dữ liệu đã hoàn thiện để kiểm tra khả năng tái lập.

Không ghi đè dữ liệu nguyên bản khi thực hiện tiền xử lý, sửa bản dịch tham chiếu hoặc xử lý bất đồng.

## 6.14. Kiểm soát chất lượng trước thực nghiệm

Trước khi sử dụng dữ liệu, nhóm kiểm tra các điều kiện sau.

| Hạng mục | Điều kiện cần đáp ứng |
|---|---|
| Nguồn gốc | Có URL, thông tin tài liệu và giấy phép rõ ràng |
| Câu nguồn | Đúng ngôn ngữ, không bị cắt hoặc chứa nội dung kỹ thuật ngoài ý muốn |
| Phân phối | Đủ 240 câu tự nhiên và đúng phân phối đã xác định |
| Development Set | 10 câu nguồn riêng biệt, không trùng tập chính thức |
| Ngữ cảnh | 80 câu thực nghiệm có thông tin phù hợp và có căn cứ |
| Reference | Được tạo và kiểm tra độc lập bởi con người |
| Bản dịch tự nhiên | Có đủ bản ghi cho 800 bản dịch chính thức hoặc trạng thái lỗi kỹ thuật rõ ràng |
| Challenge | Đủ số cặp đã thống nhất và được kiểm tra chéo |
| Khảo sát | Sáu biểu mẫu đúng phân phối, không trùng câu nguồn giữa các biểu mẫu |
| Phiên bản | Có thông tin cấu hình, mã định danh và dữ liệu gốc để kiểm chứng |

Nếu dữ liệu chưa đạt yêu cầu, nhóm xử lý ở bước tương ứng trước khi chuyển sang bước tiếp theo.

Không xem việc có đủ số lượng mẫu là điều kiện duy nhất để dữ liệu đạt chất lượng.

## 6.15. Cố định dữ liệu và hạn chế thiên lệch

Việc cố định dữ liệu được thực hiện theo từng giai đoạn.

| Giai đoạn | Nội dung cần cố định |
|---|---|
| Trước đánh giá thử | Câu nguồn và reference của Development Set |
| Trước sinh bản dịch chính thức | 240 câu nguồn, reference, ngữ cảnh và cấu hình mô hình |
| Trước đánh giá nội bộ chính thức | Bộ tiêu chí tiếng Việt và hướng dẫn đánh giá |
| Trước chạy metric trên Challenge | Các cặp thử thách và kết quả kỳ vọng |
| Trước triển khai khảo sát | Sáu biểu mẫu và phương pháp tổng hợp phản hồi |

Việc cố định theo từng giai đoạn cho phép nhóm hoàn thiện những thành phần cần thiết mà không thay đổi dữ liệu đã sử dụng để đưa ra kết luận.

Những thay đổi sau khi cố định phải được ghi nhận rõ nguyên nhân, phiên bản và ảnh hưởng đến thực nghiệm.

Không lựa chọn, loại bỏ hoặc sửa dữ liệu chỉ nhằm cải thiện kết quả của một metric hoặc củng cố giả thuyết nghiên cứu.

Nếu phát hiện lỗi trong dữ liệu sau khi đã chạy thực nghiệm, nhóm ghi nhận riêng, báo cáo ảnh hưởng và thực hiện phân tích bổ sung nếu cần.

Không âm thầm thay thế dữ liệu hoặc ghi đè kết quả ban đầu.

# 7. Nguồn lực và tính khả thi

## 7.1. Mục đích

Phần này xác định khối lượng công việc, nguồn nhân lực và tài nguyên cần thiết để triển khai nghiên cứu.

Các ước tính được sử dụng để xem xét tính khả thi của thiết kế thực nghiệm, không nhằm xác định thời hạn thực hiện hoặc phân công công việc cho từng thành viên.

Những thông số chưa có kết quả đo thực tế được giữ dưới dạng giả định ban đầu và cập nhật sau quá trình đánh giá thử.

## 7.2. Khối lượng đánh giá nội bộ

Theo phương pháp đã xác định tại phần 4, cả ba thành viên đánh giá độc lập tập Development Set. Đối với Natural Test Set, mỗi bản dịch được hai thành viên đánh giá độc lập và thành viên thứ ba giải quyết bất đồng khi cần thiết.

Giả định thời gian trung bình cho mỗi lượt đánh giá là 4 phút.

| Tập dữ liệu | Số bản dịch | Người đánh giá mỗi bản | Tổng lượt đánh giá | Giờ công |
|---|---:|---:|---:|---:|
| Development Set | 30 | 3 | 90 | 6 |
| Natural Test Set | 800 | 2 | 1.600 | 106,7 |
| **Tổng** | **830** | | **1.690** | **112,7** |

Trung bình mỗi thành viên cần khoảng 37,6 giờ đánh giá độc lập nếu khối lượng công việc được phân bổ đều.

Không tính Challenge Test Set vào số lượt đánh giá độc lập trên vì các bản dịch thử thách được kiểm tra và thống nhất trong quá trình xây dựng.

Thời gian giải quyết bất đồng và hoàn thiện bộ tiêu chí được tính riêng.

### 7.2.1. Xác định thời gian đánh giá thực tế

Giả định 4 phút mỗi lượt chưa phải kết quả đo thực nghiệm.

Trong quá trình đánh giá thử, công cụ ghi nhận thời gian thực tế của từng lượt đánh giá để nhóm cập nhật ước tính nguồn lực.

| Thời gian trung bình mỗi lượt | Tổng giờ đánh giá | Trung bình mỗi thành viên |
|---|---:|---:|
| 2 phút | 56,3 | 18,8 |
| 3 phút | 84,5 | 28,2 |
| 4 phút | 112,7 | 37,6 |
| 5 phút | 140,8 | 46,9 |
| 6 phút | 169 | 56,3 |

Thời gian trung bình được sử dụng để ước tính tổng khối lượng công việc.

Trung vị và phân bố thời gian được sử dụng để xác định những trường hợp có độ khó cao hoặc cần nhiều thao tác gán nhãn hơn.

## 7.3. Khối lượng giải quyết bất đồng

Đối với Natural Test Set, thành viên thứ ba chỉ tham gia giải quyết những trường hợp có bất đồng giữa hai người đánh giá ban đầu.

Khối lượng công việc phụ thuộc vào hai yếu tố:

- D: tỷ lệ bản dịch có bất đồng cần phân xử, biểu diễn từ 0 đến 1.
- T: tổng số phút công trung bình cần thiết để giải quyết một trường hợp.

Tổng giờ công phân xử được tính bằng:

H_adjudication = 800 × D × T / 60

Giả sử mỗi trường hợp cần trung bình 4 phút:

| Tỷ lệ bản dịch cần phân xử | Số bản dịch | Giờ công bổ sung |
|---|---:|---:|
| 10% | 80 | 5,3 |
| 20% | 160 | 10,7 |
| 30% | 240 | 16 |
| 40% | 320 | 21,3 |
| 50% | 400 | 26,7 |

Tỷ lệ bất đồng và thời gian phân xử được ước tính lại dựa trên kết quả đánh giá thử.

Do tập đánh giá thử có quy mô nhỏ, các giá trị thu được chỉ phục vụ dự báo nguồn lực ban đầu, không đảm bảo phản ánh chính xác toàn bộ dữ liệu chính thức.

## 7.4. Khối lượng xây dựng bản dịch tham chiếu

Mỗi câu nguồn riêng biệt cần một bản dịch tham chiếu do con người thực hiện và kiểm tra.

Gọi N là số cặp dữ liệu thử thách được xác định sau khi hoàn thiện bộ tiêu chí tiếng Việt.

| Tập dữ liệu | Số bản dịch tham chiếu |
|---|---:|
| Development Set | 10 |
| Natural Test Set | 240 |
| Challenge Test Set | N |
| **Tổng** | **250 + N** |

Hai điều kiện dịch có và không có ngữ cảnh sử dụng chung bản dịch tham chiếu của cùng một câu nguồn.

Giả định thời gian thực hiện:

| Công việc | Thời gian trung bình |
|---|---:|
| Tạo bản dịch tham chiếu | 5 phút |
| Kiểm tra bản dịch tham chiếu | 3 phút |
| **Tổng** | **8 phút** |

Đối với 250 câu nguồn đã xác định, tổng giờ công dự kiến là:

250 × 8 / 60 = 33,3 giờ.

Tổng giờ công xây dựng và kiểm tra reference cho toàn bộ nghiên cứu:

H_reference = 8(250 + N) / 60

Thời gian này chưa bao gồm những trường hợp cần thảo luận hoặc sửa đổi nhiều lần.

## 7.5. Khối lượng xây dựng dữ liệu thử thách

Việc xây dựng một cặp Challenge bao gồm:

- Lựa chọn câu nguồn phù hợp.
- Xây dựng hai bản dịch có sự khác biệt được kiểm soát.
- Xác định loại lỗi và mức độ nghiêm trọng nếu có.
- Thống nhất kết quả kỳ vọng.
- Kiểm tra chéo giữa các thành viên.
- Sửa đổi hoặc thay thế những mẫu chưa đạt yêu cầu.

Thời gian xây dựng bản dịch tham chiếu được tính riêng tại phần 7.4.

Gọi Tc là tổng số phút công của các thành viên cần thiết để xây dựng và kiểm tra một cặp thử thách.

Tổng giờ công xây dựng Challenge:

H_challenge = N × Tc / 60

| Số cặp Challenge | 10 phút/cặp | 20 phút/cặp | 30 phút/cặp |
|---:|---:|---:|---:|
| 40 | 6,7 giờ | 13,3 giờ | 20 giờ |
| 80 | 13,3 giờ | 26,7 giờ | 40 giờ |
| 160 | 26,7 giờ | 53,3 giờ | 80 giờ |
| 240 | 40 giờ | 80 giờ | 120 giờ |

Những quy mô trên chỉ nhằm minh họa ảnh hưởng của số lượng mẫu đối với nguồn lực, không phải số mẫu đã được lựa chọn.

Sau khi hoàn thiện bộ tiêu chí tiếng Việt, nhóm xây dựng thử một số cặp đại diện để xác định thời gian thực tế cần thiết.

Quy mô Challenge cuối cùng được quyết định dựa trên số loại lỗi cần kiểm chứng, mục tiêu phân tích thống kê và nguồn lực thực tế.

## 7.6. Nguồn lực đánh giá bên ngoài

### 7.6.1. Quy mô dữ liệu có thể đánh giá

Toàn bộ dữ liệu chính thức có thể được đưa lên công cụ đánh giá trực tuyến.

Mỗi bản dịch được tối đa ba người tham gia bên ngoài đánh giá độc lập.

| Tập dữ liệu | Số bản dịch | Lượt đánh giá tối đa |
|---|---:|---:|
| Natural Test Set | 800 | 2.400 |
| Challenge Test Set | 2N | 6N |
| **Tổng** | **800 + 2N** | **2.400 + 6N** |

Không đặt ra yêu cầu phải hoàn thành toàn bộ số lượt đánh giá trên.

Đây là giới hạn tối đa mà hệ thống có thể tiếp nhận theo thiết kế hiện tại.

Số lượng dữ liệu thực tế phụ thuộc vào khả năng huy động người tham gia và số lượt đánh giá mà mỗi người tự nguyện đóng góp.

### 7.6.2. Ước tính số lượt đánh giá

Người tham gia không bị giới hạn số lượng bản dịch muốn đánh giá.

Mức trung bình 8–10 bản dịch mỗi người được sử dụng để dự trù nguồn lực.

| Số người tham gia | Trung bình 8 mẫu/người | Trung bình 10 mẫu/người |
|---:|---:|---:|
| 20 | 160 | 200 |
| 30 | 240 | 300 |
| 60 | 480 | 600 |
| 100 | 800 | 1.000 |
| 120 | 960 | 1.200 |
| 200 | 1.600 | 2.000 |
| 240 | 1.920 | 2.400 |
| 300 | 2.400 | 3.000 |

Bảng trên thể hiện năng lực đóng góp dự kiến nếu còn đủ mẫu khả dụng và mọi lượt đánh giá đều hợp lệ.

Nếu chỉ mở Natural Test Set, hệ thống không tiếp nhận quá 2.400 lượt đánh giá chính thức.

### 7.6.3. Mức độ hoàn thành dữ liệu tự nhiên

Natural Test Set có tối đa 2.400 lượt đánh giá bên ngoài.

| Số người tham gia | Lượt đánh giá dự kiến | Tỷ lệ lượt đánh giá tối đa |
|---:|---:|---:|
| 30 | 240–300 | 10–12,5% |
| 60 | 480–600 | 20–25% |
| 100 | 800–1.000 | 33,3–41,7% |
| 120 | 960–1.200 | 40–50% |
| 200 | 1.600–2.000 | 66,7–83,3% |

Các tỷ lệ trên giả định toàn bộ lượt đánh giá được thực hiện trên Natural Test Set.

Tỷ lệ hoàn thành được tính bằng số lượt đánh giá đã thu thập chia cho số lượt đánh giá tối đa.

Không đồng nhất tỷ lệ này với tỷ lệ bản dịch đã được đánh giá hoặc tỷ lệ bản dịch đã đạt đủ ba lượt.

Ví dụ, nếu thu được 600 lượt đánh giá:

- Có thể có 200 bản dịch, mỗi bản nhận đủ ba lượt.
- Có thể có 600 bản dịch, mỗi bản nhận một lượt.
- Hoặc có một phân phối kết hợp giữa các trường hợp nhận một, hai và ba lượt.

Cả ba trường hợp đều có cùng tổng số lượt đánh giá nhưng cung cấp những dạng bằng chứng khác nhau.

Vì vậy, nhóm cần báo cáo đồng thời:

| Chỉ số | Ý nghĩa |
|---|---|
| Tổng lượt đánh giá | Tổng lượng đóng góp của người tham gia |
| Số bản dịch có ít nhất một lượt | Độ bao phủ dữ liệu |
| Số bản dịch có hai lượt | Phạm vi có thể đối chiếu hai người đánh giá bên ngoài |
| Số bản dịch có đủ ba lượt | Số mẫu hoàn thành theo thiết kế |

### 7.6.4. Số người cần thiết để hoàn thành toàn bộ dữ liệu

Gọi:

- N: số cặp Challenge.
- A: số lượt đánh giá hợp lệ trung bình mỗi người đóng góp.

Số người cần huy động để đạt đủ ba lượt trên toàn bộ dữ liệu được ước tính bằng:

P = (2.400 + 6N) / A

Kết quả được làm tròn lên.

Nếu chỉ xét Natural Test Set:

| Số mẫu trung bình mỗi người | Số người cần thiết |
|---:|---:|
| 5 | 480 |
| 8 | 300 |
| 10 | 240 |
| 15 | 160 |
| 20 | 120 |

Các con số này là ước tính trong điều kiện lý tưởng, khi tất cả lượt đánh giá đều hợp lệ và phân phối đủ trên toàn bộ dữ liệu.

Do người tham gia được tự lựa chọn mẫu, số người thực tế cần huy động có thể cao hơn.

Việc đạt đủ ba lượt trên toàn bộ dữ liệu không phải điều kiện bắt buộc để hoàn thành nghiên cứu.

### 7.6.5. Thời gian đóng góp của người tham gia

Đánh giá bên ngoài yêu cầu trực tiếp phát hiện lỗi, lựa chọn vùng văn bản và phân loại lỗi theo cấu trúc phân cấp.

Do đó, thời gian thực hiện có thể khác với đánh giá nội bộ vì người tham gia chưa quen với bộ tiêu chí.

Giả định thời gian trung bình ban đầu là 4 phút mỗi lượt.

| Số lượt đánh giá | Tổng thời gian đóng góp |
|---:|---:|
| 100 | 6,7 giờ |
| 300 | 20 giờ |
| 480 | 32 giờ |
| 600 | 40 giờ |
| 1.000 | 66,7 giờ |
| 2.400 | 160 giờ |

Với mức trung bình 8–10 mẫu, mỗi người cần khoảng 32–40 phút.

Người tham gia không bắt buộc thực hiện toàn bộ số mẫu trong một phiên. Kết quả được lưu sau mỗi lượt đánh giá và có thể tiếp tục vào thời điểm khác.

Nếu hoàn thành toàn bộ Natural Test Set và Challenge Test Set, tổng thời gian đóng góp dự kiến là:

H_external = (2.400 + 6N) × 4 / 60

Tương đương:

H_external = 160 + 0,4N giờ.

Đây là tổng thời gian đóng góp của cộng đồng người tham gia, không phải giờ công của nhóm nghiên cứu.

Thời gian thực tế được xác định lại sau khi thử nghiệm công cụ đánh giá bên ngoài.

## 7.7. Nguồn lực phát triển công cụ đánh giá

### 7.7.1. Sử dụng chung công cụ

Nhóm phát triển một công cụ gán nhãn lỗi trực tuyến dùng chung cho đánh giá nội bộ và đánh giá bên ngoài.

Việc sử dụng chung công cụ giúp đảm bảo hai nhóm áp dụng cùng một hệ thống tiêu chí, cùng cấu trúc dữ liệu và cùng phương thức ghi nhận lỗi.

Công cụ có hai chế độ:

| Thành phần | Đánh giá nội bộ | Đánh giá bên ngoài |
|---|---|---|
| Hệ thống tiêu chí | LQM-VI | LQM-VI |
| Phân loại lỗi | Phân cấp | Phân cấp |
| Xác định vị trí lỗi | Có | Có |
| Mức độ nghiêm trọng | Có | Có |
| Lựa chọn mô hình | Ẩn tên mô hình | Cho phép tự lựa chọn |
| Lựa chọn mẫu | Theo phân phối nội bộ | Cho phép tự lựa chọn |
| Số lượt đánh giá | Hai người và phân xử nếu cần trên tập tự nhiên | Tối đa ba người trên mỗi bản dịch |
| Lưu kết quả | Sau mỗi lượt đánh giá | Sau mỗi lượt đánh giá |

Development Set vẫn được cả ba thành viên nội bộ đánh giá theo quy trình đã xác định.

Hai chế độ sử dụng bộ đếm và kết quả đánh giá riêng biệt.

### 7.7.2. Các chức năng cần thiết

| Nhóm chức năng | Nội dung |
|---|---|
| Quản lý dữ liệu | Quản lý câu nguồn, reference, ngữ cảnh và bản dịch |
| Lựa chọn dữ liệu | Chọn mô hình, chọn sample, chuyển mẫu và bỏ qua mẫu |
| Gán nhãn vị trí | Đánh dấu vùng văn bản trong câu nguồn hoặc bản dịch |
| Phân loại lỗi | Category → Error Type → Subcategory |
| Mức độ nghiêm trọng | Minor, Major và Critical |
| Quản lý nhãn | Thêm, sửa và xóa nhiều lỗi |
| Hướng dẫn | Hiển thị định nghĩa và ví dụ của tiêu chí |
| Lưu kết quả | Ghi nhận đầy đủ dữ liệu sau mỗi lần Save |
| Quản lý người đánh giá | Nhận diện người tham gia và hạn chế đánh giá trùng lặp |
| Quản lý lượt đánh giá | Tự động cập nhật số lượt của từng bản dịch |
| Lọc mẫu khả dụng | Ẩn bản dịch đã đủ ba lượt hoặc đã được người hiện tại đánh giá |
| Theo dõi tiến độ | Thống kê mức độ bao phủ dữ liệu |
| Xuất kết quả | Phục vụ phân tích và đối chiếu |

Các chức năng lựa chọn nhãn phải sử dụng trực tiếp cấu trúc phân cấp của bộ tiêu chí đã thống nhất, không xây dựng hệ thống nhãn riêng trong mã giao diện.

### 7.7.3. Quản lý dữ liệu và tính nhất quán

Công cụ cần đảm bảo:

- Kết quả được lưu vào hệ thống sau mỗi lượt đánh giá.
- Không mất kết quả đã lưu khi người tham gia thoát khỏi công cụ.
- Không tính nhiều lượt đánh giá của cùng một người trên cùng bản dịch.
- Không vượt quá ba lượt đánh giá bên ngoài hợp lệ trên mỗi bản dịch.
- Không tiết lộ nhãn lỗi hoặc kết quả của những người đánh giá trước.
- Lưu phiên bản bộ tiêu chí tương ứng với từng kết quả.
- Phân biệt dữ liệu nội bộ, dữ liệu bên ngoài và dữ liệu thử nghiệm.

Hệ thống lưu trữ cần hỗ trợ xử lý nhiều người tham gia đồng thời.

### 7.7.4. Phạm vi phát triển

Công cụ chỉ cần tập trung vào những chức năng phục vụ việc gán nhãn và thu thập dữ liệu nghiên cứu.

Không cần phát triển một nền tảng khảo sát tổng quát, hệ thống sinh câu hỏi tự động hoặc nhiều loại biểu mẫu khác nhau.

Việc sử dụng một phương thức đánh giá thống nhất giúp giảm số lượng giao diện cần xây dựng và đơn giản hóa việc xử lý kết quả.

Thời gian phát triển công cụ chưa được xác định vì phụ thuộc vào khả năng tái sử dụng công cụ LQM hiện có, công nghệ triển khai và cấu trúc bộ tiêu chí cuối cùng.

## 7.8. Tài nguyên tính toán và lưu trữ

### 7.8.1. Tài nguyên chạy mô hình

Nghiên cứu sử dụng các mô hình dịch và mô hình đánh giá đã được huấn luyện.

Không yêu cầu huấn luyện hoặc fine-tuning mô hình mới.

Tài nguyên tính toán phụ thuộc vào checkpoint và cấu hình sinh văn bản được xác định tại phần 3.

Ưu tiên:

- Chạy các mô hình tuần tự.
- Lưu kết quả theo từng lô.
- Hỗ trợ tiếp tục từ vị trí đã hoàn thành nếu phiên chạy bị gián đoạn.
- Lưu thông tin checkpoint, thư viện và cấu hình thực nghiệm.

Có thể sử dụng Kaggle Notebook hoặc môi trường GPU khác phù hợp.

Không xác định cứng loại GPU, dung lượng VRAM hoặc phương pháp lượng tử hóa tại thời điểm hiện tại.

### 7.8.2. Tài nguyên vận hành công cụ

Công cụ đánh giá trực tuyến không cần thực hiện inference mô hình trong quá trình người tham gia đánh giá.

Các bản dịch được sinh trước và lưu trong hệ thống.

Tài nguyên vận hành chủ yếu gồm:

- Môi trường chạy ứng dụng trực tuyến.
- Hệ thống lưu trữ dữ liệu và kết quả gán nhãn.
- Cơ chế xử lý các yêu cầu lưu đồng thời.
- Sao lưu và xuất dữ liệu.

Do dữ liệu chủ yếu là văn bản, nhãn lỗi và metadata, yêu cầu lưu trữ dự kiến tương đối thấp.

Công cụ không cần GPU riêng để phục vụ hoạt động đánh giá trực tuyến.

Chi phí vận hành thực tế được xác định sau khi lựa chọn nền tảng triển khai và kiểm tra khả năng phục vụ nhiều người tham gia đồng thời.

## 7.9. Tổng hợp nguồn lực của nhóm nghiên cứu

### 7.9.1. Nguồn lực trực tiếp đã có thể ước tính

| Công việc | Giờ công dự kiến |
|---|---:|
| Đánh giá thử | 6 |
| Đánh giá dữ liệu tự nhiên | 106,7 |
| Tạo và kiểm tra 250 bản dịch tham chiếu | 33,3 |
| **Tổng** | **146** |

Trung bình tương đương khoảng 48,7 giờ công mỗi thành viên nếu khối lượng được phân bổ đều.

### 7.9.2. Nguồn lực phụ thuộc vào kết quả thực nghiệm

| Công việc | Cơ sở xác định |
|---|---|
| Hoàn thiện bộ tiêu chí | Kết quả đánh giá thử |
| Thu thập và tiền xử lý dữ liệu | Khả năng tìm được dữ liệu đạt yêu cầu |
| Giải quyết bất đồng | Tỷ lệ bất đồng và thời gian phân xử |
| Tạo reference cho Challenge | Số câu nguồn thử thách |
| Xây dựng Challenge | Số cặp và thời gian xây dựng mỗi cặp |
| Phát triển công cụ đánh giá | Công nghệ và khả năng tái sử dụng công cụ hiện có |
| Quản lý đánh giá bên ngoài | Số người tham gia và lượng dữ liệu thu thập |
| Chạy mô hình | Cấu hình và tài nguyên tính toán |
| Phân tích kết quả | Phạm vi và độ chi tiết của kết luận |

Tổng giờ công của các công việc đã có giả định định lượng được tính bằng:

H_total = 146 + H_adjudication + N(8 + Tc)/60

Trong đó:

- 146: giờ công đánh giá độc lập và xây dựng reference cho 250 câu nguồn đã xác định.
- H_adjudication: giờ công giải quyết bất đồng.
- N: số cặp dữ liệu thử thách.
- Tc: số phút công xây dựng và kiểm tra một cặp thử thách.
- 8: số phút công xây dựng và kiểm tra reference cho mỗi câu nguồn thử thách.

Công thức trên chưa bao gồm phát triển công cụ, nghiên cứu bộ tiêu chí, thu thập dữ liệu, quản lý người tham gia và phân tích kết quả.

Do đó, 146 giờ không được xem là tổng thời gian cần thiết để hoàn thành nghiên cứu.

### 7.9.3. Phân biệt nguồn lực nội bộ và bên ngoài

| Nguồn lực nội bộ | Nguồn lực bên ngoài |
|---|---|
| Xây dựng bộ tiêu chí | Áp dụng bộ tiêu chí |
| Xây dựng và kiểm tra dữ liệu | Đóng góp các lượt đánh giá độc lập |
| Đánh giá dữ liệu chính thức | Đánh giá tự nguyện |
| Giải quyết bất đồng nội bộ | Cung cấp thêm nhận định về lỗi |
| Phát triển và quản lý công cụ | Sử dụng công cụ |
| Phân tích kết quả | Không bắt buộc tham gia phân tích |

Thời gian đóng góp của người tham gia bên ngoài không được cộng vào giờ công của ba thành viên.

Các lượt đánh giá bên ngoài cũng không được sử dụng để giảm số lượt đánh giá nội bộ đã thống nhất.

## 7.10. Rủi ro và phương án đảm bảo tính khả thi

| Rủi ro | Phương án xử lý |
|---|---|
| Bộ tiêu chí quá phức tạp | Hoàn thiện định nghĩa và phạm vi trong giai đoạn đánh giá thử |
| Người tham gia chưa quen với LQM-VI | Tích hợp hướng dẫn và ví dụ trực tiếp trong công cụ |
| Thời gian đánh giá quá lớn | Đơn giản hóa thao tác gán nhãn và cho phép đánh giá từng mẫu |
| Người tham gia bỏ dở | Lưu kết quả sau mỗi lượt đánh giá hoàn chỉnh |
| Phân phối mẫu mất cân bằng | Cung cấp chức năng lọc và đề xuất những mẫu còn thiếu lượt |
| Thiên lệch khi tự chọn mô hình | Ghi nhận và phân tích riêng phân phối thực tế |
| Phản hồi trùng lặp | Sử dụng mã người đánh giá và kiểm tra trước khi lưu |
| Vượt giới hạn ba lượt | Kiểm tra và cập nhật bộ đếm đồng thời với quá trình lưu kết quả |
| Không đủ người tham gia | Sử dụng dữ liệu thực tế và giới hạn phạm vi kết luận |
| Độ đồng thuận thấp | Phân tích theo từng cấp độ của hệ thống phân loại |
| Challenge vượt quá nguồn lực | Thu hẹp phạm vi loại lỗi cần kiểm chứng |
| Công cụ đánh giá quá phức tạp | Ưu tiên các chức năng gán nhãn và lưu kết quả cốt lõi |
| Thiếu tài nguyên GPU | Chạy tuần tự và lưu kết quả theo từng lô |

Trong trường hợp nguồn lực hạn chế, nghiên cứu ưu tiên đảm bảo chất lượng dữ liệu, độ rõ ràng của bộ tiêu chí, đánh giá nội bộ và khả năng tái lập thực nghiệm.

Đánh giá bên ngoài được tổ chức theo mô hình đóng góp tự nguyện, có khả năng mở rộng theo số lượng người tham gia.

Nghiên cứu vẫn có thể hoàn thành dựa trên dữ liệu đánh giá nội bộ nếu số lượt đánh giá bên ngoài thấp hơn dự kiến.

Mọi thay đổi về phạm vi và phương pháp cần được ghi nhận rõ ràng, không điều chỉnh thiết kế chỉ để đạt được kết luận mong muốn.