import argparse
import os
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .annotation import TAXONOMY, validate_evaluation

MAX_EVALUATIONS = 3

SCHEMA = """
CREATE TABLE IF NOT EXISTS evaluators (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS translations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    sample_id text NOT NULL,
    split text NOT NULL,
    domain text NOT NULL,
    source text NOT NULL,
    context text,
    reference text,
    translation text NOT NULL,
    model text NOT NULL,
    condition text NOT NULL,
    UNIQUE (split, sample_id, model, condition)
);

CREATE TABLE IF NOT EXISTS evaluations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    evaluator_id bigint NOT NULL REFERENCES evaluators(id),
    translation_id uuid NOT NULL REFERENCES translations(id),
    status text NOT NULL CHECK (status IN ('has_errors', 'no_errors', 'uncertain')),
    errors jsonb NOT NULL CHECK (jsonb_typeof(errors) = 'array'),
    duration integer NOT NULL CHECK (duration >= 0),
    taxonomy_version text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (evaluator_id, translation_id)
);

CREATE INDEX IF NOT EXISTS evaluations_translation_idx ON evaluations (translation_id);

ALTER TABLE evaluators ADD COLUMN IF NOT EXISTS is_llm boolean NOT NULL DEFAULT false;
ALTER TABLE translations ADD COLUMN IF NOT EXISTS human_review_followup boolean NOT NULL DEFAULT false;
"""


def connect():
    url = os.environ.get("DATABASE_URL")
    if url is None:
        env_file = Path(__file__).resolve().parent.parent / ".env"
        url = dotenv_values(env_file).get("DATABASE_URL")
    if not url:
        raise RuntimeError("Cần đặt DATABASE_URL trong môi trường hoặc tệp .env ở thư mục gốc.")
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=5)


def init():
    try:
        with connect() as conn:
            conn.execute(SCHEMA)
            conn.execute("SELECT name FROM evaluators LIMIT 0")
    except psycopg.errors.UndefinedColumn as error:
        raise RuntimeError(
            "Bảng evaluators thiếu cột name. Hãy kiểm tra schema của database trong DATABASE_URL."
        ) from error


def get_or_create_evaluator(name):
    with connect() as conn:
        return conn.execute(
            """
            INSERT INTO evaluators (name) VALUES (%s)
            ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (name,),
        ).fetchone()["id"]


def random_translation(evaluator_id, current_id):
    with connect() as conn:
        return conn.execute(
            """
            SELECT t.id, t.model, t.source, t.context, t.reference, t.translation
            FROM translations t
            JOIN evaluators reviewer ON reviewer.id = %s
            WHERE NOT EXISTS (
                SELECT 1 FROM evaluations e
                WHERE e.evaluator_id = reviewer.id AND e.translation_id = t.id
            )
            AND (SELECT count(*) FROM evaluations e WHERE e.translation_id = t.id)
                < %s + (t.human_review_followup AND NOT reviewer.is_llm)::int
            ORDER BY t.id IS NOT DISTINCT FROM %s::uuid, random()
            LIMIT 1
            """,
            (evaluator_id, MAX_EVALUATIONS, current_id),
        ).fetchone()


def save_evaluation(evaluator_id, translation_id, status, errors, duration):
    with connect() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
        row = conn.execute(
            """
            SELECT t.source, t.translation,
                   t.human_review_followup AND NOT reviewer.is_llm AS extra_slot
            FROM translations t
            JOIN evaluators reviewer ON reviewer.id = %s
            WHERE t.id = %s
            FOR UPDATE OF t
            """,
            (evaluator_id, translation_id),
        ).fetchone()
        if row is None:
            return "Bản dịch không còn khả dụng."
        # A separate statement after the lock sees any saves that just committed.
        counts = conn.execute(
            """
            SELECT count(*) AS total, bool_or(evaluator_id = %s) AS already_saved
            FROM evaluations WHERE translation_id = %s
            """,
            (evaluator_id, translation_id),
        ).fetchone()
        if counts["already_saved"]:
            return "Bạn đã đánh giá bản dịch này."
        if counts["total"] >= MAX_EVALUATIONS + row["extra_slot"]:
            return "Bản dịch vừa đủ lượt đánh giá."
        validate_evaluation(status, errors, row)
        conn.execute(
            """
            INSERT INTO evaluations
                (evaluator_id, translation_id, status, errors, duration, taxonomy_version)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                evaluator_id,
                translation_id,
                status,
                Jsonb(errors),
                duration,
                TAXONOMY["version"],
            ),
        )
    return "Đã lưu đánh giá."


def import_translations(records):
    with connect() as conn:
        conn.execute("LOCK TABLE translations IN SHARE ROW EXCLUSIVE MODE")
        existing, source_fields = {}, {}
        for row in conn.execute("""
            SELECT split, sample_id, model, condition, domain, source, context, reference,
                   translation
            FROM translations
        """):
            sample = (row["split"], row["sample_id"])
            base = (row["domain"], row["source"], row["context"], row["reference"])
            source_fields[sample] = base
            existing[(*sample, row["model"], row["condition"])] = (
                *base,
                row["translation"],
            )

        inserts = []
        for key, fields in records.items():
            if key in existing:
                if existing[key] != fields:
                    raise ValueError(
                        f"Dữ liệu khác bản ghi đã import: {':'.join(key)}."
                    )
                continue
            sample = key[:2]
            if source_fields.setdefault(sample, fields[:4]) != fields[:4]:
                raise ValueError(
                    f"Câu nguồn, ngữ cảnh hoặc tham chiếu đã khác cho {':'.join(sample)}."
                )
            inserts.append((*key, *fields))
        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO translations
                    (split, sample_id, model, condition, domain, source, context, reference,
                     translation)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                inserts,
            )
    return len(inserts)


def read_evaluations():
    with connect() as conn:
        return conn.execute(
            """
            SELECT e.evaluator_id, u.name AS username, t.sample_id, t.domain, t.source,
                   CASE WHEN t.condition = 'S0' THEN NULL ELSE t.context END AS context,
                   t.reference, t.translation, t.model, e.errors, e.duration, e.created_at
            FROM evaluations e
            JOIN evaluators u ON u.id = e.evaluator_id
            JOIN translations t ON t.id = e.translation_id
            ORDER BY e.id
            """
        ).fetchall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Khởi tạo các bảng LQM-VI.")
    parser.add_argument("command", choices=["init"])
    parser.parse_args()
    init()
    print("Đã khởi tạo các bảng LQM-VI.")
