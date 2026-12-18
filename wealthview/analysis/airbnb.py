"""
Airbnb box (v1.43): every Airbnb money movement from the bank (bookings table) and PayPal (paypal_tx), read-only.
No double counting:
  bank    rows with "airbnb" in counterparty or purpose, except rows whose counterparty is PayPal
          (those are only the bank side of a PayPal payment or withdrawal, which the PayPal rows already hold)
  PayPal  completed rows that mention Airbnb, except holds ("Autorisierung"), bank top-ups ("Bankgutschrift")
          and withdrawals to the bank ("Abbuchung")
Output rows: {d: ISO date, v: amount (negative = paid), cur: currency, src: "bank" | "paypal", t: booking type}, newest first.
"""
from __future__ import annotations
import sqlite3
from typing import Any

_PP_SKIP = ("autorisierung", "bankgutschrift", "abbuchung")


def _bank(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    q = ("SELECT date, amount, type FROM bookings WHERE (lower(coalesce(counterparty,'')) LIKE '%airbnb%' OR lower(coalesce(purpose,'')) LIKE '%airbnb%')"
         " AND lower(coalesce(counterparty,'')) NOT LIKE '%paypal%'")
    return [{"d": str(d)[:10], "v": round(float(a or 0), 2), "cur": "EUR", "src": "bank", "t": t or ""} for d, a, t in conn.execute(q)]


def _paypal(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    q = ("SELECT date, gross, currency, type, status FROM paypal_tx"
         " WHERE lower(coalesce(name,'')) LIKE '%airbnb%' OR lower(coalesce(subject,'')) LIKE '%airbnb%'")
    out = []
    for d, g, cur, t, st in conn.execute(q):
        tl = (t or "").lower()
        if (st or "").strip().lower() != "abgeschlossen" or any(s in tl for s in _PP_SKIP):
            continue
        out.append({"d": str(d)[:10], "v": round(float(g or 0), 2), "cur": (cur or "EUR").strip() or "EUR", "src": "paypal", "t": (t or "").strip()})
    return out


def build(conn: sqlite3.Connection | None) -> dict[str, Any] | None:
    """{rows: [...]} or None without a database. A missing table counts as no rows."""
    if conn is None:
        return None
    rows: list[dict[str, Any]] = []
    for part in (_bank, _paypal):
        try:
            rows += part(conn)
        except sqlite3.OperationalError:
            pass
    rows.sort(key=lambda r: (r["d"], r["v"]), reverse=True)
    return {"rows": rows}
