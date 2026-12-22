# gestion-superette — TP 01
gestion-superette c'est une application console en Python qui aide le gérant d’une supérette à gérer ses produits, ses 
rayons et ses promotions. Elle suit le modèle MVC et intègre trois patrons du GoF : Factory Method (création), 
Adapter (structurel) et Strategy (comportemental). 
N.B: Le patron comportemental initialement envisagé était Observer, pour notifier automatiquement la vue à chaque changement des produits (arrivage, changement de rayon, changement de prix). Suivant les remarques et les conseils du professeur, qui n'était pas convaincu de la pertinence de ce patron dans une application de gestion mono-utilisateur, le patron retenu est Strategy. Celui-ci répond au besoin réel : choisir, pour chaque produit, une règle de calcul interchangeable (pourcentage, montant fixe, « 3 pour le prix de 2 »), modifiable pendant l'exécution sans modifier la classe Store.
## Démonstration

1. Le menu 6 affiche les rayons. Choisir 9 pour une estimation ou une vente.
2. Saisir le produit 1 puis la quantité 5. Le total est de 1 400,00 DA.
   Taper 0 pour quitter le panier sans enregistrer ni modifier le stock.
3. Pour une vente complète, choisir 9 et suivre les étapes ci-dessous.

   | Produit | ID | Quantité | Choix après affichage du montant |
   |---|---|---|---|
   | Pommes | 1 | 2 | 1 pour ajouter |
   | Tomates | 2 | 1 | 1 pour ajouter |
   | Eau minérale | 4 | 3 | 2 pour confirmer |

   Total initial attendu de 760,00 DA. Noter le numéro attribué.
   Le stock diminue une seule fois. Aucun PDF n’est créé à cette étape.
4. À la demande d’un client ou du comptable, sélectionner 10 (Services demandés),
   puis 1. Entrer le numéro affiché. Ouvrir le fichier indiqué dans factures/.
   Les dix dernières ventes sont affichées. Les plus anciennes restent accessibles
   par numéro. Une nouvelle édition remplace le PDF de cette vente.

Le journal ventes.sqlite3 conserve les ventes après fermeture. Le catalogue,
les rayons, les promotions et les stocks sont ceux d’une session de TP et
retrouvent leurs valeurs initiales au lancement. La facture pédagogique utilise
les prix et réductions enregistrés lors de la vente. Elle ne recalcule rien.
Les libellés français sont pris en charge par la police standard du PDF.


## Réapprovisionnement

Au menu 1, saisir le type, le nom, le prix, la quantité puis la caractéristique
(origine, date d’expiration, volume ou farine). Pour un produit déjà connu,
le stock reste inchangé tant que les deux choix ne sont pas faits. Si plusieurs
fiches existent, choisir la fiche de référence par son numéro.

1. Promotion des nouvelles unités — 1 même règle, 2 promotion active du magasin,
   3 créer une promotion avec le formulaire du menu 7, 4 sans promotion.
2. Emplacement — 1 même emplacement, 2 autre rayon compatible, 3 nouveau rayon
   avec le formulaire du menu 3 (zone automatiquement adaptée), 4 non placé.

Dans les listes de promotions actives et de rayons compatibles, 0 ramène au choix précédent sans perdre la saisie. Au niveau supérieur, 0 annule l’ajout. Les choix concernent uniquement
les nouvelles unités. Une règle identique exige le même type et les mêmes
paramètres. Chaque rayon doit avoir un nom unique dans tout le magasin.
Les majuscules et les espaces superflus sont ignorés. En cas de doublon,
saisir un autre nom ou 0 pour revenir au menu précédent.

Exemple sur le catalogue initial : menu 1, fruit 1, Pommes, 350, 10, Batna.
Choisir 1 puis 1 donne 50 pommes sur la fiche 1. Pour un autre essai après
redémarrage, choisir 3, puis 1, saisir 10 pour la remise, puis choisir 1 pour
le rayon. La fiche 1 garde 40 pommes à −20 % et la fiche 5 reçoit 10 pommes
à −10 %. Si la combinaison existe déjà, sa quantité augmente.

Le stock et les promotions restent propres à la session. Le journal des ventes
persiste après fermeture.
