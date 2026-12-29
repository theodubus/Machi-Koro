# Machi Koro — cadrage

## Ce que c'est

Une implémentation en C++23 / Qt6 / CMake du jeu de société *Minivilles*
(*Machi Koro*), écrite pour l'UV **LO21** à l'Université de technologie de
Compiègne par cinq auteurs, et reprise depuis.

Chaque joueur développe sa ville : on lance les dés, les bâtiments dont le
numéro sort produisent des revenus, et l'argent gagné sert à acheter des
cartes ou à construire des monuments. Le premier qui a construit tous les
monuments de son édition gagne.

## Ce que le projet vise

Un jeu **qu'on a envie de lancer** : fidèle au livret, qui ne plante pas, et
dont l'interface se lit d'un coup d'œil. Trois critères, dans cet ordre :

1. **Juste.** Ce qu'une carte fait est ce que la carte dit. Toute valeur de
   règle est adossée à une source — le livret, la carte elle-même, l'éditeur —
   et l'écart entre le code et cette source se mesure, il ne s'estime pas.
2. **Solide.** Une partie va à son terme, quelle que soit l'édition, quel que
   soit le nombre de joueurs, sans crash ni fuite.
3. **Lisible.** Le plateau montre ce qui se passe : qui paie qui, quelle carte
   s'active, ce qu'on peut acheter.

Hors périmètre, sauf décision contraire : le jeu en réseau, une IA forte, le
portage mobile, et le remplacement de Qt.

## Où ça en est

Trois chantiers sont derrière nous, chacun validé et poussé.

- **Les défauts d'exécution.** Neuf crashs et comportements indéfinis relevés
  puis corrigés, dont une division par zéro atteinte par quatre cartes et une
  récursion qui empilait la partie entière sur la pile d'appels. Les parties
  jouables sont passées de 7 à 18 sur 18.
- **Les règles.** Dix-sept écarts au livret corrigés : l'ordre de résolution
  des couleurs, le bonus du Port, la condition de victoire avec Marina, les
  établissements fermés, le jet du Chalutier. Les 47 effets de carte ont été
  relus un par un contre le texte de leur carte. Un outil, `verifier_cartes`,
  compare les 39 bâtiments et les 8 monuments à une table de référence
  transcrite depuis les visuels, et rend 1 au moindre écart.
- **L'interface.** Refaite entièrement : le plateau est une `QGraphicsScene` de
  taille logique fixe où les cartes sont **posées à plat sur une table ovale**
  filmée d'au-dessus. Plus aucune fuite imputable au code du projet.

## Ce qui n'a jamais été fait

**Personne n'a joué à ce jeu à la main.** Toute la validation est
automatique : des parties d'IA contre IA sous AddressSanitizer et
UndefinedBehaviorSanitizer, une sonde qui envoie de vrais clics à la vue, un
outil qui vérifie les données des cartes. Rien de tout cela ne dit si le jeu
est **agréable**, si l'enchaînement des tours se suit, si les animations sont
à la bonne vitesse, si un joueur comprend ce qu'on attend de lui.

C'est le premier point à régler : une partie jouée par Théo, du menu à l'écran
de victoire, et ce qu'il en rapporte.

## Ce qui reste

Par ordre d'intérêt, aucun de ces points n'empêche de jouer.

| Chantier | Ce que c'est |
| --- | --- |
| **Faire jouer** | Théo joue une partie complète et dit ce qui cloche. Rien d'autre ne peut remplacer cela. |
| **Confort de l'interface** | Deux croissants de feutre vides sur les flancs ; à six joueurs, les plaques du fond se chevauchent ; les avatars ne distinguent que quatre silhouettes pour six joueurs ; le journal du tour est en avance d'un tour sur le rejeu. |
| **Tests** | Le projet n'en avait aucun avant l'installation du socle. Trois existent désormais ; il en faut sur le modèle — les effets de carte, la résolution d'un tour — là où une erreur ne se voit pas à l'écran. |
| **Architecture** | Plusieurs cartes bleues nomment `joueur_actuel` une variable qui désigne en fait le possesseur de la carte. La séquence d'activation des monuments vit encore dans le contrôleur, qui cite dix cartes par leur nom. |
| **Documentation** | `uml-qt.puml` date de la remise initiale et ne décrit plus le code. Le régénérer est un chantier à part entière. |

## Comment on travaille

- **Le français**, pour les commits, la documentation et la mémoire.
- **Une décision de règle cite sa source.** Le livret, la carte, l'éditeur. Les
  deux valeurs qui n'en ont pas — l'édition Custom, le « lancé cassé » de la
  Fabrique du Père Noël — sont signalées comme telles.
- **En cas de divergence entre le code et une carte, c'est la carte qui a
  raison.**
- **Aucun nom de modèle** dans ce qui part sur le dépôt.
- Les pièges déjà payés sont écrits dans `AGENTS.md` : les lire avant de
  toucher au code évite de les repayer.
