<!-- socle: couche=backlog zone=publique -->
# B-0007 — Mettre le harnais de parties automatiques dans le dépôt

> statut : ouvert · origine : J-2026-12-29-G · lu : backlog@4d52b563

Le filet de sécurité du projet vit **hors du dépôt**. C'est une batterie de
parties entièrement pilotées par l'IA, sous AddressSanitizer et
UndefinedBehaviorSanitizer, doublée d'une sonde qui envoie de vrais événements
souris à la vue pour exercer le parcours humain — cliquer une carte, lire la
bulle, cliquer « Construire » — et d'un harnais de captures qui photographie le
plateau. `AGENTS.md` décrit comment les refabriquer ; il le décrit parce qu'il
faut les refabriquer. Ils l'ont déjà été deux fois, et ils ont disparu une
troisième quand le conteneur d'une session a été remplacé.

Ce qu'ils couvrent, rien d'autre ne le couvre. Les trois tests du dépôt tiennent
la géométrie de la table et la table des noms lisibles ; `verifier_cartes`
compare les **données** des cartes à leur table de référence, jamais la
**logique** de leurs effets. Or c'est là que l'audit d'août 2026 a trouvé
dix-sept écarts au livret, tous relevés à l'œil, en relisant chaque carte contre
son texte.

## Ce qui rend le chantier moins simple qu'il n'en a l'air

- **Les temporisations.** Le harnais neutralise quatre temporisations de
  `Partie` — deux `QTimer::singleShot` et les constantes qui cadencent le rejeu
  du tour — et `AGENTS.md` dit de ne jamais le faire dans le dépôt, seulement
  sur une copie de travail. Les mettre au propre veut donc dire les rendre
  réglables : une variable d'environnement, un paramètre, peu importe, mais
  cela touche `Partie`. C'est le cœur du chantier, pas un déplacement de
  fichiers.
- **Les parties ne sont pas reproductibles**, même à graine fixée : le harnais
  ferme les fenêtres modales sur une minuterie, et l'instant où il les
  intercepte change l'issue. Ce sera donc un détecteur de crash, d'erreur de
  sanitizer et de fuite, pas un test de non-régression au sens strict. C'est
  déjà ce qu'il vaut aujourd'hui.
- **La durée.** Une batterie de dix-huit parties sous sanitizers prend
  plusieurs minutes, et la CI doit d'abord installer Qt6. Un workflow à part,
  hebdomadaire ou sur demande, plutôt qu'une étape de chaque commit. L'ordre de
  grandeur n'est pas mesuré.

## Son rang

Après **B-0001@69a6f0a3** : tout le backlog est écrit sans savoir ce qu'une
partie jouée à la main révélera. Et sans doute après **B-0003@b0baee4a**, les
tests sur le modèle, qui visent le même angle mort — la logique des effets — par
un chemin plus direct et plus rapide à écrire. Les deux se complètent : B-0003
éprouve un effet isolé, celui-ci éprouve une partie entière.

## Satisfait quand

- [ ] la batterie se lance par une commande du dépôt, sans modifier aucun
      fichier au préalable
- [ ] la sonde du parcours humain et le harnais de captures aussi
- [ ] les temporisations du tour se règlent sans toucher au code de `Partie`
- [ ] un workflow lance la batterie, et son échec se voit sans qu'on le cherche
- [ ] `AGENTS.md` décrit comment la lancer, non comment la refabriquer
