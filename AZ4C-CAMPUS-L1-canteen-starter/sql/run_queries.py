"""Runs your five queries in sql/queries.sql against canteen.db and prints each result. Done for you.

    python sql/run_queries.py
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_queries(path: Path = ROOT / "sql" / "queries.sql") -> dict[int, str]:
    """{question number: its SQL}: the text under each "-- Q<n>" line, comments taken out."""
    parts = re.split(r"^--\s*Q(\d)\b.*$", path.read_text(encoding="utf-8"), flags=re.M)
    out = {}
    for num, body in zip(parts[1::2], parts[2::2]):
        sql = "\n".join(line for line in body.splitlines() if not line.strip().startswith("--")).strip()
        if sql:
            out[int(num)] = sql.rstrip(";")
    return out


if __name__ == "__main__":
    con = sqlite3.connect(ROOT / "canteen.db")
    for n, sql in sorted(read_queries().items()):
        print(f"\nQ{n}")
        for row in con.execute(sql):
            print("  ", row)
