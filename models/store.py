"""Point d'entrée du Modèle : produits, rayons et positionnement."""

from unicodedata import normalize

from models.promotion import NoPromotion
from models.shelf import Shelf


class Store:
    def __init__(self):
        self._products = {}
        self._shelves = {}
        self._last_product_id = 0
        self._last_shelf_id = 0
        self._promotions = {}  # Strategy : numéro de produit -> stratégie
        self._no_promotion = NoPromotion()

    # ----- produits -----
    @staticmethod
    def _reference(product):
        """Les caractéristiques du produit sont stables, sauf le stock."""
        def normalize(value):
            if isinstance(value, str):
                return " ".join(value.split()).casefold()
            return value
        return type(product), {k: normalize(v) for k, v in vars(product).items()
                               if k != "quantity"}

    def matches(self, product):
        key = self._reference(product)
        return [(i, item) for i, item in self.list_products()
                if self._reference(item) == key]

    @staticmethod
    def _rule_key(rule):
        return type(rule), tuple(sorted(vars(rule).items()))

    def active_rules(self):
        return list({self._rule_key(rule): rule
                     for rule in self._promotions.values()}.values())

    def add_product(self, product, rule=None, shelf=None):
        """Fusionner uniquement si les caractéristiques, la règle et le rayon coïncident."""
        rule = self._no_promotion if rule is None else rule
        rule.total_price(product.get_price(), 1)
        if shelf is not None and (shelf not in self.list_shelves()
                                  or shelf.zone != product.get_zone()):
            raise ValueError("Rayon incompatible.")
        matches = self.matches(product)
        if matches and product.quantity <= 0:
            raise ValueError("Le réapprovisionnement exige une quantité positive.")
        for number, existing in matches:
            if (self.shelf_of(existing) is shelf and
                    self._rule_key(self.promotion_of(number)) == self._rule_key(rule)):
                existing.quantity += product.quantity
                return number
        self._last_product_id += 1
        number = self._last_product_id
        self._products[number] = product
        if not isinstance(rule, NoPromotion):
            self._promotions[number] = rule
        if shelf is not None:
            shelf.add(product)
        return number

    def find_product(self, product_id):
        if product_id not in self._products:
            raise ValueError("Produit introuvable.")
        return self._products[product_id]

    def list_products(self):
        """Liste de tuples (numéro, produit)."""
        return list(self._products.items())

    # ----- rayons -----
    @staticmethod
    def _name_key(name):
        return normalize("NFC", " ".join(name.split()).casefold())

    def check_shelf_name(self, name):
        key = self._name_key(name)
        if not key:
            raise ValueError("Le nom du rayon est obligatoire.")
        for shelf in self.list_shelves():
            if self._name_key(shelf.name) == key:
                raise ValueError(f"Le rayon « {shelf.name} » existe déjà (n° {shelf.shelf_id}). "
                                 "Choisissez un autre nom.")

    def create_shelf(self, name, zone):
        self.check_shelf_name(name)
        shelf = Shelf(" ".join(name.split()), zone)
        self._last_shelf_id += 1
        shelf.shelf_id = self._last_shelf_id
        self._shelves[shelf.shelf_id] = shelf
        return shelf

    def find_shelf(self, shelf_id):
        if shelf_id not in self._shelves:
            raise ValueError("Rayon introuvable.")
        return self._shelves[shelf_id]

    def list_shelves(self):
        return list(self._shelves.values())

    def shelf_of(self, product):
        """Rayon où se trouve le produit, ou None s'il n'est pas placé."""
        for shelf in self._shelves.values():
            if product in shelf.products:
                return shelf
        return None

    # ----- positionnement -----
    def place_product(self, product_id, shelf_id=None):
        """Place un produit dans un rayon.

        Sans shelf_id, le rayon de la zone du produit est utilisé ;
        s'il n'existe pas encore, il est créé automatiquement.
        Retourne (rayon, rayon_créé).
        """
        product = self.find_product(product_id)
        created = False
        if shelf_id is None:
            shelf = self._find_shelf_by_zone(product.get_zone())
            if shelf is None:
                base = f"Rayon {product.get_zone()}"
                taken = {self._name_key(s.name) for s in self.list_shelves()}
                name = base
                suffix = 2
                while self._name_key(name) in taken:
                    name = f"{base} ({suffix})"
                    suffix += 1
                shelf = self.create_shelf(name, product.get_zone())
                created = True
        else:
            shelf = self.find_shelf(shelf_id)
            if shelf.zone != product.get_zone():
                raise ValueError(f"Ce rayon est réservé à la zone "
                                 f"« {shelf.zone} ».")
        self._detach(product)
        shelf.add(product)
        return shelf, created

    def remove_from_shelf(self, product_id):
        product = self.find_product(product_id)
        shelf = self.shelf_of(product)
        if shelf is None:
            raise ValueError("Ce produit n'est dans aucun rayon.")
        shelf.remove(product)
        return shelf

    # ----- promotions (Strategy) -----
    def set_promotion(self, product_id, strategy):
        """Associe une stratégie de prix (promotion) à un produit."""
        product = self.find_product(product_id)
        strategy.total_price(product.get_price(), 1)  # vérifie la règle
        self._promotions[product_id] = strategy

    def clear_promotion(self, product_id):
        self.find_product(product_id)
        if product_id not in self._promotions:
            raise ValueError("Ce produit n'a pas de promotion.")
        del self._promotions[product_id]

    def promotion_of(self, product_id):
        """Stratégie du produit (NoPromotion s'il n'a pas de promotion)."""
        self.find_product(product_id)
        return self._promotions.get(product_id, self._no_promotion)

    def price_for(self, product_id, quantity):
        """Prix total d'un achat : le calcul est délégué à la stratégie."""
        product = self.find_product(product_id)
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("La quantité doit être un entier positif.")
        strategy = self.promotion_of(product_id)
        return strategy.total_price(product.get_price(), quantity)

    def _find_shelf_by_zone(self, zone):
        for shelf in self._shelves.values():
            if shelf.zone == zone:
                return shelf
        return None

    def _detach(self, product):
        """Retire le produit de son rayon actuel (déplacement)."""
        shelf = self.shelf_of(product)
        if shelf is not None:
            shelf.remove(product)
