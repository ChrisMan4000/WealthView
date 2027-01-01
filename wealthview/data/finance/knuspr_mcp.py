"""Knuspr orders straight from the shop: a small, read-only client for Knuspr's official MCP server (https://www.knuspr.de/mcp-docs).

Sign-in is Knuspr's own login page in the browser (OAuth 2.1, code + PKCE): WealthView never sees the password. What it gets is a token,
kept in the Windows Credential Manager of this PC. It is never written to a file; only the private installer carries it, inside its encrypted bundle
(one sign-in works on several PCs: Knuspr does not replace the renewal token when it is used).
The server can also fill the cart or file complaints; this client refuses every tool that is not plainly a read (see is_read)."""
from __future__ import annotations
import base64, datetime as dt, hashlib, json, re, secrets, sqlite3, threading, time
import urllib.error, urllib.parse, urllib.request
from typing import Any

from ...common import safenet
from ..ingest import credstore
from . import groceries

MCP_URL = "https://mcp.knuspr.de/mcp"
ISSUER = "https://identity.knuspr.de"
AUTHORIZE, TOKEN, REGISTER = ISSUER + "/oauth2/authorize", ISSUER + "/oauth2/token", ISSUER + "/connect/register"
SCOPE = "openid email roles offline_access"
CALLBACK = "/api/knuspr/callback"
PROTOCOL = "2025-06-18"
TIMEOUT = 30
MAX_ANSWER = 20_000_000
LOGIN_TTL_S = 600               # a started sign-in is valid this long
MAX_PAGES = 60                  # of 15 orders each
SYNC_EVERY_S = 300              # opening the pop-up again within this time asks nothing


class KnusprError(Exception):
    """A plain sentence for the page."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: the token must not travel to another address."""
    def redirect_request(self, *a: Any, **k: Any) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)
_LOCK = threading.RLock()                                   # one token refresh at a time (a refresh token works only once)
_SYNC = threading.Lock()                                     # one sync at a time
_last = {"t": 0.0}
_PENDING: dict[str, tuple[float, str, str, str]] = {}       # state -> (started, code verifier, client id, redirect address)


# ------------------------------------------------------------------ token store
TARGET = "WealthView-Knuspr"                                # entry in the Windows Credential Manager (like the bank PIN and the API keys)
_memory: dict[str, Any] = {}                                # the current access token: short-lived, never written anywhere


def _save(tok: dict[str, Any]) -> None:
    """Keep the access token in memory and only the renewal token in the Credential Manager."""
    _memory.clear()
    _memory.update(tok)
    if not credstore.cred_write(json.dumps({"refresh": tok["refresh"], "client": tok["client"]}), user="knuspr", target=TARGET):
        raise KnusprError("Windows could not store the Knuspr sign-in (Credential Manager)")


def _load() -> dict[str, Any] | None:
    if _memory:
        return _memory
    try:
        return {"access": "", "until": 0.0, **json.loads(credstore.cred_read(TARGET) or "")}
    except ValueError:
        return None


def connected() -> bool:
    return _load() is not None


def disconnect() -> None:
    _memory.clear()
    credstore.cred_delete(TARGET)


# ------------------------------------------------------------------ sign-in
def _post(url: str, data: bytes, headers: dict[str, str]) -> tuple[bytes, Any]:
    req = urllib.request.Request(url, data=data, method="POST", headers={"User-Agent": "mcp-client/1.0", "Accept": "application/json", **headers})
    with safenet.open_with(_OPENER, req, TIMEOUT) as r:
        return r.read(MAX_ANSWER), r.headers


def start(port: int) -> str:
    """Register this program with Knuspr (no account data is sent) and return the address of Knuspr's login page."""
    redirect = f"http://127.0.0.1:{port}{CALLBACK}"
    body = {"client_name": "Local MCP client", "redirect_uris": [redirect], "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"], "token_endpoint_auth_method": "none", "scope": SCOPE}
    try:
        client = json.loads(_post(REGISTER, json.dumps(body).encode(), {"Content-Type": "application/json"})[0])["client_id"]
    except (*safenet.NET_ERRORS, KeyError, TypeError) as exc:
        raise KnusprError("Knuspr did not accept the connection request, try again later") from exc
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    with _LOCK:
        now = time.time()
        for k in [k for k, v in _PENDING.items() if now - v[0] > LOGIN_TTL_S]:
            del _PENDING[k]
        _PENDING[state] = (now, verifier, client, redirect)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return AUTHORIZE + "?" + urllib.parse.urlencode({"response_type": "code", "client_id": client, "redirect_uri": redirect, "scope": SCOPE, "state": state,
                                                     "code_challenge": challenge, "code_challenge_method": "S256", "resource": MCP_URL})


def _token(form: dict[str, str]) -> dict[str, Any]:
    raw, _ = _post(TOKEN, urllib.parse.urlencode(form).encode(), {"Content-Type": "application/x-www-form-urlencoded"})
    t = json.loads(raw)
    return {"access": t["access_token"], "refresh": t.get("refresh_token") or form.get("refresh_token"), "until": time.time() + float(t.get("expires_in") or 300),
            "client": form["client_id"]}


def finish(state: str, code: str) -> None:
    """Knuspr sent the browser back: swap the one-time code for a token. Only a sign-in started here (state) counts, and only once."""
    with _LOCK:
        started, verifier, client, redirect = _PENDING.pop(state, (0.0, "", "", ""))
    if not code or time.time() - started > LOGIN_TTL_S:
        raise KnusprError("this sign-in was not started here or is too old: press Connect Knuspr again")
    try:
        _save(_token({"grant_type": "authorization_code", "code": code, "redirect_uri": redirect, "client_id": client, "code_verifier": verifier, "resource": MCP_URL}))
    except (*safenet.NET_ERRORS, KeyError, TypeError) as exc:
        raise KnusprError("Knuspr did not finish the sign-in: press Connect Knuspr again") from exc


def _access() -> str:
    """A valid access token; renewed when it is about to end."""
    with _LOCK:
        tok = _load()
        if not tok:
            raise KnusprError("not connected to Knuspr")
        if tok["until"] - 60 < time.time():
            try:
                tok = _token({"grant_type": "refresh_token", "refresh_token": tok["refresh"] or "", "client_id": tok["client"]})
            except urllib.error.HTTPError as exc:
                if exc.code in (400, 401):                  # the sign-in ended; a network problem keeps it
                    disconnect()
                    raise KnusprError("the Knuspr sign-in has ended: press Connect Knuspr again") from exc
                raise KnusprError("Knuspr cannot be reached right now") from exc
            except (*safenet.NET_ERRORS, KeyError, TypeError) as exc:
                raise KnusprError("Knuspr cannot be reached right now") from exc
            _save(tok)
        return str(tok["access"])


# ------------------------------------------------------------------ MCP
_WRITES = re.compile(r"add|create|update|delete|remove|set|submit|cancel|repeat|reorder|send|claim|complain|checkout|share|clear|change|apply|contact|pay", re.I)
_READS = re.compile(r"^(get|fetch|list|search|read|show|view|find)", re.I)


def is_read(tool: dict[str, Any]) -> bool:
    """Only plain reads may be called: the name starts like one, holds no writing word, and the server does not say otherwise."""
    name, hints = str(tool.get("name") or ""), tool.get("annotations") or {}
    return bool(_READS.search(name)) and not _WRITES.search(name) and hints.get("readOnlyHint") is not False and not hints.get("destructiveHint")


class Session:
    """One conversation with the MCP server."""

    def __init__(self) -> None:
        self.sid, self.n = "", 0
        self._rpc("initialize", {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "mcp-client", "version": "1.0"}})
        self._rpc("notifications/initialized", None, notify=True)
        self.tools: dict[str, dict[str, Any]] = {}
        cursor = ""
        for _ in range(20):
            got = self._rpc("tools/list", {"cursor": cursor} if cursor else {})
            self.tools.update({t["name"]: t for t in got.get("tools") or []})
            cursor = got.get("nextCursor") or ""
            if not cursor:
                break

    def _rpc(self, method: str, params: dict[str, Any] | None, notify: bool = False) -> dict[str, Any]:
        msg: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self.n += 1
            msg["id"] = self.n
        head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": "Bearer " + _access(), "MCP-Protocol-Version": PROTOCOL}
        if self.sid:
            head["Mcp-Session-Id"] = self.sid
        try:
            raw, got = _post(MCP_URL, json.dumps(msg).encode(), head)
        except urllib.error.HTTPError as exc:
            raise KnusprError("Knuspr refused the sign-in: press Connect Knuspr again" if exc.code == 401 else f"Knuspr answered with error {exc.code}") from exc
        except safenet.NET_ERRORS as exc:
            raise KnusprError("Knuspr cannot be reached right now") from exc
        self.sid = got.get("Mcp-Session-Id") or self.sid
        if notify:
            return {}
        for m in _messages(raw.decode("utf-8", "replace")):
            if m.get("id") == self.n:
                if m.get("error"):
                    raise KnusprError("Knuspr: " + str((m["error"] or {}).get("message"))[:200])
                return dict(m.get("result") or {})
        raise KnusprError("Knuspr sent an answer that could not be read")

    def call(self, name: str, args: dict[str, Any]) -> Any:
        """The answer of one reading tool, as data (or text when it is not JSON)."""
        if not is_read(self.tools.get(name) or {}):
            raise KnusprError(f"{name} is not a reading tool")
        r = self._rpc("tools/call", {"name": name, "arguments": args})
        text = "\n".join(str(c.get("text") or "") for c in r.get("content") or [] if c.get("type") == "text")
        if r.get("isError"):
            raise KnusprError("Knuspr: " + text[:200])
        if r.get("structuredContent") is not None:
            return r["structuredContent"]
        try:
            return json.loads(text)
        except ValueError:
            return text


def _messages(text: str) -> list[dict[str, Any]]:
    """The JSON-RPC messages of an answer: plain JSON or an event stream."""
    parts = [text] if text.lstrip().startswith(("{", "[")) else \
        ["\n".join(ln[5:].strip() for ln in ev.splitlines() if ln.startswith("data:")) for ev in re.split(r"\r?\n\r?\n", text)]
    out: list[dict[str, Any]] = []
    for p in parts:
        try:
            m = json.loads(p)
        except ValueError:
            continue
        out += [x for x in (m if isinstance(m, list) else [m]) if isinstance(x, dict)]
    return out


# ------------------------------------------------------------------ orders
def _result(s: Session, tool: str, args: dict[str, Any]) -> dict[str, Any]:
    r = s.call(tool, args)
    r = r.get("result", r) if isinstance(r, dict) else None
    if not isinstance(r, dict):
        raise KnusprError("Knuspr sent an answer that could not be read")
    if r.get("success") is False:
        raise KnusprError("Knuspr: " + str(r.get("message") or "the orders could not be read")[:200])
    return r


def _day(order: dict[str, Any]) -> dt.date:
    """The delivery day (never before the order day), to page back by date."""
    slot = str((order.get("deliverySlot") or {}).get("timeRange") or "")
    return dt.date.fromisoformat((slot if re.match(r"\d{4}-\d\d-\d\d", slot) else str(order["orderTime"]))[:10])


def fetch_orders(s: Session, since: dt.date) -> list[dict[str, Any]]:
    """Every delivered order since that day. Knuspr answers at most 15 orders, newest first: the next question ends at the oldest day of the last
    answer, until nothing new comes."""
    got: dict[int, dict[str, Any]] = {}
    until = dt.date.today() + dt.timedelta(days=1)
    for _ in range(MAX_PAGES):
        if until <= since:
            break
        page = _result(s, "fetch_orders", {"date_from": since.isoformat(), "date_to": until.isoformat(), "order_type": "delivered"}).get("orders") or []
        new = [o for o in page if o.get("id") and o.get("orderTime") and o["id"] not in got]
        if not new:
            break
        got.update({int(o["id"]): o for o in new})
        until = min(until, min(_day(o) for o in page) + dt.timedelta(days=1))
    return list(got.values())


def _details(s: Session, ids: list[int]) -> dict[int, str]:
    """Picture path per product (only products still sold have one); optional, so a failure only costs the pictures."""
    out: dict[int, str] = {}
    for i in range(0, len(ids), 30):
        try:
            r = _result(s, "get_product_details", {"product_ids": ids[i:i + 30], "include_description": False})
        except KnusprError as exc:
            safenet.swallowed("knuspr.details", exc)
            break
        for k, v in r.items():
            img = str(v.get("image") or "") if isinstance(v, dict) else ""
            path = "/" + urllib.parse.urlparse(img).path.lstrip("/")       # a full address or only a path: the page adds the picture server itself
            if k.isdigit() and len(path) > 1:
                out[int(k)] = path
    return out


def sync(conn: sqlite3.Connection) -> dict[str, Any]:
    """Bring the database up to date with the orders at Knuspr: {"added", "filled"} (orders that are new / whose missing basket was filled in)."""
    with _SYNC:
        if time.time() - _last["t"] < SYNC_EVERY_S:
            return {"added": 0, "filled": 0, "pictures": 0}
        since = groceries.sync_from(conn)
        s = Session()
        orders = fetch_orders(s, since)
        unknown = groceries.unknown_products(conn, orders)
        images = _details(s, unknown) if unknown else {}
        counts = groceries.import_orders(conn, orders, images)
        counts["pictures"] = groceries.add_pictures(conn, images)
        _last["t"] = time.time()
        return counts
