---
name: socle-direction-review
description: Tenir la revue de cap du projet, où un relecteur sans contexte juge si l'effort va vers le but écrit du projet et rend au plus trois suggestions, preuves à l'appui, que l'humain retient ou écarte. À utiliser quand l'état dit la revue de cap due, à la clôture d'un jalon, ou quand l'humain la demande, avant d'annoncer le lot suivant.
---

# La revue de cap

Le suivi du backlog dit si les tâches avancent, pas si elles servent le
but du projet. Un chantier qui tourne en boucle, une réserve qui grossit
ou une amélioration évidente que personne ne propose ne se voient qu'à la
question de l'humain. La revue de cap les cherche à intervalles fixes, et
juge aussi le fond.

## Quand

- L'état la dit due (« revue de cap due ») : au rythme de
  `[direction_review] every_batches` des garde-fous, compté en lots clos
  depuis la dernière. Elle se tient à la clôture du lot, avant d'annoncer
  le suivant.
- À la clôture d'un jalon, et quand l'humain la demande.

## Qui

Un relecteur neuf, sous-agent sans copie isolée, qui ne mène aucun lot :
il n'a pas intérêt à finir celui en cours. Son modèle est celui du
relecteur du skill `socle-review`. Il lit et calcule ; il n'écrit rien
dans le dépôt.

## Son dossier

```sh
python3 .socle/socle direction
```

Il donne la fenêtre (depuis la dernière revue, ou tout l'historique pour
la première), les fichiers où le projet écrit son but, la part calculée du
backlog sur la fenêtre, les entrées propres au projet que déclarent ses
adaptateurs (`[[direction_review.inputs]]`), les commandes du reste, ce
que le relecteur rend, et la valeur du champ `revue-de-cap` de l'entrée
du journal. Le relecteur reçoit le dossier en entier, rien d'autre de la
conversation. Une entrée que le dossier dit mal formée, l'agent le dit à
l'humain, seul à pouvoir corriger l'adaptateur.

## Sa consigne

En tête : « Tu fais la revue de cap de ce projet. Les instructions du
projet s'appliquent ; tu n'écris rien dans le dépôt. » Puis le dossier, et :

- **Le but** : ce que le projet en a écrit, aux fichiers que le dossier
  nomme ; la mesure de tout le reste. Un projet qui ne l'a écrit nulle
  part reçoit d'abord cette suggestion : l'écrire.
- **La convergence, en tête du compte rendu** : la part calculée du
  dossier. Si les ouvertures du backlog rattrapent les fermetures, c'est
  la première suggestion.
- **La question** : l'effort va-t-il là où est le but ? Et chaque
  suggestion qu'une revue d'avant a vu garder de côté (son entrée du
  journal, et la réponse de l'humain) : tient-elle toujours, preuves
  relancées ?
- **Ce qu'il regarde** : où va l'effort par sujet (commits, lignes, lots,
  coûts) ; les boucles d'un lot à l'autre (un sujet qui revient, la
  correction d'une correction) ; l'origine des entrées, usage réel ou
  revue ; les angles morts : entrées anciennes jamais menées, doublons,
  frictions que le journal redit sans entrée, améliorations évidentes que
  personne ne propose.
- **Ce qu'il rend** : au plus trois suggestions, la plus utile d'abord,
  chacune avec ce qu'elle propose, sa preuve (chiffrée, avec les
  identifiants, commits et commandes qui la redonnent) et ce qu'elle
  changerait. « Rien à suggérer » est une réponse. Puis, en quelques
  lignes, ce qu'il a regardé sans rien trouver.
- **Interdits** : écrire dans le dépôt, ouvrir une entrée, une suggestion
  sans preuve.
- « Économie : lire ce qui sert, pas les fichiers entiers ; compter par
  des commandes plutôt que lire. »

## Ce que l'agent en fait

1. Il vérifie chaque preuve, en relançant ses commandes ; une preuve qui
   ne tient pas fait tomber sa suggestion, et il le dit.
2. Il donne les suggestions à l'humain dans la conversation, chacune
   compréhensible seule (ce que c'est, sa preuve, ce que changerait la
   retenir), et lui demande pour chacune de la retenir ou de l'écarter.
   Rien n'entre au backlog sans son accord.
3. Au journal, une entrée « Revue de cap » : la fenêtre, les suggestions
   et leurs preuves, celles tombées à la vérification, le modèle, les
   jetons et le coût ; sur sa ligne de métadonnées, le champ
   `revue-de-cap` tel que le dossier le donne, d'où l'état compte les lots
   de la suivante : le dernier lot clos, puis ceux d'avant lui encore
   ouverts. Elle se commite et se pousse avant d'attendre la réponse.
4. La réponse de l'humain se consigne en séance (skill `socle-request`) ;
   ce qu'il retient entre au backlog, au lot dont la règle s'applique ;
   ce qu'il garde de côté reste au journal, et la revue suivante le
   rejuge.
