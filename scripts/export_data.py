import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from web.db import read_evaluations


def export_evaluations(output, summary_output):
    rows = read_evaluations()
    counts = Counter(row["evaluator_id"] for row in rows)
    usernames = {row["evaluator_id"]: row["username"] for row in rows}
    summary = {
        "participant_count": len(counts),
        "evaluation_count": len(rows),
        "participants": [
            {
                "evaluator_id": evaluator_id,
                "username": usernames[evaluator_id],
                "evaluation_count": count,
            }
            for evaluator_id, count in sorted(counts.items())
        ],
    }

    for path in (output, summary_output):
        if path.is_dir():
            raise IsADirectoryError(f"Đường dẫn tệp xuất là thư mục: {path}")

    with TemporaryDirectory(dir=output.parent) as temp_dir:
        details_path = Path(temp_dir) / "details.jsonl"
        summary_path = Path(temp_dir) / "summary.json"
        with details_path.open("w", encoding="utf-8", newline="\n") as details:
            for row in rows:
                record = {key: value for key, value in row.items() if key != "username"}
                record["created_at"] = row["created_at"].isoformat()
                details.write(json.dumps(record, ensure_ascii=False) + "\n")
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        details_path.replace(output)
        summary_path.replace(summary_output)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Xuất chi tiết lượt đánh giá và thống kê theo người chấm."
    )
    parser.add_argument("output", type=Path, help="Tệp đích, ghi đè nếu đã tồn tại.")
    args = parser.parse_args()
    summary_output = args.output.with_name(f"{args.output.stem}_summary.json")
    try:
        count = export_evaluations(args.output, summary_output)
    except OSError as error:
        parser.exit(1, f"{error}\n")
    print(f"Đã xuất {count} lượt đánh giá vào {args.output}.")
    print(f"Thống kê người chấm: {summary_output}")


if __name__ == "__main__":
    main()
