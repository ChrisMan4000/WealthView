"""Grocery orders (Knuspr) in the database: tables, one-time import from an export file, and the read for the Groceries pop-up.
The export file is only a carrier: import it, then delete it. Nothing but the database keeps the data."""
from __future__ import annotations
import base64, json, sqlite3, zipfile
import datetime as dt
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from ...common import safenet
from ..ingest import sniff

SCHEMA = """
CREATE TABLE IF NOT EXISTS groc_orders(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, total REAL, goods REAL, delivery REAL, tip REAL, deposit REAL, credits REAL, items INTEGER);
CREATE TABLE IF NOT EXISTS groc_items(order_id INTEGER NOT NULL, product_id INTEGER NOT NULL, qty REAL, eur REAL);
CREATE TABLE IF NOT EXISTS groc_products(id INTEGER PRIMARY KEY, name TEXT, img TEXT, cat TEXT, sub TEXT, size TEXT, logo BLOB);
CREATE INDEX IF NOT EXISTS groc_items_o ON groc_items(order_id);
"""


# v1.39: Knuspr has ~200 narrow shop categories (and none for products that are no longer sold): they are grouped into 11 plain groups.
# The first rule that matches the shop category (then the product name) wins; the shop category stays in the "sub" column.
GROUPS: list[tuple[str, str]] = [
    ("Tabak", r"davidoff|zigarett|tabak|feuerzeug|hülsen|\br1 blue"),
    ("Haushalt & Drogerie", r"spülmittel|spülmaschin|maschinenreiniger|waschmittel|waschpulver|müllsack|müll|müllbeutel|küchenrolle|küchentücher|zahnpasta|blend-a-med|deodorant|\bdeo\b|shampoo|seife|dusche|duschen|batterien|klebstoff|reiniger|putz|insektizid|dünger|universalerde|wattestäbchen|nivea|lavera|toilettenpapier|3-lagig|natron|anti mück|frosch|somat|finish|ariel|happybrush"),
    ("Getränke", r"radler|bier|saft|schorle|mineralwasser|\bwasser\b|cola|prosecco|aperitif|spritz|tonic|\bwein|likör|limonade|\bsoda\b|gemahlener kaffee|\bkaffee|\btee\b|energy|hohes c|multivitamin|mehrfrucht|baileys"),
    ("Süßes & Snacks", r"schokolad|pralin|marzipan|nougat|fruchtgummi|gummi|bonbon|kaugummi|konfekt|karamell|riegel|snickers|lindt|haribo|ritter sport|hachez|chocolat|süßigkeit|süße snacks|schoko|\beis\b|eis ?(creme|becher)|gelato|sorbet|magnum|florida eis|donut|dessert|pudding|mousse|panna cotta|crème caramel|götterspeise|grütze|cookie|kekse|plätzchen|cantuccini|chips|popcorn|nüsse|nuss|cashew|mandeln|erdnuss|trockenfrüchte|trockenobst|cracker|salzgebäck|snack|pringles|nachos|kakao|amicelli|werther|nimm2|choco|dragees|trüffel|jerky"),
    ("Fleisch & Fisch", r"steak|kalb|rind|lamm|hähnchen|hühn|hack|schinken|salami|wurst|speck|bacon|\bwild|kaninchen|geflügel|schwein|\bente\b|pute|braten|fleisch|pastete|sülze|iberico|jamón|coppa|prosciutto|mortadella|pfefferbeißer|landjäger|gulasch|schnitzel|keule|fisch|lachs|forelle|zander|garnelen|meeresfrüchte|sushi|thunfisch|sashimi|karpfen|wels|barsch|steinbutt|heilbutt|filet mit haut|\bfilet"),
    ("Fertiggerichte", r"pizza|hauptgerichte|tiefkühl|gerichte|suppe|sandwich|wraps|kochmanufaktur|voila chef|knödel|maultasche|tortelloni|lasagne|cannelloni|ofenkäse|küche\b|curry|spätzle|fix produkte"),
    ("Milch & Käse", r"milch|käse|joghurt|jogurt|butter|sahne|quark|skyr|kefir|mozzarella|burrata|brie|camembert|cheddar|margarine|schmalz|parmesan|grana|frischkäse|\beier\b|molkerei|naturell"),
    ("Brot & Backwaren", r"\bbrot|brötchen|baguette|kuchen|konditorei|gebäck|croissant|torte|brezel|laugen|aufbackwaren|schnecke|apfeltasche|muffin|brownie|plunder|blätterteig|feinbackwaren|new york roll|butterkrapfen|\btasche\b"),
    ("Vorrat & Kochen", r"pasta|nudeln|tagliatelle|linguine|fettuccine|spaghetti|\breis\b|reis im|öl\b|essig|balsamico|gewürz|saucen?|soßen?|dressing|pesto|ketchup|senf|mehl|zucker|\bsalz\b|pfeffer|bouillon|brühe|müsli|passata|tomatenmark|konserviert|mayonnaise|tabasco|worcester|marmelade|konfitüre|aufstrich|nussmus|würzpaste|\bfonds?\b|kräuterparadies|flakes|knoblauchpulver|hartweizen|oro di parma|sojasauce|bbq|antipasti|\bhonig"),
    ("Obst & Gemüse", r"obst|gemüse|tomaten|zwiebel|knoblauch|pilz|pfifferling|banane|trauben|melone|beeren|himbeer|erdbeer|apfel|äpfel|birne|orange|zitrus|kartoffel|salat|kräuter|kiwi|nektarine|kirsche|zucchini|mandarine|pflaume|pfirsich|steinfrüchte|maracuja|exoten|quetschies|frisée|paprika|gurke|avocado|\bmango"),
]
OTHER = "Sonstiges"
_RULES = [(g, __import__("re").compile(r, __import__("re").I)) for g, r in GROUPS]


def group_of(shop_cat: str | None, name: str | None) -> str:
    """The plain group of a product: by its Knuspr category first, then by its name; OTHER when nothing fits."""
    for text in (shop_cat or "", name or ""):
        if text.strip():
            for g, rx in _RULES:
                if rx.search(text):
                    return g
    return OTHER


def ensure(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    if "logo" not in {r[1] for r in conn.execute("PRAGMA table_info(groc_products)")}:       # v1.39: product logos live in the database too
        conn.execute("ALTER TABLE groc_products ADD COLUMN logo BLOB")


def import_file(conn: sqlite3.Connection, path: str | Path) -> dict[str, int]:
    """Replace all grocery tables by the content of an export file ({orders, rows, products}); returns the row counts."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    ensure(conn)
    with conn:
        for t in ("groc_orders", "groc_items", "groc_products"):
            conn.execute(f"DELETE FROM {t}")
        conn.executemany("INSERT OR REPLACE INTO groc_orders VALUES(?,?,?,?,?,?,?,?,?)", d["orders"])
        conn.executemany("INSERT INTO groc_items VALUES(?,?,?,?)", d["rows"])
        conn.executemany("INSERT OR REPLACE INTO groc_products(id,name,img,cat,sub,size) VALUES(?,?,?,?,?,?)",
                         [(int(k), v[0], v[1], group_of(v[2], v[0]), v[2] or v[3], v[4]) for k, v in d["products"].items()])
        logos = d.get("logos") or {}
        conn.executemany("UPDATE groc_products SET logo=? WHERE id=?", [(base64.b64decode(b), int(k)) for k, b in logos.items()])
    return {"orders": len(d["orders"]), "items": len(d["rows"]), "products": len(d["products"]), "logos": len(d.get("logos") or {})}


def logos(conn: sqlite3.Connection) -> dict[str, str]:
    """Product logos from the database as {product id: base64 jpeg} (the pop-up shows these instead of loading them from the web)."""
    ensure(conn)
    return {str(i): base64.b64encode(b).decode("ascii") for i, b in conn.execute("SELECT id,logo FROM groc_products WHERE logo IS NOT NULL")}


def overview(conn: sqlite3.Connection) -> dict[str, Any]:
    """Everything the pop-up needs, compact: orders, item rows and products (all aggregation happens in the page)."""
    ensure(conn)
    o = [list(r) for r in conn.execute("SELECT id,ts,total,goods,delivery,tip,deposit,credits,items FROM groc_orders ORDER BY ts")]
    if not o:
        return _from_bookings(conn)
    r = [list(x) for x in conn.execute("SELECT order_id,product_id,qty,eur FROM groc_items")]
    p = {row[0]: row[1:] for row in conn.execute("SELECT id,name,img,cat,sub,size FROM groc_products")}
    return {"orders": o, "rows": r, "products": p}


def import_pending(conn: sqlite3.Connection, path: str | Path) -> dict[str, int] | None:
    """If the carrier file exists: import it into the tables, delete the file, return the counts (else None)."""
    f = Path(path)
    if not f.exists():
        return None
    counts = import_file(conn, f)
    f.unlink()
    return counts


NO_ITEMS = 0        # product id of the one stand-in product for orders whose basket is not known (real Knuspr ids start at 1)


def _folder_orders(folder: Path) -> dict[int, tuple[str, float, float, str]]:
    """The "orders" sheet of every Knuspr data export (.xlsx) in `folder` as {order id: (time, total, delivery, delivery slot)}; newer files win."""
    out: dict[int, tuple[str, float, float, str]] = {}
    num = lambda s: float(s.replace(",", ".") or 0)
    for f in sorted((p for p in folder.glob("*.xlsx") if not p.name.startswith("~$")), key=lambda p: p.stat().st_mtime):
        try:
            nr = 0
            while "order_unique_id" not in (rows := sniff._xlsx_rows(f, nr) or [[]])[0]:
                nr += 1
            col = {name: i for i, name in enumerate(rows[0])}
            for r in rows[1:]:
                r += [""] * (len(col) - len(r))
                day, _, clock = r[col["ordering_time"]].partition(" ")
                ts = dt.datetime.strptime(f"{day} {clock or '12:00'}", "%d.%m.%Y %H:%M").isoformat()
                out[int(r[col["order_unique_id"]].split("_")[0])] = (ts, num(r[col["total_price"]]), num(r[col["delivery_price"]]), r[col["delivery_time"]])
        except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile, ET.ParseError) as exc:
            safenet.swallowed("groceries.folder", exc)      # not a Knuspr export, or locked right now: the next opening tries again
    return out


def import_folder(conn: sqlite3.Connection, folder: str | Path | None) -> int:
    """Add the orders of the Knuspr data exports in `folder` (config.json -> knuspr_dir, only read) that the database does not have yet; returns how many.
    Never twice: an order number already there is skipped, and so is a later add-on to an order, because the scraped total of the first order
    already contains it (the export lists both with the same delivery slot). The export has no baskets: one stand-in row holds the amount."""
    if not folder or not Path(folder).is_dir():
        return 0
    ensure(conn)
    known = dict(conn.execute("SELECT id,total FROM groc_orders"))
    found = _folder_orders(Path(folder))
    extra: dict[str, float] = {}        # per delivery slot: what the known orders hold beyond their own total in the export
    for i, (_, total, _, slot) in found.items():
        if i in known:
            extra[slot] = extra.get(slot, 0) + (known[i] or 0) - total
    new = []
    for i, (ts, total, delivery, slot) in sorted(found.items()):
        if i in known:
            continue
        if total <= extra.get(slot, 0) + .005:
            extra[slot] = extra.get(slot, 0) - total
        else:
            new.append((i, ts, total, round(total - delivery, 2), delivery))
    if new:
        with conn:
            conn.execute("INSERT OR IGNORE INTO groc_products(id,name,img,cat,sub,size) VALUES(?,?,?,?,?,?)", (NO_ITEMS, "Ohne Artikelliste", "", OTHER, "", ""))
            conn.executemany("INSERT INTO groc_orders VALUES(?,?,?,?,?,0,0,0,0)", new)
            conn.executemany("INSERT INTO groc_items VALUES(?,?,1,?)", [(n[0], NO_ITEMS, n[3]) for n in new])
    return len(new)


# ------------------------------------------------------------------ orders straight from Knuspr (knuspr_mcp.py)
def sync_from(conn: sqlite3.Connection) -> dt.date:
    """The day to ask Knuspr from: a week before the newest order, or before the oldest recent order that still has no basket; no orders yet = everything."""
    ensure(conn)
    newest = conn.execute("SELECT max(ts) FROM groc_orders").fetchone()[0]
    if not newest:
        return dt.date(2015, 1, 1)
    recent = (dt.date.fromisoformat(newest[:10]) - dt.timedelta(days=180)).isoformat()
    bare = conn.execute("SELECT min(o.ts) FROM groc_orders o JOIN groc_items i ON i.order_id=o.id WHERE i.product_id=? AND o.ts>=?", (NO_ITEMS, recent)).fetchone()[0]
    return dt.date.fromisoformat(min(newest, bare or newest)[:10]) - dt.timedelta(days=7)


def _basket(order: dict[str, Any]) -> dict[int, tuple[float, float]]:
    """{product id: (quantity, EUR)} of one Knuspr order."""
    out: dict[int, tuple[float, float]] = {}
    for it in order.get("items") or []:
        if it.get("id"):
            q, e = out.get(int(it["id"]), (0.0, 0.0))
            out[int(it["id"])] = (q + float(it.get("quantity") or 0), round(e + float(it.get("totalPrice") or 0), 2))
    return out


def unknown_products(conn: sqlite3.Connection, orders: list[dict[str, Any]]) -> list[int]:
    """Products to ask Knuspr a picture for: new ones, and up to 60 stored ones that have none yet."""
    known = {r[0] for r in conn.execute("SELECT id FROM groc_products")}
    bare = {r[0] for r in conn.execute("SELECT id FROM groc_products WHERE id>0 AND coalesce(img,'')='' ORDER BY id DESC LIMIT 60")}
    return sorted(({p for o in orders for p in _basket(o)} - known) | bare)


def add_pictures(conn: sqlite3.Connection, images: dict[int, str]) -> int:
    """Store the picture path of products that have none; returns how many changed."""
    with conn:
        return sum(conn.execute("UPDATE groc_products SET img=? WHERE id=? AND coalesce(img,'')=''", (img, p)).rowcount for p, img in images.items())


def import_orders(conn: sqlite3.Connection, orders: list[dict[str, Any]], images: dict[int, str]) -> dict[str, int]:
    """Add Knuspr's own orders that are missing and fill in baskets that are missing; an order that already has its basket is never changed.
    An add-on whose products all sit in an earlier order of the same delivery slot is part of that order and not counted again."""
    ensure(conn)
    known = {r[0] for r in conn.execute("SELECT id FROM groc_orders")}
    bare = {r[0] for r in conn.execute("SELECT order_id FROM groc_items WHERE product_id=?", (NO_ITEMS,))}
    slots: dict[str, list[dict[int, float]]] = {}
    added = filled = 0
    with conn:
        for o in sorted(orders, key=lambda o: int(o["id"])):
            oid, basket = int(o["id"]), _basket(o)
            if oid in known and oid not in bare:        # scraped orders: their own basket counts (it holds the add-ons)
                qty = {p: float(q or 0) for p, q in conn.execute("SELECT product_id,sum(qty) FROM groc_items WHERE order_id=? GROUP BY product_id", (oid,))}
            else:
                qty = {p: q for p, (q, _) in basket.items()}
            slot = str((o.get("deliverySlot") or {}).get("timeRange") or oid)
            part = any(all(m.get(p, 0) >= q for p, q in qty.items()) for m in slots.get(slot, []))
            slots.setdefault(slot, []).append(qty)
            if not basket or (oid in known and oid not in bare) or (oid not in known and part):
                continue
            pc = {k: float(v.get("amount") or 0) for k, v in (o.get("priceComposition") or {}).items() if isinstance(v, dict)}
            goods = pc.get("goods", round(sum(e for _, e in basket.values()), 2))
            fees = round(sum(pc.get(k, 0) for k in ("reusableBagsDeposit", "paymentFee", "packagingFee")), 2)
            row = (str(o["orderTime"])[:19], float(o.get("totalPrice") or pc.get("total") or 0), goods, pc.get("delivery", 0), pc.get("courierTip", 0), fees, pc.get("creditsUsed", 0), len(basket))
            conn.execute("DELETE FROM groc_items WHERE order_id=?", (oid,))
            conn.execute("INSERT OR REPLACE INTO groc_orders(ts,total,goods,delivery,tip,deposit,credits,items,id) VALUES(?,?,?,?,?,?,?,?,?)", (*row, oid))
            conn.executemany("INSERT INTO groc_items VALUES(?,?,?,?)", [(oid, p, q, e) for p, (q, e) in basket.items()])
            conn.executemany("INSERT OR IGNORE INTO groc_products(id,name,img,cat,sub,size) VALUES(?,?,?,?,?,?)",
                             [(int(i["id"]), i.get("name") or "?", images.get(int(i["id"]), ""), group_of(None, i.get("name")), "", i.get("textualAmount") or "") for i in o["items"] if i.get("id")])
            added, filled = added + (oid not in known), filled + (oid in known)
    return {"added": added, "filled": filled}


def _from_bookings(conn: sqlite3.Connection) -> dict[str, Any]:
    """v1.39: no Knuspr export in the database -> the pop-up still shows your grocery spending from the bank bookings (category Groceries):
    one 'order' per booking, one 'product' per shop. Item details (what was in the basket) need a Knuspr export."""
    try:
        rows = conn.execute("SELECT date,merchant,-amount FROM spending WHERE category='Groceries' AND amount<0 ORDER BY date").fetchall()
    except sqlite3.Error:
        return {"empty": True}
    if not rows:
        return {"empty": True}
    shops: dict[str, int] = {}
    orders: list[list[Any]] = []
    items: list[list[Any]] = []
    for i, (day, shop, eur) in enumerate(rows, 1):
        name = (shop or "Other").strip() or "Other"
        pid = shops.setdefault(name, len(shops) + 1)
        orders.append([i, f"{day}T12:00:00", round(eur, 2), round(eur, 2), 0, 0, 0, 0, 1])
        items.append([i, pid, 1, round(eur, 2)])
    products = {pid: [name, "", name, "", ""] for name, pid in shops.items()}
    return {"orders": orders, "rows": items, "products": products, "fallback": True}
