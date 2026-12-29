---
name: socle-batch
description: Mener un lot de tâches du backlog, de son annonce à sa livraison. À utiliser quand l'agent forme ou annonce un lot, à chacune de ses étapes, et à sa reprise.
---

# Mener un lot

Un lot réunit ce qui se relit ensemble : les tâches prêtes qui touchent
les mêmes fichiers, garde-fous ou tests.

## Former et annoncer

1. Le prochain lot est dans l'état (`prochain lot`). Sinon, le former une
   fois, par thème, sur tout le backlog ouvert, sans le demander : les tâches prêtes auxquelles
   sa règle s'applique, du prochain jalon et de priorité haute d'abord ; un
   besoin à découper reçoit d'abord ses tâches ; une tâche qui change un
   comportement nomme le test qui affirme le contraire, sa demande posée
   aussitôt, avant le lot ; le reste va au prochain lot pas en cours dont la
   règle s'applique, et le récap dit chaque placement. Il se garde au
   backlog (`python3 .socle/socle new batch "Lot …"`), son `après :` ses
   tâches, et un lot ouvert seulement s'il doit être clos avant lui ; son
   corps dit ce qui les réunit. Un ensemble
   qu'une session ne mène pas se forme en jalon, ses lots dessous.
2. Lire chaque tâche (`socle show <ID>`) et estimer le
   coût du lot : s'il ne tient pas dans ce qui reste de la fenêtre, le
   découper, commencer par un lot plus petit ou attendre la remise à zéro.
   Annoncer le lot à l'humain (les tâches, leur taille, le jalon servi, le
   coût estimé), et le passer `en cours` : `python3 .socle/socle start
   <ID> --usage <cinq heures>,<semaine>`, l'utilisation de chaque fenêtre
   en %, chacune suivie de `@<remise à zéro>` quand elle est
   connue, comme à la clôture, ou `unknown`.
3. En session cloud, armer les réveils (skill `socle-resume`).
4. Partir d'une branche propre, poussée.

## Qui implémente

L'agent qui orchestre implémente, une tâche après l'autre, un commit
chacune. **Un sous-agent implémente quand il paie** : des tâches
indépendantes qui avancent en parallèle, ou une tâche dont la lecture
saturerait la conversation qui orchestre (plus de 400 lignes changées,
ou des fichiers longs à lire). Et celle qui regarde beaucoup d'images,
chacune relue à chaque appel.

Sous Claude Code : `Agent`, copie isolée
(`isolation: "worktree"`), en arrière-plan ; deux à la fois au plus.

```text
Tu implémentes une tâche dans ta copie isolée ; les instructions
du projet s'appliquent. Commence par : git merge --ff-only <branche de travail>
Tâche : python3 .socle/socle show <ID>, puis <le choix fait, où regarder, les pièges>.
À livrer, en un commit : d'abord le modèle de menace d'un
garde-fou ou la spécification d'une conception pas tranchée ; le code et ses
tests ; la documentation touchée ; une entrée de journal ; la tâche cochée
et close (python3 .socle/socle close <ID>) ; python3 .socle/socle verify --fast.
Interdits : pousser, toucher un réveil, écrire un fichier protégé, changer
une valeur attendue ou supprimer un test (le signaler), corriger un défaut
voisin (un besoin au backlog).
Économie : lire ce qui sert, pas les fichiers entiers ; pas de suite complète relancée sans raison.
Fichiers temporaires : dans le dossier temporaire commun, nommés de l'identifiant de ta tâche.
Compte rendu : ton modèle, le commit, ce que les tests prouvent, les choix, ce qui reste.
```

## La revue, avant tout push

Skill `socle-review`, sur le lot commité, et son tri des constats. Un
bloquant retourne à qui a implémenté, s'il répond. Un sous-agent
arrêté (une vérification en arrière-plan dont il n'a pas repris le fil)
se reprend depuis sa copie isolée, par l'agent qui orchestre ; de même,
sans le lui demander, celui qu'arrête une interruption de l'humain, sauf
s'il dit d'arrêter.

## Intégrer, pousser, livrer

1. Sur la branche de travail : `git merge --ff-only` de celle du
   sous-agent, sinon `git merge --squash` et un commit de son message.
2. Retirer la copie isolée et sa branche ;
   `python3 .socle/socle verify --fast`.
3. Pousser ; ouvrir la pull request s'il n'y en a pas, une seule ouverte.
   Attendre la CI du commit poussé (`gh run list --commit <sha>`).
   Une pull request en conflit avec sa base n'en a aucune. L'attente
   part en arrière-plan, la main rendue. Une attente annoncée a son
   réveil en session cloud (`send_later`) ; ailleurs, `Ensuite :` le dit,
   et l'humain relance l'agent.
4. Qui fusionne : par défaut l'humain, et le lot suivant s'ajoute à la
   même pull request ; l'agent, la sienne, si la politique le permet : CI
   verte sur sa tête, qu'il donne, revue faite, sans demande
   en attente sur son contenu ; par `gh api`, seul dans l'appel, sinon
   l'outil GitHub (le guide, « La fusion par l'agent »). Il attend de même
   les workflows que la fusion lance sur la branche par défaut ; le
   récap dit s'ils ont réussi. Le tour qui finit en attendant la fusion
   par l'humain, le lot clos, retire ses réveils (skill `socle-resume`).
5. Le chantier actif et le journal s'écrivent avant la fusion, dans le
   dernier commit de la pull request, avec la clôture du lot : ses tâches
   closes puis lui, chacun par `python3 .socle/socle close <ID>`, lui avec
   `--usage`, chaque fenêtre avec sa remise à zéro comme au départ, dont la
   sortie donne le coût du lot, noté au journal, puis
   `python3 .socle/socle archive` range les consignes levées ; donner le lien de
   `socle defects` ; la réserve
   se trie quand l'état le dit ; une tâche que sa revue ouvre rejoint le
   prochain lot dont la règle s'applique, sinon un lot neuf dans le jalon
   de son besoin ; le récap de la clôture colle, dans son bloc de code,
   la sortie entière de `python3 .socle/socle roadmap --format markdown`,
   lancée au moment de la donner, sans en résumer ni en récrire une ligne.
   Après la fusion,
   `python3 .socle/socle prune-branches` supprime les branches de l'agent
   contenues ; la branche locale repart de la branche par défaut et ne se
   pousse qu'avec le premier commit du lot suivant.

## La consommation

- **La session est l'unité de budget.** À la fin d'un lot, elle enchaîne
  le suivant si son coût estimé tient dans ce qui reste de la fenêtre de
  cinq heures et de la semaine, la marge du rangement comprise, et si
  changer de session ne paie pas encore : (C − B) × N reste sous
  5 millions de jetons, deux lots au plus sans message de l'humain ;
  sinon, elle change de session. De même au début d'un tour qui reprend
  un lot ouvert sur un message de l'humain, C diminué de ce qu'une
  session neuve relirait pour le finir. C, le contexte : sous Claude
  Code, la somme des jetons d'entrée, lus et écrits en cache, du dernier
  appel du modèle dans la transcription de la session, hors des
  sous-agents. B, le contexte où la session a commencé son premier lot,
  lu de même. N, le nombre d'appels du modèle que le lot
  suivant demandera à la conversation, estimé sur les clôtures passées,
  sinon 40 par tâche de l'agent, 10 par sous-agent, 40 pour la revue et
  la livraison.
- Les coûts se mesurent : l'utilisation de chaque fenêtre, avant chaque
  lancement et à chaque compte rendu. La clôture note au journal le coût de chaque
  sous-agent, du relecteur, de chaque demande et du rangement, et les
  appels de la conversation : celui d'un lot s'estime sur ces mesures.
- Un sous-agent se lance si ce qui reste de chaque fenêtre couvre son coût mesuré et celui
  du rangement ; sans mesure, aucun au-delà de 85 % de la semaine ou de
  60 % de la fenêtre de cinq heures. Le rangement commence au plus tard à
  dix points d'une limite : finir le pas en cours, puis changer de session.
- L'agent ne compacte pas lui-même : si l'humain garde la session
  quand changer paie, il écrit la mémoire (chantier actif, journal), puis
  lui demande `/compact`.
- Une limite proche change l'ordre des tâches, jamais la profondeur du
  travail (une tâche qui demande plus de réflexion se commence quand même)
  ni le modèle : celui que demande la qualité du travail, jamais un moindre
  pour tenir une limite : une limite retarde un lot, elle ne l'allège pas.
  Entre ceux qui le font aussi bien, celui qui consomme le moins de la
  limite par jeton ; l'humain choisit celui de la session, sur le conseil de
  l'agent. Celui que fixent les instructions du projet prime. Un sous-agent
  reçoit le sien explicitement à son lancement (`model`), jamais Fable sauf
  si l'humain le veut, la dernière version de sa famille (un alias qui en
  désigne une plus ancienne : sans `model`, il hérite de la session ; sinon,
  le dire à l'humain), nommé au récap.

## Changer de session

Quand le lot suivant ne tient pas, près d'une limite, avant une attente
de plus d'une heure ou celle de la réponse de l'humain. Ranger d'abord :

1. le chantier actif dit le lot et ce qui attend, le journal la passation ;
2. les copies isolées, leurs branches et, en session cloud, les réveils
   retirés ;
3. tout est commité ; un commit non relu part en correctif
   (`git format-patch`) dans un dossier de passation, retiré à son
   intégration.

Puis le skill `socle-handoff` : la passation écrite, commitée et poussée,
avant toute fusion. Plus rien ne se pousse ensuite. Selon le mode, il
programme la session suivante, ou dit de demander la reprise.
