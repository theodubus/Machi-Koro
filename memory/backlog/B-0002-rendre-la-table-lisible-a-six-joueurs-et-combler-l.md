<!-- socle: couche=backlog zone=publique -->
# B-0002 — Rendre la table lisible à six joueurs, et combler les flancs vides

> statut : ouvert · origine : J-2026-12-29-B · lu : backlog@e3b0c442

Quatre défauts de confort relevés sur les captures de la dernière passe
d'interface. Aucun n'empêche de jouer ; ils sont regroupés parce qu'ils
touchent les mêmes fichiers — `vue/ScenePlateau.cpp` et `vue/Decor.cpp`.

- **Deux croissants de feutre vides** sur les flancs de la table, entre la
  boutique et les panneaux des dés et de la pioche. La boutique plafonne ses
  cartes à 92 unités et n'occupe plus toute sa bande.
- **À six joueurs, les plaques du fond se chevauchent** d'une douzaine de
  pixels, et leurs vignettes de monument se serrent comme une pile.
- **Les avatars ne distinguent que quatre silhouettes** alors que l'édition
  Custom accepte six joueurs : au-delà, elles se répètent et seule la couleur
  les sépare.
- **Le journal du tour est en avance d'un tour sur le rejeu** : il est écrit
  pendant la résolution, qui précède l'animation. Le mettre au pas demanderait
  de tamponner les messages des 47 cartes.

Ce que B-0001 révélera passe devant : une partie jouée peut montrer que ces
quatre points ne gênent pas, ou en désigner d'autres plus pressants.

## Satisfait quand

- [ ] à six joueurs, aucune plaque n'en recouvre une autre, et chaque vignette
      de monument se distingue
- [ ] six avatars se distinguent sans compter sur la couleur seule
- [ ] le journal du tour nomme l'effet que le rejeu est en train de montrer
- [ ] les flancs de la table portent quelque chose, ou la table ne s'étend plus
      jusque-là
