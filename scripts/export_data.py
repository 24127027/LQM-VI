import argparse
import json
from collections import Counter
from pathlib import Path

from web.db import read_evaluations


def export_evaluations(output, summary_output):
    rows = read_evaluations()
    counts = Counter(row["evaluator_id"] for row in rows)
    summary = {
        "participant_count": len(counts),
        "evaluation_count": len(rows),
        "participants": [
            {"evaluator_id": evaluator_id, "evaluation_count": count}
            for evaluator_id, count in sorted(counts.items())
        ],
    }

    created = []
    try:
        with output.open("x", encoding="utf-8", newline="\n") as details:
            created.append(output)
            with summary_output.open("x", encoding="utf-8", newline="\n") as stats:
                created.append(summary_output)
                for row in rows:
                    errors = [
                        {key: value for key, value in error.items() if key != "scope"}
                        for error in row["errors"]
                    ]
                    record = {**row, "errors": errors, "created_at": row["created_at"].isoformat()}
                    details.write(json.dumps(record, ensure_ascii=False) + "\n")
                json.dump(summary, stats, ensure_ascii=False, indent=2)
                stats.write("\n")
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return len(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Xuất chi tiết lượt đánh giá và thống kê theo người chấm."
    )
    parser.add_argument("output", type=Path, help="Tệp đích mới, chưa tồn tại.")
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
