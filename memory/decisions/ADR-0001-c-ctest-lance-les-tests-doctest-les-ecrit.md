<!-- socle: couche=decisions zone=publique -->
# ADR-0001 — C++ : CTest lance les tests, doctest les écrit

> statut : acceptée · date : 2026-12-29 · lu : decisions@e3b0c442

## Contexte

Le socle ne reconnaît pas C++ : son installeur refuse de démarrer sans
adaptateur, et sans adaptateur il ne verrait rien des tests. Il en faut donc
un, écrit pour ce projet, qui lui dise deux choses qu'il ne peut pas deviner :
comment lancer les tests, et comment reconnaître un test dans un fichier.

Le projet n'avait aucun test. Sa validation reposait sur trois outils qui
vivent hors du dépôt ou à côté : une batterie de parties jouées par l'IA sous
AddressSanitizer et UndefinedBehaviorSanitizer, une sonde qui envoie de vrais
clics à la vue, et `verifier_cartes`, qui compare les 39 bâtiments et les
8 monuments à une table de référence transcrite depuis les visuels. Les deux
premiers demandent un `main` de remplacement et des temporisations neutralisées
*sur une copie de travail* : ils ne se lancent pas d'un `ctest`.

## Décision

**CTest lance les tests.** Le projet est déjà sous CMake, et CTest sait rejouer
un test seul par son nom — ce dont le socle a besoin pour prouver qu'un
correctif attrape bien son bogue.

**doctest les écrit**, version 2.4.12, sous licence MIT, versionné dans
`tests/doctest.h`. Un en-tête unique : la compilation ne dépend pas du réseau,
et un conteneur neuf n'a rien à installer de plus que Qt6, CMake et Ninja.
`TEST_CASE("…")` se reconnaît sans ambiguïté, et `CHECK` comme `REQUIRE` sont
des assertions que le contrôle des tests creux voit.

**Un fichier de `tests/` donne un exécutable et un test CTest du même nom.**
`CMakeLists.txt` balaie `tests/*.cpp` à la configuration, avec
`CONFIGURE_DEPENDS` pour qu'un fichier nouveau fasse reconfigurer. Le rejeu
d'un correctif relance le test du fichier qu'il ajoute : il lui faut ce
nom-là.

**`verifier_cartes` est enregistré comme test CTest**, et n'est plus
`EXCLUDE_FROM_ALL` : il vérifie une propriété réelle et rend 1 au moindre
écart.

**Les sources du jeu deviennent une bibliothèque statique**,
`machi_koro_lib` : sans cela, chaque exécutable de test recompilerait les
soixante-deux sources pour lui seul.

**La mutation est déclarée absente.** Le moteur du socle sait lire sept outils
de mutation, aucun pour C++ ; en poser un demanderait de lui apprendre à lire
son rapport. Ce qui la remplace est plus ancien que le socle : la batterie sous
sanitizers et `verifier_cartes`.

**Le formatage et l'analyse statique sont déclarés absents** : le projet n'a
pas de fichier `clang-format`, et en poser un réécrirait les soixante-deux
sources d'un coup ; `clang-tidy` demanderait une base de compilation et
plusieurs minutes par passage. Le compilateur, sous `-Wall -Wextra`, les
remplace.

## Conséquences

- Un correctif livre désormais un test qui échoue sur le commit d'avant. La
  preuve a été faite à l'envers avant d'installer le socle : en déplaçant le
  cadrage de la table dans `vue/Perspective.cpp`, `test_perspective` échoue sur
  deux assertions, et repasse une fois la valeur rétablie.
- La CI installe `cmake ninja-build qt6-base-dev qt6-multimedia-dev
  libgl1-mesa-dev` depuis les paquets d'Ubuntu, puis configure le projet.
  L'installateur officiel de Qt demanderait un compte, et le jeu n'emploie que
  Core, Gui, Widgets et Multimedia.
- `tests/doctest.h` est un fichier tiers : il est exclu des motifs de
  l'adaptateur, et aucun contrôle ne le juge.
- Pour défaire : l'adaptateur est un fichier protégé, que seul l'humain
  modifie ; le remplacer se fait en relançant l'installeur avec
  `--adapter <fichier.toml>`. Changer de cadre de test demanderait de récrire
  les trois fichiers de `tests/`, et rien d'autre.
