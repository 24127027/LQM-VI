# LQM-VI — Automated source dataset pipeline

Pipeline độc lập, không cần dữ liệu cũ hoặc duyệt mẫu thủ công. Mục tiêu: chọn câu nguồn tiếng Anh cho nghiên cứu đánh giá metric dịch Anh–Việt; không chạy dịch, không tạo nhãn lỗi LQM, không tạo reference tiếng Việt.

## 1. Nguồn và quy mô

| Nguồn | Domain | Natural | Development | Reserve |
|---|---|---:|---:|---:|
| Wikibooks (các trang hướng dẫn) | instructions | 80 | 5 | 20 |
| DialogSum (test + dev) | dialogue | 80 | 5 | 20 |
| **Tổng** | | **160** | **10** | **40** |

Wikibooks được thu thập mới qua MediaWiki API, lưu phiên bản trang và liên kết lịch sử để ghi công. DialogSum sử dụng dữ liệu chính thức tại commit `848cc8c05e0a04def79326539de827f1b28786a0` (test và dev; không dùng train mặc định). Với test chỉ lấy summary1 theo quy tắc cố định.

Context là **bản tóm tắt tiếng Anh bằng lời văn của người quan sát do con người viết**, giữ nguyên nội dung có sẵn. Đây là context hồi cứu, không phải context chỉ xảy ra trước lời thoại. LLM chỉ chấp nhận hoặc loại bỏ dữ liệu, không viết thêm, tóm tắt lại hay chỉnh sửa.

Giấy phép: Wikibooks có metadata giấy phép mặc định của site và trang lưu trữ theo revision; DialogSum công bố CC BY-NC-SA 4.0, bản quyền các hội thoại thuộc những người tạo ra chúng. Điều kiện nội dung của bên thứ ba chưa được xác minh riêng bằng pipeline; mọi dữ liệu được tải/lưu cục bộ, không tự động commit các văn bản hoặc phát hành công khai. Xem [DialogSum](https://github.com/cylnlp/dialogsum) và [Wikibooks](https://en.wikibooks.org/).

## 2. Chạy

Python 3.10–3.12 và kết nối Internet. Cài thêm spaCy English model và các thư viện:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Chọn một LLM kiểm tra độc lập với các model dịch/metric được nghiên cứu. Dùng endpoint tương thích OpenAI Chat Completions (có thể chạy local); API key chỉ cần thiết nếu endpoint yêu cầu.

```bash
export LLM_BASE_URL="https://YOUR-ENDPOINT/v1"
export LLM_MODEL="YOUR-JUDGE-MODEL"
export LLM_API_KEY="YOUR-KEY"
export WIKIBOOKS_USER_AGENT="LQM-VI-research/1.0 (contact: YOUR_EMAIL)"

python -m pipeline run --root data/run01
```

Windows PowerShell sử dụng `$env:LLM_BASE_URL = "..." ` và tương tự cho các biến còn lại. `.env.example` là mẫu cấu hình, không tự nạp vào môi trường. Không commit key. Có thể đặt `LLM_JSON_MODE=1` nếu API hỗ trợ response_format json_object; mặc định không gửi tham số này.

Chạy từng stage nếu muốn tải trước, tránh mất tiến độ:

```bash
python -m pipeline collect --root data/run01
python -m pipeline prepare --root data/run01
python -m pipeline build --root data/run01
python -m pipeline verify --root data/run01
```

Không cần thao tác chọn sample. `build` sử dụng LLM; cấu hình giới hạn 900 lần gọi logic (có thể có retry mạng), có thể thay đổi bằng `--max-judge-calls`. **Lệnh run/build có thể phát sinh chi phí API** tùy endpoint bạn chọn; dữ liệu nguồn được gửi đến endpoint đã cấu hình. Các quyết định hợp lệ được cache theo model, prompt, endpoint và nội dung. Nếu gián đoạn, chạy lại build trên cùng root để dùng cache; thông tin cấu hình khác phải khớp stage prepare. Nếu cần mở rộng danh sách nguồn, chỉnh config và sử dụng root mới.

## 3. Phương pháp tự động

1. Tải bản gốc, lưu ID, link, revision, metadata giấy phép và nội dung gốc. Tách câu từ các block văn bản Wikibooks bằng spaCy; tách lượt thoại theo speaker tag DialogSum. Giữ lượt thoại hoàn chỉnh, không cắt mất nội dung.
2. Lọc tiếng Anh bằng langdetect trên tài liệu, và câu dài; bỏ URL/email/markup, ngoài 1–80 từ, trùng tài liệu/câu và context ngoài 3–160 từ. Từ ngắn có nguy cơ nhận dạng sai được giữ cho LLM đánh giá.
3. Tính đặc trưng: số từ (regex Unicode, không phải token của model), tần suất từ theo wordfreq tiếng Anh (Zipf của lemma nội dung, tránh PROPN/tên riêng/số; fallback từ alphabet khi cần), percentile 20, median và tỷ lệ hiếm; dependency depth, mệnh đề phụ, loại câu, thực thể, số và hiện tượng ngữ pháp. Lỗi nhận dạng ở POS/NER/syntax là sai số ước lượng.
4. Lấy mẫu phân tầng bằng seed cố định 42, chủ yếu dựa vào hai trục sau, **dùng cùng ngưỡng cho hai domain**:

   | Độ dài | Phổ biến | Trung bình | Ít phổ biến |
   |---|---:|---:|---:|
   | 1–10 từ | 7 | 10 | 7 |
   | 11–25 từ | 10 | 12 | 10 |
   | 26–80 từ | 7 | 10 | 7 |

   Nhóm phổ biến xác định bằng Zipf p20 >4.5, trung bình >3.5 và <=4.5, hiếm <=3.5. Các ngưỡng và quota là tham số thiết kế, không phải phân bố quan sát hoặc thước đo độ khó. Ghi thêm band 1–5/6–15/16–30/31–50/51–80 từ trong báo cáo. Ưu tiên các topic, loại câu và cú pháp ít xuất hiện trong tập đã chọn; không ép cân bằng mọi đặc trưng. Nếu ô thiếu, tự chuyển sang ô gần nhất còn mẫu theo khoảng cách Manhattan; lưu từng lần điều chỉnh. Không nới điều kiện hợp lệ hoặc giả mạo mẫu để đạt số lượng.
5. LLM kiểm tra dần ứng viên thay vì toàn bộ corpus. LLM đánh giá source tự nhiên, phù hợp domain, context độc lập, nhất quán, đủ thông tin, có liên quan và không trực tiếp chép/paraphrase target; gắn nhãn văn phong, quan hệ, hiện tượng ngôn ngữ, phụ thuộc context. Kiểm tra evidence từ context bằng trích đoạn nguyên văn. Context ít ảnh hưởng vẫn có thể được nhận làm đối chứng nếu liên quan. Mẫu bị reject/uncertain bị loại; không phân xử thủ công. Không truyền bản dịch, reference hoặc metric cho LLM.
6. Một sample tối đa trên một tài liệu trong toàn bộ các split. Chặn trùng target và gần trùng bằng normalized word trigrams (Jaccard >=0.8, chỉ dùng cho câu >=5 từ). Kiểm tra lại số lượng, điều kiện context, tính duy nhất. Development và reserve không trùng Natural. Bảo đảm nhóm theo document ID; không tuyên bố loại bỏ hoàn toàn trùng ngữ nghĩa.
7. Nếu bất kỳ split nào không đủ mẫu hợp lệ, lưu báo cáo thiếu hụt và dừng, không xuất tập chính thức. Lỗi API/JSON cũng không được coi là pass. Sau khi đủ, đóng băng bộ dữ liệu và hash SHA-256; không ghi đè lần chạy đã cố định.

## 4. Kết quả

```
data/run01/
  raw/documents.jsonl              # ảnh chụp văn bản nguồn
  cache/                         # download/API cache
  intermediate/candidates.jsonl  # nhiều ứng viên, không phải benchmark
  intermediate/prepare.json      # thống kê lọc và phân bố trước lựa chọn
  intermediate/judge_decisions.jsonl
  report.json                    # số mẫu, phân bố thực tế, điều chỉnh quota,
                                 # thiếu hụt, lý do loại, chi phí tính theo lượt gọi
  final/
    natural.jsonl                # 160 nguồn
    development.jsonl            # 10 nguồn
    reserve.jsonl                 # 40 nguồn
    manifest.json                 # config, model judge, version, SHA-256
```

Mỗi sample có `sample_id`, `domain`, `split`, `source_en`, `context_en`, `context_type`, `speaker`, `unit_id`, `document_id`, `provenance`, `features`, `judge`, `reference_vi` (null). Cơ sở dữ liệu survey/notebook dịch sau này nên liên kết qua sample_id. 160 nguồn natural cho 480 bản dịch S0 (3 model) và thêm 80 bản dịch S1 (Qwen trên Dialogue), tổng 560 bản dịch. Người đánh giá ngoài vẫn là chuẩn thực nghiệm, mỗi bản dịch 3 người; pipeline không thay thế bước này. Nếu sử dụng metric cần reference, sẽ cần reference độc lập hoặc một corpus song ngữ tham chiếu hợp lệ; không dùng bản dịch LLM dưới tên reference của con người.

Mọi báo cáo phản ánh quy mô thực tế, không yêu cầu người dùng sửa nhãn hoặc chọn câu. Không tuyên bố đảm bảo chất lượng tuyệt đối: bộ lọc LLM có thể sai, tóm tắt hồi cứu có thể tiết lộ thông tin và nguồn công khai có thể trùng dữ liệu huấn luyện chưa biết. Nội dung đánh giá và phân phối chịu ảnh hưởng của nguồn và quy tắc chọn. Không đánh đồng 80 Dialogue này với toàn bộ tiếng Việt hoặc hội thoại thực tế.

## 5. Kiểm thử

```bash
python -m unittest discover -s tests -v
python -m pipeline --help
```

Fixture tổng hợp chỉ dùng cho unit tests, không có đường chạy fake judge trong CLI xây benchmark. Khi chưa chạy endpoint thật và tải dữ liệu thành công, không có số liệu hay dataset đã được xác nhận.
