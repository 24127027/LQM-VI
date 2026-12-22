import argparse
import json
import secrets
from pathlib import Path

from web import db


def read_rows(path):
    rows = {}
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
                key = row["id"]
                if not isinstance(key, str) or not key or key in rows:
                    raise ValueError("ID rỗng hoặc trùng.")
                rows[key] = row
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"{path}:{number}: {error}") from error
    return rows


def read_text(row, name, optional=False):
    text = row.get(name)
    if not isinstance(text, str) and not (optional and text is None):
        raise ValueError(f"{row['id']}: trường {name} phải là chuỗi.")
    return text


def load_translations(sources_dir, references_dir, translation_dirs, splits):
    records = {}
    for split in splits:
        sources = read_rows(sources_dir / f"{split}.jsonl")
        reference_path = references_dir / f"{split}.jsonl"
        references = read_rows(reference_path) if reference_path.exists() else {}
        if references.keys() - sources.keys():
            raise ValueError(
                f"{reference_path}: có ID tham chiếu không tồn tại trong dữ liệu nguồn."
            )
        for directory in translation_dirs:
            path = directory / f"{split}.jsonl"
            for row_id, row in read_rows(path).items():
                parts = row_id.split(":")
                if len(parts) != 3 or not all(parts):
                    raise ValueError(
                        f"{path}: ID phải có dạng sample_id:model:condition."
                    )
                sample_id, model, condition = parts
                if sample_id not in sources:
                    raise ValueError(
                        f"{path}: không tìm thấy câu nguồn cho {sample_id}."
                    )
                domain, separator, _ = sample_id.rpartition("-")
                if not separator or not domain:
                    raise ValueError(
                        f"{path}: không suy ra được domain từ {sample_id}."
                    )
                source = sources[sample_id]
                reference = references.get(sample_id)
                key = (split, sample_id, model, condition)
                if key in records:
                    raise ValueError(f"{path}: trùng bản dịch {row_id}.")
                records[key] = (
                    domain,
                    read_text(source, "source"),
                    read_text(source, "context", optional=True),
                    read_text(reference, "source", optional=True)
                    if reference
                    else None,
                    read_text(row, "hypothesis"),
                )
    return records


def import_translations(records):
    with db.import_transaction() as conn:
        aliases, existing, source_fields = {}, {}, {}
        for row in db.existing_translations(conn):
            sample = (row["split"], row["sample_id"])
            base = (row["domain"], row["source"], row["context"], row["reference"])
            source_fields[sample] = base
            existing[(*sample, row["model"], row["condition"])] = (
                *base,
                row["translation"],
            )
            aliases[row["model"]] = row["model_code"]

        new_models = sorted({key[2] for key in records} - aliases.keys())
        secrets.SystemRandom().shuffle(new_models)
        for model in new_models:
            aliases[model] = f"M{len(aliases) + 1:02}"

        inserts = []
        for key, fields in records.items():
            if key in existing:
                if existing[key] != fields:
                    raise ValueError(
                        f"Dữ liệu khác bản ghi đã import: {':'.join(key)}."
                    )
                continue
            split, sample_id, model, _ = key
            if source_fields.setdefault((split, sample_id), fields[:4]) != fields[:4]:
                raise ValueError(
                    f"Câu nguồn, context hoặc tham chiếu đã khác cho {split}:{sample_id}."
                )
            inserts.append((*key, *fields, aliases[model]))
        db.insert_translations(conn, inserts)
    return len(inserts)


def main():
    parser = argparse.ArgumentParser(
        description="Import bản dịch và dữ liệu nguồn LQM-VI."
    )
    parser.add_argument("--sources", type=Path, default=Path("data/dataset"))
    parser.add_argument("--references", type=Path, default=Path("data/reference"))
    parser.add_argument("--translation-dir", type=Path, action="append")
    parser.add_argument("--split", choices=("natural", "reserve"), action="append")
    args = parser.parse_args()
    try:
        records = load_translations(
            args.sources,
            args.references,
            args.translation_dir or [Path("data/translation")],
            list(dict.fromkeys(args.split or ["natural"])),
        )
        inserted = import_translations(records)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Đã thêm {inserted} bản dịch, {len(records) - inserted} bản dịch đã có.")


if __name__ == "__main__":
    main()
