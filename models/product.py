"""Produits : l'interface Product (rôle « Product » du Factory Method)
et les produits concrets qui l'implémentent."""
import math
from abc import ABC, abstractmethod

# Zones de stockage : chaque type de produit sait dans quelle zone il va
ZONE_FRUITS_LEGUMES = "Fruits et légumes"
ZONE_FRAIS = "Produits frais"
ZONE_BOISSONS = "Boissons"
ZONE_BOULANGERIE = "Boulangerie"
ZONES = (ZONE_FRUITS_LEGUMES, ZONE_FRAIS, ZONE_BOISSONS, ZONE_BOULANGERIE)


class Product(ABC):
    """Interface : seulement des opérations, aucun attribut, aucun code."""

    @abstractmethod
    def get_name(self):
        """Nom du produit."""

    @abstractmethod
    def get_price(self):
        """Prix unitaire en DA."""

    @abstractmethod
    def get_zone(self):
        """Zone du magasin où ce type de produit doit être rangé."""

    @abstractmethod
    def get_details(self):
        """Texte décrivant le produit : prix, quantité et information propre
        à son type."""


def check_product_data(name, price, quantity):
    """Vérifie les données communes à tous les produits.

    Retourne le nom nettoyé ; lève ValueError si une donnée est invalide."""
    if not name.strip():
        raise ValueError("Le nom du produit est obligatoire.")
    if not math.isfinite(price) or price <= 0:
        raise ValueError("Le prix doit être un nombre positif.")
    if not isinstance(quantity, int) or quantity < 0:
        raise ValueError("La quantité doit être un entier positif ou nul.")
    return name.strip()


class Fruit(Product):
    def __init__(self, name, price, quantity, origin):
        self.name = check_product_data(name, price, quantity)
        self.price = price
        self.quantity = quantity
        self.origin = origin

    def get_name(self):
        return self.name

    def get_price(self):
        return self.price

    def get_zone(self):
        return ZONE_FRUITS_LEGUMES

    def get_details(self):
        return (f"{self.price:.2f} DA | x{self.quantity} | "
                f"Origine : {self.origin}")


class Vegetable(Product):
    def __init__(self, name, price, quantity, origin):
        self.name = check_product_data(name, price, quantity)
        self.price = price
        self.quantity = quantity
        self.origin = origin

    def get_name(self):
        return self.name

    def get_price(self):
        return self.price

    def get_zone(self):
        return ZONE_FRUITS_LEGUMES

    def get_details(self):
        return (f"{self.price:.2f} DA | x{self.quantity} | "
                f"Origine : {self.origin}")


class DairyProduct(Product):
    def __init__(self, name, price, quantity, expiry_date):
        self.name = check_product_data(name, price, quantity)
        self.price = price
        self.quantity = quantity
        self.expiry_date = expiry_date

    def get_name(self):
        return self.name

    def get_price(self):
        return self.price

    def get_zone(self):
        return ZONE_FRAIS

    def get_details(self):
        return (f"{self.price:.2f} DA | x{self.quantity} | "
                f"Expire le : {self.expiry_date}")


class Beverage(Product):
    def __init__(self, name, price, quantity, volume_l):
        self.name = check_product_data(name, price, quantity)
        self.price = price
        self.quantity = quantity
        self.volume_l = volume_l

    def get_name(self):
        return self.name

    def get_price(self):
        return self.price

    def get_zone(self):
        return ZONE_BOISSONS

    def get_details(self):
        return (f"{self.price:.2f} DA | x{self.quantity} | "
                f"Volume : {self.volume_l} L")


class BakeryProduct(Product):
    def __init__(self, name, price, quantity, flour_type):
        self.name = check_product_data(name, price, quantity)
        self.price = price
        self.quantity = quantity
        self.flour_type = flour_type

    def get_name(self):
        return self.name

    def get_price(self):
        return self.price

    def get_zone(self):
        return ZONE_BOULANGERIE

    def get_details(self):
        return (f"{self.price:.2f} DA | x{self.quantity} | "
                f"Farine : {self.flour_type}")
