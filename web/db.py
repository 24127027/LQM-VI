import argparse
import hashlib
import os
import secrets
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

SCHEMA = """
CREATE TABLE IF NOT EXISTS evaluators (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    access_code_hash text NOT NULL UNIQUE,
    "group" text NOT NULL CHECK ("group" IN ('internal', 'external')),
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
    model_code text NOT NULL,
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
"""


def connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Cần đặt biến môi trường DATABASE_URL.")
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=5)


def init():
    with connect() as conn:
        conn.execute(SCHEMA)


def code_hash(code):
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def create_evaluator(group):
    code = secrets.token_urlsafe(24)
    with connect() as conn:
        conn.execute(
            'INSERT INTO evaluators (access_code_hash, "group") VALUES (%s, %s)',
            (code_hash(code), group),
        )
    return code


def sign_in(code):
    with connect() as conn:
        row = conn.execute(
            "SELECT id FROM evaluators WHERE access_code_hash = %s", (code_hash(code),)
        ).fetchone()
    return row["id"] if row else None


def catalog(evaluator_id, limit):
    with connect() as conn, conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        progress = conn.execute(
            "SELECT count(*) AS done FROM evaluations WHERE evaluator_id = %s",
            (evaluator_id,),
        ).fetchone()["done"]
        models = conn.execute(
            "SELECT DISTINCT model_code FROM translations ORDER BY model_code"
        ).fetchall()
        rows = conn.execute(
            """
            SELECT t.id, t.sample_id, t.model_code
            FROM translations t
            WHERE NOT EXISTS (
                SELECT 1 FROM evaluations e
                WHERE e.evaluator_id = %s AND e.translation_id = t.id
            )
            AND (SELECT count(*) FROM evaluations e WHERE e.translation_id = t.id) < %s
            ORDER BY t.model_code, t.sample_id, t.id
            """,
            (evaluator_id, limit),
        ).fetchall()
    return progress, [row["model_code"] for row in models], rows


def get_translation(translation_id):
    if translation_id is None:
        return None
    with connect() as conn:
        return conn.execute(
            """
            SELECT id, sample_id, source, context, reference, translation
            FROM translations WHERE id = %s
            """,
            (translation_id,),
        ).fetchone()


@contextmanager
def evaluation_transaction():
    with connect() as conn, conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
        yield conn


def lock_translation(conn, translation_id):
    return conn.execute(
        "SELECT source, translation FROM translations WHERE id = %s FOR UPDATE",
        (translation_id,),
    ).fetchone()


def lock_evaluator(conn, evaluator_id):
    return conn.execute(
        "SELECT id FROM evaluators WHERE id = %s FOR KEY SHARE",
        (evaluator_id,),
    ).fetchone()


def evaluation_counts(conn, evaluator_id, translation_id):
    return conn.execute(
        """
        SELECT count(*) AS total, coalesce(bool_or(evaluator_id = %s), false) AS already_saved
        FROM evaluations WHERE translation_id = %s
        """,
        (evaluator_id, translation_id),
    ).fetchone()


def insert_evaluation(
    conn, evaluator_id, translation_id, status, errors, duration, taxonomy_version
):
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
            taxonomy_version,
        ),
    )


@contextmanager
def import_transaction():
    with connect() as conn, conn.transaction():
        # Serialize imports so each model receives one stable anonymous code.
        conn.execute("LOCK TABLE translations IN SHARE ROW EXCLUSIVE MODE")
        yield conn


def existing_translations(conn):
    return conn.execute(
        """
        SELECT split, sample_id, model, condition, model_code, domain,
               source, context, reference, translation FROM translations
        """
    )


def insert_translations(conn, rows):
    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO translations
                (split, sample_id, model, condition, domain, source, context, reference,
                 translation, model_code)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            rows,
        )


def read_evaluations():
    with connect() as conn:
        return conn.execute(
            """
            SELECT e.id AS evaluation_id, e.evaluator_id, a."group" AS evaluator_group,
                   e.translation_id, t.sample_id, t.split, t.domain, t.source, t.context,
                   t.reference, t.translation, t.model, t.model_code, t.condition,
                   e.status, e.errors, e.duration, e.taxonomy_version, e.created_at
            FROM evaluations e
            JOIN evaluators a ON a.id = e.evaluator_id
            JOIN translations t ON t.id = e.translation_id
            ORDER BY e.id
            """
        ).fetchall()


def main():
    parser = argparse.ArgumentParser(description="Quản lý PostgreSQL cho LQM-VI.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    evaluator = sub.add_parser("create-evaluator")
    evaluator.add_argument("group", choices=("internal", "external"))
    args = parser.parse_args()
    if args.command == "init":
        init()
        print("Đã khởi tạo các bảng LQM-VI.")
    else:
        print(create_evaluator(args.group))


if __name__ == "__main__":
    main()
