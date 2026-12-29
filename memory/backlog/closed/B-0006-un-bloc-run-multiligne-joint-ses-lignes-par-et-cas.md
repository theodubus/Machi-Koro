<!-- socle: couche=backlog zone=publique -->
# B-0006 — Un bloc run: multiligne joint ses lignes par ; et casse une continuation \

> statut : fait · origine : J-2026-12-29-D · pour : socle · lu : backlog@4d52b563 · ref : ce commit

`verification._commandes_ci()` lit les étapes `ci_setup` d'un adaptateur et
joint les lignes d'un bloc `run: |` par ` ; ` pour en faire une commande unique,
que le hook de démarrage lance en session cloud. Une ligne qui se termine par
une **continuation shell** `\` devient alors une instruction à part entière, et
la suivante une commande distincte.

Le projet est en C++ : son adaptateur installe Qt6, CMake et Ninja, et la liste
des paquets tient mal sur une ligne.

**Ce que l'adaptateur déclare** :

```yaml
      - name: CMake, Ninja et Qt6
        run: |
          sudo apt-get update
          sudo apt-get install -y --no-install-recommends \
            cmake ninja-build qt6-base-dev qt6-multimedia-dev libgl1-mesa-dev
```

**Ce que le hook de démarrage a lancé** :

```text
sudo apt-get update ; sudo apt-get install -y --no-install-recommends \ ; cmake ninja-build qt6-base-dev qt6-multimedia-dev libgl1-mesa-dev
```

**Ce qu'il a rendu**, dans l'état injecté au démarrage de la session :

```text
!! outils de l'adaptateur : `sudo apt-get update ; sudo apt-get install -y --no-install-recommends \ ; cmake ninja-build qt6-base-dev qt6-multimedia-dev libgl1-mesa-dev` a rendu 1
       "libgl1-mesa-dev"
    CMake Error: The source directory "/home/user/Machi-Koro/ninja-build" does not exist.
```

`apt-get install` s'arrête sur un `\` seul, puis `cmake ninja-build …` est lu
comme un appel à CMake dont le répertoire source serait `ninja-build`.

**Ce que ça coûte** : la CI, elle, passe — c'est du YAML valide, et GitHub
lance le bloc dans un seul shell. Seul le hook de démarrage échoue, et donc
chaque session cloud neuve démarre sans les outils de l'adaptateur : rien ne
compile ni ne se teste tant que personne ne relance la commande à la main. Le
message dit bien « la relancer avant de vérifier », mais la commande qu'il
donne est celle qui échoue.

**Contournement** : écrire la commande sur une seule ligne dans `ci_setup`,
ce que fait désormais l'adaptateur de ce projet.

**Piste** : joindre par ` ; ` seulement les lignes qui n'en continuent pas une
autre — recoller d'abord une ligne terminée par `\` à la suivante.

Vu avec le socle 0.7.0.

## Satisfait quand

- [x] l'humain a envoyé l'issue
