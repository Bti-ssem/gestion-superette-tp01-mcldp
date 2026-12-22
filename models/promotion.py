"""Strategy : les règles de calcul du prix d'une promotion.

PromotionStrategy est l'interface Strategy. Chaque règle de calcul est une
stratégie concrète. Le Store (le contexte) ne connaît que l'interface : il
n'y a aucun « if » sur le type de promotion.
"""
import math
from abc import ABC, abstractmethod


class PromotionStrategy(ABC):
    """Interface : calcule le prix total d'un achat."""

    @abstractmethod
    def total_price(self, unit_price, quantity):
        """Prix total pour `quantity` unités vendues à `unit_price` DA."""

    @abstractmethod
    def label(self):
        """Texte décrivant la promotion."""


class NoPromotion(PromotionStrategy):
    """Stratégie par défaut : le prix normal (évite de tester « None »)."""

    def total_price(self, unit_price, quantity):
        return unit_price * quantity

    def label(self):
        return "Aucune promotion"


class PercentageStrategy(PromotionStrategy):
    """Réduction en pourcentage : -20 %."""

    def __init__(self, percent):
        if not math.isfinite(percent) or not 0 < percent < 100:
            raise ValueError("La réduction doit être entre 0 et 100 %.")
        self.percent = percent

    def total_price(self, unit_price, quantity):
        return unit_price * quantity * (1 - self.percent / 100)

    def label(self):
        return f"-{self.percent:g} %"


class FixedAmountStrategy(PromotionStrategy):
    """Réduction d'un montant fixe par unité : -50 DA."""

    def __init__(self, amount):
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Le montant de la réduction doit être positif.")
        self.amount = amount

    def total_price(self, unit_price, quantity):
        if self.amount >= unit_price:
            raise ValueError("La réduction dépasse le prix du produit.")
        return (unit_price - self.amount) * quantity

    def label(self):
        return f"-{self.amount:g} DA par unité"


class ThreeForTwoStrategy(PromotionStrategy):
    """Offre « 3 pour le prix de 2 » : une unité sur trois est offerte."""

    def total_price(self, unit_price, quantity):
        return unit_price * (quantity - quantity // 3)

    def label(self):
        return "3 pour le prix de 2"
