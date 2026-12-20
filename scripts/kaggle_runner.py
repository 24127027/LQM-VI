"""Batch validation and checkpointing. The GPU engine is injected by the notebook."""

from pathlib import Path

from pipeline import DOMAINS, allocate, write_json, write_jsonl
from reporting import describe, save_report
from validation import merge_checkpoints, outcome_report, run_id, verify_record


def accepted_candidates(rows, records):
    return [
        {**row, "judge": records[row["sample_id"]]["judge"]}
        for row in rows
        if row["sample_id"] in records and records[row["sample_id"]]["status"] == "accepted"
    ]


def next_batch(rows, records, accepted, config):
    pending = [row for row in rows if row["sample_id"] not in records]
    batch_size = config["batch_size"]
    judged_counts = {domain: sum(row["domain"] == domain and row["sample_id"] in records for row in rows)
                     for domain in DOMAINS}
    initial = []
    for row in pending:
        domain = row["domain"]
        if judged_counts[domain] < config["initial"][domain]:
            initial.append(row)
            judged_counts[domain] += 1
            if len(initial) == batch_size:
                break
    if initial:
        return initial

    _, actual = allocate(accepted, config["sampling_seed"])
    preferred_ids = {row["sample_id"] for row in accepted}
    possible_selection, possible = allocate(accepted + pending, config["sampling_seed"], preferred_ids)
    useful = set()
    for domain in DOMAINS:
        improved = (
            possible[domain]["exact_matches"] > actual[domain]["exact_matches"]
            or any(possible[domain]["shortage"][split] < count
                   for split, count in actual[domain]["shortage"].items())
        )
        if improved:
            useful.update(row["sample_id"] for selected in possible_selection[domain].values() for row in selected)
    targeted = [row for row in pending if row["sample_id"] in useful][:batch_size]
    if targeted:
        return targeted
    # With a remaining size shortage, exhaust that domain before reporting failure.
    short_domains = {domain for domain in DOMAINS if any(actual[domain]["shortage"].values())}
    return [row for row in pending if row["domain"] in short_domains][:batch_size]


def run_validation(rows, docs, config, output, infer, resume=None, max_batches=None):
    by_id = {row["sample_id"]: row for row in rows}
    output = Path(output)
    config_path = output / "validation_config.json"
    checkpoint = output / "checkpoint"
    checkpoint.mkdir(parents=True, exist_ok=True)
    records = {}
    if config_path.exists():
        merge_checkpoints(records, output, by_id, config)
    elif list(checkpoint.glob("batch_*.jsonl")):
        raise ValueError("Existing batches have no validation configuration.")
    else:
        write_json(config_path, config)
    previous = set(records)
    merge_checkpoints(records, resume, by_id, config)

    serial = max((int(path.stem.split("_")[-1]) for path in checkpoint.glob("batch_*.jsonl")), default=0)

    def save_batch(batch):
        nonlocal serial
        serial += 1
        write_jsonl(checkpoint / f"batch_{serial:06}.jsonl", batch)

    copied = [record for key, record in records.items() if key not in previous]
    if copied:
        save_batch(copied)

    completed = 0
    stop = "batch_limit"
    try:
        while max_batches is None or completed < max_batches:
            accepted = accepted_candidates(rows, records)
            batch = next_batch(rows, records, accepted, config)
            if not batch:
                stop = "no_further_quota_improvement"
                break
            decisions = infer(batch, docs, config)
            if [entry["sample_id"] for entry in decisions] != [row["sample_id"] for row in batch]:
                raise ValueError("Inference batch did not return one ordered result per sample.")
            for row, record in zip(batch, decisions, strict=True):
                verify_record(row, record, config)
            save_batch(decisions)
            records.update((record["sample_id"], record) for record in decisions)
            completed += 1
            print(f"Batch {serial}: {len(records)}/{len(rows)} processed", flush=True)
    except BaseException:
        stop = "interrupted_or_inference_error"
        raise
    finally:
        write_jsonl(output / "validated_candidates.jsonl", (
            records[row["sample_id"]] for row in rows
            if row["sample_id"] in records and records[row["sample_id"]]["status"] == "accepted"
        ))
        write_jsonl(output / "rejected_candidates.jsonl", (
            records[row["sample_id"]] for row in rows
            if row["sample_id"] in records and records[row["sample_id"]]["status"] != "accepted"
        ))
        accepted = accepted_candidates(rows, records)
        _, quota = allocate(accepted, config["sampling_seed"])
        write_json(output / "validation_status.json", {
            "run_id": run_id(config), "stop": stop, "processed": len(records),
            "accepted": len(accepted), "quota_met": all(not any(item["shortage"].values()) for item in quota.values()),
        })
        save_report(output, "validation_report", {
            "processing": outcome_report(rows, records), "quota": quota,
            "stages": {"validated_pool": describe(accepted)},
        })


def make_inference(engine, encoding):
    from json import JSONDecodeError

    from jsonschema import ValidationError
    from openai_harmony import (
        Conversation, Message, ReasoningEffort, Role, StreamableParser, SystemContent,
    )
    from vllm import SamplingParams
    from vllm.sampling_params import StructuredOutputsParams

    from validation import SCHEMAS, decision, prompt

    def rendered(row, document, effort, retry):
        guide, data = prompt(row, document, retry)
        conversation = Conversation.from_messages([
            Message.from_role_and_content(Role.SYSTEM, SystemContent.new().with_reasoning_effort(effort)),
            Message.from_role_and_content(Role.DEVELOPER, guide),
            Message.from_role_and_content(Role.USER, data),
        ])
        return encoding.render_conversation_for_completion(conversation, Role.ASSISTANT)

    def final_content(output):
        import json

        if output.finish_reason != "stop":
            raise ValueError("unfinished_generation")
        parser = StreamableParser(encoding, role=Role.ASSISTANT)
        for token in output.token_ids:
            parser.process(token)
        parts = [
            part.text for message in parser.messages if message.channel == "final" and not message.recipient
            for part in message.content
        ]
        if parser.current_channel == "final" and not parser.current_recipient and parser.current_content:
            parts.append(parser.current_content)
        if len(parts) != 1:
            raise ValueError("missing_or_multiple_final_messages")
        return json.loads(parts[0])

    def infer(batch, docs, config):
        effort = ReasoningEffort[config["reasoning_effort"].upper()]
        results = {}
        errors = {}
        pending = batch

        def record(row, status, attempts, reasons, judge=None, error=None):
            return {
                "sample_id": row["sample_id"], "run_id": run_id(config), "model": config["model_id"],
                "prompt_version": config["prompt_version"], "status": status, "attempts": attempts,
                "judge": judge, "reasons": reasons, "error": error,
            }

        for attempt in range(config["json_retries"] + 1):
            inputs, sampling, scheduled = [], [], []
            for row in pending:
                sample_id = row["sample_id"]
                tokens = rendered(row, docs[row["document_id"]], effort, attempt > 0)
                if len(tokens) + config["max_new_tokens"] > config["context_length"]:
                    results[sample_id] = record(row, "input_too_long", attempt, ["input_too_long"],
                                                error=f'{len(tokens)} prompt tokens')
                    continue
                inputs.append({"prompt_token_ids": tokens})
                sampling.append(SamplingParams(
                    temperature=config["temperature"], max_tokens=config["max_new_tokens"],
                    seed=config["seed"], stop_token_ids=encoding.stop_tokens_for_assistant_actions(),
                    detokenize=False, structured_outputs=StructuredOutputsParams(json=SCHEMAS[row["domain"]]),
                ))
                scheduled.append(row)
            pending = []
            if not scheduled:
                break
            outputs = engine.generate(inputs, sampling_params=sampling, use_tqdm=False)
            for row, output in zip(scheduled, outputs, strict=True):
                sample_id = row["sample_id"]
                try:
                    labels = final_content(output.outputs[0])
                    reasons = decision(row, labels)
                except (ValueError, RuntimeError, ValidationError, IndexError) as exc:
                    # Never persist reasoning or arbitrary model text from parsing errors.
                    errors[sample_id] = "invalid_json" if isinstance(exc, JSONDecodeError) else type(exc).__name__
                    pending.append(row)
                else:
                    status = "rejected" if reasons else "accepted"
                    results[sample_id] = record(row, status, attempt + 1, reasons, labels)
        for row in pending:
            results[row["sample_id"]] = record(row, "invalid_output", config["json_retries"] + 1,
                                               ["invalid_output"], error=errors[row["sample_id"]])
        return [results[row["sample_id"]] for row in batch]

    return infer
