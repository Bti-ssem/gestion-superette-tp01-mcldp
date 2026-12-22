"""Factory Method (GoF) : chaque sous-classe décide quel produit créer."""
from abc import ABC, abstractmethod

from models.product import (BakeryProduct, Beverage, DairyProduct, Fruit,
                            Product, Vegetable)


class ProductCreator(ABC):
    """Creator : déclare la factory method et l'opération qui l'utilise."""

    @abstractmethod
    def create_product(self, **data) -> Product:
        """Factory method, redéfinie par chaque créateur concret.

        Retourne un objet qui respecte l'interface Product."""

    def add_to_store(self, store, **data):

        product = self.create_product(**data)
        return store.add_product(product)


class FruitCreator(ProductCreator):
    def create_product(self, **data):
        return Fruit(**data)


class VegetableCreator(ProductCreator):
    def create_product(self, **data):
        return Vegetable(**data)


class DairyProductCreator(ProductCreator):
    def create_product(self, **data):
        return DairyProduct(**data)


class BeverageCreator(ProductCreator):
    def create_product(self, **data):
        return Beverage(**data)


class BakeryProductCreator(ProductCreator):
    def create_product(self, **data):
        return BakeryProduct(**data)
