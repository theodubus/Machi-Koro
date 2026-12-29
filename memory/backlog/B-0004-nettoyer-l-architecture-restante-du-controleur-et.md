<!-- socle: couche=backlog zone=publique -->
# B-0004 — Nettoyer l'architecture restante du contrôleur et des cartes bleues

> statut : ouvert · origine : J-2026-12-29-B · lu : backlog@e3b0c442

Deux restes du chantier d'architecture mené en août 2026, l'un cosmétique et
l'autre structurel.

**Un nom qui ment.** Plusieurs cartes bleues nomment `joueur_actuel` une
variable locale qui désigne en fait le **possesseur** de la carte, pas le
joueur dont c'est le tour. Les deux coïncident pour une carte verte ; pour une
bleue, qui paie son possesseur au tour de n'importe qui, ils diffèrent. Le code
est juste, le nom est faux : c'est exactement la forme d'erreur qui se glisse à
la relecture suivante.

**Dix cartes citées par leur nom dans le contrôleur.** Il ne branche plus sur
le nom d'un *bâtiment*, mais il cite encore six monuments dont il ordonne
l'activation au fil du tour — `CentreCommercial`, `Gare`, `TourRadio`, `Port`,
`ParcAttraction`, `Aeroport` —, les deux monuments offerts et les deux cartes
de la main de départ. Sortir la séquence d'activation du contrôleur, pour que
chaque monument dise lui-même quand il s'active, est le chantier qui reste.

## Satisfait quand

- [ ] aucune carte ne nomme `joueur_actuel` une variable qui désigne le
      possesseur
- [ ] le contrôleur ne cite plus le nom d'un monument pour décider quand
      l'activer
- [ ] les parties de la batterie se terminent comme avant, sans incident sous
      sanitizers
