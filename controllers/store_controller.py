"""Contrôleur : fait le lien entre la Vue et le Modèle."""
import sqlite3
from models.sales import Sales, amount
from models.invoice import ReportLabAdapter
from models.product import ZONES
from models.promotion import (NoPromotion, FixedAmountStrategy, PercentageStrategy,
                              ThreeForTwoStrategy)
from models.product_creator import (BakeryProductCreator, BeverageCreator,
                                    DairyProductCreator, FruitCreator,
                                    VegetableCreator)


def to_text(text):
    if not text:
        raise ValueError
    return text


def to_float(text):
    return float(text.replace(",", "."))


def to_int(text):
    return int(text)


class StoreController:
    def __init__(self, store, view, sales=None, exporter=None):
        self.sales = sales or Sales()
        self.exporter = exporter or ReportLabAdapter()
        self._services = {"1": ("Générer une facture PDF", self._invoice)}
        self.store = store
        self.view = view
        self._actions = {
            "1": self._create_product,
            "2": self._show_products,
            "3": self._create_shelf,
            "4": self._place_product,
            "5": self._remove_from_shelf,
            "6": self._display_plan,
            "7": self._set_promotion,
            "8": self._clear_promotion,
            "9": self._sale,
            "10": self._requested_services,
        }
        # Strategy : le contrôleur associe le choix du gérant à une règle.
        # numéro -> (libellé, classe de la stratégie, paramètre demandé)
        self._promotions = {
            "1": ("Pourcentage", PercentageStrategy,
                  ("Réduction en %", to_float)),
            "2": ("Montant fixe par unité", FixedAmountStrategy,
                  ("Réduction en DA", to_float)),
            "3": ("3 pour le prix de 2", ThreeForTwoStrategy, None),
        }
        # Le contrôleur associe le choix de l'utilisateur à un créateur.
        # numéro -> (libellé, créateur, champs propres au type)
        self._types = {
            "1": ("Fruit", FruitCreator(),
                  [("origin", "Origine", to_text)]),
            "2": ("Légume", VegetableCreator(),
                  [("origin", "Origine", to_text)]),
            "3": ("Produit laitier", DairyProductCreator(),
                  [("expiry_date", "Date d'expiration (JJ/MM/AAAA)",
                    to_text)]),
            "4": ("Boisson", BeverageCreator(),
                  [("volume_l", "Volume en litres", to_float)]),
            "5": ("Boulangerie", BakeryProductCreator(),
                  [("flour_type", "Type de farine", to_text)]),
        }

    def run(self):
        try:
            while True:
                self.view.show_menu()
                choice = self.view.ask("Votre choix : ")
                if choice == "0":
                    break
                self._execute(self._actions, choice)
        except (KeyboardInterrupt, EOFError):
            self.view.show_message("")
        self.view.show_message("Au revoir !")

    def _execute(self, actions, choice):
        action = actions.get(choice)
        if action is None:
            self.view.show_error("Choix invalide.")
            return
        try:
            action()
        except (ValueError, OSError, sqlite3.Error, OverflowError) as error:
            self.view.show_error(str(error))

    # ----- produits, rayons, plan -----
    def _create_product(self):
        self.view.show_choices("Type de produit :", {
            number: entry[0] for number, entry in self._types.items()})
        entry = self._types.get(self.view.ask("Type : "))
        if entry is None:
            raise ValueError("Type inconnu.")
        _, creator, extra_fields = entry

        data = {
            "name": self._ask_value("Nom", to_text),
            "price": self._ask_value("Prix en DA", to_float),
            "quantity": self._ask_value("Quantité", to_int),
        }
        for key, label, convert in extra_fields:
            data[key] = self._ask_value(label, convert)

        product = creator.create_product(**data)
        matches = self.store.matches(product)
        if not matches:
            number = self.store.add_product(product)
            self.view.show_message(f"Produit créé : [{number}] {product.get_name()}")
            return
        if product.quantity <= 0:
            raise ValueError("La quantité à ajouter doit être positive.")
        self._receive(product, matches)

    def _option(self, title, choices, back=None):
        self.view.show_choices(title, {**choices, "0": back or "Annuler l’ajout"})
        while True:
            choice = self.view.ask("Votre choix : ")
            if choice == "0":
                if back:
                    return None
                raise ValueError("Ajout annulé. Stock inchangé.")
            if choice in choices:
                return choice
            self.view.show_error("Choix invalide.")

    def _receive(self, product, matches):
        def describe(i, item):
            shelf = self.store.shelf_of(item)
            return (f"[{i}] {item.get_name()} | Stock : {item.quantity} | "
                    f"{self.store.promotion_of(i).label()} | "
                    f"{shelf.name if shelf else 'Non placé'}")

        self.view.show_message(f"Arrivage : {product.quantity} unité(s). Stock encore inchangé.")
        if len(matches) == 1:
            base, old = matches[0]
        else:
            key = self._option("Choisir la fiche de référence", {
                str(i): describe(i, item) for i, item in matches})
            base, old = int(key), self.store.find_product(int(key))
        self.view.show_message("Fiche existante : " + describe(base, old))
        rule = self._incoming_rule(product, self.store.promotion_of(base))
        shelf = self._incoming_shelf(product, self.store.shelf_of(old))
        number = self.store.add_product(product, rule, shelf)
        status = "Stock augmenté" if number in dict(matches) else "Nouvelle fiche créée"
        self.view.show_message(status + " : " + describe(number, self.store.find_product(number)))

    def _incoming_rule(self, product, original):
        rules = self.store.active_rules()
        while True:
            choices = {"1": f"Même règle ({original.label()})",
                       "2": "Choisir une promotion existante",
                       "3": "Créer une promotion", "4": "Sans promotion"}
            choice = self._option("Promotion des nouvelles unités", choices)
            if choice == "1":
                return original
            if choice == "4":
                return NoPromotion()
            if choice == "2":
                if not rules:
                    self.view.show_error("Aucune promotion active.")
                    continue
                index = self._option("Promotions actives", {
                    str(i): rule.label() for i, rule in enumerate(rules, 1)},
                    back="Retour au choix de la promotion")
                if index is None:
                    continue
                rule = rules[int(index) - 1]
            try:
                if choice == "3":
                    rule = self._read_rule()
                rule.total_price(product.get_price(), 1)
                return rule
            except ValueError as error:
                self.view.show_error(str(error))

    def _incoming_shelf(self, product, original):
        zone = product.get_zone()
        while True:
            choice = self._option("Emplacement des nouvelles unités", {
                "1": "Même emplacement que la fiche existante",
                "2": "Choisir un autre rayon compatible",
                "3": "Créer un nouveau rayon", "4": "Laisser non placé"})
            if choice == "1":
                return original
            if choice == "4":
                return None
            if choice == "3":
                try:
                    shelf = self._create_shelf(zone)
                    if shelf is None:
                        continue
                    return shelf
                except ValueError as error:
                    self.view.show_error(str(error))
                    continue
            choices = {str(s.shelf_id): s.name for s in self.store.list_shelves()
                       if s.zone == zone and s is not original}
            if choices:
                key = self._option("Rayons compatibles", choices,
                                   back="Retour au choix de l’emplacement")
                if key is None:
                    continue
                return self.store.find_shelf(int(key))
            self.view.show_error("Aucun autre rayon compatible. Choisissez 3 pour en créer un.")

    def _show_products(self):
        rows = [(product_id, product, self.store.shelf_of(product),
                 self.store.promotion_of(product_id).label())
                for product_id, product in self.store.list_products()]
        self.view.show_products(rows)

    def _create_shelf(self, zone=None):
        while True:
            name = self.view.ask("Nom du rayon (0 pour revenir) : ").strip()
            if name == "0":
                return None
            try:
                self.store.check_shelf_name(name)
                break
            except ValueError as error:
                self.view.show_error(str(error))
        zone = zone or self._ask_zone()
        shelf = self.store.create_shelf(name, zone)
        self.view.show_message(f"Rayon créé : [{shelf.shelf_id}] {shelf.name}")

        return shelf

    def _place_product(self):
        self._show_products()
        self._display_plan()
        product_id = self._ask_value("ID du produit", to_int)
        text = self.view.ask("N° du rayon (Entrée = automatique) : ")
        shelf_id = self._convert("N° du rayon", to_int, text) if text else None
        shelf, created = self.store.place_product(product_id, shelf_id)
        if created:
            self.view.show_message(
                f"Rayon créé automatiquement : {shelf.name}")
        name = self.store.find_product(product_id).get_name()
        self.view.show_message(f"« {name} » placé dans « {shelf.name} ».")

    def _remove_from_shelf(self):
        self._show_products()
        product_id = self._ask_value("ID du produit", to_int)
        shelf = self.store.remove_from_shelf(product_id)
        name = self.store.find_product(product_id).get_name()
        self.view.show_message(f"« {name} » retiré du rayon « {shelf.name} ».")

    def _display_plan(self):
        self.view.show_plan(self.store.list_shelves())

    # ----- promotions (Strategy) -----
    def _set_promotion(self):
        self._show_products()
        product_id = self._ask_value("ID du produit", to_int)
        self._apply_rule(product_id)

    def _read_rule(self):
        self.view.show_choices("Règle de promotion :", {
            number: entry[0] for number, entry in self._promotions.items()})
        entry = self._promotions.get(self.view.ask("Règle : "))
        if entry is None:
            raise ValueError("Règle inconnue.")
        _, strategy_class, parameter = entry
        if parameter is None:
            strategy = strategy_class()
        else:
            label, convert = parameter
            strategy = strategy_class(self._ask_value(label, convert))
        return strategy

    def _apply_rule(self, product_id):
        strategy = self._read_rule()
        self.store.set_promotion(product_id, strategy)
        name = self.store.find_product(product_id).get_name()
        self.view.show_message(f"Promotion appliquée à « {name} » : "
                               f"{strategy.label()}.")

    def _clear_promotion(self):
        self._show_products()
        product_id = self._ask_value("ID du produit", to_int)
        self.store.clear_promotion(product_id)
        self.view.show_message("Promotion retirée.")

    def _ask_zone(self):
        self.view.show_choices("Zones :", {
            str(i): zone for i, zone in enumerate(ZONES, 1)})
        number = self._ask_value("Zone", to_int)
        if not 1 <= number <= len(ZONES):
            raise ValueError("Zone inconnue.")
        return ZONES[number - 1]

    # ----- saisie -----
    def _ask_value(self, label, convert):
        return self._convert(label, convert, self.view.ask(f"{label} : "))

    @staticmethod
    def _convert(label, convert, text):
        try:
            return convert(text)
        except ValueError:
            raise ValueError(f"Valeur invalide pour « {label} ».") from None

    def _sale(self):
        """Seule la confirmation explicite enregistre le panier."""
        self._show_products()
        cart = {}
        while True:
            try:
                key = self._ask_value("ID produit (0 pour annuler la vente)", to_int)
                if key == 0:
                    break
                self.store.find_product(key)
                qty = self._ask_value("Quantité", to_int)
                if qty <= 0:
                    raise ValueError("La quantité doit être positive.")
                proposed = cart.copy()
                proposed[key] = cart.get(key, 0) + qty
                lines = self.sales.preview(self.store, proposed)
                cart = proposed
            except ValueError as error:
                self.view.show_error(str(error))
                continue

            self.view.show_message("Panier en cours")
            for line in lines:
                self.view.show_message(
                    f"{line.name} | {line.quantity} x {amount(line.unit)} DA | "
                    f"{line.promotion} | {amount(line.total)} DA")
            total = sum(line.total for line in lines)
            self.view.show_message(f"Total du panier : {amount(total)} DA")
            self.view.show_choices("Suite de la vente", {
                "1": "Ajouter un autre produit",
                "2": "Confirmer et enregistrer la vente",
                "0": "Annuler la vente",
            })
            choice = self.view.ask("Votre choix : ")
            while choice not in ("0", "1", "2"):
                self.view.show_error("Choisissez 1, 2 ou 0.")
                choice = self.view.ask("Votre choix : ")
            if choice == "0":
                break
            if choice == "2":
                sale = self.sales.record(self.store, cart)
                self.view.show_message(
                    f"Vente n° {sale.number} enregistrée - {amount(sale.total)} DA")
                return
        self.view.show_message("Vente annulée. Stock inchangé.")

    def _requested_services(self):
        choices = {k: v[0] for k, v in self._services.items()}
        choices["0"] = "Retour au menu principal"
        self.view.show_choices("Services demandés", choices)
        key = self.view.ask("Votre choix : ")
        if key != "0":
            self._execute({k: v[1] for k, v in self._services.items()}, key)

    def _invoice(self):
        recent = self.sales.recent()
        if not recent:
            self.view.show_message("Aucune vente enregistrée.")
            return
        self.view.show_message("Dernières ventes (les anciennes restent accessibles par numéro)")
        for number, stamp in recent:
            self.view.show_message(f"Vente n° {number} du {stamp}")
        number = self._ask_value("Numéro de vente (0 pour revenir)", to_int)
        if number:
            sale = self.sales.get(number)
            path = self.exporter.export(sale)
            self.view.show_message(f"Facture générée : {path}")
