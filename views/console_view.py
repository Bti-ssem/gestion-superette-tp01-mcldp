"""Vue : uniquement les entrées et les affichages."""


class ConsoleView:
    def show_menu(self):
        print("\n===== GESTION DE LA SUPÉRETTE =====")
        print(" 1. Créer ou réapprovisionner un produit")
        print(" 2. Voir les produits")
        print(" 3. Créer un rayon")
        print(" 4. Placer un produit dans un rayon")
        print(" 5. Retirer un produit d'un rayon")
        print(" 6. Voir le plan du magasin")
        print(" 7. Appliquer une promotion à un produit")
        print(" 8. Retirer une promotion")
        print(" 9. Effectuer une vente")
        print("10. Services demandés")
        print(" 0. Quitter")

    def ask(self, prompt):
        return input(prompt).strip()

    def show_message(self, message):
        print(message)

    def show_error(self, message):
        print(f"[Erreur] {message}")

    def show_choices(self, title, choices):
        """Affiche une liste numérotée : {numéro: libellé}."""
        print(f"\n{title}")
        for number, label in choices.items():
            print(f"  {number}. {label}")

    def show_products(self, rows):
        """rows : tuples (numéro, produit, rayon ou None, promotion)."""
        if not rows:
            print("Aucun produit.")
            return
        print(f"\n{'ID':<4}{'Produit':<14}{'Type':<15}{'Détails':<46}"
              f"{'Rayon':<28}Promotion")
        for product_id, product, shelf, promotion in rows:
            shelf_name = shelf.name if shelf else "(non placé)"
            print(f"{product_id:<4}{product.get_name():<14}"
                  f"{type(product).__name__:<15}"
                  f"{product.get_details():<46}{shelf_name:<28}{promotion}")

    def show_plan(self, shelves):
        if not shelves:
            print("Aucun rayon.")
            return
        print("\n--- Plan du magasin ---")
        for shelf in shelves:
            print(f"[{shelf.shelf_id}] {shelf.name} (zone : {shelf.zone})")
            if not shelf.products:
                print("     (vide)")
            for product in shelf.products:
                print(f"     - {product.get_name()} : {product.get_details()}")
