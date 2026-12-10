"""WealthView - refresh progress for the dashboard bar: one small JSON file that the page polls (/api/refresh/progress).
The refresh runs in its own process, so a file is the simplest shared place. Never raises: progress is only a nice-to-have."""
from __future__ import annotations
import json, time
from typing import Any
from .fileio import write_atomic
from .paths import data_path

NAME = "refresh_progress.json"
_S: dict[str, Any] = {}


def _save() -> None:
    _S["t"] = time.time()
    try:
        write_atomic(data_path(NAME), json.dumps(_S))
    except (OSError, ValueError, TypeError):
        pass


def begin(total: int) -> None:
    _S.clear()
    _S.update(running=True, n=total, i=0, stage="starting", detail="", seen=0, skipped=0, new=0, files=0, t0=time.time())
    _save()


def stage(i: int, name: str) -> None:
    _S.update(i=i, stage=name, detail="")
    _save()


def note(detail: str, **counts: int) -> None:
    """what the refresh is doing right now (a file name, a source); counts: files, seen, skipped, new"""
    _S["detail"] = detail
    _S.update(counts)
    _save()


def finish(ok: bool = True) -> None:
    _S.update(running=False, ok=ok, i=_S.get("n", 0), stage="done" if ok else "failed", detail="")
    _save()


def read() -> dict[str, Any]:
    """the last state; a run that has not written for 10 minutes counts as not running (it crashed)"""
    try:
        d = json.loads(data_path(NAME).read_text("utf-8"))
    except (OSError, ValueError):
        return dict(running=False)
    if d.get("running") and time.time() - d.get("t", 0) > 600:
        d["running"] = False
    return d
