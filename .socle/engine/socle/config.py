"""Le projet tel que le socle le voit : sa racine et ses quatre fichiers.

- `.socle/engine.lock`     — version et empreinte du moteur (installeur seul) ;
- `.socle/policy.toml`     — politique d'autonomie (humain seul) ;
- `.socle/adapter.toml`    — capacités du langage (validé par l'humain) ;
- `.socle/adapters/*.toml` — les adaptateurs des autres langages d'un projet
  qui en a plusieurs, au même format (ADR-0051) ;
- `.socle/guardrails.toml` — seuils et couverture des contrôles (cliquet :
  durcir est libre, assouplir exige une demande validée).

Les chemins et les clés sont en anglais, les commentaires et messages en
français.
"""

from __future__ import annotations

import dataclasses
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from socle import utils as outils
from socle.messages import trad

DOSSIER = ".socle"
LANCEUR = ".socle/socle"
GIT_HOOKS = ".socle/git-hooks"
TRACE = ".socle/trace/hooks.log"  # hors dépôt git seulement
# Les préfixes des branches jetables quand les garde-fous n'en disent rien
# (D-0087). Un préfixe se compare littéralement au nom de la branche, et la
# CI le reçoit en motif : il n'a que des caractères que les motifs de GitHub
# prennent pour eux-mêmes, sinon il est ignoré des deux côtés.
BRANCHES_JETABLES = ("proto/",)
# La borne, en octets UTF-8, de la sortie du démarrage quand les garde-fous
# n'en disent rien (`[startup] max_bytes`) : la valeur du gabarit (ADR-0071).
BORNE_DEMARRAGE = 9500
# Le seuil, en secondes, du total des étapes rapides quand les garde-fous
# n'en disent rien (`[verify] fast_max_seconds`) : la valeur du gabarit. Au-
# delà de cinq minutes d'attente, un sous-agent perd le cache de sa
# conversation (B-0258).
SEUIL_RAPIDE = 300
# Le nombre de tâches qu'un lot ouvert peut encore attendre sans que l'état
# et le rappel de fin de tour ne disent qu'il ne se mène pas en une session,
# quand les garde-fous n'en disent rien (`[batches] max_tasks`) : la valeur
# du gabarit, mesurée sur les lots faits (B-0233).
TACHES_PAR_SESSION = 9
# Le nombre de lots clos depuis la dernière revue de cap à partir duquel
# l'état la dit due, quand les garde-fous n'en disent rien
# (`[direction_review] every_batches`) : le rythme de l'atelier (B-0466).
RYTHME_REVUE_DE_CAP = 5
PREFIXE_DE_BRANCHE = re.compile(r"[A-Za-z0-9._/-]+")
COMPTEUR_STOP = ".socle/trace/stop-echecs"
INSTRUCTIONS = "AGENTS.md"
# Ce qui ouvre la section du socle dans le fichier d'instructions : AGENTS.md,
# ou CLAUDE.md quand l'installeur l'a gardé comme source.
DEBUT_SOCLE = "<!-- socle:debut — section posée par l'installeur, régénérée à chaque mise à jour -->"
FIN_SOCLE = "<!-- socle:fin -->"
# Un marqueur est seul sur sa ligne ; cité dans une phrase, il n'en est pas un
# (ADR-0193).
MARQUEUR_DE_DEBUT = re.compile(r"(?m)^<!-- socle:debut\b[^\n]*-->[ \t\r]*$")
MARQUEUR_DE_FIN = re.compile(r"(?m)^<!-- socle:fin\b[^\n]*-->[ \t\r]*$")


def section_du_socle(texte: str) -> tuple[int, int] | None:
    """Où tient, dans un fichier d'instructions, la section du socle, ses deux
    marqueurs compris ; `None` s'ils n'y sont pas chacun une fois, le début
    avant la fin."""
    debuts, fins = list(MARQUEUR_DE_DEBUT.finditer(texte)), list(MARQUEUR_DE_FIN.finditer(texte))
    if len(debuts) != 1 or len(fins) != 1 or debuts[0].start() > fins[0].start():
        return None
    return debuts[0].start(), fins[0].end()


@dataclass(frozen=True)
class Chemins:
    """Où vivent les fichiers d'un projet."""

    memoire: str
    canonique: str
    actif: str
    backlog: str  # un dossier, un fichier par sujet
    decisions: str
    journal: str
    demandes: str
    archives: str
    termes: str  # les termes privés d'un dépôt privé, que rien de public ne contient
    reponse: str  # le suffixe d'une réponse humaine, à côté de sa demande
    lock: str
    politique: str
    garde_fous: str
    adaptateur: str
    moteur: str  # le dossier du moteur installé
    adaptateurs: str = ".socle/adapters"  # les adaptateurs des autres langages
    passation: str = "memory/handoff.md"  # la passation à une session neuve
    consignes: str = "memory/directives.md"  # les consignes durables de l'humain, une par entrée


FORMAT_ACTUEL = Chemins("memory", "memory/canonical.md", "memory/active.md", "memory/backlog",
                        "memory/decisions", "memory/journal", "memory/requests", "memory/archives", ".socle/private-terms.txt",
                        ".answer.toml", ".socle/engine.lock", ".socle/policy.toml",
                        ".socle/guardrails.toml", ".socle/adapter.toml", ".socle/engine")
# Le format de la mémoire, que le verrou note.
FORMAT = 4

MODE_AMONT = "amont"   # le dépôt qui fabrique le moteur : il le modifie
MODE_PROJET = "projet"  # un projet qui l'utilise : le moteur y est immuable


def chemin_trace(racine: Path) -> Path:
    """La trace des hooks vit dans le répertoire git commun
    (`.git/socle/hooks.log`), que partagent tous les worktrees du dépôt : les
    hooks de l'agent y écrivent depuis le dépôt principal, et le hook git d'un
    commit fait dans un autre worktree y lit la même trace. Hors
    dépôt git, sous `.socle/trace/`."""
    import subprocess

    r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       cwd=racine, capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        return Path(r.stdout.strip()) / "socle" / "hooks.log"
    return racine / TRACE


# Les étages qu'un refus de la trace nomme en tête de son champ
# `étage:contrôle` (`tracer_refus`). Ce champ, recopié dans un texte, n'est
# pas un `depot:chemin` (B-0388).
ETAGES_DE_LA_TRACE = ("PreToolUse", "Stop", "git-pre-commit", "git-prepare-commit-msg", "git-commit-msg",
                      "git-pre-push")


def lire_trace(racine: Path) -> list[str]:
    """Les lignes de la trace."""
    p = chemin_trace(racine)
    if not p.is_file():
        return []
    return [l for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]


def lire_toml(texte: str | None) -> dict:
    if not texte:
        return {}
    return tomllib.loads(texte)


def charger_toml(racine: Path, chemin: str, rev: str | None = None) -> dict:
    return lire_toml(outils.lire_a(racine, rev, chemin))


@dataclass(frozen=True)
class Adaptateur:
    """Un adaptateur du projet : son nom, le fichier qui le porte, et ce
    qu'il déclare. Le principal est `.socle/adapter.toml`, nommé par sa clé
    `language` ; les autres, `.socle/adapters/<nom>.toml`, par leur fichier."""

    nom: str
    chemin: str
    donnees: dict


def fichiers_adaptateurs(racine: Path, dossier: str, rev: str | None = None) -> list[str]:
    """Les adaptateurs des autres langages, `<dossier>/<nom>.toml`, triés :
    l'ordre de leurs constats ne dépend pas du disque."""
    if rev is None:
        d = racine / dossier
        return sorted(f"{dossier}/{f.name}" for f in d.glob("*.toml") if f.is_file()) if d.is_dir() else []
    if rev == outils.ARBRE_VIDE:
        return []
    sortie = outils.git(racine, "ls-tree", "-z", "--name-only", rev, "--", dossier + "/", check=False)
    return sorted(n for n in sortie.split("\0") if re.fullmatch(re.escape(dossier) + r"/[^/]+\.toml", n))


@dataclass
class Projet:
    racine: Path
    chemins: Chemins = FORMAT_ACTUEL
    lock: dict = field(default_factory=dict)
    politique: dict = field(default_factory=dict)
    garde_fous: dict = field(default_factory=dict)
    adaptateur: dict = field(default_factory=dict)
    # Les adaptateurs des autres langages (`.socle/adapters/*.toml`), dans
    # l'ordre de leurs fichiers.
    autres_adaptateurs: list[Adaptateur] = field(default_factory=list)
    erreurs_config: list[tuple[str, str]] = field(default_factory=list)
    # Dans la vue d'un seul adaptateur (`pour`), tous ceux du projet.
    _tous: tuple[Adaptateur, ...] | None = None

    @classmethod
    def charger(cls, racine: Path | None = None, rev: str | None = None) -> "Projet":
        racine = outils.trouver_racine(racine)
        p = cls(racine=racine)
        for attr, chemin in (
            ("lock", p.chemins.lock),
            ("politique", p.chemins.politique),
            ("garde_fous", p.chemins.garde_fous),
            ("adaptateur", p.chemins.adaptateur),
        ):
            try:
                setattr(p, attr, charger_toml(racine, chemin, rev))
            except tomllib.TOMLDecodeError as e:
                p.erreurs_config.append((chemin, trad("TOML illisible : {erreur}", erreur=e)))
        for chemin in fichiers_adaptateurs(racine, p.chemins.adaptateurs, rev):
            try:
                donnees = charger_toml(racine, chemin, rev)
            except tomllib.TOMLDecodeError as e:
                p.erreurs_config.append((chemin, trad("TOML illisible : {erreur}", erreur=e)))
                continue
            p.autres_adaptateurs.append(Adaptateur(Path(chemin).stem, chemin, donnees))
        return p

    def juge_a(self, rev: str | None) -> "Projet":
        """Le projet avec les garde-fous et les adaptateurs de la révision
        `rev`, un commit ou l'arbre de l'index : un hook git juge ce qui part
        avec les réglages qui partent, et non ceux que l'arbre de travail
        garde sans les commiter (ADR-0161). Les deux ensemble : un langage
        que l'installeur ajoute pose son adaptateur, et ses modules « à
        mesurer » dans les garde-fous. Le projet tel quel sans révision, ou
        si elle n'a pas de garde-fous."""
        if not rev or outils.lire_a(self.racine, rev, self.chemins.garde_fous) is None:
            return self
        la = Projet.charger(self.racine, rev)
        de_l_arbre = (self.chemins.lock, self.chemins.politique)
        return dataclasses.replace(
            self, garde_fous=la.garde_fous, adaptateur=la.adaptateur or self.adaptateur,
            autres_adaptateurs=la.autres_adaptateurs,
            erreurs_config=[e for e in self.erreurs_config if e[0] in de_l_arbre]
            + [e for e in la.erreurs_config if e[0] not in de_l_arbre])

    # --- adaptateurs ----------------------------------------------------

    @property
    def adaptateurs(self) -> list[Adaptateur]:
        """Tous les adaptateurs du projet, le principal d'abord : un projet à
        un seul langage n'a que lui (ADR-0051)."""
        if self._tous is not None:
            return list(self._tous)
        principal = Adaptateur(str(self.adaptateur.get("language") or Path(self.chemins.adaptateur).stem),
                               self.chemins.adaptateur, self.adaptateur)
        return [principal, *self.autres_adaptateurs]

    @property
    def plusieurs_adaptateurs(self) -> bool:
        return len(self.adaptateurs) > 1

    @property
    def adaptateur_courant(self) -> Adaptateur:
        """L'adaptateur de cette vue : le principal hors d'une vue."""
        tous = self.adaptateurs
        return next((a for a in tous if a.chemin == self.chemins.adaptateur), tous[0])

    def pour(self, a: Adaptateur) -> "Projet":
        """Le projet vu par un seul de ses adaptateurs : `adaptateur` est le
        sien, et `chemins.adaptateur` son fichier. Tout ce qui lit
        l'adaptateur juge alors avec ses motifs ; `adaptateurs` les garde
        tous."""
        return dataclasses.replace(self, adaptateur=a.donnees,
                                   chemins=dataclasses.replace(self.chemins, adaptateur=a.chemin),
                                   _tous=tuple(self.adaptateurs))

    def designes(self, a: Adaptateur, fichiers) -> list[str]:
        """Les fichiers que les motifs d'un adaptateur désignent : ses
        sources, son code et ses tests, hors de leurs exclusions et du dossier
        du socle (ADR-0051, point 2)."""
        d = a.donnees
        hors = [f"{DOSSIER}/**"]
        code, tests = d.get("code") or {}, d.get("tests") or {}
        res = set(outils.filtrer(fichiers, d.get("sources", []), hors))
        res |= set(outils.filtrer(fichiers, code.get("paths", []), list(code.get("exclude", [])) + hors))
        res |= set(outils.filtrer(fichiers, tests.get("paths", []), list(tests.get("exclude", [])) + hors))
        return sorted(res)

    @property
    def installe(self) -> bool:
        return bool(self.lock)

    @property
    def mode(self) -> str:
        return self.lock.get("mode", MODE_PROJET)

    @property
    def dossier_moteur(self) -> str:
        """Le répertoire qui contient le paquet `socle`."""
        return self.lock.get("engine_dir", self.chemins.moteur)

    # --- garde-fous -----------------------------------------------------

    def budget_octets(self, chemin: str) -> int | None:
        """Le plafond de taille, en octets, que les garde-fous donnent à ce
        chemin ; `None` sans plafond."""
        from socle import utils as outils

        for motif, b in (self.gf("budgets", defaut={}) or {}).items():
            if outils.correspond(chemin, [motif]) and "max_bytes" in b:
                return int(b["max_bytes"])
        return None

    def gf(self, *chemin, defaut=None):
        noeud = self.garde_fous
        for c in chemin:
            if not isinstance(noeud, dict) or c not in noeud:
                return defaut
            noeud = noeud[c]
        return noeud

    def pol(self, *chemin, defaut=None):
        noeud = self.politique
        for c in chemin:
            if not isinstance(noeud, dict) or c not in noeud:
                return defaut
            noeud = noeud[c]
        return noeud

    def chemins_code(self) -> list[str]:
        """Ce qui compte comme du code : les adaptateurs le déclarent, les
        garde-fous peuvent l'étendre."""
        res = [s for a in self.adaptateurs for s in a.donnees.get("sources", [])]
        res += list(self.gf("memory", "code", defaut=[]))
        return res

    def fichiers_de_tests(self, fichiers) -> list[str]:
        """Parmi `fichiers`, ceux de tests que les adaptateurs déclarent
        (`[tests] paths`), hors de leurs exclusions et du dossier du socle,
        comme les juge `designes` : ils ne sont pas toujours dans leurs
        `sources`, les tests d'intégration du Rust par exemple (B-0182)."""
        res = set()
        for a in self.adaptateurs:
            tests = a.donnees.get("tests")
            if isinstance(tests, dict):
                res |= set(outils.filtrer(fichiers, tests.get("paths", []),
                                          list(tests.get("exclude", [])) + [f"{DOSSIER}/**"]))
        return sorted(res)

    def exclusions_docs(self) -> list[str]:
        """Ce qui n'est pas de la documentation du projet : les archives
        (gardées telles quelles) et le moteur (ses gabarits et son format)."""
        return [self.chemins.archives + "/**", self.dossier_moteur.rstrip("/") + "/**"] + list(
            self.gf("references", "exclude", defaut=[])
        )

    def borne_demarrage(self) -> int:
        """La borne de la sortie du démarrage, `[startup] max_bytes` des
        garde-fous, celle du gabarit à défaut ou si elle n'est pas un entier
        positif : au-delà, l'état coupe ce qu'il injecte, et le dit."""
        valeur = self.gf("startup", "max_bytes", defaut=None)
        if isinstance(valeur, bool) or not isinstance(valeur, int) or valeur <= 0:
            return BORNE_DEMARRAGE
        return valeur

    def seuil_rapide(self) -> int | float:
        """Le seuil, en secondes, du total des étapes rapides, `[verify]
        fast_max_seconds` des garde-fous : au-delà, le passage qui les lance
        toutes avertit, sans échouer, et l'état le redit (B-0258). Celui du
        gabarit à défaut, ou si la valeur n'est pas un nombre, ce que le
        cliquet refuse sans demande ; un nombre se prend tel quel, même nul
        ou négatif : plus bas avertit plus tôt, comme le cliquet le juge.
        `nan`, que le cliquet refuse aussi sans demande, écrit comme quitté,
        vaut zéro, le plus strict : aucune valeur qu'il laisse écrire
        librement ne relâche le seuil."""
        valeur = self.gf("verify", "fast_max_seconds", defaut=None)
        if not isinstance(valeur, (int, float)):
            return SEUIL_RAPIDE
        if isinstance(valeur, bool):
            return int(valeur)
        return valeur if valeur == valeur else 0

    def taches_par_session(self) -> int | float:
        """Le nombre de tâches qu'un lot ouvert peut encore attendre, `[batches]
        max_tasks` des garde-fous : au-delà, l'état et le rappel de fin de
        tour avertissent qu'il ne se mène pas en une session, sans rien
        refuser (B-0233). Celui du gabarit à défaut, ou si la valeur n'est
        pas un nombre ; un nombre se prend tel quel : plus bas avertit plus
        tôt, comme le cliquet le juge, et `nan` vaut zéro, le plus strict."""
        valeur = self.gf("batches", "max_tasks", defaut=None)
        if not isinstance(valeur, (int, float)):
            return TACHES_PAR_SESSION
        if isinstance(valeur, bool):
            return int(valeur)
        return valeur if valeur == valeur else 0

    def rythme_revue_de_cap(self) -> int | float:
        """Le nombre de lots clos depuis la dernière revue de cap à partir
        duquel l'état la dit due, `[direction_review] every_batches` des
        garde-fous (B-0466). Celui du gabarit à défaut, ou si la valeur n'est
        pas un nombre ; un nombre se prend tel quel : plus bas la dit due plus
        tôt, comme le cliquet le juge, et `nan` vaut zéro, le plus strict."""
        valeur = self.gf("direction_review", "every_batches", defaut=None)
        if not isinstance(valeur, (int, float)):
            return RYTHME_REVUE_DE_CAP
        if isinstance(valeur, bool):
            return int(valeur)
        return valeur if valeur == valeur else 0

    def branches_jetables(self) -> list[str]:
        """Les préfixes des branches jetables, `[branches] disposable` des
        garde-fous, `proto/` à défaut : des prototypes qu'on ne fusionne pas.
        La CI du socle ne les juge pas aux envois, les références mortes d'un
        fichier qu'elles ajoutent n'y sont qu'un avertissement hors de la CI,
        et une pull request qui en part les juge en entier (D-0087). Un
        préfixe qui a un autre caractère que lettres, chiffres, `.`, `_`, `-`
        et `/` est ignoré : la CI le lirait en motif, autrement que lui."""
        valeur = self.gf("branches", "disposable", defaut=None)
        if valeur is None:
            return list(BRANCHES_JETABLES)
        if not isinstance(valeur, list):
            return []
        return [v for v in valeur if isinstance(v, str) and PREFIXE_DE_BRANCHE.fullmatch(v)]

    def branche_jetable(self, nom: str | None) -> bool:
        """La branche porte-t-elle le préfixe d'une branche jetable ?"""
        return bool(nom) and any(nom.startswith(p) for p in self.branches_jetables())

    def chemins_tiers(self) -> list[str]:
        """Les fichiers d'un outil tiers installé dans le projet (ses skills,
        ses scripts) : aucun contrôle ne les juge. Un motif qui
        couvrirait un fichier du socle, de la mémoire ou de la politique est
        écarté, et signalé par `erreurs_tiers`."""
        motifs = self.gf("thirdparty", "paths", defaut=[]) or []
        return [m for m in motifs if isinstance(m, str) and not self._couvre_le_socle(m)]

    def erreurs_tiers(self) -> list[str]:
        """Les motifs de chemins tiers qui couvriraient un fichier que le
        socle garde : ils sont ignorés, et la configuration est en erreur."""
        motifs = self.gf("thirdparty", "paths", defaut=[]) or []
        return [m for m in motifs if not isinstance(m, str) or self._couvre_le_socle(m)]

    def _couvre_le_socle(self, motif: str) -> bool:
        ch = self.chemins
        gardes = [DOSSIER + "/x", ch.memoire + "/x", "AGENTS.md", "CLAUDE.md", ".claude/settings.json"]
        gardes += [re.sub(r"\*+", "x", m) for m in self.pol("protected", "paths", defaut=[]) or []]
        return any(outils.correspond(g, [motif]) for g in gardes)

    def hors_tiers(self, chemins):
        """Les chemins donnés, sans ceux d'un outil tiers."""
        tiers = self.chemins_tiers()
        return [c for c in chemins if not outils.correspond(c, tiers)] if tiers else list(chemins)

    def chemins_proteges(self) -> list[str]:
        res = list(self.pol("protected", "paths", defaut=[]))
        ch = self.chemins
        # Les adaptateurs des autres langages sont protégés comme le principal
        # (ADR-0051), que la politique les nomme ou non.
        if ch.adaptateurs + "/**" not in res:
            res.append(ch.adaptateurs + "/**")
        if self.mode == MODE_AMONT:
            # Dans le dépôt amont, le moteur EST la source : le protéger
            # empêcherait de le fabriquer.
            res = [m for m in res if not m.startswith(ch.moteur + "/")]
        return res

    def maximum_tentatives(self) -> int:
        return int(self.pol("max_attempts", defaut=3))
