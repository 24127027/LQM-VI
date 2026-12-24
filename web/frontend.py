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
#guide-tabs { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1rem; }
#evaluation-guide [role=tab][aria-selected=true] {
    background: var(--button-primary-background-fill);
    color: var(--button-primary-text-color);
}
#guide-category-select {
    display: block;
    max-width: 100%;
    padding: 0.5rem;
    margin-block: 0.375rem 1rem;
    font: inherit;
    color: inherit;
    background: var(--input-background-fill);
    border: 1px solid var(--border-color-primary);
    border-radius: var(--block-radius);
}
.guide-copy {
    font-family: var(--font);
    font-size: var(--body-text-size);
    line-height: 1.4;
    overflow-wrap: anywhere;
}
.guide-copy :is(h3, h4, p, ul, ol) { margin-block: 0 0.5rem; }
.guide-copy :is(h3, h4) { font-size: inherit; font-weight: 700; }
.guide-copy p { line-height: 1.625; }
.guide-copy summary { cursor: pointer; font-weight: 600; }
.guide-copy ul, .guide-copy ol { padding-inline-start: 1.4rem; }
.guide-copy li + li { margin-top: 0.25rem; }
.guide-copy section + section { margin-top: 1rem; }
.guide-label { border-top: 1px solid var(--border-color-primary); padding-top: 0.75rem; }
.guide-example { list-style: none; padding-inline-start: 0 !important; }
.guide-example mark { color: inherit; background: transparent; font-weight: 700; }
.guide-example mark.is-error { text-decoration: underline wavy; text-underline-offset: 0.2em; }
.guide-example mark.is-correction { text-decoration: underline; text-underline-offset: 0.2em; }
"""

GUIDE_BUTTON_JS = """
element.querySelector("button").addEventListener("click", () => {
    element.getRootNode().querySelector("#evaluation-guide").showModal();
});
"""

GUIDE_NAVIGATION_JS = """
const tabs = [...element.querySelectorAll('[role="tab"]')];
for (const [index, tab] of tabs.entries()) {
    tab.addEventListener("click", () => {
        for (const item of tabs) {
            const active = item === tab;
            item.setAttribute("aria-selected", active);
            item.tabIndex = active ? 0 : -1;
            element.querySelector(`#${item.getAttribute("aria-controls")}`).hidden = !active;
        }
    });
    tab.addEventListener("keydown", (event) => {
        const next = {
            ArrowLeft: (index + tabs.length - 1) % tabs.length,
            ArrowRight: (index + 1) % tabs.length,
            Home: 0,
            End: tabs.length - 1,
        }[event.key];
        if (next === undefined) return;
        event.preventDefault();
        tabs[next].click();
        tabs[next].focus();
    });
}
const picker = element.querySelector("#guide-category-select");
picker.addEventListener("change", () => {
    for (const section of element.querySelectorAll("[data-guide-category]")) {
        section.hidden = section.dataset.guideCategory !== picker.value;
    }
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
        gr.HTML(
            guide(),
            js_on_load=GUIDE_NAVIGATION_JS,
            apply_default_css=False,
            elem_id="guide-host",
        )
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
                placeholder="Bôi đen trên câu nguồn hoặc bản dịch",
            )
            with gr.Row():
                self.category = gr.Dropdown(
                    label="Nhóm lỗi", choices=options(CATEGORIES.values())
                )
                self.error_type = gr.Dropdown(label="Loại lỗi", visible=False)
                self.subcategory = gr.Dropdown(
                    label="Phân loại chi tiết", visible=False
                )
                self.severity = gr.Dropdown(
                    label="Mức độ", choices=SEVERITIES, interactive=False
                )
            self.label_guide = gr.HTML(visible=False, apply_default_css=False)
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
                headers=["Vùng văn bản", "Nhãn lỗi", "Mức độ", "Ghi chú"],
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
            self.label_guide,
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


def options(entries):
    return [(item["name_vi"], item["code"]) for item in entries]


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
    error_type = types[0]["code"] if len(types) == 1 else None
    return gr.update(
        choices=options(types), value=error_type, visible=len(types) > 1
    ), *type_values(category, error_type)


def type_values(category, error_type):
    subs = subcategories_for(category, error_type)
    subcategory = subs[0]["code"] if len(subs) == 1 else None
    return gr.update(
        choices=options(subs), value=subcategory, visible=len(subs) > 1
    ), *label_values(category, error_type, subcategory)


def label_values(category, error_type, subcategory):
    label = resolve_label(category, error_type, subcategory)
    code = label["code"] if label else None
    guidance = selection_guide(category, error_type, label)
    return (
        gr.update(value=None, interactive=label is not None),
        gr.update(
            value="",
            visible=code in {"OTHER", "UNCERTAIN"},
            label="Mô tả lỗi" if code == "OTHER" else "Ghi chú",
        ),
        gr.update(value=guidance, visible=bool(guidance)),
    )


def reset_form():
    return "", None, *category_values(None)


def error_values(errors):
    rows = [
        [
            f"{SCOPES[error['scope']]} · {error['text']}",
            LABEL_NAMES.get(error["code"], "Nhãn cũ"),
            error["severity"],
            error["note"],
        ]
        for error in errors
    ]
    choices = [
        f"{i}. {LABEL_NAMES.get(error['code'], 'Nhãn cũ')} · "
        f"{SCOPES[error['scope']]} · {error['text'][:55]}"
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


LABEL_NAMES = {
    label["code"]: label["name_vi"]
    for category in CATEGORIES.values()
    for kind in category["types"]
    for label in kind.get("subcategories", [kind])
}
RULE_NAMES = LABEL_NAMES | {code: item["name_vi"] for code, item in CATEGORIES.items()}


def related_rules(codes, collapsed=False):
    rules = []
    for rule in TAXONOMY["rules"]:
        references, instruction = rule.split(". ", 1)
        references = references.replace("ORT03–05", "ORT03 / ORT04 / ORT05").split(
            " / "
        )
        if not codes.intersection(references):
            continue
        heading = " / ".join(escape(RULE_NAMES[code]) for code in references)
        instruction = re.sub(
            r"\b[A-Z]{3}\d{0,2}\b",
            lambda match: escape(RULE_NAMES.get(match[0], match[0])),
            escape(instruction),
        ).replace("severity", "mức độ")
        rules.append(f"<li><strong>{heading}</strong>. {instruction}</li>")
    if not rules:
        return ""
    title = "Phân biệt với nhãn dễ nhầm"
    items = f"<ul>{''.join(rules)}</ul>"
    if collapsed:
        return f"<details><summary>{title}</summary>{items}</details>"
    return f"<p><strong>{title}</strong></p>{items}"


def label_guide(label, heading="h4"):
    example = label["example"]
    code = label["code"]
    incorrect = "Bản dịch đang đánh giá" if code == "UNCERTAIN" else "Bản dịch mắc lỗi"
    correct = "Cách dịch tùy ngữ cảnh" if code == "UNCERTAIN" else "Bản dịch phù hợp"
    fields = [
        ("Ngữ cảnh hoặc quy ước", "context", ""),
        ("Câu nguồn", "source", ""),
        (incorrect, "incorrect", "is-error" if code != "UNCERTAIN" else ""),
        (correct, "correct", "is-correction"),
    ]
    rows = []
    for title, key, style in fields:
        if key in example:
            value = re.sub(
                r"\*\*(.+?)\*\*",
                lambda match, style=style: f'<mark class="{style}">{match[1]}</mark>',
                escape(example[key]),
            )
            rows.append(f"<li><strong>{title}:</strong> {value}</li>")
    distinction = label.get("distinction")
    extra = f"<p>{escape(distinction)}</p>" if distinction else ""
    return (
        f"<{heading}>{escape(label['name_vi'])}</{heading}>"
        f"<p>{escape(label['definition'])}</p>"
        f'<ul class="guide-example">{"".join(rows)}</ul>'
        f"{extra}{related_rules({code})}"
    )


def selection_guide(category, error_type, label):
    if label:
        return f'<div class="guide-copy">{label_guide(label)}</div>'
    if category not in CATEGORIES:
        return ""
    group = CATEGORIES[category]
    kinds = types_for(category)
    kind = next((item for item in kinds if item["code"] == error_type), None)
    entries = [kind] if kind else kinds
    codes = {
        item["code"]
        for entry in entries
        for item in entry.get("subcategories", [entry])
    }
    if not kind or len(kinds) == 1:
        summary = f"<p><strong>{escape(group['name_vi'])}</strong>. {escape(group['summary'])}</p>"
    else:
        summary = ""
    if kind:
        summary += f"<p><strong>{escape(kind['name_vi'])}</strong>. {escape(kind['summary'])}</p>"
    else:
        codes.add(category)
    return (
        f'<div class="guide-copy">{summary}{related_rules(codes, collapsed=True)}</div>'
    )


def guide():
    choices = []
    groups = []
    for index, (category, group) in enumerate(CATEGORIES.items()):
        name = escape(group["name_vi"])
        choices.append(f'<option value="{category}">{name}</option>')
        hidden = " hidden" if index else ""
        groups.append(f'<section data-guide-category="{category}"{hidden}>')
        groups.append(f"<p>{escape(group['summary'])}</p>")
        groups.append(related_rules({category}))
        for kind in group["types"]:
            if children := kind.get("subcategories"):
                groups.append(f"<section><h3>{escape(kind['name_vi'])}</h3>")
                groups.append(f"<p>{escape(kind['summary'])}</p>")
                groups.extend(
                    f'<section class="guide-label">{label_guide(label)}</section>'
                    for label in children
                )
                groups.append("</section>")
            else:
                groups.append(
                    f'<section class="guide-label">{label_guide(kind, "h3")}</section>'
                )
        groups.append("</section>")
    return f"""
    <dialog id="evaluation-guide" aria-labelledby="guide-title">
        <header>
            <h2 id="guide-title">Hướng dẫn đánh giá</h2>
            <form method="dialog"><button autofocus>Đóng</button></form>
        </header>
        <div id="guide-content" class="guide-copy">
            <div id="guide-tabs" role="tablist" aria-label="Nội dung hướng dẫn">
                <button type="button" role="tab" id="guide-steps-tab" aria-selected="true"
                        aria-controls="guide-steps">Cách đánh giá</button>
                <button type="button" role="tab" id="guide-lookup-tab" aria-selected="false"
                        aria-controls="guide-lookup" tabindex="-1">Tra cứu loại lỗi</button>
            </div>
            <div id="guide-steps" role="tabpanel" aria-labelledby="guide-steps-tab" tabindex="0">
                <ol>
                    <li>Đọc câu nguồn, bản dịch và ngữ cảnh nếu có.</li>
                    <li>Bôi đen phần có lỗi trên bản dịch hoặc phần bị bỏ sót trên câu nguồn.</li>
                    <li>Chọn nhóm lỗi, loại lỗi, phân loại chi tiết nếu có và mức độ nghiêm trọng.
                        Nếu chỉ có một lựa chọn ở một cấp, hệ thống tự chọn cấp đó.</li>
                    <li>Bấm <strong>Thêm lỗi</strong>. Lặp lại nếu phát hiện lỗi khác.</li>
                    <li>Bấm <strong>Lưu đánh giá</strong> khi hoàn thành.</li>
                </ol>
                <h3>Mức độ nghiêm trọng</h3>
                <ul>
                    <li><strong>Minor</strong> — Lỗi nhỏ, ảnh hưởng hạn chế đến nội dung
                        hoặc khả năng sử dụng bản dịch.</li>
                    <li><strong>Major</strong> — Làm sai thông tin quan trọng hoặc ảnh hưởng đáng kể
                        đến khả năng hiểu và sử dụng bản dịch.</li>
                    <li><strong>Critical</strong> — Gây sai lệch nghiêm trọng ý nghĩa
                        hoặc phá vỡ mục đích giao tiếp chính.</li>
                </ul>
                <h3>Nguyên tắc ghi lỗi</h3>
                <ul>
                    <li>Chọn một nhãn phù hợp nhất cho mỗi lỗi độc lập. Không đánh dấu thêm hậu quả
                        của cùng một lỗi.</li>
                    <li>Chọn mức độ theo ảnh hưởng thực tế trong tình huống đang xét.</li>
                    <li>Chấp nhận các cách diễn đạt và biến thể vùng miền hợp lệ.</li>
                    <li>Với lỗi bỏ sót, ưu tiên bôi đen phần thông tin bị thiếu trên câu nguồn.
                        Có thể chọn vùng bản dịch gần vị trí thiếu nhất hoặc toàn bộ bản dịch
                        nếu không xác định được vị trí.</li>
                    <li>Chọn vùng câu nguồn cho <strong>Lỗi khác</strong> hoặc
                        <strong>Không chắc chắn</strong> nếu cần dẫn phần nguồn liên quan.</li>
                </ul>
                <h3>Khi không chọn được tiêu chí thông thường</h3>
                <ul>
                    <li><strong>Không có lỗi</strong> — Đánh dấu ô này rồi lưu nếu bản dịch đạt yêu cầu.</li>
                    <li><strong>Lỗi khác</strong> — Có lỗi rõ ràng nằm ngoài bộ tiêu chí. Chọn nhãn này,
                        mô tả vấn đề và thêm lỗi như bình thường.</li>
                    <li><strong>Không chắc chắn</strong> — Chưa đủ căn cứ để kết luận có lỗi gì.
                        Thêm nhãn này vào danh sách. Nếu danh sách chỉ có nhãn này,
                        kết quả được lưu ở trạng thái Không chắc chắn.</li>
                    <li><strong>Bỏ qua</strong> — Chuyển sang bản dịch tiếp theo mà không lưu lượt đánh giá.</li>
                </ul>
            </div>
            <div id="guide-lookup" role="tabpanel" aria-labelledby="guide-lookup-tab" hidden>
                <label for="guide-category-select">Nhóm lỗi</label>
                <select id="guide-category-select">{"".join(choices)}</select>
                {"".join(groups)}
            </div>
        </div>
    </dialog>
    """
