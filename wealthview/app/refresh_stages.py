"""Stages of the refresh that fill the RunContext: open and sync the database, read the bookings and the depot, save trades and the daily snapshot."""
from __future__ import annotations
import json, sqlite3, sys
from ..common import config, progress, safenet
from ..common.paths import data_path
from ..common.profile import load_profile
from ..common.parsing import iso
from ..common.runcontext import RunContext, db_unchanged_note, run_stage, unchanged_note
from ..common.timeutil import now, today
from ..common.types.bookings import BookingRow, Coverage
from ..common.types.datajson import DataJson, DbBlock
from ..common.types.depot import Depot
from ..common.types.status import SyncReport
from ..data.finance import catrules
from ..data.finance.lots import parse_trades
from ..data.finance.positions import apply_lot_cost, enrich_depot
from ..data.ingest.loaders import GLS_CACHE_NAME
from ..data.ingest import db_accounts, db_import, db_migrate, db_queries, db_schema, fints_sync, keystore, loaders


DB_ERRORS = (sqlite3.Error, OSError, ValueError, KeyError, TypeError)      # what a failing database read can raise


def has_data(conn: sqlite3.Connection) -> bool:
    """True when the database already holds bookings (so an unchanged folder signature means there is nothing to import)."""
    try:
        return bool(conn.execute("SELECT 1 FROM bookings LIMIT 1").fetchone())
    except sqlite3.Error:
        return False


def upgrade_db(conn: sqlite3.Connection) -> str | None:
    """Run the one-time upgrade to sources and accounts when the database is older (v1.19). Returns the reason when it could not be done:
    the database then keeps working in the old shape and the upgrade is tried again at the next refresh."""
    try:
        sources = [vars(s) for s in load_profile().sources]
    except (OSError, ValueError, TypeError) as e:       # unreadable profile: the folders from config.json still describe the old setup
        safenet.swallowed("refresh_stages.upgrade_db", e)
        sources = []
    if not db_migrate.needs_upgrade(conn):
        db_migrate.seed(conn, config.load_config(), sources)      # a new install: its folders become sources once
        return None
    rep = db_migrate.upgrade(conn, data_path(db_schema.DB_NAME), config.load_config(), sources)
    return None if rep["ok"] else (rep["error"] or "unknown error")


def _skipped_sync_report() -> SyncReport:
    """The sync report for a run that found the watched folders unchanged: nothing was imported."""
    return SyncReport(at=now().isoformat(timespec="seconds"), seen=0, unchanged=0, new_files=[], duplicate_files=[], errors=[],
                      new_bookings=0, new_paypal=0, new_depot=0, skipped=True)


def import_new_files(ctx: RunContext, conn: sqlite3.Connection) -> SyncReport:
    """Imports new or changed files from the watched folders, or skips the import (and marks ctx.db_unchanged) when nothing changed."""
    if has_data(conn) and not db_import.folders_changed(conn, config.load_config()):
        ctx.mark_db_unchanged("no new or changed files")
        progress.note("no new files in your folders - all known files skipped")
        return _skipped_sync_report()
    return db_import.sync(conn, config.load_config())


def sync_bank(ctx: RunContext, conn: sqlite3.Connection) -> None:
    """Pulls new bookings over FinTS (a failure only warns)."""
    def bank_sync() -> None:
        places = [x for x in db_accounts.list_sources(conn) if x["source_type"] == "api" and x["connector"] == "fints"]
        r = fints_sync.sync_bank(conn, places, keystore.load, force="--force-bank" in sys.argv, min_hours=float((config.load_config().get("fints") or {}).get("min_hours", 12)), holdings=True)
        if r["status"] != "off":
            ctx.set_status("bank sync", "ok" if r["status"] == "ok" else "warn", r["message"])
            for w in r["warnings"]:
                ctx.add_alert("warn", w)
    run_stage(ctx, "refresh_stages.fints", bank_sync, None, status="bank sync", msg="bank sync failed: ", errors=(OSError, ValueError, KeyError, TypeError, sqlite3.Error, RuntimeError))


def seed_snapshots(ctx: RunContext, conn: sqlite3.Connection) -> None:
    """One-time import of history.json into an empty snapshots table (a failure is only logged)."""
    def seed() -> None:
        hf = data_path("history.json")
        if hf.exists() and not conn.execute("SELECT 1 FROM snapshots LIMIT 1").fetchone():      # one-time import into an empty database
            db_queries.seed_snapshots_from_history(conn, json.loads(hf.read_text("utf-8-sig")))
    run_stage(ctx, "refresh_stages.open_db", seed, None, errors=(OSError, ValueError, KeyError, TypeError, sqlite3.Error))


def open_db(ctx: RunContext) -> tuple[sqlite3.Connection | None, SyncReport | None]:
    """(connection, sync report) - imports new files from the watched folders first. (None, None) if the database cannot be used."""
    conn: sqlite3.Connection | None = None
    try:
        conn = db_schema.connect(data_path(db_schema.DB_NAME))
        postponed = upgrade_db(conn)
        rep = import_new_files(ctx, conn)
        sync_bank(ctx, conn)
        removed = fints_sync.purge_doubles(conn)      # v1.39: double bank-sync bookings (same booking read twice with a shifted balance)
        if removed:
            conn.commit()
            safenet.log.info("removed %d double bookings", removed)
            db_schema.meta_set(conn, "doubles_removed", json.dumps({"n": removed, "at": now().isoformat(timespec="seconds")}))
            conn.commit()
        seed_snapshots(ctx, conn)
        if postponed:
            ctx.set_status("database", "warn", "database upgrade postponed: " + postponed)
        return conn, rep
    except Exception as e:      # broad on purpose: the database is optional, the refresh falls back to reading the files
        safenet.log.warning("database not usable: %s", e)
        ctx.set_status("database", "warn", "database not usable, reading the files directly: " + str(e))
        if conn is not None:
            try:
                conn.close()
            except sqlite3.Error:
                pass
        return None, None


def load_category_rules(ctx: RunContext, conn: sqlite3.Connection | None) -> None:
    """Your saved category corrections (database) -> the classifier. A failure only warns: the built-in rules still work."""
    if conn is None:
        return
    run_stage(ctx, "refresh_stages.load_category_rules", lambda: catrules.load_rules_into_classifier(conn), None, status="database",
              msg="your category rules could not be loaded: ", errors=DB_ERRORS)


def record_snapshot(ctx: RunContext, conn: sqlite3.Connection | None, data: DataJson) -> None:
    """One record per day (the last refresh of the day wins): totals, asset classes, positions, coins."""
    if conn is None:
        return

    def save() -> None:
        t = data["totals"]
        depot, cb = data.get("depot"), data.get("crypto")
        items: list[tuple[str, str, float | None, float | None]] = [
            ("total", "gross", t.get("assets"), None), ("total", "net", t.get("net"), None),
            ("total", "net_after_tax", t.get("net_after_tax"), None), ("total", "liabilities", t.get("liabilities"), None)]
        items += [("class", g["k"], g["v"], None) for g in t.get("groups", [])]
        items += [("position", p["wkn"], p["value"], p["qty"]) for p in (depot["positions"] if depot else [])]
        items += [("coin", h["currency"], h.get("eur"), h.get("amount")) for h in (cb["holdings"] if cb else [])]
        db_queries.record_snapshot_rows(conn, today().isoformat(), items)
    run_stage(ctx, "refresh_stages.record_snapshot", save, None, status="database", msg="snapshot not saved: ", errors=(sqlite3.Error, KeyError, TypeError))


def _safe_counts(conn: sqlite3.Connection) -> dict[str, int | str | None]:
    try:
        return db_queries.counts(conn)
    except DB_ERRORS as exc:
        safenet.swallowed("refresh_stages.counts", exc)
        return {}


def db_block(conn: sqlite3.Connection | None, sync_rep: SyncReport | None, cov: list[Coverage]) -> DbBlock | None:
    """What the page shows about the database (System status / coverage)."""
    if conn is None:
        return None
    try:
        last = json.loads(db_schema.meta_get(conn, "last_import", "null") or "null")
    except (sqlite3.Error, ValueError, TypeError):
        last = None
    f = data_path(db_schema.DB_NAME)
    return DbBlock(file=db_schema.DB_NAME, size_kb=round(f.stat().st_size / 1024) if f.exists() else None, counts=_safe_counts(conn),
                sync=sync_rep, last_import=last, coverage=cov)


def load_rows(ctx: RunContext, conn: sqlite3.Connection | None) -> list[BookingRow]:
    """GLS bookings from the database (or the files as fallback); reports the 'gls' status.
    The database is the primary store. The CSV fallback (loaders.load_gls) is deliberate, for an unusable or empty database; it
    only looks at the GLS DATA folder, while db_import.watched_files also imports the older exports from the folder above it."""
    empty: list[BookingRow] = []
    rows = run_stage(ctx, "refresh_stages.load_gls_rows", lambda: db_queries.load_gls_rows(conn) if conn else empty, empty, status="database",
                     msg="bookings could not be read from the database, reading the files: ", errors=DB_ERRORS)
    if not rows:
        # explicit CSV fallback: the database is the primary store; the CSV scan is only used when it is unusable or empty
        safenet.log.warning("bookings: %s - reading the GLS CSV files directly", "database not usable" if conn is None else "database has no bookings")
        rows, _ = loaders.load_gls(ctx)
    ctx.set_status("gls", "ok" if rows else "off",
           f"{len(rows)} bookings, last {rows[0]['date']:%d.%m.%Y}" + (db_unchanged_note(ctx) if conn else unchanged_note(ctx, GLS_CACHE_NAME)) if rows else "no readable GLS bookings",
           asof=iso(rows[0]["date"]) if rows else None)
    return rows


def load_depot_with_trades(ctx: RunContext, rows: list[BookingRow], conn: sqlite3.Connection | None = None) -> Depot | None:
    """Depot with live quotes, plus the purchases read from the bank bookings (a failure only warns). Reads only - the
    caller saves the trades (see save_trades)."""
    depot = None
    if conn is not None and loaders.has_bank_depot(conn):       # v1.28: the bank's own securities answer is newer than any depot file
        depot = run_stage(ctx, "refresh_stages.load_depot_bank", lambda: loaders.load_depot_db(ctx, conn, bank_only=True), None, status="depot", msg="depot from the bank could not be read: ")
    if depot is None:
        depot = loaders.load_depot(ctx)
    if depot is None and conn is not None:       # no depot file of the old setup: use what the automatic reader stored
        depot = run_stage(ctx, "refresh_stages.load_depot_db", lambda: loaders.load_depot_db(ctx, conn), None, status="depot", msg="depot from the database could not be read: ")
    if depot:
        enrich_depot(ctx, depot)

    def attach_trades() -> None:
        trades = parse_trades(rows)
        if depot:
            for p in depot["positions"]:
                p["trades"] = trades.get(p["wkn"], [])
            depot["trades_from"] = iso(min(r["date"] for r in rows)) if rows else None
            depot["n_trades"] = sum(len(p["trades"]) for p in depot["positions"])
            apply_lot_cost(depot)       # v1.39: P/L only from the units you hold now, never from past sales
    run_stage(ctx, "refresh_stages.load_depot_with_trades", attach_trades, None, status="trades", msg="could not read purchases from the bank bookings: ")
    return depot


def save_trades(ctx: RunContext, conn: sqlite3.Connection | None, rows: list[BookingRow]) -> None:
    """Stores the securities trades parsed from the bank bookings in the database (a failure only warns)."""
    if not conn:
        return
    run_stage(ctx, "refresh_stages.save_trades", lambda: db_queries.store_trades(conn, parse_trades(rows)), None, status="trades",
              msg="could not save purchases to the database: ")