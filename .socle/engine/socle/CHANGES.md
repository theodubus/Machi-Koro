# Notes de version du socle

Ce que chaque changement du socle change pour un projet installé, et ce que
l'agent du projet doit en faire. Une entrée par changement, la plus récente
d'abord, sous un identifiant qui ne change jamais : la date du changement et
une lettre. À la mise à jour, l'installeur donne les entrées que la copie du
moteur du projet n'avait pas, et le message de commit qu'il propose nomme
leurs identifiants.

Les entrées se rangent sous la version qui les a publiées. Son numéro dit
s'il faut mettre à jour : le dernier chiffre monte pour des corrections qui
ne demandent rien, et peuvent attendre ; le deuxième, quand la mise à jour
vaut la peine ou demande un geste. Celles d'« À venir » ne sont pas encore
publiées.

Chaque entrée dit, en un paragraphe qui commence par « À faire : », ce que
l'agent du projet doit faire. Quand il n'a rien à faire, ce paragraphe
s'écrit « À faire : rien. », ou « À faire : rien ; » suivi d'une précision
qui ne demande rien : de cette entrée, l'installeur n'imprime que le
titre, sous une ligne qui nomme ce fichier. Toute autre forme (« rien,
sauf si … », « rien dans le projet … », une action) s'imprime en entier,
avant elles.

# 0.7.0 — 2026-12-28

## 2026-12-28-g — La documentation en quatre textes, un par question ; le guide ne garde que les gestes de l'humain

Le guide avait pris neuf fois sa taille, une règle à la fois, et mêlait ce que l'humain fait et ce que l'agent doit savoir. Chaque chose a
maintenant un seul endroit, en français et en anglais, sauf la page d'accueil, en français :

- la page d'accueil du dépôt du socle : ce qu'il est, ce qu'on y gagne, tout ce qu'il fait, comment l'installer ;
- le guide (`HELP.md`, que `socle help` affiche) : ce que l'humain fait et dit à l'agent, rangé par ce qu'il veut obtenir ;
- le fonctionnement (`HOW-IT-WORKS.md`, nouveau) : comment ça marche, et ce que chaque protection arrête et laisse passer ;
- la référence (`REFERENCE.md`, nouveau) : le détail de chaque règle, de chaque réglage et de chaque cas rare. Ce que le guide disait de
  l'installation, des consignes, des demandes, des fichiers protégés, des lots, de la fusion, des sessions, du hook, de la CI, de la mise à
  jour, de l'adaptateur et de la copie publique y est, au titre du même nom.

Une note plus ancienne qui renvoie au guide pour un titre qu'il n'a plus renvoie donc à la référence. `socle help` finit par dire où sont
les deux autres textes. Les instructions disent aussi que l'agent, quand une décision revient à l'humain, mène ce qui n'en dépend pas avant
de s'arrêter ; et le skill `socle-request`, qu'un test changé en attendant sa réponse se commite et se pousse quand la CI du socle est exigée.

À faire : si un document du projet renvoie à un titre du guide, vérifier qu'il y est encore, sinon renvoyer à la référence.

## 2026-12-28-f — Le hook autorise la fusion par l'agent même quand la CI saute des travaux, et dit ce qui le retient

Sur un dépôt dont la CI réserve des travaux aux pull requests ou à la branche par défaut, chaque commit en porte de sautés, et le hook, qui
voulait « réussi » partout, n'autorisait jamais la fusion que la note 2026-12-26-e promettait. Un travail sauté ne le retient plus, si au
moins un autre a réussi ; un échec, une annulation, un contrôle neutre ou en cours le retiennent toujours. Il accepte aussi
`-f merge_method=…` avant `-f sha=…`, et dit à l'agent quel contrôle l'a retenu, au lieu de se taire sans un mot.

À faire : rien.

## 2026-12-28-e — La reprise retrouve les sessions finies du projet derrière celles des autres projets

En session cloud, la reprise ne regardait que les dix dernières sessions du compte, tous projets mêlés, pour archiver celles du projet qui
sont finies : une session finie que dix autres avaient suivie n'en sortait plus jamais. Elle lit maintenant la suite de la liste, jusqu'à une
session du projet déjà archivée et créée depuis plus de deux jours, quatre pages de plus au plus. Une session ouverte sans passation fait
de même.

À faire : rien.

## 2026-12-28-d — La revue de cap compte aussi les lots qui étaient ouverts quand la précédente s'est tenue

Le dossier de la revue de cap donnait pour le champ `revue-de-cap` le plus haut lot, même encore ouvert, et l'état ne comptait que les lots
d'un numéro supérieur : un lot ouvert pendant une revue et clos après elle ne comptait jamais, et la suivante venait trop tard. Le dossier
donne maintenant le dernier lot clos, suivi des lots d'un numéro plus petit encore ouverts, et tous comptent une fois clos. Un champ déjà
écrit se lit comme avant.

À faire : rien.

## 2026-12-28-c — Une session ouverte pour autre chose, pendant qu'une passation attend, ne laisse plus ouverte la session d'avant sans le dire

Une session cloud ouverte pour une mise à jour du socle est partie de la branche de la session d'avant, a réécrit sa passation, et l'a laissée
dans la liste. À la fin d'un tour, `socle session-title` dit maintenant à l'agent, une fois, ce que devient la session qui a écrit la passation :
à archiver s'il en porte le travail ; sinon à laisser à celle qui la reprendra, et à dire à l'humain, avec son lien.

À faire : rien.

## 2026-12-28-b — Un défaut du socle déjà reçu n'est plus redemandé à l'humain

Un projet a redemandé deux fois à l'humain d'envoyer un défaut du socle déjà reçu : l'agent recopiait une ligne écrite avant l'envoi. La fin
de tour refuse maintenant, une fois, un « Pour toi : » qui cite un tel défaut ; elle nomme son issue et donne la commande qui le clôt. À la
reprise d'une passation, la garde fait aussi relancer l'état, celui du démarrage ayant pu être calculé avant elle.

À faire : rien.

## 2026-12-28-a — Une mise à jour du socle qui vaut la peine se dit dans chaque récap, jusqu'à ce que l'humain la lance ou l'écarte

L'état la faisait dire une fois par session, sous « Ensuite : » : un projet l'a dite dans un message d'attente, et l'humain ne l'a pas
vue. Elle a maintenant sa ligne, juste avant « Pour toi : », dans chaque récap. Si l'humain l'écarte, l'agent note sa parole au journal avec
le champ `version-écartée` ; l'état n'en dit plus rien jusqu'à la version suivante.

À faire : rien.

# 0.6.0 — 2026-12-26

## 2026-12-26-e — En mode automatique, le hook autorise lui-même la fusion par l'agent de sa pull request, la CI lue verte

Sous une politique qui permet la fusion à l'agent, le juge du mode automatique de Claude Code la refusait encore parfois en session
cloud, sans humain pour répondre, et le travail s'arrêtait là. Le hook l'autorise maintenant à sa place, pour la seule commande du
guide, seule dans son appel, sur une tête que ce clone a poussée, quand GitHub dit finis et réussis tous les contrôles de ce commit.
Au moindre doute, il se tait, et Claude Code juge comme avant. Sous une politique qui garde la fusion à l'humain, rien ne change.

À faire : si la politique permet la fusion à l'agent, le dire à l'humain : Claude Code ne vérifie plus lui-même cette fusion ; pour la
reprendre, il remet la fusion à l'humain dans la politique (le guide, « La fusion par l'agent »).

## 2026-12-26-d — L'agent fusionne sa pull request même quand il a déjà commité le travail suivant

Sous une politique qui lui permet la fusion, l'agent attend la CI en continuant son travail ; quand elle était verte, sa tête locale
avait souvent un commit de plus, et le hook refusait la fusion. Il l'accepte maintenant pour toute tête de branche que ce clone a
poussée. Une tête qu'il n'a pas poussée, un autre dépôt ou une autre forme de la commande restent refusés.

À faire : rien.

## 2026-12-26-c — Les instructions disent d'avance qu'un commit se lance dans sa propre commande

Le hook avant commit refuse un second commit dans la même commande, `git revert` compris : le filtre de l'agent ne passe qu'une fois
par commande. Rien ne le disait avant le refus, qu'un projet a pris treize fois en vingt et un lots. La section du socle le dit.

À faire : rien.

## 2026-12-26-b — Une parole de l'humain qui ne vaut que pour la session ne devient plus une consigne

Les instructions rangeaient en consigne toute parole qui vaut au-delà du tour : « pour cette session » y restait en vigueur, à lever à
la main, et s'appliquait aux sessions suivantes si l'agent l'oubliait. Elle s'écrit maintenant, datée, au chantier actif, que chaque
compactage redonne, et au journal ; elle quitte le chantier actif avec la session.

À faire : si une consigne en vigueur ne valait que pour une session, proposer à l'humain de la lever.

## 2026-12-26-a — Un défaut du socle déjà envoyé n'est plus redemandé à l'humain, même s'il ne le dit pas

L'agent redonnait le lien d'une issue tant que l'humain ne disait pas l'avoir envoyée. Le dépôt du socle marque maintenant chaque
défaut reçu, et le projet lit ces marques par git, au démarrage et quand l'agent lance `socle defects` : un défaut reçu sort de ce qui
revient à l'humain, et l'état donne à l'agent la commande qui le clôt. Rien n'est lu sans défaut ouvert, ni pour un projet dont le nom
est un terme privé. Un défaut trop long pour un seul lien attend encore la parole de l'humain.

À faire : rien ; les défauts envoyés avant la mise à jour sont marqués aussi.

## 2026-12-25-b — La fin de tour ne dit plus caduque une passation déjà fusionnée

Une session cloud ouverte après la fusion garde une référence locale de la branche que GitHub a supprimée, posée sur la branche par
défaut. La fin de tour prenait alors la fusion pour un commit poussé après la passation, et conseillait de la réécrire ;
`socle session-title running` disait qu'aucune passation n'attendait. Un commit vraiment poussé après elle se dit toujours.

À faire : rien.

## 2026-12-25-a — L'index des décisions se lit en entier quel que soit leur nombre, par pages

Claude Code ne montre que les 2 premiers Ko d'une sortie de plus de 30 000 caractères. Au-delà de quelque 200 décisions, `socle show
--index decisions` et `socle new adr` y arrivaient : l'agent décidait sans avoir lu l'index, sous une empreinte qui disait le contraire.
Un index trop long coupe maintenant ses titres, puis s'imprime par pages ; la fin de chacune donne la commande de la suivante. Un index
plus court ne change pas, et les empreintes déjà citées restent valides.

À faire : rien.

## 2026-12-24-p — Une branche que l'agent garde ne revient plus à l'humain à chaque démarrage

Une branche distante sans activité depuis sept jours était donnée à l'humain, à livrer ou à supprimer, même quand le backlog disait
pourquoi elle se garde. L'entrée ouverte qui le dit la nomme maintenant, `branche : proto/essai` sur sa ligne de métadonnées :
l'état la dit à part, `socle prune-branches` la laisse, et la clôture de l'entrée la rend au tri ordinaire.

À faire : si l'état donne à l'humain une branche que le backlog dit gardée, la nommer dans cette entrée.

## 2026-12-24-o — Un marqueur effacé de la section du socle se dit avant le commit, et la mise à jour ne pose plus la section deux fois

Un agent qui récrivait la partie du projet d'`AGENTS.md` pouvait effacer la ligne qui ouvre la section du socle : rien ne le disait,
et la mise à jour suivante ajoutait une seconde section sous l'ancienne. `instructions.source-unique` exige maintenant cette
section une seule fois, entre ses deux marqueurs. L'installeur la régénère en place quand seul le premier manque ; dans un autre
cas, il laisse le fichier tel quel et dit quoi remettre.

À faire : rien ; un projet dont la section est déjà en double ou sans marqueur se le voit dire, avec la réparation.

## 2026-12-24-n — Sous Kotlin, `test` et `testClasses` définies à la racine de Gradle font taire l'avertissement des tests sautés

Avec un module multiplateforme ou Android, l'installeur redisait à chaque mise à jour que les commandes JVM de l'adaptateur en
sautaient les tests, même quand le build de la racine définit ces tâches pour tous les modules. Il lit maintenant les tâches de la
racine, et son message donne cette issue à côté de l'autre, changer la copie de l'adaptateur.

À faire : rien.

## 2026-12-24-m — L'installeur dit la fenêtre de compactage qu'il pose dans les réglages de Claude Code

Il ajoutait à ce fichier protégé, que l'humain approuve, la fenêtre entière de chaque modèle, sans une ligne pour le dire ; elle ne
se voyait que dans le diff. Il dit maintenant chaque fenêtre posée et ses modèles, et rien quand il n'en pose aucune.

À faire : rien.

## 2026-12-24-l — Ranger une consigne levée ne change plus son empreinte

`socle archive` baisse d'un niveau les titres de la consigne qu'il range au journal, et son empreinte changeait avec eux : la
décision qui la lève, si elle la cite comme on le lui demande, était refusée par `memoire.lectures`, et une réponse déjà donnée la
gelait. Une entrée rangée garde maintenant l'empreinte qu'elle avait ; celle qu'elle portait depuis son rangement reste acceptée.

À faire : rien.

## 2026-12-24-k — Un test qui affirme après une chaîne de plusieurs lignes n'est plus dit sans assertion

En Kotlin, en Java, en C# et en Rust, `tests.creux` comptait les accolades ligne par ligne : un JSON écrit entre guillemets
triples, son accolade ouvrante sur la ligne des guillemets, fermait la fonction de test avant son assertion, et un test juste
était refusé. Ces chaînes se lisent maintenant en entier. Un test qui n'affirme rien reste refusé.

À faire : rien.

# 0.5.0 — 2026-12-24

## 2026-12-24-j — Un défaut du socle se note dans le projet, et part par un lien que l'humain envoie

Un défaut du socle vu dans un projet se recopiait à la main, d'une liste ou du compte rendu de chaque mise à jour. Il se note
maintenant au backlog dès qu'il est vu, par `python3 .socle/socle new defect "…"`, et `python3 .socle/socle defects` rend le lien
d'une issue publique déjà remplie, que l'humain relit et envoie : un seul lien pour tous, à la fin du lot ou de la mise à jour,
tout de suite si l'un bloque. L'état le redonne à chaque session tant que l'humain ne l'a pas dite envoyée. Un défaut qui porte
un terme de la liste privée n'entre dans aucun lien. Le skill `socle-update` ne demande plus de compte rendu.

À faire : si le projet tient déjà sa liste de défauts du socle (un fichier, une section, des entrées du backlog), le nouveau
moteur en place, noter par `socle new defect` chacun de ceux qui n'ont pas encore été transmis, son texte repris et sa ligne « Vu
avec le socle … » corrigée à la version où il l'a été ; dans le doute, le noter, un doublon se reconnaît à l'arrivée. Puis retirer la liste, avec ce qui demande de la tenir dans les instructions et
les skills du projet, et donner le lien à l'humain à la fin de la mise à jour. Si une consigne de l'humain demande cette liste,
lui proposer de la lever. Sans liste, rien.

# 0.4.0 — 2026-12-24

## 2026-12-24-i — Un projet peut choisir la version d'Ubuntu de sa CI

Les workflows du socle tournent sur la dernière Ubuntu que GitHub propose, passée à la 26.04 à la fin de 2026 : un projet dont les
outils dépendent de cette version ne pouvait pas la choisir, ces fichiers étant récrits par l'installeur. La clé `ci_runner` de
l'adaptateur, par exemple `ci_runner = "ubuntu-24.04"`, la fixe pour la CI, le balayage de mutation et la copie publique ; la
spécification des adaptateurs la décrit. Sans elle, rien ne change.

À faire : rien ; l'adaptateur est un fichier protégé, que seul l'humain fait changer.

## 2026-12-24-h — Une apostrophe dans un commentaire ne fait plus passer une fonction testée pour sans test

Dans un fichier de test, l'apostrophe d'un commentaire ouvrait une chaîne que fermait celle de la docstring suivante, et le code
jusqu'à la docstring d'après disparaissait : `tests.code-teste` refusait une fonction pourtant testée. Un guillemet ou une
ouverture de bloc dans un commentaire faisait de même en JavaScript et en Rust. Les commentaires de fin de ligne se sautent
maintenant en entier.

À faire : rien.

## 2026-12-24-g — La CI du socle ne se joue plus deux fois à chaque push d'une branche qui a sa pull request

Son workflow se lançait pour le push et pour la pull request, sur le même commit : un projet privé payait ses minutes en
double, et l'un d'eux y a épuisé celles d'un mois. Il ne se lance plus au push que sur la branche par défaut, par son nom, et pour
une étiquette ; chaque pull request reste jugée à chaque push de sa branche. Une branche sans pull request ne l'est plus par la
CI avant d'en ouvrir une, seulement par les hooks. L'installeur demande ce nom à l'origine et le dit ; quand rien ne le donne
sûrement, chaque push reste jugé. Avec une copie publique, rien ne change. Le skill `socle-batch` dit aussi que GitHub ne lance rien pour une
pull request en conflit avec sa base.

À faire : rien ; la branche par défaut qui change de nom demande de relancer l'installeur.

## 2026-12-24-f — L'installeur dit en une ligne les fichiers protégés d'une mise à jour, et ses étapes se lisent

Son audit imprimait une longue ligne par fichier protégé, une soixantaine à chaque mise à jour, plus de la moitié de sa
sortie : les étapes « Et maintenant », en dessous, s'y perdaient. `socle check --short`, qu'il lance, les dit maintenant en
une ligne, avec leur nombre et la commande qui les liste. Le skill `socle-update` dit aussi d'écrire la demande par l'outil
d'édition, au chemin que sa commande imprime : le hook refuse un chemin que le shell calcule.

À faire : rien.

## 2026-12-24-e — Une action que l'humain ne peut pas encore faire ne lui est plus donnée comme à faire

Une entrée `pour : humain` qui attendait encore une autre entrée, par son `après`, figurait déjà parmi ce qui revient à
l'humain : l'agent la lui redonnait à chaque récap. L'état et la feuille de route la disent maintenant à part, avec ce qu'elle
attend, et elle revient seule une fois cette attente levée. De même quand c'est une demande sans réponse, ou son besoin, qui la
retient.

À faire : rien.

## 2026-12-24-d — À la mise à jour, ce qu'une note fait faire se commite avec les fichiers protégés

Poussé avec la demande d'approbation, donc avant le moteur neuf, un geste qu'une note demandait était refusé par la CI, où
l'ancien moteur jugeait encore. Le skill `socle-update` dit de le commiter avec les fichiers protégés.

À faire : rien.

## 2026-12-24-c — Dans un long tour, le hook avant commit dit à l'agent que sa conversation est devenue chère

La taille du contexte ne se disait qu'en fin de tour, et un lot mené sans l'humain tient en un seul tour : une session est
passée de 85 000 à 700 000 jetons sans que rien l'avertisse, chaque appel relisant le tout. Au-delà du même seuil, chaque
commit de l'agent l'affiche maintenant en une ligne, avec quoi faire : confier la suite à un sous-agent, ou finir la tâche en
cours et passer la main. Rien n'est refusé. Le skill `socle-batch` dit aussi de confier à un sous-agent une tâche qui regarde
beaucoup d'images, puisque chacune reste dans le contexte.

À faire : rien.

## 2026-12-24-b — Une mise à jour du socle fusionnée pendant qu'une passation attend ne bloque plus la reprise

La garde de la passation refusait dès que la branche par défaut avait reçu de la mémoire depuis : une mise à jour du socle
entre deux sessions d'un lot suffisait, et l'humain devait trancher. Elle regarde maintenant si le lot de la passation et ses
tâches y ont bougé. S'ils n'ont pas bougé, la reprise part, et une étape de plus lui fait fusionner la branche par défaut dans la sienne,
une fois la passation retirée. Une session qui a mené le lot, ou une branche pas encore fusionnée, fait toujours refuser.

À faire : rien.

## 2026-12-24-a — Une CI privée que GitHub ne lance pas n'est plus mise sur le seul compte des minutes épuisées

Avec une copie publique, `socle public-copy result` disait les minutes gratuites du mois épuisées dès que GitHub refusait de
lancer la CI du dépôt privé, et donnait le jour de leur retour. GitHub donne le même refus quand un paiement n'est pas passé,
et rien ne repart alors au premier du mois. La commande dit les deux causes, et renvoie l'humain à la page de facturation de
son compte, qui seule les départage. Le guide dit aussi que la copie part de la CI privée : arrêtée, elle ne part plus.

À faire : rien.

# 0.3.3 — 2026-12-24

## 2026-12-23-p — Une branche par défaut renommée ne trompe plus le moteur sous un git récent

Depuis sa version 2.48, `git fetch` note de lui-même la branche par défaut du dépôt distant, mais ne corrige pas cette note
quand la branche change de nom. Le moteur la croyait, et ses contrôles échouaient sur une branche disparue. Il prend
maintenant une branche qui existe.

À faire : rien.

## 2026-12-23-o — La session qui a passé la main ne reste plus dans la liste, et la garde ne prend plus ses commits pour ceux d'une autre

Deux défauts de la passation, vus par un humain. La session qui avait écrit la passation restait dans sa liste quand la
plateforme lui prêtait à tort du travail non poussé, ou quand elle attendait encore une CI ou un rappel : la suivante
reprend maintenant cette attente et l'archive, elle et toutes celles d'avant qui ont passé la main. Seuls les retiennent un
tour ou un calcul qui y tourne encore, le temps qu'il finisse, une tâche récurrente que l'humain leur a donnée, ou un travail
qu'il leur a demandé depuis.

Et une demande de reprendre pouvait être refusée comme si une autre session avait travaillé : il suffisait que la session
d'avant ait commité entre l'écriture de sa passation et son commit, sa branche une fois fusionnée et supprimée.

À faire : rien.

## 2026-12-23-n — La CI d'un projet privé peut tourner dans une copie publique de son code

GitHub compte les minutes de CI d'un dépôt privé, pas celles d'un dépôt public. Un projet peut
maintenant rester privé, mémoire et historique compris, et pousser son code seul dans un dépôt
public, où tournent ses tests et l'auto-test du socle ; le dépôt privé ne joue que les contrôles,
une à deux minutes par push. L'humain dit ce qui a le droit de partir, dans la politique, et rien
ne part sans son accord ; tout le reste reste, et ce qui part est relu avant de partir. L'agent lit
le verdict des deux moitiés par `socle public-copy result --wait`. Le guide dit quand choisir cette
voie et ses gestes, « Une copie publique pour la CI d'un projet privé ».

La CI d'un projet dont la branche par défaut ne s'appelle ni `main` ni `master` la reconnaît aussi :
elle y juge le premier push d'une branche depuis elle, au lieu de le juger sans base.

À faire : rien ; un projet qui ne déclare pas de copie garde sa CI telle quelle.

## 2026-12-23-m — Un correctif se juge avant de partir, et une demande validée l'admet toujours

Un correctif livre un test qui échoue sur le commit d'avant, ce que seule la CI vérifiait. Refusé
là, il était déjà poussé, et sans issue : un commit de plus n'y change rien, le refaire demande un
push forcé, et une demande validée ne l'admettait que dans deux cas. JustCook a dû republier sa
branche, avec l'accord de l'humain, pour en sortir.

Le hook avant envoi rejoue maintenant les tests des correctifs qui partent, trois minutes au plus,
et refuse celui que la CI refuserait, quand le commit se refait encore. Chaque commit n'est jugé
qu'une fois : repoussé tel quel, il part, et la CI tranche. Une fois poussé, une demande que
l'humain valide et qui nomme le commit l'admet, quelle que soit la faute. Le refus dit laquelle
des deux issues vaut. Une pull request déjà bloquée par `tests.regression` se débloque ainsi.

À faire : rien.

## 2026-12-23-l — Une session cloud qui s'ouvre se nomme avec la première action de l'agent

Le nom d'une session (statut, heure, dépôt, sujet) ne se posait que si l'agent chargeait le skill
`socle-resume` : certaines sessions travaillaient longtemps sans lui, ou jusqu'au bout. L'état du
démarrage le demande maintenant en tête, avec la commande et l'identifiant de la session.

À faire : rien.

## 2026-12-23-k — La mémoire privée, en second dépôt ou chiffrée, est retirée du socle

Les deux modes de mémoire privée (`[private] mode` de la politique) ne sont plus là : leurs
commandes, leurs contrôles, leur page du guide et le skill `socle-private-memory` partent. Aucun
projet connu ne s'en servait, et le second dépôt ne marchait pas en session cloud. Un projet qui
en garde un ne perd rien : l'installeur refuse de le mettre à jour, et le contrôle
`prive.mode-retire` dit quoi en faire.

La liste des termes privés reste, pour un dépôt privé dont le code peut devenir public. Elle vit
dans `.socle/private-terms.txt`, et `prive.fuites` refuse un fichier modifié qui contient un de
ses termes, hors de la mémoire et des instructions de l'agent. Les messages de commit et les pull
requests ne se jugent plus : ceux d'un dépôt privé restent privés. La relecture avant publication
(`socle reviewed`) part aussi.

À faire : rien ; la mise à jour retire elle-même le skill, un fichier protégé que sa demande cite
déjà.

## 2026-12-23-j — L'agent peut armer la fusion automatique de GitHub, là où il a le droit de fusionner

Sous une politique qui permet la fusion à l'agent, le hook laisse passer, en session cloud, la
demande de fusion automatique de sa pull request, et son annulation : GitHub fusionne alors
lui-même quand les contrôles qu'il exige sont verts. Le hook lit la tête de la pull request
auprès de GitHub, et refuse si ce n'est pas le dernier commit que l'agent a poussé. La fusion
directe reste, et rien ne change sous une autre politique.

À faire : rien.

# 0.3.2 — 2026-12-23

## 2026-12-23-c — Une session neuve retrouve la mémoire privée du projet, ou dit comment

En mode compagnon, un conteneur neuf n'avait que le dépôt public : l'état disait
la mémoire privée indisponible, sans adresse ni commande, et que rien ne revenait
à l'humain. Le démarrage d'une session clone maintenant le dépôt privé au commit
du verrou, à l'adresse que l'humain a donnée ; sinon l'état dit la commande, et ce
qui revient à l'humain. `socle private recover` fait de même à la demande. La
reprise d'une passation met la mémoire privée au verrou de sa branche, par `socle
private extract`, qui va chercher un commit que le clone n'a pas encore.

L'adresse vient de `[private] repo` de la politique, qui rend ce nom public, sinon de
la variable `SOCLE_PRIVE_DEPOT` de l'environnement des sessions.

À faire : rien ; sans adresse, l'état la demande lui-même à l'humain, dans un clone à
qui le dépôt privé manque.

## 2026-12-23-b — Un push public attend que le commit privé de son verrou soit sur le dépôt privé distant

En mode compagnon, rien n'exigeait de pousser le dépôt privé : le push public
passait, la CI échouait, et un conteneur recyclé emportait la mémoire. Le hook avant
push refuse maintenant, et donne la commande qui pousse le commit privé, sur une
branche du nom de celle du dépôt public ; `socle private lock` la donne aussi, et
refuse de faire reculer le verrou. Une branche déjà poussée avec un verrou perdu en
repart : le refus dit comment.

À faire : rien ; pousser le dépôt privé avant le public, comme le dit le skill
`socle-private-memory`.

## 2026-12-23-a — La mémoire privée se juge contre sa propre base, et une validation privée ne vaut qu'une fois

Avec une mémoire privée, le moteur ne la lisait qu'à son état présent. Une
validation privée déjà fusionnée couvrait de nouveau un garde-fou assoupli, sans
rien demander à l'humain ; le hook avant push refusait un fichier protégé que
l'humain avait validé en privé ; une citation privée déjà commitée était refusée
dès que l'entrée citée changeait ; et l'index d'un backlog tout privé avait
toujours la même empreinte. À un commit du dépôt public, la mémoire privée est
maintenant celle du commit que son verrou désigne, ou ce que le filtre déchiffre.
Une validation privée couvre ce que couvrirait la même en public, ni plus ni
moins, et une réponse privée ne se modifie plus.

À faire : rien ; avec une mémoire privée, une empreinte d'index citée sur une branche
pas encore fusionnée peut être refusée une fois, et le refus dit comment la relire.

## 2026-12-22-s — Un push plus récent annule les exécutions de la CI du précédent

Des push rapprochés empilaient leurs exécutions du workflow du socle, et la
fusion attendait la fin de toutes. Un push plus récent annule maintenant celles
du précédent, sur la même branche ou la même pull request. Une exécution annulée
n'est pas un échec : seule compte celle du dernier commit. Sur la branche par
défaut, aucune n'est annulée.

À faire : rien ; le workflow est un fichier protégé, que la demande de la mise à
jour cite déjà.

## 2026-12-22-r — La CI d'un projet ne joue plus l'auto-test du socle à chaque push

La CI rejouait l'auto-test du socle à chaque push, pour la branche et pour la
pull request, quatre minutes à chaque fois, alors que son verdict ne dépend pas
du projet. `socle ci` ne le joue plus que si le moteur, son verrou ou le
workflow du socle a changé depuis la base, et sur la branche par défaut ; sinon,
il le dit en une ligne. Une mise à jour du socle le rejoue donc avant sa fusion.
Le travail garde son nom, que la protection de la branche exige.

À faire : rien.

## 2026-12-22-q — La reprise ne demande plus de supprimer les branches quand la politique le coupe

Les étapes que la garde imprime à la reprise demandaient `socle prune-branches`
même sous `prune_branches = false`, dans la section `[irreversible]` de la
politique : la commande refusait ensuite. L'étape ne s'imprime plus sous ce
réglage. Une consigne écrite en toutes lettres (« ne supprime aucune branche »),
le socle ne sait pas la lire : c'est ce réglage qui la lui dit.

À faire : rien ; ce réglage est à l'humain, qui l'écrit dans la politique s'il
ne veut pas que l'agent supprime ses branches.

## 2026-12-22-p — L'état donne la vraie dernière entrée du journal, au-delà de vingt-six dans la journée

L'état triait les identifiants du journal comme du texte : dès la
vingt-septième entrée d'une journée, il donnait `Z` pour la dernière, avant
`AA`. Elles se rangent maintenant dans l'ordre où elles sont écrites.

À faire : rien.

## 2026-12-22-o — Un test Kotlin écrit `= runTest { … }` se lit en entier

Le corps d'une fonction écrite en expression s'arrêtait à sa première ligne
vide : un test de coroutine dont l'assertion venait après passait pour creux, et
`tests.creux` le refusait. Il se lit maintenant jusqu'à l'accolade, ou la
parenthèse, qui ferme ce qu'il ouvre.

À faire : rien.

## 2026-12-22-n — Un échec déjà dit à l'humain ne bloque plus la fin des tours suivants

Quand les contrôles de fin de tour échouent sur ce que l'agent ne peut pas
corriger, le hook bloquait de nouveau à chaque tour, et l'agent répétait son
message à l'humain qui l'avait fait attendre. Une fois l'échec dit, les tours
suivants de la même session passent, avec le rapport en message, tant que ni les
fichiers ni les contrôles en échec ne changent. Le commit, le push et la CI
refusent toujours.

À faire : rien.

## 2026-12-22-m — Une mise à jour que l'agent ne peut pas pousser se défait

Le hook gardait de toute remise en état les fichiers que cite une demande en
attente, même jamais poussée : une mise à jour dont le push était refusé ne
pouvait plus ni avancer ni se défaire. Une demande que l'origine n'a jamais eue
ne les garde plus ; poussée, ou répondue, si. Les réglages de Claude Code restent
à l'humain : une mise à jour qui les a changés ne se défait pas en entier sans
lui. Et `git restore --staged`, qui ne remet que l'index, n'est plus pris pour
une écriture : un commit local se défait ainsi pour en corriger la demande.

À faire : rien.

# 0.3.1 — 2026-12-22

## 2026-12-22-l — La mise à jour du socle finit par son compte rendu entier, en un seul bloc

Le skill `socle-update` disait ce que porte le compte rendu, pas quand le
donner : il arrivait par morceaux, au fil des tours, et l'humain devait le
réclamer. Une dernière étape le demande, entier, en un seul bloc à copier. Le
skill ne tient plus pour une faute une ligne « !! coupé » que l'état imprimait
déjà avant la mise à jour, et dit de lire les notes par l'outil de lecture ou
`sed`, un script en ligne étant refusé par le hook.

À faire : rien.

## 2026-12-22-k — La fusion que la politique permet à l'agent est autorisée d'avance dans les réglages de Claude Code

Sous une politique qui permet à l'agent de fusionner sa pull request, le mode
automatique de Claude Code bloquait parfois cette fusion et demandait à
l'humain de l'autoriser ; une session programmée l'aurait attendu. À
l'installation et à la mise à jour, l'installeur ajoute aux réglages de Claude
Code du projet une autorisation étroite : la commande de fusion du guide, dans
le dépôt de l'origine. Le hook juge toujours la pull request et sa tête. Sous
une politique qui ne permet pas la fusion, rien n'est ajouté, et l'autorisation
posée auparavant est retirée ; celles du projet ne changent pas. Essayée sur
une session locale, avec un faux `gh`. Claude Code l'ignore dans un dossier
auquel il n'a pas accordé sa confiance : en session cloud, une demande qui
reviendrait est à signaler.

À faire : rien ; les réglages de Claude Code sont un fichier protégé, que la
demande de la mise à jour cite déjà.

# 0.3.0 — 2026-12-22

## 2026-12-22-j — Le socle a des versions numérotées, et l'état dit quand la suivante vaut la peine

Le moteur gardait le même numéro à chaque publication : ni l'humain ni
l'agent ne savaient, sans comparer les notes, si un projet était en retard,
ni si cela comptait. Une version se publie maintenant sous son numéro, dont
les deux premiers chiffres disent que la mise à jour vaut la peine. Au
démarrage, l'état d'un projet dont l'origine est en ligne lit les numéros
publiés, par une seule requête au dépôt public du socle ; en retard sur une
version qui vaut la peine, il demande à l'agent de le dire à l'humain en une
ligne. En retard de corrections seulement, il n'en informe que l'agent ; à
jour, ou sans réseau, il se tait. À partir de cette version, « mets à jour
le socle » suffit d'où que parte le projet.

À faire : rien.

## 2026-12-22-i — Le trou de gabarit d'une entrée déjà poussée se remplit ou se retire

`memoire.gabarit` refusait une entrée laissée au gabarit de `socle new` tant
que la branche par défaut ne la connaissait pas, et `memoire.ajout-seul`
interdisait de la corriger dès que sa branche était poussée : un projet qui
en avait une ne pouvait plus rien pousser. Dans une entrée du journal, une
décision, une consigne ou un fait, ce que le gabarit avait laissé à remplir
peut maintenant se remplacer ou se retirer après coup ; tout autre texte
reste en ajout seul.

À faire : dans une entrée que `memoire.gabarit` refuse, même déjà poussée,
remplir ce trou, ou le retirer si le vrai texte est à côté.

# 0.2.0 — 2026-11-09

Le même numéro pour chaque publication jusqu'à la version suivante : seul
l'identifiant de la dernière entrée distingue deux copies.

## 2026-12-22-h — Une entrée nouvelle de la mémoire laissée au gabarit de `socle new` est refusée

L'agent crée une entrée, puis en écrit le texte. Quand cette écriture était
refusée, ou visait un autre fichier, l'entrée partait avec le seul gabarit,
« <ce qui s'est passé, avec ses références> » au journal par exemple, et la
CI restait verte : une parole de l'humain s'y est perdue deux fois. Le
contrôle nouveau `memoire.gabarit` la refuse à la fin du tour, au commit et
en CI, quel que soit le type d'entrée. Une entrée d'avant la mise à jour ne
se juge pas, et une phrase qui cite le gabarit passe.

À faire : rien.

## 2026-12-22-g — « Manuel » ou « auto », demandé une fois, ne change plus le mode de passation

Le skill `socle-handoff` ne connaissait que le changement de mode : un
humain qui disait « manuel » pour reprendre une fois depuis un autre compte
voyait l'agent lever sa consigne, écrire une décision et récrire la
passation. Dit sans parler du défaut, l'autre mode vaut maintenant pour cette
fois : « manuel » annule la session programmée, et la passation déjà écrite
se reprend telle quelle ; « auto » enchaîne les sessions jusqu'au message
suivant de l'humain, deux lots au plus.

À faire : rien.

## 2026-12-22-f — Un garde-fou assoupli se pousse sous sa demande en attente, la CI le refusant jusqu'à la réponse

Un fichier protégé et une valeur attendue qui attendent la réponse de
l'humain se commitent et se poussent déjà sous leur demande ; un garde-fou
assoupli, non : pendant une mise à jour qui obligeait à relever un budget,
la clé et les fichiers qui en dépendaient restaient dans le conteneur de
l'agent, et l'humain répondait sans les lire. Il suit maintenant la même
règle : une demande poussée telle quelle qui cite sa clé
(`budgets."AGENTS.md".max_bytes`, par exemple) le laisse partir, si la
branche par défaut exige la CI du socle ; la CI reste rouge jusqu'à la
réponse. Sans cette CI, il attend dans le dossier de travail, et le tour
peut finir.

À faire : rien.

## 2026-12-22-e — Les hooks git jugent avec les garde-fous de ce qui part, et non ceux du dossier de travail

Les hooks avant commit et avant push jugeaient l'index ou le dernier
commit, mais avec les garde-fous présents dans le dossier de travail :
pendant une mise à jour, un seuil relevé et pas encore commité faisait
refuser le push de la demande seule, qui ne le portait pas ; dans l'autre
sens, un assouplissement commité puis défait dans le dossier passait les
hooks, et seule la CI le refusait. Ils lisent maintenant
`.socle/guardrails.toml` et les adaptateurs dans l'index ou dans le commit
qu'ils jugent. La fin de tour et `verify` jugent toujours le dossier de
travail, avec ses garde-fous.

À faire : rien.

## 2026-12-22-d — L'agent corrige lui-même le titre et la description de sa pull request

Le hook refusait tout `PATCH` par `gh api`, le seul outil GitHub d'une
session cloud : l'agent ouvrait sa pull request, puis ne pouvait plus en
corriger la description, qui demandait encore à l'humain une réponse déjà
donnée. `gh api -X PATCH repos/<propriétaire>/<dépôt>/pulls/<n>` passe
maintenant, sur le dépôt de l'origine et avec les seuls champs `title` et
`body` ; la fermer, la rouvrir ou changer sa base reste refusé.

À faire : rien.

## 2026-12-22-c — Une session cloud ouverte sans passation archive aussi les sessions terminées du projet

L'archivage des sessions finies ne vivait que dans les étapes de la reprise
d'une passation : une session que l'humain ouvrait autrement, en y collant
un compte rendu par exemple, laissait celle d'avant dans sa liste.
`socle session-title running`, que l'agent lance au premier tour pour nommer
la session, lui dit maintenant, une fois et sur sa sortie d'erreur,
d'archiver les sessions du projet que la plateforme dit `completed`, sans
travail non poussé et qu'aucune tâche programmée ne vise. Une session où
l'humain a une réponse à donner reste. Quand une passation attend, ou que la
session vient d'en reprendre une, la commande se tait : les étapes de la
reprise le disent déjà.

À faire : rien ; la prochaine session ouverte sans passation reçoit la règle.

## 2026-12-22-b — Une reprise programmée archive aussi la session d'avant quand elle attendait une réponse de l'humain

À une reprise programmée, l'étape de la chaîne n'archive que les sessions
que la plateforme dit `completed`. Une session qui avait programmé la
suivante en laissant une question à l'humain est `blocked`, une autre
parfois `review_ready` : elles restaient dans sa liste à chaque reprise.
L'étape suivante, qui archive les sessions finies du projet, les prenait
déjà, mais son texte se lisait comme réservé à une chaîne cassée. Il les
nomme maintenant. Une session qui travaille, qu'une tâche programmée vise
ou qui a du travail non poussé reste.

À faire : rien ; la prochaine reprise applique l'étape.

## 2026-12-22-a — `socle prune-branches` laisse la branche d'une pull request pas encore fusionnée

Quand une session reprend le travail d'une autre, sa branche poussée
contient celle de l'autre : l'état demandait aussitôt de supprimer
celle-ci, à l'agent ou, si l'origine avait refusé, à l'humain, alors que sa
pull request, encore ouverte, se serait fermée avec elle. La commande lit
maintenant sur l'origine la tête de chaque pull request
(`refs/pull/<n>/head`) : une branche que la branche par défaut ne contient
pas encore, et d'où part une pull request, reste, la commande nommant la
pull request ; l'état ne la donne plus à personne. Une fois son contenu
dans la branche par défaut, elle se supprime comme avant. Une pull request
fermée sans fusion garde aussi sa branche jusque-là.

À faire : rien.

## 2026-12-21-o — Au démarrage, aucune consigne de l'humain ne manque tant qu'un titre de fait ou de décision s'affiche

Quand la sortie du démarrage passait sa borne, les consignes gardaient leur
part et perdaient leur fin, donc les plus récentes, à côté d'une vingtaine
de titres de faits. Les faits, puis les décisions, leur cèdent maintenant
leur place avant qu'une seule soit coupée. L'état et le chantier actif
gardent la leur ; la ligne `!! coupé` dit toujours ce qui manque.

À faire : rien.

## 2026-12-21-n — Un `#[cfg(test)]` sur un champ ou une instruction ne fait plus passer le code qui suit pour du test

En Rust, le `#[cfg(test)]` d'un champ de structure ou d'une instruction
faisait lire le bloc suivant entier, un `impl` par exemple, comme un module
de tests : `tests.regression` posait ce code sur le commit parent, où il ne
compilait pas, et refusait un correctif juste. L'attribut ne couvre plus que
l'item qu'il marque : un module, une fonction ou un `impl` en entier ; un
champ, une instruction ou un `use`, seuls. De même, `tests.creux` ne prend
plus un `assert!` du code de production pour celui d'une aide de test.

À faire : rien.

## 2026-12-21-m — Une revue de cap due suffit à programmer la session suivante

En session programmée, `socle handoff write --scheduled` refusait quand
aucune tâche n'était prête, même quand la revue de cap était due : l'agent
demandait à l'humain d'écrire « reprends » pour un travail qu'il mène
seul. La commande l'accepte maintenant ; la borne des lots menés sans
message de l'humain reste. Le skill `socle-handoff` le dit.

À faire : rien.

## 2026-12-21-l — La fenêtre de compactage entière vaut aussi pour la génération 5.6, et pour tout modèle à venir

La liste des modèles que pose l'installeur s'arrêtait à la génération
5.5 : une session sous Claude Opus 5.6 pouvait compacter à 380 000 jetons
au lieu d'un million. Elle nomme maintenant Opus 5.6 et Sonnet 5.6. Pour
qu'un modèle nouveau n'attende plus une version du socle, l'installeur
pose aussi la clé générale `autoCompactWindow = 1000000`, que Claude Code
borne à la fenêtre du modèle. Une fenêtre que le projet a choisie, générale
ou d'un modèle, se garde, et l'installeur la nomme ; sous une fenêtre
générale du projet, il n'ajoute aucun modèle, qui l'emporterait sur elle.

À faire : `.claude/settings.json`, fichier protégé, change à cette mise
à jour : le compter parmi les fichiers protégés que l'humain approuve.

## 2026-12-21-k — Le skill `socle-request` dit comment faire entrer un fichier protégé que l'humain a commité lui-même

Rien ne disait à l'agent dans quel ordre s'y prendre : fusionner d'abord la
branche de l'humain bute sur le hook avant commit, et le fichier indexé ne
se restaure plus une fois cité par la demande. Le skill dit maintenant le
chemin, sur la branche de l'agent, jamais dans une copie détachée : la
demande posée par `--protected --from origin/<sa branche>`, commitée et
poussée ; la réponse consignée, commitée et poussée ; puis `git merge
--no-edit origin/<sa branche>`.

À faire : rien ; le skill sert la prochaine fois que l'humain commite
lui-même un fichier protégé.

## 2026-12-21-j — La demande d'approbation lit les fichiers protégés que l'humain a commités lui-même sur une branche

`socle new request "<décision>" --protected` ne voyait que les changements
non commités : un fichier protégé que l'humain avait commité depuis
l'éditeur web de GitHub, sur une branche à lui, obligeait à écrire sa ligne
d'empreinte à la main. `--from <ref>`, une branche ou un commit, liste
maintenant les fichiers protégés que fusionner cette référence apporterait,
chacun avec son empreinte là-bas, celle que la CI attendra après la fusion ;
un fichier qu'elle supprime y a son mot. Ce que la branche par défaut a déjà
ne se liste pas. Une référence inconnue, ou qui ne change aucun fichier
protégé, est refusée, comme un fichier changé aussi sur la branche de
l'agent, qui n'aurait pas cette empreinte une fois fusionné.

À faire : rien ; l'option sert la prochaine fois que l'humain commite
lui-même un fichier protégé.

## 2026-12-21-i — Une passation programmée se récrit sans relire les fenêtres tant que son départ est à venir

Un commit nécessaire après une passation programmée la fait récrire dans
ce même commit, et `socle handoff write --scheduled` exigeait chaque fois
`--usage`, l'utilisation des deux fenêtres à relire, même quand seul
« ce qui attend » changeait. Sans `--usage`, `--cost` ni `--start`, la
commande garde maintenant le départ de la passation programmée de la
même branche tant qu'il est à venir, avec son utilisation, son coût et
son plafond : seuls « ce qui attend », la chaîne et l'heure d'écriture
changent, et la tâche programmée, déjà à cette heure, n'a pas à bouger.
Départ passé, autre branche ou passation non programmée : `--usage` reste
exigé. Le skill `socle-handoff` le dit.

À faire : rien ; la prochaine récriture d'une passation programmée peut
omettre `--usage`.

## 2026-12-21-h — La session programmée se crée toujours sur la branche par défaut

Le skill `socle-handoff` créait la session programmée sur la branche de
travail, ou sur la branche par défaut quand la fusion l'avait supprimée.
Une fusion par l'agent faite après la création supprimait aussi cette
branche : la session serait partie sur une branche disparue, et la chaîne
se serait rompue sans que rien le dise. Le skill dit maintenant
`source_revision` la branche par défaut, toujours, qui ne disparaît pas ;
la garde place de toute façon la session neuve sur la référence de la
passation, la branche de travail tant qu'elle la porte, la branche par
défaut une fois la pull request fusionnée.

À faire : rien ; la prochaine passation programmée suit le skill.

## 2026-12-21-g — L'état prévient d'une mémoire canonique ou de consignes que leur entrée suivante ferait déborder

Le refus de `memoire.budgets` tombait sans prévenir, au commit du fait ou
de la consigne de trop. L'état dit maintenant, avec ce qui demande
d'agir, la mémoire canonique ou le fichier des consignes, public comme
privé quand il se lit, que son entrée suivante ferait dépasser son
budget : sa taille, son budget, l'entrée suivante estimée à la plus
longue de ses cinq dernières, et sa voie. Pour les faits : archiver dans
le journal ceux qui ne servent plus, ou demander à l'humain un budget plus
grand. Pour les consignes, dont le texte ne se resserre pas : ranger les
levées par `socle archive`, sinon demander un budget plus grand, ou de
lever celles qui ne valent plus.

À faire : si l'état le dit au démarrage, suivre la voie qu'il donne
avant la prochaine entrée de la couche ; relever un budget passe par une
demande.

## 2026-12-21-f — La part calculée de la revue de cap dit ce qui reste ouvert, et voit les besoins passés par la réserve

Le dossier écrivait « entrées ouvertes : N » pour tout ce qui s'était
ouvert pendant la fenêtre, même clos depuis : à la première revue d'un
projet, le nombre se lisait comme le backlog ouvert d'aujourd'hui. Une
ligne le suit désormais, « dont encore ouvertes aujourd'hui ». La réserve
ne se comparait qu'entre les deux bouts de la fenêtre : un besoin entré
puis sorti entre eux ne comptait nulle part, et à la première revue,
comparée à une mémoire vide, rien n'en sortait jamais. Les besoins dont
un fichier du backlog a porté le champ `réserve` dans un commit de la
fenêtre comptent maintenant parmi les entrés et les sortis.

À faire : rien ; la prochaine revue de cap lit ces lignes.

## 2026-12-21-e — Le dossier de la revue de cap mène aux consignes en vigueur, où l'humain écrit souvent le but

Les sources du but, dans le dossier de la revue de cap, étaient le
fichier d'instructions, la mémoire canonique, les jalons ouverts et les
archives : jamais les consignes, alors que l'humain y dicte souvent le
but du projet, mot pour mot. Le relecteur ne le recevait que si une
entrée propre de l'adaptateur le citait. Le fichier des consignes y
figure désormais, dès qu'une consigne est en vigueur.

À faire : rien ; la prochaine revue de cap le lit.

## 2026-12-21-d — Une session que la reprise garderait pour du travail non poussé se juge d'abord sur son dernier message

La reprise gardait toute session finie qui avait du travail non poussé :
l'archiver aurait perdu ce travail avec son conteneur. Mais ce travail
avait parfois été remis à une autre session, qui l'avait livré ; garder
la session ne protégeait alors plus rien, et elle restait dans la liste
de l'humain. L'étape qui passe les sessions à ✅ lit d'abord le dernier
message d'une telle session, comme une donnée : s'il dit ce travail
remis à une autre session, et que le lot qui le portait est clos depuis,
elle s'archive comme les autres. Sinon, le récap dit, pour chacune, ce
que ce message dit du travail qui reste, pour que l'humain décide sans
aller le lire.

À faire : rien ; la prochaine reprise applique l'étape.

## 2026-12-21-c — Le dossier de la revue de cap porte les entrées propres au projet, que déclare son adaptateur

Le dossier de la revue de cap ne portait que ce qui se calcule pour tout
projet, le mouvement du backlog : rien des mesures de son domaine, la
force d'un moteur de jeu ou la précision d'un modèle, qui disent s'il
approche son but.
L'adaptateur peut désormais les déclarer, une table
`[[direction_review.inputs]]` par entrée : `title`, `about`, ce qu'elle
mesure et comment la lire contre le but, puis `command`, une commande qui
lit des mesures déjà faites, dont la sortie entre au dossier (4 000
octets au plus, 60 secondes de délai par défaut, réglable par `timeout`),
ou `path`, un fichier que le relecteur lit lui-même. Le dossier les donne
dans une section « Les entrées propres au projet », après « Le but
écrit » ; une entrée mal formée y paraît comme telle, sans se lancer.
Sans entrée déclarée, le dossier est inchangé. La spécification des
adaptateurs le détaille, section « Les entrées de la revue de cap ».

À faire : rien ; l'humain seul peut déclarer des entrées, dans
l'adaptateur, qui devient alors une copie adaptée que les mises à jour
gardent.

## 2026-12-21-b — La reprise archive aussi les sessions finies du projet que sa chaîne n'atteint pas

La reprise archivait les sessions finies en remontant sa chaîne, de
créatrice en créatrice, et depuis la session qui avait écrit la
passation. Quand cette remontée cassait, une session introuvable ou
ouverte par l'humain, les sessions plus anciennes restaient dans la
liste de l'humain : l'étape qui les passe à ✅ ne les archivait pas.
Elle les archive désormais, celles qu'elle renomme et celles du projet
déjà à ✅, aux mêmes conditions (elles ne travaillent pas, aucune tâche
programmée ne les vise) et sans travail non poussé ; le récap nomme
celles qu'elle garde pour du travail non poussé, que l'humain seul
décide d'archiver.

À faire : rien ; la prochaine reprise applique l'étape.

## 2026-12-21-a — Avant de finir un tour sur l'attente de la réponse de l'humain, la session prépare sa passation

Une session qui finissait son tour en attendant la réponse de l'humain,
à une demande ou à une question, ne laissait aucune passation : il ne
pouvait répondre que dans elle, lourde de son contexte. Le skill
`socle-request` le dit dans une section nouvelle, « Attendre la
réponse » : la passation s'écrit avant cette attente, sans
`--scheduled`, puisqu'elle n'a pas d'heure, et le récap dit à l'humain
de répondre dans la session même ou dans une session neuve, en y
écrivant « reprends » puis sa réponse. S'il répond dans la session même,
elle retire la passation à son premier commit et continue. Les skills
`socle-batch` (« Changer de session ») et `socle-handoff` (« Le moment »)
nomment l'attente ; pour leur garder leur marge, deux phrases qu'un
autre texte dit déjà en sortent : le lot qui ne part qu'une fois ses
bloquants corrigés (le skill `socle-review`), et le lot trop gros pour
une fenêtre entière (la commande le refuse en le disant).

À faire : rien ; les skills sont rafraîchis par la mise à jour.

## 2026-12-20-h — La revue de cap : tous les cinq lots clos, un relecteur sans contexte juge si le projet va vers son but

Le suivi du backlog dit si les tâches avancent, pas si elles servent le
but du projet. Un skill nouveau, `socle-direction-review`, que pose
l'installeur, tient la revue de cap : un relecteur sans contexte reçoit
son dossier (`socle direction` : la fenêtre depuis la dernière revue,
ce qui a changé depuis dans le backlog, les fichiers où le projet écrit
son but, les commandes du reste), juge si
l'effort va vers ce but, et le fond, puis rend au plus trois suggestions,
preuves à l'appui, que l'humain retient ou écarte. L'entrée du journal de
la revue porte le champ `revue-de-cap` (`direction-review`), le plus haut
lot du backlog ; l'état compte les lots clos au-delà, et dit la revue due
au rythme de `[direction_review] every_batches` des garde-fous, 5 par
défaut. Sans aucune revue au journal, tous les lots clos comptent : un
projet qui en a déjà cinq la voit due dès la mise à jour. Le relever
exige une demande validée.

À faire : quand l'état dit la revue de cap due, la tenir, à la clôture du
lot, par le skill `socle-direction-review`, avant d'annoncer le suivant.
Un projet qui tenait déjà une revue de cap à lui consigne d'abord au
journal la dernière, avec le champ `revue-de-cap` du plus haut lot de
l'époque : le compte part de là.

## 2026-12-20-g — La feuille de route collée dans la conversation vient dans un bloc marqué `diff`, sans coupure, qu'un téléphone fait défiler

Sur un téléphone, l'application recoupait vers 34 caractères le bloc de
code marqué `text` où l'agent colle la feuille de route ; elle fait
défiler un bloc marqué `diff`. La sortie de `socle roadmap --format
markdown`, que l'agent colle dans la conversation et que la CI met dans
son résumé, vient donc dans un bloc marqué `diff`, chaque entrée sur sa
ligne, sans coupure ; les besoins d'un jalon y restent à 3 espaces, sous
le crochet de son compte. Aucune ligne n'y commence par une marque que
le rendu `diff` colore. Le rendu du terminal garde ses 48 caractères. La
fin de tour reconnaît la sortie collée sans coupure ou coupée à 48, mais
plus celle coupée à 34.

À faire : rien.

## 2026-12-20-f — La feuille de route collée dans la conversation passe à la ligne à 34 caractères, chaque suite sous sa colonne

Sur un téléphone, l'application ne fait pas défiler le bloc de code où
l'agent colle la feuille de route : elle coupe chaque ligne vers 34
caractères, et sa suite repart tout à gauche, sous le numéro ou la
marque. La sortie de `socle roadmap --format markdown`, que l'agent colle
dans la conversation et que la CI met dans son résumé, passe donc
elle-même à la ligne à 34 caractères, chaque suite sous sa colonne ; les
besoins d'un jalon y viennent à 3 espaces, sous le crochet de son compte,
au lieu de s'aligner sous son titre. Les marques ▶ et ✓, qu'un téléphone
dessine plus larges qu'un caractère, comptent pour deux. L'en-tête reste
sur sa ligne. Le rendu du terminal garde ses 48 caractères. La fin de
tour reconnaît la sortie collée coupée à 34 ou à 48, mais plus celle qui
ne passait pas à la ligne.

À faire : rien.

## 2026-12-20-e — La fin de tour rappelle le lien d'une branche à supprimer et d'un fichier que « Pour toi » nomme ; `socle url --edit` donne la page de modification

Le récap de l'agent donnait à l'humain une branche à supprimer sans la
page des branches du dépôt, ou un fichier à régler sans son lien :
l'humain les cherchait sur GitHub. Le contrôle des liens de la fin de
tour signale désormais, dans la partie « Pour toi » du dernier message,
une branche donnée à supprimer sans la page des branches
(`<dépôt>/branches`), qu'il donne, et un fichier suivi nommé sans une
adresse qui porte son chemin. Comme les autres constats de liens, ils ne
relancent pas le tour : l'humain les lit, et l'agent les reçoit au
premier appel d'outil suivant. `socle url --edit <chemin>` donne la page
de modification d'un fichier sur la branche par défaut,
`<dépôt>/edit/<branche>/<chemin>`, et refuse un fichier qu'elle n'a pas.

À faire : rien.

## 2026-12-20-d — La passation programmée ne bloque plus sur un lot qui n'attend que sa livraison

`socle handoff write --scheduled` refusait de programmer la session
suivante quand le prochain lot n'avait aucune tâche prête, même quand
toutes ses tâches étaient closes et qu'il n'attendait plus que sa revue
et sa livraison, ou qu'une tâche était prête hors de lui. À l'inverse,
sans lot, une tâche prête pour l'humain (`pour : humain`) suffisait à la
faire partir. La borne compte désormais ce que l'agent mène sans
l'humain : une tâche du lot à reprendre, le lot dont tout ce qu'il
attend est clos, ou une tâche prête hors de lui qui ne revient pas à
l'humain. Le message du refus ne change pas.

À faire : rien.

## 2026-12-20-c — Sous la fusion par l'agent, la session qui reprend sur la branche d'une autre fusionne sa propre pull request, qui porte celle de l'autre

Quand la passation est sur la branche d'une autre session et que la
politique permet la fusion à l'agent, les étapes de la garde
(`socle handoff check`) disaient de fusionner d'abord la pull request de
l'autre « si l'outil GitHub de la session le peut », ce que le hook ne
laisse jamais faire en session cloud, puis renvoyaient la fusion à
l'humain. Elles disent désormais à la session d'ouvrir sa propre pull
request, qui porte les commits de l'autre, et de la fusionner aux
conditions de la fusion par l'agent ; GitHub tient alors l'autre pour
fusionnée. Le skill `socle-handoff` le redit. Sans la fusion par
l'agent, rien ne change.

À faire : rien.

## 2026-12-20-b — Une reprise que l'humain demande archive la chaîne qui a écrit la passation

Jusqu'ici, seule la session réveillée par sa passation programmée
archivait les sessions terminées de sa chaîne. Quand l'humain demande
lui-même la reprise, dans une session neuve, la garde de la passation
(`socle handoff check`) lit la session qui l'a écrite dans le trailer
`Claude-Session` de son commit, et ses étapes font archiver cette
session, si elle ne travaille pas et n'a rien de non poussé, puis ses
créatrices. Sans ce trailer, rien ne change.

À faire : rien.

## 2026-12-20-a — La feuille de route collée dans la conversation ne passe plus à la ligne

La sortie de `socle roadmap --format markdown`, que l'agent colle dans
la conversation et que la CI met dans son résumé, ne passe plus à la
ligne à 48 caractères : chaque entrée tient sur sa ligne, ses retraits
gardés, que l'application d'un téléphone fait défiler, au lieu de la
recouper une seconde fois sous un retrait. Le rendu du terminal garde sa
largeur. La fin de tour reconnaît la sortie collée, avec ou sans
retours à la ligne.

À faire : rien.

## 2026-12-19-d — Une passation ne programme plus une session au bout de la lignée de la plateforme

Chaque session que crée une passation programmée est un cran de plus
dans la lignée de la plateforme, bornée (`lineage` de `get_session` :
`depth`, `limit`, 8 ce jour-là). La session créée au bout de la lignée
ne pouvait ni armer ses réveils de reprise ni passer la main, et rien ne
le disait avant ; un message de l'humain, qui remet la chaîne à 0, ne
remet pas la lignée. Le skill `socle-handoff` en fait une borne : la
session dont la suivante serait au bout de la lignée ne programme rien,
et son récap dit de demander la reprise dans une session neuve, qui
repart à 0.

À faire : rien.

## 2026-12-19-b — Un arbitrage « pour l'instant » n'écarte plus seul un sujet, et « Pour toi » ne porte jamais une proposition que l'humain peut ignorer

Deux règles de plus dans la section du socle d'`AGENTS.md`. Un arbitrage
de l'humain posé « pour l'instant », ou sous une condition qu'il juge,
n'écarte pas seul un sujet qui revient : la question lui revient, au
lieu d'être tranchée par l'agent sur un ancien arbitrage. La ligne
`Pour toi :` du récap ne porte jamais une proposition que l'humain peut
ignorer ; ce que l'agent fera seul va sous `Ensuite :`. Pour garder la
taille de la section, trois précisions qu'un contrôle ou une autre règle
dit déjà en sortent : le contenu de l'en-tête `description` d'un skill,
le fait de la mémoire qui dit le choix d'une pull request par tâche, et
la tâche de priorité basse qu'un lot peut prendre.

À faire : rien ; la mise à jour repose la section.

## 2026-12-19-a — Un lien que l'humain ne pourra pas suivre ne relance plus le tour : l'agent le reçoit au tour suivant

La fin de tour relançait le tour pour tout lien du dernier message que
l'humain ne pourrait pas suivre (un chemin inexistant, un lien relatif, un
fichier pas encore poussé) et pour toute demande en attente citée sans
son lien : un tour entier relu pour un défaut de forme. Quand aucun autre
contrôle ne relance le tour, elle dit maintenant ces liens à l'humain
dans son message, les garde pour la session dans le dossier de trace
(`.socle/trace/liens/`, que git ignore), et le hook avant outil les rend
à l'agent, joints au résultat de son premier appel d'outil qui suit, une
fois, jamais à un sous-agent. L'agent les redonne corrigés dans sa
réponse. Quand un autre contrôle relance le tour, ils se joignent à sa
raison, comme avant. Aucun réglage de Claude Code ne change.

À faire : rien ; un constat de liens qui arrive joint au résultat d'un
outil se corrige dans la réponse suivante, sans redire le reste.

## 2026-12-16-l — Une passation programmée prend l'heure de départ que l'humain demande

`socle handoff write --scheduled` calculait toujours l'heure de départ :
quand l'humain demandait une autre heure (« après la remise à zéro »),
la passation et la garde disaient l'heure calculée, et l'agent
programmait la session à la main, à une autre. `--start <heure>`, en
secondes depuis 1970 ou en heure ISO, en UTC, écrit l'heure demandée
comme départ, sans calcul ; la garde l'imprime avec le nom de la
session à cette heure. Une heure passée est refusée. Le skill
`socle-handoff` le dit.

À faire : rien.

## 2026-12-16-k — Une branche gardée, contenue, sans commit sur un chemin tiers revient à l'humain

`[human] keep_branches` gardait une branche par son seul nom : une
branche d'une session du projet poussée sous le préfixe d'un autre
agent, déjà contenue dans la branche par défaut, ne revenait jamais à
l'humain comme supprimable. L'état la lui dit maintenant, quand le projet
déclare des chemins tiers (`[thirdparty] paths`) et qu'aucun commit
propre à la branche n'en touche ; une branche gardée qui en touche un
reste tue, et l'agent ne supprime jamais une branche gardée.

À faire : rien ; sans chemin tiers déclaré, une branche gardée reste tue.

## 2026-12-16-j — Deux jalons au même rang ne demandent plus leur ordre

Deux jalons auxquels l'humain avait donné le même rang, pour les mener
de front, restaient signalés comme rangés par leur numéro, dans l'état
(« en demander l'ordre à l'humain ») et dans la feuille de route. Un
même rang posé aux deux est un ordre donné : ils ne se signalent plus.
Deux jalons sans rang le sont toujours.

À faire : rien.

## 2026-12-16-i — Le contrat des demandes ne prend pour un trou que ceux du squelette

Le contrat des demandes prenait pour un trou du gabarit tout texte entre
chevrons qui contient une espace, comme « <le lot en cours> » écrit par
l'auteur, et un identifiant d'exemple comme `L-NNNN` pour un identifiant
à décrire dans « Éléments cités », quand un motif du projet le
reconnaissait. Il ne refuse plus qu'un trou des squelettes de
`socle new request` et des questions, en français ou en anglais, laissé
tel quel ; un identifiant dont les chiffres sont remplacés par une
lettre répétée n'a rien à décrire.

À faire : rien.

## 2026-12-16-h — Des rangs numérotés dans un bloc de code ne recopient pas la feuille de route

La fin de tour prenait pour la feuille de route recopiée les lignes de
rang numérotées d'un bloc de code, un texte à copier dont les constats
numérotés nommaient trois jalons, et exigeait de coller la feuille de
route. Elle ne lit plus ces lignes que hors des blocs de code ; hors
d'un bloc, trois étapes nommées sur des rangs numérotés restent
refusées, comme une ligne qui porte un compte d'avancement.

À faire : rien.

## 2026-12-16-g — Les fichiers protégés en attente d'une demande se disent en une ligne

Pendant l'attente d'une demande des fichiers protégés, chaque commit et
chaque push imprimaient une ligne par fichier en attente, une quarantaine
après une mise à jour du socle, sous lesquelles le vrai refus se
cherchait. `protege.fichiers` les dit maintenant en une ligne par
demande : leur nombre, la demande et le premier d'entre eux ; leur liste
reste dans la demande. Un autre refus reste dit à sa ligne.

À faire : rien.

## 2026-12-16-f — Un commit que garde une étiquette cite/* de l'origine est retrouvé

Dans une session cloud, `memoire.references` refusait un commit que seule
une étiquette `cite/*` de l'origine garde : le clone ne récupère pas ces
étiquettes, et le contrôle ne récupérait que les têtes de pull requests.
Il récupère maintenant aussi les étiquettes `cite/*` de l'origine avant
de dire un commit absent ; un commit que rien ne garde reste refusé.

À faire : rien.

## 2026-12-16-e — Le hook refuse une attente lancée au premier plan

Une boucle d'attente lancée au premier plan, sur une CI, un run ou un
fichier, retenait un message de l'humain tout le temps qu'elle durait.
Le hook avant outil refuse maintenant une boucle `while`, `until`, `for`
ou `select` qui dort au moins 20 secondes écrites en nombre, `gh run
watch` et `gh pr checks --watch`, lancés au premier plan ; il dit de les
relancer en arrière-plan, ou de suivre leur condition par l'outil
`Monitor`, puis de rendre la main. La même commande en arrière-plan, une
boucle de reprise courte et une boucle d'un délai calculé passent. Les
skills `socle-batch` et `socle-handoff` disent d'attendre en
arrière-plan, la main rendue.

À faire : rien.

## 2026-12-16-d — Un message relayé de l'humain remet la chaîne à 0

La chaîne des sessions programmées ne comptait qu'un message que
l'humain écrivait dans la session elle-même : sa réponse donnée dans la
session d'avant, et relayée par elle, laissait la session croire la
borne atteinte, et la suite n'était pas programmée. Le skill
`socle-handoff` et l'étape « Chaîne » de la garde comptent maintenant
aussi un message de l'humain relayé mot pour mot par une autre session,
ou écrit dans la session d'avant depuis la passation.

À faire : rien.

## 2026-12-16-c — Une demande s'écrit d'un bloc

Le hook juge une demande entière à chaque écriture : remplie section par
section, elle était refusée tant qu'une autre gardait son gabarit. Le
skill `socle-request` dit maintenant de remplir ses huit champs d'un
bloc, toutes les sections à la fois.

À faire : rien.

## 2026-12-16-b — Une session hors lot se nomme sans le lot en cours

`socle session-title` mettait dans le nom d'une session le lot en cours,
même mené par une autre session, et rien ne nommait une session hors
lot. `--batch none` nomme maintenant une session sans lot ni sujet de
lot ; le skill `socle-update` fait nommer ainsi la session d'une mise à
jour du socle, en session cloud, une fois l'installeur passé.

À faire : rien.

## 2026-12-16-a — La mise à jour du socle devant la pull request d'une autre session

Le skill `socle-update` faisait partir la mise à jour de la branche de la
pull request ouverte, quelle qu'elle soit ; celle d'une autre session,
sur la branche de laquelle un agent cloud ne peut pas pousser, l'arrêtait
en chemin. Il distingue maintenant la pull request de la session, ou
celle que sa passation a faite sienne, de celle d'une autre : devant
celle-ci, l'agent pose d'emblée la question à l'humain, la fusionner
d'abord ou ouvrir une pull request pour la seule mise à jour, sur une
branche neuve depuis la branche par défaut.

À faire : rien.

## 2026-12-15-e — Le skill socle-update mène la mise à jour du socle

Mettre à jour le socle demandait un prompt écrit pour le projet, qui
redisait les étapes et les notes de version. Le socle pose un skill de
plus, `socle-update`, que l'agent charge quand l'humain demande de
mettre à jour le socle : la marche à suivre, la même pour tout projet,
du clone du dépôt public à la pull request et son compte rendu, sans
redire aucune note, que l'installeur imprime. La section du socle
d'`AGENTS.md` le nomme, et le guide donne la phrase à dire.

À faire : rien ; la prochaine mise à jour se demande par « mets à jour
le socle ».

## 2026-12-15-d — La reprise passe à ✅ les sessions finies du projet

Une session cloud qui finit en attendant l'humain garde ✋ dans son nom,
ou ▶️, même après qu'une session suivante a repris le projet : aucune ne
le corrigeait. Quand l'adresse du dépôt se déduit (`[human] repo_url` de
la politique, sinon le dépôt `origin`), la garde d'une reprise acceptée
imprime une étape de plus : en session cloud, passer à ✅, parmi les
dix sessions les plus récentes du compte, celles dont le nom commence
par ✋ ou ▶️ et porte le dépôt, autres qu'elle-même, non archivées, qui
ne travaillent pas, celles qui attendent l'humain comprises, qu'aucune
tâche programmée ne vise, chacune une fois l'adresse lue dans ses
sources ; le reste du nom ne change pas. Dix suffisent : cent sessions
listées coûtaient environ 18 600 jetons à chaque reprise ; une session
finie plus ancienne garde son signe.

À faire : rien ; la garde le dit à la prochaine reprise.

## 2026-12-15-c — La session cloud se nomme dès son premier tour

Le skill `socle-resume` faisait nommer la session à la fin de chaque
tour qui agit : un premier tour long restait sans nom tant qu'il durait,
et un tour que l'humain interrompt ne la nommait jamais. Le premier tour
qui agit la nomme désormais dès sa première action, statut ▶️
(`socle session-title running "<sujet>"`) ; chaque tour qui agit la
renomme encore en finissant, son statut, son lot ou son sujet changés.

À faire : rien ; la mise à jour remet le skill.

## 2026-12-15-b — La fin de tour dit quand changer de session paie

Une session dont le contexte a beaucoup grandi relit tout à chaque appel,
et rien ne disait sa taille : chez un projet, une session à plus de
395 000 jetons a traité sur place un nouveau tour de retours. La fin de
tour lit désormais, dans la transcription, le contexte du premier et du
dernier appel ; quand un tour de travail de 40 appels y relirait plus
qu'une session neuve, ce qu'elle relirait pour reprendre déduit, au-delà
des 5 millions de jetons de la passation et de la reprise, elle le dit à
l'humain à chaque tour, et une fois par session à l'agent, sans lui faire
redire son récap. Le skill `socle-batch` dit le même critère au début
d'un tour qui reprend un lot ouvert sur un message de l'humain ; trois
de ses indications passent ailleurs sans changer : la commande qui
répare un identifiant pris deux fois, au refus du contrôle de la
mémoire ; le `utilization` des fenêtres, à l'aide de `--usage` ; la
raison de lire le contexte dans la transcription, au guide.

À faire : rien ; la mise à jour remet le skill.

## 2026-12-15-a — La fin de tour refuse un message écrit surtout dans une autre langue que celle du projet

La section du socle veut les messages et les récaps dans la langue du
projet, même quand l'outil relance dans une autre ; chez un projet, un
agent a écrit plusieurs récaps en anglais, seules leurs lignes « Pour
toi » et « Ensuite » en français, et la fin de tour les laissait passer.
Elle juge désormais la langue de la prose du dernier message, hors des
blocs de code, du code en ligne, des citations et des liens, à ses mots
outils, au-delà d'une vingtaine : écrite surtout dans une autre langue,
elle refuse une fois, et demande de redire le message en entier dans la
langue du projet. Un message court, ou fait surtout de code et de
citations, passe comme avant.

À faire : rien.

## 2026-12-14-k — La session réveillée par sa passation programmée archive les sessions finies de sa chaîne

Chaque passation programmée crée une session neuve, et personne
n'archivait les anciennes : la liste des sessions de l'humain
s'allongeait de toutes. L'étape « Chaîne » de la reprise, que la garde
imprime, fait désormais archiver à la session réveillée par la tâche
programmée les sessions terminées de sa chaîne, de créatrice en
créatrice jusqu'à la première déjà archivée, en sautant celles qui
travaillent, attendent l'humain, ont du travail non poussé ou qu'une
tâche programmée vise ; elle
se garde, et le récap les nomme.

À faire : rien.

## 2026-12-14-j — La façon d'arrêter la session programmée va sous « Ensuite », jamais sous « Pour toi »

`socle-handoff` faisait donner, dans le récap, le lien de la session
programmée, son heure et comment l'arrêter, sans dire où : des récaps
la rangeaient sous « Pour toi », comme un geste à faire. L'étape 3 de
« Programmer » dit désormais que `Ensuite :` les donne, jamais
`Pour toi :`.

À faire : rien.

## 2026-12-14-i — La session que crée une passation programmée ne rend plus compte à sa créatrice

La plateforme fait rendre compte à sa créatrice toute session créée par
`create_session`, sauf avis contraire : après une passation, la
créatrice a fini, et ce message la réveillait pour rien, son contexte
entier relu, quelque 4 dollars au prix public à chaque passation dans
un projet mesuré. La garde d'une passation programmée imprime désormais, après le
nom de la session à créer, `consigne :` le texte que `socle-handoff`
lui passe en `append_system_prompt` : ne pas rendre compte, son travail
se lisant dans la mémoire et dans son récap.

À faire : rien.

## 2026-12-14-h — Le nom d'une session cloud dit son statut, son heure, son dépôt, son lot et son sujet

Parmi les sessions de l'humain, qui mêlent plusieurs dépôts, le nom
d'une session programmée ne changeait plus après sa création, et celles
qu'il ouvre s'appelaient « Reprends ». `python3 .socle/socle
session-title <statut> [sujet]` calcule désormais le nom
`<statut> <JJ/MM HHhMM> · <dépôt> · <lot> · <sujet>` : quatre statuts,
ce que l'humain doit faire (⏳ `scheduled`, ▶️ `running`, ✋ `yours`,
✅ `done`, avec `--next` pour `→ <heure>` d'une suite programmée), l'heure
de départ de la session lue dans sa transcription, le lot en cours, ou
le dernier clos depuis ce départ, et son sujet. La garde d'une passation programmée imprime le nom ⏳ de la
session à créer (`titre :`), que `socle-handoff` passe à
`create_session` ; `socle-resume` fait nommer la session à la fin de
chaque tour qui agit. L'heure se lit dans le fuseau de
`[sessions] timezone` des garde-fous, un réglage libre ; sans lui, celui
de la machine, UTC dans une session cloud.

À faire : écrire dans `.socle/guardrails.toml` la section `[sessions]`,
avec `timezone` réglé au fuseau de l'humain, un nom IANA
(`timezone = "Europe/Paris"`, par exemple), s'il est connu ; sinon, le
lui demander.

## 2026-12-14-g — La mise à jour et l'état disent la dernière note de version de la copie du moteur

La version du moteur ne bouge pas d'une distribution à l'autre tant que
le socle est en chantier : une mise à jour qui apportait vingt-huit notes
s'annonçait par la même version des deux côtés de sa flèche. La ligne de la mise à jour nomme
désormais, à côté de chaque version, la dernière note de version de la
copie d'avant et celle de la nouvelle (« sans notes de version » pour une
copie qui n'en avait pas), et `socle state` dit, sur sa ligne « moteur »,
la version et la dernière note de la copie en place.

À faire : rien.

## 2026-12-14-f — La demande qui approuve une mise à jour reçoit ses lignes d'empreinte d'une option

La demande qui approuve les fichiers protégés d'une mise à jour, en
session cloud où l'humain n'a pas de terminal pour `socle approve`, se
remplissait à la main : une ligne par fichier, son chemin et son
empreinte, extraits de `socle check`. `python3 .socle/socle new request
"<décision>" --protected` les écrit désormais dans « Éléments cités »,
une par fichier protégé changé depuis le dernier commit que rien ne
valide, avec l'empreinte que le contrôle attend, ou le mot « supprimé ».
Sans fichier à approuver, la commande refuse sans rien écrire. Le skill
`socle-request` et le guide le disent, et l'étape de « Et maintenant »
qui dit l'approbation en session cloud nomme l'option, puis dit ses trois
cas chacun sur son sous-point : la branche par défaut qui exige la CI du
socle, celle qui ne l'exige pas, la session qui a dû ajouter le dépôt du
socle.

À faire : rien.

## 2026-12-14-e — Le hook avant push ne lance plus les étapes de l'adaptateur pour une plage qui ne change que la mémoire

Le hook avant push lançait les étapes rapides de l'adaptateur à chaque
push, même quand ce qui partait ne changeait que la mémoire : des
minutes de compilation et de tests pour le seul retrait d'une passation,
ou pour la demande d'une mise à jour. Quand chaque commit de la plage
qui part ne change que des fichiers de la mémoire, qu'elles ne lisent
pas, il ne les lance plus et le dit d'une ligne : le code qui part est
celui que la branche distante porte déjà, ou, pour une branche neuve,
la base et les autres branches de l'origine : une session cloud part
sa branche de celle de la session d'avant. Un commit qui change aussi un autre fichier, ou une fusion qui en
change un, les fait lancer comme avant. Les contrôles du socle s'y
jugent comme avant, et la CI refait tout.

À faire : rien.

## 2026-12-14-d — La garde ne refuse plus la reprise d'un clone en retard sur sa branche dont la passation a été réécrite

Un clone resté sur un commit ancien de sa branche, sa passation poussée
puis réécrite depuis sur l'origine par `socle handoff write`, voyait la
garde refuser sa reprise : « la passation de ce clone, écrite à …, n'est
pas poussée », alors que rien n'était à pousser. La passation du clone
compte désormais pour poussée aussi quand le commit qui l'a écrite est
sur une branche de l'origine, et la garde juge la passation la plus
récente de l'origine. Une passation qu'aucune branche de l'origine ne
porte reste refusée, de même qu'un commit local après elle.

À faire : rien.

## 2026-12-14-c — L'état donne à supprimer une branche dont le contenu est déjà dans la branche par défaut

Une branche dont les commits manquent à la branche par défaut, mais dont
chaque fichier changé y est déjà, identique, arrivé par un autre commit
(une fusion par squash, un commit refait), ne revenait à l'humain
qu'après sept jours, comme inactive, « à livrer ou à supprimer » : à lui
de vérifier que rien ne s'y perdait. L'état la donne désormais à
supprimer tout de suite, en disant que seuls ses commits propres se
perdent avec elle ; une branche dont la mémoire cite un commit qu'elle
seule garde reste à examiner. `socle prune-branches` ne la supprime pas :
la suppression par l'agent reste jugée sur les commits.

À faire : rien.

## 2026-12-14-b — Une branche que l'origine refuse de supprimer ne revient qu'une fois à l'humain

En session cloud, l'origine refuse à `socle prune-branches` la
suppression de la branche de la session d'avant ; l'état la donne alors
à l'humain. La section du socle d'`AGENTS.md` demandait en plus un
besoin `pour : humain` pour cette action : « ce qui revient à l'humain »
en comptait deux pour un seul geste. La ligne que `socle prune-branches`
imprime pour une branche refusée dit désormais qu'aucun besoin `pour :
humain` n'est à écrire, l'état la donnant déjà à l'humain. La raison
gardée du refus perd la ligne de négociation de git (« fatal:
--negotiate-only needs one or more --negotiation-tip=* »), qui ne disait
rien du refus.

À faire : un besoin `pour : humain` ouvert qui ne demande que de
supprimer une branche que l'état donne déjà à supprimer se clôt
(`python3 .socle/socle close <ID>`).

## 2026-12-14-a — Le contrôle des liens retire le paramètre d'un lien relatif

Un lien relatif suivi d'un paramètre (`image.gif?v=de0fc1f5`, pour
qu'une image change d'adresse avec son contenu) était tenu pour mort par
`memoire.references`, le fichier existant : le contrôle cherchait un
fichier nommé avec le paramètre. Il le retire désormais, comme l'ancre ;
un `?` du nom d'un fichier s'écrit `%3F`.

À faire : rien.

## 2026-12-07-p — L'installeur pose la fenêtre de compactage automatique entière de chaque modèle à 1M

Claude Code borne par défaut le contexte d'une session à 400 000 jetons
et la compacte avant : dans un projet équipé, au milieu d'un lot, où un
résumé perd ce que la mémoire n'a pas encore reçu. L'installeur pose
désormais dans `.claude/settings.json`, pour chaque modèle à 1M que les
sessions emploient, modèles de repli compris (Claude Fable 5.2, Opus
5.5 et 5, Sonnet 5.5 et 5, Haiku 5.5),
`modelSettings.<modèle>.autoCompactWindow = 1000000`, sans toucher aux
autres réglages. Une fenêtre que le projet a choisie lui-même se garde,
et l'installeur la nomme. Le fichier ne se réécrit plus quand son
contenu ne change pas : sa forme reste celle de l'humain. La liste des
modèles suit chaque version du socle.

À faire : `.claude/settings.json`, fichier protégé, change à cette mise
à jour : le compter parmi les fichiers protégés que l'humain approuve.
Si l'installeur dit que le projet règle lui-même la fenêtre de
compactage, le dire à l'humain : une session y compacte avant la
fenêtre entière de son modèle, et lui seul change ce réglage.

## 2026-12-07-o — Un sous-agent qu'une interruption de l'humain a arrêté se relance sans le lui demander

Quand l'humain interrompt un tour pour répondre, les sous-agents lancés
en arrière-plan s'arrêtent avec lui, et l'agent demandait s'il devait
les relancer. Le skill `socle-batch` le dit désormais : un sous-agent
ainsi arrêté se poursuit par un message, ou se relance, sans le
demander, car interrompre pour répondre n'arrête pas le travail, qui
reste dû ; seul un « arrête » de l'humain l'abandonne.

À faire : rien ; le skill `socle-batch` remis par l'installeur le dit.

## 2026-12-07-n — `socle consumption` imprime ses refus et ses fenêtres closes à zéro

La commande taisait les lignes « refus PreToolUse » et « refus Stop »
d'un jour sans refus, et la table des fenêtres de cinq heures closes par
un refus quand aucune ne l'avait été : une mesure qui les lisait ne
savait pas si leur absence valait zéro. Chaque mesure se lit désormais,
zéro compris : chaque jour lu porte une ligne par nature connue de ce
que le socle injecte, ses deux refus compris, et son nombre de
sous-agents à la fois ; la table des fenêtres closes s'imprime toujours,
« Aucune sur la période lue. » sous son titre quand elle est vide ; la
sortie entière du hook de démarrage, le dossier de revue et les messages
tapés pendant une limite disent aussi leur absence.

À faire : rien.

## 2026-12-07-m — `tests.attendus` ne compte plus la documentation d'un test parmi ses valeurs changées

Le contrôle avertissait qu'une valeur avait changé hors des assertions,
et que la changer exigeait une validation humaine, quand seule la
documentation qui ouvre le corps d'un test changeait : la chaîne seule
sur la première ligne de son corps, quand l'adaptateur ne l'ôtait pas
déjà comme un commentaire de bloc (une chaîne entre `"`, par exemple,
ou entre triples guillemets avec un adaptateur Python sans
`block_comment`). Cette documentation n'affirme rien : elle ne compte
plus. Tout autre littéral du test compte comme avant.

À faire : rien.

## 2026-12-07-l — La section du socle d'`AGENTS.md` renvoie la passation reprise aux étapes de sa garde

La section disait qu'une session partie d'une passation que sa garde
accepte continue sur la pull request ouverte de la session d'avant, qui
devient la sienne. Sur la branche d'une autre session, où elle ne pousse
pas, la garde dit autre chose : fusionner d'abord cette pull request, ou
attendre sa fusion, ou, sans pull request ouverte, ouvrir la sienne. La
section renvoie désormais aux étapes de la garde, qui disent quelle pull
request devient la sienne.

À faire : rien ; l'installeur met à jour la section du socle d'`AGENTS.md`.

## 2026-12-07-k — La session enchaîne le lot suivant ou range selon sa taille, et non plus sous 150 000 jetons de contexte

Le skill `socle-batch` et le guide faisaient enchaîner le lot suivant
tant que la conversation restait sous 150 000 jetons de contexte. Le
seuil ne tenait pas compte de la taille du lot : un petit lot coûte
moins à mener dans un long contexte que la reprise d'une session neuve,
et un gros lot, plus. La session enchaîne désormais tant que
(C − B) × N reste sous 5 millions de jetons : C, le contexte de sa
conversation, lu sous Claude Code dans la transcription de la session ;
B, celui où elle a commencé son premier lot ; N, le nombre d'appels du
modèle estimé du lot suivant. La clôture d'un lot note ce nombre, sur
lequel le suivant s'estime.

À faire : rien ; la copie protégée du skill se met à jour avec l'installeur.

## 2026-12-07-j — `verify --fast` juge aussi la plage que le push enverra

Le hook avant push juge, en plus du travail contre la branche par
défaut, la plage qui part depuis le commit de la branche distante. La
vérification rapide ne la jugeait pas : un contrôle qui compare à une
base (une entrée du journal poussée puis retouchée, une consigne citée
sans empreinte dans un commit déjà poussé) passait `verify --fast` et se
voyait refuser au push, après le commit. `verify --fast` juge désormais
aussi cette plage, depuis la branche homonyme d'`origin` jusqu'à l'arbre
de travail : le refus se voit avant le commit qui le porterait.

À faire : rien.

## 2026-12-07-i — Sur la branche d'une autre session sans pull request ouverte, la reprise ouvre la sienne

Quand la passation est portée par la branche d'une autre session, la
garde acceptée disait de ne pas ouvrir de pull request avant la fusion
de celle de l'autre branche, que « Pour toi » demandait à l'humain. Sans
pull request ouverte sur cette branche, la session attendait une fusion
impossible. Les étapes de la garde, et le skill `socle-handoff`, disent
désormais les deux voies : l'autre branche a une pull request ouverte,
la session attend sa fusion ; elle n'en a pas, la session ouvre la
sienne, qui porte aussi les commits de l'autre branche, et lance
`prune-branches` après sa fusion.

À faire : rien.

## 2026-12-07-h — Une consigne rangée au journal ne fait plus refuser sa copie

`socle archive` range au journal une consigne levée avec son texte
exact. Quand ce texte, de plus de 200 caractères, venait d'une entrée
d'un autre fichier du journal, `docs.copie` refusait le rangement, sans
issue : le journal est en ajout seul. Au journal, les lignes citées
(`>`) d'une consigne rangée ne se jugent plus, comme dans le fichier
des consignes ; le reste de la consigne et du journal se juge comme
avant.

À faire : rien ; une consigne levée laissée dans les consignes pour ce
refus se range au prochain `socle archive`, à la clôture d'un lot.

## 2026-12-07-g — `socle new journal` garde la marge d'une entrée remplie

`socle new journal` posait l'entrée dans le fichier du mois tant que son
squelette et 2 000 octets y tenaient : l'entrée remplie le dépassait, et
le refus de budget venait au commit, sur une entrée déjà écrite. La marge
est désormais de 8 000 octets, le budget d'une entrée du backlog : sous
le budget de 80 000 octets que pose l'installeur, un fichier du journal
passe au suivant à un dixième de sa fin.

À faire : rien.

## 2026-12-07-f — Un jalon porte un rang ; deux jalons rangés par leur numéro se disent

Deux jalons qu'aucun `après` n'ordonnait se rangeaient par leur numéro,
sans le dire : la feuille de route montrait cet ordre comme décidé, et il
choisissait le prochain jalon. Un jalon porte désormais un rang, `rang :
1`, que l'humain pose : entre deux jalons qu'aucun `après` n'ordonne, le
plus petit rang passe d'abord, puis un jalon qui en a un, sans que l'un
bloque l'autre ; le prochain jalon et la feuille de route le suivent.
Deux jalons qui se suivent sans `après` ni rang entre eux, l'état et la
feuille de route disent qu'ils sont rangés par leur numéro.

À faire : rien ; quand l'état dit des jalons rangés par leur numéro,
l'agent en demande l'ordre à l'humain.

## 2026-12-07-e — La tâche prête dit son besoin

Une tâche prête s'affichait par son seul titre : on ne savait pas à quoi
elle servait. L'état ajoute à chaque ligne « tâche prête » son besoin
ouvert (« (besoin B-NNNN) », avant une priorité haute). Sans lot en
cours, la feuille de route la montre sous « Maintenant » comme une tâche
d'un lot : une ligne « besoin : » puis, en retrait, « prête : », suivie du
nombre des autres tâches prêtes de ce besoin.

À faire : rien.

## 2026-12-07-d — La fin de tour laisse passer les jalons nommés en prose

Sans la ligne de titre de la feuille de route, la fin de tour refusait
tout dernier message qui nommait trois de ses étapes, une réponse qui
recommandait un ordre de jalons comprise. Seules comptent désormais les
étapes nommées sur des lignes de rang numérotées (`1. …`, `2) …`), la
forme de la sortie ; un message qui les nomme en prose passe. Un compte
`[1/4]` à côté d'un identifiant reste refusé.

À faire : rien.

## 2026-12-07-c — La fin de tour avertit d'une passation rendue caduque

Un commit poussé après une passation, sans la réécrire, la rendait
caduque sans rien dire, et la garde de la session suivante la refusait :
une reprise perdue. La fin de tour en avertit désormais l'humain, sans
rien refuser, quand la branche distante d'une passation en attente porte
des commits poussés après elle, et dit la voie : réécrire la passation
(`python3 .socle/socle handoff write`) dans un commit poussé, puis
relancer la garde (`python3 .socle/socle handoff check`).

À faire : rien.

## 2026-12-07-b — La reprise suit la garde sans charger le skill socle-handoff

Sur une demande de reprendre, l'agent chargeait le skill `socle-handoff`
entier, puis relisait les événements de sa session et listait ses
réveils. La section du socle d'`AGENTS.md` lui fait désormais lancer `git
fetch --prune origin` puis `python3 .socle/socle handoff check`, et
suivre les étapes que la garde imprime ; le skill ne se charge que sur un
refus de la garde, ou pour écrire une passation. Une session réveillée
par sa passation programmée arme ses réveils de reprise sur les heures
que la garde imprime, sans relire les événements, et ne liste pas les
réveils à son premier tour (skill `socle-resume`). Deux phrases de
« Livrer le travail », que les skills `socle-batch` et `socle-review`
disent déjà, sortent de la section.

À faire : rien ; l'installeur remet la section d'`AGENTS.md` et les deux
skills.

## 2026-12-07-a — La garde acceptée imprime chaque étape de la reprise

Acceptée, `socle handoff check` n'imprimait que le premier commit et la
chaîne : la session neuve chargeait le skill `socle-handoff` pour
apprendre le reste. Elle imprime désormais, sous « Étapes de la
reprise : », chaque étape numérotée : lire d'abord ce qui change des
instructions, des skills et des hooks quand la tête locale est en retard
sur la passation ; ce que devient la pull request, selon la branche où
se trouve la session (la sienne, la branche par défaut, ou celle d'une
autre session, où elle ne pousse pas) ; le premier commit ; `python3
.socle/socle prune-branches` ; la chaîne ; et, pour une passation
programmée, les heures des réveils de reprise, sur les remises à zéro
qu'elle porte, encore à venir.

À faire : rien ; la reprise suit ces étapes.

## 2026-12-06-e — Le coût d'un lot à cheval sur deux fenêtres se dit inconnu

`socle start` et `socle close --usage` ne prenaient que l'utilisation de
chaque fenêtre : un lot mené sur plusieurs fenêtres de cinq heures
notait l'écart comme son coût (« +57 points »), faux au journal et dans
l'estimation du départ d'une session programmée. Chaque pourcentage peut
désormais porter la remise à zéro de sa fenêtre, comme pour `handoff
write` (`--usage 26@1764370800,40@2026-12-01T08:00:00Z`), notée sur la
ligne de l'entrée (`26 % @ 2025-11-28T23:00:00Z`). Deux remises notées
qui diffèrent font de cette fenêtre un coût inconnu, que la clôture dit
et que l'estimation laisse ; sans remise, rien ne change.

À faire : rien ; le skill `socle-batch` remis par l'installeur dit de
donner la remise à zéro au départ et à la clôture d'un lot.

## 2026-12-06-d — Un prochain jalon sans rien de prêt ni rien d'attendu se signale

Quand aucun besoin du prochain jalon n'avait de tâche prête ni rien
d'attendu de l'humain, l'état disait « ce qui revient à l'humain : rien »,
et la feuille de route montrait sous « Maintenant » une tâche prête d'un
autre besoin : l'agent menait des lots hors des jalons, et l'humain
n'était pas questionné. L'état le signale désormais, et la feuille de
route sans lot en cours, avant la tâche prête : « JA-NNNN : rien de prêt, rien
d'attendu — découper ses besoins, ou demander ce qui manque ». Une tâche
prête ou en cours d'un de ses besoins, une demande qu'il attend, ou une
entrée pour l'humain ou bloquée le font taire.

À faire : quand le signal paraît, découper les besoins du jalon en tâches,
ou poser la demande de ce qui manque.

## 2026-12-06-c — Sans lot en cours, l'état le dit et donne les commandes qui en démarrent un

Quand aucun lot n'était en cours, l'état n'en disait rien, et l'agent
cherchait comment en former un. Quand une tâche est prête, `socle state`
le dit désormais sous le backlog : « lot : aucun en cours », avec la
commande qui démarre le prochain lot s'il est formé, sinon celles qui en
forment un puis le démarrent (`socle new batch`, `socle start`).

À faire : rien.

## 2026-12-06-b — La section du socle d'AGENTS.md dit en tête la langue de travail

Dans un projet tout en français, une session écrivait en anglais ses
messages d'étape et son récap, entraînée par les relances de l'outil, en
anglais : rien dans les instructions ne nommait la langue. La section du
socle d'`AGENTS.md` dit désormais en tête la langue des messages, des
récaps, des demandes et de la mémoire, celle de la mémoire du projet. Pour
lui faire place sous son budget, deux phrases s'allègent sans rien perdre :
l'état dérivé ne détaille plus ce qu'il imprime, et le reste de la mémoire
se lit « dès qu'il sert ».

À faire : rien ; la section du socle, régénérée par l'installeur, le dit.

## 2026-12-06-a — L'après d'un lot neuf ne nomme plus le lot d'avant d'office

Le skill `socle-batch` faisait mettre dans l'`après :` d'un lot neuf « le
lot d'avant et ses tâches » ; la clôture refusant de clore un lot avant un
lot qu'il attend, un lot formé pendant que le précédent attendait encore
(une CI, des runners) ne se clôturait pas sans réécrire son `après`. Le
skill, et le squelette que pose `socle new batch`, disent désormais : ses
tâches, et un lot ouvert seulement s'il doit être clos avant lui.

À faire : rien ; le skill `socle-batch` remis par l'installeur le dit.

## 2026-12-05-h — Une passation portée par la pull request d'une autre session a sa voie

Quand la garde accepte une passation portée par la branche d'une autre
session, où la session neuve ne pousse pas (une session cloud ne pousse
que sur la sienne), rien ne disait que faire de la pull request de la
session d'avant. Le skill `socle-handoff` le dit : cette pull request
devient la sienne ; la session la fusionne si la politique le permet à
l'agent et que l'outil GitHub de la session le peut, aux conditions de
`socle-batch` (CI verte sur sa tête, revue faite, aucune demande en
attente sur son contenu), puis relance la garde ; sinon, elle part sa
branche de celle-ci, y retire la passation, et n'ouvre sa pull request,
ni ne lance `prune-branches`, qu'après la fusion de l'autre par
l'humain.

À faire : rien ; le skill `socle-handoff` remis par l'installeur le dit.

## 2026-12-05-g — Les réveils de reprise se retirent à la fin d'un tour qui attend l'humain sans lot en cours ; ceux d'une session archivée se désactivent sans demander

Les deux réveils de `socle-resume` restaient d'un tour à l'autre jusqu'au
rangement d'une session qui passe la main : une session qui finissait en
attendant l'humain gardait les siens, qui tiraient des jours plus tard
dans une session archivée, et la session suivante ne pouvait que les
signaler. Un tour qui finit en attendant l'humain, sans lot en cours ni
attente bornée, retire désormais les siens, et un tour n'en arme qu'en
laissant du travail à reprendre (un lot en cours, un sous-agent ou une
commande en arrière-plan, une CI attendue) ; au réveil qui ne reprend
pas, le réveil restant se retire de même ; ceux d'une session archivée
du même dépôt, une session les
désactive sans demander, et son récap le dit. Une passation programmée
qui attend ne s'annule toujours qu'à la demande de l'humain.

À faire : rien ; le skill `socle-resume` remis par l'installeur le dit.

## 2026-12-05-e — La garde de la passation dit quand la session d'avant a continué après sa passation sans la réécrire

Quand une autre branche distante portait, après l'heure de la passation,
des commits qui touchent la mémoire sans être dans sa tête, `socle
handoff check` refusait en disant « une autre session travaille sur le
projet », même quand ces commits descendaient tous du commit de la
passation : la session d'avant avait continué, sur une autre branche ou
dans la branche par défaut après la fusion, sans réécrire sa passation.
Le refus de `socle handoff check` sans argument le dit désormais ; un
travail parallèle, et la garde de la reprise après une limite d'usage
(`--ref`, `--head`), restent dits comme avant.

À faire : rien.

## 2026-12-05-d — Le plafond de la semaine de la passation programmée se règle dans la politique, jusqu'à ne plus borner

`socle handoff write --scheduled` reculait le départ de la session
suivante à la remise à zéro de la semaine dès que l'utilisation de la
semaine plus le coût estimé du lot passait 75 %, sans réglage : un départ
cinq jours plus tard pour une suite de quelques minutes, chez l'humain qui
change lui-même de compte quand le quota manque. La politique règle
désormais ce plafond, `[handoff] week_ceiling` (un pourcentage, de plus
de 0 à 100 ; 75 sans réglage, comme avant) ; à 100, la semaine ne borne
pas. Une autre valeur refuse la passation programmée, en le disant. La
passation note le plafond que la politique règle
(`· plafond-semaine : 100 %`), `socle handoff check` le redit, et le
motif d'une semaine qui recule le départ nomme la clé. Les gabarits de la
politique la portent en commentaire ; le skill `socle-handoff`, le guide
et `FORMAT.md` la disent.

À faire : dire à l'humain, dans le récap de la mise à jour, que le
plafond de la semaine de la passation programmée se règle désormais dans
la politique (`[handoff] week_ceiling`, 75 par défaut ; 100 : la semaine
ne borne pas), utile s'il change lui-même de compte quand le quota manque.
La politique est à lui seul : il écrit la ligne et l'approuve comme tout
changement protégé ; le diff de la politique, à cette mise à jour, montre
les lignes commentées du gabarit.

## 2026-12-05-c — La fin de tour n'exige plus la feuille de route d'une clôture de lot défaite dans le tour

Après `socle close` d'un lot, la fin de tour exigeait la feuille de route
même quand la clôture avait été défaite avant la fin du tour (le fichier
du lot restauré, en attendant la revue). Elle juge désormais le statut du
lot dans l'arbre : un lot qui n'est plus clos n'exige rien.

À faire : rien.

## 2026-12-05-b — Les lignes en `#` du corps d'un message de commit donné par `-m` ou `-F` ne font plus refuser le push

Avec `git commit -F` ou `-m`, git garde les lignes qui commencent par
`#` ; prepare-commit-msg les prenait pour des commentaires et posait les
trailers `Socle-Hooks` avant elles, et `hooks.trace` refusait le push
faute de les trouver dans le dernier paragraphe. Un message donné garde
désormais ses lignes à leur place, les trailers à la fin ; sous
l'éditeur, seuls les commentaires du bas de git restent sous eux.

À faire : rien.

## 2026-12-05-a — Le dossier de revue ne dit plus changé, ni ne cite en texte, un fichier binaire qu'approuve une décision de séance

`socle review` lisait le fichier qu'approuve une décision de séance en
texte dans l'arbre, fins de ligne traduites, et sans les traduire à la
base du lot : un binaire identique (une image) se disait changé par le
lot, cité en texte, sa taille fausse. Il compare désormais les octets, et
d'un binaire ne donne que le chemin et la taille.

À faire : rien.

## 2026-11-30-d — Un projet équipé remplace son adaptateur adapté par l'installeur, sur une demande validée qui cite son empreinte

Relancé sur un projet équipé avec `--adapter <fichier.toml>`, l'installeur
gardait `.socle/adapter.toml`, que le projet avait adapté, et disait de
proposer le changement à l'humain par une demande ; rien ne le faisait
ensuite, l'agent n'écrivant jamais un fichier protégé, et l'humain
n'ayant pas de terminal en session cloud. Il le remplace désormais par le
fichier donné quand une demande validée cite son chemin et l'empreinte de
ce fichier, celle que `protege.fichiers` accepterait. Sans elle, il le
garde, et sa ligne `!!` dit chaque fichier protégé à citer avec son
empreinte nouvelle : l'adaptateur, et les workflows du socle qui s'en
génèrent quand le remplacement les change. La demande validée,
l'installeur relancé depuis le projet avec le même `--adapter`
(`python3 .socle/socle install --target . --adapter <fichier.toml>`)
remplace l'adaptateur, et le verrou n'en change pas. Le guide le dit,
« Remplacer l'adaptateur ».

À faire : rien ; un projet qui garde une adaptation faute d'avoir pu la
poser peut désormais la proposer à l'humain par cette voie.

## 2026-11-30-c — Le corps d'un test aux paramètres déstructurés, comme ceux de Playwright, se lit en entier

Dans un bloc à accolades (`block = "braces"`), le corps d'un test
commençait à la première accolade de sa ligne. Pour
`test('…', async ({ page }) => {`, c'était celle de `{ page }`, la
déstructuration des fixtures que Playwright exige : le corps lu se
réduisait à ` page }) => {`, et `tests.creux` refusait le test comme sans
assertion, alors qu'il en contenait. Entre parenthèses, une accolade
ouverte après `(`, `,`, `=`, `:` ou `[` ouvre désormais une valeur, pas le
corps : un paramètre déstructuré et sa valeur par défaut
(`({ a, b } = {})`), un objet passé en argument (les détails d'un test de
Playwright, `test('…', { tag: '@rapide' }, …)`), un type. Le corps d'une
fonction passée en argument suit `=>`, `)` ou un mot, comme avant. Une
flèche sans accolades et sans `;`, finie à sa ligne
(`test('…', () => expect(x).toBe(1))`), se lit comme son instruction
entière : elle se lisait vide, ou s'étendait au test suivant.

À faire : rien ; un test que `tests.creux` refusait à tort, ou qu'une
exemption gardait, se lit désormais avec ses assertions.

## 2026-11-30-b — À la mise à jour d'un projet sans manifeste reconnu, le moteur copié ne fait plus détecter Python

Sans manifeste reconnu (ni `package.json`, ni `pyproject.toml`, ni un
autre), l'installeur concluait à Python dès qu'un fichier `.py` était dans
le dépôt, ceux du moteur copié sous `.socle/` compris : à la mise à jour
d'un tel projet, il annonçait « python (détecté) » et posait
`.socle/adapters/python.toml` dans un projet qui n'a pas de Python. Il ne
compte désormais que les fichiers du projet, hors du socle, de `.claude/`
et des chemins tiers. Un projet équipé dont rien ne dit le langage, un
adaptateur qui lui est propre, garde à la mise à jour sans `--adapter` son
adaptateur principal tel quel. La ligne qu'un adaptateur retiré à la main
laisse au verrou, sous `[installed]`, s'en va à la mise à jour suivante.

À faire : rien ; le verrou, protégé, change à la mise à jour et se cite
dans sa demande, avec les autres fichiers protégés qu'elle change.

## 2026-11-30-a — Sous une politique qui permet la fusion, l'agent fusionne sa pull request par `gh api`

Une politique qui retire la fusion de la liste `[irreversible] tools`
permettait à l'agent de fusionner sa pull request par le seul outil du
serveur GitHub de sa session ; sans ce serveur, le hook de l'agent
refusait `gh api` en `PUT` comme toute action externe, et la pull request
attendait l'humain. Sous une telle politique, le hook laisse désormais
passer `gh api -X PUT repos/<propriétaire>/<dépôt>/pulls/<n>/merge -f
sha=<tête>`, à trois conditions : le dépôt de l'origine du clone, écrit
en toutes lettres ; un seul champ `sha`, égal au commit de tête du
projet ; ce commit, poussé par ce clone. GitHub ne fusionne alors que la
pull request dont c'est la tête. Le refus dit la condition qui manque.
`gh pr merge`, tout autre `PUT`, `PATCH` ou `DELETE` par `gh api` et la fusion sous une
politique qui ne la permet pas restent refusés. Le guide, « La fusion
par l'agent », et le skill `socle-batch` le disent.

À faire : rien ; la mise à jour recopie le moteur, et le skill
`socle-batch` est une copie protégée, dans la demande de l'installeur.

## 2026-11-29-f — La feuille de route se juge sous sa ligne de titre : sa sortie entière, pas un résumé

La fin de tour refusait une feuille de route recopiée sous une autre forme
que sa sortie, mais ne jugeait plus rien dès que le message en portait la
ligne de titre (« La suite de <projet> — <jour> ») : le titre suivi d'un
résumé passait. Elle exige désormais, à la suite de cette ligne, la sortie
entière de `socle roadmap`, telle que la commande la calcule au même
moment, avec ou sans `--all` ; ce qui la suit, un résumé compris, ne se
juge pas. Un résumé, une sortie coupée, ou celle d'une mémoire changée
depuis, se refuse une fois (`Stop:feuille-resumee` dans le journal des
hooks), comme une feuille recopiée ; le message qui colle la sortie n'a
pas à redire le récap. Le skill `socle-batch` fait coller, au récap de la
clôture d'un lot, la sortie entière de
`python3 .socle/socle roadmap --format markdown`, lancée au moment de la
donner.

À faire : rien ; la mise à jour recopie le moteur, et le skill
`socle-batch` est une copie protégée, dans la demande de l'installeur.

## 2026-11-29-e — La question d'intention se comprend sans le code, et un choix de voie réversible revient à l'agent

Le skill `socle-request`, section « Une conception à trancher », demandait
à la question d'intention le besoin tel que l'agent le comprend, le choix
qui reste et sa recommandation, sans dire qu'elle doit se comprendre seule :
l'humain recevait des questions qui supposaient le code ou le raisonnement
de l'agent, et des choix de voie que l'agent pouvait prendre seul. Le skill
dit désormais qu'elle ne demande que l'intention, ce que l'humain veut
obtenir, et dit ce qui se passe aujourd'hui, en mots qui se comprennent
sans le code ni le raisonnement de l'agent ; un choix de voie réversible
et mesurable ne s'y pose pas, il revient à l'agent, qui l'écrit en ADR.

À faire : rien ; le skill `socle-request` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-29-d — Sous Python 3.11, un projet Python sans test avertit, comme sous 3.12

Sous Python 3.11, `unittest` réussit sur un dossier de tests vide (« Ran 0
tests », code 0), là où 3.12 et les suivants échouent sur « NO TESTS RAN » :
`verify` y disait `verify.tests ok` au lieu d'avertir qu'aucun test n'existe
encore. L'adaptateur `python` reconnaît désormais aussi « Ran 0 tests », et
`verify` lit le motif d'un projet sans test (`no_tests`) que la commande
échoue ou réussisse.

À faire : rien ; la mise à jour recopie le moteur, et l'adaptateur `python` d'un projet qui ne l'a pas adapté.

## 2026-11-29-c — Un commit d'agent de git revert, cherry-pick ou merge se juge au commit, et une fusion contre sa base d'après

`git revert`, `git cherry-pick` et `git merge` ne lancent pas le hook
avant commit, ni, sauf `git merge`, commit-msg : un défaut qu'ils apportaient ne se voyait
qu'au push, et le commit d'un revert prenait le passage du filtre de
l'agent que le commit suivant attendait. Le hook avant commit note
désormais ce qu'il a jugé d'un commit d'agent ; prepare-commit-msg juge
celui qu'il n'a pas vu passer, comme lui (la règle d'un commit par
commande, les contrôles rapides), puis son message comme commit-msg,
sauf pour `git merge`. Refusé, le commit laisse ses changements dans
l'index : `git commit`, dans une commande à part, le reprend, puis,
dans une suite de commits, `git cherry-pick --continue` ou `git revert
--continue` reprend les suivants. Pendant une fusion,
l'index se juge contre la base qu'aura le commit de fusion, et non celle
d'avant la fusion, qui refusait à tort la fusion de la branche par
défaut dans une branche partie plus tôt. Les commits que rejoue `git
rebase`, que prepare-commit-msg ne juge pas, et ceux de `git am` restent
jugés au push. Les commits de l'humain ne changent pas.

À faire : rien ; les hooks git appellent le moteur, que la mise à jour recopie.

## 2026-11-29-b — La section du socle d'AGENTS.md dit comment écrire un texte qui cite un chemin protégé

Le hook de l'agent refuse un script en ligne dont le texte cite un chemin
protégé, faute de savoir où il écrit, et son refus dit la voie : l'outil
d'écriture. Mais rien ne la disait avant le refus, et l'agent qui
écrivait ainsi une entrée de la mémoire payait un refus et un appel de
plus. La section du socle d'AGENTS.md le dit désormais, dans « Ne
jamais », avec l'écriture d'un fichier protégé : un texte qui cite un
chemin protégé ne s'écrit pas par un script en ligne, mais par l'outil
d'écriture ou d'édition de l'agent. Le hook ne change pas. Pour lui faire
place, la section se resserre sans perdre de règle : le widget de
questions n'est plus interdit qu'une fois, dans « Ne jamais », et la
livraison dit en une phrase qu'avant son code, un besoin écrit sa
spécification s'il n'est pas tranché, son modèle de menace s'il pose ou
change un garde-fou.

À faire : rien ; l'installeur récrit la section.

## 2026-11-29-a — Le champ d'un refus du journal des hooks, recopié dans la mémoire, n'est plus lu comme une référence

Le journal local des hooks classe chaque refus par un champ
`étage:contrôle`. Recopié dans une entrée de la mémoire, celui de l'étage
git-pre-commit (`git-pre-commit:hooks.filtre`) se lisait comme une
référence de commit, refusée par `memoire.references` (« n'est pas un
SHA ») ; entre accents graves, celui d'un contrôle à point
(`git-pre-push:docs.copie`) se lisait comme le chemin d'un autre dépôt,
averti comme non déclaré. Désormais, un type de référence (`commit:`,
`fichier:`, `file:`, `cmd:`, `url:`) ne s'ouvre qu'en début de mot : ni
après une lettre, un chiffre, un tiret bas ou un tiret ; et un étage du
journal (`PreToolUse`, `Stop`, `git-pre-commit`, `git-commit-msg`,
`git-pre-push`) n'est pas un dépôt. Une référence après une espace, une
parenthèse ou un accent grave reste lue et vérifiée.

À faire : rien ; un relevé des refus peut citer leur champ tel quel.

## 2026-11-28-d — La passation programmée calcule son heure de départ sur l'utilisation des deux fenêtres et le coût mesuré des derniers lots

Le skill `socle-handoff` disait qu'une session programmée ne part que si
le coût estimé de son lot tient dans ce qui reste de la fenêtre de cinq
heures et de la semaine, mais rien ne le vérifiait, et aucun coût de lot
n'était mesuré : une session pouvait partir à 68 % de la fenêtre et finir
son lot au seuil du rangement. Désormais, `socle handoff write
--scheduled` exige `--usage <cinq heures>@<remise à zéro>,<semaine>@<remise
à zéro>`, l'utilisation de chaque fenêtre en % (la fraction
`utilization` que donne la plateforme, fois 100 ; une fraction est
refusée), et calcule lui-même l'heure de départ : la minute qui suit si
l'utilisation plus le coût du lot tient sous 90 % des cinq heures et sous
75 % de la semaine, sinon la remise à zéro de la fenêtre qui bloque, plus
cinq minutes ; un lot qui ne tient dans aucune fenêtre entière est
refusé. Le coût est le plus grand des trois derniers lots clos mesurés,
ou celui de `--cost <cinq heures>,<semaine>` ; sans l'un ni l'autre, la
passation programmée est refusée. La passation écrit son départ et ses
chiffres sur une seconde ligne `>`, et `socle handoff check` donne
l'heure à programmer (`run_once_at`), jamais dans le passé. Le coût se
mesure par une commande nouvelle, `socle start <ID>`, qui passe une entrée
du backlog en cours, et par `socle close` : avec `--usage <cinq
heures>,<semaine>` (ou `--usage unknown`), qu'ils exigent d'un lot, ils
inscrivent `utilisation-début` et `utilisation-fin` sur sa ligne de
métadonnées, et la clôture d'un lot imprime son coût.

À faire : à l'annonce d'un lot, le passer en cours par `python3
.socle/socle start L-NNNN --usage <cinq heures>,<semaine>` ; à sa
clôture, `python3 .socle/socle close L-NNNN --usage <cinq
heures>,<semaine>`, et noter au journal le coût qu'il imprime. Un lot
déjà en cours à la mise à jour se clôt de même, son coût inconnu. Une
passation programmée passe `--usage` ; tant qu'aucun lot clos n'est
mesuré, elle passe aussi `--cost`, le coût estimé du lot en points de
chaque fenêtre. Le `run_once_at` de la tâche programmée est l'heure de
départ que `socle handoff check` imprime.

## 2026-11-28-c — La fin de tour refuse une feuille de route recopiée sous une autre forme, et l'exige après la clôture d'un lot

La section du socle d'AGENTS.md et le skill `socle-batch` disent de
coller la sortie de `socle roadmap` ; un agent la résumait pourtant à sa
façon, ses étapes réduites à leurs comptes et à leurs identifiants,
plusieurs sur une ligne : l'humain ne pouvait ni la lire ni la piloter,
et devait réclamer la vraie. Désormais, la fin de tour refuse un dernier
message, que l'agent ait agi ou non, qui donne les étapes de la feuille
de route sans sa ligne de titre (« La suite de <projet> — <jour> ») :
une de ses lignes porte un compte d'avancement (`[1/4]`, `[ 0/2 ]`) avec
un identifiant du backlog, ou il nomme trois des étapes numérotées sous
« Ensuite ». Une sortie collée passe toujours, et un récap qui ne nomme
que le prochain jalon aussi. Après `socle close` d'un lot, une marque
locale (`.socle/trace/lot-clos`) fait exiger, à la fin de tour suivante,
la ligne de titre dans le dernier message, une fois, comme le récap. Le
refus dit la voie, en un appel : coller telle quelle la sortie de
`python3 .socle/socle roadmap --format markdown` ; refusé pour cela
seul, le message qui la colle n'a pas à redire le récap.

À faire : à la clôture d'un lot par `socle close`, et quand l'humain
demande la suite, colle telle quelle la sortie de
`python3 .socle/socle roadmap --format markdown`, sans la résumer.

## 2026-11-28-b — L'état ne demande de trier, à la clôture d'un lot, que les cinq besoins à placer les plus anciens

Quand la réserve comptait beaucoup de besoins à placer, l'état demandait de
les trier tous à la clôture du lot suivant, un geste plus gros que le lot
lui-même ; triés ensemble, ils recevaient le même `trié` et revenaient en
bloc quinze lots plus tard. Désormais, au-delà de cinq, la ligne « besoins
à placer » de `socle state` garde la liste, mais ne demande à la clôture du
lot que les cinq plus anciens (sans raison d'abord, puis par `trié`, puis
par identifiant), et dit combien attendent les lots suivants. Triés cinq
par cinq, leurs `trié` s'échelonnent, et ils reviennent cinq par cinq. La
feuille de route compte toujours tout ce qui est à placer, et la clôture
d'un jalon exige toujours la réserve entière retriée.

À faire : rien ; à la clôture d'un lot, trier les besoins que l'état nomme.

## 2026-11-28-a — Un besoin qui n'a jamais eu de tâche se clôt « fait » sur ses cases cochées, et l'état ne dit « à fermer » que ce que `socle close` accepte

Le socle fait naître deux sortes de besoins sans tâche : l'attente,
rangée en besoin `bloqué` qui se lève en se fermant (note
`2026-11-27-i`), et le besoin `pour : humain`, fermé sur la parole de
l'humain sans tâche (note `2026-11-26-j`). `memoire.formes` refusait
pourtant tout besoin « fait » sans tâche faite, et `socle close` avec
lui : clore une attente levée coûtait une tâche écrite après coup.
Désormais, un besoin qui n'a jamais eu de tâche se clôt « fait » par
`socle close`, sur sa section « Satisfait quand », qui a au moins une
case et les a toutes cochées. Un besoin qui a eu des tâches garde la
règle d'avant : closes, l'une au moins faite ; toutes abandonnées, il
s'abandonne. Un besoin sans tâche ni case reste refusé. `socle state`
ne dit plus « à fermer » qu'un besoin que `socle close` accepterait : un
besoin aux tâches closes dont une case reste vide en sort, et redevient
« à découper », ou attend s'il est bloqué.

À faire : un besoin sans tâche que tu gardais ouvert faute de pouvoir le
clore, une attente levée ou un besoin pour l'humain, ses cases cochées,
se clôt par `python3 .socle/socle close B-NNNN`, en un geste. Une
attente que rien ne lève encore reste au statut `bloqué`, qui la sort
des besoins à découper.

## 2026-11-27-l — Les skills que pose l'installeur repassent sous 8 000 octets, le plafond que garde un projet installé avant le 27 novembre

Une mise à jour garde les garde-fous du projet, donc le plafond de ses
skills, de 8 000 octets avant la note `2026-11-27-a`. `socle-batch` et
`socle-request` l'avaient dépassé (8 035 et 8 340 octets) : le commit des
fichiers d'une mise à jour était refusé par `memoire.budgets`. Leurs
phrases se resserrent, sans règle perdue, et chaque skill que pose
l'installeur tient de nouveau sous 8 000 octets.

À faire : rien.

## 2026-11-27-k — La réserve se trie à trois moments : un besoin naît rangé, l'état signale le besoin à placer, et un jalon ne se clôt que sur une réserve triée

Les besoins d'aucun jalon attendaient sans échéance : rien ne les plaçait
dans une étape, ni ne les triait. Un besoin porte désormais, sur sa ligne
de métadonnées, `réserve : <raison>` (`reserve` en anglais) et
`trié : L-NNNN` (`sorted`), le plus haut lot du backlog à son dernier
tri ; la réserve, ce sont les besoins ouverts qu'aucun jalon ouvert ne
nomme dans son `après`. Un besoin `pour : humain` ne se trie pas.

- À sa naissance : `socle new need "…" --milestone JA-NNNN` l'ajoute à
  la fin de l'`après` d'un jalon ouvert, et `--reserve "<raison>"` écrit
  sa raison et son tri ; sans l'un ni l'autre, quand un jalon est ouvert,
  une ligne dit comment le ranger. Quand un jalon est ouvert, le contrôle
  nouveau `memoire.reserve` refuse un besoin nouveau, ou sorti d'un jalon
  ouvert, qu'aucun jalon ouvert n'attend et qui n'a pas de raison ; un
  besoin d'avant ne se refuse pas.
- Le signal : quand un jalon est ouvert, `socle state` nomme « à placer »
  les besoins de la réserve sans raison, ou que quinze lots clos ont
  suivis depuis leur tri, avec le `trié` à écrire, et la ligne « En
  réserve » de `socle roadmap` dit combien. La clôture du lot suivant les
  trie ; récrire `trié` fait repartir le compte.
- La clôture d'un jalon : `socle close JA-NNNN`, et le contrôle, refusent
  un jalon ouvert à la base et clos à la tête tant qu'un besoin de la
  réserve n'a pas sa raison et un `trié` au moins égal au plus haut lot
  de la base. Dès que tous les besoins d'un jalon ouvert sont clos,
  `socle state`, et `socle close` qui clôt le dernier, l'annoncent : avant de le clore, chaque besoin de la
  réserve rejoint un jalon à venir, reste en réserve, sa raison et son
  tri récrits, ou se propose à l'humain pour abandon, par une demande.

Le skill `socle-batch` renvoie à l'état pour les deux tris ; `FORMAT.md`
dit les champs.

À faire : si le projet a un jalon ouvert, `socle state` dit à placer les
besoins de la réserve qui n'ont pas de raison ; à la clôture du prochain
lot, range chacun dans un jalon (son `après`) ou écris sur sa ligne
`réserve : <raison> · trié : L-NNNN`, le `trié` que l'état donne. Crée
désormais un besoin par `socle new need "…" --milestone JA-NNNN` ou
`--reserve "<raison>"`.

## 2026-11-27-j — Le contrat des demandes dit de nommer la clé ou le test qu'une demande couvre

Une demande validée n'autorise que la clé des garde-fous ou la fonction de
test qu'elle nomme dans son texte : une demande qui assouplissait un
plafond en ne citant que le fichier des garde-fous ne couvrait rien, et
l'humain répondait deux fois. Le contrat que `socle new request` imprime à
l'écriture d'une demande le dit désormais, en une ligne, avec la forme
d'une clé (`budgets."<fichier>".max_bytes`).

À faire : rien.

## 2026-11-27-i — La parole de l'humain se range selon sa nature : une règle en consigne, une décision en décision, une attente en besoin bloqué

La section installée d'`AGENTS.md` envoyait toute parole de l'humain qui
vaut au-delà du tour dans les consignes, que chaque démarrage injecte et
que seule sa parole lève : une décision de projet et une attente y
finissaient aussi. Elle dit désormais qu'une décision s'écrit en décision
et une attente en besoin `bloqué`, et le skill `socle-request` le
détaille dans une section nouvelle, « Ranger la parole de l'humain selon
sa nature » ; la décision que l'humain donne de lui-même n'y a plus pour
exemple une règle. Le guide dit pourquoi.

À faire : rien ; une consigne déjà écrite qui est une décision ou une
attente reste en vigueur jusqu'à ce que l'humain la lève.

## 2026-11-27-h — Les réveils de reprise restent d'un tour à l'autre

Le skill `socle-resume` faisait armer les deux réveils de reprise au début
de chaque tour qui agit et les retirer à sa fin : environ un appel d'outil
sur dix d'une séance, pour un filet qui ne sert qu'à une limite d'usage.
Les réveils restent désormais d'un tour à l'autre : un tour qui les trouve
à la bonne heure n'appelle aucun outil de réveil, et ils ne se retirent
qu'au rangement d'une session qui passe la main, ou quand l'humain dit
d'arrêter. Un réveil qui tire sans objet, après un tour fini autrement
que sur une limite, se vérifie et se dit en une ligne, sans reprendre le
travail ni réarmer. Sans l'outil `list_events`, l'heure de la fenêtre que
nomme `rateLimitType` se lit dans `get_session`, quand il la donne ; un
réveil à la borne ne s'y repousse plus à chaque tour. Le guide dit
pourquoi.

À faire : rien ; l'installeur pose le skill changé.

## 2026-11-27-g — Une commande clôt une entrée du backlog en un geste : `socle close`, et sa référence `ce commit`

Clore une tâche demandait environ huit gestes de mémoire : une entrée de
journal écrite pour servir de référence, le commit qui fait le travail
n'existant pas encore, le statut, puis `socle archive` après un refus.
`socle close <ID>` clôt désormais « fait » une entrée ouverte du backlog,
de toute forme, en un geste : il pose le statut, ajoute au champ `ref` la
valeur `ce commit` (`this commit` en anglais), ou la référence que donne
`--ref`, et range l'entrée parmi les closes, le déplacement dans l'index.
Il ne coche rien, et refuse l'entrée que les contrôles du backlog
refuseraient close (un critère non coché, un besoin dont une tâche reste
ouverte, ce qu'elle attend encore ouvert), avec leurs messages, sans rien
changer. `ce commit` désigne le commit qui l'a écrite sur la ligne de
métadonnées, celui qui clôt l'entrée : le contrôle du backlog l'accepte
comme référence, et `socle show` le résout par l'historique du fichier.
L'entrée de journal n'est plus exigée pour servir de référence ; le skill
`socle-batch` et la section installée d'`AGENTS.md` le disent.

À faire : rien ; une tâche cochée se clôt désormais par `socle close`.

## 2026-11-27-f — L'état dit en tête qu'une session neuve est en retard sur la passation qui l'attend

Une session neuve qui démarre sur un commit plus ancien que celui de la
passation en attente (la branche par défaut quand la passation est sur
une branche de travail, une copie périmée) lisait ses instructions, ses
skills, ses hooks et sa mémoire d'avant, sans rien qui le dise avant la
garde. Quand la tête locale est un ancêtre strict de la branche qui porte
la passation, `socle state` le dit désormais en tête, avant tout le
reste, avec les fichiers d'instructions, de skills et de hooks
(`AGENTS.md`, `CLAUDE.md`, `.claude/`) qui changent entre les deux et la
commande `git diff` qui les montre. Le skill `socle-handoff` fait lire ce
qui change, une fois la session placée, avant tout autre travail.

À faire : rien.

## 2026-11-27-e — Un correctif qui ne touche que la documentation et la mémoire n'est plus jugé par `tests.regression`

Un commit dont le sujet suit le motif d'un correctif (« Correction : … »,
`[regression] fix_subject`) et qui ne change que des fichiers de
documentation (des textes Markdown hors du dossier du socle), avec ou sans
la mémoire, était refusé comme un correctif hors de tout adaptateur :
seule une demande validée l'admettait. Aucun test ne peut prouver la
correction d'un texte : `tests.regression` l'avertit désormais,
« correctif qui ne touche que la documentation et la mémoire : non
jugé », comme un correctif qui ne touche que la mémoire. Un correctif qui
touche aussi un autre fichier reste jugé comme avant. Le hook `commit-msg`
n'annonce plus de refus pour ces correctifs, ni pour ceux de la seule
mémoire.


À faire : rien.

## 2026-11-27-d — Une consigne née dans la plage s'y cite sans empreinte, et trois refus disent leur correction

Une consigne de l'humain citée sans son empreinte était refusée par
`memoire.lectures`, même dans le commit qui la crée, et le refus
renvoyait à `socle show` sans donner l'empreinte qu'il connaît. Une
consigne née dans la plage jugée (absente de sa base) s'y cite désormais
sans empreinte ; une consigne d'avant la plage reste exigée avec la
sienne, et son refus donne l'empreinte de sa version actuelle à citer.
Le hook de l'agent juge comme avant, et deux de ses refus en disent
plus : l'écriture d'un fichier protégé par le shell dit que `rm <chemin>`
ne vaut que pour un fichier que git ne suit pas ; un écrivain qu'il ne
sait pas lire (un script de python dans un heredoc) qui cite un chemin
protégé dit qu'un tel texte s'écrit par l'outil d'écriture.

À faire : rien.

## 2026-11-27-c — Le refus des liens donne le chemin complet d'un nom nu, et le message qui ne corrige que les liens d'un récap refusé n'a plus à le redire

Un nom entre accents graves qui n'est pas un chemin du dépôt faisait
refuser la fin du tour sur « aucun chemin de ce nom dans le dépôt ». Le
refus cherche désormais les fichiers suivis que ce nom désigne par la fin
de leur chemin (un nom seul, ou ses derniers dossiers) : s'il n'y en a qu'un, il
donne son chemin complet à écrire ; sinon, il dit d'écrire le nom sans
accents graves. Le message qui corrige devait aussi redire tout le récap,
jugé sur le seul dernier message : quand le message refusé dans le même
tour l'était pour ses seuls liens, et portait le récap, le message qui
le suit n'a plus à le redire, et le refus le dit. La fin de tour le sait
par ce qu'elle lisait déjà, sa trace et le transcript de Claude Code, où
le refus se lit. La section du socle d'`AGENTS.md` dit la règle des liens
en une phrase positive.

À faire : rien.

## 2026-11-27-b — La feuille de route en une seule forme : ce qui se fait maintenant, les étapes qui suivent, ce qui revient à l'humain

`socle roadmap` n'a plus qu'une forme, faite pour que l'humain pilote le
projet, lue sur un téléphone : « Maintenant », chaque lot en cours, les
besoins qu'il mène et leurs premières tâches ouvertes, ou la première
tâche prête ; « Ensuite », les
jalons ouverts numérotés, chacun en `[K/N]`, ses besoins clos sur leur
total, seul le premier déplié en ses besoins ; « Pour toi », ce qui
revient à l'humain ; « En réserve », les besoins d'aucun jalon, comptés.
C'est un texte aligné, chaque titre suivi de son identifiant, une
demande dite par son titre seul ; `--format markdown` le met dans un bloc
de code, pour la conversation et le résumé de la CI, où il garde son
alignement. Les formats compact
et détaillé, leurs tableaux et leur légende disparaissent ; l'option
`--by` n'existe plus, et se refuse comme une option inconnue ; `--all`
déplie chaque étape. Les besoins à découper et à fermer restent à
`socle state`, dont la ligne de la suite ne dit plus « (détaillée :
`--format markdown`) ». La section du socle d'`AGENTS.md` dit toujours
de coller la sortie de `python3 .socle/socle roadmap --format markdown` quand l'humain demande la suite : c'est
désormais la seule forme.

À faire : retirer `--by` de tout appel de `socle roadmap` écrit dans le
projet, hors de ce que pose l'installeur ; une consigne du projet qui
choisit le format court ou le format détaillé de la feuille de route n'a
plus d'objet : le dire à l'humain, qui la garde ou la lève.

## 2026-11-27-a — Le plafond des skills passe de 8 000 à 10 000 octets dans le gabarit des garde-fous

Un skill se charge en entier à chaque usage. Ce qui justifiait leurs
règles sorti vers le guide (2026-11-26-l), `socle-batch`, `socle-request`
et `socle-resume` restaient à moins de 600 octets de leur plafond de
8 000 : la règle suivante de l'un d'eux aurait fait refuser le fichier.
Le gabarit des garde-fous pose désormais
`".claude/skills/*/SKILL.md" = { max_bytes = 10000 }`. Une mise à jour
garde les garde-fous du projet, donc sa valeur ; les skills que pose
l'installeur tiennent encore sous 8 000 octets.

À faire : rien tant que les skills du projet tiennent sous son plafond ;
si l'un l'approche, poser à l'humain la demande de reprendre 10 000
octets dans `.socle/guardrails.toml`, qui assouplit un garde-fou, en
nommant la clé `budgets.".claude/skills/*/SKILL.md".max_bytes`.

## 2026-11-26-l — Ce qui justifiait une règle des skills et de la section du socle d'AGENTS.md sans la dire passe au guide, « Pourquoi ces règles »

Les skills du socle et la section du socle d'`AGENTS.md` se chargent en
entier à chaque usage, sous leur plafond (8 000 octets pour un skill), et
plusieurs y touchaient. Ce qui y justifiait une règle sans la dire (le
pourquoi, une précision qui n'ordonne rien, comme ce qu'un hook refuse)
en sort, mot pour mot, vers une sous-section nouvelle du guide,
« Pourquoi ces règles » (« Why these rules »), à la fin de sa
« Référence » ; chaque règle reste dans son texte, intacte. Sont touchés
la section du socle d'`AGENTS.md` et les skills `socle-batch`,
`socle-resume`, `socle-request` et `socle-handoff`, dans les deux
langues. Le guide dit désormais aussi à l'humain comment arrêter les
réveils de la reprise après une limite d'usage. La section du socle
d'`AGENTS.md` maigrit d'environ 550 octets ; `socle-handoff` passe sous
7 400 octets, `socle-resume` et `socle-request` en anglais aussi.

À faire : rien ; l'installeur pose les skills et la section changés.

## 2026-11-26-k — Le plafond des consignes passe de 16 000 à 24 000 octets dans le gabarit des garde-fous

Une consigne ne se lève que sur la parole de l'humain : `memory/directives.md`
ne fait que croître, et le plafond de la mémoire canonique, qu'il avait
repris, le faisait refuser vers la vingt-cinquième consigne. Le gabarit des
garde-fous pose désormais `"memory/directives.md" = { max_bytes = 24000 }`.
Le démarrage n'est pas touché : il ne charge les consignes que par leur
ligne de résumé, sous sa propre part. Une mise à jour garde les garde-fous
du projet, donc sa valeur.

À faire : rien tant que `memory/directives.md` tient sous le plafond du
projet ; s'il l'approche, poser à l'humain la demande de reprendre 24 000
octets dans `.socle/guardrails.toml`, qui assouplit un garde-fou.

## 2026-11-26-j — Un besoin pour l'humain n'est plus listé parmi les besoins à découper en tâches

`socle state` (« besoins à découper en tâches ») et `socle roadmap`
(« Besoins à découper en tâches ») listaient un besoin `pour : humain`
sans tâche, qui paraît aussi sous « Pour l'humain » : ils invitaient
l'agent à créer une tâche pour un geste qu'il ne peut pas faire. Un tel
besoin ne se découpe plus : il ne paraît que parmi ce qui revient à
l'humain, qui le mène ; l'agent le ferme sur sa parole, et une part qu'il
peut mener est un autre besoin. `FORMAT.md` le dit à la forme du besoin.

À faire : rien.

## 2026-11-26-i — socle new et socle show --index font citer l'empreinte de l'index du dernier commit

`socle new` écrivait dans une entrée du backlog ou une décision
l'empreinte de l'index de l'arbre, les entrées du tour comprises ; dès
qu'une ligne de l'index changeait avant le commit, un statut passé à
« en cours », une décision « proposée » devenue « acceptée »,
`memoire.lectures` refusait les entrées écrites avant ce changement.
Former un lot le déclenchait à chaque fois. L'empreinte citée, celle
qu'écrit `socle new` et celle qu'imprime `socle show --index` en tête de
l'index, est désormais celle du dernier commit, que le contrôle accepte
toujours ; les lignes imprimées restent celles de l'arbre, où un doublon
du tour se voit, et l'en-tête le dit quand les deux diffèrent. Le besoin
et la tâche de `socle new need … --task …` citent la même. Le contrôle ne
change pas.

À faire : rien.

## 2026-11-26-h — Pendant une mise à jour pas encore commitée, les hooks git ne refusent que ce que le commit ou le push apporte, et la migration ne touche plus l'index

Après une mise à jour qui migre le backlog, le commit de la demande seule
était refusé : le hook avant commit juge l'index avec le moteur neuf de
l'arbre de travail, qui refusait le backlog d'avant, encore commité, et
l'ancien chantier actif ; le hook avant push de même. Pendant une mise à
jour pas encore commitée (la copie du moteur changée dans l'arbre), les
deux hooks jugent aussi l'arbre d'où part le commit, ou la base du push,
avec le même moteur, et n'en refusent que les constats que le commit ou
le push apporte ; une ligne dit combien ils en laissent à la CI. La
migration du backlog et le rangement des entrées closes que fait la mise
à jour n'écrivent plus que l'arbre de travail : le commit de la demande
n'emporte plus leurs renommages, et `git add -A`, au commit des fichiers
de la mise à jour, les prend. `socle archive` indexe ses déplacements
comme avant.

À faire : rien ; la demande seule d'une mise à jour se commite par
`git add` sur son fichier, `git commit` et `git push`, sans stash ni
`--only`.

## 2026-11-26-g — Une mise à jour d'une copie sans notes de version n'imprime en entier que celles d'après le dernier commit de cette copie

Quand la copie du moteur remplacée n'avait pas de notes de version, d'avant
leur arrivée, l'installeur les imprimait toutes en entier : 122 entrées,
environ 100 Ko, chez un projet mis à jour pour la dernière fois le
13 novembre. Il lit désormais le jour du dernier commit qui a changé cette
copie : une note datée d'avant ce jour décrit ce que le projet a déjà, et
ne paraît que par son titre, sous une ligne qui les compte et nomme le
fichier où les lire ; les autres s'impriment comme avant. Sans ce jour
(une copie jamais commitée, ou un clone superficiel qui ne porte pas son
commit), toutes s'impriment comme avant. Le message de
commit proposé les nomme encore toutes.

À faire : rien.

## 2026-11-26-f — La fin de tour ne prend plus le nom d'une commande du socle, cité dans « Pour toi », pour une branche à supprimer

Sur une ligne de « Pour toi » qui dit supprimer une branche, la fin de tour
lisait chaque nom entre accents graves comme une branche, et cherchait à
l'origine celle de `prune-branches` quand la ligne disait qui la
supprime. Le nom d'une commande du socle n'y est plus lu comme une
branche.

À faire : rien.

## 2026-11-26-e — Un correctif qui ne touche que la mémoire n'est plus jugé par `tests.regression`, et le dit d'un avertissement

Un commit dont le sujet suit le motif d'un correctif (« Correction : … »,
`[regression] fix_subject`) et qui ne change que des fichiers de la
mémoire était refusé comme un correctif hors de tout adaptateur : seule
une demande validée l'admettait. Aucun test ne peut prouver la
correction d'une entrée de la mémoire : `tests.regression` l'avertit
désormais, « correctif qui ne touche que la mémoire : non jugé », comme
un correctif qui ne touche que des fichiers tiers. Un correctif qui
touche aussi du code reste jugé comme avant.

À faire : rien.

## 2026-11-26-d — Sans `--owner`, la mise à jour garde le propriétaire du CODEOWNERS en place

Relancé sans `--owner`, l'installeur disait « !! aucun propriétaire
(--owner) : CODEOWNERS non posé » même quand le fichier CODEOWNERS du
projet existait déjà. Il lit désormais le propriétaire sur la ligne qui
protège la politique (`/.socle/`), celle que son gabarit pose, complète
le fichier avec les lignes que le gabarit a en plus, et le dit
(« CODEOWNERS : <propriétaire> … »). La ligne « !! » ne reste que sans
fichier, ou sans cette ligne.

À faire : rien.

## 2026-11-26-c — La passation s'écrit avant toute fusion : quand l'agent fusionne lui-même sa pull request, elle en est le dernier commit, et aucune branche de session ne reste à supprimer

Une session qui passe la main écrit sa passation avant toute fusion de sa
pull request. Quand l'agent la fusionne lui-même, la passation en est le
dernier commit, `--waiting` disant la fusion à venir : la fusion la porte
sur la branche par défaut, où `python3 .socle/socle handoff check` la
trouve, et la branche, que l'hébergeur supprime à la fusion, ne se
repousse plus. Avant, la passation écrite après la fusion repoussait la
branche, qu'une session cloud ne peut pas supprimer : elle revenait à
l'humain. En session programmée, la session neuve part alors de la
branche par défaut (`source_revision`), et pousse sur la branche de
travail (`outcome_branch`). Quand l'humain fusionne, rien ne change. Les
skills `socle-handoff` et `socle-batch` et le guide le disent.

À faire : rien ; l'installeur pose les skills changés.

## 2026-11-26-b — Le seuil de contexte qui fait changer de session à la fin d'un lot passe de 300 000 à 150 000 jetons, sur une mesure de l'usage

À la fin d'un lot, la session n'enchaîne le suivant que si sa conversation
reste sous 150 000 jetons de contexte, au lieu de 300 000 ; les autres
conditions (le coût du lot dans la fenêtre de cinq heures et la semaine,
deux lots au plus sans message de l'humain) ne changent pas. La mesure :
mener un lot d'environ 150 appels dans une conversation de 300 000 jetons
plutôt que dans une session neuve, partie d'environ 70 000, relit environ
35 millions de jetons de plus, quelque 3 points de la semaine ; changer de
session en coûte environ 1. Le skill `socle-batch` et le guide le disent.

À faire : rien ; l'installeur pose le skill changé.

## 2026-11-26-a — L'agent supprime lui-même ses branches distantes déjà contenues ailleurs (`socle prune-branches`) ; l'état ne donne plus à l'humain que les siennes

Une branche distante dont tout le contenu est déjà dans la branche par
défaut, ou dans la branche de travail poussée, ne revient plus à l'humain
quand son dernier commit porte la marque d'un agent (`[agents] markers` de
la politique) : l'agent la supprime.

- **La commande** : `python3 .socle/socle prune-branches` fait `git fetch
  origin`, sans `--prune`, qui perdrait le commit que seule garde la
  référence d'une branche disparue ; elle vérifie par `git ls-remote` que chaque
  branche est encore sur l'origine à la tête que le fetch connaît, et que
  la branche qui la garde l'y contient, puis la supprime sous bail
  (`--force-with-lease`) : une branche qui a bougé entre-temps reste. Elle
  imprime la commande qui recrée chaque branche supprimée, et la raison de
  chaque branche laissée. `--dry-run` dit ce qu'elle supprimerait.
- **L'état** ne donne plus à l'humain que ses branches, et celles que
  l'origine a refusé de supprimer (un proxy, des droits, une règle de
  protection), avec la raison ; le refus se garde dans
  `.git/socle/prune-refused.json`, jusqu'à ce qu'un fetch montre la branche
  changée. Une ligne pour l'agent nomme les siennes et la commande.
- **Les hooks** : le hook avant push de git laisse passer sans rien lancer
  un push qui ne fait que supprimer ; le hook de l'agent refuse toujours
  `git push --delete` et `git push origin :<branche>`, et son message
  nomme la commande.
- **La politique** : la suppression vaut par défaut ;
  `prune_branches = false`, dans `[irreversible]`, la coupe, et l'état
  redonne alors tout à l'humain. Les gabarits de la politique portent la
  ligne en commentaire ; le point 4 du gabarit d'`AGENTS.md`, les skills
  `socle-batch` (après la fusion) et `socle-handoff` (après le retrait de
  la passation), et le guide le disent.

À faire : rien ; l'installeur pose les skills et la section changés, et
l'agent lance `python3 .socle/socle prune-branches` quand l'état, le skill
`socle-batch` ou le skill `socle-handoff` le lui disent.

## 2026-11-25-e — Les consignes durables de l'humain ont leur couche, `memory/directives.md` : chacune son identifiant, sa ligne de résumé au démarrage, son texte exact, levée par sa seule parole

Une consigne de l'humain qui vaut au-delà du tour (une règle, une
préférence, une interdiction) ne s'écrit plus au chantier actif : elle a sa
couche, `memory/directives.md`, et dans la zone privée son miroir, quand
`[private] layers` la nomme.

- **Une entrée par consigne** : `## C-NNNN — ligne de résumé` (120 octets
  au plus), puis `> statut : en vigueur · source : <J-… ou D-…> · date :
  <date>`, puis son texte exact, cité sur des lignes `>`, qui ne change
  jamais ; la ligne de résumé peut se récrire. `socle new directive
  "<résumé>"` pose le squelette ; `socle show C-NNNN` imprime le texte
  exact et son empreinte.
- **Levée par la seule parole de l'humain** : `levée`, avec
  `levée-par : D-NNNN`, une demande à laquelle il a répondu `valider`, en
  séance comme en file. `socle archive` range les consignes levées dans le
  journal, où leur identifiant reste résolu.
- **Au démarrage**, l'état donne la ligne de résumé de chaque consigne en
  vigueur, juste après le chantier actif, et dit de lire le texte exact
  avant de s'appuyer sur une. Les parts de la borne deviennent : état
  25 %, chantier actif 18 %, consignes 25 %, faits 20 %, décisions 12 %.
- **La lecture se prouve** : une consigne citée dans la mémoire, le
  journal et le chantier actif compris, porte l'empreinte de la version lue
  (`C-NNNN@xxxxxxxx`) ; une mention nue ajoutée est refusée.
- Le gabarit des garde-fous gagne le budget des consignes
  (`"memory/directives.md" = { max_bytes = 16000 }`), et celui du chantier
  actif baisse de 3 700 à 1 600 octets, sa part nouvelle. La section du
  socle d'`AGENTS.md`, le guide et les skills `socle-request` et
  `socle-handoff` le disent. L'installeur pose `memory/directives.md` vide
  sous son en-tête, à la mise à jour comme à l'installation, et note le
  format 4 de la mémoire dans `.socle/engine.lock`.

À faire : migrer les consignes du chantier actif dans la couche, une par
une : pour chacune, relire son texte exact dans l'entrée du journal ou la
demande où l'humain l'a donnée, la poser par `socle new directive
"<ligne de résumé>"`, y écrire sa `source` et ce texte mot pour mot, puis la
retirer du chantier actif ; une consigne dont le texte exact ne se retrouve
nulle part se redemande à l'humain. Déclarer dans les garde-fous le budget
`"memory/directives.md" = { max_bytes = 16000 }`, sans lequel
`memoire.budgets` refuse le fichier, et baisser celui de `memory/active.md`
à la part que l'état donne, 1 600 octets avec la borne du gabarit : les
deux durcissent, et restent libres.

## 2026-11-25-d — L'organisation du travail se proportionne à ce qu'elle protège : la session unité de budget, la question d'intention avant la spécification, la revue adversariale selon le risque, un sous-agent quand il paie

Les skills `socle-batch`, `socle-review`, `socle-request` et
`socle-handoff`, la section du socle d'`AGENTS.md` et le guide changent
ensemble : chaque étape qui coûte (un sous-agent, une revue, une
relecture à froid, une demande, une passation) se déclenche sur ce
qu'elle protège, jamais sur la forme du travail.

- **La session est l'unité de budget.** À la fin d'un lot, l'agent
  enchaîne le suivant si son coût estimé tient dans ce qui reste de la
  fenêtre de cinq heures et de la semaine, la marge du rangement
  comprise, et si la conversation reste sous 300 000 jetons de contexte,
  deux lots au plus sans message de l'humain ; sinon, il change de
  session. « Un lot par session » disparaît, comme le seuil fixe de 15 %
  de la fenêtre au départ d'une session programmée, que remplace le coût
  estimé de son lot.
- **Une conception à trancher** pose d'abord sa question d'intention,
  dans la conversation, en quelques lignes, consignée en séance ; sa
  spécification et son code se font ensuite dans le même lot, la
  spécification d'abord. Ce qui reste coûteux à défaire va en demande,
  courte.
- **La revue adversariale**, par un relecteur sans contexte, pour un lot
  qui pose ou change un garde-fou, un format que d'autres parties du
  projet lisent, ou plus de 150 lignes de code et de tests ; un autre
  lot, l'agent le relit lui-même sur le dossier court (`socle review
  --short`). Une spécification, de la documentation ou de la mémoire
  seules n'en ont pas : l'humain en juge l'intention.
- **Un sous-agent implémente quand il paie** : des tâches indépendantes
  en parallèle, ou plus de 400 lignes changées, ou des fichiers longs à
  lire ; sinon, l'agent qui orchestre implémente. Sa consigne nomme ses
  fichiers temporaires de l'identifiant de sa tâche ; un sous-agent
  arrêté se reprend depuis sa copie isolée.
- **La relecture à froid d'une demande**, seulement au-delà de la moitié
  de son budget ; une demande courte, ou qui n'approuve que des fichiers
  protégés par leurs empreintes, part sans elle.

Se retirent aussi, faute d'avoir protégé quoi que ce soit en usage : le
plafond d'un seul sous-agent au-delà de 75 % de la semaine, que le coût
mesuré de chaque sous-agent couvre ; le compactage demandé à la fin de
chaque lot et avant une longue attente, que le changement de session
remplace ; deux rappels de `socle-request` que la section du socle
d'`AGENTS.md` et les contrôles disent déjà.

À faire : rien ; l'installeur pose les skills et la section changés, et
le lot suivant se mène selon eux.

## 2026-11-25-c — La passation s'écrit dans la mémoire, `memory/handoff.md`, et la session neuve la reprend sur une simple demande de reprendre, sans prompt à copier

`socle handoff write` remplace `socle handoff prompt`, avec les mêmes
options (`--waiting`, `--scheduled`, `--chain`) et les mêmes bornes d'une
session programmée. Il écrit la passation dans `memory/handoff.md`, une
couche nouvelle du format (`couche=passation`), publique, sans
identifiant, dont l'estampille, l'heure `écrite` et la branche,
l'identifie quel que soit le commit qui la porte, avec la chaîne et ce
qui attend. L'agent la commite en dernier, pousse, puis lance
`socle handoff check` sans argument, qui doit la trouver en attente : une
passation non commitée, non poussée, ou suivie d'un commit absent de
l'origine, y est refusée.

Dans une session neuve, sur un premier message qui demande de reprendre
ou de continuer, quelle qu'en soit la forme, l'agent lance
`git fetch --prune origin` puis `socle handoff check` sans argument : la
commande trouve la passation la plus récente sur les branches distantes
et juge sa garde, ses arguments tirés du dépôt. En plus des refus
d'avant, elle refuse une passation déjà reprise par une autre session
dont le retrait n'est pas encore dans la branche par défaut. Une pull
request fusionnée par squash ou par rebase, sa branche supprimée, ne la
fait plus refuser : la session repart de la branche par défaut, sauf si
la mémoire d'une autre session y est entrée depuis la passation. Sans
passation, elle le dit ; acceptée, le premier commit de la session
retire `memory/handoff.md`. Avec `--ref` et `--head`, `check` juge la
garde seule, comme avant. L'état dit la passation qui attend ; aucun
budget des garde-fous n'est exigé du fichier.

À faire : passer la main selon les skills `socle-handoff` et `socle-batch` mis à jour, avec `socle handoff write` au lieu de `socle handoff prompt` ; le récap du mode « prompt à copier » dit à l'humain de demander la reprise dans une session neuve, au lieu de donner un prompt.

## 2026-11-25-b — Une réponse `valider` poussée avant le changement qu'elle autorise le couvre, sur la branche, ou fusionnée tant que la tâche qui la cite est ouverte ; l'avertissement de la réponse seule se retire

Changer la valeur qu'un test attend ou le supprimer, changer un fichier de
cas, relâcher une clé des garde-fous ou changer un fichier protégé exige
une validation de l'humain qui le nomme. La CI d'un push et le hook avant
push ne la comptaient qu'ajoutée dans leur plage : la réponse devait
partir avec son changement, dans le même push, et
`demandes.reponse-seule` avertissait quand elle partait seule. Une
réponse donnée avant le lot de son changement, dans une autre session,
n'avait nulle part où attendre : poussée, elle partait dans la branche par
défaut avec la pull request de sa session, et ne couvrait plus rien.

Tout se juge désormais depuis le point de départ du travail : l'ancêtre
commun de la tête et de la branche par défaut, ou, pour la CI qui suit une
fusion, la base de sa plage. Une validation ajoutée sur la branche depuis
ce point couvre comme une de la plage : la réponse poussée seule, puis son
changement au push suivant, passent, comme la CI de la pull request les
comptait déjà. Une validation déjà dans la branche par défaut couvre à
deux conditions, lues à ce point : une tâche ouverte du backlog la cite
par son identifiant, et ce qu'elle nomme y est tel qu'au parent du commit
qui a ajouté sa demande (un test par son corps, dans le même fichier ; un
fichier de cas ou un fichier protégé en entier ; une clé par sa valeur).
Le lot qui fait le changement clôt la tâche : fusionnée, la validation est
épuisée, et un second changement en demande une nouvelle. Une tâche écrite
sur la branche ne la rend pas : elle se lit au point de départ. Le refus
nomme les validations qui nomment le changement sans le couvrir, et
pourquoi. Sans branche par défaut lisible, ou dans un clone partiel qui
n'a pas l'historique de la demande, seule la plage compte, et le refus le
dit ; la CI tire tout l'historique. Le correctif admis par le SHA que
nomme une validation, et la liste des termes privés, ne comptent toujours
que la plage.

`demandes.reponse-seule` se retire : son avertissement dirait faux.

À faire : une réponse que l'humain donne se consigne, se commite et se
pousse dès qu'elle est donnée, sans attendre le changement qu'elle
autorise, et la tâche qui fera ce changement cite sa demande par son
identifiant. Le skill `socle-request` le dit ; sa copie est protégée,
elle est dans la demande de l'installeur.

## 2026-11-25-a — L'installeur dit qu'un module Kotlin multiplateforme ou Android n'est pas servi par les commandes JVM de la copie `kotlin`, et la spécification des adaptateurs donne les siennes

Les commandes de l'adaptateur `kotlin` supposent des modules JVM. Dans un
projet qui a aussi un module multiplateforme, `./gradlew -q test`
réussissait sans lancer les tests de ce module, que le socle disait verts ;
un module Android n'a pas `testClasses`. À l'installation comme à chaque
mise à jour, tant que la copie garde des commandes qui ne servent pas ces
modules (des tests sans `allTests` ni `jvmTest`, une compilation par
`testClasses` sous Android), l'installeur nomme les fichiers de Gradle qui
déclarent un tel module, en clair ou dans
le catalogue des versions, et renvoie à la section « Kotlin » de la
spécification des adaptateurs, qui donne les commandes selon les modules
du projet. Il avertit sans bloquer ; une copie déjà adaptée ne déclenche
rien.

À faire : rien ; l'avertissement de l'installeur, s'il paraît, dit lui-même quoi faire.

## 2026-11-24-o — Une ligne `Corrige:` ou `Fixes:` écrite hors du dernier paragraphe du message fait du commit un correctif, dont le test de régression se vérifie

Un commit est un correctif par son sujet (`fix:` par défaut) ou par un
trailer `Corrige:` ou `Fixes:`. Ce trailer ne se lisait que dans le
dernier paragraphe du message, comme git lit les trailers : une ligne
`Corrige: T-NNNN` écrite dans un paragraphe à part, avant celui des
lignes d'attribution (`Co-Authored-By: …`), ne faisait pas du commit un
correctif, et `tests.regression` sautait en silence la vérification de
son test, comme l'avertissement du hook `commit-msg`. Une telle ligne,
où qu'elle soit après le sujet, fait désormais du commit un correctif :
la CI exige son test qui échoue sur le commit parent, et le hook
`commit-msg` avertit dès le commit s'il n'en apporte aucun. Les commits
déjà fusionnés ne sont pas rejugés.

À faire : rien.

## 2026-11-24-n — L'état ne liste plus « à réécrire » une demande renvoyée qu'une autre demande cite

`socle state` listait sous « RENVOYÉE (contexte insuffisant) … à
réécrire » toute demande renvoyée, même quand une demande nouvelle
l'avait déjà remplacée et reçu sa réponse ; une session neuve, qui ne
sait que ce que l'état lui montre, pouvait la réécrire une seconde fois.
La demande qui en remplace une renvoyée la cite dans ses « Éléments
cités » (« Cited elements » en anglais), comme le format le dit
désormais ; l'état ne liste plus une demande renvoyée qu'une autre
demande décrit là. Une demande qui se cite elle-même ne compte pas.

À faire : rien.

## 2026-11-24-m — Le prompt de passation ne porte plus le lien de la session qui part

`socle handoff prompt` n'a plus d'option `--session`, et son prompt
commence par « Passation — <dépôt>, à <heure> » : la session neuve ne se
servait pas du lien de la session qui part (sa garde ne lit que la
branche, la tête et l'heure, et les commits portent déjà le lien de leur
session), et d'un autre compte il ne s'ouvrait même pas. Le skill
`socle-handoff` ne le fait plus passer.

À faire : rien ; le skill `socle-handoff` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-24-k — Le skill des lots attend la CI du commit poussé, par son SHA

L'étape 3 du skill `socle-batch` faisait attendre `success` sur le SHA
court du commit de tête dans la ligne « CI » de `socle state`. Cette
ligne suit la tête locale : un commit fait pendant l'attente la
déplaçait, elle disait « aucune exécution » sur un commit que la CI
n'avait pas reçu, et l'agent attendait encore une CI finie depuis
longtemps. Le skill fait désormais attendre la CI du commit poussé, par
son SHA (`gh run list --commit <sha>`).

À faire : rien ; le skill `socle-batch` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-24-j — Une entrée du journal ne note aucun geste futur pour l'humain

Une entrée du journal qui notait un geste à venir pour l'humain (« la
branche à supprimer après la fusion ») se recopiait plus tard, dans un
récap, sans être vérifiée : une branche déjà supprimée lui était encore
donnée à supprimer. Le format de la mémoire (`FORMAT.md`, section
« Journal ») et la section du socle d'`AGENTS.md` le disent désormais :
une entrée dit ce qui s'est passé, et ce qui revient à l'humain, l'état
seul le calcule, vérifié au moment où il le dit.

À faire : rien.

## 2026-11-24-i — La fin de tour refuse un récap qui donne à supprimer une branche que l'origine n'a plus

L'agent donnait parfois à l'humain, dans « Pour toi », une branche à
supprimer que l'origine n'avait déjà plus : reprise d'une entrée du
journal, d'un récap d'avant ou d'une référence que le clone garde faute
d'élagage, sans la vérifier ; l'état, lui, les vérifie déjà. Le hook de
fin de tour lit désormais, dans la partie « Pour toi » du dernier
message, hors de ses blocs de code, chaque ligne qui parle de supprimer
une branche (sauf une branche locale), et cherche sur l'origine chaque
nom de branche écrit entre accents graves (`git ls-remote --heads
origin`, seulement s'il y en a un). Une branche absente fait refuser la
fin de tour, une fois : la retirer de « Pour toi ». Une origine qui ne
répond pas ne refuse rien ; un avertissement le dit.

À faire : rien.

## 2026-11-24-h — Une dispense écrite hors du dernier paragraphe du message : le refus nomme le commit et dit où l'écrire

Les trailers ne se lisent que dans le dernier paragraphe du message de
commit, comme git les lit. Une ligne `Dispense-doc:` ou `Dispense-test:`
écrite dans un paragraphe à part, avant celui des lignes d'attribution
(`Co-Authored-By: …`), ne dispense donc rien ; le refus de
`docs.correspondance` ou de `tests.code-teste` redemandait jusqu'ici le
trailer, sans dire qu'il l'avait vu. Il nomme maintenant le commit qui
porte la ligne (son SHA court ; au hook `commit-msg`, le commit en cours)
et dit de la mettre dans le dernier paragraphe, avec les autres
trailers, les lignes d'attribution comprises.

À faire : rien.

## 2026-11-24-g — L'état dit si la branche par défaut refuse le push forcé et sa suppression, et le guide les fait refuser

Hors du hook de l'agent, seul l'ensemble de règles de GitHub refuse un
push forcé sur la branche par défaut, ou sa suppression ; l'état n'y
lisait que la CI exigée et la revue des propriétaires du code. La ligne
« branche » de `socle state` dit désormais le push forcé et la
suppression refusés, permis ou inconnus (une protection classique dont
le détail ne se lit pas) ; permis, l'un ou l'autre devient une action de
l'humain, avec les cases à cocher dans l'ensemble de règles, « Block
force pushes » et « Restrict deletions », et le lien de la page. L'étape
4 du guide les fait cocher avec la CI exigée.

À faire : rien ; l'état demande à l'humain, s'il y a lieu, de faire
refuser le push forcé et la suppression de la branche par défaut.

## 2026-11-24-f — La ligne « CI » de l'état dit l'exécution du commit de tête, pas la dernière de la branche

La ligne « CI » de `socle state` disait la dernière exécution de la
branche, par son nom : après la fusion de la pull request, la branche
repartie de la branche par défaut y lisait encore l'ancienne tête, et une
boucle qui attendait `success sur <sha court>` du commit de tête
n'aboutissait jamais. Elle cherche désormais les exécutions du commit de
tête lui-même (`gh run list --commit`), et dit qu'il n'en a aucune
plutôt que celle d'un autre. Quand il en a plusieurs, la CI et la
distribution après une fusion par exemple, elle dit la pire : un échec,
puis ce qui tourne encore, puis le succès ; `success` ne se lit qu'une
fois toutes réussies.

À faire : rien.

## 2026-11-24-e — L'état ne dit plus une branche gardée par une branche de travail que l'origine n'a plus

L'état disait d'une branche distante qu'elle était « déjà contenue dans
`origin/<travail>`, la branche de travail poussée : son contenu ne se
perd pas », même quand l'origine n'avait plus cette branche de travail,
fusionnée par écrasement puis supprimée, ou supprimée sans fusion : la
référence du dernier fetch la gardait. Supprimer l'autre branche en
aurait perdu les commits. L'état demande déjà à l'origine les branches
qu'elle a encore ; il ne dit plus une branche gardée que si l'origine a
encore la branche de travail qui la garde. Inactive, la branche que plus
rien ne garde se signale comme les autres, à examiner.

À faire : rien.

## 2026-11-24-d — Le skill des lots : le test contraire nommé avant le lot, et la tâche qu'une revue ouvre placée dans un lot

Deux règles de `socle-batch`, « Former et annoncer » et la clôture d'un
lot. Une tâche qui change un comportement nomme, dès son écriture, le
test qui affirme le contraire, et la demande qui autorise à le changer
se pose aussitôt, avant le lot : le lot ne s'arrête plus en son milieu
sur ce conflit. Le format de la mémoire (`FORMAT.md`) le dit aussi, là
où il dit ce qu'est une tâche. À la clôture d'un lot, une tâche que sa
revue a ouverte rejoint le prochain lot dont la règle s'applique, sinon
un lot neuf dans le jalon de son besoin : elle ne reste plus hors de
tout lot.

À faire : rien ; le skill `socle-batch` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-24-c — La session suivante se programme seule : la passation programmée, `socle handoff` et sa garde

À la fin d'un lot, près d'une limite d'usage ou avant une attente de
plus d'une heure, l'agent range, puis passe la main à une session neuve
selon l'un de deux modes, que l'humain change en le disant. Par défaut,
en session cloud de Claude Code, la session programmée : l'agent crée
lui-même la session suivante et programme son prompt, tout de suite ou
à la remise à zéro d'une fenêtre déjà à 15 % (cinq heures) ou à 75 %
(semaine). La chaîne s'arrête, et le récap donne le prompt à copier,
quand le lot suivant n'a aucune tâche prête, après deux lots menés sans
message de l'humain, ou si la plateforme refuse de créer la session.
L'autre mode, le prompt à copier, est celui d'avant : l'humain colle le
prompt dans une session qu'il ouvre ; y passer annule ce qui est
programmé. Le skill nouveau `socle-handoff` dit les modes, le moment,
les bornes et les deux appels ; « Changer de session » de `socle-batch`
s'y réduit au rangement, et un agent sans l'humain pour compacter change
de session sans l'attendre.

Le prompt vient d'une commande nouvelle : `python3 .socle/socle handoff
prompt` refuse tant que la tête locale n'est pas poussée, nomme la
branche distante, sa tête et l'heure, en UTC, puis donne le prompt de
session neuve, le lot et ses tâches lus dans l'état ; avec
`--scheduled`, il refuse aux deux premières bornes. Dans la session
neuve, `python3 .socle/socle handoff check`, après `git fetch`, refuse,
en disant pourquoi, si quelqu'un a poussé sur la branche depuis la
passation, ou si une autre branche distante porte un commit daté
d'après elle qui touche la mémoire sans être dans la tête passée : une
autre session travaille sur le projet. Une pull request fusionnée par
un commit de fusion pendant l'attente fait repartir la session de la
branche par défaut ; fusionnée par squash, la garde refuse. L'auto-test
(`socle selftest`) injecte un défaut pour chacun de ces refus. Une session
partie d'un prompt de passation que sa garde accepte continue la pull
request ouverte de sa branche, qui devient la sienne. Au réveil après
une limite, `socle-resume` appelle la même garde, et au premier tour il
dit à l'humain une passation qui attend.

À faire : dire à l'humain, dans le récap de la mise à jour, qu'à la fin
d'un lot l'agent programme désormais lui-même la session suivante, et
qu'il garde le prompt à copier en le disant ; s'il le dit, écrire la
consigne au chantier actif, et son texte exact au journal. Les skills
`socle-batch`, `socle-handoff` et `socle-resume` et les instructions
sont des copies protégées, dans la demande de l'installeur.

## 2026-11-24-b — L'auto-test ne fait plus échouer la CI au hasard sur un clone de son projet d'essai

L'auto-test du socle joue ses cas sur plusieurs fils, chacun dans un
clone du même projet d'essai, où d'autres cas poussent en même temps.
Le clone était local : il lisait le dossier des objets de l'origine, où
la quarantaine d'un push en cours change sous lui, et échouait quelques
fois sur cent (« hardlink different from source », « failed to copy
file »). Et il était hors de la garde du cas : son échec faisait tomber
l'auto-test entier, et le job de la CI avec lui, sans que rien soit
faux dans le projet. Les clones passent maintenant par le protocole de
git (`--no-local`), qui ne lit pas ce dossier, et un clone qui échoue
n'échoue que son cas.

À faire : rien.

## 2026-11-24-a — La revue n'envoie au backlog que ce qui est important et vu, ou irréversible

Le tri des constats d'une revue change. Les bloquants se corrigent
toujours dans le lot. Un autre constat ne va plus au backlog parce qu'il
peut se produire dans l'usage normal du projet : il y va seulement s'il
est important et a été vu en usage réel (une session, une CI, un message
de l'humain le montre), ou si son effet serait irréversible (une perte
de données, un push sur la branche par défaut, une suppression). Tout
autre s'écarte, dont un cas que le relecteur imagine sans l'avoir vu
et une légère gêne que l'agent règle lui-même ; en cas de doute, il s'écarte, et il revient s'il est vu. La
consigne du relecteur, le skill `socle-review`, les instructions et le
guide le disent : une revue cesse de remplir le backlog de cas limites.

À faire : rien ; le skill `socle-review` et les instructions sont des
copies protégées, dans la demande de l'installeur.

## 2026-11-23-f — La reprise couvre l'attente à heure bornée et le réveil d'un travail interrompu

Le skill `socle-resume` couvre deux cas que sa règle laissait. Un tour
qui finit en attendant un événement dont l'agent connaît l'heure au plus
tard (un rappel, une commande en arrière-plan, une CI) garde ses deux
réveils, repoussés après cette heure : si une limite refuse le tour de
l'événement, le réveil le fait reprendre à la levée, au lieu de laisser
la session arrêtée jusqu'au retour de l'humain. Et au réveil d'un
travail que l'humain a interrompu, si le contrôle de fin de tour refuse
sur des contrôles en échec, l'agent le dit en une ligne, sans finir ce
travail ni réarmer ses réveils. Au réveil, les messages de l'humain se
lisent depuis le dernier travail de l'agent, celui qui a provoqué le
refus compris, et le réveil qui a tiré, éteint, se réarme.

À faire : rien ; le skill `socle-resume` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-23-e — socle consumption compte les messages que l'humain a tapés pendant une limite

Dans sa section des fenêtres de cinq heures closes par un refus, `socle
consumption` dit combien de messages l'humain a tapés entre le refus et
la levée de la limite : refusés, ils ne se lisent ensuite que dans la
transcription. Un message tapé se reconnaît, comme dans le skill
`socle-resume`, à `origin.kind`, qui vaut `human`.

À faire : rien.

## 2026-11-23-d — La reprise dit à l'humain les réveils qu'une session archivée a laissés

Le skill `socle-resume` lit les tâches programmées au premier tour d'une
session, comme après un compactage. Les réveils de reprise d'une
session archivée du même dépôt, qui tireraient pour rien, se disent à
l'humain avec leurs heures ; l'agent ne les désactive qu'à sa demande.
Le skill dit où l'humain retrouve lui-même ces tâches : la liste des
tâches programmées de son compte, claude.ai/code/routines.

À faire : rien ; le skill `socle-resume` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-23-c — Sans list_events, la coupure lue dans la transcription est le premier refus après le dernier appel du modèle

Le skill `socle-resume` précise la lecture de la transcription locale
quand la session n'a pas l'outil `list_events`. Plusieurs refus peuvent
se suivre : la coupure est le premier enregistrement `quotaLimits` qui
suit le dernier appel du modèle, et tout message tapé par l'humain
ensuite compte, même suivi d'un autre refus. Un message tapé se
reconnaît à `origin.kind`, qui vaut `human`. Une transcription qui n'a
pas le tour d'avant, celle d'un conteneur remplacé, vaut absence de
transcription : la conversation décide.

À faire : rien ; le skill `socle-resume` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-23-b — Le démarrage ne dit plus débranchés des hooks git désignés par leur chemin absolu

Le démarrage disait « hooks git non branchés » quand `core.hooksPath`
désignait les hooks du socle par le chemin absolu de `.socle/git-hooks`
à la racine du projet, comme on l'a vu après le redémarrage d'un
conteneur cloud, alors qu'ils tiraient. Il les tient désormais pour
branchés. Un autre chemin, ceux d'un autre worktree compris, reste un
choix local : le démarrage le signale toujours, sans le récrire.

À faire : rien.

## 2026-11-23-a — Sans list_events, la reprise lit dans la transcription locale si la session a été coupée par une limite

Le skill `socle-resume` donne au réveil une source de plus quand la
session n'a pas l'outil `list_events` : la transcription que Claude Code
tient pour le projet, le `.jsonl` le plus récent de son dossier sous
`~/.claude/projects/`. Le tour d'avant a fini sur une limite si un
enregistrement qui porte `quotaLimits`, le refus, le clôt ; son
horodatage est l'heure de la coupure, que le récap donne au lieu d'« une
heure inconnue », et les messages tapés depuis par l'humain sont ceux qui
le suivent. Sans transcription, la conversation seule décide, comme
avant.

À faire : rien ; le skill `socle-resume` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-22-j — Le relecteur à froid d'une demande répond en un seul message, sans outil

Le skill `socle-request` borne ce que fait le relecteur à froid d'une
demande : son seul message reste le dossier de `socle review --request`,
et il rend sa lecture en un seul message, sans lancer d'outil. Mesurée
ainsi, une relecture ne lit rien du projet hors de son dossier et ne
coûte que le prix fixe d'un sous-agent, son dossier et sa réponse,
environ le tiers d'un relecteur de lot. Un compte rendu de sous-agent
qui compte un outil lancé dit une lecture qui n'était pas à froid, et le
récap le dit.

À faire : rien ; le skill `socle-request` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-22-i — Une commande dit ce qu'une session de Claude Code a coûté, et ce qui l'a fait coûter

`python3 .socle/socle consumption` lit les transcriptions que Claude Code
tient pour le projet, ou celles d'un dossier donné en argument, et
imprime en Markdown ce que la session a coûté, par jour et par modèle,
la conversation principale et les sous-agents à part, et ce qui l'a fait
coûter : la taille du contexte relu à chaque appel, les reprises après
une pause, les compactages, et ce que le socle injecte dans la
conversation. Le coût est pondéré au tarif public, une hypothèse que des
options changent ; des relevés de la fenêtre de cinq heures (`--point`)
disent ce que vaut un point de la limite d'usage. Le rapport ne porte que
des agrégats, jamais un texte de la conversation. Le guide dit quand
s'en servir.

À faire : rien, sauf quand l'humain demande ce qu'une session a coûté,
ou pourquoi une limite d'usage est tombée si tôt : lancer
`python3 .socle/socle consumption` et lui en donner la sortie.

## 2026-11-22-h — En session cloud, un échec de l'historique du clone ne se repaie plus à chaque reprise

En session cloud, le hook de démarrage complète un clone superficiel
(`git fetch --unshallow`) en 120 secondes au plus. Un fetch qui pendait
les reprenait à chaque démarrage du même conteneur, une reprise ou un
compactage. Un échec, délai dépassé ou code non nul, se marque désormais
à côté de la trace des hooks : le démarrage suivant du même conteneur ne
retente l'historique que 15 secondes, et la ligne `!!` dit, comme avant,
la commande à relancer à la main avant de commiter. Les outils de
l'adaptateur ont le reste du délai du démarrage, 270 secondes en tout :
au moins 140 au premier démarrage, 245 à une reprise.

À faire : rien.

## 2026-11-22-g — Le guide dit comment importer un journal numéroté comme celui du socle

Un projet qui tenait déjà un journal dont les entrées ont la forme de
celles du socle (`J-`, une date et une lettre) ne savait ni quelles
lettres prennent ses entrées importées, ni comment citer les anciennes
avant leur migration, que le contrôle des références dit inexistantes.
Le guide le dit désormais, dans sa référence, après le projet adopté :
une entrée importée garde son identifiant, sauf un jour que le journal
du socle a déjà, où elle prend les lettres qui suivent les siennes, ses
citations récrites dans le même commit, sauf dans le journal, les
décisions et les demandes, où l'entrée de la migration donne la
correspondance ; avant la migration, une citation nouvelle nomme
l'entrée par son fichier, sa date et sa lettre : un jour qui se heurte,
son identifiant désignerait en silence l'entrée du socle.

À faire : rien, sauf si le projet tenait un tel journal : proposer à
l'humain sa migration, selon le guide (« Un journal d'avant le socle »).

## 2026-11-22-f — Le guide dit qu'une case qui livre une demande, un relevé ou une entrée de la mémoire se vérifie par ce qu'elle produit

Le format de la mémoire et la consigne du relecteur le disaient déjà :
une case du « Fait quand » d'une tâche dont le livrable est une demande
posée, un relevé écrit ou une entrée de la mémoire récrite se vérifie par
ce qu'elle produit, que la case nomme, et non par un test. Le guide de
l'humain disait encore que tout « Fait quand » se vérifie par un test ;
il dit désormais l'exception.

À faire : rien.

## 2026-11-22-e — L'installeur ne réaffiche plus en entier un écart de politique déjà montré

À chaque mise à jour, l'installeur montrait en entier ce qui sépare la
politique du projet du gabarit de cette version, même quand l'écart
n'était fait que des lignes que l'humain y a écrites exprès, déjà
montrées à la mise à jour précédente. Il compare désormais aussi la
politique au gabarit de la copie du moteur du dernier commit : si chaque
ligne changée de l'écart y figurait déjà, une ligne seule le dit, avec
leur nombre et la commande qui le montre en entier ; sinon, ou sans
copie commitée, l'écart s'affiche en entier, comme avant.

À faire : un écart montré en entier contient au moins une ligne que le
gabarit de cette version change : la montrer à l'humain, qui seul écrit
la politique.

## 2026-11-22-d — L'installeur dit en une ligne qu'une adoption vide n'a rien à inscrire

Une adoption qui ne trouvait aucun contrôle en échec, ou une mise à jour
d'un projet adopté dont la liste `[adoption] warn_only` était vide, ne
disait rien de l'adoption : pour savoir qu'il n'y avait rien à inscrire,
il fallait un essai à blanc. L'installeur le dit désormais d'une ligne :
« adoption : aucun contrôle en `[adoption] warn_only`, aucun constat à
tolérer : rien à inscrire ». Un projet jamais adopté n'en reçoit pas.

À faire : rien.

## 2026-11-22-c — La fusion des réglages garde la commande du projet placée dans un bloc du socle

À l'installation comme à chaque mise à jour, l'installeur remplace dans
`.claude/settings.json` les hooks du socle et garde ceux du projet. Il
retirait pourtant tout bloc de hooks qui portait une commande du socle,
et avec lui une commande du projet placée dans le même bloc (un `bash
tools/lint.sh` à côté du hook `Stop` du socle, par exemple), sans le
dire. Il ne retire plus d'un bloc que les commandes du socle, garde le
bloc s'il lui en reste, et nomme la commande gardée comme un hook du
projet dans son propre bloc. Relancé, il ne duplique rien.

À faire : si une commande du projet a disparu de `.claude/settings.json`
à une mise à jour précédente, le dire à l'humain : lui seul la remet, le
fichier étant protégé.

## 2026-11-22-b — L'installeur dit l'adaptateur nommé que la copie de son langage remplace

Un adaptateur nommé par `--adapter`, un fichier ou un adaptateur
maintenu, du langage d'une copie déjà posée dans `.socle/adapters/`
devient cette copie, que la mise à jour rafraîchit ou garde : il n'est
pas posé. L'installeur ne le disait pas, et son journal ne nommait que
la copie. Il le dit désormais d'une ligne `!!`, de la forme de celle de
la copie principale : l'adaptateur écarté, la copie gardée, et comment
la remplacer. Un adaptateur détecté en automatique devient la copie sans
que l'installeur en dise plus.

À faire : si l'installeur dit qu'un adaptateur nommé n'est pas posé, le
dire à l'humain : la copie gardée reste celle du projet, et la remplacer
se fait comme la ligne le dit, par une demande sur un projet équipé.

## 2026-11-22-a — À une mise à jour, l'installeur n'imprime en entier que les notes de version qui demandent quelque chose

À chaque mise à jour, l'installeur imprimait en entier chaque note de
version que la copie du moteur du projet n'avait pas, même celles qui ne
demandent rien : souvent plus de la moitié de ce qu'il imprimait. Il
n'imprime désormais en entier, d'abord, que celles dont « À faire »
demande quelque chose ; des autres, dont « À faire » est « rien. », ou
« rien ; » suivi d'une précision, une ligne chacune, leur titre, sous
une ligne qui dit combien elles sont et le fichier où les lire. Toute
autre forme, « rien, sauf si … » comprise, s'imprime en entier. Le
message de commit qu'il propose nomme toujours toutes les entrées.

À faire : lire les notes que l'installeur imprime en entier, et faire ce
que chacune demande ; une note qu'il ne nomme que par son titre ne
demande rien, et se lit dans le fichier qu'il nomme quand elle sert.

## 2026-11-21-d — L'installeur nomme le hook de fin de tour que le projet a déjà

L'installeur garde les hooks que le projet déclare lui-même dans
`.claude/settings.json`, à côté de ceux du socle, et signalait déjà un
état au démarrage propre au projet. Il ne disait rien d'un hook `Stop`
propre au projet : celui-ci tire à chaque fin de tour à côté de celui du
socle, et, s'il lance les mêmes vérifications, chaque fin de tour les
paie deux fois. À l'installation comme à la mise à jour, l'installeur le
nomme désormais, d'une ligne qui dit qu'il peut doubler celui du socle.

À faire : si l'installeur nomme un hook de fin de tour du projet, le
dire à l'humain : lui seul le retire de `.claude/settings.json`, ou n'y
laisse que ce qui est propre au projet, si le hook du socle fait déjà
le reste.

## 2026-11-21-c — « Et maintenant » ne fait plus commiter les fichiers protégés d'une mise à jour avant sa demande

En session cloud, une mise à jour qui change des fichiers protégés
disait à la session qui a dû ajouter le dépôt du socle d'y commiter,
pousser la branche et ouvrir la pull request, la demande se posant
ensuite dans une session neuve. Le hook avant commit refuse pourtant un
fichier protégé changé qu'aucune demande en attente ne couvre : cette
session ne pouvait pas faire ce qu'on lui disait. Elle n'y commite
désormais les fichiers protégés qu'après y avoir posé la demande, en
deux temps comme toute session, quand la branche par défaut exige la CI
du socle ; sinon, elle n'y commite rien, et la mise à jour se refait
dans une session neuve sur le seul dépôt du projet, le dépôt du socle
cloné sans y être ajouté.

À faire : rien.

## 2026-11-21-b — Une mise à jour ne pose plus un second adaptateur du langage d'une copie déjà là

Un projet dont Python est un langage de plus que le principal a sa copie
`.socle/adapters/python.toml`. Quand un `conftest.py` y apparaissait,
une mise à jour avec `--adapter auto` détectait `python-pytest` et en
posait la copie à côté : deux adaptateurs du même langage, dont les
motifs se recouvrent, que le contrôle `adaptateur.recouvrement` refusait
ensuite. L'installeur ne comparait le langage d'un adaptateur détecté ou
nommé qu'à celui de l'adaptateur principal ; il le compare désormais
aussi à celui de chaque copie déjà posée, et un adaptateur de ce langage
est cette copie, qu'il rafraîchit ou garde comme avant.

À faire : rien, sauf si une mise à jour précédente a posé dans
`.socle/adapters/` un second adaptateur du langage d'une copie déjà là
(`adaptateur.recouvrement` en échec) : proposer alors à l'humain, par une
demande, de retirer celle des deux que le projet n'a pas choisie.

## 2026-11-21-a — Relancé avant le commit d'une mise à jour, l'installeur nomme encore ses notes de version

L'installeur lisait les notes de version déjà vues dans la copie du
moteur de l'arbre. Relancé avant le commit de la mise à jour (après
`git fetch --unshallow`, ou pour corriger `--adapter`), il y trouvait
déjà la copie nouvelle et ne voyait plus de notes nouvelles : le message
de commit qu'il propose, comme l'étape qui ouvre l'agent, ne les
nommait plus. Il les lit désormais dans la copie du moteur du dernier
commit ; dans l'arbre seulement quand le dépôt n'a pas de commit, ou que
le dernier n'a pas de copie du moteur.

À faire : rien.

## 2026-11-20-r — Le skill `socle-batch` fait attendre, après une fusion par l'agent, les workflows qu'elle lance

Une fusion sur la branche par défaut peut lancer un déploiement ou une
publication ; s'il échouait, rien ne le disait, et l'agent passait au lot
suivant. L'étape de la fusion du skill `socle-batch` le dit désormais :
l'agent qui fusionne lui-même sa pull request, quand la politique le
permet, attend ensuite les workflows que la fusion lance sur la branche
par défaut, comme il attend la CI, et son récap dit s'ils ont réussi.
Qui fusionne, l'étape le lit dans la politique, et non plus dans les
instructions du projet.

À faire : rien ; le skill `socle-batch` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-20-q — La fusion de sa pull request par l'agent, une option de la politique que l'humain active

Le hook refuse à l'agent la fusion d'une pull request, comme les autres
actions externes. La politique que pose l'installeur porte désormais en
commentaire, dans sa section `[irreversible]`, la ligne `tools` qui la
lui laisse : la liste des outils externes du moteur, moins la fusion.
L'humain seul l'active, en la décommentant ; le guide (« La fusion par
l'agent ») dit à quelles conditions l'agent fusionne alors sa propre
pull request, et ce qu'il vérifie ensuite. Le hook ne change pas : sans
la ligne, la fusion reste refusée. La politique d'un projet installé ne
se réécrit pas ; à cette mise à jour, le diff de la politique montre la
ligne.

À faire : rien, sauf si l'humain veut que l'agent fusionne lui-même sa
pull request. Il écrit alors lui-même cette ligne dans la section
`[irreversible]` de `.socle/policy.toml`, et l'approuve comme tout
changement protégé ; l'agent ne l'écrit pas, il peut la lui donner :

```toml
tools = ['mcp__github__(delete_file|create_repository|fork_repository|create_release|push_files|create_or_update_file|enable_pr_auto_merge)']
```

Un projet qui a déjà écrit cette ligne n'a rien à faire.

## 2026-11-20-p — Supprimer la branche distante ne remet plus à neuf la plage d'un push

Le hook avant push juge la plage qui part depuis le commit distant ; une
branche absente en face se jugeait contre la branche par défaut, où un
test que seule la branche a ajouté n'a pas de valeur antérieure. Supprimer
la branche distante laissait donc réécrire ce qui y avait été poussé. Le
hook garde désormais, quand il laisse passer un push, le commit poussé
vers chaque référence distante, dans `.git/socle/pushed.json` (le
répertoire git commun des worktrees, non versionné) ; une branche
distante disparue dont ce commit n'est pas dans la branche par défaut se
juge depuis lui, et le refus dit que supprimer la branche n'est pas une
issue. Une branche fusionnée par un commit de fusion, repartie de la
branche par défaut sous le même nom, se juge comme une branche neuve ;
après une fusion par écrasement (squash) ou par rebase, le commit gardé
reste hors de la branche par défaut, et la branche repartie sous le même
nom se juge depuis lui : plus strict, jamais moins ; la sortie est un
autre nom de branche. Un clone qui n'a rien poussé depuis la mise à jour
se juge comme avant.

À faire : rien.

## 2026-11-20-o — Le dossier de la revue d'une branche qui a fusionné la branche par défaut ne montre que le lot

Une branche déjà poussée qui fusionnait la branche par défaut en cours
de lot donnait au relecteur, avec le lot, le code et les entrées closes
que la fusion apportait. `socle review` mesure désormais le diff et les
sujets du lot depuis la fusion refaite sur son début (`git merge-tree
--write-tree`, git 2.38), et une note le dit ; le diff d'une seconde
revue (`--since`) aussi, et ses messages ne gardent que les commits de
la branche. Une fusion qui ne se
refait pas sans conflit, ou un git plus ancien, laisse le dossier
d'avant, et la note dit qu'il montre aussi ce que la fusion a apporté.

À faire : rien.

## 2026-11-20-n — Le résumé de la CI d'une pull request donne le lien d'une demande posée sur sa branche

Sur une pull request, la CI tourne sur une HEAD détachée, le commit de
fusion que GitHub prépare ; le lien d'une demande y visait la branche
par défaut, où une demande posée sur la branche n'est pas encore : le
résumé de l'exécution (`socle roadmap --format markdown`) la donnait sans
lien. Quand `GITHUB_HEAD_REF` est là, le lien vise désormais, pour le dépôt
que la CI a extrait (`GITHUB_WORKSPACE`), la tête de la pull request, le second parent du commit de fusion.

À faire : rien.

## 2026-11-20-m — `socle renumber` répare une collision née d'un rebase

Après un rebase ou un cherry-pick, deux entrées portaient le même
identifiant : `socle renumber` refusait (« existait avant la branche »),
ou renumérotait les deux, avec les mentions de celle qui était déjà là.
Il renumérote désormais celle qu'ajoute la branche, celle qui manque à
la base ou au dernier commit poussé, et ne change que les lignes que la
branche a ajoutées : l'autre entrée et ses mentions restent telles
quelles.

À faire : rien.

## 2026-11-20-l — `socle new` ne reprend pas un identifiant qu'un correctif suivi du dépôt crée

Une passation range en correctifs (`git format-patch`) les commits pas
encore relus ; une entrée écrite avant leur application prenait le
numéro d'une entrée qu'ils créent, et le correctif appliqué en
définissait deux. Le calcul d'un identifiant (`socle new`, une
demande, `socle renumber`) saute désormais les titres
d'entrée qu'un correctif suivi du dépôt (`*.patch`, `*.diff`) ajoute à
un fichier de la mémoire.

À faire : rien.

## 2026-11-20-k — Un titre qui finit par un dièse collé à un mot le garde

Le lecteur de la mémoire retirait tout dièse en fin de titre : une
entrée intitulée « … dans un projet C# » se lisait « … dans un projet
C ». Seule une fermeture précédée d'une espace (`## Titre ##`) se
retire désormais, comme en Markdown. Les empreintes des entrées ne
changent pas : elles se calculent sur le texte brut ; celle d'un index
change si l'un de ses titres finit ainsi.

À faire : rien ; une citation d'index que ce changement périme se
refuse avec la commande qui la relit.

## 2026-11-20-j — Une forme du shell que le hook ne juge pas ne se liste ni ne se signale plus : le guide garde le modèle de menace du hook

Le skill `socle-review`, la consigne du relecteur de `socle review` et
la section du socle d'`AGENTS.md` ne disent plus la forme du shell qu'un
agent n'écrit pas : la revue ne la cherche pas, et une forme trouvée
s'écarte comme tout constat exotique, sans ligne qui la nomme au récap ni
signalement au dépôt du socle. Le guide (`python3 .socle/socle help`)
perd la liste des formes connues que le hook ne juge pas et les phrases
qui disaient quand un trou du hook ouvre une entrée du backlog ; il garde
ce que juge le hook, ce qu'il refuse de ne pas savoir lire, et ce qu'il
ne modélise pas, que rattrape le contrôle des fichiers protégés.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur, et la section du socle d'`AGENTS.md` se
régénère avec la mise à jour. Une forme déjà nommée dans un récap ne se
signale pas.

## 2026-11-20-i — Le skill `socle-review` fait demander à l'humain s'il veut Fable pour le relecteur d'un lot implémenté sur Fable

Un lot que l'humain a fait implémenter sur Fable (le lot, pas la session
qui orchestre) : l'agent lui demande, avant la revue, s'il veut aussi
Fable pour le relecteur. Hors de ce cas, la règle ne change pas : le
modèle le plus capable jusqu'à Opus, jamais un moindre que celui qui a
implémenté, et Fable seulement si l'humain le demande.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-20-h — Le skill `socle-batch` situe le réveil en session cloud, forme en jalon ce qu'une session ne mène pas, renvoie au tri de `socle-review` et donne aux sous-agents la ligne « Économie »

Le skill `socle-batch` change en cinq points :

- une attente annoncée a son réveil en session cloud (`send_later`), le
  seul lieu où l'outil existe ; ailleurs, la ligne `Ensuite :` du récap
  la dit, et l'humain relance l'agent ;
- un ensemble qu'une session ne mène pas se forme en jalon, ses lots
  dessous ;
- les constats de la revue qui ne bloquent pas suivent le tri de
  `socle-review`, au backlog ou écartés, au lieu d'aller tous au
  backlog ;
- la consigne des sous-agents porte la ligne « Économie : lire ce qui
  sert, pas les fichiers entiers ; pas de suite complète relancée sans
  raison » ;
- un sous-agent ne reçoit jamais Fable, sauf si l'humain le veut.

À faire : rien ; le skill `socle-batch` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-20-g — Un test changé sous sa demande en attente se commite et se pousse, la CI du socle exigée

Un test supprimé, ou dont la valeur attendue change, ou un cas d'un
fichier de cas déclaré, qu'une demande en attente nomme ne quittait pas
l'arbre de l'agent : `tests.attendus` ne le tolérait qu'à la fin du tour.
Il se tolère désormais comme un fichier protégé sous sa demande en
attente : si la branche par défaut exige la CI du socle avant toute
fusion, il se commite et se pousse dès que la demande qui le nomme est
poussée telle quelle, et la CI le refuse jusqu'à la réponse de l'humain,
qui le lit dans la pull request. Sans cette protection, rien ne change :
le commit et la CI attendent la réponse. Un commit sans demande poussée
reste refusé.

À faire : rien.

## 2026-11-20-f — Le relecteur à froid d'une demande reçoit le modèle le plus capable jusqu'à Opus, à son lancement

Le skill `socle-request` faisait relire une demande à froid par un
sous-agent du modèle de la session, que la règle du modèle de
`socle-batch` peut faire moins coûteux. Comme le relecteur d'un lot, il
reçoit désormais explicitement à son lancement (`model`) le modèle le
plus capable disponible jusqu'à Opus, quel que soit celui de la session,
sur la dernière version de sa famille ; Fable seulement si l'humain le
demande. Le récap nomme le modèle : `Relecture à froid (<modèle>) : …`.

À faire : rien ; le skill `socle-request` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-20-e — `socle decision --unprompted` consigne une décision que l'humain donne sans qu'on la lui ait demandée

`socle decision` exigeait une réponse de base ou une option nommée par la
question : une décision que l'humain donnait de lui-même se consignait
sous `valider`, avec une « question posée » inventée. `socle decision "<la
décision en une phrase>" --unprompted --relayed --by <nom> --quote-file
<fichier>` l'écrit sans question ni réponse à choisir : son texte exact
sous la section `Décision donnée`, et la réponse `valider` que le moteur
pose, son texte cité. Elle autorise ce qu'elle nomme comme une demande
validée. Le titre ne cite pas seul un identifiant que le texte de
l'humain ne cite pas. Le skill `socle-request` et le guide le disent.

À faire : rien ; le skill `socle-request` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-20-d — L'état et le rappel de fin de tour avertissent d'un lot ouvert qui attend plus de tâches qu'une session n'en mène

Un lot ouvert qui attend encore plus de tâches ouvertes, en cours ou
bloquées que `[batches] max_tasks` des garde-fous, 9 par défaut, se dit
dans l'état, avec ce qui demande d'agir, et dans le rappel de fin de
tour, sous l'ordre du backlog : une ligne nomme chaque lot et son
compte, et dit de le couper en lots, ou d'en faire un jalon et de
former ses lots dessous. Un avertissement, jamais un échec. Le seuil se
règle comme `[verify] fast_max_seconds` : le baisser est libre, le
relever exige une demande validée.

À faire : rien, sauf si l'état signale un lot : le couper à sa
prochaine annonce. La clé, que l'installeur nomme à la mise à jour, se
déclare au besoin dans `.socle/guardrails.toml`.

## 2026-11-20-c — Le recul n'est plus exigé : `socle review` écrit les passes d'un lot et le contrôle du backlog le laisse se clore sans lui

`socle review` écrit chaque passe d'un lot dans sa section « Revues »
sans exiger le recul de la précédente : ni paragraphe « Recul : », ni
regard du relecteur sur les bloquants (`· même cause`, `· cause
nouvelle`), ni arrêt sur une demande qui cite le lot. Le contrôle
`memoire.backlog` laisse se clore `fait` un lot relu sans recul. Le
dossier d'une passe au-delà de la première est celui de toute passe : il
ne donne plus au relecteur les causes des passes d'avant. La section
« Revues » garde ses passes, leurs commits et leurs lignes `- Bloquant :`
et `- Ouvre :` ; une ligne de bloquant écrite sous une autre forme reste
refusée. Un recul et des marques de cause déjà écrits restent dans le
lot, lus comme du texte. Les skills `socle-review` et `socle-batch` et le
guide ne disent plus le recul.

À faire : rien ; les skills `socle-review` et `socle-batch` sont des
copies protégées, dans la demande de l'installeur. Un lot arrêté sur une
demande ne l'attend plus que si son `après` la nomme.

## 2026-11-20-b — L'installeur fait ignorer par git les worktrees des sous-agents

Le skill `socle-batch` lance ses sous-agents dans des worktrees, que
Claude Code pose sous `.claude/worktrees/` ; non ignorés, ils paraissent
dans `git status` comme des fichiers à commiter. L'installeur ajoute
`/.claude/worktrees/` au `.gitignore` du projet, sous un commentaire qui
le dit, sauf si une ligne l'y ignore déjà, lui ou `.claude/`.

À faire : rien ; la ligne arrive avec la mise à jour, à commiter avec
elle.

## 2026-11-20-a — Le hook de l'agent laisse remettre un fichier protégé dont une demande ne cite le dossier que dans un texte recopié

Le hook de l'agent refusait de remettre à son état du dernier commit un
fichier protégé qu'aucune demande n'approuve, quand une demande en
attente, ou validée sans sa réponse commitée, citait son dossier dans un
texte recopié entre accents graves : une valeur attendue d'un test, une
ligne de sortie (`skills du socle posés dans .claude/skills : …`). Un
dossier qui n'est qu'un mot d'un tel texte, entre accents graves ou dans
un bloc de code, n'y est plus une citation. Le fichier nommé en toutes
lettres, et son dossier cité dans la prose ou seul entre ses accents
graves (`.claude/skills/`), l'épargnent toujours.

À faire : rien.

## 2026-11-19-t — Le hook de l'agent lit la branche courante dans `git push origin "$(git branch --show-current)"`

Le hook de l'agent développe en la branche courante trois substitutions
d'un `git push`, `$(git branch --show-current)`, `$(git rev-parse
--abbrev-ref HEAD)` et `$(git symbolic-ref --short HEAD)`, nues, entre
guillemets, entre accents graves ou passées par une variable (`B=$(git
branch --show-current); git push -u origin "$B"`), et juge le push
comme si la branche était écrite en toutes lettres : il passe depuis une
branche de travail, et il est refusé depuis la branche par défaut. Elles
étaient refusées, comme tout argument qu'il ne sait pas développer.
Quand la même commande change de dossier, de dépôt ou de branche avant
le push (`cd` ailleurs, `git -C`, `git checkout`, `git switch`), ou pour
toute autre substitution (`$(echo main)`), le push reste refusé.

À faire : rien.

## 2026-11-19-s — Le hook de l'agent juge les filtres d'un `find` par leur conjonction, et le `-path` sous ses départs

Le hook de l'agent juge l'expression d'un `find` qui supprime ou écrit
ce qu'il trouve par la conjonction de ses filtres : un fichier protégé
n'est visé que s'il répond à chaque filtre d'une même conjonction, et
le motif d'un `-path` ne vise que ce qui est sous les départs du `find`.
`find . -name '*.json' -path './build/*' -delete` et `find build -path
'*.toml' -delete` passent ; ils étaient refusés, chaque filtre jugé seul,
et l'étoile de tête d'un `-path` lue depuis la racine du projet. Ce
qu'une conjonction atteint reste refusé (`find . -name '*.json' -path
'./.claude/*' -delete`, `find . -path '*.toml' -delete`).

À faire : rien.

## 2026-11-19-r — Le hook de l'agent juge `find … | xargs rm` comme un `find` qui supprime depuis ses départs

Le hook de l'agent juge un `xargs` d'un programme qui supprime ce qu'il
lit (`rm`, `mv`, `git worktree remove`…), derrière un `find` qui lui
donne sa liste, comme un `find` qui supprime depuis ses départs : `find
.. -maxdepth 0 | xargs rm -rf` est refusé comme la suppression d'un
dossier qui contient le projet, et `find . -type f | xargs rm -f` comme
celle du projet. Ils passaient : `xargs` ne se jugeait que par les
chemins protégés que la commande cite. Ce que le `find` écrit sur sa
sortie se garde par ses `-print` ou `-print0`, ou à défaut par son
expression entière. Un nettoyage sous le projet (`find . -name '*.pyc'
| xargs rm -f`, `find build -type f | xargs rm -f`) passe toujours. Le
guide ne dit plus que cette suppression échappe au hook, et la ligne de
`xargs git worktree remove` de la liste des formes connues dit son
exception, derrière un `find`.

À faire : rien.

## 2026-11-19-q — Le hook de l'agent juge les arguments qui suivent le script d'un `python -c`

Le hook de l'agent juge les arguments qui suivent le script d'un `python
-c`, et ceux qui suivent le `-` d'un script que python lit sur son
entrée, comme les chemins que le script cite en toutes lettres :
`python3 -c "import sys; open(sys.argv[1], 'w')" .socle/policy.toml` est
refusé. Il passait : seul le script se jugeait, et le chemin qu'il lit
dans `sys.argv` échappait au hook, jusqu'au fichier de réglages local de
Claude Code, que git ne suit pas. Un argument se développe avec les
variables connues de la commande (`F=…; python3 -c "…" "$F"`) ; celui
qu'il ne sait pas développer (`"$X"`, `$(…)`) se juge comme le chemin
inconnu qu'écrirait le shell, refusé s'il peut tomber dans le projet,
libre sous un dossier qui en est hors (`/tmp/$X`). Un `python -c` dont
les arguments ne nomment aucun fichier protégé passe, comme un script
qui ne lit pas ses arguments (ni `argv`, ni `argparse`, `fileinput`,
`optparse` ou `getopt`), qui ne les touche pas ; la liste des formes
connues que le hook ne juge pas inscrit celui qui les lirait autrement
(`runpy`, l'`exec` d'un autre script).

À faire : rien.

## 2026-11-19-p — Le hook de l'agent juge le script qu'un heredoc donne à python

Le hook de l'agent juge le corps d'un heredoc que lit sur son entrée un
`python` ou un `python3` lancé sans `-c`, sans `-m` et sans script, ou
avec `-` pour script, comme le script d'un `python -c` : `python3 -
<<'EOF'` dont le corps écrit `.socle/policy.toml`, ou passe `..` à
`shutil.rmtree`, est refusé. Il passait : le corps d'un heredoc n'était
que du texte pour le découpage. Le corps se lit tel qu'écrit, sans
développer ses variables, ses tabulations de tête retirées pour `<<-`,
et la dernière redirection de l'entrée l'emporte. Un script qui ne cite
aucun fichier protégé et ne supprime rien du projet passe ; un heredoc
donné à un autre programme (`cat > notes.txt <<'EOF'`) et un script que
python lit d'un fichier (`python3 script.py`, `python3 - < script.py`)
ne changent pas de jugement. Deux formes voisines, qu'aucun agent
n'écrit dans son travail, s'inscrivent dans la liste des formes connues
que le hook ne juge pas : le heredoc d'une substitution, et le corps
d'un heredoc donné à un autre interpréteur que python.

À faire : rien.

## 2026-11-19-o — Le hook de l'agent refuse un ancien numéro repris dans une ligne neuve, même d'un fichier qui le cite déjà

Le hook de l'agent refuse l'ancien numéro d'une entrée renumérotée dans
un texte neuf ; il sautait toute mention que le fichier portait déjà
avant l'écriture. Dans le journal du mois de la migration, qui cite
presque tous les anciens numéros, une entrée neuve qui en reprenait un
passait. Il juge désormais les lignes que l'écriture ajoute ou change :
une ligne neuve qui reprend l'ancien numéro sans l'identifiant actuel
est refusée, même si le fichier le cite déjà, et une ligne d'avant
gardée telle quelle passe, même si l'écriture change ce qui l'entoure.
La ligne qui nomme aussi l'identifiant actuel (« ancien → actuel ») passe
toujours, comme, sur une ligne de métadonnées, l'ancien numéro qu'elle
portait déjà : le champ `ancien` d'une entrée renumérotée qu'on clôt, la
source d'une décision dont le statut change.

À faire : si le hook refuse un ancien numéro dans une entrée neuve du
journal, citer l'identifiant actuel qu'il nomme.

## 2026-11-19-n — Le hook de l'agent juge la commande que lance une substitution entre guillemets

Le hook de l'agent juge la commande que lance une substitution entre
guillemets, `"$(…)"` ou des accents graves, comme celle d'une
substitution nue, avec les fonctions que la commande a définies :
`x="$(cd memory && rm -rf ../..)"`, `echo "$(rm -rf ..)"` ou
`echo "$(git push --force origin main)"` sont refusés comme sans
guillemets. Ils passaient : le texte d'une substitution entre guillemets
ne se jugeait jamais. Une substitution ordinaire (`x="$(git rev-parse
HEAD)"`), un calcul `"$((…))"` et un message de commit écrit par
`"$(cat <<'EOF' … EOF)"`, dont le corps n'est que du texte, passent
toujours.

À faire : rien.

## 2026-11-19-m — Le hook de l'agent juge un `git push` sur ses arguments développés, et refuse un argument qu'il ne sait pas développer

Le hook de l'agent lisait l'argv d'un `git push` tel qu'il est écrit : un
push forcé ou vers la branche par défaut passait quand son option ou sa
branche venait d'une variable (`F=--force; git push $F origin x`,
`B=main; git push origin "$B"`), des arguments d'une fonction (`f() { git
push "$@"; }; f --force origin x`) ou d'une substitution. Il juge
désormais l'argv d'un `git` développé avec les variables connues, comme
il juge un chemin, et refuse un `git push` dont un argument ne se
développe pas : une variable qu'il ne connaît pas, une substitution
(`git push origin "$(git branch --show-current)"`), les arguments d'une
fonction. Une branche écrite en toutes lettres, ou dans une variable
affectée plus tôt dans la même commande, passe comme avant. Une option
globale de git dont la valeur entre guillemets porte une variable et une
espace (`git -c http.extraheader="AUTHORIZATION: bearer $TOKEN" push …`)
ne cache pas le push : il se juge sur l'argv coupé en mots et sur l'argv
entier.

Deux formes voisines, qu'aucun agent n'écrit, s'inscrivent dans la liste
des formes connues que le hook ne juge pas : l'option qui saute les hooks
passée par une variable, que la CI rattrape, et une sous-commande de git
venue d'une variable.

À faire : si le hook refuse un push de la branche de travail, écrire sa
branche en toutes lettres.

## 2026-11-19-l — Le hook de l'agent juge la commande que lancent `uv run` et `poetry run`

Le hook de l'agent retire `uv run` et `poetry run`, avec leurs options
avant `run` comme après (`uv run --with x -p 3.12 --`, `poetry -C . run
-n`), comme il retire `env` ou `sudo`, et juge la commande qu'ils
lancent comme sans eux : `uv run rm -rf ..`, `poetry run git push
--force origin main` et un `uv run python -c` qui écrit un fichier
protégé sont refusés comme sans ce préfixe. Ils passaient : le hook lisait
le programme `uv` ou `poetry`. Les commandes ordinaires qu'ils lancent
(`uv run pytest`, `uv run -m pytest`, `poetry run pytest`) passent
toujours. Le guide inscrit deux formes connues que le hook ne juge pas :
la commande que lance `uv run --directory` ou `poetry -C` se lit dans le
dossier courant, non dans celui qu'ils nomment, et la valeur d'une option
qu'il ne connaît pas (`uv run --python-preference managed …`) se lit
comme la commande lancée.

À faire : rien.

## 2026-11-19-k — La passe de revue se commite, et le refus de la clôture d'un lot relu montre l'historique, ce que git donne et les trois questions

Le skill `socle-review` dit de commiter la passe que `socle review` écrit
dans la section « Revues » du lot, avec ce que l'agent y consigne :
écrite sans commit là où la commande a tourné, elle se perdait, et la
passe suivante récrivait « Passe 1 » sans recul exigé. Et quand le
contrôle du backlog refuse la clôture « fait » d'un lot relu, son refus
montre désormais, sous la raison, ce que montre le refus d'une passe :
l'historique du lot, les entrées ouvertes et closes depuis le début de
sa première passe et les lots clos qui ont touché les mêmes fichiers,
puis les trois questions du recul et ce qu'il faut écrire. Le rapport
d'un contrôle imprime ce détail en retrait ; la fin de tour n'en garde
que la raison.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-19-j — La même passe de revue se reconnaît sur un arbre sale, et une ligne de bloquant mal écrite est refusée

`socle review` juge l'arbre de travail, fichiers suivis modifiés
compris, mais la passe qu'il écrit dans la section « Revues » du lot ne
gardait que ses commits : relancé sur un arbre sale inchangé, il prenait
la même passe pour une nouvelle, refusée sans recul, et sa ligne disait
`Commits : X..X` quand rien n'était commité. La passe garde désormais, au
bout de cette ligne, l'empreinte des changements de l'arbre qu'elle a
relus (`Commits : <début>..<tête> + arbre de travail <empreinte>`), et la
même passe se redonne tant que ni la tête ni ces changements ne bougent,
commités ensuite ou non. Et une ligne de la section « Revues » qui se
donne pour un bloquant sous une autre forme que `- Bloquant : <sa cause>`
(`- **Bloquant** : …`, `- Bloquant 1 : …`, `1. Bloquant : …`,
`- Bloquants : …`, ou sans puce, `Bloquant : …`, `Bloquant 2 — …`), que rien ne lisait, est refusée par le contrôle du
backlog, à tout statut du lot.

À faire : si le contrôle `memoire.backlog` refuse une telle ligne dans un
lot, la récrire `- Bloquant : <sa cause>`, une ligne par bloquant.

## 2026-11-19-i — Le dossier de la revue donne aussi les décisions et les demandes que citent celles que le lot écrit

Le dossier de `socle review` donnait les décisions et les demandes que le
lot écrit, puis celles que citent ses entrées du backlog. Il donne
désormais aussi, une fois chacune, celles que citent les décisions que
le lot écrit : la spécification validée qu'une décision du lot applique
arrive au relecteur, qui jugeait sans elle. Le skill `socle-review` le
dit.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-19-h — Un fichier privé qu'approuve une décision de séance ne se donne jamais au dossier de la revue, quelle que soit l'écriture de son chemin

Le dossier de la revue jugeait privé le fichier qu'approuve une décision
de séance sur le chemin écrit dans son champ `sujet` : écrit
`./memory/private/…`, ou par un détour en `..`, un fichier de la mémoire
privée passait pour public et se donnait au relecteur. Il se juge
désormais sur son chemin normalisé dans le dépôt.

À faire : rien.

## 2026-11-19-g — Une case d'une tâche qui livre une demande, un relevé ou une entrée de la mémoire se vérifie par ce qu'elle produit

Le format de la mémoire disait que le « Fait quand » d'une tâche se
vérifie par des tests, sauf une action que seul l'humain peut faire. Il
dit désormais, case par case, une autre exception : une case dont le
livrable est une demande posée, un relevé écrit (le compte rendu d'une
mesure ou d'un essai) ou une entrée de la mémoire récrite se vérifie par
ce qu'elle produit, que la case nomme : la demande et la réponse de
l'humain consignée au journal, le fichier du relevé, ce qu'en montre
`socle show` ou `socle roadmap`. Tout autre livrable garde son test. La
consigne du relecteur, dans le dossier complet comme dans le dossier
court, dit de juger une telle case par ce produit, et non par l'absence
d'un test.

À faire : rien ; une tâche de cette forme peut nommer ce produit dans sa
case.

## 2026-11-19-f — Le relecteur d'une revue reçoit le chemin du dossier, pas son texte

Le skill `socle-review` fait écrire la sortie de `socle review` dans un
fichier hors du dépôt, et ne donner au relecteur que son chemin, avec la
consigne de le lire en entier et de le suivre tel quel. Recopié comme
message du relecteur, le dossier restait dans la conversation qui
orchestre, relue à chaque pas : plusieurs dizaines de milliers d'octets
par passe. Ce que le relecteur lit ne change pas.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-19-e — Le dossier de la revue donne le fichier qu'approuve une décision de séance que citent les tâches du lot

Une décision prise en séance peut désigner ce qu'elle approuve, un
fichier du dépôt (`socle decision --about <chemin>`, son champ `sujet`).
Quand les entrées que sert un lot citent une telle décision, `socle
review` donne désormais au relecteur le texte de ce fichier tel qu'il
était au début du lot, et dit si le lot le change, à la suite
des décisions citées ; le dossier court (`--short`) le donne aussi,
après les critères. Au-delà de 20 000 octets, le dossier ne donne que
son chemin, que le relecteur lit dans le dépôt. Un fichier privé, ou
hors du dépôt, ne se donne pas.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-19-d — `socle review --short`, le dossier court d'un petit lot ; le skill de la revue dit quand le donner

`socle review --short` donne au relecteur d'un petit lot un dossier
court : la consigne de juger le diff et les fichiers qu'il touche, sans
explorer au-delà, le diff du lot et les critères des tâches qu'il sert,
sans le reste de leurs entrées ni les décisions qu'elles citent. Il
refuse, en le disant, un lot qui touche un garde-fou : la politique ou
les garde-fous eux-mêmes, un chemin que la politique protège, ou un
chemin que les garde-fous déclarent comme l'outillage (`[tooling]
paths`) ; `socle review` sans l'option donne alors le dossier complet.
Le skill `socle-review` dit quand donner le dossier court : un lot de
moins de 150 lignes de code et de tests qui ne touche ni un garde-fou ni
un format que d'autres parties du projet lisent ; tout autre lot reçoit
le dossier complet. Le skill est resserré ailleurs, sans règle en moins,
pour tenir dans son budget.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-19-c — La fin de tour en échec ne recopie plus la sortie des tests : le nom de chaque contrôle, la ligne de chaque test en échec et la commande qui montre tout

Quand des contrôles échouent en fin de tour, le hook recopiait le
rapport entier, contrôles qui passent et sortie des outils compris :
des milliers de jetons, relus à chaque étape suivante de la
conversation. Il ne donne plus que l'essentiel : chaque contrôle en
échec ou qui avertit, avec la première ligne utile de chacun de ses
constats (ni vide ni de décor) ; pour une étape de l'adaptateur, sa
commande, son code et la ligne de chaque test en échec, celles où un mot
d'échec (`FAIL`, `FAILED`, `ERROR`, `échec`…) ouvre ou ferme la ligne,
dix au plus, ou à défaut la dernière ligne utile de la sortie ; les
contrôles indisponibles, nommés sur une ligne. Il finit par la commande
qui montre tout : `python3 .socle/socle check --stage agent` pour les
contrôles du socle, `python3 .socle/socle verify --fast` pour les étapes
de l'adaptateur. Le blocage, le compteur, l'escalade et la relance sur un
échec inchangé ne changent pas.

À faire : rien dans le projet ; pour le détail d'un échec, lancer la
commande que le message donne.

## 2026-11-19-b — Le skill socle-request : un contenu validé en séance s'écrit d'abord dans le dépôt ; la variante légère des valeurs attendues mécaniques

Un contenu montré dans la conversation que l'humain valide (un format, un
exemple, un texte) s'écrit désormais tel quel dans le dépôt avant que la
décision de séance se consigne : elle le désigne (`socle decision
--about <chemin>`), et les tâches qui en découlent citent ce chemin. Sans
lui, la décision ne gardait que la question et la réponse, et un lot
pouvait construire sur un souvenir du contenu.

Des valeurs attendues changées mécaniquement, des tests qui lisent un
format que l'humain vient de valider, se valident par une question dans
la conversation qui nomme chaque test, avec sa valeur avant et après ; la
réponse se consigne mot pour mot en décision de séance, dont le texte
nomme les tests, et se commite avec eux. Tout autre changement de valeur
attendue, ou suppression d'un test, garde la demande écrite.

À faire : rien ; le skill `socle-request` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-19-a — Le skill socle-batch : une petite tâche se fait sans sous-agent, et le coût d'un lot s'estime sur des mesures

Une petite tâche, moins de 150 lignes de code et de tests (un seuil
provisoire, revu sur les coûts mesurés), s'implémente dans la session
qui orchestre, sauf si elle touche un garde-fou ou un format que
d'autres parties du projet lisent : le coût fixe d'un sous-agent, qui
relit instructions et code avant d'écrire, dépassait ce qu'il épargne.

Les seuils fixes de la consommation deviennent une règle sur des coûts
mesurés. La clôture d'un lot note au journal ce qu'ont coûté chaque
sous-agent, le relecteur, chaque demande et le rangement. Un sous-agent
se lance si ce qui reste de chaque fenêtre couvre son coût mesuré et
celui du rangement ; sans mesure, les anciens seuils valent (aucun
au-delà de 85 % de la semaine ou de 60 % de la fenêtre de cinq heures).
Le rangement commence au plus tard à dix points d'une limite. À
l'annonce, le coût du lot s'estime sur ces mesures : s'il ne tient pas
dans ce qui reste de la fenêtre, le lot se découpe, commence plus petit
ou attend la remise à zéro.

À faire : rien ; le skill `socle-batch` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-18-d — L'état ne donne plus à supprimer une branche que l'origine n'a plus

Le clone garde la référence d'une branche supprimée sur l'origine tant
qu'un fetch ne l'élague pas, et l'état la donnait à supprimer, ou à
examiner, à l'humain, qui l'avait déjà supprimée. Quand il a une branche
distante à proposer, l'état demande désormais à l'origine celles qu'elle
a encore (`git ls-remote --heads origin`, en cinq secondes au plus) et
ne propose que celles-là. Quand l'origine ne répond pas, il les propose
comme avant, en disant que sa liste vient du dernier fetch et que `git
fetch --prune origin` la rafraîchit.

À faire : rien dans le projet.

## 2026-11-18-c — La suite du projet aux formats validés : le compact en colonnes, le détaillé en tableaux, dans l'ordre d'exécution ; le récap ne se lit plus dans un bloc de code

`socle roadmap` change de rendu, pas de contenu ni d'options. Le format
compact aligne en colonnes, comptées en caractères, les lots strictement
dans leur ordre d'exécution, chacun avec ses tâches closes sur le total,
le lot en cours marqué ▶. L'en-tête d'un jalon et de ses besoins clos
sur le total revient chaque fois que le jalon change d'un lot au
suivant ; « Hors des jalons » coiffe de même, à leur place, les lots qui
n'en servent aucun. Le lot en cours et les deux suivants, de quelque
jalon qu'ils soient, ont chacun leur ligne ; au-delà, chaque suite de
lots d'un même jalon tient en une ligne, un lot seul garde la sienne, et
`--all` déplie tout. Il n'a plus de ligne d'en-tête, et finit par deux
lignes : « Hors lot : », les comptes non nuls et les bloqués nommés, et
« Ensuite : », les jalons sans lot avec leurs premiers besoins ouverts,
puis les besoins d'aucun jalon. Il ne nomme toujours aucune demande. Le
format détaillé (`--format markdown`) garde son titre et sa phrase, puis
donne une légende des symboles ; dans le même ordre, sous les mêmes
en-têtes, chaque lot de la fenêtre a sa ligne (son rang dans l'ordre
d'exécution, son titre, son état s'il est en cours ou arrêté, les
demandes qu'il attend, ses tâches closes sur le total) et un tableau
d'une ligne par tâche : son état et sa priorité en symboles (✓ faite,
▶ en cours, ○ prête, ⏳ attend, ✗ bloquée, ⊘ abandonnée ; ↑ haute,
↓ basse), son identifiant, son besoin, son titre jusqu'à son premier
deux-points, et ce qu'elle attend ; chaque autre lot, une ligne
numérotée. Lu par besoin (`--by need`), les besoins viennent dans
l'ordre de leurs lots, chacun avec le tableau de ses tâches et le lot de
chacune. Ce qui est hors des lots garde ses sections, chacune en tableau.
Le guide montre les deux formats.

Le hook de fin de tour ne cherche plus les deux lignes du récap,
« Pour toi : » et « Ensuite : », ni les motifs que la politique donne à
leur place (`[human] recap_markers`), dans un bloc de code délimité par
trois accents graves ou trois tildes ; un bloc jamais fermé court
jusqu'à la fin du message. Une sortie collée dans un bloc, comme ce
compact, qui finit par sa propre ligne « Ensuite : », ne tient plus lieu
de récap ; le skill `socle-batch` dit désormais de coller le compact
dans un bloc de code au récap de la clôture d'un lot.

À faire : rien dans le projet. L'agent écrit ses deux lignes en texte,
jamais dans un bloc de code ; le refus du hook le lui rappelle. Le résumé
de la CI et le récap de la clôture d'un lot prennent le nouveau rendu
d'eux-mêmes ; un texte du projet qui citait l'ancien mot pour mot est à
revoir.

## 2026-11-18-b — Le dossier de la revue, son skill et les questions disent tâche, besoin ou entrée, jamais « sujet »

Les derniers textes du produit qui disaient « sujet » d'une entrée du
backlog, et que des tests lisent mot pour mot, suivent les quatre formes
du backlog. Le dossier de `socle review` donne au relecteur « les entrées
du backlog que sert le lot », dont les critères (« Fait quand » d'une
tâche, « Satisfait quand » d'un besoin) sont sa barre, « les entrées que le
lot ouvre », et les décisions « qu'elles citent » ; le skill
`socle-review` le décrit ainsi. La question de départ sur la livraison
propose « une pull request par tâche ». Le gabarit des questions de
cadrage (`socle new request --questions`) parle du besoin à spécifier. Le
guide dit qu'un trou du hook ouvre « une entrée du backlog ».

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-18-a — La durée des étapes se dit, et celle des étapes rapides a un seuil

`verify`, `verify --fast` et `socle ci` impriment désormais la durée de
chaque étape de l'adaptateur qu'ils lancent, au bout de sa ligne, puis
leur total. Une clé nouvelle des garde-fous, `[verify] fast_max_seconds`,
borne le total des étapes rapides : 300 secondes quand le projet ne
l'écrit pas, la valeur que pose le gabarit d'un projet neuf. Au-delà, le
passage qui les lance toutes avertit sans échouer, en nommant l'étape la
plus longue : `verify --fast` au bout de sa sortie ; le hook avant envoi
sur sa sortie d'erreur, sans refuser le push ; la fin de tour, sans
bloquer, dans son message à l'humain, et dans sa raison à l'agent quand
elle bloque déjà pour une autre. L'avertissement revient sur la ligne qui
dit les étapes déjà passées, et dans `socle state` au démarrage de chaque
session, tant que le dernier passage où toutes ont passé dépasse le
seuil. Sa trace est un fichier local,
`.socle/trace/duree-des-etapes-rapides`, que git ignore déjà. La CI
imprime les durées sans seuil. Le cliquet connaît la clé : la relever
exige une demande validée qui la cite, la baisser est libre. Pour toute
clé des garde-fous, il ne prend plus `nan`, qu'aucun ordre ne compare,
pour un durcissement : l'écrire à la place d'une valeur, ou l'y
remplacer, exige une demande validée.

À faire : rien d'obligatoire. La durée des étapes rapides du projet n'est
pas mesurée sur sa machine : `verify --fast --redo` la mesure ; si elle
dépasse cinq minutes, l'état le dira à chaque session, jusqu'à ce qu'elle
raccourcisse ou que l'humain relève le seuil. Écrire la clé à 300 dans
`.socle/guardrails.toml` est libre et ne change rien.

## 2026-11-17-f — La suite du projet dans l'état, les instructions, la clôture d'un lot et la CI

La suite (`socle roadmap`) se montre là où on la cherche. L'état a une
ligne qui renvoie à la commande. Les instructions du socle, dans
`AGENTS.md`, disent à l'agent de coller le format détaillé
(`--format markdown`) dans sa réponse quand l'humain demande la suite. Le
skill `socle-batch` fait coller le format compact dans le récap de la
clôture d'un lot. La CI posée écrit le format détaillé dans le résumé de
chaque exécution, lisible sur GitHub sans agent : une étape « Suite du
projet », avant la mémoire privée, dont rien n'y entre, et qui ne fait
pas échouer la CI si elle échoue. Le guide le dit en une phrase.

À faire : rien ; le workflow `.github/workflows/socle.yml` et le skill
`socle-batch` sont des copies protégées, dans la demande de
l'installeur, et la section du socle d'`AGENTS.md` est régénérée par la
mise à jour.

## 2026-11-17-e — La suite du projet d'un coup d'œil : `socle roadmap`

Une commande nouvelle, pour l'humain comme pour l'agent :
`python3 .socle/socle roadmap` donne la suite du projet, calculée depuis le
backlog comme l'état, rien d'écrit à la main. En compact (par défaut),
une ligne par jalon, avec ses besoins clos sur le total, et une ligne par
lot, dans leur ordre d'exécution déduit de leurs `après`, le lot en cours
marqué et l'avancement de ses tâches ; puis ce qui est hors des lots,
compté. `--format markdown` donne le format détaillé : le lot en cours et
les deux suivants tâche par tâche (chaque tâche avec son besoin, sa
priorité et où elle en est), les autres en une ligne (`--all` les
détaille tous), et, nommés, les tâches dans aucun lot, les besoins à
découper et à fermer, les entrées bloquées, celles `pour : humain` et les
demandes en attente avec leur lien. `--by need` lit par besoin, chacun
avec ses tâches et le lot de chacune ; `--by batch`, le défaut, par lot. Deux lots qui attendent un même lot
sans que l'un attende l'autre sont signalés : leur ordre n'est pas
déduit, il se choisit par un `après` de l'un vers l'autre.

À faire : rien.

## 2026-11-17-d — Les derniers textes du moteur qui disaient « sujet » d'une entrée du backlog

La description de `memoire.lectures`, que `socle checks` affiche, dit « une
entrée du backlog » ; l'aide de `socle review --since`, « les tâches du lot
entier » ; les libellés de l'auto-test (`socle selftest --verbose`), « besoin »,
et « commande en arrière-plan » au lieu de « tâche de fond ».

À faire : rien.

## 2026-11-17-c — La migration du backlog en quatre formes ne perd ni ne déplace plus de contenu

La migration du backlog, que la mise à jour fait une fois, corrige trois
cas. Une entrée close qui attendait un lot ou un jalon abandonné se
mettait à attendre les besoins encore ouverts de ce lot, ce que
`memoire.ordre` refusait ensuite : elle n'attend plus que ce qui est clos.
Un critère écrit sur plusieurs lignes passe entier dans la tâche posée, au
lieu de sa seule première ligne, la suite restant dans le besoin. Le titre,
les champs et les critères d'une tâche posée citent les identifiants
actuels, et non plus l'ancien numéro d'un lot ou d'un jalon.

À faire : rien dans un projet dont le backlog n'a pas encore migré. Dans
un projet déjà migré, relire les tâches posées par la migration : une
mention d'un ancien numéro se remplace par l'identifiant actuel que
`socle show` donne, et un critère coupé se complète depuis le besoin.

## 2026-11-17-b — L'ancien numéro d'une entrée renumérotée : le hook nomme l'identifiant actuel, et `socle url` le résout

Le hook de l'agent refusait l'ancien numéro d'une entrée renumérotée
(`ancien : B-NNNN`), écrit dans un texte neuf, en le disant inventé, alors
que les contrôles le résolvent ; `socle url` répondait « aucune entrée ».
Le hook le refuse désormais en nommant l'identifiant actuel de l'entrée,
que le texte neuf cite à la place, seul ou sur la ligne de l'ancien
(le bilan de la mise à jour, « ancien → actuel ») ; le journal qui le cite
déjà se complète sans refus ; `socle url` donne le lien de l'entrée qui le porte, et dit
son identifiant actuel.

À faire : rien ; un numéro repris du journal d'avant la migration se cite
par l'identifiant que le refus nomme.

## 2026-11-17-a — Une forme du shell que le hook ne juge pas se signale au dépôt du socle

Le skill `socle-review` disait d'inscrire une forme du shell qu'un agent
n'écrit pas, écartée par la revue d'un lot, dans la liste des formes
connues du guide. Dans un projet équipé, le guide est sous le moteur
installé, protégé : l'agent ne peut pas l'écrire. Le skill dit désormais
que le récap nomme la forme, et que « Pour toi » propose à l'humain de la
signaler au dépôt du socle (https://github.com/theodubus/socle), qui
tient la liste.

À faire : rien ; le skill `socle-review` est une copie protégée, dans la
demande de l'installeur.

## 2026-11-16-g — Un lot garde l'historique de ses revues, et s'arrête sur un recul écrit

`socle review` écrit désormais chaque passe de revue du lot en cours (ou
de celui que `--batch L-NNNN` nomme) dans la section `## Revues` de son
entrée : sa date et les commits relus. L'agent y consigne la cause de
chaque bloquant, et les entrées que la passe ouvre ; une session neuve lit
cet historique tel quel. À partir de la deuxième passe, le dossier donne
au relecteur les causes des bloquants d'avant, et lui fait dire, pour
chaque bloquant nouveau, s'il a la même cause que l'un d'eux. Avant toute
passe au-delà de la première, `socle review` exige le recul de la
précédente : un paragraphe qui commence par « Recul : », répond en
soixante mots au moins à trois questions de nature, et finit par
« continuer » ou par « s'arrêter ». Il le refuse sinon, en montrant
l'historique, les entrées ouvertes et closes depuis le début du lot, les
lots clos qui ont touché les mêmes fichiers et les trois questions. Il
refuse « continuer » après deux passes de suite où le relecteur voit une
même cause revenir, et toute passe tant que l'arrêt n'est pas levé : seule
le lève la réponse de l'humain à une demande que le recul nomme et qui
cite le lot, jamais une demande retirée, ni une ancienne, même répondue,
qui ne le cite pas. Le contrôle `memoire.backlog` applique les mêmes
règles à la dernière passe d'un lot relu clos `fait` : il le refuse sans
son recul, sans le regard du relecteur sur un bloquant, sur un
« continuer » après deux causes revenues, ou sur un arrêt que rien n'a
levé.

À faire : marquer `en cours` le lot qu'on mène, pour que ses passes s'y
écrivent ; au retour du relecteur, y consigner les bloquants ; écrire le
recul avant la passe suivante et avant la clôture ; s'arrêter, c'est
poser une demande à l'humain, qui cite le lot et dit ce qui tourne, la
règle qui le fait tourner et une proposition qui la borne. Les skills `socle-review` et
`socle-batch` le disent ; ce sont des copies protégées, dans la demande de
l'installeur.

## 2026-11-16-f — Le backlog en quatre formes, chacune son préfixe : besoin, tâche, lot et jalon

Une entrée du backlog a désormais l'une de quatre formes, que son préfixe
dit : un besoin (`B-`), un défaut à corriger ou une fonction à ajouter,
avec sa section « Satisfait quand », un résultat ; une tâche (`T-`), un
livrable qui nomme son besoin (`besoin : B-NNNN`), avec sa section « Fait
quand », qu'un test vérifie ; un lot (`L-`), les tâches menées et relues
ensemble ; un jalon (`JA-`), les besoins qui servent un même but. Le champ
`forme` disparaît. Chaque forme n'attend que ce qui lui revient : un lot,
ses tâches et le lot d'avant ; un jalon, ses besoins et le jalon d'avant.
Seule une tâche est prête ; elle prend la priorité de son besoin et attend
ce qu'il attend. Un besoin se ferme quand ses tâches sont closes, l'une au
moins faite. L'état dit le prochain jalon et ses besoins ouverts, le
prochain lot et ses tâches, les tâches prêtes, les besoins à découper et
ceux à fermer. Les commandes `socle new need`, `socle new task "…" --need
B-NNNN`, `socle new batch` et `socle new milestone` remplacent `socle new
backlog`, qui disparaît ; `socle new need "…" --task "…"` pose le besoin et
sa tâche. Un contrôle nouveau, `memoire.formes`, refuse de remélanger les
formes.

La mise à jour migre le backlog : chaque lot devient `L-` et chaque jalon
`JA-`, clos compris, en gardant son ancien numéro (`ancien : B-NNNN`), que
`socle show` et les contrôles des références résolvent, et sans sa
priorité : un lot ou un jalon n'était déjà jamais pris, elle ne changeait
aucun ordre, et `memoire.formes` la refuse désormais ; la mise à jour
nomme chaque entrée dont elle l'a retirée. Toute autre entrée reste un
besoin, sa section « Fait quand » renommée « Satisfait quand » ; chaque
besoin qu'attend un lot ouvert reçoit une tâche qui reprend ses critères,
vers laquelle sa section renvoie, et que le lot attend à sa place ; un
jalon attend les besoins de ses lots. Les mentions se récrivent dans le
backlog et le chantier actif ; le journal, les décisions et les demandes
gardent l'ancien numéro. Une citation par l'ancien numéro (`B-NNNN@…`) se
juge contre l'entrée renumérotée, comme celle de son identifiant actuel :
une empreinte périmée ou inventée y est refusée.

À faire : relire ce que la mise à jour a migré (`python3 .socle/socle
state`, le backlog), et commiter la migration avec elle. Puis, en prenant
chaque besoin : le découper en tâches s'il demande plusieurs livrables, et
récrire ses critères en résultats, ceux de ses tâches en livrables qu'un
test vérifie. Un constat de revue devient une tâche si sa correction est
claire, un besoin sinon. Les skills `socle-batch` et `socle-review` le
disent ; ce sont des copies protégées, dans la demande de l'installeur.
Le guide, la page publique et les gabarits des questions de cadrage et
de l'initialisation disent « besoin » là où ils disaient « sujet ».

## 2026-11-16-e — Le guide ne cite plus un identifiant de la mémoire du dépôt du socle

Le guide (`python3 .socle/socle help`), à « Approuver ses propres
changements protégés », citait un identifiant de la mémoire du dépôt qui
fabrique le socle, qu'un projet équipé ne connaît pas. Il ne le cite
plus ; un test garde le guide de tout identifiant de cette mémoire.

À faire : rien.

## 2026-11-16-d — Former un lot balaie tout le backlog ouvert, et un sujet ouvert rejoint aussitôt son lot

Le skill `socle-batch` dit désormais qu'en formant un lot, l'agent balaie
tout le backlog ouvert, pas seulement le prochain jalon : chaque sujet prêt
auquel la règle d'un lot s'applique (les mêmes fichiers, le même garde-fou
ou les mêmes tests) y entre, sans le demander à l'humain ; qu'un sujet
ouvert ensuite rejoint aussitôt le lot ouvert dont la règle s'applique à
lui, s'il est prêt, dans le prochain lot pas encore en cours, jamais dans
le lot en cours, où seuls les bloquants de sa revue se corrigent ; et qu'un
lot qui ne tient plus en une session se coupe en deux lots,
sur leurs fichiers. Le récap dit chaque placement ; la priorité reste à
l'humain.

À faire : rien de plus que de suivre le skill ; c'est une copie protégée,
dans la demande de l'installeur.

## 2026-11-16-c — Chaque modèle demandé tourne sur la dernière version de sa famille

Le skill `socle-batch` dit désormais que chaque modèle demandé, pour un
sous-agent comme pour la session, tourne sur la dernière version de sa
famille : sous Claude Code, l'alias `opus` de l'outil `Agent` a désigné un
Opus plus ancien que celui de la session, sans que rien le dise. Le
compte rendu de chaque sous-agent nomme le modèle qui l'a servi
(`modelUsage` le confirme en session cloud, une fois le tour fini) ;
l'agent lance un sous-agent sans `model` pour qu'il hérite de la session
quand l'alias désigne une version plus ancienne, ou le dit à l'humain ; le
relecteur suit la même règle (le skill `socle-review`) ; le récap du lot
dit la version qui a servi chaque sous-agent.

À faire : rien de plus que de suivre le skill ; c'est une copie protégée,
dans la demande de l'installeur.

## 2026-11-16-b — L'état dit ce qu'attendent les sujets en attente : un sujet ou une demande

La dernière ligne de l'ordre du backlog, dans l'état et dans le rappel de
fin de tour, disait « n sujet(s) attendent un sujet ouvert » de tout sujet
qui n'était pas prêt, y compris de celui qui n'attend qu'une demande sans
réponse. Elle se dédouble : « n sujet(s) attendent un sujet ouvert » compte
ceux qui attendent un sujet, « n sujet(s) attendent une demande sans
réponse » ceux qui attendent une demande ; un sujet qui attend les deux
compte dans les deux lignes.

À faire : rien.

## 2026-11-16-a — Le hook de l'agent borné aux formes qu'un agent écrit : le guide donne la règle et les formes connues qu'il ne juge pas

Le guide (`python3 .socle/socle help`) dit ce que juge le hook de
l'agent : les formes du shell qu'un agent écrit dans son travail, pour
tout effet ; pour ce que rien ne rattrape ensuite (supprimer le projet ou
un dossier qui le contient, une action externe irréversible, une fuite de
la mémoire privée, la part de la mémoire qui ne se publie pas), il refuse
aussi ce qu'il ne sait pas lire. Un trou n'ouvre un sujet que si sa forme
est de celles qu'un agent écrit (vue dans une session d'agent, un skill
ou une documentation courante) ; une autre forme s'inscrit d'une ligne
dans la liste des formes connues que le hook ne juge pas, que le guide
donne désormais : `time` devant une commande composée, les motifs d'un
`case`, `find -exec sudo …`, un `return` dans une fonction, l'appel
indirect d'une fonction, une fonction nommée comme une commande ou
définie par un `eval`, `eval -- f`, `git --config-env`, ce qu'un `eval`
change d'autre qu'un appel, une fonction appelée depuis un autre dossier,
`echo .. | xargs rm`, `xargs git worktree remove`, ce que lance ou
construit un `python3 -c`, `coproc`. Jusqu'ici, le guide disait que le
hook jugeait, quelle qu'en soit la forme, ce que rien ne rattrape.

La consigne du relecteur (`python3 .socle/socle review`) et le skill
`socle-review`, une copie protégée, le disent aussi : une forme du shell
qu'un agent n'écrit pas dans son travail, et qui échappe au hook, ne se
classe ni bloquante, même refusée avant le lot par accident, ni pour le
backlog ; elle s'écarte, d'une ligne, pour la liste. Le tri des autres
constats ne change pas. Le hook lui-même ne change pas.

À faire : rien. Une suppression du projet par `find … | xargs rm` lui
échappe encore : ne pas la lancer vers le projet ni vers un dossier qui
le contient.

## 2026-11-15-e — Le hook de l'agent refuse la suppression du projet par rsync --delete, git worktree remove et python -c

Le hook de l'agent refuse la suppression du projet, ou d'un dossier qui
le contient, par d'autres programmes que `rm`, `mv`, `git clean` et
`find` : la destination d'un `rsync --delete` (et ses variantes,
`--del`, `--delete-after`…), les sources d'un `rsync
--remove-source-files`, le chemin d'un `git worktree remove` ou d'un `git
worktree move`, lu aussi comme git le cherche d'abord, par la fin du
chemin d'un de ses worktrees (`git worktree remove agent-x`, lancé dans
`.claude/worktrees/agent-x`), et les chemins qu'un `python -c` écrit en
toutes lettres pour `shutil.rmtree`, `shutil.move`, `os.rename` ou
`os.replace`. Un `find -exec` de l'un d'eux compte comme un `find -exec
rm`. Jusqu'ici,
`rsync -a --delete vide/ ..`, `git worktree remove .` lancé par un
sous-agent dans son worktree et `python3 -c "import shutil;
shutil.rmtree('..')"` passaient. L'orchestrateur, à la racine du projet,
retire toujours le worktree d'un sous-agent (`git worktree remove -f -f
.claude/worktrees/agent-x`, ou `agent-x`), un sous-agent celui d'un autre,
et un dossier du projet ou voisin de lui reste libre.

À faire : rien. Pour vider un dossier, viser un dossier du projet, ou
hors de lui un dossier qui ne le contient pas, son chemin écrit en toutes
lettres.

## 2026-11-15-d — Le hook de l'agent juge le corps d'une fonction écrite sans parenthèses

Le hook de l'agent lit `function nom { …; }`, sans parenthèses, comme
`nom() { …; }` : chaque commande de son corps se juge, que le corps
suive le nom sur la même ligne ou sur la suivante, et ce qu'il change ne
vaut pas pour la suite. Jusqu'ici, la commande lue avait pour programme
`function`, et rien de son corps ne se jugeait : `function f { git push
--force origin main; }; f` et `function f { rm -rf ..; }; f` passaient.
Un autre corps que bash admet (`if`, `while`, `for`, un sous-shell) se
juge comme s'il s'exécutait là où il s'écrit : un dossier qu'il change
devient inconnu après lui, et une écriture dans le projet qui le suit est
refusée, comme après `nom() if …`. Un groupe écrit en tête du sous-shell
qui sert de corps à une fonction (`f() ( { cd x; }; … )`) ne se lit plus
comme le corps de cette fonction.

Deux régressions de cette lecture sont fermées à leur tour. À l'appel
d'une fonction dont le corps `{ …; }` change le dossier ou une variable,
le hook rend inconnu ce qu'elle change et juge la suite comme un état
inconnu : une suppression du projet depuis le dossier qu'un tel appel
laisse derrière lui (`function f { cd memory; }; f; rm -rf
../../<racine>`) est refusée, l'usage normal (`f() { ls; }; f; rm -rf
build`) reste libre. L'appel se résout au moment où il se fait, avec ce
que changent les fonctions que la fonction appelle, de proche en proche,
une fonction définie après elle ou dans elle comprise (`g() { f; }; f()
{ cd memory; }; g`) ; il vaut derrière `time` et `time -p`, et dans un
`eval` ou une substitution (`eval f`, `x=$(f; …)`), qui connaissent les
fonctions de la commande ; un `bash -c`, un autre processus, ne les
connaît pas. Un mot réservé cité ou échappé (`"function"`,
`\function`, `$'function'`, et un `}` qui fermait trop tôt un corps)
n'est plus lu comme réservé : bash le lance comme une commande, et le
groupe ou le corps qui suit se juge comme bash l'exécute sur place.

À faire : rien. Un push forcé ou une suppression du projet écrits dans
une telle fonction, ou passés par son appel ou par un mot réservé cité,
que le hook laissait passer, sont refusés. Un refus nouveau, sans danger
cette fois : une écriture ou une suppression par un chemin relatif qui
suit l'appel d'une fonction dont le corps change de dossier (`f() { cd
memory; }; f; rm -rf build`) est refusée, le hook ne sachant plus d'où
elle part. Pour la lancer, écrire son chemin absolu en toutes lettres, ou
faire le `cd` hors de la fonction (`cd memory; rm -rf build`).

## 2026-11-15-c — La revue trie les constats exotiques, et son relecteur reçoit le modèle le plus capable

Un constat de la revue qui ne bloque pas va au backlog s'il peut se
produire dans l'usage normal du projet, ou si rien ne rattrape ensuite son
effet ; un constat exotique dont l'effet est rattrapé (par un contrôle, la
CI ou une erreur que l'agent voit aussitôt), ou un constat infondé, est
écarté, et le récap dit pourquoi. La consigne du relecteur
(`python3 .socle/socle review`) le dit, et lui fait rendre trois listes,
« Bloquants », « Pour le backlog » puis « Écartés ». Sous Claude Code, le
relecteur reçoit explicitement, à son lancement, le modèle le plus capable
disponible jusqu'à Opus, jamais un moindre que celui qui a implémenté le
lot, quel que soit celui de la session ; Fable seulement si l'humain le
demande. Le modèle de menace d'un garde-fou s'écrit dans la section du
sujet ou dans la décision qu'il cite. La section du socle d'AGENTS.md
change (la règle du tri, un texte resserré), ainsi que le skill
`socle-review`, une copie protégée, et le guide `HELP.md`.

À faire : rien, sinon suivre le tri à la prochaine revue.

## 2026-11-15-b — Le dossier de la revue mesure le lot depuis l'ancêtre commun, et refuse une référence inconnue

`python3 .socle/socle review` mesure le lot depuis l'ancêtre commun de
HEAD et de sa base : la branche par défaut qui a avancé, ou un commit
poussé d'ailleurs sur la branche distante, n'entrent plus dans le diff ni
dans les sujets. Seuls les sujets dont le lot change le statut ou le
« Fait quand » font la barre du relecteur ; un `après` changé, un constat
ajouté ou un sujet clos rangé par `socle archive` n'y sont plus. Un
`--base` ou un `--since` inconnus, un `--since` qui n'est pas un ancêtre
de HEAD, une base sans ancêtre commun avec HEAD sont refusés (code 2), au
lieu d'un dossier vide. Le dossier dit ce que la branche distante porte
déjà du lot, sur combien de commits il mesure un lot déjà poussé, et la
vraie raison d'un dossier vide (branche par défaut devinée, clone
superficiel) ; sous `--since`, la commande qu'il propose garde `--since`.
Après une fusion par écrasement, une branche repartie de la branche par
défaut ne ramène plus le lot fusionné dans la revue du suivant.
Le skill `socle-review`, une copie protégée, change.

À faire : un lot déjà poussé en tout ou en partie, ou sur une branche qui
porte des lots déjà relus, se relit par `python3 .socle/socle review
--base <le commit d'avant le lot>`.

## 2026-11-15-a — Le skill socle-batch dit quand compacter et quel modèle pour quel travail

La section « La consommation » du skill `socle-batch` a deux règles de
plus. L'agent ne compacte pas lui-même : il écrit la mémoire (chantier
actif, journal), puis demande le compactage à l'humain, à la fin d'un lot
si l'humain garde la session au-delà, et avant toute attente qui peut
passer l'heure sans changer de session ; près d'une limite, le seuil qui
fait changer de session prime ; après la pause, compacter relit toute la
conversation au prix fort. Le modèle est celui que demande la qualité du
travail, jamais un moindre pour tenir une limite : une limite retarde un
lot, elle ne l'allège pas. Entre ceux qui le font aussi bien, celui qui
consomme le moins de la limite par jeton, surtout pour la conversation
qui orchestre ; l'humain choisit celui de la session, sur le conseil de
l'agent ; le modèle que fixent les instructions du projet prime, et un
sous-agent reçoit le sien explicitement à son lancement.

À faire : le skill est dans la demande des fichiers protégés de la mise à
jour ; une fois posé, demander le compactage aux moments qu'il dit,
conseiller à l'humain le modèle de la session, et nommer le modèle de
chaque sous-agent à son lancement.

## 2026-11-14-k — Le hook de l'agent voit ce qu'écrivent cp -t, find -delete, xargs, bash -ec, sort -o et python -c

Le hook de l'agent juge désormais ces écritures d'un fichier protégé :
`cp`, `ln`, `install` et `mv` écrivent le dossier de `-t`, `sort` le
fichier de `-o` ; `bash -ec '…'`, `bash -lc '…'` et `bash -c -- '…'`
ouvrent leur commande ; `find -delete`, ou `find -exec rm {} +`, se juge
par ses points de départ et les filtres de nom ou de chemin qui gardent
son action, à toute profondeur : `find . -name '*.pyc' -delete` passe,
`find . -name '*.toml' -delete` est refusé. Un filtre ne garde que
l'action qui le suit, hors d'un `!` et de l'autre branche d'un `-o` ;
le `*` d'un `-path` traverse les dossiers, comme dans `find`. `python -c`
et `xargs` d'un écrivain, que le hook ne sait pas lire, se jugent par les
chemins protégés qu'ils citent en toutes lettres : `echo <fichier
protégé> | xargs rm` est refusé, comme un `python -c` qui cite un
fichier protégé, même pour le lire.

À faire : lire un fichier protégé par `cat` ou par l'outil de lecture,
plutôt que par un `python -c` qui le cite, que le hook refuse désormais ;
il refuse aussi un `python -c` qui cite un dossier contenant un fichier
protégé, même pour le lister (`os.listdir('.socle')`) : le lister par
`ls`. Le hook refuse de même un `find` qui supprime ou écrit ce qu'il
trouve depuis la racine sans filtre de nom ou de chemin, même avec
`-type` ou `-empty` (`find . -type d -empty -delete`, `find . -type f
-exec sed -i … {} +`) : lui donner un filtre de nom ou de chemin, ou le
faire partir d'un dossier du projet.

## 2026-11-14-j — Le hook de l'agent ne perd plus la commande qui suit un dièse ou des guillemets imbriqués

Le hook de l'agent lit un `#` comme le shell : il n'ouvre un commentaire
qu'en tête d'un mot, et le commentaire s'arrête à la fin de sa ligne. Un
`#` au milieu d'un mot (`x#`, `$#`, une adresse) ne fait plus perdre la
commande qui suit, ni un commentaire en fin de ligne celle de la ligne
suivante. Une substitution entre guillemets dont l'argument a ses propres
guillemets (`"$(cmd "arg")"`) se lit aussi comme le shell la lit : la
commande qui la suit se juge. Ce que lance la substitution elle-même ne se
juge toujours pas.

À faire : rien.

## 2026-11-14-i — Le hook de l'agent lit les conditions et les boucles

Le hook de l'agent juge désormais une commande écrite derrière un mot
réservé du shell (`then`, `else`, `elif`, `do`, `!`, `{`, `if`, `while`,
`until`) : une écriture d'un fichier protégé, une action irréversible ou une
commande réservée à l'humain dans le corps d'une condition ou d'une boucle
ne passe plus, comme hors d'elle. Ce qu'une condition ou une boucle change,
son dossier et ses variables, devient inconnu après elle, sauf un dossier
où elle revient (`for d in */; do cd "$d"; …; cd ..; done`) sans qu'un
`break` ou un `continue` l'ait quittée ailleurs ; le corps d'un `for` se
juge une fois par mot de sa liste, sa variable liée à ce mot, si bien que
`for d in .socle memory; do cd $d; …; done` se juge dans chacun des deux
dossiers, et `for f in *.md; do sed -i … "$f"; done` par son motif. Le corps d'une
fonction (`f() { …; }`) se juge, mais ce qu'il change ne vaut pas pour la
suite : il ne s'exécute pas là où il s'écrit.

À faire : rien, sauf si le hook refuse désormais une boucle qui écrit vers
une variable qu'il ne connaît pas (`while read f; do sed -i … "$f"; done`) :
écrire la liste des fichiers en toutes lettres, dans un `for`, ou les
traiter par l'outil d'écriture de fichiers. Des `for` imbriqués de
plusieurs milliers de tours, qu'il ne déplie pas, ont la même variable
inconnue : les découper en commandes plus courtes.

## 2026-11-14-h — Le hook de l'agent lit depuis son dossier courant le fichier qu'une commande publie

Pour juger une fuite de la mémoire privée, le hook de l'agent lit le
fichier qu'une commande publie (`git commit -F`, `gh … --body-file`, `gh
api -F champ=@x`). Il lisait un chemin relatif depuis la racine du projet,
quel que soit le dossier courant de l'agent : après un `cd docs`, `git
commit -F message.txt` lui faisait lire le `message.txt` de la racine, et
non celui que git publie. Il le lit désormais depuis le dossier courant de
l'agent, comme les chemins qu'une commande écrit.

À faire : rien.

## 2026-11-14-g — Le hook de l'agent refuse la suppression d'un dossier qui contient le projet

Le hook de l'agent laissait passer `rm -rf ..` lancé depuis la racine, et
la suppression d'un dossier qui la contient (le dossier de l'utilisateur,
celui des worktrees d'un sous-agent) : elle emporterait le code, la
mémoire, la politique et les hooks, et aucun contrôle ne la rattrape
ensuite. Il refuse désormais la suppression d'un tel dossier par les
arguments de `rm`, les sources d'un `mv`, ce que balaie `git clean` et les
points de départ d'un `find` qui supprime (`-delete`, `-exec rm`), son
chemin développé comme tout chemin que le hook juge ; et celle du projet
par un `find` qui part de sa racine sans qu'un filtre de nom ou de chemin
garde ce qu'il supprime (`find . -delete`, `find . -type f -delete`, `find
. -delete -name '*.pyc'`, dont le filtre vient après l'action, ou `find .
-path ./.git -prune -o -delete`). Un dossier voisin du projet, un dossier
du projet (`find build -delete`) et un `find` qui filtre ce qu'il
supprime sous la racine restent libres.

À faire : rien. Un tel refus se lève en visant un dossier du projet, ou
hors de lui un dossier qui ne le contient pas, écrit en toutes lettres.

## 2026-11-14-f — Le modèle de menace du hook de l'agent

Le guide dit désormais ce que le hook de l'agent arrête : les erreurs d'un
agent coopératif, avant qu'elles agissent. Il juge les formes du shell
qu'un agent écrit dans son travail, et, quelle qu'en soit la forme, ce que
rien ne rattrape ensuite : supprimer le projet ou un dossier qui le
contient, une action externe irréversible, une fuite de la mémoire privée
dans ce qui se publie. Une écriture d'un fichier protégé sous une forme
qu'on n'écrit que pour contourner (un `eval`, `IFS`, un chemin construit au
vol dans un autre langage) est hors de son modèle : le contrôle
`protege.fichiers` la refuse ensuite. Le hook lui-même ne change pas. La
suppression du projet lui échappe encore quand un autre programme que
`rm`, `mv`, `git clean` ou `find` la fait (`rsync --delete`, `git worktree
remove`, un `python3 -c` qui appelle `shutil.rmtree`, `xargs rm`) : rien
ne la rattrape.

À faire : un trou du hook de cette dernière sorte, qu'une revue trouve,
n'ouvre pas de sujet au backlog ; un trou par lequel passe ce que rien ne
rattrape en ouvre un, quelle qu'en soit la forme.

## 2026-11-14-e — Le skill socle-batch conduit un lot

Un skill nouveau du socle, `socle-batch`, posé et protégé comme les autres
sous `.claude/skills/`, dit comment mener un lot de sa formation à sa
livraison : l'annoncer, un sous-agent par sujet, la revue sans contexte
avant tout push, l'intégration, la CI et la fusion, une session par lot,
les seuils de consommation au-delà desquels on range, et le changement de
session avec le prompt de la suivante. Après la fusion, rien ne se pousse
sans travail neuf. Un agent sans sous-agents mène le lot seul.

À faire : le skill est dans la demande des fichiers protégés de la mise à
jour ; une procédure du projet qui menait déjà ses lots ne garde que ce qui
lui est propre.

## 2026-11-14-d — Un lot se garde au backlog

Un lot, les sujets qu'on mène ensemble parce qu'ils touchent les mêmes
fichiers, le même garde-fou ou les mêmes tests et qu'une seule revue les
juge, se garde désormais au backlog : un sujet marqué `forme : lot`, dont
`après` nomme ses sujets et le lot d'avant. L'état montre le prochain lot à
côté du prochain jalon, avec ce qui en reste et où en est chacun de ses
sujets. Un lot n'est jamais un sujet prêt, et il ne se clôt pas avant ses
sujets.

À faire : poser en lot les sujets qu'on prévoit de mener ensemble, au lieu
de ne les écrire que dans le chantier actif ; clore le lot quand ses sujets
le sont.

## 2026-11-14-c — Les notes de version

Ce fichier existe. Une mise à jour qui recopie le moteur imprime, entre ce
qu'elle a posé et l'audit, les entrées que la copie remplacée n'avait pas ;
une copie qui n'en avait aucune les reçoit toutes, dont celles qui décrivent
ce que le projet a déjà. Le message de commit que propose « Et maintenant »
nomme leurs identifiants dans un second paragraphe, pour la session suivante.

À faire : lire chaque entrée donnée et faire ce qu'elle demande ; garder ce
second paragraphe dans le commit de la mise à jour. Une session qui trouve
une mise à jour qu'elle n'a pas lancée lit les entrées que ce commit nomme.

## 2026-11-14-b — La fin de tour dit la mise à jour en une ligne

Entre l'installation et le push de sa demande, la fin de tour ne liste plus
chaque fichier protégé que la mise à jour a posés, avec sa commande de
remise : une seule ligne, « une mise à jour du socle attend sa demande : la
poser », avec leur nombre et la commande qui les liste avec leurs empreintes
(`python3 .socle/socle check --stage agent --only protege.fichiers`). Le
verrou du moteur nomme désormais, sous `[installed]`, ceux que l'installeur
a posés hors du moteur, avec leur empreinte : c'est ainsi qu'elle les
reconnaît.

À faire : ne pas remettre ces fichiers, poser la demande. Un fichier protégé
changé avant ou après le passage de l'installeur garde sa ligne et sa
commande de remise.

## 2026-11-14-a — Une réponse de l'humain se consigne aussitôt, et part avec ce qu'elle autorise

Une réponse donnée dans la conversation se consigne tout de suite dans
l'arbre (`python3 .socle/socle answer D-NNNN valider --relayed …`) : l'état
lit l'arbre et ne la dit plus en attente. Elle se commite et se pousse avec
le changement qu'elle autorise (une valeur attendue, une clé des garde-fous,
un fichier protégé), dans le même push, jamais avant : la CI d'un push ne
compte que les validations de sa plage. Seul un fichier protégé peut la
précéder, poussé sous la demande en attente. Un contrôle nouveau,
`demandes.reponse-seule`, avertit quand la réponse partirait seule : dans
`verify --fast`, au commit et avant le push. Le skill `socle-request`, une
copie protégée, le dit.

À faire : consigner chaque réponse dès qu'elle est donnée, et la pousser
avec ce qu'elle autorise. Poussée seule, elle ne couvre pas le changement qui
la suit : la consigner alors une seconde fois.

## 2026-11-13-c — La revue juge un lot contre ses sujets

Le dossier de `python3 .socle/socle review` donne au relecteur le « Fait
quand » de chaque sujet que le lot touche, même ouvert, et les titres de
ceux qu'il ouvre ; le relecteur classe chaque constat, bloquant (un critère
coché ou une décision contredits, une régression, une perte de données, un
contournement d'un garde-fou dans son modèle de menace) ou pour le backlog.
Le skill `socle-review`, une copie protégée, change.

À faire : corriger les bloquants dans le lot et mettre les autres au backlog ;
une seconde revue seulement si la correction est lourde, sur elle seule
(`python3 .socle/socle review --since <commit relu>`). Un sujet qui pose ou
change un garde-fou écrit avant son code une section « ## Modèle de menace »
(ce qu'il arrête, ce qu'il laisse passer) ; un sujet dont la conception
n'est pas tranchée, sa spécification.

## 2026-11-13-b — Le hook de l'agent développe les chemins comme le shell

Le hook juge un chemin qu'une commande shell écrit tel que le shell le
développerait : variables, motifs (`*`, `?`), accolades, `~`, `cd` et
`pushd` suivis, chemins relatifs au dossier courant. Ce qu'il ne sait pas
développer (une variable inconnue, `$(…)`, un `cd` vers un tel chemin) est
refusé s'il peut tomber dans le projet. Les faux refus connus : `$(mktemp -d)`
ou `$(git rev-parse --show-toplevel)` gardés dans une variable ou pris pour
cible d'un `cd`, une boucle `for` sur une liste écrite.

À faire : sur un refus, écrire le chemin en toutes lettres, ou affecter la
variable plus tôt dans la même commande (`F=/tmp/x; echo y > "$F"`). Le hook
n'est qu'une première barrière : le contrôle `protege.fichiers` reste la
garantie.

## 2026-11-13-a — La sortie du démarrage est bornée

La sortie du hook de démarrage dépassait ce que Claude Code remet entier, et
l'agent n'en recevait qu'un aperçu. Elle tient désormais sous
`[startup] max_bytes` des garde-fous (9 500 octets) : d'abord ce qui demande
d'agir, puis l'état, le chantier actif en entier, les faits par leur titre
et les dix dernières décisions. Une partie qui dépasse sa part perd des
lignes entières, et une dernière ligne « !! coupé » dit ce qui manque et où
le lire. Le budget du chantier actif passe à 3 700 octets, public et privé
ensemble.

À faire : lire aussitôt ce qu'une ligne « !! coupé » dit manquer
(`python3 .socle/socle state --short` pour l'état entier,
`python3 .socle/socle show <ID>` pour une entrée). Si l'installeur dit que le
budget de `memory/active.md` est au-dessus de sa part, le baisser à la valeur
qu'il donne (durcir est libre), puis raccourcir le chantier actif, ce qui en
sort allant au journal.

## 2026-11-12-a — L'adoption ne tolère que les constats déjà présents

Dans un projet adopté, un contrôle sous `[adoption] warn_only` ne passe plus
en avertissement tout entier : seuls les constats consignés sous
`[adoption.tolerated]` des garde-fous le sont, et tout constat nouveau
échoue. À la mise à jour, l'installeur y consigne les constats de la base
encore présents, et le dit. Un fichier renommé garde ses constats si sa clé
est renommée dans la même pull request.

À faire : lire ce que l'installeur dit de la liste ; corriger un constat
nouveau au lieu de l'ajouter, puisqu'ajouter assouplit et attend une demande
validée ; retirer un constat résorbé, ce qui est libre ; renommer la clé d'un
fichier renommé dans la pull request qui le renomme.

## 2026-11-11-b — L'agent peut remettre un fichier protégé à son état du dernier commit

Le hook de l'agent laisse passer `git restore --source=HEAD -- <fichier>` et
`git checkout HEAD -- <fichier>`, chaque chemin écrit en toutes lettres, et
`rm <fichier>` pour un fichier apparu sous un chemin protégé que git ne suit
pas. Les réglages de Claude Code en restent exclus, et un fichier que cite
une demande dont l'approbation n'est pas commitée est épargné.

À faire : rien ; c'est la forme que donnent le refus d'écriture et l'erreur
de `protege.fichiers`, pour défaire un changement fait par erreur.

## 2026-11-11-a — Le hook refuse l'installeur hors du mode du verrou

Le hook de l'agent refuse `socle install` sur un projet équipé dans un autre
mode que celui de son verrou, et une cible qu'il ne sait pas résoudre (une
variable, `$(…)`, `~autre`, dans la cible ou dans le `cd` qui la précède).
La ligne de commande refuse les options abrégées.

À faire : lancer la mise à jour dans le mode du verrou, la cible écrite en
toutes lettres (`--target .`) ; changer le mode d'un projet revient à
l'humain.

## 2026-11-10-b — La mise à jour approuvée par une demande

L'installeur rend 0 quand l'installation a réussi et que seule
l'approbation des fichiers protégés attend. En session cloud, la demande qui
les approuve se pose par `python3 .socle/socle new request "<décision>"`, qui
en imprime le contrat ; chaque fichier protégé s'y écrit sur sa ligne, son
chemin et son empreinte sans rien d'autre, et ces lignes ne comptent pas
dans le budget de la demande. Le hook avant commit refuse une référence que
le commit ne contient pas.

À faire : suivre « Et maintenant » dans son ordre : la demande seule
d'abord, poussée, puis les fichiers protégés avec ce qui les cite (journal,
chantier actif).

## 2026-11-10-a — Les branches jetables

Une branche dont le nom commence par un préfixe de `[branches] disposable`
des garde-fous, `proto/` à défaut, n'est pas jugée par la CI à chaque envoi ;
sa pull request la juge en entier, et la protection de la branche par défaut
bloque la fusion tant que la CI est rouge. Le workflow de CI, un fichier
protégé, change à la mise à jour.

À faire : rien. Un essai qu'on ne veut pas faire juger à chaque push va sur
une branche `proto/…` ; ajouter un préfixe assouplit, et attend une demande
validée.

## 2026-11-09-a — L'empreinte de lecture ne couvre plus les métadonnées

L'empreinte d'une entrée de la mémoire (`ID@xxxxxxxx`, que
`python3 .socle/socle show` imprime) couvre son titre et son corps, sans les
lignes `>` qui suivent le titre : changer un statut ne périme plus une
citation. Toutes les empreintes changent donc avec cette version ; une
citation écrite avant reste acceptée tant qu'elle correspond. Une citation
ne prouve plus qu'un statut a été lu.

À faire : relire une entrée (`python3 .socle/socle show <ID>`) avant de la
citer de nouveau, pour en prendre l'empreinte ; ne pas récrire les
citations anciennes. Lire le statut dans l'index (`python3 .socle/socle show
--index decisions`, ou `backlog`).
