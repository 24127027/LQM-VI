import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from scripts.export_data import export_evaluations
from scripts.import_data import load_translations
from web import db, service
from web.annotation import (
    CATEGORIES,
    TAXONOMY,
    resolve_label,
    selection_span,
    validate_evaluation,
)


class AnnotationTests(unittest.TestCase):
    def test_repeated_vietnamese_text_with_utf16_offsets(self):
        text = "mưa 🌧 mưa a\u0301"
        self.assertEqual(
            selection_span(text, "target", (7, 10), "mưa"),
            {"scope": "target", "start": 6, "end": 9, "text": "mưa"},
        )
        self.assertIsNone(selection_span(text, "target", (5, 6), "🌧"))
        self.assertIsNone(selection_span(text, "target", (7, 10), "sai"))

    def test_original_crlf_and_combining_mark(self):
        text = "Trời\r\na\u0301"
        self.assertEqual(
            selection_span(text, "source", (4, 7), "\na\u0301"),
            {"scope": "source", "start": 4, "end": 8, "text": "\r\na\u0301"},
        )

    def test_taxonomy_structure(self):
        retained = {
            label["code"]
            for category, value in CATEGORIES.items()
            if category != "SPECIAL"
            for error_type in value["types"]
            for label in error_type.get("subcategories", [error_type])
        }
        self.assertEqual(len(retained), 27)
        self.assertIsNone(resolve_label("SEM", "lexical-semantics", None))
        self.assertIsNone(resolve_label("SEM", "lexical-semantics", "SEM11"))
        self.assertEqual(
            resolve_label("SEM", "propositional-semantics", "SEM11")["code"], "SEM11"
        )

    def test_blank_identity(self):
        with patch.object(db, "get_or_create_evaluator") as find_evaluator:
            with self.assertRaisesRegex(ValueError, "tên hoặc biệt danh"):
                service.start(" \t\n ")
            find_evaluator.assert_not_called()

    def test_incomplete_or_conflicting_review_is_not_saved(self):
        state = service.Session(evaluator_id=1)
        with patch.object(db, "save_evaluation") as save:
            with self.assertRaisesRegex(ValueError, "Hãy chọn Không có lỗi"):
                service.save_current(state, no_errors=False)
            state.errors.append({"code": "UNCERTAIN"})
            with self.assertRaisesRegex(ValueError, "Bỏ chọn Không có lỗi"):
                service.save_current(state, no_errors=True)
            save.assert_not_called()

    def test_add_and_remove_multiple_errors(self):
        row = {"source": "It rains every day.", "translation": "Trời mưa"}
        state = service.Session(evaluator_id=1, row=row)
        self.assertTrue(
            service.select_span(state, row["source"], "source", (9, 18), "every day")
        )
        service.add_error(state, "SEM", "propositional-semantics", "SEM11", "Major", "")
        self.assertTrue(
            service.select_span(state, row["translation"], "target", (0, 8), "Trời mưa")
        )
        with self.assertRaisesRegex(ValueError, "câu nguồn"):
            service.add_error(
                state, "SEM", "propositional-semantics", "SEM11", "Minor", ""
            )
        with self.assertRaisesRegex(ValueError, "mô tả"):
            service.add_error(state, "SPECIAL", "OTHER", None, "Minor", "")
        service.add_error(state, "ORT", "ORT06", None, "Minor", "")
        self.assertEqual([error["code"] for error in state.errors], ["SEM11", "ORT06"])
        self.assertEqual(state.errors[1]["end"], len(row["translation"]))
        self.assertIsNone(state.span)
        validate_evaluation("has_errors", state.errors, row)
        with self.assertRaises(ValueError):
            validate_evaluation("no_errors", state.errors, row)
        with self.assertRaises(ValueError):
            validate_evaluation(
                "has_errors", [{**state.errors[0], "text": "khác"}], row
            )
        service.remove_error(state, 0)
        self.assertEqual([error["code"] for error in state.errors], ["ORT06"])
        service.remove_error(state, 0)
        validate_evaluation("no_errors", state.errors, row)
        validate_evaluation("uncertain", state.errors, row)


@unittest.skipUnless(
    os.environ.get("LQM_TEST_DATABASE_URL"), "cần LQM_TEST_DATABASE_URL"
)
class PostgresTests(unittest.TestCase):
    def setUp(self):
        import psycopg
        from psycopg import sql
        from psycopg.conninfo import make_conninfo

        url = os.environ["LQM_TEST_DATABASE_URL"]
        schema = f"lqm_test_{uuid4().hex}"

        def execute(statement):
            with psycopg.connect(url) as conn:
                conn.execute(sql.SQL(statement).format(sql.Identifier(schema)))

        execute("CREATE SCHEMA {}")
        self.addCleanup(execute, "DROP SCHEMA {} CASCADE")
        self.enterContext(
            patch.dict(
                os.environ,
                DATABASE_URL=make_conninfo(url, options=f"-c search_path={schema}"),
            )
        )
        db.init()

    def test_next_and_save_across_models(self):
        fields = ("dialogue", "It rains.", None, None, "Mưa.")
        db.import_translations(
            {
                ("natural", "dialogue-1", "model-a", "S0"): fields,
                ("reserve", "dialogue-2", "model-b", "S1"): fields,
            }
        )
        state, notice = service.start("  Mưa 🌧  ")
        self.assertEqual(notice, "")
        self.assertEqual(state.evaluator_id, service.start("Mưa 🌧")[0].evaluator_id)
        first = state.row
        self.assertTrue(
            service.select_span(state, first["translation"], "target", (0, 3), "Mưa")
        )
        service.add_error(state, "ORT", "ORT06", None, "Minor", "")
        service.advance(state)
        self.assertNotEqual(state.row["model"], first["model"])
        self.assertEqual(state.errors, [])
        self.assertIsNone(state.span)
        self.assertEqual(db.read_evaluations(), [])

        second = state.row
        _, notice = service.save_current(state, no_errors=True)
        self.assertEqual(notice, "Đã lưu đánh giá.")
        self.assertEqual(state.row, first)
        service.advance(state)
        self.assertEqual(state.row, first)
        self.assertIn(
            "đã đánh giá",
            db.save_evaluation(state.evaluator_id, second["id"], "no_errors", [], 1),
        )
        service.select_span(state, first["translation"], "target", (0, 3), "Mưa")
        service.add_error(state, "SPECIAL", "UNCERTAIN", None, "Minor", "")
        _, notice = service.save_current(state, no_errors=False)
        self.assertIsNone(state.row)
        self.assertIn("không còn bản dịch", notice)
        self.assertEqual(
            [row["status"] for row in db.read_evaluations()], ["no_errors", "uncertain"]
        )

    def test_concurrent_saves_keep_three_independent_evaluations(self):
        fields = ("dialogue", "It rains.", None, None, "Mưa.")
        first = ("natural", "dialogue-1", "model-a", "S0")
        db.import_translations({first: fields})
        states = [service.start(f"Người {i}")[0] for i in range(6)]
        self.assertEqual(len({state.row["id"] for state in states}), 1)
        db.import_translations({("natural", "dialogue-1", "model-b", "S1"): fields})
        barrier = Barrier(len(states))

        def save(state):
            barrier.wait(timeout=10)
            return service.save_current(state, no_errors=True)[1]

        with ThreadPoolExecutor(max_workers=len(states)) as pool:
            notices = list(pool.map(save, states))
        self.assertEqual(notices.count("Đã lưu đánh giá."), 3)
        self.assertEqual(notices.count("Bản dịch vừa đủ ba lượt đánh giá."), 3)
        self.assertEqual({state.row["model"] for state in states}, {"model-b"})
        rows = db.read_evaluations()
        self.assertEqual(len(rows), 3)
        self.assertEqual(len({row["evaluator_id"] for row in rows}), 3)
        self.assertEqual(service.start("Người mới")[0].row["model"], "model-b")

    def test_import_and_export(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            payloads = {
                "sources": {
                    "id": "dialogue-1",
                    "source": "It rains.",
                    "context": "Outside.",
                },
                "references": {"id": "dialogue-1", "source": "Trời mưa."},
                "translations": {"id": "dialogue-1:model-a:S1", "hypothesis": "Mưa."},
            }
            for name, payload in payloads.items():
                (root / name).mkdir()
                (root / name / "natural.jsonl").write_text(
                    json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8"
                )
            records = load_translations(
                root / "sources",
                root / "references",
                [root / "translations"],
                ["natural"],
            )
            self.assertEqual(db.import_translations(records), 1)
            self.assertEqual(db.import_translations(records), 0)
            key, fields = next(iter(records.items()))
            with self.assertRaisesRegex(ValueError, "Dữ liệu khác"):
                db.import_translations({key: (*fields[:-1], "Bản dịch khác.")})

            state, _ = service.start("Kiểm thử")
            service.select_span(state, "It rains.", "source", (0, 2), "It")
            service.add_error(
                state, "SEM", "propositional-semantics", "SEM11", "Major", ""
            )
            service.select_span(state, "Mưa.", "target", (0, 3), "Mưa")
            service.add_error(state, "SPECIAL", "UNCERTAIN", None, "Minor", "")
            errors = state.errors.copy()
            service.save_current(state, no_errors=False)
            output = root / "reviews.jsonl"
            self.assertEqual(export_evaluations(output), 1)
            row = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(row["errors"], errors)
            self.assertEqual(row["status"], "has_errors")
            self.assertEqual(row["condition"], "S1")
            self.assertEqual(row["evaluator_id"], state.evaluator_id)
            self.assertEqual(row["taxonomy_version"], TAXONOMY["version"])
            self.assertEqual(row["context"], "Outside.")
            self.assertEqual(row["reference"], "Trời mưa.")
            self.assertEqual(row["model"], "model-a")
            self.assertTrue(row["created_at"])
