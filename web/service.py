from dataclasses import dataclass, field
from time import monotonic

from . import db
from .annotation import resolve_label, selection_span, validate_error


@dataclass
class Session:
    evaluator_id: int
    row: dict | None = None
    errors: list[dict] = field(default_factory=list)
    span: dict | None = None
    opened_at: float = 0


def advance(state, notice=""):
    current_id = state.row["id"] if state.row else None
    state.row = db.random_translation(state.evaluator_id, current_id)
    state.errors.clear()
    state.span = None
    state.opened_at = monotonic()
    if state.row is None:
        notice = (notice + " Hiện không còn bản dịch khả dụng.").strip()
    return state, notice


def start(name):
    name = (name or "").strip()
    if not name:
        raise ValueError("Hãy nhập tên hoặc biệt danh.")
    return advance(Session(db.get_or_create_evaluator(name)))


def select_span(state, displayed, scope, offsets, text):
    original = state.row["source" if scope == "source" else "translation"]
    normalized = original.replace("\r\n", "\n").replace("\r", "\n")
    if (displayed or "").replace("\r\n", "\n").replace("\r", "\n") != normalized:
        return False
    span = selection_span(original, scope, offsets, text)
    if span is None:
        return False
    state.span = span
    return True


def add_error(state, category, error_type, subcategory, severity, note):
    if state.span is None:
        raise ValueError("Hãy bôi đen vùng văn bản cần ghi nhận.")
    label = resolve_label(category, error_type, subcategory)
    error = {
        **state.span,
        "category": category,
        "error_type": error_type,
        "subcategory": subcategory,
        "code": label["code"] if label else None,
        "severity": severity,
        "note": (note or "").strip(),
    }
    validate_error(error, state.row)
    key = ("code", "scope", "start", "end")
    if any(all(error[k] == saved[k] for k in key) for saved in state.errors):
        raise ValueError("Nhãn này đã được thêm cho cùng một vùng.")
    state.errors.append(error)
    state.span = None


def remove_error(state, index):
    if index is None or not 0 <= index < len(state.errors):
        raise ValueError("Hãy chọn một lỗi trong danh sách.")
    state.errors.pop(index)


def save_current(state, no_errors):
    if no_errors:
        if state.errors:
            raise ValueError("Bỏ chọn Không có lỗi khi đã ghi nhận nhãn lỗi.")
        status = "no_errors"
    elif not state.errors:
        raise ValueError("Hãy chọn Không có lỗi hoặc thêm nhãn lỗi trước khi lưu.")
    elif any(error["code"] != "UNCERTAIN" for error in state.errors):
        status = "has_errors"
    else:
        status = "uncertain"
    notice = db.save_evaluation(
        state.evaluator_id,
        state.row["id"],
        status,
        state.errors,
        round(monotonic() - state.opened_at),
    )
    return advance(state, notice)
