"""Text of scanned PDFs (pictures of paper without a text layer): Windows renders the pages and its built-in OCR engine reads them (ocr.ps1).
Nothing is installed and nothing leaves this computer. Off Windows, or without an OCR language, the answer is simply empty.
The text is remembered per file, size and time in data/ocr_cache.json, so every scan is read once. The original is only read (a temporary copy is rendered).
Origin: HealthView app/ocr.ps1 through the claude-kit module windows-ocr."""
from __future__ import annotations
import json
import os
import re
import shutil
import statistics
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any, Callable

from ...common import safenet
from ...common.fileio import load_json_cache, write_atomic
from ...common.paths import data_path

CACHE_NAME = "ocr_cache.json"
CACHE_MAX = 300                 # files remembered (the oldest leave first)
MAX_PAGES = 10
MAX_BYTES = 40_000_000
TIMEOUT_S = 150
LANG = "de-DE"                  # used when that OCR language is installed, else the languages of the Windows user
SCRIPT = Path(__file__).with_name("ocr.ps1")
_LOCK = threading.Lock()


def _tidy(s: str) -> str:
    """OCR puts stray blanks into numbers ('152, 576,255', '30. 06. 2025'): close them, so amounts and dates can be found."""
    s = re.sub(r"\b(\d{1,2})\s?\.\s?(\d{1,2})\s?\.\s?(\d{4})\b", r"\1.\2.\3", s)
    s = re.sub(r"(?<=\d[.,])(?:[Oo]{2}|0[Oo]|[Oo]0)(?!\w)", "00", s)              # cents read as letters: 50.000,OO
    return re.sub(r"(?<=\d)(?: ([.,]) ?|([.,]) )(?=\d{2,3}(?!\d))", lambda m: m.group(1) or m.group(2), s)


def rows_text(lines: list[list[Any]]) -> str:
    """Page text with one printed row per line. The engine returns the columns of a table as separate pieces; pieces at the same height belong to
    one row (left to right, three blanks between), also when the page was scanned slightly tilted. A piece = [text, x, y, w, h, slope, word height]."""
    if not lines:
        return ""
    wide = [float(ln[5]) for ln in lines if ln[3] > 200 and abs(ln[5]) < 0.1]
    tilt = statistics.median(wide) if wide else 0.0
    tall = statistics.median(float(ln[6]) for ln in lines) or 1.0
    # the first word sits at the left edge of the piece: its height there, moved back to x = 0 along the tilt
    items = sorted((ln[2] + ln[4] / 2 - tilt * (ln[1] + ln[3] / 2), ln[1], str(ln[0])) for ln in lines)
    rows: list[list[tuple[float, float, str]]] = []
    for it in items:
        if rows and it[0] - rows[-1][0][0] < tall * 0.6:
            rows[-1].append(it)
        else:
            rows.append([it])
    return "\n".join(_tidy("   ".join(t for _, _, t in sorted(r, key=lambda i: i[1]))) for r in rows)


def _run_windows(path: Path, max_pages: int, run: Callable[..., Any]) -> str | None:
    """The OCR text of one file; None when the engine could not do its work (so the caller does not remember it)."""
    with tempfile.TemporaryDirectory(prefix="wv_ocr_") as td:
        src, out = Path(td) / ("scan" + path.suffix.lower()), Path(td) / "out.jsonl"
        shutil.copyfile(path, src)
        r = run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), "-InFile", str(src), "-OutFile", str(out),
                 "-Lang", LANG, "-MaxPages", str(max_pages)], capture_output=True, timeout=TIMEOUT_S, check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if not out.exists():
            raise RuntimeError(f"ocr.ps1 wrote no result (exit code {r.returncode})")
        pages = [json.loads(ln) for ln in out.read_text("utf-8-sig").splitlines() if ln.strip()]
    for p in pages:
        if p.get("err"):
            safenet.swallowed("ocr.page", RuntimeError(f"{path.name}: {p['err']}"))
    if not pages or any(p.get("err") for p in pages):
        text = "\n\n".join(rows_text(p.get("lines") or []) for p in pages).strip()
        return text or None
    return "\n\n".join(rows_text(p.get("lines") or []) for p in pages).strip()


def scan_text(path: Path, max_pages: int = MAX_PAGES, run: Callable[..., Any] = subprocess.run, cache_path: Path | None = None) -> str:
    """The text of a scanned PDF, '' when there is none or OCR is not possible here. Never raises."""
    if os.name != "nt":
        return ""
    try:
        st = path.stat()
        if st.st_size > MAX_BYTES:
            return ""
        cf = cache_path or data_path(CACHE_NAME)
        key = f"{path}|{st.st_size}|{int(st.st_mtime)}|{max_pages}"
        with _LOCK:                          # one OCR run at a time; a second caller then finds the answer in the cache
            hit = load_json_cache(cf, {}).get(key)
            if isinstance(hit, str):
                return hit
            text = _run_windows(path, max_pages, run)
            if text is None:
                return ""
            cache = load_json_cache(cf, {})
            cache[key] = text
            write_atomic(cf, json.dumps(dict(list(cache.items())[-CACHE_MAX:]), ensure_ascii=False))
            return text
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        safenet.swallowed("ocr.scan_text", e)
        return ""
