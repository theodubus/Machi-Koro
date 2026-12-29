@@SECTION_PROJET@@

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
| Backlog | `@@BACKLOG@@` | quatre formes, chacune son préfixe : besoin `B-` (« Satisfait quand »), tâche `T-` qui nomme son besoin (« Fait quand »), lot `L-` de tâches, jalon `JA-` de besoins ; ordonnées par `après`, avec leur priorité (l'état en calcule les tâches prêtes) ; closes par `socle close` : statut, référence, rangement |
| Demandes | `memory/requests/` | décisions humaines en file, au contrat du skill `socle-request` |

Une entrée : `## F-NNNN — titre`, puis une ligne `> statut : mesuré · preuve : commit:<sha>`.
Statuts d'un fait : `mesuré` (avec `preuve`), `supposé`, `réfuté` (barré,
avec `refutation`), `validé` (avec `validation : D-NNNN`, après la réponse
de l'humain). Format complet : `@@MOTEUR@@/socle/FORMAT.md`.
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
@@LIGNE_MUTATION@@
| `.git/socle/hooks.log` | trace locale de chaque hook qui tire, non versionnée, commune aux worktrees |

Liste des contrôles : `python3 .socle/socle checks`.
