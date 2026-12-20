"""Distributions shared by local reports and Kaggle validation."""

from collections import Counter

from pipeline import CELLS, DOMAINS, write_json


def percentages(counts, total=None):
    total = sum(counts.values()) if total is None else total
    return {str(key): {"count": count, "percent": round(100 * count / total, 2) if total else 0}
            for key, count in sorted(counts.items())}


def describe(rows):
    result = {}
    for domain in DOMAINS:
        subset = [row for row in rows if row["domain"] == domain]
        counts = Counter(row["document_id"] for row in subset)
        total = len(subset)
        values = {}
        for field in ("length_bin", "length_detail", "frequency_bin", "syntax_complexity", "sentence_type"):
            values[field] = percentages(Counter(row["features"][field] for row in subset), total)
        matrix = Counter({"/".join(key): 0 for key in CELLS})
        for row in subset:
            feat = row["features"]
            matrix[f'{feat["length_bin"]}/{feat["frequency_bin"]}'] += 1
        values["length_frequency"] = percentages(matrix, total)
        for field in ("grammar", "entities", "quantities"):
            values[field] = percentages(
                Counter(label for row in subset for label in set(row["features"][field])), total
            )
        values["subtopic"] = percentages(Counter(row["subtopic"] for row in subset), total)
        values["samples_per_document"] = percentages(Counter(counts.values()), len(counts))
        judged = [row["judge"] for row in subset if row.get("judge")]
        for field in ("register", "relationship", "context_dependency"):
            values[field] = percentages(Counter(label[field] or "not_applicable" for label in judged), len(judged))
        values["phenomena"] = percentages(Counter(item for label in judged for item in label["phenomena"]), len(judged))
        result[domain] = {"samples": total, "documents": len(counts), "labeled": len(judged), "distributions": values}
    return result


def save_report(directory, name, report):
    write_json(directory / f"{name}.json", report)
    lines = [f"# {name}", "", "Tỷ lệ tính trên số mẫu của domain, trừ bảng số mẫu trên mỗi tài liệu.", ""]
    for stage, groups in report.get("stages", {}).items():
        lines.extend([f"## {stage}", ""])
        for domain, summary in groups.items():
            samples, docs = summary["samples"], summary["documents"]
            lines.extend([f"### {domain}", "", f"{samples} mẫu từ {docs} tài liệu.", ""])
            for feature, buckets in summary["distributions"].items():
                if not buckets:
                    continue
                lines.extend([f"#### {feature}", "", "| Nhóm | Số lượng | Tỷ lệ |", "|---|---:|---:|"])
                for key, value in buckets.items():
                    safe_key = key.replace("|", "\\|").replace("\n", " ")
                    lines.append(f'| {safe_key} | {value["count"]} | {value["percent"]:.2f}% |')
                lines.append("")
    for key in ("collection", "rejections", "processing", "quota"):
        if key in report:
            import json

            lines.extend([f"## {key}", "", "```json", json.dumps(report[key], ensure_ascii=False, indent=2), "```", ""])
    (directory / f"{name}.md").write_text("\n".join(lines), encoding="utf-8")
