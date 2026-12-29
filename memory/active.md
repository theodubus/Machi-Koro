<!-- socle: couche=actif zone=publique -->
# Chantier actif

Réécrit au fil du travail et borné. Ce qui en sort s'archive dans le journal.

## En cours

L'installation du socle, dans une pull request qui attend sa fusion. Elle
apporte, en plus du socle lui-même :

- l'adaptateur C++ (ADR-0001) : CTest lance les tests, doctest les écrit ;
- les premiers tests du projet, qui n'en avait aucun — `test_perspective`,
  `test_noms_cartes`, et `verifier_cartes` enregistré comme test (F-0006) ;
- `CMakeLists.txt` remanié : les sources du jeu deviennent une bibliothèque
  statique, pour qu'un exécutable de test ne les recompile pas toutes.

Rien d'autre n'est en cours : le travail reprendra dans une session neuve,
après la fusion.

## Prochaines étapes

1. **B-0001 passe devant tout** : Théo joue une partie complète. Le reste du
   backlog est écrit sans savoir ce qu'une partie jouée révélerait.
2. Répondre à D-0001, les questions de départ, qui fixent le but, l'autonomie
   et la façon de livrer.
3. Ensuite, selon ce que la partie aura montré : B-0002 (lisibilité à six
   joueurs), B-0003 (tests sur le modèle), B-0004 (architecture), B-0005 (UML).
