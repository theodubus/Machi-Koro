<!-- socle: couche=backlog zone=publique -->
# B-0001 — Théo joue une partie complète et dit ce qui cloche

> statut : ouvert · pour : humain · origine : J-2026-12-29-B · lu : backlog@e3b0c442

Personne n'a jamais joué à ce jeu à la main (F-0005). Toute la validation est
automatique : des parties d'IA contre IA sous AddressSanitizer et
UndefinedBehaviorSanitizer, une sonde qui envoie de vrais clics à la vue, un
outil qui vérifie les données des cartes. Aucun de ces trois ne dit si le jeu
est **agréable** : si l'enchaînement des tours se suit, si les animations sont
à la bonne vitesse, si un joueur comprend ce qu'on attend de lui, si le menu se
traverse sans hésiter.

C'est le premier besoin du projet, et l'agent ne peut pas le satisfaire à la
place de Théo. Tout le reste du backlog est écrit sans savoir ce qu'une partie
jouée révélerait : ce qu'elle révélera passe devant.

## Comment lancer le jeu

```sh
cmake -S . -B build -G Ninja
cmake --build build
cd build && ./Machi_Koro
```

Qt6 est nécessaire : sous Debian ou Ubuntu, `qt6-base-dev` et
`qt6-multimedia-dev`. **Le binaire doit être lancé depuis un sous-répertoire
direct de la racine** — les visuels sont référencés en `../assets/...`, et
lancé d'ailleurs le jeu démarre avec des cartes vides.

## Ce qui mérite un œil

Aucune de ces questions n'a de réponse mesurée aujourd'hui.

- **Le menu** : les deux écrans de réglage se traversent-ils sans hésiter ?
  Comprend-on ce qu'une édition et une extension changent ?
- **Le rythme** : un tour d'IA se suit-il, ou défile-t-il trop vite pour qu'on
  voie quelle carte s'active ? `DELAI_EFFET` et `DELAI_ETAPE`, dans
  `controleur/Partie.cpp`, cadencent le rejeu.
- **La lisibilité du plateau** : voit-on qui paie qui ? Les cartes des
  adversaires se lisent-elles ? Le journal du tour sert-il à quelque chose ?
- **Les fenêtres de choix** : quand une carte demande de choisir un joueur ou
  un bâtiment, sait-on ce qu'on choisit, et pourquoi on ne peut pas refuser ?
- **La fin de partie** : l'écran de victoire dit-il ce qu'il faut ?

## Satisfait quand

- [ ] Théo a mené une partie du menu jusqu'à l'écran de victoire, et dit ici ce
      qu'il en retient
- [ ] ce qu'il signale est devenu un besoin du backlog, ou a été écarté avec sa
      raison
