import re
from html import escape

import gradio as gr

from .annotation import (
    CATEGORIES,
    SCOPES,
    SEVERITIES,
    TAXONOMY,
    resolve_label,
    subcategories_for,
    types_for,
)

CSS = """
.gradio-container { width: 100% !important; max-width: 1080px !important; margin-inline: auto !important; }
#page-header { align-items: center; justify-content: space-between; column-gap: 0.375rem; }
.gradio-container:has(#evaluator-form) #page-header { justify-content: center; }
#evaluator-form { width: min(100%, 32rem); margin-inline: auto; align-items: center; }
#page-title { flex: 0 0 auto; width: auto; }
#page-title h1 { white-space: nowrap; }
#page-title h1, #model h2 { margin: 0; }
#open-evaluation-guide { flex: 0 0 auto; width: max-content; margin-inline-start: auto; }
#open-evaluation-guide > .html-container { padding: 0; }
#open-evaluation-guide .guide-trigger {
    display: flex;
    align-items: center;
    gap: 0.375rem;
    white-space: nowrap;
    font-size: var(--button-small-text-size);
}
#open-evaluation-guide button {
    display: grid;
    place-items: center;
    width: 1.75rem;
    aspect-ratio: 1;
    border: 1px solid var(--border-color-primary);
    border-radius: 50%;
    background: var(--button-secondary-background-fill);
    color: var(--button-secondary-text-color);
    font-weight: 600;
    cursor: pointer;
}
#review-actions { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); align-items: center; }
@media (max-width: 400px) {
    #review-actions {
        grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.4fr) minmax(0, 1.3fr);
        gap: 0.375rem;
    }
    #review-actions :is(button, label) { padding-inline: 0.375rem; }
}
.review-text textarea { font-size: 1rem; line-height: 1.5; }
.autofit-text textarea { overflow-wrap: anywhere; }
@supports (field-sizing: content) {
    .autofit-text textarea {
        field-sizing: content;
        width: 100%;
        height: auto !important;
        overflow-y: hidden !important;
    }
}

html:has(#open-evaluation-guide) { scrollbar-gutter: stable; }
html:has(#evaluation-guide[open]) { overflow: hidden; }
#guide-host { position: absolute; pointer-events: none; }
#guide-content { display: none; }
#evaluation-guide {
    position: fixed;
    pointer-events: auto;
    inset: 50% auto auto 50%;
    margin: 0;
    transform: translate(-50%, -50%);
    width: min(48rem, calc(100% - 2rem));
    max-height: calc(100vh - 2rem);
    max-height: calc(100dvh - 2rem);
    padding: 0;
    color: var(--body-text-color);
    background: var(--background-fill-primary);
    border: 1px solid var(--border-color-primary);
    border-radius: var(--block-radius);
}
#evaluation-guide[open] { display: flex; flex-direction: column; }
#evaluation-guide::backdrop { background: rgb(15 23 42 / 0.5); }
#evaluation-guide header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 1rem;
    border-bottom: 1px solid var(--border-color-primary);
}
#evaluation-guide h2 { margin: 0; font-size: inherit; }
#evaluation-guide button {
    padding: var(--button-small-padding);
    border-radius: var(--button-small-radius);
    background: var(--button-secondary-background-fill);
    color: var(--button-secondary-text-color);
    cursor: pointer;
}
#evaluation-guide #guide-content {
    display: block;
    min-height: 0;
    overflow: auto;
    overscroll-behavior: contain;
    padding: 1rem;
}
"""

# Keep the guide rendered by Gradio Markdown and use the native modal for focus and Escape.
GUIDE_BUTTON_JS = """
element.querySelector("button").addEventListener("click", () => {
    const root = element.getRootNode();
    const dialog = root.querySelector("#evaluation-guide");
    const content = root.querySelector("#guide-content");
    if (!dialog.contains(content)) dialog.append(content);
    dialog.showModal();
});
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
            gr.Markdown("# LQM-VI", elem_id="page-title")
            self.open_guide = gr.HTML(
                """
                <div class="guide-trigger">
                    <span>Hướng dẫn đánh giá</span>
                    <button type="button" aria-label="Mở hướng dẫn đánh giá"
                            aria-haspopup="dialog" aria-controls="evaluation-guide">i</button>
                </div>
                """,
                js_on_load=GUIDE_BUTTON_JS,
                apply_default_css=False,
                scale=0,
                min_width=0,
                visible=False,
                elem_id="open-evaluation-guide",
            )
        with gr.Row(elem_id="evaluator-form") as self.identity:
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
        with gr.HTML(
            html_template="""
            <dialog id="evaluation-guide" aria-labelledby="guide-title">
                <header>
                    <h2 id="guide-title">Hướng dẫn đánh giá</h2>
                    <form method="dialog"><button autofocus>Đóng</button></form>
                </header>
            </dialog>
            @children
            """,
            js_on_load=None,
            elem_id="guide-host",
        ):
            gr.Markdown(guide(), elem_id="guide-content")
        with gr.Column(visible=False, min_width=0) as self.review:
            self.model = gr.HTML(elem_id="model")
            self.context = gr.Textbox(
                label="Ngữ cảnh",
                interactive=False,
                elem_classes=["review-text", "autofit-text"],
            )
            self.source = gr.Textbox(
                label="Câu nguồn",
                interactive=True,
                elem_classes=["review-text", "autofit-text", "selectable"],
            )
            self.target = gr.Textbox(
                label="Bản dịch cần đánh giá",
                interactive=True,
                elem_classes=["review-text", "autofit-text", "selectable"],
            )
            self.selected = gr.Textbox(
                label="Vùng văn bản đã chọn",
                interactive=False,
                elem_classes="autofit-text",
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
            self.note = gr.Textbox(
                label="Ghi chú", visible=False, elem_classes="autofit-text"
            )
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
            with gr.Row(elem_id="review-actions"):
                self.skip = gr.Button("Bỏ qua", size="md", min_width=0)
                self.no_errors = gr.Checkbox(
                    value=False, label="Không có lỗi", container=False, min_width=0
                )
                self.save = gr.Button(
                    "Lưu đánh giá", variant="primary", size="md", min_width=0
                )
            self.save_feedback = gr.Markdown(visible=False)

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
            self.no_errors,
            self.save_feedback,
        ]
        self.outputs = [
            self.session,
            self.notice,
            self.open_guide,
            self.review,
            self.model,
            self.context,
            self.source,
            self.target,
            self.add,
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
    return [
        state,
        gr.update(value=notice, visible=bool(notice)),
        gr.update(visible=bool(row)),
        gr.update(visible=bool(row)),
        model,
        gr.update(value=context, visible=bool(context.strip())),
        row.get("source", ""),
        row.get("translation", ""),
        gr.update(interactive=True),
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
        gr.update(value=False, interactive=not errors),
        gr.update(visible=False),
    )


def guide_rule(rule, names):
    heading, instruction = rule.split(". ", 1)
    instruction = re.sub(
        r"\b[A-Z]{3}\d{0,2}\b",
        lambda match: f"**{names[match[0]]}**" if match[0] in names else match[0],
        instruction,
    )
    return f"**{names[heading]}**. {instruction}" if heading in names else instruction


def guide():
    # Quy trình và mức độ dựa trên tài liệu nghiên cứu, mục 5.5.3–5.5.7.
    sections = [
        """
**Quy trình**

1. Đọc câu nguồn, bản dịch cần đánh giá và ngữ cảnh nếu có. Bỏ qua các biến thể tiếng Việt hợp lệ.
2. Bôi đen từ hoặc cụm từ có lỗi trên bản dịch. Với lỗi bỏ sót, bôi đen phần bị thiếu trên câu nguồn. Nếu lỗi ảnh hưởng toàn câu, bôi đen toàn bộ câu tương ứng.
3. Chọn **Nhóm lỗi (Category)** để xác định nhóm ngôn ngữ học, rồi chọn **Loại lỗi (Error Type)** trong nhóm đó. Chọn **Phân loại chi tiết (Subcategory)** nếu loại lỗi có nhãn con, sau đó chọn mức độ theo ảnh hưởng thực tế.
4. Bấm **Thêm lỗi** cho từng lỗi độc lập. Muốn sửa một lỗi đã thêm, hãy xóa rồi thêm lại.
5. Nếu không ghi nhận nhãn lỗi, hãy đánh dấu **Không có lỗi** trước khi bấm **Lưu đánh giá**. Bấm **Bỏ qua** để chuyển bản dịch mà không lưu.

**Mức độ**

- **Minor** — Ảnh hưởng hạn chế.
- **Major** — Ảnh hưởng đáng kể đến nội dung hoặc khả năng sử dụng bản dịch.
- **Critical** — Gây sai lệch nghiêm trọng hoặc phá vỡ mục đích giao tiếp chính.

**Cách lưu đánh giá**

- **Có lỗi** — Có ít nhất một nhãn lỗi xác định, kể cả **Lỗi ngoài bộ nhãn**.
- **Không có lỗi** — Danh sách nhãn trống và đã đánh dấu ô **Không có lỗi**.
- **Không chắc chắn** — Danh sách chỉ có nhãn **Chưa đủ căn cứ xác định lỗi**. Kết quả được lưu riêng.

**Định nghĩa và ví dụ**
""".strip()
    ]
    names = {code: category["name_vi"] for code, category in CATEGORIES.items()}
    for category in CATEGORIES.values():
        sections.append(f"**{category['name_vi']}**")
        for error_type in category["types"]:
            labels = error_type.get("subcategories")
            if labels:
                sections.append(f"*{error_type['name_vi']}*")
            entries = []
            for label in labels or [error_type]:
                name = label["name_vi"]
                names[label["code"]] = name
                entries.append(
                    f"- **{name}**. {label['definition']} Ví dụ {label['example']}"
                )
            sections.append("\n".join(entries))
    sections.append(
        "**Phân biệt các nhãn dễ nhầm**\n\n"
        + "\n".join(f"- {guide_rule(rule, names)}" for rule in TAXONOMY["rules"])
    )
    return "\n\n".join(sections)
