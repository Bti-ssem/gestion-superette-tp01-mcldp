"""Rayon du magasin : une position où l'on range des produits."""


class Shelf:
    def __init__(self, name, zone):
        if not name.strip():
            raise ValueError("Le nom du rayon est obligatoire.")
        self.shelf_id = None  # attribué par le Store
        self.name = name.strip()
        self.zone = zone
        self._products = []

    @property
    def products(self):
        return list(self._products)

    def add(self, product):
        self._products.append(product)

    def remove(self, product):
        self._products.remove(product)
