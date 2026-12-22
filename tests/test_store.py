import unittest

from controllers.store_controller import StoreController
from models.product import (ZONE_BOISSONS, ZONE_BOULANGERIE, ZONE_FRAIS,
                            ZONE_FRUITS_LEGUMES, BakeryProduct, Beverage,
                            DairyProduct, Fruit, Product, Vegetable)
from models.product_creator import (BakeryProductCreator, BeverageCreator,
                                    DairyProductCreator, FruitCreator,
                                    ProductCreator, VegetableCreator)
from models.promotion import (FixedAmountStrategy, NoPromotion,
                              PercentageStrategy, PromotionStrategy,
                              ThreeForTwoStrategy)
from models.store import Store

COMMON = dict(name="Test", price=10.0, quantity=5)


class TestProductCreators(unittest.TestCase):
    def test_each_creator_builds_its_product(self):
        cases = [
            (FruitCreator(), Fruit, ZONE_FRUITS_LEGUMES, {"origin": "Batna"}),
            (VegetableCreator(), Vegetable, ZONE_FRUITS_LEGUMES,
             {"origin": "Biskra"}),
            (DairyProductCreator(), DairyProduct, ZONE_FRAIS,
             {"expiry_date": "20/12/2026"}),
            (BeverageCreator(), Beverage, ZONE_BOISSONS, {"volume_l": 1.5}),
            (BakeryProductCreator(), BakeryProduct, ZONE_BOULANGERIE,
             {"flour_type": "blé"}),
        ]
        for creator, expected_class, zone, extra in cases:
            with self.subTest(creator=type(creator).__name__):
                product = creator.create_product(**COMMON, **extra)
                self.assertIs(type(product), expected_class)
                self.assertIsInstance(product, Product)
                self.assertEqual(product.get_zone(), zone)

    def test_interface_and_abstract_classes_cannot_be_instantiated(self):
        for abstract_class in (ProductCreator, Product):
            with self.subTest(cls=abstract_class.__name__):
                with self.assertRaises(TypeError):
                    abstract_class()

    def test_class_not_respecting_the_contract_cannot_be_instantiated(self):
        class Incomplete(Product):  # il manque get_zone et get_details
            def get_name(self):
                return "x"

        with self.assertRaises(TypeError):
            Incomplete()

    def test_add_to_store_registers_and_numbers_products(self):
        store = Store()
        first = FruitCreator().add_to_store(store, **COMMON, origin="A")
        second = BeverageCreator().add_to_store(store, **COMMON, volume_l=1)
        self.assertEqual((first, second), (1, 2))
        self.assertIsInstance(store.find_product(2), Beverage)

    def test_invalid_data_is_rejected_and_not_registered(self):
        store = Store()
        bad_cases = [dict(COMMON, price=0), dict(COMMON, price=float("nan")),
                     dict(COMMON, quantity=-1), dict(COMMON, name="  ")]
        for data in bad_cases:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    FruitCreator().add_to_store(store, origin="A", **data)
        self.assertEqual(store.list_products(), [])


class TestShelves(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.apple_id = FruitCreator().add_to_store(
            self.store, **COMMON, origin="Batna")
        self.yogurt_id = DairyProductCreator().add_to_store(
            self.store, **COMMON, expiry_date="20/12/2026")
        self.apple = self.store.find_product(self.apple_id)
        self.yogurt = self.store.find_product(self.yogurt_id)

    def test_explicit_placement_in_compatible_shelf(self):
        shelf = self.store.create_shelf("Fruits", ZONE_FRUITS_LEGUMES)
        placed, created = self.store.place_product(
            self.apple_id, shelf.shelf_id)
        self.assertIs(placed, shelf)
        self.assertFalse(created)
        self.assertIs(self.store.shelf_of(self.apple), shelf)

    def test_incompatible_zone_is_refused(self):
        shelf = self.store.create_shelf("Fruits", ZONE_FRUITS_LEGUMES)
        with self.assertRaises(ValueError):
            self.store.place_product(self.yogurt_id, shelf.shelf_id)
        self.assertIsNone(self.store.shelf_of(self.yogurt))

    def test_automatic_placement_reuses_existing_shelf(self):
        shelf = self.store.create_shelf("Fruits", ZONE_FRUITS_LEGUMES)
        placed, created = self.store.place_product(self.apple_id)
        self.assertIs(placed, shelf)
        self.assertFalse(created)

    def test_option_b_creates_missing_shelf_once(self):
        self.assertEqual(self.store.list_shelves(), [])
        shelf, created = self.store.place_product(self.yogurt_id)
        self.assertTrue(created)
        self.assertEqual(shelf.zone, ZONE_FRAIS)
        other_id = DairyProductCreator().add_to_store(
            self.store, **COMMON, expiry_date="21/12/2026")
        same_shelf, created_again = self.store.place_product(other_id)
        self.assertIs(same_shelf, shelf)
        self.assertFalse(created_again)
        self.assertEqual(len(self.store.list_shelves()), 1)

    def test_new_product_type_gets_its_own_shelf(self):
        baguette_id = BakeryProductCreator().add_to_store(
            self.store, **COMMON, flour_type="blé")
        shelf, created = self.store.place_product(baguette_id)
        self.assertTrue(created)
        self.assertEqual(shelf.zone, ZONE_BOULANGERIE)

    def test_placing_again_moves_the_product(self):
        first = self.store.create_shelf("Allée 1", ZONE_FRUITS_LEGUMES)
        second = self.store.create_shelf("Allée 3", ZONE_FRUITS_LEGUMES)
        self.store.place_product(self.apple_id, first.shelf_id)
        self.store.place_product(self.apple_id, second.shelf_id)
        self.assertEqual(first.products, [])
        self.assertEqual(second.products, [self.apple])

    def test_remove_from_shelf(self):
        self.store.place_product(self.apple_id)
        self.store.remove_from_shelf(self.apple_id)
        self.assertIsNone(self.store.shelf_of(self.apple))
        with self.assertRaises(ValueError):
            self.store.remove_from_shelf(self.apple_id)

    def test_unknown_ids_are_refused(self):
        with self.assertRaises(ValueError):
            self.store.place_product(99)
        with self.assertRaises(ValueError):
            self.store.place_product(self.apple_id, 99)


class TestStrategy(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.pid = FruitCreator().add_to_store(
            self.store, name="Pommes", price=100.0, quantity=40, origin="Batna")

    def test_interface_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            PromotionStrategy()

    def test_no_promotion_by_default(self):
        self.assertIsInstance(self.store.promotion_of(self.pid), NoPromotion)
        self.assertEqual(self.store.price_for(self.pid, 3), 300)

    def test_percentage(self):
        self.store.set_promotion(self.pid, PercentageStrategy(20))
        self.assertAlmostEqual(self.store.price_for(self.pid, 3), 240)

    def test_fixed_amount(self):
        self.store.set_promotion(self.pid, FixedAmountStrategy(30))
        self.assertAlmostEqual(self.store.price_for(self.pid, 2), 140)

    def test_three_for_two(self):
        self.store.set_promotion(self.pid, ThreeForTwoStrategy())
        self.assertEqual(self.store.price_for(self.pid, 3), 200)
        self.assertEqual(self.store.price_for(self.pid, 7), 500)
        self.assertEqual(self.store.price_for(self.pid, 2), 200)

    def test_strategy_can_be_changed_at_any_time(self):
        self.store.set_promotion(self.pid, PercentageStrategy(50))
        self.assertAlmostEqual(self.store.price_for(self.pid, 1), 50)
        self.store.set_promotion(self.pid, ThreeForTwoStrategy())
        self.assertEqual(self.store.price_for(self.pid, 3), 200)

    def test_clear_promotion(self):
        self.store.set_promotion(self.pid, PercentageStrategy(50))
        self.store.clear_promotion(self.pid)
        self.assertEqual(self.store.price_for(self.pid, 1), 100)
        with self.assertRaises(ValueError):
            self.store.clear_promotion(self.pid)

    def test_each_product_has_its_own_strategy(self):
        other = BeverageCreator().add_to_store(
            self.store, name="Eau", price=40.0, quantity=10, volume_l=1.5)
        self.store.set_promotion(self.pid, PercentageStrategy(50))
        self.assertEqual(self.store.price_for(other, 1), 40)

    def test_invalid_rules_are_refused(self):
        for bad in (0, 100, -5, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                PercentageStrategy(bad)
        with self.assertRaises(ValueError):
            FixedAmountStrategy(0)
        with self.assertRaises(ValueError):    # réduction > prix du produit
            self.store.set_promotion(self.pid, FixedAmountStrategy(150))
        self.assertIsInstance(self.store.promotion_of(self.pid), NoPromotion)

    def test_invalid_quantity_or_product_is_refused(self):
        for quantity in (0, -1, 2.5):
            with self.assertRaises(ValueError):
                self.store.price_for(self.pid, quantity)
        with self.assertRaises(ValueError):
            self.store.price_for(99, 1)

    def test_labels(self):
        self.assertEqual(PercentageStrategy(20).label(), "-20 %")
        self.assertEqual(FixedAmountStrategy(50).label(), "-50 DA par unité")
        self.assertEqual(ThreeForTwoStrategy().label(), "3 pour le prix de 2")


class FakeView:
    """Vue de test : réponses programmées, messages enregistrés."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.messages = []
        self.errors = []
        self.plans = []

    def ask(self, prompt):
        if not self.answers:
            raise EOFError
        return self.answers.pop(0)

    def show_menu(self): pass
    def show_choices(self, title, choices): pass
    def show_products(self, rows): pass
    def show_plan(self, shelves): self.plans.append(shelves)
    def show_message(self, message): self.messages.append(message)
    def show_error(self, message): self.errors.append(message)


APPLES = ["1", "1", "Pommes", "350", "40", "Batna"]  # menu 1 : un fruit


class TestController(unittest.TestCase):
    def test_create_new_type_then_place_it(self):
        store = Store()
        view = FakeView(["1", "5", "Baguette", "30", "50", "blé",
                         "4", "1", ""])
        StoreController(store, view).run()
        product = store.find_product(1)
        self.assertIsInstance(product, BakeryProduct)
        self.assertEqual(store.shelf_of(product).zone, ZONE_BOULANGERIE)
        self.assertIn("Rayon créé automatiquement : Rayon Boulangerie",
                      view.messages)

    def test_plan_menu_shows_the_shelves_by_default(self):
        view = FakeView(["3", "Rayon A", "1", "6"])
        StoreController(Store(), view).run()
        self.assertEqual(view.plans[-1][0].name, "Rayon A")

    def test_promotion_menus_apply_use_and_clear_a_strategy(self):
        store = Store()
        view = FakeView(
            APPLES +
            ["7", "1", "1", "20",        # promotion -20 % sur le produit 1
             "9", "1", "5", "0",              # prix de 5 unités
             "7", "1", "3",              # change la règle : 3 pour le prix de 2
             "9", "1", "3", "0",
             "8", "1",                   # retire la promotion
             "9", "1", "3", "0"])
        StoreController(store, view).run()
        self.assertEqual(view.errors, [])
        self.assertIn("Promotion appliquée à « Pommes » : -20 %.", view.messages)
        self.assertIn("Pommes | 5 x 350,00 DA | -20 % | 1 400,00 DA", view.messages)
        self.assertIn("Pommes | 3 x 350,00 DA | 3 pour le prix de 2 | 700,00 DA",
                      view.messages)
        self.assertIn("Pommes | 3 x 350,00 DA | Aucune promotion | 1 050,00 DA",
                      view.messages)

    def test_invalid_promotion_rule_shows_an_error(self):
        view = FakeView(APPLES + ["7", "1", "9"])
        StoreController(Store(), view).run()
        self.assertIn("Règle inconnue.", view.errors)

    def test_invalid_percentage_shows_an_error(self):
        view = FakeView(APPLES + ["7", "1", "1", "150"])
        StoreController(Store(), view).run()
        self.assertIn("La réduction doit être entre 0 et 100 %.", view.errors)

    def test_invalid_input_shows_error_and_creates_nothing(self):
        store = Store()
        view = FakeView(["1", "1", "Pommes", "abc"])
        StoreController(store, view).run()
        self.assertEqual(store.list_products(), [])
        self.assertTrue(any("Valeur invalide" in e for e in view.errors))


if __name__ == "__main__":
    unittest.main()
