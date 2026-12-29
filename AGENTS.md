# Notes de travail sur ce dépôt

Contexte accumulé au fil des sessions de correction. À lire avant de toucher au
code : plusieurs décisions ci-dessous ont été prises sources en main, et les
refaire autrement serait une régression.

## Le projet

Implémentation C++23 / Qt6 / CMake du jeu de société *Minivilles* (*Machi Koro*),
projet de LO21 à l'UTC. ~62 en-têtes et 62 sources, plus les visuels des cartes.

- `cartes/` — modèle des cartes. Un fichier par carte, rangé par couleur.
  `Carte` est la classe de base abstraite, `Batiment` et `Monument` en dérivent.
- `controleur/` — `Partie` (singleton) mène le jeu ; `EditionDeJeu` compose les
  éditions ; `Pioche` et `Shop` gèrent la distribution. `VuePartie` est la
  fenêtre de jeu, `VueInfo` le journal.
- `joueur/` — `Joueur`, l'état d'un joueur.
- `vue/` — le plateau, une `QGraphicsScene` de taille logique fixe 1600 x 900.
  `Perspective` porte **toute la géométrie** : la table et la caméra qui la
  regarde. `ScenePlateau` fait la mise en page et met en scène le tour,
  `VuePlateau` est la `QGraphicsView` qui l'ajuste à la fenêtre, `ItemCarte` et
  `ItemBouton` sont les éléments, `Decor` dessine tout ce qui n'existe pas dans
  `assets/`, `StyleJeu` habille les menus et les fenêtres de choix.

## La table, et la caméra

Le plateau n'est pas une grille de panneaux : c'est une **table ovale filmée
d'au-dessus et de trois quarts**, sur laquelle les cartes sont *couchées*. C'est
la maquette validée, et le point sur lequel une première tentative s'est
fourvoyée en reconstruisant un tableau de bord plat.

Quatre choses à savoir avant d'y toucher :

- **Tout se mesure en unités de table**, pas en pixels. L'ovale a 636 de demi-
  largeur et 404 de demi-profondeur ; une carte de boutique fait 92 de large
  *dans le plan*. C'est la caméra qui décide de ce que cela donne à l'écran, et
  elle change tout d'un coup.
- **L'inclinaison est le seul réglage qui compte** : le rapport
  `HAUTEUR_CAMERA / RECUL` de `Perspective.cpp`. Caméra basse, la table s'aplatit
  et les cartes deviennent des traits ; caméra haute, on tombe sur une vue de
  dessus. Le réglage actuel regarde la table à environ cinquante-trois degrés.
- **La focale et le centre vertical se calculent tout seuls** (`Cadrage`), pour
  que le tapis projeté tombe à la largeur et à la place voulues. Les fixer à la
  main obligeait à reprendre tous les autres nombres dès qu'on touchait à
  l'inclinaison — c'est ce qui a coûté le plus de temps.
- **La table déborde du cadre par le bas**, et c'est voulu. Un ovale se pince à
  ses deux pointes, et la pointe proche est justement celle où le joueur pose ses
  propres cartes : en la laissant sortir de l'écran, la bande visible du bord
  proche reste large. Conséquence : le feutre n'est plus toujours ce qui borne
  une rangée, l'écran l'est aussi — d'où `Perspective::place_ecran()`, dont
  `poser_cartes()` prend le minimum avec `demi_largeur()`.

Une carte posée occupe un quadrilatère du plan, obtenu par
`QTransform::quadToQuad`. Soulevée, elle interpole ses quatre coins vers un
rectangle droit à taille de lecture fixe : c'est le même mécanisme qui sert au
survol et au projecteur, et c'est ce qui règle la lisibilité que la perspective
coûte. Les cartes qui **ne sont pas sur la table** — les monuments, épinglés à la
plaque de leur propriétaire — passent par `poser_hors_table()` : sans cela, le
premier survol les téléportait au centre du tapis.

## Où l'on s'assied autour de la table

Les adversaires sont **tous au fond**, côte à côte dans l'ordre du tour. Les
asseoir sur les flancs paraissait plus juste, mais le flanc de la table est
aussi le bord de l'écran : leurs cartes y passaient sous les dés et sous la
pioche, qui n'ont nulle part où aller ailleurs depuis que la table remplit le
cadre. Tous au fond, les deux flancs se libèrent et la boutique peut s'étaler.

`poser_cartes()` ne reçoit pas une taille de carte mais un **plafond** et une
**bande** : il essaie chaque nombre de rangées et garde celui qui *montre le plus
de carte*. Ce n'est pas la même chose que la plus grande carte — onze cartes sur
une rangée sont grandes mais recouvertes aux trois quarts, alors qu'en deux
rangées elles se voient entières. Trois bornes encadrent chaque essai : la
lisière qu'une carte doit laisser voir à sa voisine, la profondeur au-delà de
laquelle une seconde rangée sortirait du feutre par le fond, et le rétrécissement
de la table pour une ville posée loin du centre. Un seuil fixe de huit cartes par
ville donnait, à deux joueurs, des villes minuscules dans une bande vide et, à
six, des cartes trop grandes dont on ne voyait qu'un coin.

Dans un éventail, c'est la carte de **gauche** qui passe devant sa voisine :
chaque carte ne laisse voir que son bord droit, et c'est là qu'est le numéro
d'activation. Étalé dans l'autre sens, un éventail serré ne montrait que des
coins vides.
- `assets/` — visuels des cartes, des monuments et des dés.

## Compiler et lancer

```bash
cmake -S . -B build -G Ninja
cmake --build build
cd build && ./Machi_Koro
```

**Le binaire doit être lancé depuis un sous-répertoire direct de la racine.**
Les visuels sont référencés en relatif sous la forme `../assets/...` : lancé
d'ailleurs, le jeu démarre mais toutes les cartes s'affichent vides.

## Vérifier les données des cartes

```bash
cmake --build build --target verifier_cartes
cd build && ./verifier_cartes
```

`cartes/donnees_cartes.h` est la transcription des 39 bâtiments et 8 monuments
depuis leurs visuels : coût, numéros d'activation, couleur, type, image.
L'outil instancie toutes les cartes du jeu et compare champ par champ. Il rend 1
en cas d'écart, donc il est utilisable en intégration continue.

**En cas de divergence, c'est la carte qui a raison.** On corrige le code, pas
la table — sauf si la transcription elle-même est fautive, auquel cas il faut
regarder le visuel dans `assets/` avant de trancher.

Attention à ce que cet outil **ne** couvre **pas** : il vérifie les *données*
(coût, numéros, couleur, type, image), jamais la *logique* des effets. Les 47
`declencher_effet()` ont été relus une fois à la main, confrontés à la
description que porte chaque carte : aucun écart de comportement. Rien
n'automatise ce contrôle, il faut le refaire à la main après toute modification
d'effet.

## Jouer des parties automatiquement

Il n'y a pas de tests unitaires. Le filet de sécurité est une batterie de
parties entièrement pilotées par l'IA, sous AddressSanitizer et
UndefinedBehaviorSanitizer. Le principe :

- compiler les sources du jeu avec un `main` de remplacement qui crée une partie
  100 % IA et fait tourner la boucle d'évènements ;
- neutraliser **quatre** temporisations de `Partie`, **sur une copie de travail**
  et jamais dans le dépôt : `QTimer::singleShot(2000, …)`, `(1000, …)`, et les
  deux constantes `DELAI_EFFET` et `DELAI_ETAPE` qui cadencent le rejeu du tour.
  Sans ces deux dernières, une partie de cent tours dure plusieurs minutes ;
- détecter la fin de partie par `Partie::get_vue_partie() == nullptr`, et penser
  à `app.setQuitOnLastWindowClosed(false)` sinon Qt quitte avant qu'on l'observe.

Couvrir au minimum : Standard seule, + Green Valley, + Marina, + les deux, puis
Deluxe et Custom, sur plusieurs graines. Une partie dure 60 à 160 tours.

**La batterie ne joue que des IA, et ne passe donc jamais par la scène.** Le
parcours humain — cliquer une carte, lire le panneau, cliquer « Construire » —
n'est exercé par rien d'autre qu'une sonde séparée, qui envoie de vrais
évènements souris à la `QGraphicsView` (`QApplication::sendEvent` sur
`viewport()`, position obtenue par `mapFromScene`). Cette sonde fonctionne sous
le greffon `offscreen` : c'est le seul moyen de vérifier que la chaîne clic →
achat → tour suivant tient encore après un remaniement.

## Décisions de règles, avec leur source

Ne pas revenir dessus sans une source au moins équivalente.

| Point | Valeur | Source |
|---|---|---|
| Ordre de résolution | rouge, puis bleu/vert, puis violet | livret |
| Revenu minimum si on n'achète rien | n'existe pas | livret |
| Victoire Standard | 4 monuments | livret |
| Victoire Standard + Marina | 6 monuments | livret |
| Victoire Deluxe | 5 monuments, 2 à 5 joueurs | éditeur |
| Joueurs, base et extensions | 2 à 4 | livret |
| Jet du Chalutier | un seul par tour, partagé par tous | livret |
| Bonus du Port | +2 au total, jamais +1 par dé | livret |
| Établissements fermés | comptent toujours pour les autres cartes | livret |
| Réouverture | bleu : tour de n'importe qui ; rouge : tour des autres ; vert et violet : son propre tour | livret |
| Cartes liées au Port | exigent un Port **construit** | livret et cartes |
| Hôtel de ville, Fabrique du Père Noël | monuments offerts construits, hors condition de victoire | livret et fiche produit |
| Fabrique : lancé cassé | 3 pièces **et** relance du même nombre de dés | règle de la carte |

Le **Club privé** face au Centre commercial a l'air d'un point litigieux, mais
la question est **sans objet**. La carte prend « toutes les pièces » du joueur
actif ; le supplément du Centre commercial est, pour toutes les cartes rouges,
prélevé sur ce même joueur. Une fois sa bourse vidée, il n'y a pas de pièce
supplémentaire à prendre. Les deux lectures — majorer ou non — donnent
exactement le même résultat quelle que soit sa fortune, y compris zéro. Vérifié
par une sonde comparant les deux à 0, 1, 5, 8 et 20 pièces.

Inutile donc de chercher une source, et inutile d'ajouter `ctx.supplement` dans
`ClubPrive::declencher_effet()` : cela ne changerait rien.

Deux valeurs ne reposent sur aucune source publiée, et ne le peuvent pas :

- **l'édition Custom** (2 à 6 joueurs, 6 monuments) est une création du projet ;
  les valeurs d'origine des auteurs ont été conservées ;
- **le « lancé cassé »** de la Fabrique du Père Noël simule un dé qui bascule sur
  une arête, impossible en numérique : quatre dés séparés totalisant 16, soit
  environ 9,6 % des tours.

## Pièges connus

- `Partie::possede_monument()` retrouve la **carte** d'un monument, construit ou
  non. Pour savoir s'il est bâti, c'est `Joueur::monument_construit()`.
- `Joueur::get_monument_jouables()` inclut les monuments offerts. Pour la
  victoire et pour les cartes qui comptent les monuments, c'est
  `Joueur::nb_monuments_construits()`.
- Les objets `Batiment` sont **partagés entre les joueurs** : un même pointeur
  sert à tous. Aucun état propre à un joueur ne peut y vivre. C'est pourquoi les
  jetons de la Startup sont stockés dans `Joueur`.
- `Joueur::get_liste_batiment()` renvoie ses `map` **par valeur**, et il faut que
  ça reste ainsi. Les boucles de résolution des effets itèrent dessus tout en
  déclenchant des cartes qui modifient la ville du joueur : l'Entreprise de
  déménagement, **verte**, retire un bâtiment pendant la boucle verte ;
  l'Entreprise de rénovation et le MGA Game Center en ferment pendant la boucle
  violette. Rendre une référence invaliderait l'itérateur de la boucle en cours.
  L'audit avait classé cette copie en défaut de qualité : c'est une erreur, la
  corriger introduirait un comportement indéfini.
- Le déroulement du tour passe par des `QTimer::singleShot`. Ne pas revenir à des
  appels directs : `jouer_tour → acheter_carte_ia → suite_tour → jouer_tour`
  empilait la partie entière sur la pile d'appels.
- `VuePartie` porte `Qt::WA_DeleteOnClose`. La fermer programme sa destruction :
  ne jamais l'utiliser comme parent après l'avoir fermée.
- Le tour se **résout d'un bloc**, puis se **rejoue** à l'écran. `Partie::declencher()`
  photographie les bourses avant et après chaque `declencher_effet()` et empile un
  `Declenchement` ; `rejouer_effets()` les repasse un par un, avec minuterie, avant
  d'ouvrir la phase de construction. Conséquences à garder en tête :
  - `phase_achat()` n'est plus la fin de `jouer_tour()` mais la fin du rejeu ;
  - les mouvements de pièces sont **déduits** des variations de bourse, aucune
    des 47 cartes n'a été modifiée pour cela ;
  - deux monuments se déclenchent *après* le rejeu, l'Aéroport et le Parc
    d'attractions : `montrer_dernier_effet()` les affiche à part, et doit rester
    **après** le rafraîchissement de `suite_tour()`, qui détruirait leur mise en
    lumière ;
  - les fenêtres modales des cartes à choix s'ouvrent pendant la résolution, donc
    *avant* le rejeu. C'est assumé : les déplacer demanderait de découper les
    quatre boucles de couleur en étapes asynchrones.
- Une ville se **déplie** quand l'étape en cours peut y activer quelque chose, ou
  quand le joueur a épinglé sa plaque d'un clic. Dépliée, elle déborde un quart
  sur ses voisines et ses cartes grandissent. La reculer davantage ne servirait à
  rien : au fond, c'est la boutique qui l'arrête, et la perspective ne rend qu'un
  centième.
- `QPainterPath` remplit en **pair-impair** par défaut. Le bandeau coloré d'une
  plaque est l'union de deux morceaux qui se recouvrent : sans
  `setFillRule(Qt::WindingFill)`, leur intersection ressortait en trou clair au
  beau milieu du bandeau, en travers du nom du joueur. `simplified()` ne corrige
  rien, il applique la règle en vigueur. Ailleurs, `Decor` passe par `united()`,
  qui ne pose pas la question.
- Les objets de la scène sont détruits et recréés par `ScenePlateau::rafraichir()`.
  Tout pointeur gardé vers un `ItemCarte` doit être oublié à ce moment : c'est ce
  que fait `vider()` pour `cartes_projetees`.
- `QGraphicsPixmapItem` n'est **pas** un `QObject` : `QPropertyAnimation(item, "pos")`
  compile mais n'anime rien. Les jetons sont déplacés par un `QVariantAnimation`
  dont on branche `valueChanged`.
- Une carte survolée grandit d'un cinquième et déborde sur ses voisines : il faut
  la passer devant (`setZValue`) à l'entrée et la remettre à sa place à la sortie,
  sinon elle passe *sous* la suivante de la rangée.
- Habiller un `QSpinBox` par feuille de style force Qt à dessiner lui-même ses deux
  boutons, et il ne sait pas tracer une flèche à partir de bordures CSS : il les
  remplace par des carrés. `StyleJeu` laisse donc le compteur au style Fusion.
- `QWidget::setStyle()` **ne prend pas** la propriété du style qu'on lui passe,
  contrairement à `QApplication::setStyle()`. Le style Fusion est posé une fois
  dans `main()` et tous les widgets en héritent : un `setStyle()` par widget
  construit un second objet identique que personne ne libère.
- `QLayout::replaceWidget()` rend l'élément de disposition qui contenait
  l'ancien widget. Il appartient à l'appelant, qui doit le détruire.
- Ne rien libérer dans le destructeur de `VueDes` : ses `QLabel` appartiennent à
  la disposition et ses `QMovie` à `VuePartie`, détruite dans un ordre non
  garanti.
- Une taille imposée par `setFixedSize()` sur une étiquette coupe le texte dès
  qu'il s'allonge (nom de joueur saisi, extensions cumulées). Préférer
  `setMinimumSize()` et `setWordWrap()`.
- Le greffon Qt `offscreen` simule un écran de 800x600 : une fenêtre maximisée y
  reste enfermée et tout se chevauche. Pour juger une mise en page, sortir de
  l'état maximisé puis `resize(1920, 1080)` avant `grab()`.
- `Partie::ajout_batiment()` **dédoublonne par nom** avant de cloner : dans une
  partie donnée, un nom de carte correspond à exactement un `Batiment*`. Comme
  `Joueur::ajouter_batiment()` compare les pointeurs, un joueur n'a jamais deux
  entrées pour la même carte. Plusieurs cartes en dépendent, dont le `break` du
  Fleuriste. Un test qui construit ses cartes avec `new` casse cette hypothèse
  et mesure autre chose que le jeu.
- `EntrepriseRenovation` ferme le bâtiment *choisi par le joueur* plutôt que
  celui trouvé chez chaque adversaire, et `Fleuriste` comme `CaveAVin` sortent
  de leur boucle de comptage par un `break`. Les trois ne sont corrects que
  parce qu'un nom de carte correspond à un seul pointeur (voir ci-dessus).
- Les parties de la batterie ne sont **pas reproductibles** d'une exécution à
  l'autre, même à graine fixée et sans ASLR : le harnais ferme les fenêtres
  modales sur une minuterie, et l'instant où il les intercepte change l'issue.
  Un remaniement ne peut donc pas être validé en rejouant la même partie avant
  et après. À la place : vérifier que chaque ligne modifiée correspond bien à la
  substitution attendue, et sonder les cartes concernées une à une.
- Le greffon `offscreen` résout les chemins relatifs depuis le **répertoire
  courant du processus**, pas depuis l'exécutable. Une sonde lancée d'ailleurs
  que d'un sous-répertoire direct de la racine affiche des cartes vides — c'est
  le repli de `ItemCarte`, pas un bogue.

## Ce qui reste à faire

**Interface** — refaite entièrement. L'ancienne empilait des widgets à tailles
fixes ; le plateau est maintenant une `QGraphicsScene` de taille logique fixe
que la vue ajuste à la fenêtre. `VuePartie` n'en garde que la façade attendue par
le contrôleur et les cartes. `VueShop`, `VueJoueur`, `VueDes` et `VuePioche` ont
disparu, leur travail étant fait par la scène.

Plus aucune fuite attribuable au code du projet — **0 o**, contre 968 o avant la
refonte : le `QWidget` racine de `jouer_partie()` n'existe plus, et `VuePartie`
détruit son journal. Restent 1268 o en 16 allocations, toutes internes à Qt.

Reste, côté confort :

- la table garde deux croissants de feutre vides sur les flancs, entre la
  boutique et les panneaux des dés et de la pioche ;
- à six joueurs, les plaques du fond se chevauchent d'une douzaine de pixels et
  leurs vignettes de monument se serrent comme une pile ;
- les avatars sont dessinés au trait et ne distinguent que quatre silhouettes,
  alors que l'édition Custom accepte six joueurs — au-delà, elles se répètent, la
  couleur seule les sépare ;
- le journal du tour est écrit pendant la résolution et se trouve donc en avance
  d'un tour sur le rejeu. Le mettre au pas demanderait de tamponner les messages
  des 47 cartes.

**Documentation** — `uml-qt.puml` date de la remise initiale et ne décrit plus le
code : il était déjà périmé avant la refonte graphique (il montre encore
`declencher_effet(possesseur, bonus)` et un type de bâtiment porté par une
chaîne). Le README le signale. Le régénérer est un chantier à part entière.

**Architecture** — traité, dans l'ordre prévu : énumération `type_bat` à la place
des chaînes ; `beneficie_centre_commercial()` posée à la carte ; point d'accroche
`a_l_achat()` sur `Batiment` ; `ContexteDeclenchement` à la place du couple
`(possesseur, bonus)`.

Reste un nettoyage : plusieurs cartes bleues nomment `joueur_actuel` une
variable locale qui désigne en fait le **possesseur** de la carte, pas le joueur
dont c'est le tour.

`Carte::get_nom()` rend l'**identifiant interne** — « HotelDeVille », « ChampBle »
— qui sert de clé partout : recherche d'un monument, comparaison à l'achat, table
de référence. Ce qu'on montre au joueur, c'est `get_nom_affiche()`, adossé à la
table `nom_lisible()` de `cartes/Carte.cpp`. Une carte ajoutée sans y figurer
retombe sur son identifiant : c'est visible, pas silencieux.

Le contrôleur ne branche plus sur le nom d'un **bâtiment** pour lui appliquer un
effet. Il cite encore dix cartes par leur nom, mais pour autre chose : les six
monuments, dont il ordonne l'activation au fil du tour (`CentreCommercial`,
`Gare`, `TourRadio`, `Port`, `ParcAttraction`, `Aeroport`), les deux monuments
offerts (`HotelDeVille`, `FabriqueDuPereNoel`) et la main de départ (`ChampBle`,
`Boulangerie`). Sortir la séquence d'activation des monuments du contrôleur
serait le chantier suivant.

## Conventions

- Commits et documentation en français.
- Ne mentionner aucun nom de modèle dans ce qui part sur le dépôt.
- Les messages de commit expliquent le *pourquoi* et citent la source d'une
  décision de règle.

<!-- socle:debut — section posée par l'installeur, régénérée à chaque mise à jour -->

## Socle : mémoire, documentation et tests

Ce dépôt utilise le socle (version et empreinte : `.socle/engine.lock`).
Ce fichier dit **comment** travailler ;
**où en est le projet** se calcule, et ne s'écrit jamais à la main.
Messages, récaps, demandes et mémoire : en français, même si l'outil relance en anglais.

### Au démarrage, et après chaque compactage

`python3 .socle/socle state` imprime l'état dérivé, puis l'essentiel de la
mémoire. Sous Claude Code, le hook `SessionStart` le fait seul ; sous un
autre agent, le lancer d'abord. Rien de ce qui n'y figure pas n'est acquis.
Ce que l'humain a écrit lui-même depuis le dernier commit de l'agent, l'état
le liste : le lui citer dans la réponse suivante, par son identifiant et son
lien. Un premier message qui demande de
reprendre ou de continuer, quelle qu'en soit la forme (« reprends »),
cherche d'abord la passation : `git fetch --prune origin`, puis
`python3 .socle/socle handoff check`, dont il suit les étapes ; le skill
`socle-handoff` se charge sur un refus de la garde, ou pour écrire une
passation.

Si l'état n'a pas été injecté au démarrage d'une session de Claude Code, ses
hooks ne sont pas chargés : le dire à l'humain avant tout travail, ne rien
pousser, et ne jamais écrire soi-même un réglage de Claude Code pour les
rétablir.

Une consigne de l'humain donnée dans la conversation, qui vaut au-delà du tour
(une règle, une préférence, une interdiction), s'écrit dans la mémoire avant de
continuer, dans les consignes (`socle new directive`), avec son texte exact, et
au journal ; une décision s'écrit en décision, une attente en besoin `bloqué`.
Une parole qui ne vaut que pour la session s'écrit, datée, au chantier actif et
au journal, jamais en consigne ; la session finie, elle ne vaut plus et quitte
le chantier actif.
Avant de s'appuyer sur une consigne, son texte exact se lit.

### La mémoire, dans `memory/`

| Couche | Où | Règle |
| --- | --- | --- |
| Canonique | `memory/canonical.md` | faits avec statut et preuve ; ne change qu'avec une preuve nouvelle |
| Actif | `memory/active.md` | chantier en cours, prochaines étapes ; réécrit, borné |
| Consignes | `memory/directives.md` | consignes de l'humain, texte exact inchangé ; levées par une demande validée |
| Décisions | `memory/decisions/` | une ADR par fichier, le seul registre des décisions du projet ; seul son statut change ensuite |
| Journal | `memory/journal/` | une entrée datée par événement ; ajout seul ; aucun geste futur de l'humain |
| Backlog | `memory/backlog/` | quatre formes, chacune son préfixe : besoin `B-` (« Satisfait quand »), tâche `T-` qui nomme son besoin (« Fait quand »), lot `L-` de tâches, jalon `JA-` de besoins ; ordonnées par `après`, avec leur priorité (l'état en calcule les tâches prêtes) ; closes par `socle close` : statut, référence, rangement |
| Demandes | `memory/requests/` | décisions humaines en file, au contrat du skill `socle-request` |

Une entrée : `## F-NNNN — titre`, puis une ligne `> statut : mesuré · preuve : commit:<sha>`.
Statuts d'un fait : `mesuré` (avec `preuve`), `supposé`, `réfuté` (barré,
avec `refutation`), `validé` (avec `validation : D-NNNN`, après la réponse
de l'humain). Format complet : `.socle/engine/socle/FORMAT.md`.
Un identifiant se calcule (`python3 .socle/socle new <type> "titre"`), il ne
se devine pas. En cas de conflit, l'ordre d'autorité est : le code et les
tests, puis la mémoire canonique, puis le journal.

### Politique d'autonomie (`.socle/policy.toml`, modifiée par l'humain seul)

1. **Assouplir un garde-fou** (`.socle/guardrails.toml`) exige une demande validée ; durcir est libre. Déclarer des fichiers tiers, qu'aucun contrôle ne juge (`[thirdparty] paths`), assouplit.
2. **Supprimer un test ou changer une valeur attendue**, dans un test ou un fichier de cas déclaré, exige une demande validée, ou une spécification que l'humain a lui-même changée et qui nomme le test ; une ADR écrite par l'agent ne suffit pas.
3. **Décision de conception** : réversible et mesurable, l'agent décide et écrit une ADR ; coûteuse à défaire, demande.
4. **Action irréversible ou externe** (force-push, push sur la branche par défaut, publication, suppression distante hors `socle prune-branches`, dépense) : toujours une demande. Le hook la refuse.
5. **Mémoire** : ajout seul ; « réfuté » exige une référence de mesure ; « validé » ne s'écrit qu'après la réponse de l'humain.
6. **Débordement de périmètre** : un bug voisin va au backlog, il ne se corrige pas, sauf s'il bloque.
7. **Échec répété** : contrôles rouges après trois tentatives, arrêt et escalade par une demande qui résume.
8. **Validation requise** : mettre la demande en file, travailler sur autre chose, ne jamais deviner.

### Demandes de décision humaine

Une décision qui revient à l'humain se pose en demande, qui se lit seule
quand le contexte est perdu, et dont le lien se donne dans la conversation.
L'humain répond dans la conversation ; l'agent consigne sa réponse mot pour
mot, sans jamais la choisir, et la recopie au journal. Une décision qui
demande du contexte, approuver un document compris, s'écrit toujours en
demande. Ce que l'humain tranche
dans la conversation, de lui-même ou sur une question courte, se consigne
aussitôt de même, en séance. Un arbitrage « pour l'instant », ou sous une
condition que l'humain juge, n'écarte pas seul un sujet : la question lui
revient. Comment : le
skill `socle-request`. Un besoin dont la conception n'est pas tranchée pose
d'abord sa question d'intention, en quelques lignes, dans la
conversation ; sa spécification et son code se font ensuite dans le même
lot.

### Lire la mémoire à la demande

Le démarrage n'injecte que l'état, le chantier actif, les consignes en
vigueur, les titres des faits et les dix dernières décisions, sous une borne ; ce qu'une ligne `!! coupé`
dit manquer se lit aussitôt. Le reste se lit dès qu'il sert :

- un identifiant cité (`F-`, `C-`, `B-`, `T-`, `L-`, `JA-`, `ADR-`, `D-`, `J-`) se lit avant de
  s'appuyer dessus : `python3 .socle/socle show <ID>`, qui donne aussi son
  empreinte ;
- avant une décision de conception, `socle show --index decisions` dit si
  elle est déjà prise : on ne la rouvre pas sans fait nouveau ;
- avant d'ouvrir une entrée du backlog, son index (`socle show --index
  backlog`) dit si elle existe déjà ;
- pourquoi une chose est ainsi : le journal (`grep -rn "<mot>"
  memory/journal/`) ;
- la suite, quand l'humain la demande : coller dans la réponse la sortie
  de `python3 .socle/socle roadmap --format markdown`.

La lecture se prouve : une décision, une demande ou une entrée du backlog
nouvelles citent ce qu'elles ont lu avec son empreinte (`ADR-NNNN@xxxxxxxx`,
`lu : decisions@…`, `lu : backlog@…`) ; une consigne, partout. Une empreinte périmée ou inventée est
refusée : relire l'entrée. `socle new` pose l'empreinte de l'index.

### Les skills

Une procédure rare a son skill, chargé sur sa description :
`socle-request` (les demandes), `socle-batch` (mener un lot),
`socle-handoff` (passer la main à une session neuve), `socle-review` (la
revue d'un lot),
`socle-direction-review` (la revue de cap), `socle-update` (la mise à
jour du socle) et `socle-resume` (en session cloud, à chaque tour qui
agit : reprendre après une limite d'usage), posés par l'installeur dans
`.claude/skills/` et protégés ; un autre agent y lit leur `SKILL.md`.

Une procédure du projet qui se refait s'écrit en skill à la deuxième fois, dans `.claude/skills/<nom>/SKILL.md` : un
nom sans le préfixe `socle-`, un en-tête `name` (le nom du
dossier) et `description`, et une
entrée au journal qui le dit. Un skill dit comment faire, la mémoire ce qui
est et pourquoi : il n'en recopie rien. Ses commandes, dans des blocs de
code, sont jugées comme le hook les jugerait ; une commande à ne pas lancer
se cite dans le texte.

### Livrer le travail

L'agent enchaîne les tâches prêtes sans attendre de message. Il annonce d'abord le lot, pas forcément tout ce
qui est prêt, puis s'y met ; à la fin du
lot, il enchaîne le suivant si la session le permet, et s'arrête quand
tout ce qui reste attend une décision de l'humain. Il ne change pas une priorité que l'humain a donnée. Un besoin sans tâche ouverte se
découpe d'abord en tâches. Le lot se forme en balayant tout le backlog
ouvert ; une tâche ouverte ensuite rejoint le prochain lot dont la règle
s'applique, jamais celui en cours. Il se garde au backlog
(`socle new batch`) et se mène selon le skill `socle-batch`. Avant le push d'un lot qui pose ou
change un garde-fou, un format que d'autres parties lisent, ou plus de
150 lignes de code et de tests, il le fait relire par un relecteur sans
contexte, contre le « Fait quand » de ses tâches ; un autre lot, il le
relit lui-même (le skill `socle-review`). Avant son code, un besoin écrit sa
spécification s'il n'est pas tranché, son modèle de menace s'il pose ou
change un garde-fou (sa section `## Modèle de menace`, ou la décision
qu'il cite). Seuls les constats bloquants se corrigent dans le lot ; un
autre va au backlog s'il est important et vu en usage réel, ou d'effet
irréversible ; sinon il s'écarte, et revient s'il est vu.

Par défaut, tout se fait sur une branche de développement, avec une seule
pull request ouverte à la fois : chaque lot fini s'y ajoute, l'humain la
fusionne quand il veut, et la branche repart alors de la branche par
défaut. Si la politique le permet (le guide, « La fusion par l'agent »),
l'agent fusionne lui-même la sienne, aux conditions du skill
`socle-batch`. Une pull request par tâche, seulement si l'humain l'a
choisi. Une session neuve qui trouve ouverte la pull
request d'une autre demande à l'humain de la fusionner d'abord, ou de
l'autoriser à y continuer ; partie d'une passation que sa garde
accepte, elle suit les étapes de la garde, qui disent quelle pull
request devient la sienne. Un prototype qu'on ne compte pas fusionner se
fait sur une branche jetable, nommée d'un préfixe de `[branches] disposable`
des garde-fous (`proto/` par défaut).

### Avant de conclure

- `python3 .socle/socle verify --fast` passe ; `verify` exécute tout.
- Si du code a changé, la mémoire aussi : chantier actif, journal, backlog.
- Si du code associé à une doc a changé (`[[docmap]]` des garde-fous), la doc change dans le même travail, ou le commit qui change ce code porte le trailer `Dispense-doc: <raison>`, qui ne vaut que pour lui.
- Un seul commit par commande, `git revert` compris : le second est refusé.
- Un correctif (titre `fix:` ou trailer `Corrige: T-NNNN`) livre un test qui échoue sur le commit parent.
- Une fonction publique ajoutée ou modifiée est nommée par au moins un test, ou un commit la dispense nommément avec sa raison (`Dispense-test: f, g — <raison>`). Du code existant découvert sans test : le test s'écrit tout de suite s'il est dans le périmètre du travail, sinon un besoin va au backlog.
- Une action que seul l'humain peut faire (refusée par le hook, réglage d'un service, fichier qu'il détient) va au backlog avec `pour : humain`.
- Un défaut du socle lui-même, vu au cours du travail, se note aussitôt : `python3 .socle/socle new defect "…"` ; l'humain l'envoie par le lien que rend `socle defects`, donné à la fin du lot, ou tout de suite s'il bloque.
- **Toute intervention qui a agi se termine par un récap, puis deux lignes** : `Pour toi :` — ce qui revient à l'humain, décisions en attente et actions à faire, ou « rien », jamais une proposition qu'il peut ignorer —, chaque point compréhensible sans le raisonnement de l'agent (ce que c'est, pourquoi, ce que change sa réponse), et `Ensuite :` — la suite proposée (prochain jalon, ce qu'il reste à faire avant), ce que l'agent fera seul et ce qu'il attend (une CI, un match : quoi, et jusqu'à quand). L'état calcule ce qui revient à l'humain.
- **Un fichier à lire, ou une pull request, se donne par son lien** : `python3 .socle/socle url <chemin|ID>` donne le permalien, une fois le fichier poussé ; une demande en attente se cite avec son lien, un lien par son adresse entière, un chemin du dépôt entre accents graves en entier, un nom seul sans eux. Un chemin d'un autre dépôt s'écrit `depot:chemin`, le dépôt lié dans le projet par son adresse, ou déclaré dans `[references] repos` des garde-fous.

### Ne jamais

- compléter un SHA de tête, inventer un identifiant ou une référence ;
- écrire dans un fichier protégé (politique, adaptateur, verrou du moteur, hooks, CI, réponses humaines), ni par un script en ligne un texte qui cite son chemin : l'outil d'écriture ou d'édition l'écrit ;
- répondre à la place de l'humain (`socle answer` sans `--relayed` ni citation), ou lancer `socle approve`, réservé à l'humain ;
- contourner un hook (`--no-verify`) ;
- poser une question à l'humain dans le widget de questions de l'agent.

### Ce qui tourne tout seul

| Où | Quoi |
| --- | --- |
| `.claude/settings.json` | hooks de Claude Code : `SessionStart` (état dérivé ; en session cloud, les outils de l'adaptateur), `PreToolUse` (refus), `Stop` (contrôles de fin de tour) |
| `.socle/git-hooks/` | hooks git : `pre-commit` (contrôles rapides), `prepare-commit-msg` (trailers `Socle-Hooks`, `Socle-Hooks-Since-Commit`), `commit-msg` (en avertissement, une fonction sans test ni dispense, un correctif sans test, un commit d'agent sans ses hooks), `pre-push` (`verify --fast` sur le dernier commit, la plage qui part jugée comme en CI) |
| `.github/workflows/socle.yml` | CI : capacités de l'adaptateur, tous les contrôles contre la base, auto-test du socle, la suite du projet en résumé |
| `.git/socle/hooks.log` | trace locale de chaque hook qui tire, non versionnée, commune aux worktrees |

Liste des contrôles : `python3 .socle/socle checks`.

<!-- socle:fin -->
