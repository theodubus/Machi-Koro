---
name: socle-update
description: Mettre à jour le socle du projet depuis son dépôt public, de l'installeur jusqu'à la pull request. À utiliser quand l'humain demande de mettre à jour le socle (« mets à jour le socle »), ou qu'un message fait lire ce skill dans un clone du socle.
---

# Mettre à jour le socle

L'installeur dit ce que la mise à jour change : sur sa ligne « mise à
jour : moteur … », la dernière note de version de la copie d'avant et
celle de la nouvelle ; puis les notes que la copie du projet n'avait
pas, en entier celles qui demandent un geste, par leur titre les autres,
dont le texte reste dans le fichier qu'il nomme. Ce skill dit la marche
à suivre, la même pour tout projet ; il ne redit aucune note. Ce que
l'humain ajoute à sa demande ne vaut que pour cette mise à jour : rien
ne s'en écrit dans les consignes du projet.

## Les étapes

1. Partir d'un arbre propre. La pull request ouverte que cette session
   a ouverte, ou que sa passation a faite sienne, porte la mise à jour
   (une seule ouverte à la fois). Celle d'une autre session, sur la
   branche de laquelle un agent cloud ne peut pas pousser : poser
   d'emblée la question à l'humain, la fusionner d'abord, ou ouvrir une
   pull request pour la seule mise à jour, sur une branche neuve depuis
   la branche par défaut. Sans pull request ouverte, une branche de
   travail neuve depuis la branche par défaut. Un clone superficiel
   (`git rev-parse --is-shallow-repository` répond `true`) se complète
   d'abord : `git fetch --unshallow`.
2. Cloner le dépôt public du socle hors du projet, sans l'ajouter à la
   session : `git clone --depth 1 https://github.com/theodubus/socle
   /tmp/socle`. Un `/tmp/socle` d'une session d'avant se supprime
   d'abord ; celui que cette session a cloné pour lire ce skill sert tel
   quel.
3. À la racine du projet, lancer l'installeur, sa cible écrite en
   toutes lettres : `PYTHONPATH=/tmp/socle python3 -m socle install
   --target .`, sans redonner `--owner` ni l'adaptateur : ceux du projet
   sont en place, et gardés. Seul un projet à plusieurs adaptateurs, un
   par langage, les nomme tous par `--adapter`, le principal d'abord,
   comme à l'installation. Puis, en session cloud, nommer la session
   hors lot, une autre pouvant mener le lot en cours :
   `python3 .socle/socle session-title running "mise à jour du socle"
   --batch none`, posé par `set_session_title`.
4. Lire les notes imprimées en entier, et faire ce que chacune demande.
   Puis vérifier ce qu'une mise à jour garde : rien de changé dans la
   politique, l'adaptateur ni les garde-fous du projet, hors de ce
   qu'une note demande ; `python3 .socle/socle state` sans ligne
   « !! coupé » nouvelle : celle qu'il imprimait déjà avant la mise à
   jour n'est pas une faute. Le texte des autres notes se lit par l'outil
   de lecture ou `sed`, jamais par un script en ligne, que le hook
   refuse. Ce que l'installeur dit d'autre, un budget dépassé par
   exemple, se traite comme il le dit.
5. Suivre les étapes « Et maintenant » de l'installeur, dans leur
   ordre, et le cas du projet : en session cloud, la demande qui cite
   chaque fichier protégé changé (`python3 .socle/socle new request
   "<décision>" --protected`), écrite par l'outil d'édition, au chemin
   que la commande imprime, et la clé de chaque garde-fou qu'il faut
   assouplir, poussée seule, puis ces fichiers commités et poussés, pour
   que l'humain les lise dans la pull request avant de répondre. Ce
   qu'une note a fait faire se commite avec ces fichiers, jamais avec la
   demande : l'ancien moteur, encore en place, le refuserait en CI.
6. Ouvrir la pull request s'il n'y en a pas, et donner à l'humain le
   lien de la demande.
7. Sa réponse consignée et poussée : `python3 .socle/socle ci` passe ;
   avant elle, il échoue sur `protege.fichiers`, par construction. La
   fusion suit la règle du projet (skill `socle-batch`).
8. Finir, dans le message qui clôt la mise à jour, par le lien des
   défauts du socle notés en route (plus bas), sous « Pour toi ». Rien à
   noter : ni lien, ni compte rendu.

## Un défaut du socle

Ce que le socle a mal fait pendant la mise à jour, un refus infondé du
hook ou une étape fausse de ce skill compris, se note dès qu'il est vu, le
moteur neuf en place : `python3 .socle/socle new defect "<ce qui ne va
pas>"` pose son entrée, que l'outil d'édition remplit au chemin imprimé.
Elle se commite avec les fichiers protégés, jamais avec la demande. Son
texte deviendra public : un petit exemple à la place du code du projet.
`python3 .socle/socle defects` rend ensuite le lien, un seul pour tous,
et dit quoi faire de la réponse de l'humain.
