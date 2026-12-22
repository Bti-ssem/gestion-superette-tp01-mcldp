"""Journal local des ventes. Les montants sont enregistrés en centimes."""
import sqlite3
from contextlib import closing
from dataclasses import dataclass, astuple
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cents(value):
    return int((Decimal(str(value)) * 100).to_integral_value(rounding=ROUND_HALF_UP))


def amount(value):
    whole = f"{value // 100:,}".replace(",", " ")
    return f"{whole},{value % 100:02d}"


@dataclass(frozen=True)
class Line:
    name: str
    quantity: int
    unit: int
    promotion: str
    total: int


@dataclass(frozen=True)
class Sale:
    number: int
    date: str
    lines: tuple

    @property
    def total(self):
        return sum(line.total for line in self.lines)


class Sales:
    def __init__(self, path=ROOT / "ventes.sqlite3"):
        self.path = path

    def _connect(self):
        db = sqlite3.connect(self.path)
        db.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY, stamp TEXT)")
        db.execute("""CREATE TABLE IF NOT EXISTS lines (
            sale INTEGER, name TEXT, quantity INTEGER, unit INTEGER,
            promotion TEXT, total INTEGER)""")
        return db

    def preview(self, store, cart):
        """Calculer les lignes sans écrire dans le journal ni toucher au stock."""
        if not cart:
            raise ValueError("Panier vide.")
        lines = []
        for key, qty in cart.items():
            product = store.find_product(key)
            if not isinstance(qty, int) or not 0 < qty <= product.quantity:
                raise ValueError(f"Quantité invalide pour {product.get_name()} (stock : {product.quantity}).")
            lines.append(Line(product.get_name(), qty, cents(product.get_price()),
                              store.promotion_of(key).label(), cents(store.price_for(key, qty))))
        return tuple(lines)

    def record(self, store, cart):
        lines = self.preview(store, cart)
        stamp = datetime.now().strftime("%d/%m/%Y %H:%M")
        with closing(self._connect()) as db, db:
            number = db.execute("INSERT INTO sales(stamp) VALUES (?)", (stamp,)).lastrowid
            db.executemany("INSERT INTO lines VALUES (?,?,?,?,?,?)",
                           [(number, *astuple(line)) for line in lines])
        for key, qty in cart.items():
            store.find_product(key).quantity -= qty
        return Sale(number, stamp, tuple(lines))

    def get(self, number):
        with closing(self._connect()) as db:
            row = db.execute("SELECT stamp FROM sales WHERE id=?", (number,)).fetchone()
            items = db.execute("""SELECT name, quantity, unit, promotion, total
                                FROM lines WHERE sale=? ORDER BY rowid""", (number,)).fetchall()
        if not row:
            raise ValueError("Vente introuvable.")
        return Sale(number, row[0], tuple(Line(*item) for item in items))

    def recent(self):
        with closing(self._connect()) as db:
            return db.execute("SELECT id,stamp FROM sales ORDER BY id DESC LIMIT 10").fetchall()
