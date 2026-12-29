# Le socle : référence

Le détail de chaque règle, de chaque réglage et de chaque cas rare, rangé
par thème. Ce document se consulte ; il ne se lit pas d'un bout à l'autre.
L'usage courant est dans [le guide](HELP.md), les principes et leurs limites
dans [le fonctionnement](HOW-IT-WORKS.md).

« Vous » désigne l'humain du projet. Une commande s'écrit
`python3 .socle/socle <commande>`, à la racine du projet ; `--help` les liste
toutes, et `<commande> --help` donne les options de chacune.

1. [Installer et initialiser](#1-installer-et-initialiser)
2. [La mémoire](#2-la-mémoire)
3. [Les décisions de l'humain](#3-les-décisions-de-lhumain)
4. [Le travail de l'agent](#4-le-travail-de-lagent)
5. [Les sessions](#5-les-sessions)
6. [Les contrôles et les hooks](#6-les-contrôles-et-les-hooks)
7. [La CI, les durées et les seuils](#7-la-ci-les-durées-et-les-seuils)
8. [Entretenir le socle](#8-entretenir-le-socle)
9. [Un projet privé](#9-un-projet-privé)
10. [Pourquoi ces règles](#10-pourquoi-ces-règles)

## 1. Installer et initialiser

### La commande d'installation

```sh
git clone --depth 1 https://github.com/theodubus/socle /tmp/socle
cd <projet>
PYTHONPATH=/tmp/socle python3 -m socle install --target . --owner @<propriétaire>
```

| Option | Effet |
| --- | --- |
| `--owner @<propriétaire>` | le propriétaire des fichiers protégés, inscrit dans `.github/CODEOWNERS` |
| `--human <nom>` | le nom de l'humain, qui signe les réponses que l'agent relaie ; par défaut son nom git, sauf en session cloud, où l'identité git est celle de l'agent |
| `--adoption` | équipe un projet existant (plus bas, « Un projet adopté ») |
| `--adapter <nom ou fichier.toml>` | impose le langage au lieu de le déduire : un adaptateur maintenu, ou le fichier d'un adaptateur propre au projet, jugé par le contrat des adaptateurs avant d'être posé ; répétée, un par langage, le premier étant le principal |
| `--mutation-caps <fichier>` | reprend des plafonds de mutation déjà mesurés (une table `[mutation.caps]` en TOML) au lieu de poser ces modules « à mesurer » |
| `--language en` | mémoire et messages en anglais |
| `--public-copy`, `--public-copy-paths` | fait tourner la CI dans une copie publique du code (section 9) |

L'installeur termine par les étapes suivantes, chacune avec sa commande. Il
rend 0 quand l'installation a réussi, même si un geste de l'humain l'attend
(l'approbation de ses fichiers protégés), 1 quand un autre contrôle échoue,
et 2 quand il refuse d'installer. Son audit lance les contrôles, pas la
compilation ni les tests de l'adaptateur : `python3 .socle/socle verify
--fast` les lance, avant le premier commit.

### En session cloud

L'agent installe le socle depuis son dépôt public, qui se clone sans être
ajouté à la session. Les hooks de l'agent se chargent dans la session qui
installe, dès l'appel d'outil qui suit l'écriture de ses réglages : ensuite,
un fichier protégé (l'adaptateur, la CI, la politique) ne se corrige plus à
la main. Ce qui ne va pas se corrige en relançant l'installeur avec les
bonnes options. Un essai se défait en le commitant sur sa branche, puis en
revenant à la branche de départ par `git switch`, jamais fichier par
fichier, ce que le hook refuse : non commités, ses fichiers suivraient, et
l'installeur relancé y verrait une mise à jour.

Une fois la pull request de l'installation fusionnée, le travail continue
dans une session neuve, qui part de la branche par défaut et reçoit l'état
dès son démarrage. Une session qui ajoute un second dépôt ne se reprend
pas : à deux dépôts, elle redémarre hors de la racine du projet, sans les
hooks de l'agent.

Le conteneur repart de zéro à chaque session. Le hook de démarrage y
installe les outils de l'adaptateur, par les commandes que la CI lance pour
eux, et complète l'historique d'un clone superficiel, dont les commits que
la mémoire cite manqueraient ; seule la session qui installe le socle les
installe elle-même.

### Les langages du projet

**Plusieurs langages.** Un projet écrit en plusieurs langages a un
adaptateur par langage : l'installeur en pose un par langage qu'il
reconnaît, ou ceux qu'on lui nomme (`--adapter python-pytest --adapter
kotlin`), et chaque fichier est jugé par celui de son langage (la
[spécification des adaptateurs](adapters/README.md)).

**Un langage dans un sous-dossier.** Un langage dont le manifeste n'est que
dans un sous-dossier ne reçoit pas d'adaptateur en automatique, ses commandes
se lançant à la racine. En automatique comme avec `--adapter`, tant qu'aucun
adaptateur ne le couvre et que son manifeste n'est pas sous un chemin tiers
déclaré, l'installeur le dit, avec ses deux issues : un adaptateur propre au
projet dont les commandes entrent dans le sous-dossier, ou le sous-dossier
déclaré tiers.

**Un langage à venir.** Un adaptateur peut se poser avant le premier fichier
de son langage : la CI ne prépare ses outils qu'une fois son fichier de
build là (le cache de Gradle attend un fichier Gradle), et ses capacités
attendent le premier fichier source, ce que `verify` dit en avertissement.

### Les hooks que le projet avait déjà

L'installeur signale un hook `SessionStart` propre au projet : le retirer de
`.claude/settings.json`, sans quoi chaque session reçoit deux états. Il
nomme de même un hook `Stop` du projet, qui tire à chaque fin de tour à côté
de celui du socle et peut le doubler. Une commande du projet placée dans le
même bloc qu'un hook du socle est gardée et nommée : l'installeur ne retire
du bloc que celle du socle.

### La protection de la branche par défaut

Sans la CI « Socle — verify, contrôles, auto-test » exigée avant toute fusion,
une CI rouge n'empêche pas de fusionner. Hors du hook de l'agent, seul GitHub
refuse un push forcé sur la branche par défaut, ou sa suppression ; l'état dit
s'ils sont refusés, et sinon demande de les faire refuser. La revue des
propriétaires du code ne s'y ajoute que si un autre humain relit : l'auteur
d'une pull request ne peut pas l'approuver, et l'agent ouvre les siennes en
votre nom. GitHub n'offre ces règles à un dépôt privé qu'à partir d'un compte
payant ([sa
documentation](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)) :
sans elles, le hook de l'agent refuse encore le push forcé, et une CI rouge ne
se voit que dans la pull request.

### Un projet adopté, un journal repris, un sous-dossier d'autres agents

**Un projet adopté** (installé avec `--adoption`). Les contrôles qui
échouaient sur l'existant sont nommés dans `[adoption] warn_only`, et les
constats présents à l'installation dans `[adoption.tolerated]`, par
contrôle, sous une clé qui ne dépend ni du numéro de ligne ni de la
langue : le fichier et ce que le constat cite (`"LISEZMOI.md — absent.md"`
pour un lien mort). Ceux-là restent en avertissement ; tout constat nouveau
de ces contrôles échoue. L'état dit, par contrôle, combien de constats
l'adoption tolère encore ; à zéro, le contrôle peut sortir de `warn_only`.

- Un constat que la CI ne voit plus se signale : le retirer de la liste est
  libre, en ajouter un exige une demande validée qui le cite.
- Renommer un fichier qui en porte se règle dans la même pull request : le
  contrôle échoue et dit de renommer la clé, ce que le cliquet laisse faire.
  Seul un renommage que git reconnaît se suit : commiter le renommage seul,
  avant de modifier le fichier ; à défaut, corriger le constat, ou le tolérer
  par une demande validée.
- Un projet adopté avant cette règle reçoit sa liste à la mise à jour, faite
  des constats de la branche par défaut (ceux nés sur la branche ne sont pas
  tolérés, l'installeur les nomme) ; tant qu'elle manque, l'état dit le
  contrôle désarmé en entier.
- Quand l'adoption ne trouve aucun contrôle en échec, ou que `warn_only` est
  vide à la mise à jour, l'installeur le dit d'une ligne : rien à inscrire.

**Un journal d'avant le socle.** Un projet qui tenait déjà un journal dont
les entrées ont la forme de celles du socle (`J-`, une date et une lettre)
le migre dans `memory/journal/`, chaque entrée dans le fichier de son mois,
au format du socle ; dès l'installation, une entrée nouvelle ne s'écrit
qu'au journal du socle. Une entrée importée garde son identifiant, sauf un
jour où le journal du socle a déjà les siennes (celui de l'installation, qui
l'ouvre) : les entrées importées de ce jour y prennent, dans leur ordre, les
lettres qui suivent la dernière du journal du socle, et leurs citations se
récrivent dans le même commit, sauf dans le journal, les décisions et les
demandes, qui ne se récrivent pas : l'entrée du journal qui consigne la
migration y donne la correspondance des lettres de ce jour. L'ancien journal
se retire dans ce commit, ou n'y garde qu'un renvoi vers `memory/journal/` :
ses titres d'un jour renuméroté désigneraient sinon d'autres entrées. En
attendant la migration, le contrôle des références refuse l'identifiant
d'une entrée ancienne, sauf un jour qui se heurte, où il désigne en silence
l'entrée du socle de même lettre : les citations que le projet a déjà sont
tolérées à l'adoption, et celles que la migration résout se retirent ensuite
de la liste ; une citation nouvelle, quel que soit son jour, la nomme sans
la forme d'un identifiant, par son fichier, sa date et sa lettre (« l'entrée
B du 3 mars 2026 de l'ancien journal »).

**Un sous-dossier travaillé par d'autres agents.** Quand d'autres sessions
d'agents, qui n'ont ni les hooks ni les règles du socle, travaillent un
sous-dossier sur leurs propres branches (une interface, par exemple), le
déclarer tiers dans les garde-fous (`[thirdparty] paths = ["ui/**"]`), puis
l'approuver, puisque c'est un assouplissement (`python3 .socle/socle approve
--keys thirdparty.paths --text "<raison>"`). Un commit qui ne touche que des
chemins tiers n'est alors pas un commit du projet : il est dispensé de la
trace des hooks, une dispense de test qu'il porte n'est ni jugée ni lue (elle
ne dispense aucune fonction du projet), un correctif n'y est qu'averti, et sa
pull request passe la CI du socle. Rien n'est à régler côté GitHub, ni au hook
avant push, que ces sessions n'ont pas : la CI du socle, exigée ou non avant
fusion, les juge ainsi. Deux limites :

- un commit qui touche aussi un fichier du projet (la mémoire, la
  documentation, un fichier à la racine) est jugé en entier, et refusé sans
  la trace des hooks : ces sessions restent dans leur sous-dossier ;
- les capacités de l'adaptateur (compilation, tests) tournent comme il les
  déclare : si elles couvrent le sous-dossier, il doit compiler et ses tests
  passer, ou vous l'excluez des sources de l'adaptateur, fichier protégé.

## 2. La mémoire

Le format de chaque couche, champ par champ, est dans
[sa spécification](FORMAT.md). Cette section dit comment elle sert.

### Ce que l'agent reçoit au démarrage

L'état du projet, le chantier actif, les consignes en vigueur par leur ligne
de résumé, les titres des faits et les dix dernières décisions. Ce démarrage
tient sous `[startup] max_bytes` des garde-fous, borne posée sous ce que
Claude Code remet entier à l'agent, dont chaque partie a sa part : une
partie qui dépasse la sienne perd des lignes entières (l'état, d'abord ce
qui se relit ailleurs, jamais ce qui demande d'agir avant ; les autres,
depuis leur fin), et la dernière ligne dit laquelle, de combien, et comment
lire le reste. Le budget du chantier actif tient dans sa part : à sa taille
permise, il n'est jamais coupé. Le reste de la mémoire se lit à la demande,
par `socle show <ID>`.

### Les consignes

**Une consigne durable.** Une règle, une préférence ou une interdiction qui
vaut au-delà du tour, l'agent l'écrit aussitôt dans les consignes
(`memory/directives.md`, par `socle new directive`) : une ligne de résumé,
que chaque session reçoit au démarrage, votre texte exact, qui ne change
jamais, et sa source au journal. Avant de s'appuyer sur une consigne, il en
relit le texte exact (`socle show C-NNNN`), et toute citation d'une consigne
dans la mémoire le prouve par son empreinte. Pour en lever une, dites-le :
l'agent consigne votre parole en séance, puis note la consigne « levée »,
avec la décision qui la lève (`levée-par`) ; seule votre parole la lève, et
`socle archive` la range ensuite dans le journal. Une consigne que vous
changez en devient une nouvelle, et votre parole lève l'ancienne.

**Ce qui n'est pas une consigne.** Une décision sur le projet s'écrit en
décision, une attente en besoin `bloqué` : rangée en consigne, elle pèserait
sur chaque démarrage, et ne se lèverait que par une parole de plus. De même
ce que vous dites « pour cette session » : l'agent le tient jusqu'à sa fin,
au chantier actif, puis le retire ; seul le journal le garde.

### Le backlog

Quatre formes d'entrée, chacune son préfixe, une par fichier :

| Forme | Ce que c'est | Ce qui la rend faite |
| --- | --- | --- |
| **besoin** (`B-`) | un défaut à corriger ou une fonctionnalité à ajouter | « Satisfait quand », un résultat |
| **tâche** (`T-`) | un livrable qui sert un besoin | « Fait quand », ce qui se vérifie |
| **lot** (`L-`) | les tâches qui touchent les mêmes fichiers, menées et relues ensemble | ses tâches closes |
| **jalon** (`JA-`) | les besoins qui servent un même but | ses besoins clos |

Une tâche se juge sur ses cases (« Fait quand », qu'un test vérifie ; une
case qui livre une demande posée, un relevé écrit ou une entrée de la
mémoire récrite se vérifie par ce qu'elle produit, que la case nomme : la
demande et votre réponse, le fichier du relevé, ce qu'en montre `socle
show`). Chaque entrée dit ce qu'elle attend (`après` : une autre entrée, ou
une demande jusqu'à sa réponse). Ses cases toutes cochées, l'agent la clôt
d'un geste, `socle close`, qui pose son statut, sa référence (par défaut, le
commit qui la clôt) et son rangement.

**Le rangement d'un besoin.** Un besoin naît dans un jalon (`socle new need
"…" --milestone JA-NNNN`) ou dans la réserve, hors des jalons, avec sa
raison (`--reserve "<raison>"`). L'agent trie à la clôture d'un lot ceux que
l'état dit à placer, sans raison ou sans tri depuis quinze lots clos, et
retrie toute la réserve avant de clore un jalon : chaque besoin rejoint un
jalon à venir, reste avec sa raison, ou est proposé à l'abandon dans une
demande.

**La priorité.** Un besoin ou une tâche peut porter `priorité : haute` ou
`priorité : basse` ; la normale ne s'écrit pas, et une tâche prend celle de
son besoin. Le dire à l'agent suffit, et il ne change pas une priorité que
vous avez donnée. Les tâches prêtes se rangent par priorité, et celles de
priorité basse restent à part : l'agent ne les prend que si elles sont
commodes, et le dit en annonçant le lot. Un jalon porte un rang, `rang : 1`,
que vous posez : entre deux jalons qu'aucun `après` n'ordonne, le plus petit
passe d'abord, sans bloquer l'autre. Deux jalons rangés par leur seul numéro,
la feuille de route le dit, et l'agent vous en demande l'ordre.

### La feuille de route

`socle roadmap` a une seule forme, en quatre parties.

- **Maintenant** : chaque lot en cours, marqué ▶, puis chaque besoin qu'il
  mène, avec ses premières tâches ouvertes ; sans lot en cours, la première
  tâche prête, sous son besoin, avec le nombre des autres.
- **Ensuite** : les jalons ouverts, dans leur ordre d'exécution, chacun avec
  ses besoins clos sur leur total. Seul le premier est déplié en ses
  besoins : les clos comptés sur une ligne ✓, puis ▶ servi par un lot en
  cours, · autre (`--all` les déplie tous).
- **Pour toi** : les gestes à faire et les demandes en attente ; une ligne
  « Pour toi, plus tard » dit les gestes que vous ne pouvez pas encore
  faire, et après quoi ils viendront.
- **En réserve** : les besoins d'aucun jalon, comptés, et combien sont à
  placer.

Une ligne « Attention : » dit une entrée bloquée, ou deux lots dont l'ordre
n'est pas déduit. Un titre se lit jusqu'à son premier deux-points. Dans le
terminal, chaque titre est suivi de son identifiant, et une ligne passe à la
suivante sous sa colonne, à la largeur d'un téléphone ; aucune demande n'est
désignée par le sien. Avec `--format markdown`, chaque entrée tient sur sa
ligne, sans coupure, les besoins d'un jalon sous le crochet de son compte,
dans un bloc de code marqué `diff`, qu'un téléphone fait défiler, quand il
recoupe un bloc marqué `text` à sa largeur : c'est ainsi que la conversation
et le résumé de chaque exécution de la CI la donnent.

L'agent la donne telle quelle : la fin de tour refuse un message qui en
recopie les étapes sous une autre forme, sans sa ligne de titre (un compte
`[1/4]` à côté d'un identifiant, ou trois étapes nommées sur des lignes
numérotées ; nommées en prose, pour en discuter l'ordre, elles passent), et,
après la clôture d'un lot par `socle close`, une fois, celui qui ne la donne
pas.

### Les spécifications et les cas d'essai

Le projet déclare où vivent ses spécifications (`[specs] paths` des
garde-fous) : l'état signale celle qu'aucune demande ne vous a soumise. Il
déclare aussi ses fichiers de cas (`[tests] case_paths`), des données où ses
tests lisent leurs résultats attendus : y ajouter un cas est libre, mais
changer ou retirer un cas existant exige votre validation, comme une valeur
attendue écrite dans un test.

## 3. Les décisions de l'humain

### La politique d'autonomie

`.socle/policy.toml`, que l'humain seul modifie :

1. Assouplir un garde-fou exige une demande validée ; le durcir est libre.
2. Supprimer un test ou changer une valeur attendue, dans un test ou un
   fichier de cas, exige une demande validée.
3. L'agent prend les décisions réversibles et mesurables ; il demande celles
   qui sont coûteuses à défaire.
4. Une action irréversible ou externe est toujours demandée, hors la fusion
   de sa pull request quand la politique la permet (section 4).
5. La mémoire est en ajout seul.
6. Un défaut voisin du travail en cours va au backlog.
7. Après trois échecs de suite, l'agent s'arrête et écrit une demande
   (`max_attempts`).
8. L'agent ne devine jamais une validation : il attend la réponse.

Ses autres réglages : `[irreversible] bash` ajoute des commandes à refuser,
`tools` remplace la liste des outils externes refusés, `prune_branches =
false` retire à l'agent la suppression de ses branches ; `[human]
keep_branches` nomme les branches à ne jamais proposer à la suppression ;
`[handoff] week_ceiling` règle le plafond de la semaine (section 5).

### Les demandes

**Une demande** se lit seule : son contexte commence par le projet, le
chantier en cours et la question. Une demande longue, au-delà de la moitié
de son budget, l'agent qui a des sous-agents la fait relire à froid, par
l'un d'eux qui n'a que son texte, avant de vous la poser, et son récap en
donne le bilan.

- Les réponses de base sont les mêmes partout : `valider` (la
  recommandation), `refuser`, `contexte-insuffisant` ; une demande de choix
  y ajoute ses options.
- `valider` est la seule réponse qui autorise un geste réservé à l'humain.
- `contexte-insuffisant` renvoie la demande à l'agent, qui la réécrit.
- Depuis un terminal :
  `python3 .socle/socle answer D-NNNN <réponse> --text "<texte>"`.

**Un changement qui précède la réponse.** Un test que la demande nomme,
supprimé ou dont la valeur attendue change, un fichier protégé qu'elle cite,
ou un garde-fou assoupli dont elle cite la clé, peut être écrit avant votre
réponse. Si la branche par défaut exige la CI du socle, il se commite et se
pousse sous la demande poussée telle quelle, la CI le refusant jusqu'à votre
réponse, et vous le lisez dans la pull request ; sinon, il l'attend dans
l'arbre de l'agent.

**Une décision en séance.** Une question courte se répond dans la
conversation, et l'agent la consigne aussitôt, mot pour mot, comme une
demande. Ce qui demande du contexte, approuver un document compris, arrive en
demande, avec son lien. Ce que vous décidez de vous-même, sans qu'il l'ait
demandé (« supprime ce test »), il le consigne de même, votre texte exact,
sans question ni réponse à choisir (`socle decision --unprompted`) : la
décision vaut validée pour ce qu'elle nomme.

**La question d'intention.** Quand la conception d'un besoin n'est pas
tranchée, l'agent vous pose d'abord, dans la conversation, en quelques lignes,
le besoin tel qu'il le comprend, le choix qui reste et sa recommandation. Il
consigne votre réponse, puis écrit la spécification et le code dans le même
lot, la spécification d'abord ; ce qui reste coûteux à défaire vous arrive
ensuite en demande, courte.

**Des questions de cadrage.** Quand votre intention manque sur plusieurs
points, l'agent pose des questions ouvertes, chacune avec son hypothèse,
dans une demande. La réponse est libre, en un ou plusieurs messages
(`reponses`), ou `valider` ses hypothèses ; l'agent la consigne telle
quelle, puis écrit la spécification qui en découle.

### Les fichiers protégés

La politique, les seuils, l'adaptateur, les hooks, la CI et la copie du
moteur sont protégés : un commit qui les change sans validation est refusé.
Votre propre changement s'approuve par `python3 .socle/socle approve --text
"<raison>"`, puis se commite ; cette commande vous est réservée.

**Par une demande.** En session cloud, sans terminal, l'agent pose une
demande qui cite chaque fichier protégé changé avec son empreinte (`socle
new request "<décision>" --protected` les y écrit), et vous la validez dans
la conversation ; chaque fichier y tient sur une ligne, que le budget de la
demande ne compte pas. Un fichier protégé que vous avez commité sur une
branche à vous, depuis l'éditeur web de GitHub par exemple, se demande avant
la fusion de cette branche, à son empreinte là-bas : `--protected --from
origin/<branche>`.

**Ce que l'agent peut remettre.** Il n'écrit jamais dans un fichier protégé,
sauf pour le remettre à son état du dernier commit quand il l'a changé par
erreur, hors des réglages de Claude Code, que vous gardez pour vous : `git
restore --source=HEAD --staged --worktree -- <chemin>` ou `git checkout HEAD
-- <chemin>`, chaque chemin écrit en toutes lettres, ou `rm <chemin>` pour un
fichier apparu sous un chemin protégé que git ne suit pas. Le reste lui est
refusé : un autre commit, avec ou sans `--`, un dossier entier, un motif ou
une variable du shell, des chemins lus dans un fichier, une variable ou un
préfixe devant `git`, une redirection vers un autre fichier protégé, et un
fichier que cite, lui ou son dossier, une demande validée dont ce qu'elle
approuve n'est pas commité, ou en attente et déjà poussée, sur n'importe
quelle branche. Jamais poussée, vous n'avez pas pu la lire, et l'agent peut
défaire ce qu'elle cite, comme une mise à jour qui ne part pas, sauf dans un
dépôt sans branche distante connue. Un dossier qui n'est qu'un mot d'un texte
recopié entre accents graves, une valeur attendue ou une sortie, n'y est pas
cité. Le risque accepté : effacer une modification de l'humain dans l'arbre de
travail qu'il n'a ni commitée ni soumise par une demande.

**Corriger une demande** dont les fichiers sont déjà commités sans être
poussés : l'agent défait ce commit (`git reset --soft HEAD~1`, puis `git
restore --staged .`, qui ne touche que l'index), corrige et pousse la
demande, puis recommite les fichiers.

## 4. Le travail de l'agent

### Mener un lot

**Le découpage.** Depuis le cadrage, l'agent écrit une spécification et une
architecture courtes dans la documentation du projet : chaque choix en
décision, chaque question ouverte en demande. Un lot ouvert qui attend encore
plus de tâches qu'une session n'en mène, `[batches] max_tasks` des
garde-fous (9 par défaut), l'état et le rappel de fin de tour le disent,
sans rien refuser : le couper en lots, ou en faire un jalon, ses lots
dessous. Baisser le seuil est libre ; le relever exige une demande validée.

**La relecture.** Avant de livrer un lot qui pose ou change un garde-fou (un
contrôle, un refus, un hook), un format que d'autres parties du projet lisent,
ou plus de 150 lignes de code et de tests, l'agent le fait relire par un
relecteur sans contexte, qui reçoit le dossier complet (`python3 .socle/socle
review`) et cherche à le prendre en défaut contre le critère « Fait quand »
des tâches du lot et, pour un garde-fou, son modèle de menace, écrit avant le
code : ce que le garde-fou arrête, ce qu'il laisse passer. Un autre lot qui
change du code ou un test, l'agent le relit lui-même, son diff et les fichiers
touchés, contre les critères de ses tâches (`python3 .socle/socle review
--short`, qui refuse un lot qui touche un garde-fou), et son récap le dit. Une
spécification, de la documentation ou de la mémoire seules n'ont pas de
revue : c'est vous qui en jugez l'intention.

**Ses constats.** L'agent corrige dans le lot les constats bloquants (un
critère contredit, une régression, une perte de données, un contournement dans
le modèle de menace). Il envoie au backlog ceux qui sont importants et ont été
vus en usage réel, ou dont l'effet serait irréversible, en tâche si leur
correction est claire, en besoin sinon, et écarte tous les autres, dont un cas
imaginé et jamais vu, une légère gêne ou un constat infondé ; un écarté
revient s'il se voit. Son récap dit combien, et pourquoi chacun est écarté.
Les passes de revue et leurs bloquants restent dans l'entrée du lot : une
session neuve qui le reprend y lit où en est sa revue.

**La revue de cap.** Le suivi du backlog dit si les tâches avancent, pas si
elles servent le but du projet. Tous les cinq lots clos (`[direction_review]
every_batches` des garde-fous), l'état dit la revue de cap due ; elle se tient
aussi à la clôture d'un jalon, ou quand vous la demandez. Un relecteur sans
contexte reçoit son dossier (`python3 .socle/socle direction`) : la fenêtre
depuis la dernière revue, ce qui a changé depuis dans le backlog (les entrées
ouvertes et closes, les besoins rouverts, les lots repoussés, la réserve), les
fichiers où le projet écrit son but, ses entrées propres, et les commandes du
reste. Les entrées propres sont des mesures du domaine du projet, la force
d'un moteur de jeu ou la précision d'un modèle, que son adaptateur déclare,
chacune une commande qui lit des mesures déjà faites ou un fichier à lire (la
[spécification des adaptateurs](adapters/README.md), « Les entrées de la revue
de cap ») : seul l'humain les écrit, comme tout l'adaptateur.

Il juge si l'effort va vers ce but, et le fond : les boucles d'un lot à
l'autre, les angles morts, les améliorations que personne ne propose. Il rend
au plus trois suggestions, preuves à l'appui, que l'agent vérifie puis vous
donne : vous retenez ou écartez chacune, et rien n'entre au backlog sans votre
accord. L'entrée du journal de la revue porte le champ `revue-de-cap`, d'où
l'état compte les lots de la suivante, ceux qui étaient ouverts pendant la
revue compris, une fois clos. Baisser le rythme est libre ; le relever exige
une demande validée.

### Livrer et fusionner

**Livrer.** Par défaut, l'agent fait tout sur une branche de développement
et garde une seule pull request ouverte, à laquelle chaque lot fini
s'ajoute. Une pull request par tâche se choisit aux questions de départ, ou
plus tard en le disant à l'agent, qui l'écrit en fait de la mémoire.

**La fusion par l'agent.** Par défaut, c'est vous qui fusionnez la pull
request de l'agent : le hook lui refuse la fusion, comme les autres actions
externes. Pour qu'il fusionne lui-même la sienne, décommentez la ligne
`tools` que la section `[irreversible]` de la politique
(`.socle/policy.toml`) porte en commentaire : la liste des outils externes
que le moteur refuse, moins la fusion. Une politique posée avant cette
option ne l'a pas ; le diff de la politique, montré à la mise à jour qui
l'apporte, la donne. Seul l'humain écrit la politique, et approuve ce
changement comme tout changement protégé. Il ne fusionne alors qu'à quatre
conditions : sa propre pull request seulement, jamais celle d'une autre
session ; la CI verte sur son commit de tête, qu'il donne ; la revue du
dernier lot faite et ses constats traités ; aucune demande en attente sur
son contenu. Après la fusion, il vérifie les workflows qu'elle lance sur la
branche par défaut (un déploiement, une publication…), et son récap dit
s'ils ont réussi. La ligne fige la liste : un outil que le moteur ajoutera à
la sienne n'est pas refusé au projet tant que vous ne l'avez pas recopié, ce
que dira la note de version qui l'ajoute. Retirer la ligne vous rend la
fusion.

**Les commandes de fusion.** L'agent fusionne par l'outil GitHub de sa
session, ou, mieux, par `gh api -X PUT
repos/<propriétaire>/<dépôt>/pulls/<n>/merge -f sha=<sa tête>` : le dépôt de
l'origine, en toutes lettres, et le commit de tête de sa pull request, qu'il
a poussé, même s'il a commité le travail suivant depuis ; GitHub ne fusionne
alors que la pull request dont c'est la tête. En session cloud, il arme
aussi la fusion automatique de GitHub, quand cette tête est encore son
dernier commit, par `gh api -X PUT
repos/<propriétaire>/<dépôt>/pulls/<n>/ccr/auto_merge`, et la désarme par
`-X DELETE`. Sous toute politique, il corrige le titre et la description
d'une pull request du dépôt : `gh api -X PATCH
repos/<propriétaire>/<dépôt>/pulls/<n>`, avec les seuls champs `title` et
`body`. `gh pr merge`, et tout autre `PUT`, `PATCH` ou `DELETE` par `gh
api`, restent refusés.

**La fusion en mode automatique.** Sous cette politique, l'installeur autorise
la seule commande de fusion, pour ce dépôt, dans les réglages de Claude Code,
dont le mode automatique vous la redemanderait parfois ; la politique changée
après l'installation, la mise à jour suivante l'ajoute ou la retire. Une
session cloud ne lit pas ces réglages : en mode automatique, le hook autorise
donc lui-même la fusion, à la place du juge de Claude Code, quand cette
commande est seule dans son appel, sous cette forme exacte, au plus avec `-f
merge_method=<méthode>` avant ou après `-f sha`, et que GitHub dit finis et
réussis tous les contrôles du commit ; un travail sauté par sa condition ne
retient rien, si un autre a réussi. Au moindre doute, un contrôle en cours,
neutre ou illisible, il laisse Claude Code juger comme sans lui, et dit à
l'agent ce qui l'a retenu. Ni la revue ni les demandes en attente ne se
vérifient là : l'agent en répond.

### Les branches

**Le ménage.** L'agent supprime lui-même ses branches que la branche par
défaut ou sa branche de travail poussée contiennent déjà (`socle
prune-branches`), après avoir vérifié sur l'origine, au moment même, qu'elles
n'ont pas bougé et qu'aucune pull request pas encore fusionnée n'en part ;
`prune_branches = false`, section `[irreversible]` de la politique, le lui
retire. L'état vous signale les autres : les vôtres que ces branches
contiennent déjà, celles que l'origine a refusé à l'agent de supprimer, et
celles qui ne bougent plus depuis une semaine sans avoir été fusionnées, à
livrer ou à supprimer. Si une telle branche garde seule un commit que la
mémoire cite, l'état donne d'abord la commande qui l'étiquette : sans elle, la
CI ne le retrouverait plus. Il ne propose qu'une branche que l'origine a
encore, et ne dit une branche gardée par la branche de travail que si
l'origine a encore celle-ci ; quand l'origine ne répond pas, il dit que sa
liste vient du dernier fetch, et que `git fetch --prune origin` la rafraîchit.
Une branche à garder se dit à l'agent : il la nomme dans l'entrée du backlog
qui dit pourquoi, et l'état ne vous la redonne plus tant que cette entrée est
ouverte.

**Les prototypes.** Un prototype qu'on ne compte pas fusionner se fait sur une
branche jetable, nommée `proto/…` (ou d'un autre préfixe déclaré dans
`[branches] disposable` des garde-fous). La CI du socle ne la juge pas aux
envois, et les références mortes d'un fichier qu'elle ajoute n'y sont qu'un
avertissement ; les autres contrôles avant commit et ceux de la session
restent. Jetée, elle ne laisse rien dans la branche par défaut ; poussée, sa
suppression sur GitHub vous revient, et l'état la liste parmi les branches à
examiner après une semaine sans activité. Fusionnée, elle passe par une pull
request, dont la CI la juge en entier.

### Le récap

Une intervention de l'agent qui a agi se termine par deux lignes, « Pour
toi : » et « Ensuite : », que la fin de tour exige. Elles s'écrivent en
texte : une ligne dans un bloc de code ne compte pas, et une sortie que
l'agent y colle, comme la feuille de route et sa propre ligne « Pour toi : »,
ne tient pas lieu de récap.

### Les worktrees et les sous-agents

Un agent qui travaille dans un worktree du dépôt (un sous-agent, par
exemple) y cite les entrées qu'il vient d'y créer : le hook avant outil lit
une référence dans le worktree du fichier écrit ou du dossier courant, ou
dans la copie principale où la session a démarré. Ses refus valent pour les
deux arbres : refusée dans l'un, une action est refusée. Les hooks de fin de
tour et de démarrage jugent la copie principale.

### Les skills

Une procédure du projet qui se refait, l'agent l'écrit en skill dans
`.claude/skills/<nom>/SKILL.md`, avec une entrée au journal. Un skill se
nomme comme son dossier, dit dans sa description quand s'en servir, et tient
sous son budget ; une commande qu'il donne à lancer est jugée comme le hook
la jugerait. Le préfixe `socle-` reste aux sept skills du socle, posés par
l'installeur et protégés :

| Skill | Ce qu'il mène |
| --- | --- |
| `socle-batch` | un lot, de son annonce à sa livraison |
| `socle-review` | la relecture d'un lot |
| `socle-direction-review` | la revue de cap |
| `socle-request` | les demandes, et ce que vous dites en séance |
| `socle-handoff` | la passation à une session neuve |
| `socle-resume` | la reprise après une limite d'usage, en session cloud |
| `socle-update` | la mise à jour du socle |

## 5. Les sessions

### L'enchaînement

**L'enchaînement des sessions.** La session est l'unité de budget : à la fin
d'un lot, l'agent enchaîne le suivant si son coût estimé tient dans ce qui
reste de la fenêtre de cinq heures et de la semaine, et si changer de
session ne paie pas encore : une session neuve relit moins de contexte à
chaque appel, mais sa reprise et la passation coûtent environ 5 millions de
jetons relus. L'agent compare, sur la taille estimée du lot suivant, ce que
le contexte de sa conversation, lu dans la transcription de la session, lui
ferait relire de plus (le skill `socle-batch`, « La consommation ») ; deux
lots au plus sans message de votre part. Sinon, comme près d'une limite
d'usage ou avant une longue attente, il range, puis passe la main à une
session neuve, selon l'un de deux modes.

- Par défaut, en session cloud de Claude Code, la **session programmée** :
  l'agent crée lui-même la session suivante, qui paraît aussitôt dans votre
  liste de sessions avec son titre et son heure de départ, et programme son
  prompt.
- Le **prompt à copier** : vous ouvrez une session neuve quand vous voulez,
  d'un compte comme d'un autre, et y demandez la reprise : « reprends »,
  « continue », ou tout autre message qui le dise. C'est le mode de qui a
  plusieurs comptes ou veut garder la main, et le seul hors d'une session
  cloud.

**Changer de mode.** Pour changer de mode, dites-le à l'agent (« passe au
prompt à copier », « reprends la session programmée ») : il l'écrit dans les
consignes, et passer au prompt à copier annule ce qui est programmé, en vous
donnant le lien de chaque session annulée. Pour demander l'autre mode une
seule fois, dites « manuel » ou « auto », et votre mode ne change pas :
« manuel » annule la session programmée, dont la passation se reprend telle
quelle, depuis un autre compte par exemple ; « auto » fait enchaîner les
sessions jusqu'à votre prochain message, deux lots au plus.

**L'heure de départ.** La session suivante ne part pas si le coût de son lot
ne tient pas dans ce qui reste de la fenêtre de cinq heures, ni sur une
semaine à 75 % : elle attend alors la remise à zéro. Ce plafond de la semaine
se règle dans la politique (`[handoff] week_ceiling`) ; à 100, la semaine ne
borne pas, si vous changez vous-même de compte quand le quota manque. La
commande qui écrit la passation calcule cette heure, sur l'utilisation des
deux fenêtres que l'agent lit dans Claude Code et le coût mesuré des derniers
lots, que l'agent inscrit au départ et à la clôture d'un lot (`socle start`,
`socle close`) et note au journal ; la passation dit sur quels chiffres elle
part. Une heure que vous demandez (« après la remise à zéro ») s'écrit telle
quelle à la place de la sienne.

**Quand la chaîne s'arrête.** Le récap vous dit de demander la reprise quand
rien n'avance sans vous (une décision vous revient, par exemple), après deux
lots menés sans message de votre part, ou si Claude Code refuse de créer la
session. Une session qui finit son tour en attendant votre réponse prépare
d'abord sa passation : vous répondez dans la session même, ou dans une
session neuve, en y écrivant « reprends » puis votre réponse. Pour arrêter
vous-même une session programmée : écrire « arrête » dans la session qui l'a
programmée, ou supprimer sa tâche de la liste des tâches programmées de
votre compte et archiver la session.

### La passation et sa garde

L'agent écrit sa passation dans la mémoire (`python3 .socle/socle handoff
write`), la commite et la pousse, avant toute fusion : quand il fusionne
lui-même sa pull request, la passation en est le dernier commit, et rien ne se
pousse après, si bien qu'aucune branche de session ne vous reste à supprimer.
La session neuve la trouve et juge sa garde (`python3 .socle/socle handoff
check`) : elle ne travaille pas si quelqu'un a poussé sur sa branche depuis,
si une autre session a écrit la mémoire du projet depuis, ou si une autre l'a
déjà reprise, et le dit ; sans passation, elle le dit aussi. Une mise à jour
du socle, ou un autre travail, déjà fusionnée dans la branche par défaut sans
toucher au lot de la passation, ne l'arrête pas : elle la fusionne d'abord
dans sa branche. Acceptée, elle continue la pull request ouverte de sa
branche, qui devient la sienne : elle la fusionne si la politique le permet à
l'agent ; sinon, vous la fusionnez.

### La taille du contexte

Le calcul de l'enchaînement vaut aussi au début d'un tour qui reprend un lot
ouvert sur votre message, en déduisant ce qu'une session neuve relirait pour
finir le lot : les fichiers que le lot a déjà lus, elle les relirait aussi. La
fin de tour vous dit la taille du contexte dès qu'un tour de travail y coûte
plus que dans une session neuve, et le dit une fois à l'agent. Un lot mené
sans vous tient en un seul tour : au-delà du même seuil, le hook avant commit
le redit à l'agent à chaque commit, sans rien refuser. Le contexte se lit dans
la transcription : `get_session` le donne en retard.

### Le nom des sessions, et leur archivage

En session cloud, le nom de chaque session dit ce que vous avez à y faire :
`<statut> <JJ/MM HHhMM> · <dépôt> · <lot> · <sujet>`, l'heure de son départ
à la vôtre (`[sessions] timezone` des garde-fous, que l'agent règle). L'agent
le pose à la fin de chaque tour qui agit (`python3 .socle/socle
session-title`).

| Statut | Sens |
| --- | --- |
| ⏳ | programmée, pas encore partie |
| ▶️ | le travail continue sans vous |
| ✋ | rien ne repart sans vous : une décision, une action ou un blocage que le sujet nomme |
| ✅ | terminée, suivie de « → <heure> » quand une suite est programmée |

Une session réveillée par sa passation programmée archive les sessions
terminées qui l'ont précédée dans la chaîne : votre liste garde la session
finie juste avant une session programmée. Quand vous demandez vous-même la
reprise, la session neuve archive la chaîne qui a écrit la passation, celle
qui attendait votre geste comprise. Une session qui a passé la main s'archive
aussi quand la plateforme lui prête du travail non poussé, ou quand elle
attend encore une CI ou un rappel, que la suivante reprend ; un tour ou un
calcul qui y tourne encore la garde jusqu'à sa fin. Dans les deux cas, la
session archive ensuite les autres sessions finies du projet, même si une
question vous y attendait : la session qui reprend vous la redonne. Une
session que vous ouvrez sans passation à reprendre, en y collant un compte
rendu par exemple, archive elle aussi les sessions terminées du projet, à son
premier tour qui agit ; elle laisse celles où une réponse de votre part est
attendue. Pour les trouver, l'une et l'autre remontent la liste de votre
compte, tous projets mêlés, jusqu'à une session du projet déjà archivée et
créée depuis plus de deux jours, quatre pages de plus au plus. Une session
ouverte pour autre chose, pendant qu'une passation attend, archive celle qui
l'a écrite si elle en porte déjà le travail ; sinon elle la laisse à celle qui
la reprendra, et vous le dit avec son lien.

### La reprise après une limite d'usage

En session cloud, deux réveils, un par fenêtre d'usage, font reprendre
l'agent cinq minutes après la levée d'une limite qui l'a coupé. Ils restent
tant qu'il reste du travail à reprendre ; un réveil qui tire sans objet se
vérifie et se dit en une ligne, sans relancer l'agent. Vous les retrouvez
dans la liste des tâches programmées de votre compte. Leurs raisons sont
plus bas (section 10).

## 6. Les contrôles et les hooks

### Les contrôles

`python3 .socle/socle checks` les liste, `socle check --only <contrôle>` en
lance un. Chacun tourne à la fin du tour, au commit, au push et en CI, sauf
mention contraire. Ce que chacun arrête, et ce qu'il laisse passer, se lit
aussi, par sujet, dans [le fonctionnement](HOW-IT-WORKS.md).

**La mémoire**

| Contrôle | Ce qu'il exige |
| --- | --- |
| `memoire.format` | en-têtes, couches, identifiants et statuts lisibles par script |
| `memoire.references` | tout identifiant, commit, fichier, lien ou chemin cité existe |
| `memoire.preuves` | un fait mesuré pointe vers sa preuve, un fait réfuté garde sa trace, un fait validé cite votre réponse |
| `memoire.lectures` | une citation `ID@empreinte` désigne une version réellement lisible ; une décision, une demande ou une entrée du backlog nouvelles prouvent ce qu'elles ont lu |
| `memoire.ajout-seul` | le journal et les décisions ne se réécrivent pas ; un fait ne disparaît pas |
| `memoire.retard` | du code a changé : la mémoire aussi (fin du tour) |
| `memoire.backlog`, `memoire.formes`, `memoire.ordre` | chaque entrée du backlog a son origine, sa forme, son ordre, et ses cases cochées avant d'être close |
| `memoire.reserve` | un besoin de la réserve a sa raison, et la réserve est triée quand un jalon se clôt |
| `memoire.gabarit` | une entrée nouvelle ne garde rien de son squelette |
| `memoire.collisions` | un identifiant pris aussi par la branche par défaut se dit avant la fusion |
| `memoire.budgets` | chaque couche et le fichier d'instructions tiennent sous leur plafond |
| `memoire.peremption` | un chantier actif qui ne bouge plus est signalé, en avertissement |
| `demandes.contrat`, `demandes.reponses` | une demande se lit seule ; une réponse porte sur son texte exact |

**La documentation et les instructions**

| Contrôle | Ce qu'il exige |
| --- | --- |
| `docs.correspondance` | du code associé à une doc change : la doc aussi, ou une dispense motivée (fin du tour et CI) |
| `docs.valeurs` | une valeur citée et liée à sa source concorde avec elle |
| `docs.outillage` | tout dispositif du dépôt est nommé dans la documentation |
| `docs.copie` | un même contenu n'est pas dans deux fichiers |
| `instructions.source-unique` | un seul fichier d'instructions fait foi |
| `skills.contrat`, `skills.commandes` | un skill dit quand s'en servir, et ne fait lancer rien que le hook refuse |

**Les tests**

| Contrôle | Ce qu'il exige |
| --- | --- |
| `tests.creux` | ni test sans assertion, ni assertion tautologique, ni test désactivé sans raison |
| `tests.attendus` | aucun test supprimé ni valeur attendue changée sans votre validation |
| `tests.code-teste` | une fonction publique ajoutée ou modifiée est nommée par un test, ou dispensée (fin du tour et CI ; un avertissement au commit) |
| `tests.regression` | un correctif livre un test qui échoue sur le commit parent, vérifié en l'exécutant (CI, et une première fois avant l'envoi) |
| `mutation.couverture`, `mutation.vivante` | tout module a son plafond de mutants survivants ; le balayage tourne encore (CI) |
| `adaptateur.capacites`, `adaptateur.recouvrement` | aucune capacité n'est omise en silence ; aucun fichier n'a deux adaptateurs |

**Les garde-fous eux-mêmes**

| Contrôle | Ce qu'il exige |
| --- | --- |
| `cliquet.garde-fous` | aucun seuil relâché sans une demande validée qui cite sa clé |
| `protege.fichiers` | aucun fichier protégé changé sans une validation de son empreinte |
| `moteur.empreinte` | le moteur est celui que l'installeur a posé |
| `hooks.configuration`, `hooks.trace` | les hooks de l'agent sont déclarés, et ont tiré pour chacun de ses commits (la trace : en CI) |

**Les noms privés et la copie publique**

| Contrôle | Ce qu'il exige |
| --- | --- |
| `prive.fuites`, `prive.termes` | aucun nom de la liste privée dans ce qui peut devenir public ; en retirer un vous revient |
| `prive.mode-retire` | un projet qui garde une mémoire privée d'une version d'avant l'apprend, et quoi en faire |
| `copie.perimetre`, `copie.fuites` | ce qui part dans la copie publique est ce que la politique nomme, sans secret ni nom privé |

**Sortir de quatre refus.** Une valeur attendue change dans un test ou dans un
fichier de cas : la demande nomme le test, ou cite le fichier. Un correctif
sans test qui le prouve, pas encore poussé : le hook avant envoi le dit à
temps, et l'agent refait le commit. Rien n'est parti dans la copie publique
(`copie.perimetre`, `copie.fuites`, ou `copie.envoi`, que dit le travail de la
CI qui pousse la copie) : la politique n'est pas approuvée telle qu'elle est,
sa liste couvre ce qui reste privé ou oublie un test, un fichier porte un
secret ou un nom privé, ou la clé manque. Le projet garde une mémoire privée
d'une version d'avant, que le socle ne lit plus (`prive.mode-retire`) :
choisir avec l'agent entre la garder, en restant à la version 0.3.2, et s'en
passer.

### Le hook de l'agent

**Ce que juge le hook de l'agent.** Le hook de l'agent arrête les erreurs
d'un agent coopératif avant qu'elles agissent. Il juge les formes du shell
qu'un agent écrit dans son travail, pour tout effet ; pour ce que rien ne
rattrape ensuite (supprimer le projet ou un dossier qui le contient, une
action externe irréversible), il refuse aussi ce qu'il ne sait pas lire. Un
agent coopératif ne cherche pas à contourner ses garde-fous.

Le hook ne modélise pas tout bash : une écriture d'un fichier protégé sous
une forme qu'on n'écrit que pour contourner (un `eval`, `IFS`, un chemin
construit au vol dans un autre langage) est hors de son modèle, comme des
formes qui lui échappent (une part inconnue qui vaut elle-même `..`, une
option posée par le profil du shell, une variable que Claude Code ne pose
que pour ses hooks…) ; la garantie est alors le contrôle des fichiers
protégés, à la fin du tour, au commit et dans la CI.

**Faire ce que l'agent ne peut pas faire.** Pousser sur la branche par
défaut, publier, régler un service, supprimer une branche distante, poser
une étiquette (en session cloud, l'agent ne pousse que sa propre branche) :
l'agent l'inscrit au backlog avec son mode d'emploi, et l'état le liste dans
« ce qui revient à l'humain ». Une demande validée n'y change rien :
l'action vous revient.

**Ce qu'il refuse encore**, avant que l'outil n'agisse : une référence
inventée, un SHA complété de tête, un identifiant périmé ; un fait
« validé » sans votre réponse ; une demande qui ne se lit pas seule ; une
réponse à votre place ; un nom privé ; `--no-verify` sur le dépôt du
projet ; une question posée dans le widget de questions de l'agent ; une
attente au premier plan, qui retiendrait vos messages.

**Un chemin écrit par le shell.** Le hook le développe, au mieux, comme le
shell (variables, motifs, accolades, `~`, `cd`, `pushd`), depuis le dossier
courant de l'agent, en supposant qu'un sous-shell, une substitution ou un
pipeline ne transmettent rien à la suite. Un chemin qu'il ne sait pas
développer (une variable qu'il ne connaît pas, `$(…)`) est refusé si le
dossier qu'écrit en toutes lettres la part qui le précède, remonté des `..`
qui le suivent, est dans le projet ou le contient : l'écrire en toutes
lettres, ou sous un dossier hors du projet (`/tmp/…`). Une commande qu'il ne
sait pas juger (plus de 10 000 caractères hors du corps de ses heredocs, plus
de 32 parenthèses ou accolades ouvertes à la fois, un jugement qui plante ou
passe 5 secondes) est refusée si elle peut écrire : la découper. Le script
d'un `python3 -c`, et celui qu'un heredoc donne à python (`python3 -
<<'EOF'`), se jugent par les fichiers protégés qu'ils citent en toutes lettres
ou que nomment les arguments qui les suivent, s'ils les lisent (`sys.argv`),
et un tel argument qu'il ne sait pas développer (`"$X"`), comme un chemin
écrit ; un script que python lit d'un fichier ne se juge pas.

**La suppression du projet.** Il refuse la suppression d'un dossier qui
contient le projet, par `rm -rf ..`, un `mv`, un `git clean` ou un `find` qui
supprime depuis un tel dossier, ou qui en donne la liste à `xargs rm` (`find
.. -maxdepth 0 | xargs rm -rf`), la destination d'un `rsync --delete`, les
sources d'un `rsync --remove-source-files`, le chemin d'un `git worktree
remove`, un `python3 -c` ou le script d'un heredoc qui le passent en toutes
lettres à `shutil.rmtree`. Il refuse celle du projet lui-même par ces autres
programmes (un sous-agent qui retire son propre worktree, `git worktree remove
.`, ou par la fin de son chemin, que git cherche d'abord parmi ses worktrees :
`git worktree remove agent-x`), et celle du projet par un `find` qui part de
sa racine sans qu'un filtre de nom ou de chemin garde ce qu'il supprime (`find
. -delete`, `find . -type f -delete`, `find . -delete -name '*.pyc'`, dont le
filtre vient après l'action). Un dossier voisin du projet, et un dossier du
projet, restent libres (l'orchestrateur, à la racine, retire le worktree d'un
sous-agent).

**Un `git push`** se juge de même sur ses arguments développés : `F=--force;
git push $F origin x` est un push forcé, et un argument qu'il ne sait pas
développer (une variable qu'il ne connaît pas, une substitution, les arguments
d'une fonction) est refusé : écrire la branche en toutes lettres. Trois
substitutions font exception, `$(git branch --show-current)`, `$(git rev-parse
--abbrev-ref HEAD)` et `$(git symbolic-ref --short HEAD)`, nues, entre
guillemets, entre accents graves ou passées par une variable : elles valent la
branche courante, que le push vise alors (`git push -u origin "$(git branch
--show-current)"` passe depuis une branche de travail, et est refusé depuis la
branche par défaut), sauf si la même commande change de dossier, de dépôt ou
de branche avant le push (`cd`, `git -C`, `git checkout`, `git switch`).

### La fin de tour

Le hook `Stop` relance les contrôles, et les étapes rapides de l'adaptateur
si du code ou un test a changé. Rouge, il renvoie l'agent au travail ; à la
troisième tentative, ou sur un échec que rien n'a changé, il laisse conclure
et vous donne le rapport, que le commit et la CI refusent toujours. Vert, il
juge le dernier message : ses deux lignes de récap, ses liens, sa langue, la
feuille de route. Un lien que vous ne pourriez pas suivre ne relance pas le
tour à lui seul : la fin de tour vous le dit, et l'agent le reçoit au tour
suivant.

### Les hooks git

**Ce que jugent les hooks git.** Le hook avant commit juge chaque `git
commit` ; commit-msg, son message. `git revert`, `git cherry-pick` et `git
merge` ne lancent pas le hook avant commit : pour un commit d'agent,
prepare-commit-msg rend le même jugement, puis, sauf pour `git merge`, que
git fait suivre de commit-msg, celui de son message ; refusé, le commit
laisse ses changements dans l'index, et `git commit` le reprend. Un commit
de fusion se juge contre la base qu'il aura une fois fait. Pendant un `git
rebase`, prepare-commit-msg ne juge rien, et `git am` ne lance aucun de ces
hooks : leurs commits se jugent au push, par le hook avant envoi, qui juge
la plage qui part, puis en CI. Chacun juge avec les garde-fous et les
adaptateurs de ce qu'il juge, l'index ou le commit qui part, et non avec
ceux que le dossier de travail garde sans les commiter. Vos propres commits
ne passent que par les hooks que git lance.

**Le hook avant envoi** lance aussi les étapes rapides de l'adaptateur, sauf
si chaque commit qui part ne change que la mémoire, et rejoue les tests des
correctifs qui partent, trois minutes au plus en tout. Supprimer la branche
distante d'un travail non fusionné ne remet pas sa plage à neuf : il juge la
suite depuis le dernier commit que ce clone y a poussé.

**Les dispenses.** `Dispense-doc: <raison>` et `Dispense-test: f, g —
<raison>`, dans le dernier paragraphe du message, valent pour ce commit
seul ; la CI les lit et les affiche.

## 7. La CI, les durées et les seuils

**Quand la CI tourne.** Le workflow du socle juge chaque pull request, à
chaque push de sa branche, et chaque push sur la branche par défaut ou d'une
étiquette. Une branche sans pull request n'est donc jugée que par les hooks,
jusqu'à ce qu'elle en ouvre une : la juger aussi au push jouait la CI deux
fois sur le même commit, et un projet privé en payait les minutes en double.
GitHub ne lance rien pour une pull request en conflit avec sa base, tant que
le conflit reste. GitHub n'admet pas d'expression pour la branche par défaut :
l'installeur en écrit le nom, que l'origine lui donne ; si elle change de nom,
relancer l'installeur ; d'ici là, un push direct sur elle n'est pas jugé.
Quand il ne peut pas connaître ce nom, il le dit, et laisse la CI juger chaque
push, de même qu'avec une copie publique, dont le seul travail part au push.

**L'auto-test en CI.** L'auto-test du socle injecte des défauts connus dans un
projet d'essai, et vérifie que les contrôles les attrapent : son verdict ne
dépend pas du projet. La CI le joue donc quand le moteur, son verrou ou le
workflow du socle a changé, et sur la branche par défaut ; sinon, elle dit en
une ligne qu'elle ne le joue pas, et le travail garde son nom, que la
protection de la branche exige. Un push plus récent annule les exécutions du
précédent, jamais sur la branche par défaut.

**Le balayage de mutation.** Chaque semaine, un workflow lance l'outil de
mutation de l'adaptateur, module par module, et compare les survivants au
plafond de chacun (`[mutation.caps]`). Un module pas encore balayé y entre
« à mesurer » ; le premier balayage imprime son plafond, à recopier. Un
plafond dépassé ouvre une issue. Un balayage que GitHub a endormi, ou qui
n'a pas tourné depuis quinze jours, casse la CI, et l'état vous dit où le
réactiver.

**La durée des étapes.** Chaque vérification qui lance une étape de
l'adaptateur (`verify`, `verify --fast`, la CI) imprime sa durée au bout de sa
ligne, puis le total. Celui des étapes rapides a un seuil, `[verify]
fast_max_seconds`, 300 secondes par défaut : au-delà de cinq minutes
d'attente, un sous-agent perd le cache de sa conversation. Quand un passage
les lance toutes et qu'elles passent (`verify --fast`, la fin de tour, le hook
avant envoi), il garde leur total et la plus longue dans un fichier local,
sous `.socle/trace/` ; un passage où une étape échoue ne remplace pas le
précédent. Au-delà du seuil, un avertissement, jamais un échec, donne le
total, le seuil et l'étape la plus longue avec sa durée : au bout de ce
passage, sur la ligne d'une vérification qui ne relance pas les étapes, et
dans l'état, tant que le dernier passage complet dépasse le seuil. Le hook
avant envoi laisse partir le push et le dit sur sa sortie d'erreur, que
l'agent lit dans celle de `git push`. La fin de tour ne bloque pas pour lui :
elle vous le dit, et à l'agent seulement quand elle bloque déjà pour une autre
raison ; l'agent le lit sinon au `verify --fast` suivant et dans l'état. La CI
imprime les durées, sans seuil : elle tourne sur une autre machine.

**Les seuils.** `.socle/guardrails.toml` porte les réglages des contrôles :
budgets de taille de la mémoire, plafonds de mutation, correspondances entre
code et documentation, fichiers tiers, fichiers de cas et spécifications,
rythme de la revue de cap, taille d'un lot, borne du démarrage. Chacun y est
commenté. Les durcir est libre ; les relâcher exige une demande validée, une
valeur que rien ne compare (`nan`) comprise. Un projet sans fichier source
ne lance ni compilation ni tests, et `verify` le dit.

## 8. Entretenir le socle

### Mettre à jour

**La version.** Son numéro dit s'il faut mettre à jour : le dernier chiffre
monte pour des corrections qui ne demandent rien, et peuvent attendre ; le
deuxième, quand la mise à jour vaut la peine ou demande un geste. Au démarrage
d'une session, l'état lit les versions publiées ; quand l'une d'elles vaut la
peine, l'agent vous le dit dans chaque récap, sur une ligne à elle juste avant
« Pour toi : », et ne la pose que si vous le demandez. Pour l'écarter, le lui
dire : il note votre parole au journal, et n'en reparle qu'à la version
suivante. Rien ne s'affiche à jour, sans réseau, ou dans un projet dont
l'origine n'est pas en ligne. La version d'un projet se lit dans
`.socle/engine.lock`, sur GitHub aussi.

**Ce que fait l'installeur relancé.** Les fichiers du projet ne sont jamais
écrasés. Le diff de la politique est montré, en une ligne quand chacune de ses
lignes l'avait déjà été à la mise à jour précédente (celles que vous avez
écrites exprès). L'installeur imprime les [notes de version](CHANGES.md) que
la copie du moteur du projet n'avait pas, toutes si elle n'en avait aucune,
avec ce que chaque changement fait au projet et ce que l'agent doit faire : en
entier celles qui demandent quelque chose ; de celles dont « À faire » est
« rien », le titre seul, leur texte restant dans le fichier qu'il nomme. Le
message de commit qu'il propose nomme leurs identifiants, pour l'agent qui n'a
pas vu passer la mise à jour. Seule exception, une copie d'un adaptateur
maintenu que le projet n'a pas adaptée se rafraîchit ; une copie adaptée se
garde, et l'installeur dit quand son adaptateur maintenu a changé : l'agent
propose alors d'y reporter les corrections, par une demande.

**Les réglages nouveaux.** Une mise à jour garde les garde-fous du projet tels
quels, et nomme les réglages apparus depuis dans le gabarit : l'agent y
déclare ceux qui servent au projet, comme ses spécifications et ses fichiers
de cas (section 2), une fois le moteur nouveau commité. Avant, la CI juge avec
l'ancien moteur, qui ne les connaît pas et les compte pour un assouplissement.
Si la section du socle, qui se régénère, fait dépasser à `AGENTS.md` son
budget, l'installeur le dit : resserrer la partie propre au projet, ou relever
le budget par une demande validée.

**Les fichiers protégés de la mise à jour.** Ils s'approuvent par `socle
approve`, ou par une demande (section 3). Poussée seule d'abord, la demande
est jugée par la CI avec le moteur d'avant, qui peut encore compter ces
lignes et la refuser : ce refus cesse une fois les fichiers protégés
commités, avec le moteur nouveau. Si la branche par défaut exige la CI du
socle, l'agent commite et pousse ces fichiers dès la demande poussée : la CI
reste rouge jusqu'à la validation, et vous les lisez dans la pull request
avant de répondre. Un garde-fou que la mise à jour oblige à assouplir part
de même si la demande cite sa clé.

**Ce que le hook refuse.** L'installeur visé sur un projet équipé dans un
autre mode que celui de son verrou, ou sur une cible écrite par une
variable : la mise à jour garde le mode, et sa cible s'écrit en toutes
lettres.

**Sans le skill.** Le skill `socle-update` mène la mise à jour, du clone à
la pull request. Une copie du moteur qui n'a pas encore ce skill le lit dans
le clone du socle :

```text
Mets à jour le socle de ce dépôt : clone son dépôt public sans l'ajouter à la session (git clone --depth 1 https://github.com/theodubus/socle /tmp/socle), puis lis /tmp/socle/socle/templates/skills/socle-update/SKILL.md et suis-le.
```

### Remplacer l'adaptateur

L'adaptateur principal, `.socle/adapter.toml`, est protégé. Relancé sur un
projet équipé avec `--adapter <fichier.toml>` de son langage et d'un autre
texte, l'installeur le garde, et dit chaque fichier protégé que le
remplacement changera, l'adaptateur et les workflows du socle qui s'en
génèrent, avec son empreinte nouvelle. L'agent pose une demande qui cite
chacun sur sa ligne et donne à lire le fichier, commité avec elle ou recopié ;
vous la validez dans la conversation. Relancé ensuite depuis le projet avec le
même `--adapter` (`python3 .socle/socle install --target . --adapter
<fichier.toml>` : le même moteur, donc les mêmes empreintes), l'installeur
trouve la demande validée qui cite son chemin et l'empreinte du fichier, et le
remplace ; la fin de tour, le commit et la CI le reconnaissent sous elle.
L'agent n'écrit aucun fichier protégé, et la CI ne rougit pas entre deux
gestes. Une copie d'un autre langage, `.socle/adapters/<nom>.toml`, se
remplace autrement : vous la retirez, puis l'agent relance l'installeur.

### Retirer le socle

Aucune commande ne le fait, et le hook refuse à l'agent les fichiers
protégés : c'est à vous, dans un terminal.

1. Sur GitHub, ne plus exiger la CI « Socle — verify, contrôles, auto-test » :
   elle ne tournera plus, et bloquerait toute fusion.
2. Débrancher les hooks git : `git config --unset core.hooksPath`, dans chaque
   clone.
3. Supprimer `.socle/`, les skills `socle-*` de `.claude/skills/`, et les
   workflows `socle*.yml` de `.github/workflows/`.
4. Retirer les hooks du socle de `.claude/settings.json`, ses lignes de
   `.github/CODEOWNERS`, et sa section d'`AGENTS.md`, entre les commentaires
   `socle:debut` et `socle:fin`.
5. Commiter. `memory/` est du texte : le garder ou non ne change rien au code.

### Signaler un défaut du socle

Ce que le socle fait mal dans votre projet, l'agent le note dans le backlog
dès qu'il le voit (`python3 .socle/socle new defect "…"`), ou quand vous le
lui dites. À la fin du lot ou d'une mise à jour, tout de suite si le défaut
bloque, il vous donne sous « Pour toi » un seul lien, que rend `socle
defects`, et qui ouvre une issue déjà remplie dans le dépôt où le socle se
corrige. Vous n'avez pas à le lui dire : ce dépôt marque chaque défaut reçu,
et l'agent le voit ; d'ici là, l'état redonne le lien à chaque session.
Dites-le-lui seulement si le défaut tenait en plusieurs liens, si votre projet
n'est pas en ligne ou si son nom est privé. Un nom de la liste privée du
projet n'entre dans aucun lien. Si rien n'a gêné, il n'y a rien à transmettre.

### Mesurer une session

`python3 .socle/socle consumption` lit les transcriptions que Claude Code
tient pour le projet (sous ~/.claude/projects/, un dossier par projet ; un
autre dossier se donne en argument), et dit ce que la session a coûté, par
jour et par modèle, la conversation principale et les sous-agents à part, et
ce qui l'a fait coûter : la taille du contexte relu à chaque appel, les
reprises après une pause, les compactages, et ce que le socle y injecte.
`--session <id>` garde une session (le nom de son fichier `.jsonl`), `--day
AAAA-MM-JJ` un jour. Le coût est pondéré au tarif public, une hypothèse que
des options changent ; des relevés de la fenêtre de cinq heures, donnés par
`--point INSTANT,PART`, disent ce que vaut un point de la limite. Le rapport
ne porte que des agrégats, jamais un texte de la conversation. Sous un autre
agent que Claude Code, la commande ne trouve rien à lire.

## 9. Un projet privé

### Garder un nom privé hors du code

Dans un dépôt privé dont le code peut devenir public, les noms à ne jamais y
écrire (un client, un nom de code) vont dans `.socle/private-terms.txt`, où
l'agent les ajoute par `socle private term <terme>`. Les contrôles refusent
un fichier qui en contient un, variantes comprises (`acme_corp`,
`AcmeCorp`), ou dont le nom en contient un ; la mémoire peut les citer. En
retirer un vous revient. Dans un dépôt public, cette liste publierait
elle-même ces noms. Un projet à copie publique dit ce qui part : la liste ne
juge alors que cela.

### La copie publique du code

**Une copie publique pour la CI d'un projet privé.** GitHub compte les
minutes de CI d'un dépôt privé (2 000 par mois sur un compte gratuit, pour
tous ses dépôts privés), pas celles d'un dépôt public. Quand elles ne
suffisent pas, le projet peut rester privé, mémoire et historique compris,
et faire tourner ses tests dans un dépôt public qui ne reçoit que son code.
À choisir si ce code peut être lu par tous ; un dépôt privé dont la CI tient
dans ses minutes n'y gagne rien.

- *Ce qui part* : les fichiers que nomme la liste de la politique, le moteur
  du socle et les adaptateurs, à chaque push, en un commit sans historique,
  d'auteur et de message fixes. Tout le reste reste, un dossier nouveau
  compris. Rien ne part tant que vous n'avez pas approuvé la politique telle
  qu'elle est ; la changer redemande votre accord.
- *Ce qui ne part jamais*, même nommé : la mémoire, les instructions de
  l'agent, la politique, les workflows. Une clé reconnaissable ou un nom de
  la liste privée arrête la copie, comme un fichier qui ne se relit pas.
- *Ce que tout le monde lit* : ce code, et le journal des tests, avec ce
  qu'ils impriment. Un contenu privé écrit dans un fichier de code partirait
  avec lui, et ce qui a été lu ne se reprend pas : le hook avant envoi dit
  chaque fichier qui part pour la première fois. D'un fichier binaire (une
  image, un son), rien ne cherche les noms privés.
- *Ce qui y tourne* : les étapes de l'adaptateur, et rien d'autre. Un test
  qu'il désigne et que la liste oublie arrête la copie : aucune CI ne le
  lancerait plus. Des tests qu'un autre workflow du projet lance restent
  dans le dépôt privé, avec leurs minutes.
- *Ce que cela coûte* : une à deux minutes privées par push, pour les
  contrôles. Le balayage de mutation, trop long, ne se planifie plus. La
  copie part de la CI du dépôt privé : minutes épuisées, ou paiement refusé,
  elle ne part plus. La page de facturation dit lequel
  (https://github.com/settings/billing).
- *Au quotidien* : rien ne change. L'agent lit le verdict des deux moitiés
  par `python3 .socle/socle public-copy result --wait` ; la page de la pull
  request ne montre que les contrôles, pas les tests.

L'agent mène la mise en place ; trois gestes vous reviennent, un par un :

1. Créer le dépôt public, vide, sans README : https://github.com/new
2. Lui donner la liste de ce qui part. Il l'écrit dans la politique par
   l'installeur, vous montre chaque fichier concerné, et vous validez dans
   la conversation :

```sh
python3 .socle/socle install --target . --public-copy <propriétaire>/<nom> --public-copy-paths "src/**,tests/**"
python3 .socle/socle public-copy files
```

3. Créer une clé, sur un ordinateur, que l'agent ne voit jamais :

```sh
ssh-keygen -t ed25519 -N "" -C "socle, copie publique" -f socle-copie
```

   Le contenu de `socle-copie.pub` se colle dans les clés de déploiement du
   dépôt **public**
   (`https://github.com/<propriétaire>/<nom>/settings/keys/new`), « Allow
   write access » coché. Celui de `socle-copie` se colle dans les secrets du
   dépôt **privé**
   (`https://github.com/<propriétaire>/<projet>/settings/secrets/actions/new`),
   sous le nom `SOCLE_PUBLIC_COPY_KEY`. Puis effacer les deux fichiers.
   Cette clé n'ouvre que la copie.

Le premier push le vérifie : sans clé, ou avec une clé en lecture seule, la
CI échoue et le dit. Pour arrêter : retirer la section `[public_copy]` de la
politique, relancer l'installeur, puis supprimer le dépôt public et le
secret du dépôt privé.

## 10. Pourquoi ces règles

La section du socle d'`AGENTS.md` et les skills du socle se chargent en
entier à chaque usage : ils disent la règle, et ce qui la justifie se lit
ici.

**La section du socle d'`AGENTS.md`.** Si l'état n'a pas été injecté au
démarrage d'une session de Claude Code, ses hooks ne sont pas chargés (la
session a démarré hors de la racine du projet ; `socle state` le dit en
tête, et le hook avant commit refuse alors le commit). Une consigne de
l'humain s'écrit aussi au journal : un compactage peut la perdre. Une
décision qui demande du contexte ne se pose jamais dans le widget de
questions de l'agent, où l'humain lit un texte brut sans liens à suivre
(le hook le refuse). Un prototype qu'on ne compte pas fusionner se fait
sur une branche jetable : la CI ne la juge pas aux envois. Avant de
conclure, `python3 .socle/socle verify --fast` passe (le hook `Stop` le
vérifie). L'état calcule ce qui revient à l'humain ; le hook `Stop` refuse
de conclure sans les deux lignes. Un fichier à lire, ou une pull request,
se donne par son lien : l'humain lit dans la conversation ou sur GitHub,
pas dans le conteneur de l'agent. La fin de tour le rappelle aussi pour
ce que « Pour toi » donne à faire : une branche à supprimer, avec la page
des branches du dépôt, un fichier, avec son permalien ou sa page de
modification (`socle url --edit <chemin>`). Ce que l'agent ne fait jamais,
des hooks le refusent : compléter un SHA de tête, inventer un identifiant ou
une référence : le hook les refuse ; contourner un hook (`--no-verify`) : le
hook de l'agent le refuse sur le dépôt du projet, et la CI exécute tout ;
poser une question à l'humain dans le widget de questions de l'agent : le
hook le refuse.

**Le skill `socle-batch`.** Un lot ne part qu'après la correction de ses
bloquants : une fois poussées, une décision et une entrée de journal ne se
réécrivent plus. L'agent attend la CI du commit poussé
(`gh run list --commit <sha>`) : la ligne « CI » de l'état suit la tête. Il
l'attend en arrière-plan, la main rendue : au premier plan, un message de
l'humain resterait en file tout le temps qu'elle dure.

**Le skill `socle-resume`.** Une limite d'usage, sur cinq heures ou sept
jours, coupe la session jusqu'au message suivant de l'humain : deux
réveils font reprendre l'agent à la levée. Un réveil ne s'arme jamais dans
le passé : il tirerait aussitôt. Une remise à zéro lue à moins d'une
minute dans l'avenir date d'une fenêtre close : le réveil s'arme à la
borne. Pendant une attente à heure bornée, les réveils restent, chacun
repoussé après cette heure s'il tombait avant : refusé, ce tour se reprend
à la levée. Un tour coupé ou refusé ne retire rien : c'est ce qui le fait
reprendre. Les réveils restent d'un tour à l'autre : les armer au début de
chaque tour et les retirer à sa fin coûtait environ un appel d'outil sur
dix d'une séance ; un réveil qui tire sans objet coûte moins, une
vérification et une ligne, et la vérification au réveil le rend sans
danger. Un tour qui finit en attendant l'humain, sans lot en cours ni
attente bornée, retire pourtant les siens : gardés, ils tiraient des
jours plus tard dans une session finie, et la session suivante ne pouvait
que les signaler ; et un tour n'en arme qu'en laissant du travail à
reprendre : un lot en cours, un sous-agent, une commande en arrière-plan,
une CI attendue. Les réveils qu'a laissés une session archivée du même
dépôt, une session les désactive d'elle-même, et le dit. Au réveil d'un
travail que l'humain avait interrompu, l'agent dit en une ligne que le
contrôle de fin de tour refuse sur des contrôles en échec, sans y toucher ni
réarmer : relancé sur le même arbre, il laisse conclure. L'humain arrête
tout en écrivant « arrête » dans la session, ou supprime les réveils de la
liste des tâches programmées de son compte (claude.ai/code/routines).

**Le skill `socle-request`.** Une demande est lue quand le contexte est
perdu : elle se suffit à elle-même. Les lignes de ses éléments cités qui
ne portent qu'un fichier protégé à faire approuver, son chemin et son
empreinte nouvelle, n'ont pas à être décrites et ne comptent pas dans le
budget de la demande. La réponse de l'humain se consigne, se commite et se
pousse aussitôt : l'humain ne la voit plus en attente. Une réponse ne se
relaie qu'à une demande poussée telle quelle : l'humain doit avoir pu la
lire. Une demande que renvoie la réponse `contexte-insuffisant` se
réécrit en une demande nouvelle, qui la cite ; l'état ne la dit plus alors
à réécrire. Un contenu que l'humain valide en séance s'écrit d'abord dans
le dépôt, et la décision le désigne : sans lui, la décision ne garde que
la question et la réponse, et le contenu se perd.

**Le skill `socle-handoff`.** La passation se commite et se pousse ; la
session suivante, d'un compte comme d'un autre, la trouve et juge sa
garde. Le prompt à copier est le mode de qui a plusieurs comptes ou veut
garder la main. La session programmée reçoit la branche de travail pour
`outcome_branch`, sans quoi la session neuve n'a pas où pousser. La
session créée paraît aussitôt dans la liste des sessions de l'humain, sous
son titre, prête à relire tant qu'elle attend son réveil. Les réveils de
`socle-resume` restent, dans les deux modes : une session coupée avant
d'avoir rangé reprend à la levée.
