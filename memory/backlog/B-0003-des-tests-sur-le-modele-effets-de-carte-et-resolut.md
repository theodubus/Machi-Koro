<!-- socle: couche=backlog zone=publique -->
# B-0003 — Des tests sur le modèle : effets de carte et résolution d'un tour

> statut : ouvert · origine : J-2026-12-29-B · lu : backlog@e3b0c442

Le projet n'avait aucun test avant l'installation du socle. Trois existent
désormais (F-0006), mais aucun ne touche le cœur : les 47 effets de carte et
l'enchaînement d'un tour.

Or c'est là que les erreurs coûtent le plus cher, parce que rien ne les
signale : un effet qui paie le mauvais joueur, un bonus qui contamine le
suivant, un établissement fermé qui cesse de compter. L'audit d'août 2026 en a
trouvé dix-sept de cette espèce, tous à l'œil, en relisant chaque carte contre
son texte. Rien n'empêche de les réintroduire.

Les effets sont testables sans interface : `declencher_effet()` prend un
contexte et modifie des bourses. La résolution d'un tour l'est aussi, à
condition de ne pas passer par `jouer_partie()`, qui ouvre une fenêtre.

Pièges connus, écrits dans `AGENTS.md` et à relire avant d'écrire un test :
les `Batiment` sont partagés entre les joueurs, un nom de carte correspond à
exactement un pointeur dans une partie donnée, et un test qui construit ses
cartes avec `new` casse cette hypothèse et mesure autre chose que le jeu.

## Satisfait quand

- [ ] chaque couleur a au moins un effet couvert par un test qui échoue si on
      change le destinataire du paiement
- [ ] l'ordre de résolution — rouge, puis bleu et vert, puis violet — est tenu
      par un test
- [ ] le bonus du Port vaut +2 au total et jamais +1 par dé, selon un test
- [ ] un établissement fermé compte encore pour les cartes qui dénombrent,
      selon un test
