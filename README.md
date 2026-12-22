# LQM-VI

Tập dữ liệu đánh giá bản dịch Anh–Việt gồm câu hướng dẫn từ Wikibooks và lời thoại từ DialogSum.

## Dữ liệu

| Tập | Instructions | Dialogue | Tổng |
|---|---:|---:|---:|
| Natural | 80 | 80 | 160 |
| Reserve | 20 | 20 | 40 |

Câu nguồn dùng cho website nằm trong `data/dataset/`. Siêu dữ liệu và thông tin nguồn của bản v2 nằm trong `data/raw/`. Bản tham chiếu và các bản dịch nằm trong `data/reference/` và `data/translation/`.

Notebook [kiểm tra ứng viên](notebooks/01_data_validation.ipynb) lưu quy trình đã chạy trên Kaggle và sử dụng gói ứng viên đã tải lên. Các notebook dịch trong [notebooks/](notebooks) dùng tập nguồn đã chọn.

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

Dùng uv với Python 3.12 hoặc 3.13. Extra `web` chỉ khai báo Gradio và psycopg. Các notebook Kaggle có môi trường riêng.

```powershell
uv sync --locked --extra web
$env:PYTHONUTF8 = "1"
$env:DATABASE_URL = "<URL kết nối PostgreSQL>"
uv run --locked --extra web python -m web.db init
uv run --locked --extra web python -m scripts.import_data
uv run --locked --extra web python -m web.app
```

Mở website tại [127.0.0.1:7860](http://127.0.0.1:7860). Nếu đang dùng database từ bản web có mã truy cập, chạy SQL chuyển đổi bên dưới trước lệnh `web.db init`.

### Chuyển database từ bản dùng mã truy cập

Dừng phiên bản web cũ, sao lưu database rồi chạy một lần trong schema đang chứa ba bảng LQM-VI.

```sql
BEGIN;

ALTER TABLE evaluators
    ADD COLUMN name text UNIQUE,
    ALTER COLUMN access_code_hash DROP NOT NULL,
    ALTER COLUMN "group" DROP NOT NULL;

ALTER TABLE translations
    ALTER COLUMN model_code DROP NOT NULL;

COMMIT;
```

Các cột cũ trở thành dữ liệu lịch sử. SQL giữ nguyên ID, liên kết và nội dung của mọi lượt đánh giá đã lưu. Tên cũ để trống vì database trước đây chỉ có mã băm. Nếu đã biết tên hoặc biệt danh của người chấm cũ, có thể gán vào đúng ID trước khi họ vào bằng tên đó, ví dụ `UPDATE evaluators SET name = 'Bình' WHERE id = 42 AND name IS NULL;`. Nếu tên chưa được gán, lần đầu nhập tên sẽ tạo ID mới.

### Nhập bản dịch

Lệnh mặc định nhập Natural. Mỗi split dùng ba tệp JSONL tương ứng.

| Tệp | Trường sử dụng |
|---|---|
| `data/dataset/natural.jsonl` | `id`, `source`, `context` nếu có |
| `data/reference/natural.jsonl` | `id`, `source` là bản tham chiếu tiếng Việt, nếu có |
| `data/translation/natural.jsonl` | `id` dạng `sample_id:model:condition`, `hypothesis` |

```powershell
uv run --locked --extra web python -m scripts.import_data --split natural --split reserve
```

Có thể lặp `--translation-dir` để nhập nhiều thư mục trong một lần. Khi nhập lại, script giữ ID và bỏ qua các bản dịch giống dữ liệu đã lưu. Giao dịch dừng nếu nội dung bản dịch đã nhập thay đổi, hoặc câu nguồn, ngữ cảnh hay tham chiếu khác giữa các bản dịch của cùng mẫu và split. Giao diện hiển thị tên model lấy từ ID bản dịch. Điều kiện dịch được lưu để phân tích.

### Ghi nhãn và xuất kết quả

Mở **Hướng dẫn đánh giá** ở đầu trang để xem quy trình, mức độ lỗi, định nghĩa và ví dụ từ [taxonomy](web/taxonomy.json) và [tài liệu nghiên cứu, mục 5.5](docs/data%20va%20thiet%20ke%20thuc%20nghiem.md#55-thiết-kế-công-cụ-đánh-giá). Bôi đen trên bản dịch hoặc trên câu nguồn nếu đánh dấu lỗi bỏ sót. Vị trí lưu theo Unicode code point, bắt đầu từ 0 và loại trừ vị trí kết thúc. Lỗi đã lưu từ phiên bản cũ vẫn giữ phạm vi gốc.

Khi lưu, có ít nhất một nhãn lỗi xác định sẽ cho kết quả **Có lỗi**. Danh sách chỉ có nhãn UNCERTAIN cho kết quả **Không chắc chắn**. Nếu danh sách trống, đánh dấu ô **Không có lỗi** trước khi lưu.

Mỗi dòng xuất chứa một đánh giá độc lập với ID evaluator, ID và văn bản bản dịch, model, điều kiện, trạng thái, danh sách lỗi và vùng chọn, số giây đánh giá, phiên bản taxonomy và thời điểm lưu. Tệp đích phải chưa tồn tại.

```powershell
uv run --locked --extra web python -m scripts.export_data reports/evaluations.jsonl
```

### Kiểm thử

```powershell
uv run --locked --extra web python -m unittest discover -s tests -v
```

Đặt `LQM_TEST_DATABASE_URL` trỏ tới một database PostgreSQL dành cho kiểm thử để chạy cả các bài kiểm tra import/export và lưu đồng thời. Các bài kiểm tra tạo và dọn schema riêng.

### Cấu hình Render

Tạo PostgreSQL và **Web Service** dùng runtime Python 3.12 hoặc 3.13. Đặt `DATABASE_URL` thành URL nội bộ của PostgreSQL cùng vùng. Với database cũ, chuyển schema trước khi khởi động web.

| Thiết lập | Giá trị |
|---|---|
| Build Command | `uv sync --locked --extra web` |
| Start Command | `uv run --locked --extra web python -m web.app` |

Ứng dụng lắng nghe trên `0.0.0.0` theo `PORT` của Render. Có thể nhập và xuất dữ liệu từ máy local qua URL PostgreSQL bên ngoài do Render cung cấp.
