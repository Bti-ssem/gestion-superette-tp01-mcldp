import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from main import build_store, StoreController
from models.sales import Sales
from models.invoice import InvoiceExporter, ReportLabAdapter
from tests.test_store import FakeView


class InvoiceTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.sales = Sales(self.path / "test.db")
        self.store = build_store()
        self.adapter = ReportLabAdapter(self.path)
        self.file = self.path / "facture_00001.pdf"

    def run_menu(self, answers):
        view = FakeView(answers)
        StoreController(self.store, view, self.sales, self.adapter).run()
        return view

    def test_target(self):
        self.assertIsInstance(self.adapter, InvoiceExporter)
        with self.assertRaises(TypeError):
            InvoiceExporter()

    def test_sale_without_pdf(self):
        self.run_menu(["9", "1", "2", "1", "2", "1", "1", "4", "3", "2"])
        self.assertEqual(self.sales.get(1).total, 76000)
        self.assertFalse(self.file.exists())
        self.assertEqual(self.store.find_product(1).quantity, 38)

    def test_archive(self):
        sale = self.sales.record(self.store, {1: 2})
        self.store.clear_promotion(1)
        self.assertEqual(Sales(self.sales.path).get(1), sale)
        self.assertEqual(sale.total, 56000)

    def test_service(self):
        self.sales.record(self.store, {1: 2})
        view = self.run_menu(["10", "1", "1"])
        self.assertEqual(view.errors, [])
        self.assertTrue(self.file.read_bytes().startswith(b"%PDF-"))
        self.assertEqual(self.store.find_product(1).quantity, 38)

    def test_missing_sale(self):
        self.sales.record(self.store, {1: 1})
        self.assertIn("Vente introuvable.", self.run_menu(["10", "1", "99"]).errors)

    def test_cancel(self):
        self.run_menu(["9", "1", "1", "0", "10", "0"])
        self.assertFalse(self.sales.recent())

    def test_stock(self):
        with self.assertRaises(ValueError):
            self.sales.record(self.store, {1: 1, 2: 999})
        self.assertEqual(self.store.find_product(1).quantity, 40)
        self.assertFalse(self.sales.recent())

    def test_grouped_promotion(self):
        self.run_menu(["9", "4", "1", "1", "4", "2", "2"])
        self.assertEqual(self.sales.get(1).total, 8000)

    def test_quote_only(self):
        view = self.run_menu(["9", "1", "5", "0"])
        self.assertIn("Total du panier : 1 400,00 DA", view.messages)
        self.assertEqual(self.store.find_product(1).quantity, 40)
        self.assertFalse(self.sales.recent())

    def test_invalid_confirmation(self):
        view = self.run_menu(["9", "1", "2", "5", "0"])
        self.assertTrue(view.errors)
        self.assertFalse(self.sales.recent())

    def test_invalid_addition_keeps_cart(self):
        view = self.run_menu(["9", "1", "2", "1", "1", "39", "2", "1", "2"])
        self.assertTrue(view.errors)
        self.assertEqual(self.sales.get(1).total, 68000)

    def test_unconfirmed_sale(self):
        self.run_menu(["9", "1", "2"])
        self.assertFalse(self.sales.recent())
        self.assertEqual(self.store.find_product(1).quantity, 40)
