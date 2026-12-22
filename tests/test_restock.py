import unittest
from main import build_store, StoreController
from models.product import Fruit, Vegetable, Beverage, BakeryProduct, DairyProduct
from tests.test_store import FakeView


class RestockTests(unittest.TestCase):
    def setUp(self):
        self.store = build_store()

    def enter(self, *choices):
        view = FakeView(["1", "1", "pommes", "350", "10", " BATNA ", *choices])
        StoreController(self.store, view).run()
        return view

    def check_original(self, qty=40):
        self.assertEqual(self.store.find_product(1).quantity, qty)
        self.assertEqual(self.store.price_for(1, 1), 280)
        self.assertEqual(self.store.shelf_of(self.store.find_product(1)).shelf_id, 1)

    def test_keep(self):
        self.enter("1", "1")
        self.check_original(50)
        self.assertEqual(len(self.store.list_products()), 4)

    def test_create_rule(self):
        self.enter("3", "1", "10", "1")
        self.check_original()
        self.assertEqual(self.store.price_for(5, 1), 315)
        self.assertEqual(self.store.find_product(5).quantity, 10)

    def test_existing_rule(self):
        self.enter("2", "2", "1")
        self.check_original()
        self.assertEqual(self.store.price_for(5, 3), 700)

    def test_same_parameters(self):
        self.enter("3", "1", "20", "1")
        self.check_original(50)

    def test_other_shelf(self):
        shelf = self.store.create_shelf("Étal", self.store.find_product(1).get_zone())
        self.enter("1", "2", str(shelf.shelf_id))
        self.check_original()
        self.assertIs(self.store.shelf_of(self.store.find_product(5)), shelf)

    def test_new_shelf(self):
        self.enter("1", "3", "Étal")
        self.check_original()
        self.assertEqual(self.store.shelf_of(self.store.find_product(5)).name, "Étal")

    def test_unplaced(self):
        self.enter("4", "4")
        self.check_original()
        self.assertEqual(self.store.price_for(5, 1), 350)
        self.assertIsNone(self.store.shelf_of(self.store.find_product(5)))

    def test_cancel(self):
        self.enter("3", "1", "15", "0")
        self.check_original()
        self.assertEqual(len(self.store.list_products()), 4)

    def test_retry(self):
        view = self.enter("3", "1", "110", "1", "2", "1")
        self.assertEqual(len(view.errors), 2)
        self.check_original(50)

    def test_another_match(self):
        self.enter("4", "1")
        self.enter("1", "4", "1")
        self.check_original()
        self.assertEqual(self.store.find_product(5).quantity, 20)
        self.assertEqual(len(self.store.list_products()), 5)

    def test_interrupt_before_shelf(self):
        self.enter("4")
        self.check_original()
        self.assertEqual(len(self.store.list_products()), 4)

    def test_distinct_products(self):
        for p in [Fruit("Pommes", 351, 2, "Batna"), Fruit("Pommes", 350, 3, "Alger"),
                  Vegetable("Pommes", 350, 3, "Batna")]:
            self.assertNotEqual(self.store.add_product(p), 1)

    def test_all_types(self):
        for cls, extra in [(Fruit, "Alger"), (Vegetable, "Blida"), (DairyProduct, "02/02/2027"),
                           (Beverage, 1.5), (BakeryProduct, "Blé")]:
            key = self.store.add_product(cls("Test", 100, 5, extra))
            self.assertEqual(key, self.store.add_product(cls("Test", 100, 2, extra)))
            self.assertEqual(self.store.find_product(key).quantity, 7)

    def test_back_then_create_promotion(self):
        view = self.enter("2", "0", "3", "1", "15", "1")
        self.assertFalse(view.errors)
        self.check_original()
        self.assertEqual(self.store.promotion_of(5).label(), "-15 %")
        self.assertEqual(self.store.find_product(5).quantity, 10)

    def test_back_from_shelves(self):
        self.store.create_shelf("Étal", self.store.find_product(1).get_zone())
        view = self.enter("4", "2", "0", "4")
        self.assertFalse(view.errors)
        self.check_original()
        self.assertIsNone(self.store.shelf_of(self.store.find_product(5)))
