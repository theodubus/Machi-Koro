# Le socle : fonctionnement

Comment le socle tient un projet dans la durée, et jusqu'où s'y fier : pour
chaque protection, ce qu'elle arrête et ce qu'elle laisse passer. L'usage est
dans [le guide](HELP.md), le détail des règles dans
[la référence](REFERENCE.md).

« Vous » désigne l'humain du projet.

## Le principe

Un agent de code travaille vite, repart de zéro à chaque session, et se
trompe avec assurance. Lui demander d'être plus soigneux ne suffit pas : la
consigne se perd avec la conversation. Le socle repose sur trois règles.

1. **Ce qui compte est dans le dépôt.** Décisions, faits, consignes et
   travail à faire sont des fichiers versionnés avec le code, que chaque
   session relit.
2. **Ce qui peut se vérifier l'est par un programme.** Le moteur du socle est
   un script Python, sans intelligence artificielle : à la même faute, il
   rend toujours le même refus.
3. **Ce qui ne se vérifie pas vous revient**, sous une forme qui se tranche
   en quelques minutes.

L'agent écrit donc tout, le code, les tests, la documentation et la
mémoire ; le moteur contrôle ; vous décidez.

## La vie d'une session

```mermaid
%%{init: {"sequence": {"mirrorActors": false}}}%%
sequenceDiagram
    actor H as Vous
    participant A as L'agent
    participant S as Le socle
    participant G as GitHub
    S-->>A: l'état du projet, le chantier, vos consignes
    H->>A: « ajoute l'export en PDF »
    Note over A: écrit le code, les tests,<br/>la doc et la mémoire
    A->>S: lance une commande
    S-->>A: refusée si elle est irréversible
    A->>S: finit son tour
    S-->>A: refusé : « aucun test ne nomme exporter() »
    Note over A: écrit le test
    A->>S: commite, puis pousse
    S-->>A: contrôles et tests : verts
    A->>G: ouvre la pull request
    G-->>A: la CI rejoue tout : verte
    A->>H: le récap, qui finit par « Pour toi » et « Ensuite »
```

**Au départ**, l'agent ne reçoit pas toute la mémoire, mais l'essentiel :
l'état du projet, calculé à l'instant depuis git, GitHub et la mémoire (le
commit, la CI, ce qui est prêt, ce qui vous attend), le chantier en cours,
vos consignes, les titres des faits et les dernières décisions. Le tout tient
en moins de dix mille caractères ; le reste se lit à la demande, par son
identifiant.

**Pendant le tour**, un hook examine chaque commande et chaque écriture avant
qu'elle n'agisse. **À la fin du tour**, les contrôles se relancent : tant
qu'ils échouent, l'agent est renvoyé au travail ; à la troisième tentative, ou
si rien n'a changé depuis la précédente, le tour se termine et vous recevez le
rapport ; le commit et la CI, eux, refusent toujours ce travail. **Au commit
et au push**, les hooks git jugent ce qui part. **Sur GitHub**, la CI rejoue
tout.

**Le récap** clôt chaque intervention. « Pour toi : » dit ce qui vous
revient, et « rien » quand il n'y a rien ; « Ensuite : », ce que l'agent
fera et ce qu'il attend.

## D'une session à la suivante

Une conversation qui s'allonge coûte de plus en plus cher, et finit par être
résumée. Le socle préfère des sessions courtes, qui se passent la main.

```mermaid
flowchart LR
    A["<b>Session 1</b><br/>mène un lot ou deux,<br/>range la mémoire"] -->|"écrit sa passation,<br/>la pousse"| P[("le dépôt")]
    P --> G{"la garde :<br/>quelqu'un d'autre<br/>a-t-il travaillé<br/>depuis ?"}
    G -->|non| B["<b>Session 2</b><br/>reprend au lot suivant"]
    G -->|oui| C["s'arrête,<br/>et dit pourquoi"]
```

**La passation** est un petit fichier de la mémoire : la branche, le lot qui
suit, ce qui attend. La session neuve la trouve, et sa garde vérifie qu'on ne
travaille pas deux fois : elle refuse si quelqu'un a poussé sur la branche,
si une autre session a écrit la mémoire, ou si la passation est déjà reprise.

**Deux modes.** En session cloud de Claude Code, l'agent crée lui-même la
session suivante et programme son départ, à l'heure où vos limites d'usage le
permettent ; au bout de deux lots sans message de votre part, ou quand plus
rien n'avance sans vous, la chaîne s'arrête. Dans l'autre mode, vous ouvrez
une session neuve quand vous voulez, sur le compte que vous voulez, et y
écrivez « reprends ».

**Une limite d'usage** coupe une session en plein travail. En session cloud,
l'agent a programmé son propre réveil, cinq minutes après la levée : il
vérifie qu'il a bien été coupé, puis reprend où il en était.

*Ce que cela laisse passer.* L'enchaînement, les réveils et le nom des
sessions n'existent qu'en session cloud de Claude Code. La garde ne voit que
ce qui est poussé : deux sessions ouvertes au même moment, dont aucune n'a
encore rien poussé, ne se voient pas.

## Pourquoi se fier à la mémoire

Une mémoire écrite par un agent a deux défauts possibles : elle est fausse,
ou elle est périmée. Chaque couche a une règle contre l'un et l'autre.

| Couche | Ce qu'elle garde | Sa règle |
| --- | --- | --- |
| Faits | ce qui est établi | un statut (mesuré, supposé, réfuté, validé) et une preuve ; ne change qu'avec une preuve nouvelle |
| Consignes | vos règles de travail | votre texte exact ; seule votre parole les lève |
| Décisions | un choix et ses raisons, un fichier chacun | ne se réécrivent pas ; une autre les remplace |
| Demandes | ce qui vous a été demandé, et votre réponse | gelées une fois répondues |
| Journal | ce qui s'est passé, daté | en ajout seul |
| Backlog | le travail : besoins, tâches, lots, jalons | se clôt sur des cases cochées et une référence |
| Chantier actif | où en est le travail | réécrit, et court |

| Ce qui la garantit | Ce que cela laisse passer |
| --- | --- |
| **Les références sont vraies.** Tout fichier, commit, lien ou identifiant cité existe : le hook refuse l'invention à l'écriture, la CI ensuite. | L'existence se vérifie, pas le sens : une preuve réelle qui ne montre pas ce que le fait affirme passe. |
| **Un fait dit d'où il vient.** « Mesuré » exige une preuve, « réfuté » se barre et reste, « validé » cite votre réponse ; ce qui n'est pas vérifié s'écrit « supposé ». | Un agent qui note « mesuré » à la légère, avec une référence qui existe. |
| **L'agent a relu avant de décider.** Une décision nouvelle cite ce qu'elle a lu avec une empreinte, calculée sur le texte : périmée ou inventée, elle est refusée. | L'empreinte prouve que le bon texte a été affiché, pas qu'il a été compris. |
| **Rien ne s'efface en silence.** Journal et décisions sont en ajout seul, un fait ne disparaît pas, et git garde le reste. | Une entrée fausse reste, et c'est une autre, plus récente, qui la corrige. |
| **Votre parole est gardée mot pour mot**, jamais résumée. Une réponse ne vaut que pour une demande déjà poussée, que vous avez donc pu lire. | L'agent la recopie lui-même : le moteur ne la compare pas à la conversation. Elle se relit dans la pull request. |
| **La mémoire suit le code.** Un tour qui change du code sans toucher à la mémoire est renvoyé au travail. | Le contrôle voit qu'elle a changé, pas qu'elle dit tout : une consigne donnée en passant et jamais écrite est perdue. |
| **La documentation suit aussi**, pour chaque document que le projet a lié au code qu'il décrit : changer ce code sans le document est refusé. | Un document qu'on n'a pas lié ; une dispense motivée dans le commit, que la CI affiche. Et le contrôle voit que le document a changé, pas qu'il dit vrai. |
| **Elle reste lisible.** Chaque fichier a un plafond de taille (le journal, plein, continue dans un autre), et ce que le démarrage coupe est annoncé. | Ce qui est coupé n'est lu que si l'agent va le chercher. |

En cas de désaccord, l'ordre est fixé : le code et les tests d'abord, puis
les faits, puis le journal.

## Pourquoi se fier aux tests

Quand un même agent écrit le code et les tests, un test vert ne prouve pas
grand-chose : il est plus facile de changer le test que de corriger le code.
Le socle surveille donc les tests eux-mêmes.

| La faute | Ce qui l'arrête | Ce qui passe quand même |
| --- | --- | --- |
| Un test qui n'affirme rien : sans assertion, `assert True`, ou désactivé sans raison | Il est refusé, à la fin du tour, au commit et en CI. | Une vraie assertion, mais trop faible : seul le balayage de mutation la voit. |
| Un résultat attendu changé pour que le test passe, ou un test supprimé | Refusé tant que vous n'avez pas validé une demande qui nomme le test. | Une valeur changée hors d'une assertion, dans une constante ou une fonction d'aide, est signalée par le contrôle, jusque dans la CI, sans être refusée. |
| Du code ajouté sans test | Une fonction publique qu'aucun test ne nomme est refusée. | La nommer n'est pas l'éprouver. L'agent peut aussi la dispenser, avec une raison que la CI affiche. |
| Un correctif qui ne corrige rien | Le test du correctif se rejoue sur le code d'avant : il doit y échouer. | Seul un commit annoncé comme correctif (« fix: » au titre, ou `Corrige:` au bas du message) est jugé. |
| Des tests verts sur un code qu'ils ne vérifient pas | Le balayage de mutation, chaque semaine. | Ce qui se passe entre deux balayages. |

**Le balayage de mutation** abîme le code exprès, une ligne à la fois (un `+`
devient un `-`, une condition s'inverse), et relance les tests. Une
modification qu'aucun test ne remarque est un « survivant » : une ligne dont
rien ne vérifie le comportement. Chaque module a son plafond de survivants,
qui ne remonte pas sans votre accord ; dépassé, il ouvre une issue. Il existe
pour tous les langages maintenus, sauf un projet Python sans pytest.

La suite de tests, elle, se lance à trois moments : à la fin de chaque tour
qui a changé du code, avant chaque push qui change autre chose que la mémoire,
et en CI.

## Pourquoi se fier aux garde-fous

Un garde-fou est tout ce qui retient l'agent : les contrôles, les hooks qui
les lancent, la CI. Celui qu'on peut oublier, contourner ou relâcher ne garde
rien ; trois étages se couvrent donc l'un l'autre.

```mermaid
flowchart LR
    A(["L'agent<br/>travaille"]) --> E1
    E1["<b>1. Pendant le tour</b><br/>hooks de l'agent<br/><br/>avant l'action,<br/>puis à la fin du tour"] --> E2
    E2["<b>2. Au commit, au push</b><br/>hooks git<br/><br/>ce qui part"] --> E3
    E3["<b>3. Sur GitHub</b><br/>la CI<br/><br/>tout, contre la branche<br/>par défaut"] --> F(["Fusion"])
```

| Étage | Ce qu'il arrête | Ce qu'il laisse passer |
| --- | --- | --- |
| **Les hooks de l'agent** | Avant qu'elle n'agisse, une action irréversible : push forcé ou sur la branche par défaut, publication, suppression du projet, fichier protégé. | Ils n'existent que pour Claude Code. Ils arrêtent les erreurs d'un agent coopératif, pas un agent qui chercherait une forme détournée. |
| **Les hooks git** | Un commit dont les contrôles échouent, un push dont les contrôles ou les tests échouent, quel que soit l'agent. | `git commit --no-verify` les saute. Le hook le refuse à l'agent ; rien ne vous l'interdit. |
| **La CI** | Avant la fusion, tout contrôle que les deux autres auraient manqué : elle les rejoue. | Une action déjà partie. Contre un push forcé sur la branche par défaut, seul GitHub reste : « Block force pushes ». Et la CI ne bloque la fusion que si GitHub l'exige : deux réglages à faire à l'installation, que l'état réclame s'ils manquent, et que GitHub n'offre pas à un dépôt privé d'un compte gratuit. |

**Un commit de Claude Code porte la trace de ses hooks.** Si une session a
travaillé sans eux, la CI le voit et refuse.

**Le cliquet.** Un seuil (une taille permise, un nombre de survivants, un
rythme) se durcit librement et ne se relâche qu'avec votre accord. L'agent ne
peut donc pas faire passer un contrôle en relâchant son seuil.

**Les fichiers protégés.** La politique, les hooks, la CI du socle, son
moteur, ses skills et l'adaptateur (le fichier qui dit comment compiler et
tester le langage du projet) ne changent qu'avec une validation qui porte sur
leur contenu exact : un caractère de plus après votre accord, et il ne vaut
plus.

**L'auto-test.** Un contrôle qu'on n'a jamais vu échouer ne prouve rien. À
chaque changement du moteur, le socle installe un projet d'essai, y commet
plus de 250 fautes connues, une par une, par les mêmes hooks et la même CI
que les vôtres, et vérifie que chacune est arrêtée par le contrôle prévu.
Plus de 150 cas sains doivent, eux, passer.

*Ce que cela laisse passer.* L'auto-test prouve que les fautes connues sont
arrêtées, pas toutes les fautes. Le cliquet ne tient que les seuils écrits. La
trace des hooks est une ligne du message de commit : elle repère une session
sans hooks, pas une ligne écrite exprès. Et un humain qui administre le dépôt
peut lever chacune de ces protections.

## Comment le travail avance

**Un besoin** dit le problème et ce qui le satisfait ; **une tâche**, un
livrable et ce qui le rend fait ; **un lot**, les tâches qui touchent les
mêmes fichiers, menées et relues ensemble ; **un jalon**, les besoins d'un
même but. L'ordre se calcule : la feuille de route n'est écrite par personne,
elle se déduit du backlog à chaque lecture.

**Un lot** est annoncé, mené, relu, puis livré sur une pull request. Quand il
touche un garde-fou, un format que d'autres parties lisent, ou plus de 150
lignes de code et de tests, un autre agent le relit, sans avoir vu la
conversation : il cherche à prendre le lot en défaut contre ce que ses tâches
promettaient. Les défauts bloquants se corrigent avant la livraison.

**La revue de cap**, tous les cinq lots, pose l'autre question : l'effort
va-t-il vers le but du projet ? Un relecteur neuf rend au plus trois
suggestions, chacune avec sa preuve ; vous retenez ou écartez.

**Les skills** sont les procédures rares, que l'agent ne charge que lorsqu'il
en a besoin. Le socle a les siens ; une procédure propre au projet, refaite
une deuxième fois, en devient un.

*Ce que cela laisse passer.* Un relecteur est un agent, qui manque des
défauts lui aussi. Et qu'une relecture ait eu lieu ne se contrôle pas :
l'agent en répond, son récap le dit, et l'entrée du lot en garde la trace.

## Ce qui vous revient

La politique, un fichier que vous seul modifiez, dit ce que l'agent a le droit
de faire seul et ce qui vous revient. L'agent
décide seul de ce qui se défait sans peine et peut se mesurer. Il vous demande
ce qui est coûteux à défaire, irréversible, ou qui affaiblirait un garde-fou.

**Une demande** se lit sans rien se rappeler du projet : le contexte, les
options, le risque de chacune, une recommandation, ce qui est vérifié et ce
qui est supposé. Un contrôle refuse celle qui cite un numéro d'entrée sans
dire ce que c'est, et une demande longue est d'abord relue par un agent qui
n'a que son texte. Sans réponse, rien de ce qu'elle demande ne se fait :
l'agent mène ce qui n'en dépend pas, puis s'arrête et vous le dit.

*Ce que cela laisse passer.* Une demande bien formée peut poser la mauvaise
question, ou une recommandation se tromper. C'est votre jugement qui l'arrête,
et rien d'autre.

## Le code d'un projet privé

**Les noms à ne pas publier** (un client, un nom de code) tiennent dans une
liste : un fichier qui en contient un, sous une variante courante comprise,
est refusé. La mémoire, elle, peut les citer.

**La copie publique** fait tourner les tests d'un projet privé dans un dépôt
public, où les minutes de CI ne se comptent pas. N'y part que ce que vous
avez nommé, sans historique ni mémoire, et tout ce qui part est relu à la
recherche d'un secret ou d'un nom de la liste.

*Ce que cela laisse passer.* Un nom que la liste ne connaît pas, un secret
d'une forme inconnue, le contenu d'une image. Ce qui a été publié ne se
reprend pas.

## Ce qu'aucun contrôle ne dit

Que le besoin est le bon ; que l'interface est agréable ; que l'architecture
tiendra. Le socle garantit que ce qui est affirmé peut se vérifier et que ce
qui a été décidé n'est pas perdu. Le reste demande de lire, d'essayer et de
trancher.
