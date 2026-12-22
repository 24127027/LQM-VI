import json
import re
from pathlib import Path

TAXONOMY = json.loads(
    Path(__file__).with_name("taxonomy.json").read_text(encoding="utf-8")
)
CATEGORIES = {category["code"]: category for category in TAXONOMY["categories"]}
SEVERITIES = TAXONOMY["severities"]
STATUS = [
    ("Có lỗi", "has_errors"),
    ("Không có lỗi", "no_errors"),
    ("Không chắc chắn", "uncertain"),
]
SCOPES = {"source": "Câu nguồn", "target": "Bản dịch", "whole": "Toàn câu"}


def types_for(category):
    return CATEGORIES.get(category, {}).get("types", [])


def subcategories_for(category, error_type):
    for item in types_for(category):
        if item["code"] == error_type:
            return item.get("subcategories", [])
    return []


def resolve_label(category, error_type, subcategory):
    for item in types_for(category):
        if item["code"] != error_type:
            continue
        if not item.get("subcategories") and subcategory is None:
            return item
        for child in item.get("subcategories", []):
            if child["code"] == subcategory:
                return child
    return None


def selection_span(original, scope, offsets, selected_text):
    """Convert browser UTF-16 offsets into offsets in the original Python string."""
    if not isinstance(offsets, (list, tuple)) or len(offsets) != 2:
        return None
    start, end = offsets
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        return None
    browser = original.replace("\r\n", "\n").replace("\r", "\n")
    utf16 = browser.encode("utf-16-le")
    if 2 * end > len(utf16):
        return None
    try:
        before = utf16[: 2 * start].decode("utf-16-le")
        selection = utf16[2 * start : 2 * end].decode("utf-16-le")
    except UnicodeDecodeError:
        return None
    if selection != selected_text or not selection.strip():
        return None
    start = len(before)
    end = start + len(selection)
    if "\r\n" in original:
        boundaries = [0] + [
            m.end() for m in re.finditer(r"\r\n|.", original, re.DOTALL)
        ]
        start, end = boundaries[start], boundaries[end]
    return {"scope": scope, "start": start, "end": end, "text": original[start:end]}


def whole_span(text):
    return {"scope": "whole", "start": 0, "end": len(text), "text": text}


def validate_error(error, row):
    label = resolve_label(error["category"], error["error_type"], error["subcategory"])
    if (
        not label
        or label["code"] != error["code"]
        or error["severity"] not in SEVERITIES
    ):
        raise ValueError("Hãy chọn đầy đủ nhãn và mức độ lỗi.")
    code, scope, start, end = (error[k] for k in ("code", "scope", "start", "end"))
    if code == "OTHER" and not error["note"].strip():
        raise ValueError("Hãy mô tả lỗi khi dùng Other/Unmapped.")
    if scope not in SCOPES:
        raise ValueError("Phạm vi lỗi không hợp lệ.")
    if code == "SEM11" and scope == "target":
        raise ValueError(
            "Với lỗi bỏ sót, hãy chọn vùng trên câu nguồn hoặc chọn toàn câu."
        )
    if scope == "source" and code not in {"SEM11", "OTHER", "UNCERTAIN"}:
        raise ValueError("Nhãn này cần một vùng trên bản dịch hoặc phạm vi toàn câu.")
    text = row["source"] if scope == "source" else row["translation"]
    if type(start) is not int or type(end) is not int:
        raise ValueError("Vị trí vùng lỗi không hợp lệ.")
    if scope == "whole":
        if (start, end) != (0, len(text)):
            raise ValueError("Phạm vi toàn câu không hợp lệ.")
    elif not 0 <= start < end <= len(text) or not text[start:end].strip():
        raise ValueError("Vùng lỗi nằm ngoài văn bản hoặc chỉ chứa khoảng trắng.")
    if text[start:end] != error["text"]:
        raise ValueError("Nội dung vùng lỗi không khớp văn bản gốc.")


def validate_evaluation(status, errors, row):
    if status not in {value for _, value in STATUS}:
        raise ValueError("Hãy chọn trạng thái đánh giá.")
    if status == "has_errors" and not any(
        error["code"] != "UNCERTAIN" for error in errors
    ):
        raise ValueError(
            "Trạng thái Có lỗi cần ít nhất một lỗi đã xác định hoặc Other/Unmapped."
        )
    if status == "no_errors" and errors:
        raise ValueError("Trạng thái Không có lỗi yêu cầu danh sách lỗi trống.")
    seen = set()
    for error in errors:
        validate_error(error, row)
        key = tuple(error[k] for k in ("code", "scope", "start", "end"))
        if key in seen:
            raise ValueError("Nhãn này đã được thêm cho cùng một vùng.")
        seen.add(key)
