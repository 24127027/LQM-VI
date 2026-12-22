from html import escape

import gradio as gr

from .annotation import (
    CATEGORIES,
    SCOPES,
    SEVERITIES,
    STATUS,
    TAXONOMY,
    resolve_label,
    subcategories_for,
    types_for,
)

CSS = """
.gradio-container { max-width: 1080px !important; margin-inline: auto !important; }
#page-header { align-items: start; }
#evaluation-guide { max-width: 480px; margin-inline-start: auto; }
#page-title h1, #model h2 { margin: 0; }
.review-text textarea { font-size: 1rem; line-height: 1.5; }
"""

# Gradio's disabled textboxes do not report selection offsets reliably.
READ_ONLY_TEXTBOXES = """
() => {
    const root = document.querySelector("gradio-app")?.shadowRoot ?? document;
    const makeReadOnly = () => {
        for (const field of root.querySelectorAll(".selectable textarea")) {
            field.readOnly = true;
        }
    };
    makeReadOnly();
    new MutationObserver(makeReadOnly).observe(root, {childList: true, subtree: true});
}
"""


class EvaluationPage:
    def __init__(self):
        self.session = gr.State()
        with gr.Row(elem_id="page-header"):
            gr.Markdown("# LQM-VI", elem_id="page-title", scale=2, min_width=100)
            with (
                gr.Column(scale=1, min_width=200, elem_id="evaluation-guide"),
                gr.Accordion("Hướng dẫn đánh giá", open=False),
            ):
                gr.Markdown(guide())
        with gr.Row() as self.identity:
            self.name = gr.Textbox(
                label="Tên hoặc biệt danh",
                scale=3,
                container=False,
                placeholder="Tên hoặc biệt danh",
            )
            self.start = gr.Button(
                "Vào đánh giá", variant="primary", size="sm", scale=1
            )
        self.notice = gr.Markdown(visible=False)
        with gr.Column(visible=False) as self.review:
            self.model = gr.HTML(elem_id="model")
            self.context = gr.Textbox(
                label="Ngữ cảnh",
                lines=2,
                max_lines=6,
                interactive=False,
                elem_classes="review-text",
            )
            self.source = gr.Textbox(
                label="Câu nguồn",
                lines=2,
                max_lines=8,
                interactive=True,
                elem_classes=["review-text", "selectable"],
            )
            self.reference = gr.Textbox(
                label="Bản dịch tham chiếu",
                lines=2,
                max_lines=6,
                interactive=False,
                elem_classes="review-text",
            )
            self.target = gr.Textbox(
                label="Bản dịch cần đánh giá",
                lines=2,
                max_lines=8,
                interactive=True,
                elem_classes=["review-text", "selectable"],
            )
            self.selected = gr.Textbox(
                label="Vùng văn bản đã chọn",
                max_lines=3,
                interactive=False,
                placeholder="Bôi đen trên bản dịch hoặc câu nguồn",
            )
            with gr.Row():
                self.category = gr.Dropdown(
                    label="Nhóm lỗi", choices=options(CATEGORIES.values())
                )
                self.error_type = gr.Dropdown(label="Loại lỗi", interactive=False)
                self.subcategory = gr.Dropdown(
                    label="Phân loại chi tiết", interactive=False
                )
                self.severity = gr.Dropdown(
                    label="Mức độ", choices=SEVERITIES, interactive=False
                )
            self.note = gr.Textbox(label="Ghi chú", visible=False)
            self.add = gr.Button("Thêm lỗi", size="md")
            self.empty_errors = gr.Markdown("Chưa ghi nhận lỗi.")
            self.tags = gr.Dataframe(
                label="Danh sách lỗi đã ghi nhận",
                value=[],
                interactive=False,
                visible=False,
                headers=["Vị trí", "Vùng văn bản", "Mã lỗi", "Mức độ", "Ghi chú"],
                buttons=[],
                show_row_numbers=True,
                wrap=True,
                max_height=220,
            )
            with gr.Row(visible=False) as self.delete_row:
                self.tag_choice = gr.Dropdown(
                    label="Lỗi cần xóa", type="index", scale=3
                )
                self.remove = gr.Button("Xóa lỗi", size="md", scale=1, min_width=100)
            self.status = gr.Radio(choices=STATUS, label="Kết quả đánh giá")
            with gr.Row():
                self.next = gr.Button("Tiếp theo", size="md", min_width=120)
                self.save = gr.Button(
                    "Lưu đánh giá", variant="primary", size="md", min_width=120
                )

        self.form = [
            self.selected,
            self.category,
            self.error_type,
            self.subcategory,
            self.severity,
            self.note,
        ]
        self.error_list = [
            self.empty_errors,
            self.tags,
            self.delete_row,
            self.tag_choice,
        ]
        self.outputs = [
            self.session,
            self.notice,
            self.review,
            self.model,
            self.context,
            self.source,
            self.reference,
            self.target,
            self.status,
            *self.form,
            *self.error_list,
        ]


def label_name(item):
    name = item["name_vi"]
    return f"{item['code']} · {name}" if "definition" in item else name


def options(entries):
    return [(label_name(item), item["code"]) for item in entries]


def page_values(state, notice):
    row = state.row or {}
    model = f"<h2>{escape(row['model'])}</h2>" if row else ""
    context = row.get("context") or ""
    reference = row.get("reference") or ""
    return [
        state,
        gr.update(value=notice, visible=bool(notice)),
        gr.update(visible=bool(row)),
        model,
        gr.update(value=context, visible=bool(context.strip())),
        row.get("source", ""),
        gr.update(value=reference, visible=bool(reference.strip())),
        row.get("translation", ""),
        None,
        *reset_form(),
        *error_values(state.errors),
    ]


def category_values(category):
    types = types_for(category)
    return gr.update(
        choices=options(types), value=None, interactive=bool(types)
    ), *type_values(category, None)


def type_values(category, error_type):
    subs = subcategories_for(category, error_type)
    return gr.update(
        choices=options(subs), value=None, interactive=bool(subs)
    ), *label_values(category, error_type, None)


def label_values(category, error_type, subcategory):
    label = resolve_label(category, error_type, subcategory)
    code = label["code"] if label else None
    return (
        gr.update(value=None, interactive=label is not None),
        gr.update(
            value="",
            visible=code in {"OTHER", "UNCERTAIN"},
            label="Mô tả lỗi" if code == "OTHER" else "Ghi chú",
        ),
    )


def reset_form():
    return "", None, *category_values(None)


def error_values(errors):
    rows = [
        [
            SCOPES[error["scope"]],
            error["text"],
            error["code"],
            error["severity"],
            error["note"],
        ]
        for error in errors
    ]
    choices = [
        f"{i}. {error['code']} · {error['text'][:55]}"
        for i, error in enumerate(errors, 1)
    ]
    return (
        gr.update(visible=not errors),
        gr.update(value=rows, visible=bool(errors)),
        gr.update(visible=bool(errors)),
        gr.update(choices=choices, value=None),
    )


def guide():
    # Quy trình và mức độ dựa trên tài liệu nghiên cứu, mục 5.5.3–5.5.7.
    sections = [
        """
**Quy trình**

1. Đọc câu nguồn, ngữ cảnh và bản dịch tham chiếu nếu có. Bỏ qua các biến thể tiếng Việt hợp lệ.
2. Bôi đen từ hoặc cụm từ có lỗi trên bản dịch. Với lỗi bỏ sót (SEM11), bôi đen phần bị thiếu trên câu nguồn. Nếu lỗi ảnh hưởng toàn câu, bôi đen toàn bộ câu tương ứng.
3. Chọn **Nhóm lỗi (Category)** để xác định nhóm ngôn ngữ học, rồi chọn **Loại lỗi (Error Type)** trong nhóm đó. Chọn **Phân loại chi tiết (Subcategory)** nếu loại lỗi có nhãn con, sau đó chọn mức độ theo ảnh hưởng thực tế.
4. Bấm **Thêm lỗi** cho từng lỗi độc lập. Muốn sửa một lỗi đã thêm, hãy xóa rồi thêm lại.
5. Chọn kết quả và bấm **Lưu đánh giá**. Bấm **Tiếp theo** để chuyển bản dịch mà không lưu.

**Mức độ**

- **Minor** — Ảnh hưởng hạn chế.
- **Major** — Ảnh hưởng đáng kể đến nội dung hoặc khả năng sử dụng bản dịch.
- **Critical** — Gây sai lệch nghiêm trọng hoặc phá vỡ mục đích giao tiếp chính.

**Kết quả đánh giá**

- **Có lỗi** — Có ít nhất một lỗi đã xác định, kể cả lỗi ngoài bộ nhãn (OTHER).
- **Không có lỗi** — Danh sách lỗi trống.
- **Không chắc chắn** — Chưa đủ căn cứ kết luận về bản dịch. Kết quả được lưu riêng.

**Định nghĩa và ví dụ**
""".strip()
    ]
    for category in CATEGORIES.values():
        sections.append(f"**{category['name_vi']}**")
        for error_type in category["types"]:
            labels = error_type.get("subcategories")
            if labels:
                sections.append(f"*{error_type['name_vi']}*")
            entries = []
            for label in labels or [error_type]:
                name = label_name(label)
                if label["code"] in {"OTHER", "UNCERTAIN"}:
                    name += f" ({label['name']})"
                entries.append(
                    f"- **{name}**. {label['definition']} Ví dụ {label['example']}"
                )
            sections.append("\n".join(entries))
    sections.append(
        "**Phân biệt các nhãn dễ nhầm**\n\n"
        + "\n".join(f"- {rule}" for rule in TAXONOMY["rules"])
    )
    return "\n\n".join(sections)
