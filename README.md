# LQM-VI

LQM-VI là bộ dữ liệu và công cụ đánh giá bản dịch Anh–Việt cho câu hướng dẫn từ Wikibooks và lời thoại từ DialogSum. Notebook chạy trên Kaggle để kiểm tra dữ liệu và sinh bản dịch. Website Gradio dùng PostgreSQL để phân phối bản dịch cho người chấm và lưu kết quả.

Luồng dữ liệu: JSONL nguồn, tham chiếu và bản dịch → import vào PostgreSQL → chấm trên web → export lượt chấm thành JSONL.

## Dữ liệu

| Tập | Instructions | Dialogue | Tổng |
|---|---:|---:|---:|
| Natural | 80 | 80 | 160 |
| Reserve | 20 | 20 | 40 |

Các số trên là số mẫu nguồn. Một mẫu có thể có nhiều bản dịch theo model và điều kiện dịch.

| Thư mục | Nội dung |
|---|---|
| `data/dataset/` | Câu nguồn và ngữ cảnh dùng để import. |
| `data/reference/` | Bản tham chiếu tiếng Việt nếu có. |
| `data/translation/` | Bản dịch của các model. |
| `data/raw/` | Dữ liệu nguồn và thông tin truy xuất nguồn gốc. |

Git bỏ qua `data/`. Sau khi clone, cần đặt các tệp JSONL vào đúng thư mục trên máy hoặc môi trường chạy import. Web lấy bản dịch từ PostgreSQL sau khi import.

Notebook [kiểm tra ứng viên](notebooks/01_data_validation.ipynb) dùng gói ứng viên trên Kaggle. Các notebook [dịch](notebooks/02_translation.ipynb), [dịch với ba model](notebooks/02_translation_3_models.ipynb) và [TranslateGemma](notebooks/03_translategemma.ipynb) dùng tập nguồn đã chọn. Xem [tài liệu thiết kế thực nghiệm](docs/data%20va%20thiet%20ke%20thuc%20nghiem.md) để biết cách xây dựng bộ dữ liệu và quy trình đánh giá.

## Website đánh giá bản dịch

Website dùng Gradio và PostgreSQL. Người đánh giá nhập tên hoặc biệt danh để bắt đầu. Dùng lại cùng tên sau khi tải lại trang để tiếp tục từ những lượt đã lưu. Tên được giữ nguyên sau khi bỏ khoảng trắng ở hai đầu, nên chữ hoa và chữ thường được phân biệt.

Website chọn ngẫu nhiên trên toàn bộ bản dịch đã nhập. Mỗi bản dịch nhận tối đa ba lượt từ ba evaluator khác nhau. **Bỏ qua** bỏ bản nháp và chuyển mẫu. **Lưu đánh giá** ghi kết quả rồi chuyển mẫu. Nếu bản dịch vừa đủ lượt khi người dùng bấm lưu, website báo và tự chuyển mẫu. Khi chỉ còn bản dịch đang xem, **Bỏ qua** có thể chọn lại bản dịch đó.

| Tệp | Vai trò |
|---|---|
| `web/app.py` | Nối sự kiện Gradio và khởi động website. |
| `web/frontend.py` | Bố cục, hướng dẫn và cập nhật giao diện. |
| `web/service.py` | Phiên đánh giá và bản nháp của mẫu hiện tại. |
| `web/db.py` | Schema, chọn mẫu, lưu đánh giá, nhập và xuất dữ liệu. |
| `web/annotation.py`, `web/taxonomy.json` | Bộ nhãn và kiểm tra vùng chọn. |

### Chạy local

Cần `uv`, Python 3.12 hoặc 3.13 và một PostgreSQL mà máy có thể kết nối. Tạo `.env` ở thư mục gốc và điền URL kết nối thật theo mẫu dưới đây. Biến môi trường `DATABASE_URL` được ưu tiên nếu đã đặt. Git bỏ qua `.env`.

```dotenv
DATABASE_URL=postgresql://user:password@host:5432/database
```

Với database mới, chạy các lệnh sau từ thư mục gốc của repo. Nếu database đã có bản dịch, chạy thẳng `uv run --locked python -m web.app` sau khi cài dependencies.

```powershell
uv sync --locked
$env:PYTHONUTF8 = "1"
uv run --locked python -m web.db init
uv run --locked python -m scripts.import_data
uv run --locked python -m web.app
```

Mở website tại [127.0.0.1:7860](http://127.0.0.1:7860).

### Nhập bản dịch

Lệnh mặc định nhập Natural. Mỗi split dùng ba tệp JSONL tương ứng.

| Tệp | Trường sử dụng |
|---|---|
| `data/dataset/natural.jsonl` | `id`, `source`, `context` nếu có |
| `data/reference/natural.jsonl` | `id`, `source` là bản tham chiếu tiếng Việt, nếu có |
| `data/translation/natural.jsonl` | `id` dạng `sample_id:model:condition`, `hypothesis` |

```powershell
uv run --locked python -m scripts.import_data --split natural --split reserve
```

Có thể lặp `--translation-dir` để nhập nhiều thư mục trong một lần. Khi nhập lại, script giữ ID và bỏ qua các bản dịch giống dữ liệu đã lưu. Giao dịch dừng nếu nội dung bản dịch đã nhập thay đổi, hoặc câu nguồn, ngữ cảnh hay tham chiếu khác giữa các bản dịch của cùng mẫu và split. Giao diện hiển thị tên model lấy từ ID bản dịch. Điều kiện dịch được lưu để phân tích.

### Ghi nhãn và xuất kết quả

Mở **Hướng dẫn đánh giá** ở đầu trang để xem quy trình, mức độ lỗi, định nghĩa và ví dụ từ [taxonomy](web/taxonomy.json) và [tài liệu nghiên cứu, mục 5.5](docs/data%20va%20thiet%20ke%20thuc%20nghiem.md#55-thiết-kế-công-cụ-đánh-giá). Bôi đen trên bản dịch hoặc trên câu nguồn nếu đánh dấu lỗi bỏ sót. Vị trí lưu theo Unicode code point, bắt đầu từ 0 và loại trừ vị trí kết thúc.

Khi lưu, có ít nhất một nhãn lỗi xác định sẽ cho kết quả **Có lỗi**. Danh sách chỉ có nhãn UNCERTAIN cho kết quả **Không chắc chắn**. Nếu danh sách trống, đánh dấu ô **Không có lỗi** trước khi lưu.

Mỗi dòng xuất chứa một đánh giá độc lập với ID evaluator, ID và văn bản bản dịch, model, điều kiện, trạng thái, danh sách lỗi và vùng chọn, số giây đánh giá, phiên bản taxonomy và thời điểm lưu. Tệp đích phải chưa tồn tại.

```powershell
uv run --locked python -m scripts.export_data evaluations.jsonl
```
