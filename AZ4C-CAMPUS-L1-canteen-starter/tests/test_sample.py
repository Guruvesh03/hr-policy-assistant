"""Sample tests: they fail until you write Parts A and D. Add your own tests next to these: we read them."""
from datetime import datetime

from canteen.analysis import busiest_hour, clean, revenue_by_day, top_items, total_revenue

MENU = {"Samosa": {"category": "Snacks", "price": 15.0}, "Masala Chai": {"category": "Drinks", "price": 12.0}}


def row(order_id, ts, item, qty="1", payment="UPI"):
    return {"order_id": order_id, "timestamp": ts, "student_id": "S001", "item": item, "qty": qty,
            "price": "₹999", "payment": payment, "feedback": ""}


def test_clean_reads_both_date_formats_and_tidies_names():
    out = clean([row("ORD1", "2026-08-14 12:05", "  samosa"), row("ORD2", "14/08/2026 13:10", "MASALA  CHAI")], MENU)
    assert [(o["item"], o["ts"]) for o in out] == [("Samosa", datetime(2026, 8, 14, 12, 5)),
                                                   ("Masala Chai", datetime(2026, 8, 14, 13, 10))]
    assert out[0]["price"] == 15.0 and out[0]["payment"] == "upi"


def test_clean_drops_duplicates_and_broken_rows():
    rows = [row("ORD1", "2026-08-14 12:05", "Samosa"), row("ORD1", "2026-08-14 12:05", "Samosa"),
            row("ORD2", "not recorded", "Samosa"), row("ORD3", "2026-08-14 12:05", "Samosa", qty="0"),
            row("ORD4", "2026-08-14 12:05", "Pizza")]
    assert [o["order_id"] for o in clean(rows, MENU)] == ["ORD1"]


def test_the_managers_numbers():
    orders = clean([row("ORD1", "2026-08-14 12:05", "Samosa", qty="2"), row("ORD2", "2026-08-14 12:40", "Masala Chai"),
                    row("ORD3", "2026-08-15 09:00", "Samosa")], MENU)
    assert total_revenue(orders) == 57.0
    assert top_items(orders, 1) == [("Samosa", 3)]
    assert busiest_hour(orders) == 12
    assert revenue_by_day(orders) == {"2026-08-14": 42.0, "2026-08-15": 15.0}


def test_forecast_shape():
    from datetime import timedelta
    from canteen.forecast import forecast
    start = datetime(2026, 8, 3, 12, 0)   # a Monday
    orders = [{"order_id": f"O{k}", "ts": start + timedelta(days=k), "student_id": "S001", "item": item, "qty": 2,
               "payment": "upi", "price": 15.0} for k in range(21) for item in ("Samosa", "Masala Chai")]
    fc = forecast(orders, days=7)
    assert list(fc) == [f"2026-08-{d}" for d in range(24, 31)]
    assert all(set(day) == {"Samosa", "Masala Chai"} for day in fc.values())
    assert all(isinstance(q, int) and q >= 0 for day in fc.values() for q in day.values())


def test_cooking_plan_lines():
    from canteen.forecast import cooking_plan
    fc = {"2026-08-24": {"Samosa": 10, "Lassi": 3}, "2026-08-25": {"Samosa": 12, "Lassi": 4}}
    lines = cooking_plan(fc)
    assert lines[0].startswith("Lassi: cook 7 over the next 2 days")
    assert lines[1].startswith("Samosa: cook 22 over the next 2 days")
