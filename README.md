# LQM-VI

Pipeline tự động xây dựng tập câu nguồn tiếng Anh để nghiên cứu đánh giá metric dịch máy Anh–Việt. CPU local thu thập và mô tả dữ liệu, Kaggle GPU kiểm tra chất lượng bằng GPT-OSS-120B, rồi CPU local lấy mẫu và cố định phiên bản.

| Tập | Instructions | Dialogue | Tổng |
|---|---:|---:|---:|
| Natural Test | 80 | 80 | 160 |
| Development | 5 | 5 | 10 |
| Reserve | 20 | 20 | 40 |

## 1. Cài môi trường và thu thập dữ liệu

Chạy từ thư mục gốc với uv và Python 3.12 hoặc 3.13. `uv sync` cài spaCy, mô hình tiếng Anh và wordfreq từ lockfile. Các script local chạy trên CPU.

```powershell
uv sync
uv run python scripts/collect.py
uv run python scripts/prepare.py
```

- **Instructions.** Script lấy các trang thực hành bằng MediaWiki Action API, lưu wikitext gốc, ID trang, revision, URL và giấy phép CC BY-SA 4.0 theo chính sách của trang. Nguồn mặc định có sửa chữa trong nhà, xe đạp, làm vườn, chụp ảnh, thủ công, hoạt động ngoài trời, trò chơi và nấu ăn. Nguồn nấu ăn mặc định giới hạn ở 60 trang để Natural còn chỗ cho các hướng dẫn khác. Phần nguyên liệu, điều hướng và tiêu đề được bỏ khi trích câu. [MediaWiki Parse API](https://www.mediawiki.org/wiki/API:Parse) · [Chính sách bản quyền Wikibooks](https://en.wikibooks.org/wiki/Wikibooks:Copyrights)
- **Dialogue.** Script lấy split test và dev của DialogSum từ commit cố định, mỗi split có 500 hội thoại. Với test, script dùng bản tóm tắt đầu tiên theo thứ tự `summary1`, `summary2`, `summary3` đáp ứng bộ lọc CPU. Với dev, script dùng trường `summary`. Context được giữ nguyên văn, kèm tên trường, ID và split gốc. Hội thoại đầy đủ được giữ để đối chiếu. DialogSum công bố dataset dưới CC BY-NC-SA 4.0 và ghi nhận quyền tác giả của người tạo hội thoại. [Repo DialogSum](https://github.com/cylnlp/dialogsum) · [Bài báo DialogSum](https://aclanthology.org/2021.findings-acl.449/)
- Wikibooks có cache ở `data/raw/wiki_api/`. Chạy lại lệnh với cùng tham số để dùng lại các phản hồi đã tải. Có thể đặt `LQM_WIKI_USER_AGENT` thành chuỗi mô tả dự án kèm thông tin liên hệ theo hướng dẫn Wikimedia. [Quy tắc dùng API Wikimedia](https://www.mediawiki.org/wiki/API:Etiquette)

Có thể chạy thử với thư mục riêng trước khi thu thập toàn bộ.

```powershell
uv run python scripts/collect.py --data-dir data/smoke --reports-dir reports/smoke --document-limit 12 --wiki-topics cycling home_repair gardening --wiki-per-book 8
uv run python scripts/prepare.py --data-dir data/smoke --reports-dir reports/smoke
```

Dùng `--help` để xem seed, giới hạn thu thập, nhóm Wikibooks, split DialogSum và các ngưỡng CPU. Nếu muốn mở rộng nguồn Dialogue, có thể thêm `train` qua `--dialogue-splits test dev train` trước khi chuẩn bị lại pool.

## 2. Chuẩn bị và tải pool lên Kaggle

`prepare.py` kiểm tra ngôn ngữ trên văn bản đủ dài, chuẩn hóa Unicode và khoảng trắng cho câu nguồn, rồi tách đoạn Wikibooks và các lượt DialogSum. Lượt có nhiều câu được xét ở cả cấp câu và cấp lượt. Các lượt thoại ngắn hợp lệ như “Sure.” vẫn có thể qua bộ lọc CPU. Script loại trùng theo chuỗi từ chuẩn hóa và gần trùng theo Jaccard của word trigram từ 0,8 trở lên cho câu có ít nhất 5 từ. Mặc định context tối đa 120 từ.

Số từ được tính từ chuỗi chữ cái tiếng Anh và số viết bằng chữ số, gộp dấu nháy trong từ rút gọn, bỏ dấu câu. Các nhóm chính là 1–10, 11–25 và 26–80 từ. Báo cáo có thêm các nhóm 1–5, 6–15, 16–30, 31–50 và 51–80. Zipf lấy từ wordfreq theo từ mang nội dung và loại từ chức năng, định danh và số. Zipf phân vị 20 quyết định nhóm phổ biến (>4,5), trung bình (>3,5 đến 4,5) và ít phổ biến (≤3,5). Câu không có từ đủ điều kiện nhận `unscored`, vẫn có thể vào Development hoặc Reserve. Các nhãn cú pháp, thực thể, biểu thức số lượng và hiện tượng ngữ pháp lấy từ spaCy và quy tắc CPU. [spaCy English pipelines](https://spacy.io/models/en) · [wordfreq](https://github.com/rspeer/wordfreq)

Tạo **Kaggle Dataset riêng tư** và tải đúng tám tệp trong `data/candidates/kaggle_dataset/` lên cùng cấp. Thư mục `data/smoke/` chỉ để chạy thử ở máy local. Giữ `data/raw/`, cache API và `reports/` ở máy local.

| Tệp | Nội dung |
|---|---|
| `candidates.jsonl` | Toàn bộ pool theo thứ tự ưu tiên có seed. Mỗi dòng mở đầu bằng sample ID, document ID, domain và câu nguồn. |
| `documents.jsonl` | Wikitext hoặc hội thoại gốc, một dòng mỗi tài liệu, liên kết qua `document_id`. |
| `pool_manifest.json` | Cấu hình, nguồn, giấy phép, số lượng và checksum |
| `o200k_base.tiktoken` | Từ vựng Harmony tải ở bước chuẩn bị local để notebook chạy offline. |
| `pipeline.py`, `reporting.py`, `validation.py`, `kaggle_runner.py` | Mã dùng chung cho lấy mẫu, báo cáo và xác minh checkpoint. |

Ví dụ, `INS-274338-B002-S01` là câu thứ nhất trong đoạn thứ hai của trang Wikibooks 274338. `DLG-TEST-000017-T003` là cả lượt nói thứ ba của hội thoại `test_17`, còn hậu tố `-S01` chỉ câu đầu trong lượt đó. ID gốc và revision vẫn có trong metadata. Gói dùng định dạng mới cần được upload lại nếu bạn đã gắn gói dùng ID dạng hash.

## 3. Kiểm tra ứng viên trên Kaggle GPU

1. Import [notebooks/01_data_validation.ipynb](notebooks/01_data_validation.ipynb), gắn gói ứng viên và chọn một GPU trong phiên competition. Cấu hình nghiên cứu dùng RTX PRO 6000 Blackwell 96 GB. Gắn Kaggle Dataset chứa tệp `data/kaggle_runtime/lqm-vllm-0.26.0-cp313-cu130.bundle` bằng **Add Input** và dán đường dẫn đầy đủ vào `RUNTIME_BUNDLE`. Cell chạy giải nén runtime vào `/tmp` ở lần đầu và dùng PyTorch 2.11.0+cu130 của ảnh Kaggle. Notebook hoạt động offline và không gọi trình cài gói. [Tài liệu Kaggle Notebooks](https://www.kaggle.com/docs/notebooks) · [vLLM 0.26.0](https://github.com/vllm-project/vllm/releases/tag/v0.26.0)
2. Trong cell cấu hình, đặt `POOL_DIR` thành đường dẫn thư mục Kaggle Input chứa trực tiếp `pool_manifest.json`. Gắn model **danielhanchen/gpt-oss-120b**, biến thể Transformers Default phiên bản 1. `MODEL_PATH` mặc định trỏ tới `/kaggle/input/models/danielhanchen/gpt-oss-120b/transformers/default/1`. [Kaggle Model](https://www.kaggle.com/models/danielhanchen/gpt-oss-120b/Transformers/default/1)
3. Đặt `MAX_BATCHES = 1` ở cell cấu hình để thử một batch, rồi chạy cell cuối. Đặt lại `None` và chạy tiếp từ cell cấu hình để hoàn thành.
4. Giữ nguyên pool và cấu hình inference khi resume. Trong phiên mới, gắn output phiên trước như input và đặt `RESUME_DIR` vào thư mục chứa `validation_config.json` và `checkpoint/`. Notebook tự bỏ qua những ID đã có quyết định, kể cả quyết định loại. Cấu hình khác cần thư mục output hoặc phiên mới.

Gói runtime nhắm đến Linux x86_64, Python 3.13 và PyTorch 2.11.0+cu130. Khi dùng gói này, notebook chọn Triton Attention và Marlin MXFP4 chạy ở chế độ eager trên một GPU. Gói ứng viên và model đã gắn có thể dùng lại. Nếu cần tự tải và dựng lại gói, chạy `powershell -File scripts/build_kaggle_runtime.ps1` trên máy local. Bước này tải bộ wheel Linux dung lượng lớn.

Notebook chuẩn bị token Harmony và gọi `LLM.generate` theo batch bằng Python. JSON Schema được áp dụng cho kênh `final`, chỉ nội dung kênh này được kiểm tra và lưu. Các yêu cầu bắt buộc thiếu chắc chắn làm mẫu bị loại. Nhãn ngôn ngữ phụ có thể dùng `unknown`. Context của Dialogue phải liên quan, đủ thông tin, nhất quán với hội thoại, tự đứng độc lập và tránh chép hoặc diễn đạt lại toàn bộ câu nguồn. Bằng chứng của mẫu đạt phải là trích đoạn nguyên văn. JSON sai được thử lại có giới hạn, input quá dài được ghi nhận và giữ nguyên trong pool.

Mặc định notebook đánh giá khoảng 400 Instructions và 500 Dialogue ban đầu rồi kiểm tra quota từ các tài liệu khác nhau. Nó ưu tiên ứng viên chưa xét có thể cải thiện số ô Natural đúng mục tiêu hoặc bù thiếu hụt. Nếu vẫn thiếu số lượng, nó xét hết pool của domain còn thiếu. GPU inference chạy trong phiên Kaggle, còn checkpoint và các quyết định được lưu ở `/kaggle/working/`.

## 4. Tải quyết định và cố định dataset

Tải bốn tệp sau từ Kaggle vào `data/validated/`.

- `validated_candidates.jsonl` và `rejected_candidates.jsonl` chứa quyết định theo sample ID.
- `validation_config.json` chứa cấu hình và hash của pool.
- `validation_status.json` chứa trạng thái và tổng số quyết định.

Giữ `checkpoint/` để tiếp tục inference khi cần. `validation_report.json` và `validation_report.md` là báo cáo trên Kaggle.

```powershell
uv run python scripts/sample.py
```

Natural dùng ma trận sau cho từng domain.

| Độ dài | Phổ biến | Trung bình | Ít phổ biến |
|---|---:|---:|---:|
| Ngắn | 7 | 10 | 7 |
| Trung bình | 10 | 12 | 10 |
| Dài | 7 | 10 | 7 |

Thuật toán ghép tối đa các ô mục tiêu với các tài liệu khác nhau. Nếu ô thiếu, nó ưu tiên nhóm gần theo hai trục và ghi toàn bộ điều chỉnh. Chủ đề, loại câu, cú pháp và các nhãn Dialogue hỗ trợ đa dạng trong thứ tự ưu tiên. Mỗi tài liệu xuất hiện tối đa một lần trong cả ba split. Script kiểm tra lại trùng lặp và gần trùng, đối chiếu quyết định và chỉ cố định khi đã đủ 210 mẫu và notebook đã hoàn tất.

Kết quả nằm ở `data/final/v1/` gồm `natural.jsonl`, `development.jsonl`, `reserve.jsonl` và `manifest.json`. Mỗi mẫu có `reference_vi: null`. Manifest có seed, cấu hình, nguồn, phiên bản model và prompt, SHA-256 từng tệp cùng SHA-256 tổng hợp trên JSON chuẩn hóa của bảng hash. Dùng `--version v2` để tạo phiên bản riêng. Báo cáo JSON và Markdown nằm trong `reports/`, gồm cả báo cáo thiếu hụt nếu tập chính thức chưa thể cố định.

## 5. Kiểm thử local

```powershell
uv run python -m unittest discover -s tests -v
uv run --with openai-harmony==0.0.8 python -m unittest discover -s tests -v
```

Lệnh thứ hai chạy thêm kiểm thử bộ phân tích token Harmony thật trên CPU với engine giả lập. Các test dùng fixture cô lập để kiểm tra hợp đồng schema, resume, điều chỉnh quota, thiếu mẫu, trùng lặp, hash và bảo vệ phiên bản cố định. Chạy thử CPU với Wikibooks và DialogSum thực kiểm tra đường thu thập và đóng gói. Việc nạp checkpoint 120B và chạy inference thực cần được xác nhận bằng batch đầu trên GPU.

## 6. Website đánh giá bản dịch

Website Gradio nằm trong [web/](web). Hai lệnh import và export dữ liệu nằm trong [scripts/](scripts). Hai nhóm người đánh giá sử dụng cùng giao diện. Mỗi mã truy cập đại diện cho một người. Mỗi bản dịch có tối đa ba lượt lưu từ ba mã khác nhau. Khi cả ba lượt đã hoàn thành, bản dịch sẽ biến mất khỏi danh sách khả dụng ở lần cập nhật tiếp theo. Các bản dịch khác model hoặc điều kiện có ID và bộ đếm riêng.

| File | Vai trò |
|---|---|
| app.py | Ghép giao diện và router, rồi khởi động Gradio. |
| frontend.py | Khai báo các thành phần giao diện và cách hiển thị kết quả. |
| router.py | Nối các sự kiện Gradio như chọn vùng và Save với các hàm service. |
| service.py | Điều hướng, quản lý bản nháp, kiểm tra lượt chấm và quyết định lưu. |
| db.py | Kết nối PostgreSQL, khai báo bảng, chạy SQL và mở giao dịch. |
| annotation.py, taxonomy.json | Kiểm tra vùng chọn và nhãn dựa trên bộ tiêu chí. |

Khi người chấm bấm **Save**, router gọi service. Service mở giao dịch qua db, kiểm tra dữ liệu và số lượt, sau đó yêu cầu db ghi kết quả. Router trả trạng thái mới để giao diện hiển thị.

### Chạy local

Tạo một database PostgreSQL trống. Từ thư mục gốc, đặt URL kết nối qua môi trường và cài nhóm phụ thuộc web.

	uv sync --locked --extra web
	$env:PYTHONUTF8 = "1"
	$env:DATABASE_URL = "<URL kết nối PostgreSQL>"
	uv run --locked --extra web python -m web.db init
	uv run --locked --extra web python -m scripts.import_data
	uv run --locked --extra web python -m web.db create-evaluator internal
	uv run --locked --extra web python -m web.db create-evaluator external
	uv run --locked --extra web python -m web.app

Mở [website local](http://127.0.0.1:7860). Mỗi lần chạy lệnh tạo người đánh giá sẽ in một mã truy cập mới. Giữ mã để dùng lại cho cùng người. PostgreSQL lưu mã băm, còn các lượt đã lưu được liên kết với ID người đánh giá.

### Import dữ liệu

Lệnh mặc định nhập Natural và đọc ba thư mục sau theo cùng split.

| Tệp | Trường sử dụng |
|---|---|
| data/dataset/natural.jsonl | id, source, context |
| data/reference/natural.jsonl | id và source là bản tham chiếu tiếng Việt, nếu có |
| data/translation/natural.jsonl | id dạng sample_id:model:condition, hypothesis |

Context hiển thị lấy từ câu nguồn, nên giống nhau giữa các bản dịch của cùng một mẫu. Các mã model như M01 được gán ngẫu nhiên khi model được nhập lần đầu và giữ ổn định trong database đó. Hậu tố ngắn sau mã mẫu giúp phân biệt các bản dịch cùng mẫu trong một model.

Dùng lệnh sau nếu nghiên cứu cần bổ sung cả hai split. Có thể dùng lại cờ --translation-dir nhiều lần để nhập từ các thư mục output khác nhau trong cùng lần chạy.

	uv run --locked --extra web python -m scripts.import_data --split natural --split reserve

Import lại cùng dữ liệu sẽ bỏ qua những bản dịch đã có. Nếu bản dịch đã nhập bị thay đổi hoặc một model mới dùng câu nguồn, context hay tham chiếu khác cho cùng sample ID và split, toàn bộ lần import sẽ dừng.

### Ghi nhãn và lưu

- Bôi đen vùng trên bản dịch hoặc trên câu nguồn đối với lỗi bỏ sót. Nút **Chọn toàn câu** đánh dấu toàn bộ bản dịch. Vị trí được tính từ 0 theo Unicode code point, gồm ký tự đầu và không gồm ký tự ở vị trí kết thúc.
- Gradio dùng trạng thái disabled cho Textbox chỉ đọc, và Chrome trả sai vị trí khi bôi đen trong trạng thái đó. Website đặt thuộc tính readonly cho hai ô cần bôi đen. Các sự kiện chọn vùng và kiểm tra lỗi vẫn dùng Textbox.select() và Python.
- Chọn Category → Error Type → Subcategory nếu có → Severity. Có thể thêm, sửa hoặc xóa nhiều lỗi trước khi lưu. Chọn **Có lỗi**, **Không có lỗi** hoặc **Không chắc chắn** rồi bấm **Save**. Bấm **Skip** để chuyển mẫu mà không tăng lượt.
- Bản nháp theo từng bản dịch được giữ trong phiên hiện tại. Sau khi đóng hoặc tải lại trang, dùng cùng mã để tiếp tục từ các lượt đã bấm **Save**. Nội dung chưa lưu chỉ tồn tại trong phiên.
- [Taxonomy](web/taxonomy.json) dùng 27 mã từ tài liệu tinh giản LQM-VI cùng Other/Unmapped và Uncertain. Các cấp Category, Error Type và Subcategory theo Table A.1. Phiên bản ghi vào kết quả là bản nháp của bộ tiêu chí, do tài liệu vẫn yêu cầu pilot và chưa kèm tệp annotation-spec-v0.1 được dẫn chiếu. [Bài báo LQM, Table A.1 và Figure D.1](https://aclanthology.org/2026.findings-acl.2012/)

### Cấu hình Render

Tạo PostgreSQL và một **Web Service** dùng runtime Python. Đặt DATABASE_URL thành URL nội bộ của PostgreSQL cùng vùng và chọn Python 3.12 hoặc 3.13. Để thư mục gốc dịch vụ ở root của repo.

| Thiết lập | Giá trị |
|---|---|
| Build Command | uv sync --locked --extra web |
| Start Command | uv run --locked --extra web python -m web.app |

Ứng dụng tự tạo bảng nếu chưa có và lắng nghe trên 0.0.0.0 theo PORT Render cấp. Để nhập dữ liệu local và tạo mã, chạy các lệnh quản lý trên máy local với URL PostgreSQL bên ngoài do Render cung cấp. Các tệp dưới data/ vốn nằm ngoài Git. [Hướng dẫn triển khai Render](https://render.com/docs/your-first-deploy)

### Xuất kết quả và kiểm thử

Tạo thư mục reports/ nếu chưa có rồi xuất sang một tệp mới.

	uv run --locked --extra web python -m scripts.export_data reports/evaluations.jsonl

Mỗi dòng JSONL chứa một lượt đánh giá gốc, ID người đánh giá, nhóm, sample ID, translation ID, model, điều kiện, danh sách lỗi, số giây chấm, phiên bản taxonomy và thời điểm lưu. Dùng tệp này cho notebook phân tích.

	uv run --locked --extra web python -m unittest discover -s tests -v

Để chạy thêm kiểm thử giao dịch thật, đặt LQM_TEST_DATABASE_URL tới một database PostgreSQL dành cho kiểm thử. Các test tự tạo và dọn schema riêng trong database đó.
