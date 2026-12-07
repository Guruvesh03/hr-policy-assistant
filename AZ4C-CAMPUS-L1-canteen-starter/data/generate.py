"""Makes your own canteen data: data/menu.csv and data/orders.csv.

    python data/generate.py --me your.email@example.com

The same email always gives the same data (we regenerate it to check your answers), and every student's data is a
little different. Please don't edit the files this makes: fix the problems in your code instead.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
MENU = [
    ("Samosa", "Snacks", 15), ("Vada Pav", "Snacks", 20), ("Veg Puff", "Snacks", 18), ("Bread Pakora", "Snacks", 22),
    ("Veg Thali", "Meals", 70), ("Masala Dosa", "Meals", 50), ("Paneer Roll", "Meals", 60), ("Chole Bhature", "Meals", 65),
    ("Masala Chai", "Drinks", 12), ("Cold Coffee", "Drinks", 40), ("Lemon Soda", "Drinks", 25), ("Lassi", "Drinks", 35),
    ("Gulab Jamun", "Desserts", 25), ("Rasmalai", "Desserts", 45), ("Kulfi", "Desserts", 30), ("Fruit Custard", "Desserts", 40),
]
PAYMENTS = ["UPI", "upi", "Upi ", "Cash", "CASH", " cash", "Card", "card"]
FEEDBACK = ["", "", "", "", "tasty", "too oily", "cold when served", "great value", "slow service", "loved it"]
WEEK = [1.05, 1.0, 1.15, 1.0, 0.85, 0.55, 0.25]   # Monday to Sunday: how busy the canteen is


def seed_of(email: str) -> int:
    return int(hashlib.sha256(email.strip().lower().encode()).hexdigest()[:12], 16)


def messy_name(name: str, rng: random.Random) -> str:
    return rng.choice([name, name.upper(), name.lower(), f"  {name}", f"{name} ", name.replace(" ", "  ")])


def poisson(lam: float, rng: random.Random) -> int:
    limit, k, p = math.exp(-lam), 0, rng.random()
    while p > limit:
        k += 1
        p *= rng.random()
    return k


def plan(email: str) -> dict:
    """The canteen's demand for this email: which items sell, how busy each weekday is, how fast it grows."""
    rng = random.Random(seed_of(email))
    unused = set(rng.sample([m[0] for m in MENU], 2))   # two menu items (never the same pair) nobody orders
    sold = [m for m in MENU if m[0] not in unused]
    return {
        "sold": [m[0] for m in sold], "weights": [rng.randint(1, 9) for _ in sold],
        "start": datetime(2026, 7, 6) + timedelta(days=rng.randint(0, 6)), "days": 7 * rng.randint(8, 10),
        "base": rng.randint(55, 80), "growth": rng.uniform(0.003, 0.008),
        "week": [w * rng.uniform(0.9, 1.1) for w in WEEK],
    }


def day_rows(p: dict, t: int, rng: random.Random, prefix: str, first_id: int) -> list[dict[str, str]]:
    """The raw (messy) order rows the billing machine writes on day t (0 = the first day)."""
    day = p["start"] + timedelta(days=t)
    n = poisson(p["base"] * p["week"][day.weekday()] * (1 + p["growth"]) ** t, rng)
    rows: list[dict[str, str]] = []
    for i in range(first_id, first_id + n):
        hour = rng.choices(range(8, 20), weights=[2, 3, 3, 5, 9, 8, 4, 3, 4, 6, 5, 2])[0]
        ts = day.replace(hour=hour, minute=rng.randrange(60))
        name = rng.choices(p["sold"], weights=p["weights"])[0]
        price = next(m[2] for m in MENU if m[0] == name)
        fmt = rng.random()
        when = ts.strftime("%Y-%m-%d %H:%M") if fmt < 0.7 else ts.strftime("%d/%m/%Y %H:%M") if fmt < 0.96 \
            else rng.choice(["", "not recorded", "32/13/2026 25:61"])
        qty = str(rng.choices([1, 2, 3, 4], weights=[60, 25, 10, 5])[0])
        if rng.random() < 0.03:
            qty = rng.choice(["0", "-1", ""])
        if rng.random() < 0.01:
            name = rng.choice(["Pizza", "Momos", "Burger"])   # not on the menu: a typing mistake
        rows.append({
            "order_id": f"{prefix}{i:05d}", "timestamp": when, "student_id": f"S{rng.randint(1, 90):03d}",
            "item": messy_name(name, rng), "qty": qty, "price": rng.choice([f"₹{price}", f"{price}.00", str(price)]),
            "payment": rng.choice(PAYMENTS), "feedback": rng.choice(FEEDBACK),
        })
        if rng.random() < 0.05:
            rows.append(dict(rows[-1]))   # the billing machine sometimes writes an order twice
    return rows


def make(email: str, out: Path = HERE) -> tuple[Path, Path]:
    p = plan(email)
    rng = random.Random(seed_of(email) + 1)
    rows: list[dict[str, str]] = []
    for t in range(p["days"]):
        rows += day_rows(p, t, rng, "ORD", len(rows) + 1)
    out.mkdir(parents=True, exist_ok=True)
    menu_path, orders_path = out / "menu.csv", out / "orders.csv"
    with menu_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "category", "price"])
        w.writerows(MENU)
    with orders_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return menu_path, orders_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--me", required=True, help="the email your invitation was sent to")
    args = ap.parse_args()
    menu, orders = make(args.me)
    print(f"made {menu.name} and {orders.name} for {args.me.strip().lower()}")
