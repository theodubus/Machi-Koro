<!-- socle: couche=actif zone=publique -->
# Chantier actif

Réécrit au fil du travail et borné. Ce qui en sort s'archive dans le journal.

## En cours

**Le projet se met en sommeil** (J-2026-12-29-D) : cette session n'installait
et n'initialisait que le socle. L'installation est fusionnée ; reste ouverte la
pull request 13, qui consigne la réponse aux questions de départ.

## Ce qui attend Théo

- **D-0002** — remplacer l'adaptateur C++. Tant que ce n'est pas fait, **une
  session neuve démarre sans Qt6** et ne peut ni compiler ni tester : lancer
  alors à la main `sudo apt-get update && sudo apt-get install -y
  --no-install-recommends cmake ninja-build qt6-base-dev qt6-multimedia-dev
  libgl1-mesa-dev`.
- **B-0006** — envoyer le défaut au socle (`socle defects` rend le lien).
- **B-0001** — jouer une partie, quand le projet reprendra.
- Deux branches fusionnées traînent sur l'origine, `claude/interface-2d` et
  `claude/machi-koro-docs-bugs-bcra7g` : leur suppression a été refusée à
  l'agent (HTTP 403).

## Prochaines étapes

1. Fusionner la pull request 13, puis répondre à D-0002.
2. **B-0001 passe devant tout le reste** : le backlog est écrit sans savoir ce
   qu'une partie jouée révélerait.
3. Ensuite : B-0002, B-0003, B-0004, B-0005.
