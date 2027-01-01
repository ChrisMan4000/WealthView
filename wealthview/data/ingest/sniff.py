"""
WealthView - recognise export files by what is INSIDE them, so any file name works. Excel (.xlsx) and JSON payment lists are turned into a CSV copy
under data/converted (the original is only read). Standard library only (PDF text through fund_files.pdf_text).
"""
from __future__ import annotations
import csv
import datetime as dt
import hashlib
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from ...common.parsing import read_text

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
CONVERTED = Path(__file__).resolve().parents[3] / "data" / "converted"


def csv_kind(path: str | Path) -> str | None:
    """'gls' (bank bookings), 'depot', 'paypal' or None, judged by the header columns."""
    try:
        lines = read_text(path).lstrip("\ufeff").splitlines()[:40]
    except (OSError, ValueError):
        return None
    if not lines:
        return None
    first = lines[0]
    if "Buchungstag" in first and "IBAN Auftragskonto" in first:
        return "gls"
    if "Datum" in first and "Transaktionscode" in first:
        return "paypal"
    if any(re.match(r"Name;\s*WKN", line) for line in lines):
        return "depot"
    return None


def _col(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]*", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _xlsx_rows(path: Path, nr: int = 0) -> list[list[str]]:
    """All rows of sheet number `nr` (0 = the first) as text; IndexError when the workbook has fewer sheets."""
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 80_000_000:
            raise ValueError("workbook too large")
        names = set(z.namelist())
        def xml(n: str) -> ET.Element:
            return ET.fromstring(z.read(n))
        shared = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in xml("xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in names else []
        dates: set[int] = set()
        if "xl/styles.xml" in names:
            st = xml("xl/styles.xml")
            own = {f.get("numFmtId"): f.get("formatCode", "") for f in st.iter(NS + "numFmt")}
            xfs = st.find(NS + "cellXfs")
            for i, x in enumerate(xfs if xfs is not None else []):
                fid = x.get("numFmtId", "0")
                if 14 <= int(fid) <= 17 or fid == "22" or re.search(r"y|d", re.sub(r'\[.*?\]|".*?"', "", own.get(fid, "")), re.I):
                    dates.add(i)
        sheet = sorted(n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n))[nr]
        rows = []
        for row in xml(sheet).iter(NS + "row"):
            out: list[str] = []
            for c in row.findall(NS + "c"):
                i = _col(c.get("r", "")) if c.get("r") else len(out)
                out += [""] * (i - len(out))
                t, v = c.get("t"), c.findtext(NS + "v")
                if t == "s" and v is not None:
                    val = shared[int(v)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(NS + "t"))
                elif v is None or t in ("str", "e", "b"):
                    val = v or ""
                elif int(c.get("s", "0")) in dates:
                    val = (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(v)))).strftime("%d.%m.%Y")
                else:
                    f = float(v)
                    val = str(int(f)) if f.is_integer() else repr(round(f, 8)).replace(".", ",")
                out.append(val)
            rows.append(out)
    return rows


PP_COLS = ["Datum", "Uhrzeit", "Name", "Typ", "Status", "W\u00e4hrung", "Brutto", "Geb\u00fchr", "Netto", "Guthaben", "Transaktionscode", "Betreff"]
ENGLISH = {"Date": "Datum", "Time": "Uhrzeit", "Type": "Typ", "Currency": "W\u00e4hrung", "Gross": "Brutto", "Fee": "Geb\u00fchr", "Net": "Netto",
           "Balance": "Guthaben", "Transaction ID": "Transaktionscode", "Subject": "Betreff"}


def _cell(v: object) -> str:
    """a JSON value written the way the German CSV exports write it (dd.mm.yyyy, comma decimals)"""
    if v is None or isinstance(v, (dict, list)):
        return ""
    if isinstance(v, float):
        return f"{v:.8f}".rstrip("0").rstrip(".").replace(".", ",")
    s = str(v)
    d = re.match(r"(\d{4})-(\d{2})-(\d{2})($|T)", s)
    if d:
        return f"{d[3]}.{d[2]}.{d[1]}"
    return s.replace(".", ",") if re.fullmatch(r"-?\d+\.\d{1,2}", s) else s


def _api_row(t: dict) -> dict:
    """one entry of the PayPal transaction search API"""
    i = t.get("transaction_info") or {}
    amount, fee = i.get("transaction_amount") or {}, i.get("fee_amount") or {}
    gross, cost = float(amount.get("value") or 0), float(fee.get("value") or 0)
    when = str(i.get("transaction_initiation_date") or "")
    name = ((t.get("payer_info") or {}).get("payer_name") or {}).get("alternate_full_name")
    status = {"S": "Abgeschlossen", "P": "Ausstehend", "D": "Abgelehnt", "V": "Storniert"}.get(i.get("transaction_status"), "")
    return {"Datum": when, "Uhrzeit": when[11:19], "Name": name, "Typ": i.get("transaction_event_code"), "Status": status,
            "W\u00e4hrung": amount.get("currency_code"), "Brutto": gross, "Geb\u00fchr": cost, "Netto": gross + cost,
            "Guthaben": (i.get("ending_balance") or {}).get("value"), "Transaktionscode": i.get("transaction_id"), "Betreff": i.get("transaction_subject")}


def _json_tables(o: object, depth: int = 0):
    """every list of objects anywhere in the document"""
    if depth > 6:
        return
    if isinstance(o, list) and o and all(isinstance(x, dict) for x in o):
        yield o
    for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []):
        yield from _json_tables(v, depth + 1)


def _json_rows(path: Path) -> tuple[list[str], list[dict], str] | None:
    """(columns, rows, delimiter) of the payment list in a .json file; None when it holds no payments"""
    if path.stat().st_size > 50_000_000:
        return None
    for table in _json_tables(json.loads(path.read_text("utf-8-sig"))):
        if "transaction_info" in table[0]:
            return PP_COLS, [_api_row(t) for t in table], ","
        rows = [{ENGLISH.get(k, k): v for k, v in r.items()} for r in table]
        keys = list(dict.fromkeys(k for r in rows for k in r))
        if {"Datum", "Transaktionscode", "Brutto"} <= set(keys):
            return keys, rows, ","
        if {"Buchungstag", "IBAN Auftragskonto", "Betrag"} <= set(keys):
            return keys, rows, ";"
    return None


def as_export(path: Path) -> tuple[str | None, Path]:
    """(kind, file to import). A .csv is used as it is; a .xlsx is converted first. kind None = not recognised."""
    ext = path.suffix.lower()
    if ext == ".csv":
        return csv_kind(path), path
    if ext == ".json":
        try:
            found = _json_rows(path)
            if not found:
                return None, path
            cols, rows, delim = found
            st = path.stat()
            tag = hashlib.sha1(f"{path}|{st.st_size}|{st.st_mtime_ns}".encode(), usedforsecurity=False).hexdigest()[:10]
            out = CONVERTED / f"{path.stem}.{tag}.csv"
            if not out.exists():
                CONVERTED.mkdir(parents=True, exist_ok=True)
                with open(out, "w", encoding="utf-8-sig", newline="") as fh:
                    w = csv.writer(fh, delimiter=delim)
                    w.writerow(cols)
                    w.writerows([[_cell(r.get(c)) for c in cols] for r in rows])
            return csv_kind(out), out
        except (OSError, ValueError, TypeError, AttributeError):
            return None, path
    if ext != ".xlsx" or path.name.startswith("~$"):
        return None, path
    try:
        st = path.stat()
        tag = hashlib.sha1(f"{path}|{st.st_size}|{st.st_mtime_ns}".encode(), usedforsecurity=False).hexdigest()[:10]
        out = CONVERTED / f"{path.stem}.{tag}.csv"
        if not out.exists():
            rows = _xlsx_rows(path)
            head = next((i for i, r in enumerate(rows[:30]) if {"Buchungstag", "Transaktionscode", "WKN"} & set(r)), None)
            if head is None:
                return None, path
            delim = "," if "Transaktionscode" in rows[head] else ";"
            CONVERTED.mkdir(parents=True, exist_ok=True)
            with open(out, "w", encoding="utf-8-sig", newline="") as fh:
                csv.writer(fh, delimiter=delim).writerows(rows[0 if "WKN" in rows[head] else head:])
        return csv_kind(out), out
    except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile, ET.ParseError):
        return None, path


def report_quarter(path: str | Path) -> tuple[int, int] | None:
    """(year, quarter) when the PDF is a fund investor report or presentation, judged by its text; else None."""
    from .fund_files import pdf_text
    from .ocr import scan_text
    try:
        text = " ".join(pdf_text(path, scan=lambda p: scan_text(p, max_pages=2))[:6000].split())
    except Exception:       # an unreadable PDF is simply not a report
        return None
    m = re.search(r"Investor\s+(?:report|presentation|update)\W{0,5}Q([1-4])\W{0,3}(20\d\d)", text, re.I)
    return (int(m.group(2)), int(m.group(1))) if m else None
