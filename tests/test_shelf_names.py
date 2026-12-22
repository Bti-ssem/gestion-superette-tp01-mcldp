import unittest
from main import build_store, StoreController
from tests.test_store import FakeView
from models.product import ZONE_FRAIS


class ShelfNames(unittest.TestCase):
    def setUp(self):
        self.store = build_store()
        self.name = self.store.find_shelf(1).name

    def menu(self, answers):
        view = FakeView(answers)
        StoreController(self.store, view).run()
        return view

    def test_duplicate_across_zones(self):
        for name in [self.name, "  " + self.name.upper().replace(" ", "   ")]:
            with self.assertRaisesRegex(ValueError, "existe déjà"):
                self.store.create_shelf(name, ZONE_FRAIS)
        self.assertEqual(len(self.store.list_shelves()), 2)

    def test_retry_before_zone(self):
        view = self.menu(["3", self.name, "Nouveau rayon", "1", "0"])
        self.assertEqual(len(view.errors), 1)
        self.assertEqual(self.store.find_shelf(3).name, "Nouveau rayon")

    def test_cancel(self):
        self.menu(["3", self.name, "0", "0"])
        self.assertEqual(len(self.store.list_shelves()), 2)

    def test_restock_retry(self):
        self.menu(["1", "1", "Pommes", "350", "10", "Batna", "4", "3",
                   self.name, "Étal", "0"])
        product = self.store.find_product(5)
        self.assertEqual(self.store.shelf_of(product).name, "Étal")
        self.assertEqual(self.store.price_for(5, 1), 350)

    def test_back_to_location(self):
        self.menu(["1", "1", "Pommes", "350", "10", "Batna", "1", "3",
                   self.name, "0", "1", "0"])
        self.assertEqual(self.store.find_product(1).quantity, 50)
        self.assertEqual(len(self.store.list_shelves()), 2)

    def test_automatic_name(self):
        self.store.create_shelf("Rayon Boissons", ZONE_FRAIS)
        shelf, created = self.store.place_product(4)
        self.assertTrue(created)
        self.assertEqual(shelf.name, "Rayon Boissons (2)")
