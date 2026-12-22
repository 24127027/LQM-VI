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
.gradio-container { max-width: 1380px !important; margin: auto !important; }
#page-title h1 { margin-bottom: .2rem; letter-spacing: -.035em; }
#page-title p { margin-top: 0; }
#workspace { gap: 1.25rem; }
#source textarea, #target textarea, #reference textarea, #context textarea {
    font-size: 1rem; line-height: 1.58;
}
#target textarea { background: var(--block-background-fill); }
"""

# Gradio renders interactive=False as disabled, which loses native selection offsets.
READ_ONLY_TEXTBOXES = """
() => {
    const root = document.querySelector("gradio-app")?.shadowRoot ?? document;
    const setReadOnly = () => {
        for (const field of root.querySelectorAll("#source textarea, #target textarea")) {
            field.readOnly = true;
        }
    };
    setReadOnly();
    new MutationObserver(setReadOnly).observe(root, {childList: true, subtree: true});
}
"""


class EvaluationPage:
    def __init__(self, state):
        self.session = gr.State(state)
        gr.Markdown("# LQM-VI\nĐánh giá bản dịch Anh–Việt", elem_id="page-title")
        with gr.Row(elem_id="workspace"):
            with gr.Column(scale=1, min_width=265):
                self.access_code = gr.Textbox(
                    label="Mã người đánh giá", type="password"
                )
                self.login = gr.Button("Vào đánh giá")
                self.message = gr.Markdown()
                with gr.Group(visible=False) as self.navigation:
                    self.progress = gr.Textbox(
                        label="Lượt bạn đã lưu", interactive=False
                    )
                    self.model = gr.Dropdown(
                        label="Model ẩn danh", choices=[], filterable=False
                    )
                    self.sample = gr.Dropdown(label="Mẫu còn khả dụng", choices=[])
                    with gr.Row():
                        self.previous = gr.Button("Previous")
                        self.following = gr.Button("Next")
                    with gr.Row():
                        self.skip = gr.Button("Skip")
                        self.shuffle = gr.Button("Shuffle")
            with (
                gr.Column(scale=3, min_width=340),
                gr.Group(visible=False) as self.annotation,
            ):
                self.context = gr.Textbox(
                    label="Context",
                    lines=3,
                    max_lines=8,
                    interactive=False,
                    elem_id="context",
                )
                self.source = gr.Textbox(
                    label="Source Sentence",
                    lines=2,
                    interactive=True,
                    elem_id="source",
                )
                self.reference = gr.Textbox(
                    label="Reference tiếng Việt",
                    lines=2,
                    interactive=False,
                    elem_id="reference",
                )
                self.target = gr.Textbox(
                    label="Model Output",
                    lines=2,
                    interactive=True,
                    elem_id="target",
                )
                with gr.Row():
                    self.selected = gr.Textbox(
                        label="Vùng đã chọn",
                        placeholder="Bôi đen trên bản dịch hoặc câu nguồn",
                        interactive=False,
                        scale=3,
                        lines=2,
                        max_lines=4,
                    )
                    self.whole = gr.Button("Chọn toàn câu", scale=1)
                with gr.Row():
                    self.category = gr.Dropdown(
                        label="Error Category",
                        choices=options(list(CATEGORIES.values())),
                    )
                    self.error_type = gr.Dropdown(
                        label="Error Type", choices=[], interactive=False
                    )
                    self.subcategory = gr.Dropdown(
                        label="Error Subcategory", choices=[], interactive=False
                    )
                    self.severity = gr.Dropdown(
                        label="Error Severity", choices=[], interactive=False
                    )
                self.definition = gr.Markdown(visible=False)
                self.note = gr.Textbox(label="Mô tả lỗi", visible=False)
                with gr.Row():
                    self.add = gr.Button("Add Error Tag")
                    self.cancel = gr.Button("Hủy chỉnh sửa", visible=False)
                self.tags = gr.Dataframe(
                    label="Lỗi đã ghi nhận",
                    headers=["#", "Phạm vi", "Vùng", "Nhãn", "Severity", "Mô tả"],
                    datatype=["number", "str", "str", "str", "str", "str"],
                    value=[],
                    interactive=False,
                )
                with gr.Row():
                    self.tag_choice = gr.Dropdown(
                        label="Lỗi cần sửa hoặc xóa", choices=[], scale=3
                    )
                    self.edit = gr.Button("Sửa")
                    self.remove = gr.Button("Xóa")
                with gr.Accordion("Hướng dẫn phân biệt nhãn", open=False):
                    gr.Markdown(
                        "Mỗi lỗi độc lập nhận một mã và một mức độ. "
                        "Bỏ qua các biến thể tiếng Việt hợp lệ.\n\n"
                        + "\n".join(f"- {rule}" for rule in TAXONOMY["rules"])
                    )
                self.status = gr.Radio(choices=STATUS, label="Kết quả đánh giá")
                self.save = gr.Button("Save", variant="primary")

        self.form_outputs = [
            self.selected,
            self.category,
            self.error_type,
            self.subcategory,
            self.severity,
            self.definition,
            self.note,
            self.add,
            self.cancel,
        ]
        self.tag_outputs = [self.tags, self.tag_choice]
        self.page_outputs = [
            self.session,
            self.message,
            self.navigation,
            self.progress,
            self.model,
            self.sample,
            self.annotation,
            self.context,
            self.source,
            self.reference,
            self.target,
            self.status,
            *self.form_outputs,
            *self.tag_outputs,
        ]


def options(entries):
    return [(item["name"], item["code"]) for item in entries]


def page_values(state, navigation):
    row = state.row or {}
    model_choices = [
        (code if code in navigation.available_models else f"{code} · hết mẫu", code)
        for code in navigation.models
    ]
    sample_choices = [
        (f"{item['sample_id']} · {item['id'].hex[:8]}", str(item["id"]))
        for item in navigation.samples
    ]
    return [
        state,
        navigation.notice,
        gr.update(visible=state.evaluator_id is not None),
        str(navigation.progress),
        gr.update(choices=model_choices, value=state.model),
        gr.update(choices=sample_choices, value=str(row["id"]) if row else None),
        gr.update(visible=bool(row)),
        gr.update(value=row.get("context") or "", visible=bool(row.get("context"))),
        row.get("source") or "",
        gr.update(value=row.get("reference") or "", visible=bool(row.get("reference"))),
        row.get("translation") or "",
        state.draft.status if row else None,
        *form_values(state.span),
        *tag_values(state.draft.errors if row else []),
    ]


def category_values(category):
    types = types_for(category)
    return [
        gr.update(choices=options(types), value=None, interactive=bool(types)),
        gr.update(choices=[], value=None, interactive=False),
        *subcategory_values(category, None, None),
    ]


def type_values(category, error_type):
    subs = subcategories_for(category, error_type)
    return [
        gr.update(choices=options(subs), value=None, interactive=bool(subs)),
        *subcategory_values(category, error_type, None),
    ]


def subcategory_values(category, error_type, subcategory):
    label = resolve_label(category, error_type, subcategory)
    return severity_update(label), label_help(label), note_update(label)


def form_values(span, error=None):
    category_code = error["category"] if error else None
    type_code = error["error_type"] if error else None
    sub_code = error["subcategory"] if error else None
    types = types_for(category_code)
    subs = subcategories_for(category_code, type_code)
    label = resolve_label(category_code, type_code, sub_code)
    return [
        span_preview(span),
        category_code,
        gr.update(choices=options(types), value=type_code, interactive=bool(types)),
        gr.update(choices=options(subs), value=sub_code, interactive=bool(subs)),
        severity_update(label, error["severity"] if error else None),
        label_help(label),
        note_update(label, error["note"] if error else ""),
        gr.update(value="Cập nhật lỗi" if error else "Add Error Tag"),
        gr.update(visible=error is not None),
    ]


def tag_values(errors):
    rows, choices = [], []
    for i, error in enumerate(errors, 1):
        rows.append(
            [
                i,
                SCOPES[error["scope"]],
                error["text"],
                error["code"],
                error["severity"],
                error["note"],
            ]
        )
        choices.append((f"{i}. {error['code']} · {error['text'][:55]}", i - 1))
    return [rows, gr.update(choices=choices, value=None)]


def span_preview(span):
    if span is None:
        return ""
    return f"{SCOPES[span['scope']]} [{span['start']}–{span['end']}]: {span['text']}"


def severity_update(label, value=None):
    return gr.update(
        choices=SEVERITIES if label else [], value=value, interactive=bool(label)
    )


def label_help(label):
    if label is None:
        return gr.update(value="", visible=False)
    return gr.update(
        value=f"**{label['code']}** · {label['definition']} Ví dụ: {label['example']}",
        visible=True,
    )


def note_update(label, value=""):
    is_other = bool(label and label["code"] == "OTHER")
    has_note = bool(label and label["code"] in {"OTHER", "UNCERTAIN"})
    return gr.update(
        value=value,
        visible=has_note,
        label="Mô tả lỗi" if is_other else "Ghi chú về điều chưa chắc chắn",
    )
