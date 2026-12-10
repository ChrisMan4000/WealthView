"""Grocery orders (Knuspr) in the database: tables, one-time import from an export file, and the read for the Groceries pop-up.
The export file is only a carrier: import it, then delete it. Nothing but the database keeps the data."""
from __future__ import annotations
import base64, json, sqlite3
from pathlib import Path
from typing import Any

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
