import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from web.annotation import (
    CATEGORIES,
    resolve_label,
    selection_span,
    validate_evaluation,
    whole_span,
)


class AnnotationTests(unittest.TestCase):
    def test_repeated_vietnamese_text_with_utf16_offsets(self):
        text = "mưa 🌧 mưa a\u0301"
        selected = selection_span(text, "target", (7, 10), "mưa")
        self.assertEqual(
            selected, {"scope": "target", "start": 6, "end": 9, "text": "mưa"}
        )
        self.assertIsNone(selection_span(text, "target", (5, 6), "🌧"))
        self.assertIsNone(selection_span(text, "target", (7, 10), "sai"))

    def test_original_crlf_and_combining_mark(self):
        text = "Trời\r\na\u0301"
        selected = selection_span(text, "source", (4, 7), "\na\u0301")
        self.assertEqual(
            selected, {"scope": "source", "start": 4, "end": 8, "text": "\r\na\u0301"}
        )

    def test_taxonomy_structure_and_special_cases(self):
        retained = [
            label["code"]
            for category, value in CATEGORIES.items()
            if category != "SPECIAL"
            for error_type in value["types"]
            for label in error_type.get("subcategories", [error_type])
        ]
        self.assertEqual(len(retained), 27)
        self.assertEqual(len(set(retained)), 27)
        self.assertIsNone(resolve_label("SEM", "lexical-semantics", None))
        self.assertIsNone(resolve_label("SEM", "lexical-semantics", "SEM11"))
        self.assertEqual(
            resolve_label("SEM", "propositional-semantics", "SEM11")["code"], "SEM11"
        )
        self.assertEqual(resolve_label("ORT", "ORT06", None)["code"], "ORT06")

    def test_status_and_error_are_validated(self):
        row = {"source": "It rains.", "translation": "Mưa."}
        error = {
            **whole_span(row["translation"]),
            "category": "SPECIAL",
            "error_type": "OTHER",
            "subcategory": None,
            "code": "OTHER",
            "severity": "Minor",
            "note": "",
        }
        with self.assertRaises(ValueError):
            validate_evaluation("has_errors", [error], row)
        error["note"] = "Sai giá trị số"
        validate_evaluation("has_errors", [error], row)
        with self.assertRaises(ValueError):
            validate_evaluation("has_errors", [error, error], row)
        with self.assertRaises(ValueError):
            validate_evaluation("no_errors", [error], row)
        with self.assertRaises(ValueError):
            validate_evaluation("has_errors", [{**error, "text": "khác"}], row)
        validate_evaluation("no_errors", [], row)
        validate_evaluation("uncertain", [], row)


@unittest.skipUnless(
    os.environ.get("LQM_TEST_DATABASE_URL"), "cần LQM_TEST_DATABASE_URL"
)
class PostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql
        from psycopg.conninfo import make_conninfo

        url = os.environ["LQM_TEST_DATABASE_URL"]
        schema = f"lqm_test_{uuid4().hex}"

        def create_or_drop(statement):
            with psycopg.connect(url) as conn:
                conn.execute(sql.SQL(statement).format(sql.Identifier(schema)))

        create_or_drop("CREATE SCHEMA {}")
        cls.addClassCleanup(create_or_drop, "DROP SCHEMA {} CASCADE")
        cls.enterClassContext(
            patch.dict(
                os.environ,
                DATABASE_URL=make_conninfo(url, options=f"-c search_path={schema}"),
            )
        )

    def test_concurrent_saves_import_resume_and_export(self):
        from scripts.export_data import export_evaluations
        from scripts.import_data import import_translations
        from web import db, service

        db.init()
        fields = ("dialogue", "It rains.", "We are outdoors.", "Trời mưa.", "Mưa.")
        s0 = ("natural", "dialogue-1", "model-test", "S0")
        s1 = ("natural", "dialogue-1", "model-test", "S1")
        self.assertEqual(import_translations({s0: fields, s1: fields}), 2)
        codes = [
            db.create_evaluator("internal" if i < 3 else "external") for i in range(7)
        ]
        evaluators = [db.sign_in(code) for code in codes]
        self.assertEqual(len(set(evaluators)), 7)
        self.assertIsNone(db.sign_in("invalid"))
        with db.connect() as conn:
            ids = {
                row["condition"]: row["id"]
                for row in conn.execute("SELECT id, condition FROM translations")
            }
        barrier = Barrier(6)

        def save_at_once(evaluator_id):
            barrier.wait(timeout=10)
            try:
                service.save_evaluation(evaluator_id, ids["S0"], "no_errors", [], 3)
            except service.EvaluationUnavailable:
                return False
            return True

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(save_at_once, evaluators[:6]))
        self.assertEqual(results.count(True), 3)
        winner = evaluators[results.index(True)]
        state, navigation = service.start(codes[results.index(True)])
        self.assertEqual(state.evaluator_id, winner)
        self.assertEqual(navigation.progress, 1)
        self.assertEqual([row["id"] for row in navigation.samples], [ids["S1"]])
        _, navigation = service.start(codes[-1])
        self.assertEqual([row["id"] for row in navigation.samples], [ids["S1"]])

        error = {
            "scope": "source",
            "start": 0,
            "end": 2,
            "text": "It",
            "category": "SEM",
            "error_type": "propositional-semantics",
            "subcategory": "SEM11",
            "code": "SEM11",
            "severity": "Major",
            "note": "",
        }
        service.save_evaluation(winner, ids["S1"], "has_errors", [error], 9)
        with self.assertRaisesRegex(service.EvaluationUnavailable, "Bạn đã đánh giá"):
            service.save_evaluation(winner, ids["S1"], "has_errors", [error], 9)
        _, navigation = service.start(codes[results.index(True)])
        self.assertEqual(navigation.progress, 2)
        self.assertEqual(navigation.samples, [])
        self.assertEqual(import_translations({s0: fields, s1: fields}), 0)
        with self.assertRaisesRegex(ValueError, "Dữ liệu khác"):
            import_translations({s1: (*fields[:-1], "Bản dịch khác.")})
        with self.assertRaisesRegex(ValueError, "context"):
            import_translations(
                {
                    (*s1[:2], "new-model", "S1"): (
                        *fields[:2],
                        "Different context.",
                        *fields[3:],
                    )
                }
            )

        with TemporaryDirectory() as directory:
            path = Path(directory) / "reviews.jsonl"
            self.assertEqual(export_evaluations(path), 4)
            rows = [
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
            ]
        self.assertEqual(rows[-1]["errors"], [error])
        self.assertEqual(rows[-1]["duration"], 9)
        self.assertEqual(rows[-1]["condition"], "S1")
        self.assertEqual(rows[-1]["evaluator_id"], winner)
        self.assertEqual({row["context"] for row in rows}, {"We are outdoors."})


if __name__ == "__main__":
    unittest.main()
