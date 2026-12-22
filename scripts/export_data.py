import argparse
import json
from pathlib import Path

from web.db import read_evaluations


def export_evaluations(output):
    rows = read_evaluations()
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            row["created_at"] = row["created_at"].isoformat()
            row["translation_id"] = str(row["translation_id"])
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Xuất mỗi lượt đánh giá gốc thành một dòng JSONL với ID evaluator."
    )
    parser.add_argument("output", type=Path, help="Tệp đích mới, chưa tồn tại.")
    args = parser.parse_args()
    count = export_evaluations(args.output)
    print(f"Đã xuất {count} lượt đánh giá.")


if __name__ == "__main__":
    main()
