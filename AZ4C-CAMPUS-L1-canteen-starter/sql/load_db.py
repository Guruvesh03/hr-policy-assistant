"""Loads your cleaned data (Part A's clean()) into canteen.db for Part B. Done for you: run it after Part A works.

    python sql/load_db.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SCHEMA = """
CREATE TABLE menu   (item TEXT PRIMARY KEY, category TEXT NOT NULL, price REAL NOT NULL);
CREATE TABLE orders (order_id TEXT PRIMARY KEY, ts TEXT NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL,
                     student_id TEXT NOT NULL, item TEXT NOT NULL REFERENCES menu(item), qty INTEGER NOT NULL,
                     payment TEXT NOT NULL);
"""


def build(db_path: Path, menu: dict, orders: list[dict]) -> Path:
    """A fresh database from a menu and clean orders (the panel builds one the same way from its own cleaning)."""
    db_path.unlink(missing_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO menu VALUES (?, ?, ?)", [(k, v["category"], v["price"]) for k, v in menu.items()])
    con.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (o["order_id"], o["ts"].strftime("%Y-%m-%d %H:%M"), o["ts"].strftime("%Y-%m-%d"), o["ts"].hour,
         o["student_id"], o["item"], o["qty"], o["payment"]) for o in orders])
    con.commit()
    con.close()
    return db_path


if __name__ == "__main__":
    from canteen.analysis import clean, load_menu, load_orders
    menu = load_menu(ROOT / "data" / "menu.csv")
    orders = clean(load_orders(ROOT / "data" / "orders.csv"), menu)
    print("loaded", len(orders), "orders into", build(ROOT / "canteen.db", menu, orders).name)
