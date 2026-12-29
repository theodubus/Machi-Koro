---
name: socle-request
description: Poser une demande de décision humaine, relayer la réponse de l'humain, ou consigner une décision prise en séance. À utiliser quand une décision revient à l'humain (politique d'autonomie, points 1 à 4, 7 et 8), quand il répond à une demande, quand il tranche une question dans la conversation, ou quand une de ses paroles vaut au-delà du tour.
---

# Les demandes de décision humaine

Une demande se suffit à elle-même. L'humain répond dans la conversation ; l'agent consigne sa
réponse mot pour mot, sans jamais la choisir.

## Poser une demande

1. `python3 .socle/socle new request "<décision>"` pose le squelette,
   donne l'identifiant, et imprime le contrat que le lint jugera.
2. Remplir les huit champs, d'un bloc, toutes les sections à la fois :
   le hook juge la demande entière à chaque écriture, et refuse celle
   dont une section garde le gabarit.
   - **Décision demandée** : en une phrase.
   - **Contexte** : pour l'humain absent depuis des semaines, trois
     paragraphes ouverts par leur nom en gras : **Le projet.** (ce qu'il
     fait, pour qui, même s'il le sait), **Le chantier.** (son but, le fait
     et le reste ; les décisions passées par leur contenu et leur date, pas
     leur numéro) et **La question.** (ce qui la pose maintenant). Puis le
     détail sur place, sans renvoi : soixante mots au moins, chaque terme
     du projet expliqué à sa première apparition.
   - **Éléments cités** : chaque identifiant décrit en clair, avec
     l'empreinte de la version lue (`- B-NNNN@xxxxxxxx — ce que c'est, en
     une phrase`), jamais seul. Un fichier protégé à approuver (ceux d'une
     mise à jour) s'y écrit seul sur sa ligne, chemin et empreinte nouvelle,
     sans description : `python3 .socle/socle new request "<décision>"
     --protected` les y écrit.
   - **Où regarder** : un lien vers chaque document à lire
     (`python3 .socle/socle url <chemin>`), et ce qu'il faut y vérifier.
   - **Options** : pour chacune, l'effort, le risque, la réversibilité.
   - **Conséquences** : si l'humain valide, s'il refuse, sans réponse.
   - **Recommandation** : le vérifié séparé du supposé.
   - **Réponses possibles** : une liste `` - `valeur` — sens `` des
     réponses de base, les mêmes partout : `valider` (la recommandation),
     `refuser` et `contexte-insuffisant` ; une demande de choix y ajoute ses
     options, sans synonyme (`approuver`, `oui`…). Seule `valider` autorise à changer un test ou
     une clé des seuils que la demande nomme.
3. Une demande qui passe la moitié de son budget (`new request` le donne)
   se fait relire à froid avant d'être poussée ; une demande plus courte,
   ou qui ne fait qu'approuver des fichiers protégés par leurs empreintes,
   part sans elle. Le relecteur : un sous-agent (outil `Agent`), dont le
   seul message est le dossier de `python3 .socle/socle
   review --request D-NNNN`, tel quel. Il reçoit explicitement à son
   lancement (`model`) le modèle le plus capable disponible jusqu'à Opus,
   quel que soit celui de la session, sur la dernière version de sa
   famille (un alias qui en désigne une plus ancienne : sans `model`, il
   hérite de la session) ; Fable, s'il est disponible, seulement si
   l'humain le demande. Il lit la demande en humain absent depuis trois
   semaines, et rend en un seul message, sans lancer d'outil, ce
   qu'il en a compris et ce qui lui manque pour décider. Un
   compte rendu qui compte un outil lancé dit une lecture qui n'était pas
   à froid : le récap le dit. Réécrire ce qu'il ne comprendrait pas ;
   écarter, d'une raison, ce qui n'aide pas à décider ou qu'un lien donne
   déjà. Le récap le dit : `Relecture
   à froid (<modèle>) : <n> points, <k> corrigés ; écartés : …`. Un agent sans
   sous-agents saute cette étape, et son récap le dit.
4. Commiter et pousser la demande telle quelle, puis donner son lien
   (`python3 .socle/socle url D-NNNN`) dans la conversation. Travailler sur
   autre chose en attendant la réponse (politique, point 8).

## Attendre la réponse

Une demande posée, ou une question dans la conversation : le tour qui
finit sur l'attente de la réponse, qui n'a pas d'heure, prépare d'abord
la passation (skill `socle-handoff`), sans heure de départ. L'humain
répond ici, ou dans une session neuve, où il écrit « reprends » puis sa
réponse ; le récap lui dit les deux. S'il répond ici, la session retire
la passation à son premier commit, et continue.

## Relayer une réponse

1. Écrire le texte exact de l'humain dans un fichier.
2. Consigner la réponse :

```sh
python3 .socle/socle answer D-NNNN <réponse> --relayed --by <nom> --quote-file <fichier>
```

3. Recopier la réponse au journal, avec son texte exact.

La réponse se consigne, se commite et se pousse dès qu'elle est donnée.
Elle couvre le changement qu'elle autorise (une valeur attendue, une clé
des garde-fous, un fichier protégé) dans sa pull request, ou après sa
fusion tant qu'une tâche ouverte la cite et que ce qu'elle nomme n'a pas
bougé depuis la demande ; cette tâche fait le changement, et se clôt avec
lui.

Une réponse ne se relaie qu'à une demande poussée telle quelle. Une
demande répondue est gelée. La réponse `contexte-insuffisant` renvoie la
demande : la réécrire en une demande nouvelle, qui la remplace et la cite.

Un test que la demande nomme, changé avant réponse, reste dans l'arbre ;
si la CI du socle est exigée, il se commite et se pousse après la demande.

## Un fichier protégé que l'humain a commité lui-même

Il est sur une branche à lui (l'éditeur web de GitHub en ouvre une).
Après `git fetch origin`, sur la branche de l'agent, jamais dans une
copie détachée, dans cet ordre :

1. la demande, posée par `python3 .socle/socle new request "<décision>"
   --protected --from origin/<sa branche>`, commitée et poussée ;
2. la réponse, consignée, commitée et poussée ;
3. `git merge --no-edit origin/<sa branche>`.

## Une conception à trancher

Un besoin dont la conception n'est pas tranchée pose d'abord sa question
d'intention, dans la conversation, en quelques lignes : le besoin tel que
l'agent le comprend, le choix qui reste, sa recommandation ; la réponse
se consigne en séance (plus bas). Elle ne demande que l'intention, ce que
l'humain veut obtenir, et dit ce qui se passe aujourd'hui, en mots qui se
comprennent sans le code ni le raisonnement de l'agent. Un choix de voie
réversible et mesurable ne s'y pose pas : il revient à l'agent, qui
l'écrit en ADR. Puis sa spécification et son code se font dans le même
lot, la spécification d'abord. Ce qui reste coûteux à
défaire va ensuite en demande, courte ; le reste, l'agent le décide en
décision.

## Ranger la parole de l'humain selon sa nature

Une parole de l'humain qui vaut au-delà du tour s'écrit avant de
continuer, mot pour mot, et au journal, selon sa nature :

- une règle de travail de l'agent (une préférence, une interdiction, une
  façon de faire) : une consigne (`socle new directive`), que chaque
  démarrage injecte ;
- une décision sur le projet (un choix, une priorité, une autorisation) :
  une décision, consignée en séance comme ci-dessous ;
- une parole bornée à la session : une ligne datée du chantier actif, qui
  part avec elle ;
- une attente (« pas avant que X soit fait ») : un besoin au statut
  `bloqué`, qui dit ce qu'il attend ; il se lève en se fermant.

## Consigner une décision prise en séance

Ce que l'humain tranche dans la conversation, de lui-même ou sur une question
courte de la réponse, se consigne aussitôt, sa réponse mot pour mot ; `--about <chemin>` désigne ce qu'elle approuve :

```sh
python3 .socle/socle decision "<question>" <réponse> --relayed --by <nom> --quote-file <fichier>
```

Une décision que l'humain donne sans qu'on la lui demande (un choix, une
autorisation, « supprime ce test ») se consigne sans question inventée ni
réponse à choisir : son texte exact, sous un titre qui la dit en une
phrase sans rien nommer qu'il ne nomme. Validée, elle autorise ce qu'elle
nomme comme une demande validée :

```sh
python3 .socle/socle decision "<la décision en une phrase>" --unprompted --relayed --by <nom> --quote-file <fichier>
```

Une consigne de l'humain ne se lève que par sa parole : elle se consigne
ainsi, en séance, puis la consigne passe `levée`, avec
`levée-par : D-NNNN`, cette décision.

Un contenu montré dans la conversation que l'humain valide (un format, un
exemple, un texte) s'écrit d'abord tel quel dans le dépôt, puis la
décision le désigne (`--about <chemin>`), et les tâches qui en découlent
citent ce chemin.

**La variante légère**, pour des valeurs attendues changées
mécaniquement, des tests qui lisent un format que l'humain vient de
valider : une question dans la conversation qui nomme chaque test, avec
sa valeur avant et après ; sa réponse se consigne mot pour mot en
décision de séance, dont le texte (`--question-file`) nomme les tests, et
se commite avec eux. Tout autre changement de valeur attendue, ou
suppression d'un test, garde la demande écrite.

## Ce que l'agent ne fait jamais

Répondre à la place de l'humain (`socle answer` sans `--relayed` ni
citation), ni lancer `socle approve`, réservé à l'humain.
