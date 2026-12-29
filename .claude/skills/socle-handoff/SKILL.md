---
name: socle-handoff
description: Passer la main à une session neuve, à la fin d'un lot, près d'une limite d'usage ou avant une longue attente — écrire la passation dans la mémoire, puis programmer la session suivante ou dire à l'humain de demander la reprise, selon le mode, avec la garde contre le travail en double. À utiliser après le rangement de socle-batch, quand l'humain change de mode, et quand la garde d'une reprise refuse la passation ; acceptée, la reprise suit ses étapes sans ce skill.
---

# Passer la main à une session neuve

Une session enchaîne les lots que son budget permet (skill
`socle-batch`). Quand elle s'arrête, elle écrit sa passation, la
commite et la pousse ; la session suivante la trouve et
juge sa garde. Les heures de la passation
sont en UTC ; celles que lit l'humain, à son heure.

## Les deux modes

- **Session programmée**, par défaut : l'agent crée la session suivante
  et programme son réveil.
- **Prompt à copier** : le récap dit à l'humain d'ouvrir une session
  neuve et d'y demander la reprise.

Le mode est celui que dit une consigne en vigueur ; sans elle, la
session programmée. L'humain en change en le disant : l'agent consigne sa
parole en séance, lève la consigne d'avant et écrit la nouvelle
(`socle new directive`), avec son texte exact (skill `socle-request`). Passer au
prompt à copier annule ce qui est programmé, la tâche supprimée
(`delete_trigger`) et la session créée archivée (`archive_session`), et
le dit, avec le lien de chaque session annulée.

**Pour cette fois.** « Manuel » ou « auto », dit sans parler du défaut
(« désormais », « par défaut »), demande l'autre mode pour cette fois : le
mode ne change pas, aucune consigne ne se lève ni ne s'écrit, et rien ne se
commite pour cela. « Manuel » annule ce qui est programmé, comme ci-dessus, ou
n'y programme rien ; la passation déjà écrite se reprend telle quelle.
« Auto » programme la session suivante, et une session que sa tâche
programmée a réveillée fait de même, sous les bornes, jusqu'au message
suivant de l'humain.

Le prompt à copier s'applique aussi, le récap disant pourquoi, hors d'une
session cloud de Claude Code (sans `create_session` ni `create_trigger`),
et à une borne.

## Le moment

| Le moment | L'heure de la session suivante |
| --- | --- |
| Lot livré | tout de suite : la minute qui suit |
| Rangement à dix points d'une limite (`socle-batch`) | la remise à zéro de cette fenêtre, plus cinq minutes |
| Avant une attente de plus d'une heure (une CI longue, une heure donnée) | la fin de l'attente |
| Avant d'attendre la réponse de l'humain | aucune : sans `--scheduled` |

Une attente plus courte part en arrière-plan, la main rendue.

Une session ne part que si le coût estimé de son lot tient dans ce qui
reste de la fenêtre de cinq heures, la marge du rangement comprise, et
jamais sur une semaine au-delà de 75 % (le défaut de `[handoff]
week_ceiling`, que la politique règle ; à 100, la semaine ne borne pas) :
sinon, son heure recule à la remise à zéro de cette fenêtre, plus cinq
minutes. La commande calcule
cette heure, ou prend celle que l'humain demande (`--start`) : avec `--scheduled`, `--usage <cinq heures>@<remise à
zéro>,<semaine>@<remise à zéro>`, lues comme pour les réveils
(`--help`). Le coût est le plus grand des trois
derniers lots clos mesurés ; sans mesure, `--cost <cinq heures>,<semaine>`
le donne.

## Les bornes

Rien ne se programme, et le récap dit de demander la reprise :

- quand le prochain lot n'a aucune tâche prête dans l'état, ni le
  backlog hors celles de l'humain, sauf s'il n'attend que sa revue
  et sa livraison, ou revue de cap due ; une demande qui ne le bloque pas ne l'arrête pas ;
- après deux lots menés sans message de l'humain, le lot en cours
  compris ;
- quand la plateforme refuse de créer la session, ou la créerait au bout
  de sa lignée (`lineage` de `get_session` : `depth` + 1 = `limit`), où
  ni réveil ni passation ne s'arment.

La chaîne (`--chain`) compte ces lots : 0 si l'humain a écrit dans la
session ; sinon, celle de sa passation, plus un. Son message relayé, ou
écrit dans la précédente depuis la passation, compte. Le prompt à copier
porte 0. Avec `--scheduled`, la commande la refuse aux deux premières
bornes.

## Écrire la passation

D'abord le rangement (skill `socle-batch`, « Changer de session ») :
l'entrée du journal qui dit la passation, sans les liens que seul le récap
donnera ; les réveils et les branches locales de brouillon retirés ;
aucun calcul laissé dans le conteneur, qui s'archive ; l'attente dite
dans `--waiting`. Puis, avec `--scheduled` pour une session programmée :

```sh
python3 .socle/socle handoff write --chain <n> --waiting "<ce qui attend>"
```

La passation se commite en dernier et se pousse, avant toute fusion de
la pull request : quand l'agent la fusionne lui-même, elle en est le
dernier commit, `--waiting` disant la fusion à venir. La fusion la porte
sur la branche par défaut, et la branche, que l'hébergeur supprime, ne se
repousse plus. Puis la garde, sans argument, doit la trouver en attente
(ses étapes valent pour la session neuve) ; sinon, rien ne
se programme, et le récap dit pourquoi :

```sh
python3 .socle/socle handoff check
```

Plus rien ne se pousse ensuite ; un commit nécessaire après, avant la
fusion, réécrit la passation (`write`, sans `--usage` avant son départ)
dans ce même commit, et la garde se relance.

## Programmer

La passation écrite avec `--scheduled` (plus haut, `socle-batch` rangé) :

1. `create_session`, sans `prompt` : `source_url` l'adresse du dépôt ;
   `source_revision` la branche par défaut, toujours : la garde place la
   session sur la passation ; `outcome_branch` la branche de travail ;
   `model` celui de cette session ; `effort` le sien, qui ne s'hérite
   pas (refusé, l'appel se refait sans lui) ; `title` et
   `append_system_prompt`, le `titre` et la `consigne` que la garde
   imprime ; `tags` `["passation"]`.
2. `create_trigger` : `name` « Passation — <dépôt> » ;
   `persistent_session_id` la session créée ; `run_once_at` le `départ`
   que la garde imprime ;
   `prompt` « reprends — session programmée » ; `initiation`
   `own_followup`.
3. `Ensuite :`, jamais `Pour toi :`, donne le lien de la session créée,
   son heure et comment l'arrêter.

Si un appel échoue, la session créée s'archive, et le prompt à copier
remplace la passation programmée, le récap disant pourquoi.

## Le prompt à copier

Le récap le dit, avec la raison du changement de session : « Dans une
session neuve, écrivez « reprends » ».

## La session neuve

Sur un premier message qui demande de reprendre ou de continuer le
travail, quelle qu'en soit la forme (« reprends », « continue »,
« reprends les travaux »), ou sur celui de la tâche programmée, l'agent
lance `git fetch --prune origin`, puis la garde sans argument. Refusée,
la session ne fait rien d'autre que le dire, avec sa raison, dans son
dernier message. Acceptée, elle suit les étapes que la garde imprime,
sans charger ce skill : elle se place sur la référence que la garde
nomme, lit d'abord ce qui change si sa tête locale était en retard, et
son premier commit retire la passation, poussé aussitôt, puis
`python3 .socle/socle prune-branches` supprime la branche de la session
d'avant, que la sienne contient désormais, si elle en a une autre ; sa
chaîne est celle de la passation plus un, réveillée par la tâche
programmée, 0 si l'humain a demandé. Sans passation, elle fait ce que
fait une session neuve, et le dit dans son premier message.

## La pull request ouverte

Une session dont la garde accepte la passation, programmée ou demandée
par l'humain, continue la pull request ouverte de sa branche sans la
demander : elle devient la sienne. Elle la fusionne si la politique le
permet à l'agent, aux conditions de `socle-batch` ; sinon l'humain la
fusionne.

Portée par la branche d'une autre session, où la session neuve ne pousse
pas (une session cloud ne pousse que sur la sienne), la pull request
devient la sienne de même, sans qu'elle y pousse. Les étapes de la
garde disent comment : si la politique permet à l'agent de fusionner, la
session ouvre sa propre pull request, qui porte les commits de l'autre, et la
fusionne ; GitHub tient alors l'autre pour fusionnée. Sinon, l'humain
fusionne d'abord l'autre.

## Voir et arrêter

Le dernier message de la session créée dit ce qu'elle a fait, pourquoi la chaîne s'arrête
ou ce que la garde a refusé, et ce qui revient à l'humain.

L'humain l'arrête en écrivant « arrête » dans la session qui l'a
programmée, tant qu'elle tourne ; ensuite, en disant « manuel » dans une
session du projet, ou en supprimant sa tâche de la liste des tâches
programmées de son compte et en archivant la session. Une session qu'il
ouvre pendant qu'une passation attend la lui dit au premier tour (skill
`socle-resume`), et ne l'annule qu'à sa demande.

## L'ancienne session réveillée

Un tour en échec ou un conteneur redémarré dans la session créée peut
rendre un tour à celle qui l'a programmée. Elle le dit en une ligne et
ne fait rien d'autre.

Les réveils de `socle-resume` restent, dans les deux modes, tant qu'il
reste du travail à reprendre.
