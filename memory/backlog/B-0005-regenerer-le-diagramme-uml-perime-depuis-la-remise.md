<!-- socle: couche=backlog zone=publique -->
# B-0005 — Régénérer le diagramme UML, périmé depuis la remise initiale

> statut : ouvert · origine : J-2026-12-29-B · lu : backlog@e3b0c442

`uml-qt.puml` date de la remise initiale du projet et ne décrit plus le code.
Il était déjà faux avant la refonte graphique : il montre encore
`declencher_effet(possesseur, bonus)`, remplacé depuis par un contexte de
déclenchement, et un type de bâtiment porté par une chaîne, remplacé par une
énumération. Il ignore `vue/`, qui n'existait pas sous cette forme.

Le README le signale, ce qui évite qu'il trompe, mais un diagramme faux vaut
moins que pas de diagramme. Deux issues : le régénérer, ou le retirer et dire
pourquoi.

## Satisfait quand

- [ ] le diagramme décrit les classes telles qu'elles sont, ou il n'est plus
      dans le dépôt
- [ ] le README dit ce qui vaut
