"""Pipeline contract tests with isolated fixtures. No GPU or source download."""

import ast
import json
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from collect import extract_wiki_blocks
from kaggle_runner import make_inference, run_validation
from pipeline import (
    DOMAINS, FORMAT_VERSION, TARGET, DuplicateIndex, allocate, digest, document_id, file_hash,
    read_json, read_jsonl, sample_id, write_json, write_jsonl,
)
from prepare import split_turns
from sample import main as sample_main
from validation import PROMPT_VERSION, decision, load_pool, run_id


def candidate(domain, index, length, frequency):
    return {
        "sample_id": f"{domain}-{index}", "document_id": f"document-{domain}-{index}", "domain": domain,
        "source_en": f"Example utterance {domain} number {index}.",
        "context_en": "Two colleagues discuss a plan." if domain == "dialogue" else None,
        "summary_field": "summary1" if domain == "dialogue" else None, "speaker": "#Person1#",
        "unit": {"turn": 0}, "subtopic": f"topic-{index % 5}",
        "features": {"length_bin": length, "frequency_bin": frequency, "length_detail": "6-15",
                     "syntax_complexity": "low", "sentence_type": "declarative",
                     "grammar": [], "entities": [], "quantities": []},
    }


def labels(row):
    dialogue = row["domain"] == "dialogue"
    return {
        "valid_source": True, "valid_context": True if dialogue else None,
        "context_sufficient": True if dialogue else None, "context_consistent": True if dialogue else None,
        "context_self_contained": True if dialogue else None, "context_relevant": True if dialogue else None,
        "target_paraphrase_leakage": False if dialogue else None,
        "context_dependency": "unknown" if dialogue else None, "register": "neutral",
        "relationship": "unknown" if dialogue else None, "phenomena": [],
        "evidence": "discuss a plan" if dialogue else None, "reason": "fixture", "valid_sample": True,
    }


def decide_batch(batch, docs, config):
    return [
        {"sample_id": row["sample_id"], "run_id": run_id(config), "model": config["model_id"],
         "prompt_version": config["prompt_version"], "status": "accepted", "attempts": 1,
         "judge": labels(row), "reasons": [], "error": None}
        for row in batch
    ]


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for domain in DOMAINS:
            index = 0
            for (length, frequency), count in TARGET.items():
                for _ in range(count):
                    self.rows.append(candidate(domain, index, length, frequency))
                    index += 1
            for _ in range(25):
                self.rows.append(candidate(domain, index, "medium", "unscored"))
                index += 1
        self.documents = [{
            "document_id": row["document_id"], "domain": row["domain"],
            "original_text": "Original document used in this isolated fixture.",
            "summaries": [{"field": "summary1", "context_en": row["context_en"]}],
        } for row in self.rows]

    def bundle(self, data, rows=None):
        root = data / "candidates" / "kaggle_dataset"
        rows = self.rows if rows is None else rows
        write_jsonl(root / "candidates.jsonl", rows)
        documents = {row["document_id"]: row for row in self.documents}
        write_jsonl(root / "documents.jsonl", documents.values())
        manifest = root / "pool_manifest.json"
        write_json(manifest, {
            "format": FORMAT_VERSION, "config": {"seed": 42, "near_duplicate_threshold": 0.8},
            "candidates": len(rows), "documents": len(documents),
            "licenses": {}, "collection": {}, "preparation": {"rejections": {}},
            "files": {name: file_hash(root / name) for name in ("candidates.jsonl", "documents.jsonl")},
        })
        return root, {
            "pool_manifest_sha256": file_hash(manifest), "seed": 42, "sampling_seed": 42,
            "model_id": "test-fixture", "prompt_version": PROMPT_VERSION, "batch_size": 32,
            "initial": {"instructions": 2, "dialogue": 2},
        }

    def test_cleaner_and_short_turns(self):
        blocks = extract_wiki_blocks(
            "<div class='mw-parser-output'><h2>Ingredients</h2><ul><li>2 carrots</li></ul>"
            "<h2>Procedure</h2><ol><li>Slice the carrots.<sup class='reference'>[1]</sup></li></ol>"
            "<div class='navbox'><p>Boilerplate</p></div></div>", True,
        )
        self.assertEqual([block["text"] for block in blocks], ["Slice the carrots."])
        turns = split_turns("#Person1#: Shall we leave?\n#Person2#: Sure.")
        self.assertEqual(turns[-1], ("#Person2#", "Sure."))

    def test_near_duplicates_and_short_utterances(self):
        index = DuplicateIndex(0.8)
        self.assertIsNone(index.add("Could you move the small wooden chair near the window before dinner please?"))
        self.assertEqual(index.add("Could you move the small wooden chair near the window before dinner tonight?"), "near_duplicate")
        self.assertIsNone(index.add("Sure."))
        self.assertEqual(index.add("SURE!"), "exact_duplicate")
        self.assertIsNone(index.add("Sure thing."))

    def test_decision_consistency_and_verbatim_evidence(self):
        row = self.rows[-1]
        valid = labels(row)
        self.assertEqual(decision(row, valid), [])
        with self.assertRaisesRegex(ValueError, "evidence_not_verbatim"):
            decision(row, {**valid, "evidence": "rephrased"})
        with self.assertRaisesRegex(ValueError, "inconsistent_valid_sample"):
            decision(row, {**valid, "context_relevant": False})
        self.assertEqual(decision(row, {**valid, "context_relevant": False, "valid_sample": False}),
                         ["context_relevant_failed"])

    def test_controlled_fallback_and_one_document(self):
        rows = self.rows.copy()
        rows[0] = {**rows[0], "features": {**rows[0]["features"], "frequency_bin": "medium"}}
        rows.append({**rows[1], "sample_id": "alternate-from-same-document"})
        selection, quota = allocate(rows, 42)
        natural = selection["instructions"]["natural"]
        self.assertEqual(len(natural), 80)
        self.assertEqual(quota["instructions"]["exact_matches"], 79)
        self.assertEqual(quota["instructions"]["natural_cells"]["short/common"]["delta"], -1)
        all_rows = [row for domain in selection.values() for split in domain.values() for row in split]
        self.assertEqual(len({row["document_id"] for row in all_rows}), 210)

    def test_resume_adaptive_sampling_and_freeze(self):
        from unittest.mock import patch

        with TemporaryDirectory() as folder:
            base = Path(folder)
            data, reports = base / "data", base / "reports"
            root, config = self.bundle(data)
            _, _, pool, docs = load_pool(root)
            first = base / "first"
            second = data / "validated"
            run_validation(pool, docs, config, first, decide_batch, max_batches=1)
            finished_ids = {row["sample_id"] for row in read_jsonl(first / "validated_candidates.jsonl")}
            self.assertEqual(len(finished_ids), 4)

            def check_skips_prior(batch, documents, settings):
                self.assertTrue(finished_ids.isdisjoint(row["sample_id"] for row in batch))
                return decide_batch(batch, documents, settings)

            run_validation(pool, docs, config, second, check_skips_prior, resume=first)
            status = read_json(second / "validation_status.json")
            self.assertTrue(status["quota_met"])
            self.assertEqual(status["processed"], 210)
            self.assertEqual(status["stop"], "no_further_quota_improvement")

            def unexpected_engine(*args):
                self.fail("Finished checkpoint should need no inference")

            run_validation(pool, docs, config, second, unexpected_engine)
            with self.assertRaisesRegex(ValueError, "Incompatible checkpoint"):
                run_validation(pool, docs, {**config, "seed": 99}, second, unexpected_engine)
            argv = ["sample.py", "--data-dir", str(data), "--reports-dir", str(reports)]
            with patch.object(sys, "argv", argv):
                sample_main()
                with self.assertRaises(SystemExit) as refusal:
                    sample_main()
                self.assertEqual(refusal.exception.code, 1)
            final = data / "final" / "v1"
            manifest = read_json(final / "manifest.json")
            self.assertEqual(manifest["sizes"], {"natural": 160, "development": 10, "reserve": 40})
            self.assertEqual(manifest["dataset_sha256"], digest(manifest["files"]))
            for name, sha in manifest["files"].items():
                self.assertEqual(file_hash(final / name), sha)
                self.assertTrue(all(row["reference_vi"] is None for row in read_jsonl(final / name)))

    def test_shortage_withholds_official_version_and_reports(self):
        from unittest.mock import patch

        with TemporaryDirectory() as folder:
            base = Path(folder)
            data, reports = base / "data", base / "reports"
            root, config = self.bundle(data, self.rows[:20])
            _, _, rows, docs = load_pool(root)
            run_validation(rows, docs, config, data / "validated", decide_batch)
            with patch.object(sys, "argv", ["sample.py", "--data-dir", str(data), "--reports-dir", str(reports)]):
                with self.assertRaises(SystemExit) as refusal:
                    sample_main()
            self.assertEqual(refusal.exception.code, 2)
            self.assertFalse((data / "final" / "v1").exists())
            report = read_json(reports / "sampling_v1.json")
            self.assertGreater(report["quota"]["dialogue"]["shortage"]["natural"], 0)

    @unittest.skipUnless(find_spec("openai_harmony"), "optional CPU check with real Harmony")
    def test_harmony_final_only_json_retry_and_no_truncation(self):
        from types import ModuleType, SimpleNamespace
        from unittest.mock import patch

        from openai_harmony import HarmonyEncodingName, load_harmony_encoding

        encoding = load_harmony_encoding(HarmonyEncodingName.HARMONY_GPT_OSS)
        accepted, malformed, oversized = self.rows[-3:]
        docs = {row["document_id"]: row for row in self.documents}
        docs[oversized["document_id"]]["original_text"] = "Long conversation " * 5000
        generated = []

        class FakeEngine:
            def generate(self, inputs, sampling_params, use_tqdm):
                generated.append(inputs)
                self_test.assertTrue(all(item["structured_outputs"]["json"]["required"] for item in sampling_params))
                answers = []
                for index in range(len(inputs)):
                    analysis = json.dumps(labels(accepted))
                    final = analysis if len(generated) == 1 and index == 0 else "invalid JSON"
                    text = f"<|channel|>analysis<|message|>{analysis}<|end|><|start|>assistant<|channel|>final<|message|>{final}"
                    tokens = encoding.encode(text, allowed_special="all")
                    answers.append(SimpleNamespace(outputs=[SimpleNamespace(finish_reason="stop", token_ids=tokens)]))
                return answers

        self_test = self
        vllm = ModuleType("vllm")
        vllm.SamplingParams = dict
        sampling = ModuleType("vllm.sampling_params")
        sampling.StructuredOutputsParams = dict
        with patch.dict(sys.modules, {"vllm": vllm, "vllm.sampling_params": sampling}):
            infer = make_inference(FakeEngine(), encoding)
            results = infer([accepted, malformed, oversized], docs, {
                "model_id": "fixture", "prompt_version": PROMPT_VERSION, "seed": 42,
                "context_length": 8192, "max_new_tokens": 512, "temperature": 0,
                "reasoning_effort": "low", "json_retries": 1,
            })
        self.assertEqual([len(batch) for batch in generated], [2, 1])
        self.assertEqual([item["status"] for item in results], ["accepted", "invalid_output", "input_too_long"])
        self.assertEqual([item["attempts"] for item in results], [1, 2, 0])
        self.assertIsNone(results[1]["judge"])

    def test_source_ids_are_readable_and_use_one_based_units(self):
        wiki = document_id("instructions", {"page_id": 274338})
        dialogue = document_id("dialogue", {"original_split": "test", "original_id": "test_17"})
        self.assertEqual(sample_id(wiki, {"block": 1, "sentence": 0}), "INS-274338-B002-S01")
        self.assertEqual(sample_id(dialogue, {"turn": 2}), "DLG-TEST-000017-T003")
        self.assertEqual(sample_id(dialogue, {"turn": 2, "sentence": 0}), "DLG-TEST-000017-T003-S01")

    def test_offline_notebook_has_two_valid_cells(self):
        notebook = Path(__file__).resolve().parents[1] / "notebooks" / "01_data_validation.ipynb"
        cells = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
        self.assertEqual(len(cells), 2)
        for cell in cells:
            self.assertEqual(cell["cell_type"], "code")
            source = "".join(cell["source"])
            ast.parse(source)
            for forbidden in ("pip install", "hf_hub_download", "subprocess"):
                self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
