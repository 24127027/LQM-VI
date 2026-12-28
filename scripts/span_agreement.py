from collections import defaultdict
from itertools import combinations
from pathlib import Path
import json
import math

import numpy as np
import pandas as pd


EVALUATION_FILES = (
    "evaluations.jsonl",
    "evaluations_human.jsonl",
    "evaluations_llm.jsonl",
)
MIN_OVERLAP_CHARS = 1


def read_evaluations(path):
    rows = []
    with Path(path).open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{number}: JSON không hợp lệ.") from error
    return rows


def validate_evaluations(rows, path=None):
    """Kiểm tra scope, tọa độ span và text khớp văn bản.

    Tọa độ được đếm theo Unicode code point trên chuỗi đã lưu;
    `start` tính từ 0 và `end` không bao gồm ký tự tại `end`.
    """
    location = str(path) if path is not None else "dữ liệu"
    for row in rows:
        for error in row.get("errors", []):
            scope = error.get("scope")
            if scope not in {"source", "target"}:
                raise ValueError(
                    f"{location}: {row.get('sample_id')} có scope không hợp lệ: {scope!r}."
                )
            text = row["source"] if scope == "source" else row["translation"]
            start = error.get("start")
            end = error.get("end")
            if not isinstance(start, int) or not isinstance(end, int):
                raise ValueError(
                    f"{location}: {row.get('sample_id')} có start/end không phải số nguyên."
                )
            if not 0 <= start < end <= len(text):
                raise ValueError(
                    f"{location}: {row.get('sample_id')} có span {scope}[{start}:{end}] "
                    f"ngoài phạm vi văn bản (độ dài {len(text)})."
                )
            if text[start:end] != error.get("text"):
                raise ValueError(
                    f"{location}: {row.get('sample_id')} có text không khớp "
                    f"{scope}[{start}:{end}]."
                )
    return rows


def load_evaluations(path):
    return validate_evaluations(read_evaluations(path), path)


def evaluation_row_key(row):
    return (
        row["evaluator_id"],
        row["sample_id"],
        row["model"],
        row["context"],
        row.get("created_at"),
    )


def filter_source_cohort(rows, source_rows, min_evaluators=2):
    """Chọn các unit có ít nhất min_evaluators lượt từ nguồn `source_rows`.

    Chỉ giữ các dòng của nguồn đó và loại hoàn toàn các dòng nguồn còn lại
    cũng như các unit không đủ ngưỡng.
    """
    source_keys = {evaluation_row_key(row) for row in source_rows}
    selected = [row for row in rows if evaluation_row_key(row) in source_keys]
    counts = defaultdict(int)
    for row in selected:
        counts[(row["sample_id"], row["model"], row["context"])] += 1
    kept_units = {key for key, count in counts.items() if count >= min_evaluators}
    return [
        row
        for row in selected
        if (row["sample_id"], row["model"], row["context"]) in kept_units
    ]


def filter_majority_cohort(rows, source_rows, min_evaluators=2):
    """Chọn unit có ít nhất min_evaluators lượt từ nguồn `source_rows`.

    Khác với filter_source_cohort, hàm này giữ TẤT CẢ các dòng của unit được
    chọn: lượt của nguồn còn lại trong unit được tính chung vào cohort đa số
    (ví dụ unit 2 LLM + 1 người được xem như 3 lượt LLM).
    """
    source_keys = {evaluation_row_key(row) for row in source_rows}
    source_counts = defaultdict(int)
    for row in rows:
        if evaluation_row_key(row) in source_keys:
            source_counts[(row["sample_id"], row["model"], row["context"])] += 1
    kept_units = {
        key for key, count in source_counts.items() if count >= min_evaluators
    }
    return [
        row
        for row in rows
        if (row["sample_id"], row["model"], row["context"]) in kept_units
    ]


def span_overlap_length(span_a, span_b):
    if span_a["scope"] != span_b["scope"]:
        return 0
    return max(
        0,
        min(span_a["end"], span_b["end"]) - max(span_a["start"], span_b["start"]),
    )


def match_spans(spans_a, spans_b, candidate_fn):
    """Ghép one-to-one giữa hai danh sách span, tối đa hóa tổng overlap.

    candidate_fn(a_index) trả về danh sách (b_index, weight). Mỗi span chỉ được
    ghép với tối đa một span của phía kia. Objective ưu tiên tổng weight lớn hơn,
    sau đó mới ưu tiên số cặp match (dùng min-cost max-flow trên lưới nhỏ).
    """
    count_a = len(spans_a)
    count_b = len(spans_b)
    if count_a == 0 or count_b == 0:
        return []

    source = 0
    a_start = 1
    b_start = a_start + count_a
    sink = b_start + count_b
    graph = [[] for _ in range(sink + 1)]

    def add_edge(node_u, node_v, capacity, cost):
        forward = [node_v, len(graph[node_v]), capacity, cost]
        backward = [node_u, len(graph[node_u]), 0, -cost]
        graph[node_u].append(forward)
        graph[node_v].append(backward)
        return forward

    candidate_edges = []
    max_matches = min(count_a, count_b)
    weight_priority = max_matches + 1
    for a_index in range(count_a):
        add_edge(source, a_start + a_index, 1, 0)
        for b_index, weight in candidate_fn(a_index):
            if weight <= 0:
                continue
            # Tối đa hóa tổng overlap trước, sau đó tối đa hóa số cặp match.
            profit = int(weight) * weight_priority + 1
            edge = add_edge(a_start + a_index, b_start + b_index, 1, -profit)
            candidate_edges.append((a_index, b_index, edge))
    for b_index in range(count_b):
        add_edge(b_start + b_index, sink, 1, 0)

    node_count = len(graph)
    infinity = 10**18
    while True:
        distance = [infinity] * node_count
        in_queue = [False] * node_count
        previous_node = [-1] * node_count
        previous_edge = [-1] * node_count
        distance[source] = 0
        queue = [source]
        in_queue[source] = True
        head = 0
        while head < len(queue):
            node = queue[head]
            head += 1
            in_queue[node] = False
            for edge_index, edge in enumerate(graph[node]):
                target, _, capacity, cost = edge
                if capacity > 0 and distance[target] > distance[node] + cost:
                    distance[target] = distance[node] + cost
                    previous_node[target] = node
                    previous_edge[target] = edge_index
                    if not in_queue[target]:
                        in_queue[target] = True
                        queue.append(target)
        if distance[sink] >= 0:
            break
        node = sink
        while node != source:
            parent = previous_node[node]
            edge_index = previous_edge[node]
            edge = graph[parent][edge_index]
            edge[2] -= 1
            graph[node][edge[1]][2] += 1
            node = parent

    matches = [
        (spans_a[a_index], spans_b[b_index], a_index, b_index)
        for a_index, b_index, edge in candidate_edges
        if edge[2] == 0
    ]
    matches.sort(key=lambda item: (item[2], item[3]))
    return matches


def exact_span_matches(spans_a, spans_b):
    """Match các span có cùng scope, start và end (không xét nhãn)."""

    def key(span):
        return (span["scope"], span["start"], span["end"])

    def candidates(a_index):
        span_a = spans_a[a_index]
        key_a = key(span_a)
        return [
            (b_index, 1)
            for b_index, span_b in enumerate(spans_b)
            if key(span_b) == key_a
        ]

    return match_spans(spans_a, spans_b, candidates)


def overlap_span_matches(spans_a, spans_b, min_overlap_chars=MIN_OVERLAP_CHARS):
    """Match one-to-one các span giao nhau trong cùng scope.

    Giao nhau được tính khi phần giao có ít nhất min_overlap_chars ký tự
    (mặc định 2 ký tự, tương ứng định nghĩa overlap nhiều hơn 1 ký tự).
    Không xét nhãn khi match; cách ghép tối đa hóa tổng số ký tự overlap.
    """

    def candidates(a_index):
        span_a = spans_a[a_index]
        result = []
        for b_index, span_b in enumerate(spans_b):
            overlap = span_overlap_length(span_a, span_b)
            if overlap >= min_overlap_chars:
                result.append((b_index, overlap))
        return result

    return match_spans(spans_a, spans_b, candidates)


def span_f1(matches, count_a, count_b):
    if count_a + count_b == 0:
        return 1.0
    return 2 * len(matches) / (count_a + count_b)


def _agreement(matched_errors, field):
    if not matched_errors:
        return math.nan
    same = sum(
        1 for error_a, error_b in matched_errors if error_a.get(field) == error_b.get(field)
    )
    return same / len(matched_errors)


def severity_agreement_given_same_category(matched_errors):
    same_category = [
        (error_a, error_b)
        for error_a, error_b in matched_errors
        if error_a.get("category") == error_b.get("category")
    ]
    if not same_category:
        return math.nan
    same_severity = sum(
        1 for error_a, error_b in same_category
        if error_a.get("severity") == error_b.get("severity")
    )
    return same_severity / len(same_category)


def pairwise_span_metrics(
    spans_a,
    spans_b,
    min_overlap_chars=MIN_OVERLAP_CHARS,
):
    exact_matches = exact_span_matches(spans_a, spans_b)
    overlap_matches = overlap_span_matches(
        spans_a, spans_b, min_overlap_chars=min_overlap_chars
    )
    matched_errors = [(item[0], item[1]) for item in overlap_matches]

    return {
        "exact_span_f1": span_f1(exact_matches, len(spans_a), len(spans_b)),
        "overlap_span_f1": span_f1(overlap_matches, len(spans_a), len(spans_b)),
        "n_exact_matches": len(exact_matches),
        "n_overlap_matches": len(overlap_matches),
        "error_type_agreement": _agreement(matched_errors, "error_type"),
        "category_agreement": _agreement(matched_errors, "category"),
        "subcategory_agreement": _agreement(matched_errors, "subcategory"),
        "severity_agreement_same_category": severity_agreement_given_same_category(
            matched_errors
        ),
    }


def safe_mean(values):
    valid = [value for value in values if not pd.isna(value)]
    return float(np.mean(valid)) if valid else float("nan")


def group_evaluations(rows):
    groups = defaultdict(list)
    for row in rows:
        key = (row["sample_id"], row["model"], row["context"])
        groups[key].append(row)
    return groups


def analyze_evaluations(rows, source_name=None):
    pair_rows = []
    group_rows = []

    groups = group_evaluations(rows)
    sorted_groups = sorted(
        groups.items(),
        key=lambda item: (item[0][0], item[0][1], item[0][2] is not None, item[0][2] or ""),
    )

    for (sample_id, model, context), items in sorted_groups:
        items = sorted(items, key=lambda row: row["evaluator_id"])
        context_value = "" if context is None else context
        context_is_null = context is None
        domain = items[0]["domain"]

        group_pair_metrics = []
        for row_a, row_b in combinations(items, 2):
            metrics = pairwise_span_metrics(row_a["errors"], row_b["errors"])
            group_pair_metrics.append(metrics)
            pair_rows.append(
                {
                    "sample_id": sample_id,
                    "model": model,
                    "context": context_value,
                    "context_is_null": context_is_null,
                    "evaluator_a": row_a["evaluator_id"],
                    "evaluator_b": row_b["evaluator_id"],
                    "n_spans_a": len(row_a["errors"]),
                    "n_spans_b": len(row_b["errors"]),
                    **metrics,
                }
            )

        span_counts = [len(row["errors"]) for row in items]
        group_rows.append(
            {
                "sample_id": sample_id,
                "model": model,
                "context": context_value,
                "context_is_null": context_is_null,
                "domain": domain,
                "n_evaluators": len(items),
                "n_pairs": len(group_pair_metrics),
                "n_spans_mean": safe_mean(span_counts),
                "all_empty": all(count == 0 for count in span_counts),
                "exact_span_f1_mean": safe_mean(
                    [metric["exact_span_f1"] for metric in group_pair_metrics]
                ),
                "overlap_span_f1_mean": safe_mean(
                    [metric["overlap_span_f1"] for metric in group_pair_metrics]
                ),
                "error_type_agreement_mean": safe_mean(
                    [metric["error_type_agreement"] for metric in group_pair_metrics]
                ),
                "category_agreement_mean": safe_mean(
                    [metric["category_agreement"] for metric in group_pair_metrics]
                ),
                "subcategory_agreement_mean": safe_mean(
                    [metric["subcategory_agreement"] for metric in group_pair_metrics]
                ),
                "severity_agreement_same_category_mean": safe_mean(
                    [metric["severity_agreement_same_category"] for metric in group_pair_metrics]
                ),
            }
        )

    pair_columns = [
        "sample_id", "model", "context", "context_is_null", "evaluator_a",
        "evaluator_b", "n_spans_a", "n_spans_b", "exact_span_f1",
        "overlap_span_f1", "n_exact_matches", "n_overlap_matches",
        "error_type_agreement", "category_agreement", "subcategory_agreement",
        "severity_agreement_same_category",
    ]
    group_columns = [
        "sample_id", "model", "context", "context_is_null", "domain",
        "n_evaluators", "n_pairs", "n_spans_mean", "all_empty",
        "exact_span_f1_mean", "overlap_span_f1_mean",
        "error_type_agreement_mean", "category_agreement_mean",
        "subcategory_agreement_mean", "severity_agreement_same_category_mean",
    ]
    pair_df = pd.DataFrame(pair_rows, columns=pair_columns)
    group_df = pd.DataFrame(group_rows, columns=group_columns)

    overall_keys = ["model", "context_is_null"]
    if source_name is not None:
        pair_df.insert(0, "file", source_name)
        group_df.insert(0, "file", source_name)
        overall_keys = ["file", *overall_keys]

    overall_df = (
        group_df.groupby(overall_keys, dropna=False)
        .agg(
            n_units=("sample_id", "size"),
            n_units_with_pairs=("n_pairs", lambda values: int((values > 0).sum())),
            n_pairs=("n_pairs", "sum"),
            all_empty_rate=("all_empty", "mean"),
            n_spans_mean=("n_spans_mean", "mean"),
            exact_span_f1_mean=("exact_span_f1_mean", "mean"),
            overlap_span_f1_mean=("overlap_span_f1_mean", "mean"),
            error_type_agreement_mean=("error_type_agreement_mean", "mean"),
            category_agreement_mean=("category_agreement_mean", "mean"),
            subcategory_agreement_mean=("subcategory_agreement_mean", "mean"),
            severity_agreement_same_category_mean=(
                "severity_agreement_same_category_mean",
                "mean",
            ),
        )
        .reset_index()
    )
    return pair_df, group_df, overall_df


def analyze_cross_source(rows, source_a_rows, source_b_rows, source_name=None):
    """Đo đồng thuận chéo giữa 2 nguồn đánh giá (ví dụ người với LLM).

    Chỉ xét các unit có mặt cả 2 nguồn; mỗi cặp gồm một lượt nguồn A và một
    lượt nguồn B trong cùng unit. Không tính các cặp cùng nguồn.
    """
    keys_a = {evaluation_row_key(row) for row in source_a_rows}
    keys_b = {evaluation_row_key(row) for row in source_b_rows}
    pair_rows = []
    group_rows = []

    groups = group_evaluations(rows)
    sorted_groups = sorted(
        groups.items(),
        key=lambda item: (item[0][0], item[0][1], item[0][2] is not None, item[0][2] or ""),
    )

    for (sample_id, model, context), items in sorted_groups:
        items = sorted(items, key=lambda row: row["evaluator_id"])
        items_a = [row for row in items if evaluation_row_key(row) in keys_a]
        items_b = [row for row in items if evaluation_row_key(row) in keys_b]
        if not items_a or not items_b:
            continue

        context_value = "" if context is None else context
        context_is_null = context is None
        domain = items[0]["domain"]

        group_pair_metrics = []
        for row_a in items_a:
            for row_b in items_b:
                metrics = pairwise_span_metrics(row_a["errors"], row_b["errors"])
                group_pair_metrics.append(metrics)
                pair_rows.append(
                    {
                        "sample_id": sample_id,
                        "model": model,
                        "context": context_value,
                        "context_is_null": context_is_null,
                        "evaluator_a": row_a["evaluator_id"],
                        "evaluator_b": row_b["evaluator_id"],
                        "n_spans_a": len(row_a["errors"]),
                        "n_spans_b": len(row_b["errors"]),
                        **metrics,
                    }
                )

        span_counts = [len(row["errors"]) for row in items]
        group_rows.append(
            {
                "sample_id": sample_id,
                "model": model,
                "context": context_value,
                "context_is_null": context_is_null,
                "domain": domain,
                "n_evaluators": len(items),
                "n_pairs": len(group_pair_metrics),
                "n_spans_mean": safe_mean(span_counts),
                "all_empty": all(count == 0 for count in span_counts),
                "exact_span_f1_mean": safe_mean(
                    [metric["exact_span_f1"] for metric in group_pair_metrics]
                ),
                "overlap_span_f1_mean": safe_mean(
                    [metric["overlap_span_f1"] for metric in group_pair_metrics]
                ),
                "error_type_agreement_mean": safe_mean(
                    [metric["error_type_agreement"] for metric in group_pair_metrics]
                ),
                "category_agreement_mean": safe_mean(
                    [metric["category_agreement"] for metric in group_pair_metrics]
                ),
                "subcategory_agreement_mean": safe_mean(
                    [metric["subcategory_agreement"] for metric in group_pair_metrics]
                ),
                "severity_agreement_same_category_mean": safe_mean(
                    [metric["severity_agreement_same_category"] for metric in group_pair_metrics]
                ),
            }
        )

    pair_columns = [
        "sample_id", "model", "context", "context_is_null", "evaluator_a",
        "evaluator_b", "n_spans_a", "n_spans_b", "exact_span_f1",
        "overlap_span_f1", "n_exact_matches", "n_overlap_matches",
        "error_type_agreement", "category_agreement", "subcategory_agreement",
        "severity_agreement_same_category",
    ]
    group_columns = [
        "sample_id", "model", "context", "context_is_null", "domain",
        "n_evaluators", "n_pairs", "n_spans_mean", "all_empty",
        "exact_span_f1_mean", "overlap_span_f1_mean",
        "error_type_agreement_mean", "category_agreement_mean",
        "subcategory_agreement_mean", "severity_agreement_same_category_mean",
    ]
    pair_df = pd.DataFrame(pair_rows, columns=pair_columns)
    group_df = pd.DataFrame(group_rows, columns=group_columns)

    overall_keys = ["model", "context_is_null"]
    if source_name is not None:
        pair_df.insert(0, "file", source_name)
        group_df.insert(0, "file", source_name)
        overall_keys = ["file", *overall_keys]

    overall_df = (
        group_df.groupby(overall_keys, dropna=False)
        .agg(
            n_units=("sample_id", "size"),
            n_units_with_pairs=("n_pairs", lambda values: int((values > 0).sum())),
            n_pairs=("n_pairs", "sum"),
            all_empty_rate=("all_empty", "mean"),
            n_spans_mean=("n_spans_mean", "mean"),
            exact_span_f1_mean=("exact_span_f1_mean", "mean"),
            overlap_span_f1_mean=("overlap_span_f1_mean", "mean"),
            error_type_agreement_mean=("error_type_agreement_mean", "mean"),
            category_agreement_mean=("category_agreement_mean", "mean"),
            subcategory_agreement_mean=("subcategory_agreement_mean", "mean"),
            severity_agreement_same_category_mean=(
                "severity_agreement_same_category_mean",
                "mean",
            ),
        )
        .reset_index()
    )
    return pair_df, group_df, overall_df


def summarize_file(source_name, rows, pair_df, group_df):
    comparable = group_df[group_df["n_pairs"] > 0]
    return {
        "file": source_name,
        "n_rows": len(rows),
        "n_evaluators": len({row["evaluator_id"] for row in rows}),
        "n_units": len(group_df),
        "n_units_with_pairs": len(comparable),
        "n_pairs": len(pair_df),
        "all_empty_rate": group_df["all_empty"].mean() if len(group_df) else np.nan,
        "n_spans_mean": group_df["n_spans_mean"].mean() if len(group_df) else np.nan,
        "exact_span_f1_mean": comparable["exact_span_f1_mean"].mean()
        if len(comparable) else np.nan,
        "overlap_span_f1_mean": comparable["overlap_span_f1_mean"].mean()
        if len(comparable) else np.nan,
        "error_type_agreement_mean": comparable["error_type_agreement_mean"].mean()
        if len(comparable) else np.nan,
        "category_agreement_mean": comparable["category_agreement_mean"].mean()
        if len(comparable) else np.nan,
        "subcategory_agreement_mean": comparable["subcategory_agreement_mean"].mean()
        if len(comparable) else np.nan,
        "severity_agreement_same_category_mean": comparable[
            "severity_agreement_same_category_mean"
        ].mean() if len(comparable) else np.nan,
    }
