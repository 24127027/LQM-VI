"""Clean and characterize the candidate pool on CPU, then build a Kaggle input."""

import argparse
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import re
import shutil

from langdetect import DetectorFactory, detect_langs
from langdetect.lang_detect_exception import LangDetectException
import requests
import spacy
from wordfreq import zipf_frequency

from pipeline import (
    DEFAULT_DATA, DEFAULT_REPORTS, DOMAINS, FORMAT_VERSION, DuplicateIndex, digest, document_id, file_hash,
    normalize, prioritize, read_json, read_jsonl, sample_id, words, write_json, write_jsonl,
)
from reporting import describe, percentages, save_report

SUBORDINATE = {"advcl", "acl", "relcl", "ccomp", "xcomp", "csubj", "csubjpass"}
CONDITIONAL = re.compile(r"\b(?:if|unless|provided that|as long as|in case|otherwise)\b", re.I)
BROKEN = re.compile(r"https?://|www\.|\[\[(?:File|Image|Category):|\{\{|\}\}|<\/?[a-z][^>]*>|\[edit\]|�", re.I)
TURN = re.compile(r"(?m)^\s*(#Person\d+#):[ \t]*")
MEASURES = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:%|°[CF]?|mm|cm|km|mg|kg|ml|mph|kph|"
    r"meters?|metres?|miles?|inches?|liters?|litres?|cups?|grams?|pounds?)(?!\w)", re.I,
)
TERMINAL = re.compile(r"""[.!?…]["'”’\)\]]*$""")
HARMONY_VOCAB = "o200k_base.tiktoken"
HARMONY_VOCAB_URL = f"https://openaipublic.blob.core.windows.net/encodings/{HARMONY_VOCAB}"
HARMONY_VOCAB_SHA256 = "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
BUNDLE_MODULES = ("pipeline.py", "reporting.py", "validation.py", "kaggle_runner.py")


def stage_harmony_vocab(raw, destination):
    cached = raw / HARMONY_VOCAB
    if not cached.exists():
        response = requests.get(HARMONY_VOCAB_URL, timeout=60)
        response.raise_for_status()
        temporary = cached.with_suffix(".tmp")
        temporary.write_bytes(response.content)
        if file_hash(temporary) != HARMONY_VOCAB_SHA256:
            temporary.unlink()
            raise ValueError("Downloaded Harmony vocabulary checksum mismatch.")
        temporary.replace(cached)
    if file_hash(cached) != HARMONY_VOCAB_SHA256:
        raise ValueError(f"Harmony vocabulary checksum mismatch: {cached}")
    shutil.copyfile(cached, destination / HARMONY_VOCAB)


def english(text, document=False):
    try:
        guesses = detect_langs(text)
    except LangDetectException:
        return False
    if document:
        return guesses[0].lang == "en" and guesses[0].prob >= 0.80
    return guesses[0].lang == "en" or guesses[0].prob < 0.85


def split_turns(dialogue):
    markers = list(TURN.finditer(dialogue))
    if not markers or dialogue[:markers[0].start()].strip():
        return []
    return [
        (match[1], dialogue[match.end():markers[index + 1].start() if index + 1 < len(markers) else len(dialogue)])
        for index, match in enumerate(markers)
    ]


def units(documents, config, rejected):
    seen_documents = set()
    for document in documents:
        domain = document["domain"]
        counts = rejected[domain]["documents"]
        original = (normalize(document["original_text"]) if domain == "dialogue"
                    else normalize(" ".join(block["text"] for block in document["blocks"])))
        fingerprint = (domain, digest(original.casefold()))
        if fingerprint in seen_documents:
            counts["duplicate_document_text"] += 1
            continue
        seen_documents.add(fingerprint)
        if domain == "dialogue":
            turns = split_turns(document["original_text"])
            texts = [normalize(text) for _, text in turns]
            if not turns:
                counts["invalid_dialogue_markers"] += 1
                continue
            if not english(" ".join(texts), document=True):
                counts["document_language"] += 1
                continue
            contexts = document["summaries"]
            summary = next((entry for entry in contexts
                            if entry["context_en"].strip()
                            and len(words(entry["context_en"])) <= config["max_context_words"]
                            and english(entry["context_en"], document=True)), None)
            if summary is None:
                turn_counts = rejected[domain]["turns_before_segmentation"]
                if not any(entry["context_en"].strip() for entry in contexts):
                    turn_counts["missing_context"] += len(turns)
                elif all(len(words(entry["context_en"])) > config["max_context_words"]
                         for entry in contexts if entry["context_en"].strip()):
                    turn_counts["context_too_long"] += len(turns)
                else:
                    turn_counts["context_language"] += len(turns)
                continue
            for index, (speaker, _) in enumerate(turns):
                yield texts[index], {
                    "document_id": document["document_id"], "domain": domain,
                    "context_en": summary["context_en"], "summary_field": summary["field"],
                    "subtopic": normalize(summary["subtopic"] or "unknown"),
                    "speaker": speaker, "unit": {"turn": index},
                }
        else:
            blocks = document["blocks"]
            texts = [normalize(block["text"]) for block in blocks]
            language_sample = " ".join(texts)[:6000]
            if len(words(language_sample)) < 4 or not english(language_sample, document=True):
                counts["document_language"] += 1
                continue
            for index, (block, text) in enumerate(zip(blocks, texts, strict=True)):
                yield text, {
                    "document_id": document["document_id"], "domain": domain,
                    "context_en": None, "subtopic": document["subtopic"],
                    "unit": {"block": index, "section": block["section"], "element": block["element"]},
                }


def percentile(values, ratio):
    ordered = sorted(values)
    position = (len(ordered) - 1) * ratio
    lower = int(position)
    return round(ordered[lower] + (position - lower) * (ordered[min(lower + 1, len(ordered) - 1)] - ordered[lower]), 4)


def features(doc, count, config):
    depth = max((sum(1 for _ in token.ancestors) for token in doc), default=0)
    deps = {token.dep_ for token in doc}
    subordinate = sum(token.dep_ in SUBORDINATE for token in doc)
    roots = [sentence.root for sentence in doc.sents]
    imperative = any(
        root.pos_ == "VERB" and root.tag_ == "VB"
        and not any(child.dep_ in {"nsubj", "nsubjpass", "csubj"} for child in root.children)
        for root in roots
    )
    text = doc.text
    terminal = text.rstrip('”’"\') ]')
    if len(roots) > 1:
        sentence_type = "multi_sentence"
    elif terminal.endswith("?"):
        sentence_type = "interrogative"
    elif imperative:
        sentence_type = "imperative"
    elif terminal.endswith("!"):
        sentence_type = "exclamative"
    elif any(token.pos_ in {"VERB", "AUX"} for token in doc):
        sentence_type = "declarative"
    else:
        sentence_type = "fragment"

    content = [
        token for token in doc
        if token.is_alpha and not token.is_stop and token.pos_ in {"NOUN", "VERB", "ADJ", "ADV"}
        and token.ent_type_ not in {"PERSON", "ORG", "GPE", "LOC", "FAC", "PRODUCT", "WORK_OF_ART",
                                   "LANGUAGE", "NORP", "EVENT"}
    ]
    frequencies = [{"word": token.text, "zipf": zipf_frequency(token.lower_, "en", wordlist="best")} for token in content]
    values = [entry["zipf"] for entry in frequencies]
    p20 = percentile(values, 0.20) if values else None
    if p20 is None:
        frequency = "unscored"
    elif p20 > config["common_zipf"]:
        frequency = "common"
    elif p20 > config["rare_zipf"]:
        frequency = "medium"
    else:
        frequency = "rare"
    entities = [{"text": entity.text, "label": entity.label_} for entity in doc.ents]
    expressions = [entity for entity in entities if entity["label"] in {
        "CARDINAL", "ORDINAL", "MONEY", "QUANTITY", "PERCENT", "DATE", "TIME",
    }]
    expressions.extend({"text": match[0], "label": "UNIT"} for match in MEASURES.finditer(text))
    if any(token.like_num for token in doc):
        expressions.extend({"text": token.text, "label": "NUMBER"} for token in doc
                           if token.like_num and not token.ent_type_)
    grammar = {
        "negation": "neg" in deps or any(token.lower_ in {"no", "never", "neither", "nor"} for token in doc),
        "condition": bool(CONDITIONAL.search(text)),
        "passive": bool(deps & {"auxpass", "nsubjpass", "csubjpass"}),
        "comparison": any(token.tag_ in {"JJR", "JJS", "RBR", "RBS"} or token.lower_ == "than" for token in doc),
        "modality": any(token.tag_ == "MD" for token in doc),
    }
    return {
        "word_count": count,
        "length_bin": "short" if count <= 10 else "medium" if count <= 25 else "long",
        "length_detail": next(label for limit, label in ((5, "1-5"), (15, "6-15"),
            (30, "16-30"), (50, "31-50"), (80, "51-80")) if count <= limit),
        "content_zipf": frequencies,
        "zipf_median": percentile(values, 0.5) if values else None,
        "zipf_p20": p20,
        "rare_word_ratio": round(sum(value <= config["rare_zipf"] for value in values) / len(values), 4) if values else None,
        "frequency_bin": frequency, "sentence_type": sentence_type, "dependency_depth": depth,
        "subordinate_clauses": subordinate,
        "syntax_complexity": "high" if subordinate >= 2 or depth >= 7 else "medium" if subordinate or depth >= 4 else "low",
        "entities": [item["label"] for item in entities],
        "entity_mentions": entities,
        "quantities": [item["label"] for item in expressions], "quantity_mentions": expressions,
        "grammar": [label for label, found in grammar.items() if found],
    }


def segment(blocks, nlp, rejected):
    for doc, metadata in nlp.pipe(blocks, as_tuples=True, batch_size=64):
        if not len(doc):
            rejected[metadata["domain"]]["candidate_units"]["empty_unit"] += 1
            continue
        sentences = list(doc.sents)
        if metadata["domain"] == "dialogue" and len(sentences) > 1:
            yield doc.text, metadata
        for index, sentence in enumerate(sentences):
            yield sentence.text.strip(), {**metadata, "unit": {**metadata["unit"], "sentence": index}}


def prepare(documents, nlp, config):
    rejected = {
        domain: {level: Counter() for level in ("documents", "turns_before_segmentation", "candidate_units")}
        for domain in DOMAINS
    }
    candidates = []
    docs = {row["document_id"]: row for row in documents}
    duplicates = DuplicateIndex(config["near_duplicate_threshold"])
    valid = []
    for text, metadata in segment(units(documents, config, rejected), nlp, rejected):
        count = len(words(text))
        domain = metadata["domain"]
        reason = None
        if not 1 <= count <= 80 or not any(char.isalpha() for char in text):
            reason = "word_count_or_no_letters"
        elif BROKEN.search(text) or not text[0].isalnum() and text[0] not in "\"'“‘#(":
            reason = "broken_markup_or_boundary"
        elif domain == "instructions" and (
            not TERMINAL.search(text) or re.search(r"(?:\.\.\.|\u2026)[^\w]*$", text)
        ):
            reason = "incomplete_instruction"
        elif count >= 12 and not english(text):
            reason = "source_language"
        if reason:
            rejected[domain]["candidate_units"][reason] += 1
        else:
            valid.append((text, {**metadata, "word_count": count}))

    for doc, metadata in nlp.pipe(valid, as_tuples=True, batch_size=96):
        doc_id = metadata.pop("document_id")
        domain = metadata.pop("domain")
        fit = features(doc, metadata.pop("word_count"), config)
        if domain == "instructions" and (
            fit["sentence_type"] == "fragment" or not any(token.pos_ in {"VERB", "AUX"} for token in doc)
        ):
            rejected[domain]["candidate_units"]["non_sentence_instruction"] += 1
            continue
        duplicate = duplicates.add(doc.text)
        if duplicate:
            rejected[domain]["candidate_units"][duplicate] += 1
            continue
        provenance = docs[doc_id]["provenance"]
        candidates.append({
            "sample_id": sample_id(doc_id, metadata["unit"]),
            "document_id": doc_id, "domain": domain, "source_en": doc.text,
            **metadata, "provenance": provenance,
            "features": fit,
        })
    return prioritize(candidates, config["seed"]), rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-context-words", type=int, default=120)
    parser.add_argument("--common-zipf", type=float, default=4.5)
    parser.add_argument("--rare-zipf", type=float, default=3.5)
    parser.add_argument("--near-duplicate-threshold", type=float, default=0.8)
    args = parser.parse_args()
    if (args.max_context_words < 1 or not 0 <= args.rare_zipf < args.common_zipf <= 8
            or not 0 < args.near_duplicate_threshold <= 1):
        parser.error("Check context length, Zipf bounds and near-duplicate threshold.")
    config = {key: value for key, value in vars(args).items() if key not in {"data_dir", "reports_dir"}}
    config["versions"] = {pkg: version(pkg) for pkg in ("spacy", "en-core-web-sm", "wordfreq", "langdetect")}
    DetectorFactory.seed = args.seed

    documents = []
    collection = {}
    for domain in DOMAINS:
        path = args.data_dir / "raw" / f"{domain}.jsonl"
        metadata = read_json(path.with_name(f"{domain}_collection.json"))
        if file_hash(path) != metadata["sha256"]:
            raise ValueError(f"{path} does not match the collection report. Rerun collect.")
        for row in read_jsonl(path):
            row["document_id"] = document_id(domain, row["provenance"])
            documents.append(row)
        collection[domain] = metadata
    if len({row["document_id"] for row in documents}) != len(documents):
        raise ValueError("Repeated document IDs in raw data.")
    nlp = spacy.load("en_core_web_sm")
    candidates, rejected = prepare(documents, nlp, config)

    root = args.data_dir / "candidates" / "kaggle_dataset"
    source = Path(__file__).resolve().parent
    root.mkdir(parents=True, exist_ok=True)
    stage_harmony_vocab(args.data_dir / "raw", root)
    for name in BUNDLE_MODULES:
        shutil.copyfile(source / name, root / name)
    write_jsonl(root / "candidates.jsonl", candidates)
    used = {row["document_id"] for row in candidates}
    write_jsonl(root / "documents.jsonl", (
        {key: value for key, value in row.items() if key != "blocks"}
        for row in documents if row["document_id"] in used
    ))
    report = {"collection": collection,
              "rejections": {
                  domain: {level: percentages(counts) for level, counts in levels.items()}
                  for domain, levels in rejected.items()
              },
              "processing": {domain: {
                  "accepted": sum(row["domain"] == domain for row in candidates),
                  "excluded": {level: sum(counts.values()) for level, counts in rejected[domain].items()},
              } for domain in DOMAINS},
              "stages": {"candidate_pool": describe(candidates)}}
    save_report(args.reports_dir, "preparation", report)
    write_json(root / "pool_manifest.json", {
        "format": FORMAT_VERSION, "config": config, "collection": collection,
        "preparation": {key: report[key] for key in ("processing", "rejections")},
        "licenses": {row["provenance"]["source"]: row["provenance"]["license"] for row in documents},
        "files": {name: file_hash(root / name)
                  for name in ("candidates.jsonl", "documents.jsonl", HARMONY_VOCAB, *BUNDLE_MODULES)},
        "candidates": len(candidates), "documents": len(used),
    })
    print(f"{len(candidates)} candidates from {len(used)} documents -> {root}")


if __name__ == "__main__":
    main()
