<!-- socle: couche=demandes zone=publique -->
# D-0002 — Remplacer l'adaptateur C++ pour que le hook de démarrage installe Qt6

> date : 2026-12-29

## Décision demandée

Remplacer l'adaptateur du projet par une version qui écrit la commande
d'installation des outils sur une seule ligne, pour que chaque session neuve
démarre avec Qt6, CMake et Ninja installés.

## Contexte

**Le projet.** Machi-Koro est une implémentation en C++23 et Qt6 du jeu de
société *Minivilles*, compilée par CMake et Ninja. Elle vient d'être équipée du
socle, un outil qui garde la mémoire du projet dans le dépôt et vérifie ce que
l'agent y produit.

**Le chantier.** Le socle ne reconnaît pas le C++ : il a fallu lui écrire un
*adaptateur*, un petit fichier de réglages qui lui dit comment lancer les tests
et comment en reconnaître un. Cet adaptateur déclare aussi les outils que la CI
doit installer avant de compiler — ici Qt6, CMake et Ninja, absents d'une
machine neuve. Il a été posé le 29 décembre 2026 avec l'installation du socle,
et il est **protégé** : toi seul peux le changer.

**La question.** Le conteneur d'une session repart de zéro à chaque fois. Le
hook de démarrage du socle y réinstalle les outils de l'adaptateur, en lançant
les mêmes commandes que la CI. Or il les lit autrement qu'un shell : il joint
les lignes d'un bloc `run:` par un point-virgule. La commande d'installation,
écrite sur deux lignes avec une continuation en fin de première ligne, s'est
donc coupée en deux, et a échoué au démarrage de cette session même.

Voici ce que le hook a lancé, et ce qu'il a rendu :

```text
sudo apt-get update ; sudo apt-get install -y --no-install-recommends \ ; cmake ninja-build qt6-base-dev qt6-multimedia-dev libgl1-mesa-dev
→ a rendu 1
  CMake Error: The source directory "/home/user/Machi-Koro/ninja-build" does not exist.
```

L'installation de paquets s'arrête sur la continuation restée seule, puis la
suite est lue comme un appel à CMake dont le répertoire source serait
`ninja-build`. **La CI, elle, passe** : c'est du YAML parfaitement valide, et
GitHub lance le bloc dans un seul shell. Seul le hook de démarrage trébuche.

La correction tient en une ligne : écrire la commande d'un seul tenant, sans
continuation. Elle touche le même texte dans la CI, d'où les deux fichiers
protégés ci-dessous. Le défaut du socle lui-même est noté en B-0006, à lui
envoyer.

## Éléments cités

- B-0006@c2f6d8d9 — le défaut du socle derrière cette demande : un bloc `run:`
  dont les lignes sont jointes par un point-virgule, ce qui casse une
  continuation.
- `.socle/adapter.toml` `sha256:716b79510719a7de`
- `.github/workflows/socle.yml` `sha256:d1da20403e710c24`

## Où regarder

- L'adaptateur tel qu'il est aujourd'hui :
  [.socle/adapter.toml](https://github.com/theodubus/Machi-Koro/blob/02068185500e23f09089713f6a8a6bbecc16e576/.socle/adapter.toml),
  sa section `ci_setup`, vers la ligne 35.
- Le défaut, avec la trace complète : l'entrée B-0006 du backlog.

Ce qu'il faut vérifier : que la liste des paquets reste la même — `cmake`,
`ninja-build`, `qt6-base-dev`, `qt6-multimedia-dev`, `libgl1-mesa-dev` — et que
seule sa mise en forme change.

## Options

- **Remplacer l'adaptateur** : effort nul pour toi, une validation ; risque
  faible, la commande installe exactement les mêmes paquets et la CI continue
  de passer ; entièrement réversible, l'ancien texte reste dans l'historique.
- **Laisser en l'état** : effort nul ; chaque session neuve démarre sans Qt6 et
  ne peut ni compiler ni tester tant que quelqu'un ne relance pas la commande à
  la main — or celle que le message d'erreur propose est justement celle qui
  échoue ; réversible à tout moment.

## Conséquences

Si tu valides, je relance l'installeur avec le fichier corrigé, je vérifie que
la compilation et les tests passent, et je pousse. La prochaine session
démarrera avec ses outils.

Si tu refuses, l'adaptateur reste tel quel. La CI continue de passer ; il
faudra, au début de chaque session, lancer l'installation des paquets à la
main.

Sans réponse, rien ne change : la demande attend, et la gêne reste celle d'un
refus.

## Recommandation

**Valider.**

Vérifié : la commande corrigée est la seule différence avec l'adaptateur posé ;
le texte que le hook en tire a été comparé avant et après, et seule la
continuation disparaît. La CI du socle est passée au vert sur le commit
d'installation, avec la version actuelle.

Supposé : que le hook de démarrage réussira ensuite. Je ne peux pas le lancer
dans cette session, déjà démarrée ; cela se constatera à la prochaine.

## Réponses possibles

- `valider` — remplacer l'adaptateur, comme recommandé.
- `refuser` — le laisser en l'état.
- `contexte-insuffisant` — il manque quelque chose pour décider.
