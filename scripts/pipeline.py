"""Shared file formats and deterministic sampling, also used on Kaggle."""

from collections import Counter, defaultdict, deque
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import re

DOMAINS = ("instructions", "dialogue")
LENGTHS = ("short", "medium", "long")
FREQUENCIES = ("common", "medium", "rare")
CELLS = tuple(product(LENGTHS, FREQUENCIES))
TARGET = dict(zip(CELLS, (7, 10, 7, 10, 12, 10, 7, 10, 7), strict=True))
SPLITS = {"natural": 80, "development": 5, "reserve": 20}
DEFAULT_DATA = Path("data")
DEFAULT_REPORTS = Path("reports")
FORMAT_VERSION = 2


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()


def digest(value):
    return sha256(json_bytes(value)).hexdigest()


def file_hash(path):
    checksum = sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    formatted = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temporary.write_text(formatted, encoding="utf-8", newline="\n")
    temporary.replace(path)


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as file:
        for row in rows:
            file.write((json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))
    temporary.replace(path)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                yield json.loads(line)


def document_id(domain, provenance):
    if domain == "instructions":
        return f"INS-{provenance['page_id']}"
    split = provenance["original_split"]
    original_id = provenance["original_id"]
    match = re.fullmatch(rf"{split}_(\d+)", original_id)
    if not match:
        raise ValueError(f"Unexpected DialogSum ID {original_id!r} in split {split!r}.")
    return f"DLG-{split.upper()}-{int(match[1]):06d}"


def sample_id(doc_id, unit):
    location = f"B{unit['block'] + 1:03d}" if "block" in unit else f"T{unit['turn'] + 1:03d}"
    sentence = f"-S{unit['sentence'] + 1:02d}" if "sentence" in unit else ""
    return f"{doc_id}-{location}{sentence}"


def normalize(text):
    import unicodedata

    return " ".join(unicodedata.normalize("NFC", text).split())


def words(text):
    return re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\d+(?:[.,]\d+)*", text)


class DuplicateIndex:
    """Exact word sequence and indexed word-trigram Jaccard."""

    def __init__(self, threshold):
        self.threshold = threshold
        self.exact = set()
        self.trigrams = []
        self.postings = defaultdict(list)

    def add(self, text):
        key = tuple(word.casefold().replace("’", "'") for word in words(text))
        if key in self.exact:
            return "exact_duplicate"
        if len(key) >= 5:
            grams = set(zip(key, key[1:], key[2:]))
            hits = Counter(index for gram in grams for index in self.postings[gram])
            if any(
                shared / (len(grams) + len(self.trigrams[index]) - shared) >= self.threshold
                for index, shared in hits.items()
            ):
                return "near_duplicate"
            for gram in grams:
                self.postings[gram].append(len(self.trigrams))
            self.trigrams.append(grams)
        self.exact.add(key)
        return None


def cell(row):
    features = row["features"]
    return features["length_bin"], features["frequency_bin"]


def interleave(groups):
    queues = deque(iter(group) for group in groups)
    while queues:
        group = queues.popleft()
        for row in group:
            yield row
            queues.append(group)
            break


def diverse_order(rows, seed):
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    topics = defaultdict(lambda: defaultdict(list))
    for row in shuffled:
        labels = row.get("judge") or {}
        key = (
            row["features"]["sentence_type"], row["features"]["syntax_complexity"],
            labels.get("register"), labels.get("context_dependency"),
        )
        topics[row["subtopic"]][key].append(row)
    ordered = list(interleave(interleave(groups.values()) for groups in topics.values()))
    ordered.sort(key=lambda row: row.get("provenance", {}).get("original_split") == "train")
    return ordered


def prioritize(rows, seed):
    """Alternate cells and topics, visiting one candidate per document first."""

    ordered = []
    for domain in DOMAINS:
        groups = defaultdict(list)
        for row in diverse_order((row for row in rows if row["domain"] == domain), seed):
            groups[cell(row)].append(row)
        first, rest = [], []
        seen = set()
        for row in interleave(groups.values()):
            (rest if row["document_id"] in seen else first).append(row)
            seen.add(row["document_id"])
        ordered.append(first + rest)
    return list(interleave(ordered))


def allocate(rows, seed, preferred_ids=None):
    """Match Natural cells to distinct documents, then fill shortages and other splits."""

    selection = {}
    info = {}
    for domain in DOMAINS:
        ranked = diverse_order((row for row in rows if row["domain"] == domain), seed)
        if preferred_ids is not None:
            ranked.sort(key=lambda row: row["sample_id"] not in preferred_ids)
        by_cell = {key: {} for key in CELLS}
        for row in ranked:
            if cell(row) in by_cell:
                by_cell[cell(row)].setdefault(row["document_id"], row)
        slots = [
            key for key in sorted(CELLS, key=lambda key: len(by_cell[key]) / TARGET[key])
            for _ in range(TARGET[key])
        ]
        assigned = {}
        owners = {}

        def match(slot, visited):
            for doc_id, row in by_cell[slots[slot]].items():
                if doc_id in visited:
                    continue
                visited.add(doc_id)
                if doc_id not in owners or match(owners[doc_id], visited):
                    owners[doc_id] = slot
                    assigned[slot] = row
                    return True
            return False

        for slot in range(len(slots)):
            match(slot, set())
        natural = list(assigned.values())
        substitutions = []
        for slot in (slot for slot in range(len(slots)) if slot not in assigned):
            wanted = slots[slot]
            remaining = [row for row in ranked if row["document_id"] not in owners and cell(row) in by_cell]
            if not remaining:
                break
            counts = Counter(map(cell, natural))

            def distance(row):
                actual = cell(row)
                axes = (LENGTHS, FREQUENCIES)
                gap = sum(abs(axis.index(a) - axis.index(b)) for axis, a, b in zip(axes, wanted, actual))
                return gap, counts[actual] - TARGET[actual]

            row = min(remaining, key=distance)
            natural.append(row)
            owners[row["document_id"]] = slot
            substitutions.append({"wanted": wanted, "actual": cell(row), "sample_id": row["sample_id"]})

        selection[domain] = {"natural": natural, "development": [], "reserve": []}
        for split in ("development", "reserve"):
            for row in ranked:
                if len(selection[domain][split]) == SPLITS[split]:
                    break
                if row["document_id"] not in owners:
                    selection[domain][split].append(row)
                    owners[row["document_id"]] = None
        counts = Counter(map(cell, natural))
        info[domain] = {
            "exact_matches": len(assigned),
            "natural_cells": {
                "/".join(key): {
                    "target": TARGET[key], "actual": counts[key], "delta": counts[key] - TARGET[key],
                    "target_percent": round(100 * TARGET[key] / SPLITS["natural"], 2),
                    "actual_percent": round(100 * counts[key] / len(natural), 2) if natural else 0,
                }
                for key in CELLS
            },
            "substitutions": substitutions,
            "shortage": {split: size - len(selection[domain][split]) for split, size in SPLITS.items()},
        }
    return selection, info


def split_rows(selection):
    return {split: [row for domain in DOMAINS for row in selection[domain][split]] for split in SPLITS}
