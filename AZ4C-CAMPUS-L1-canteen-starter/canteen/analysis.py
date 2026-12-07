"""Part A: clean the canteen's orders and answer the manager's questions.

Write each function so it does exactly what its docstring says. `load_menu` is done for you.
You may use the standard library, or pandas if you prefer (add it to requirements.txt).
"""
from __future__ import annotations

import csv
from pathlib import Path

PAYMENTS = ("cash", "upi", "card")


def load_menu(path: str | Path) -> dict[str, dict]:
    """The menu as {item: {"category": str, "price": float}}. Done for you."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: {"category": r["category"], "price": float(r["price"])} for r in csv.DictReader(f)}


def load_orders(path: str | Path) -> list[dict]:
    """Every row of the raw orders CSV as a dict of strings (keys = the CSV's header), in file order."""
    raise NotImplementedError


def clean(rows: list[dict], menu: dict[str, dict]) -> list[dict]:
    """The orders you can trust, in file order. For each raw row:

    - an order_id seen before is a duplicate: keep only the first;
    - the timestamp is "YYYY-MM-DD HH:MM" or "DD/MM/YYYY HH:MM"; anything else: drop the row;
    - qty must be a whole number above 0, else drop the row;
    - the item name may have extra spaces or odd capitals ("  SAMOSA", "vada  pav"): tidy it to the menu's name
      (single spaces, Title Case); an item not on the menu: drop the row;
    - payment is cash, upi or card in any case, with spaces around it: store it lower case; anything else: drop;
    - ignore the raw price column: the price is the menu's.

    Each clean order is a dict with exactly these keys:
    {"order_id": str, "ts": datetime, "student_id": str, "item": str, "qty": int, "payment": str, "price": float}
    """
    raise NotImplementedError


def total_revenue(orders: list[dict]) -> float:
    """The money taken: the sum of qty * price, rounded to 2 decimals."""
    raise NotImplementedError


def top_items(orders: list[dict], n: int = 3) -> list[tuple[str, int]]:
    """The n items sold most, as (item, total quantity), most first; a tie goes in alphabetical order."""
    raise NotImplementedError


def busiest_hour(orders: list[dict]) -> int:
    """The hour of the day (0-23) with the most orders (count orders, not quantity); a tie gives the earlier hour."""
    raise NotImplementedError


def revenue_by_day(orders: list[dict]) -> dict[str, float]:
    """Money taken per day as {"YYYY-MM-DD": revenue rounded to 2 decimals}, in date order."""
    raise NotImplementedError
