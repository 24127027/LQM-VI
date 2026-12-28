"""Verify Kaggle decisions, select the official splits and freeze one dataset version."""

import argparse
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from pipeline import (
    DEFAULT_DATA, DEFAULT_REPORTS, DOMAINS, FORMAT_VERSION, SPLITS, TARGET, DuplicateIndex,
    allocate, digest, file_hash, read_json, read_jsonl, split_rows, write_json, write_jsonl,
)
from reporting import describe, save_report
from validation import load_pool, outcome_report, run_id, verify_record


def load_decisions(directory, rows, pool_hash):
    config = read_json(directory / "validation_config.json")
    if config["pool_manifest_sha256"] != pool_hash:
        raise ValueError("Kaggle output belongs to a different candidate bundle.")
    status = read_json(directory / "validation_status.json")
    if status["run_id"] != run_id(config):
        raise ValueError("Kaggle status and inference configuration disagree.")
    by_id = {row["sample_id"]: row for row in rows}
    records = {}
    hashes = {}
    for filename, accepted in (("validated_candidates.jsonl", True), ("rejected_candidates.jsonl", False)):
        path = directory / filename
        hashes[filename] = file_hash(path)
        for record in read_jsonl(path):
            sample_id = record["sample_id"]
            if sample_id not in by_id or sample_id in records or (record["status"] == "accepted") != accepted:
                raise ValueError(f"Misfiled, unknown or duplicated Kaggle decision: {sample_id}")
            verify_record(by_id[sample_id], record, config)
            records[sample_id] = record
    selected = sum(record["status"] == "accepted" for record in records.values())
    if len(records) != status["processed"] or selected != status["accepted"]:
        raise ValueError("Kaggle decision files disagree with the recorded totals.")
    return config, records, hashes, status


def verify_splits(splits, config):
    from collections import Counter

    docs = set()
    ids = set()
    duplicates = DuplicateIndex(config["near_duplicate_threshold"])
    for split, rows in splits.items():
        if Counter(row["domain"] for row in rows) != {domain: SPLITS[split] for domain in DOMAINS}:
            raise ValueError(f"Invalid {split} counts")
        for row in rows:
            doc_id, sample_id = row["document_id"], row["sample_id"]
            if doc_id in docs or sample_id in ids or duplicates.add(row["source_en"]):
                raise ValueError(f"Repeated document, sample or source: {sample_id}")
            docs.add(doc_id)
            ids.add(sample_id)


def freeze(final, split_data, documents, metadata):
    final.parent.mkdir(parents=True, exist_ok=True)
    lock = final.with_name(f".{final.name}.lock")
    lock.mkdir()
    try:
        if final.exists():
            raise FileExistsError(f"{final} is already frozen. Choose a new --version.")
        with TemporaryDirectory(prefix=f".{final.name}-", dir=final.parent) as workspace:
            staged = Path(workspace) / final.name
            staged.mkdir()
            for split, rows in split_data.items():
                write_jsonl(staged / f"{split}.jsonl", (
                    {**row, "split": split, "reference_vi": None,
                     "original_text": documents[row["document_id"]]["original_text"]}
                    for row in rows
                ))
            hashes = {f"{split}.jsonl": file_hash(staged / f"{split}.jsonl") for split in SPLITS}
            write_json(staged / "manifest.json", {**metadata, "files": hashes, "dataset_sha256": digest(hashes)})
            staged.rename(final)
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--validated-dir", type=Path)
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.version):
        parser.error("--version must be a single version name")
    final = args.data_dir / "final" / args.version
    if final.exists():
        parser.exit(1, f"{final} is already frozen. Choose a new --version.\n")
    root = args.data_dir / "candidates" / "kaggle_dataset"
    validated = args.validated_dir or args.data_dir / "validated"
    pool, pool_hash, rows, documents = load_pool(root)
    inference, records, hashes, status = load_decisions(validated, rows, pool_hash)
    seed = pool["config"]["seed"]
    if inference["sampling_seed"] != seed:
        raise ValueError("Kaggle and local sampling seeds do not match.")
    accepted = [
        {**row, "judge": records[row["sample_id"]]["judge"]}
        for row in rows if row["sample_id"] in records and records[row["sample_id"]]["status"] == "accepted"
    ]
    selection, info = allocate(accepted, seed)
    splits = split_rows(selection)
    report = {
        "collection": pool["collection"], "rejections": pool["preparation"]["rejections"],
        "processing": outcome_report(rows, records), "quota": info,
        "stages": {"candidate_pool": describe(rows), "validated_pool": describe(accepted),
                   **{split: describe(selected) for split, selected in splits.items()}},
    }
    save_report(args.reports_dir, f"sampling_{args.version}", report)
    if any(any(group["shortage"].values()) for group in info.values()):
        parser.exit(2, f"Insufficient validated samples. See {args.reports_dir / ('sampling_' + args.version + '.json')}.\n")
    if status["stop"] != "no_further_quota_improvement":
        parser.exit(2, "Kaggle validation is incomplete. Resume the notebook before freezing.\n")
    verify_splits(splits, pool["config"])
    freeze(final, splits, documents, {
        "dataset_version": args.version, "format": FORMAT_VERSION, "seed": seed,
        "sizes": {split: len(data) for split, data in splits.items()},
        "preparation": pool["config"], "collection": pool["collection"], "licenses": pool["licenses"],
        "validation": inference, "validation_run_id": run_id(inference), "decisions_sha256": hashes,
        "natural_target_per_domain": {"/".join(cell): quantity for cell, quantity in TARGET.items()},
        "sampling": info, "pool_manifest_sha256": pool_hash,
    })
    print(f"Frozen {sum(map(len, splits.values()))} samples -> {final}")


if __name__ == "__main__":
    main()
