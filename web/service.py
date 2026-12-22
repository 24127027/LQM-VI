import random
from dataclasses import dataclass, field
from time import monotonic

from . import db
from .annotation import (
    SEVERITIES,
    TAXONOMY,
    resolve_label,
    selection_span,
    validate_error,
    validate_evaluation,
    whole_span,
)

MAX_EVALUATIONS = 3


class EvaluationUnavailable(ValueError):
    pass


@dataclass
class Draft:
    errors: list = field(default_factory=list)
    status: str | None = None
    seconds: float = 0


@dataclass
class Session:
    evaluator_id: int | None = None
    model: str | None = None
    row: dict | None = None
    drafts: dict = field(default_factory=dict)
    opened_at: float = 0
    span: dict | None = None
    editing: int | None = None

    @property
    def draft(self):
        return self.drafts[self.row["id"]]

    def require_sample(self):
        if self.evaluator_id is None or self.row is None:
            raise ValueError("Hãy nhập mã người đánh giá và chọn bản dịch.")


@dataclass
class Navigation:
    notice: str
    progress: int
    models: list[str]
    available_models: set[str]
    samples: list[dict]


def next_row(rows, current, direction):
    if not rows:
        return None
    if not current:
        return rows[0]
    key = (current["sample_id"], current["id"])
    if direction == "previous":
        return next(
            (row for row in reversed(rows) if (row["sample_id"], row["id"]) < key),
            rows[-1],
        )
    return next((row for row in rows if (row["sample_id"], row["id"]) > key), rows[0])


def navigate(state, action, choice=None, notice=""):
    if state.evaluator_id is None:
        progress, models, all_rows = 0, [], []
    else:
        progress, models, all_rows = db.catalog(state.evaluator_id, MAX_EVALUATIONS)
    current = state.row
    if current:
        state.draft.seconds += monotonic() - state.opened_at
    if action == "model" and choice in models:
        state.model = choice
    available_models = {row["model_code"] for row in all_rows}
    if state.model not in models or (
        action == "after_save" and state.model not in available_models
    ):
        state.model = next((code for code in models if code in available_models), None)
    rows = [row for row in all_rows if row["model_code"] == state.model]
    if action == "sample":
        chosen = next((row for row in rows if str(row["id"]) == choice), None)
        if chosen is None:
            notice = "Mẫu này đã hết lượt. Hãy chọn mẫu khác."
            chosen = next_row(rows, current, "next")
    elif action == "shuffle":
        alternatives = [
            row for row in rows if not current or row["id"] != current["id"]
        ]
        chosen = random.choice(alternatives or rows) if rows else None
    else:
        anchor = None if action in {"model", "login"} else current
        chosen = next_row(rows, anchor, action)
    state.row = db.get_translation(chosen["id"]) if chosen else None
    clear_form(state)
    if state.row:
        state.drafts.setdefault(state.row["id"], Draft())
        state.opened_at = monotonic()
    elif state.evaluator_id and not notice:
        notice = (
            "Model này đã hết mẫu khả dụng. Hãy chọn model khác."
            if all_rows
            else "Hiện không còn bản dịch khả dụng cho bạn."
        )
    return Navigation(notice, progress, models, available_models, rows)


def start(code):
    evaluator_id = db.sign_in(code) if code and code.strip() else None
    notice = (
        "Đã xác nhận mã người đánh giá."
        if evaluator_id
        else "Mã người đánh giá không hợp lệ."
    )
    state = Session(evaluator_id=evaluator_id)
    return state, navigate(state, "login", notice=notice)


def select_span(state, displayed, scope, offsets, text):
    state.require_sample()
    original = state.row["source" if scope == "source" else "translation"]
    if (displayed or "").replace("\r\n", "\n") != original.replace("\r\n", "\n"):
        return False
    span = selection_span(original, scope, offsets, text)
    if span is None:
        return False
    state.span = span
    return True


def select_whole(state):
    state.require_sample()
    state.span = whole_span(state.row["translation"])


def clear_form(state):
    state.span = state.editing = None


def add_tag(state, category, error_type, subcategory, severity, note):
    state.require_sample()
    if not state.span:
        raise ValueError("Hãy chọn một vùng văn bản hoặc chọn toàn câu.")
    label = resolve_label(category, error_type, subcategory)
    if not label or severity not in SEVERITIES:
        raise ValueError("Hãy chọn đầy đủ nhãn và mức độ lỗi.")
    error = {
        **state.span,
        "category": category,
        "error_type": error_type,
        "subcategory": subcategory,
        "code": label["code"],
        "severity": severity,
        "note": (note or "").strip(),
    }
    validate_error(error, state.row)
    errors = state.draft.errors
    fields = ("code", "scope", "start", "end")
    for i, current in enumerate(errors):
        if i != state.editing and all(current[key] == error[key] for key in fields):
            raise ValueError("Nhãn này đã được thêm cho cùng một vùng.")
    if state.editing is None:
        errors.append(error)
    else:
        errors[state.editing] = error
    clear_form(state)


def tag_index(state, index):
    state.require_sample()
    if type(index) is not int or not 0 <= index < len(state.draft.errors):
        raise ValueError("Hãy chọn một lỗi trong danh sách.")
    return index


def edit_tag(state, index):
    state.editing = tag_index(state, index)
    error = state.draft.errors[state.editing]
    state.span = {key: error[key] for key in ("scope", "start", "end", "text")}
    return error


def delete_tag(state, index):
    index = tag_index(state, index)
    state.draft.errors.pop(index)
    clear_form(state)


def change_status(state, value):
    state.require_sample()
    state.draft.status = value


def save_evaluation(evaluator_id, translation_id, status, errors, duration):
    with db.evaluation_transaction() as conn:
        row = db.lock_translation(conn, translation_id)
        if not db.lock_evaluator(conn, evaluator_id):
            raise ValueError("Mã người đánh giá không còn hợp lệ.")
        if row is None:
            raise EvaluationUnavailable("Không tìm thấy bản dịch. Hãy chọn mẫu khác.")
        # Count after acquiring the lock so this statement sees earlier saves.
        counts = db.evaluation_counts(conn, evaluator_id, translation_id)
        if counts["already_saved"]:
            raise EvaluationUnavailable("Bạn đã đánh giá bản dịch này.")
        if counts["total"] >= MAX_EVALUATIONS:
            raise EvaluationUnavailable("Bản dịch vừa đủ ba lượt. Hãy chọn mẫu khác.")
        validate_evaluation(status, errors, row)
        db.insert_evaluation(
            conn,
            evaluator_id,
            translation_id,
            status,
            errors,
            duration,
            TAXONOMY["version"],
        )


def save_current(state, status):
    state.require_sample()
    if state.editing is not None:
        raise ValueError("Hãy cập nhật hoặc hủy chỉnh sửa lỗi đang mở trước khi lưu.")
    draft = state.draft
    duration = round(draft.seconds + monotonic() - state.opened_at)
    previous_id = state.row["id"]
    try:
        save_evaluation(state.evaluator_id, previous_id, status, draft.errors, duration)
    except EvaluationUnavailable as error:
        notice = str(error)
    else:
        notice = "Đã lưu đánh giá."
    navigation = navigate(state, "after_save", notice=notice)
    state.drafts.pop(previous_id, None)
    return navigation
