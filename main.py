"""Lancement de l'application : python main.py"""
from controllers.store_controller import StoreController
from models.product import ZONE_FRAIS, ZONE_FRUITS_LEGUMES
from models.product_creator import (BeverageCreator, DairyProductCreator,
                                    FruitCreator, VegetableCreator)
from models.promotion import PercentageStrategy, ThreeForTwoStrategy
from models.store import Store
from views.console_view import ConsoleView


def build_store():
    """Données de démonstration : deux rayons et quatre produits."""
    store = Store()
    fruits_shelf = store.create_shelf("Allée 1 - Fruits et légumes",
                                      ZONE_FRUITS_LEGUMES)
    fresh_shelf = store.create_shelf("Allée 2 - Produits frais", ZONE_FRAIS)

    apples_id = FruitCreator().add_to_store(
        store, name="Pommes", price=350.0, quantity=40, origin="Batna")
    tomatoes_id = VegetableCreator().add_to_store(
        store, name="Tomates", price=120.0, quantity=60, origin="Biskra")
    yogurt_id = DairyProductCreator().add_to_store(
        store, name="Yaourt", price=30.0, quantity=100,
        expiry_date="20/12/2026")
    water_id = BeverageCreator().add_to_store(  # volontairement non placé
        store, name="Eau minérale", price=40.0, quantity=80, volume_l=1.5)

    store.place_product(apples_id, fruits_shelf.shelf_id)
    store.place_product(tomatoes_id, fruits_shelf.shelf_id)
    store.place_product(yogurt_id, fresh_shelf.shelf_id)
    # Strategy : deux produits ont déjà une promotion
    store.set_promotion(apples_id, PercentageStrategy(20))
    store.set_promotion(water_id, ThreeForTwoStrategy())
    return store


def main():
    StoreController(build_store(), ConsoleView()).run()


if __name__ == "__main__":
    main()
