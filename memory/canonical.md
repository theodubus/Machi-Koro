<!-- socle: couche=canonique zone=publique -->
# Mémoire canonique

L'état vérifié du projet : un fait par entrée, avec son statut et sa preuve.
Un fait ne change qu'avec une référence de preuve nouvelle ; réfuté, il est
barré et conservé. Lue à chaque session : elle reste sous son budget, et ce
qui n'a plus à être lu à chaque fois s'archive dans le journal.

## F-0001 — Le dépôt a 9 fonction(s) de test, dans 2 fichier(s), dont `tests/test_noms_cartes.cpp`

> statut : mesuré · preuve : fichier:tests/test_noms_cartes.cpp · source : audit d'initialisation · date : 2026-12-29

## F-0002 — Le dépôt a un README

> statut : mesuré · preuve : fichier:README.md · source : audit d'initialisation · date : 2026-12-29

## F-0003 — Le but : un Minivilles fidèle au livret, solide et lisible

> statut : supposé · source : fichier:memory/archives/cadrage.md#ce-que-le-projet-vise · date : 2026-12-29

Trois critères, dans cet ordre : **juste** (ce qu'une carte fait est ce que la
carte dit), **solide** (une partie va à son terme sans crash ni fuite, quelle
que soit l'édition), **lisible** (le plateau montre qui paie qui et quelle
carte s'active).

Hors périmètre sauf décision contraire : le jeu en réseau, une IA forte, le
portage mobile, le remplacement de Qt.

## F-0004 — En cas de divergence entre le code et une carte, c'est la carte qui a raison

> statut : supposé · source : fichier:memory/archives/cadrage.md#comment-on-travaille · date : 2026-12-29

Toute valeur de règle est adossée à une source — le livret, la carte, l'éditeur
— et l'écart entre le code et cette source se mesure, il ne s'estime pas. Deux
valeurs n'ont pas de source publiée et sont signalées comme telles :
l'édition Custom, création du projet, et le « lancé cassé » de la Fabrique du
Père Noël.

## F-0005 — Personne n'a jamais joué une partie à la main

> statut : supposé · source : fichier:memory/archives/cadrage.md#ce-qui-na-jamais-ete-fait · date : 2026-12-29

Toute la validation est automatique : parties d'IA contre IA sous
AddressSanitizer et UndefinedBehaviorSanitizer, sonde qui envoie de vrais clics
à la vue, outil qui vérifie les données des cartes. Rien de tout cela ne dit si
le jeu est agréable, si l'enchaînement des tours se suit, ni si un joueur
comprend ce qu'on attend de lui.

## F-0006 — La suite de tests tient en trois tests, et ils passent

> statut : mesuré · preuve : cmd:`ctest --test-dir build --output-on-failure` · date : 2026-12-29

`test_noms_cartes`, `test_perspective` et `verifier_cartes`, en 0,03 s. Les
deux premiers couvrent les noms lisibles des cartes et les invariants de la
table en perspective ; le troisième compare les 39 bâtiments et les
8 monuments à leur table de référence, sans écart.

## F-0007 — Le jeu compile sous Qt 6.4.2, CMake 3.28 et Ninja, sans erreur

> statut : mesuré · preuve : cmd:`cmake -S . -B build -G Ninja && cmake --build build` · date : 2026-12-29

Sur Ubuntu 24.04, depuis les paquets `qt6-base-dev` et `qt6-multimedia-dev`.
Le binaire doit être lancé depuis un sous-répertoire direct de la racine : les
visuels sont référencés en `../assets/...`.

## F-0008 — Green Valley compte bien ses 13 établissements, Startup comprise

> statut : mesuré · preuve : fichier:controleur/EditionDeJeu/EditionDeJeu.cpp:116 · date : 2026-12-29

L'audit d'août 2026 relevait 12 établissements sur les 13 annoncés par le
livret, la Startup manquant. Elle a été écrite depuis : 3 violets, 6 verts,
2 bleus et 2 rouges, soit 13.

## F-0009 — Le projet est en C++23, ses tests sous CTest et doctest

> statut : validé · validation : D-0001 · preuve : fichier:.socle/adapter.toml · date : 2026-12-29

L'adaptateur posé à l'installation fait foi : CTest lance les tests, doctest
les écrit, un fichier de `tests/` donne un exécutable et un test CTest du même
nom. Le raisonnement est dans ADR-0001. L'adaptateur est un fichier protégé :
le changer demande l'accord de Théo.

## F-0010 — La politique d'autonomie par défaut vaut telle quelle

> statut : validé · validation : D-0001 · preuve : fichier:.socle/policy.toml · date : 2026-12-29

Les huit points du cadrage, sans modification. Assouplir un garde-fou,
supprimer un test, changer une valeur attendue et toute action irréversible
demandent une demande validée ; le reste, l'agent le décide et l'écrit.

## F-0011 — Le travail se livre par une branche de développement, une seule pull request à la fois

> statut : validé · validation : D-0001 · preuve : fichier:memory/requests/D-0001-questions-de-depart.md · date : 2026-12-29

Chaque lot fini s'ajoute à la pull request ouverte, que Théo fusionne quand il
veut ; la branche repart alors de la branche par défaut. Pas une pull request
par tâche.
