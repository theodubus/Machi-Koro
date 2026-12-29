"""L'installeur : pose tout le dispositif en une commande, se relance pour
les mises à jour.

Ce qu'il copie et ce qu'il référence décide de tout :
- le moteur est remplacé en bloc et son empreinte enregistrée — aucun merge ;
- la mémoire, la politique et les garde-fous appartiennent au projet :
  posés s'ils manquent, jamais écrasés ; une copie d'un adaptateur maintenu
  se rafraîchit à la mise à jour tant que le projet ne l'a pas adaptée
  (ADR-0052) ;
- les hooks, la CI et CODEOWNERS sont régénérés ; leur diff passe par la
  revue humaine (fichiers protégés).

Mode adoption (projet existant) : les budgets sont fixés au niveau actuel,
et les contrôles qui échouent sur l'existant passent en avertissement
(`[adoption] warn_only`), d'où on ne les retire que pour durcir ; seuls les
constats présents à l'adoption y sont tolérés (`[adoption.tolerated]`), tout
autre échoue (B-0180).
"""

from __future__ import annotations

import difflib
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections import Counter
from datetime import date
from pathlib import Path
from typing import NamedTuple

from socle import VERSION, config, fingerprint as empreinte, language as langue, messages, mutation, utils as outils
from socle import public_copy as copie_publique, tests_reader as tests_lecture, verification
from socle.messages import a_traduire, trad
from socle.report import en_echec_dans
from socle.templates import DOSSIER as MODELES, gabarit

ADAPTATEURS = Path(__file__).resolve().parent / "adapters"
DEBUT_SOCLE = config.DEBUT_SOCLE
FIN_SOCLE = config.FIN_SOCLE


def est_un_fichier(nom: str) -> bool:
    """Ce que `--adapter` reçoit désigne un fichier d'adaptateur, un `.toml`,
    et non un adaptateur maintenu."""
    return Path(nom).suffix == ".toml"


def charger_adaptateur(nom: str) -> tuple[str, str]:
    """(texte, nom) d'un adaptateur maintenu ou d'un fichier."""
    p = Path(nom)
    if est_un_fichier(nom):
        if not p.is_file():
            raise SystemExit(trad("fichier d'adaptateur introuvable : {nom}", nom=nom))
        return p.read_text(encoding="utf-8"), p.stem
    q = ADAPTATEURS / f"{nom}.toml"
    if not q.is_file():
        connus = ", ".join(sorted(x.stem for x in ADAPTATEURS.glob("*.toml")))
        raise SystemExit(trad("adaptateur inconnu : {nom} (maintenus : {connus} ; sinon un chemin vers un "
                              ".toml)", nom=nom, connus=connus))
    return q.read_text(encoding="utf-8"), nom


# Le message du lanceur, tel qu'il est écrit dans son gabarit.
PYTHON_ANCIEN = a_traduire("le socle exige Python 3.11 ou plus récent (tomllib) ; trouvé : ")


def noms_d_etapes_traduits(etapes: str) -> str:
    """Les étapes de CI d'un adaptateur, le nom de chacune dans la langue des
    messages ; le reste tel quel."""
    return re.sub(r"(?m)^(\s*- name: )(.+?)\s*$", lambda m: m.group(1) + trad(m.group(2)), etapes)


# Le fichier qui dit le langage d'un dépôt, son nom ou son motif, et
# l'adaptateur maintenu qui va avec ; le premier trouvé l'emporte. Une
# solution ou un projet .NET passe avant `package.json`, qu'un projet web en
# C# porte souvent pour ses ressources.
MARQUEURS_LANGAGE = (
    (("Cargo.toml",), "rust"),
    (("pyproject.toml", "setup.py", "setup.cfg"), "python"),
    (("go.mod",), "go"),
    (("pom.xml",), "java"),
    (("build.gradle.kts", "settings.gradle.kts"), "kotlin"),
    (("Gemfile",), "ruby"),
    (("composer.json",), "php"),
    (("*.sln", "*.slnx", "*.csproj"), "csharp"),
    (("package.json",), "javascript"),
)


# Un langage dont le marqueur ne suffit pas : son build Gradle écrit en
# Kotlin, un projet Java sous Gradle le porte aussi ; il faut encore une
# source du langage, hors des greffons de construction (`buildSrc/`), qu'un
# projet Java écrit souvent en Kotlin.
SOURCE_EXIGEE = {"kotlin": ".kt"}
HORS_SOURCES = ("buildSrc",)


def _source_du_langage(chemin: str, extension: str) -> bool:
    return chemin.endswith(extension) and not set(HORS_SOURCES) & set(chemin.split("/")[:-1])


def langages_presents(fichiers: list[str]) -> dict[str, list[str]]:
    """Chaque langage dont le dépôt porte un fichier marqueur, à la racine ou
    plus bas, et où : l'audit de l'adaptateur les compare à celui
    qu'il couvre."""
    res: dict[str, list[str]] = {}
    for marqueurs, langage in MARQUEURS_LANGAGE:
        if langage in SOURCE_EXIGEE and not any(_source_du_langage(f, SOURCE_EXIGEE[langage]) for f in fichiers):
            continue
        for f in fichiers:
            nom = f.rsplit("/", 1)[-1]
            if any(fnmatch.fnmatchcase(nom, m) for m in marqueurs) and not f.startswith(config.DOSSIER + "/"):
                res.setdefault(langage, []).append(f)
    return res


def detecter_langage(cible: Path) -> str | None:
    for fichiers, langage in MARQUEURS_LANGAGE:
        if any(p.is_file() for f in fichiers for p in cible.glob(f)):
            if langage in SOURCE_EXIGEE and not any(
                    _source_du_langage(p.relative_to(cible).as_posix(), SOURCE_EXIGEE[langage])
                    for p in cible.rglob(f"*{SOURCE_EXIGEE[langage]}")):
                continue
            return langage
    return None


def detecter_adaptateur(cible: Path) -> str | None:
    """L'adaptateur maintenu qui convient au dépôt, déduit de ses fichiers ;
    `None` si rien ne le dit : la question revient alors à l'humain. Les
    fichiers du socle et de `.claude/` ne comptent pas : à la mise à jour,
    le moteur copié sous `.socle/` ferait conclure à Python (B-0408)."""
    langage = detecter_langage(cible)
    fichiers = _fichiers_du_projet(cible)
    if langage is None and any(f.endswith(".py") for f in fichiers):
        langage = "python"
    if langage != "python":
        return langage
    return _python_ou_pytest(cible, fichiers)


def _python_ou_pytest(cible: Path, fichiers: list[str], partout: bool = False) -> str:
    """`python-pytest` quand le dépôt dit pytest, `python` sinon. Ses fichiers
    de configuration se lisent à la racine ; `partout`, dans tout dossier :
    pour un Python qui n'est pas le premier langage, ses outils vivent souvent
    dans un sous-dossier (revue du lot de B-0095, constat 7)."""
    def nom(f):
        return f.rsplit("/", 1)[-1] if partout else f

    indices = [f for f in fichiers if f.endswith("conftest.py") or nom(f) in ("pytest.ini", "tox.ini")]
    for f in [f for f in fichiers if nom(f) in ("pyproject.toml", "setup.cfg") or nom(f).startswith("requirements")]:
        if "pytest" in (cible / f).read_text(encoding="utf-8", errors="replace"):
            indices.append(f)
    return "python-pytest" if indices else "python"


def detecter_adaptateurs(cible: Path) -> list[str]:
    """Un adaptateur maintenu par langage que le dépôt porte, celui de
    `detecter_adaptateur` d'abord : il prend `.socle/adapter.toml`
    (ADR-0051, point 6). Un dépôt à un seul langage n'en a qu'un."""
    premier = detecter_adaptateur(cible)
    if premier is None:
        return []
    res = [premier]
    vus = {_langage_de(premier)}
    fichiers = _fichiers_du_projet(cible)
    presents = langages_presents(fichiers)
    # Un langage dont le manifeste n'est que dans un sous-dossier n'en reçoit
    # pas : ses commandes se lancent à la racine, où elles échoueraient ;
    # l'installeur le dit (B-0168).
    en_sous_dossier = langages_en_sous_dossier(cible)
    for _, langage in MARQUEURS_LANGAGE:
        if langage not in presents or langage in vus or langage in en_sous_dossier:
            continue
        nom = _python_ou_pytest(cible, fichiers, partout=True) if langage == "python" else langage
        if (ADAPTATEURS / f"{nom}.toml").is_file():
            vus.add(langage)
            res.append(nom)
    return res


# Ce qui, à la racine, permet de lancer de là les commandes d'un langage
# dont le manifeste est plus bas : Gradle se lance de la racine dès qu'il y a
# son wrapper ou un fichier de build, Groovy compris (revue de B-0168).
LANCEURS_A_LA_RACINE = {"kotlin": ("settings.gradle", "build.gradle", "gradlew")}


def lancable_de_la_racine(cible: Path, langage: str, chemins: list[str], fichiers: list[str]) -> bool:
    """Les commandes de l'adaptateur maintenu d'un langage, dont `chemins`
    sont les manifestes, peuvent tourner de la racine : un manifeste y est,
    ou ce qui y lance l'outil (`LANCEURS_A_LA_RACINE`). Python sans
    manifeste à la racine : pytest, qui parcourt les sous-dossiers depuis la
    racine, ou un dossier `tests/` à la racine, que lit `unittest discover
    -s tests` (B-0168)."""
    if any("/" not in c for c in chemins) or set(LANCEURS_A_LA_RACINE.get(langage, ())) & set(fichiers):
        return True
    if langage == "python":
        return (_python_ou_pytest(cible, fichiers, partout=True) == "python-pytest"
                or any(f.startswith("tests/") and f.endswith(".py") for f in fichiers))
    return False


def _fichiers_du_projet(cible: Path) -> list[str]:
    """Les fichiers courants du dépôt, hors ceux du socle et d'un outil
    tiers : ceux-là n'appellent pas d'adaptateur, et l'état ne signale pas
    leur langage non plus."""
    return config.Projet.charger(cible).hors_tiers(
        [f for f in outils.fichiers_courants(cible) if not f.startswith((config.DOSSIER + "/", ".claude/"))])


def langages_en_sous_dossier(cible: Path) -> dict[str, list[str]]:
    """Chaque langage dont le dépôt ne porte de manifeste que dans des
    sous-dossiers, avec ces manifestes : un adaptateur y lancerait ses
    commandes à la racine, où elles échoueraient. En automatique,
    l'installeur ne lui en pose pas, et le dit (B-0168), sauf si ses
    commandes peuvent tourner de la racine (`lancable_de_la_racine`)."""
    fichiers = _fichiers_du_projet(cible)
    return {langage: chemins for langage, chemins in langages_presents(fichiers).items()
            if not lancable_de_la_racine(cible, langage, chemins, fichiers)}


def langages_en_place(cible: Path, ch: config.Chemins) -> set[str]:
    """Les langages des adaptateurs que le projet a déjà, le principal
    compris : sa clé `language`, le nom du fichier à défaut."""
    return set(_langages_des(cible, [ch.adaptateur, *config.fichiers_adaptateurs(cible, ch.adaptateurs)]))


def _langages_des(cible: Path, chemins: list[str]) -> dict[str, str]:
    """Le langage de chacun de ces adaptateurs que le projet a, et le chemin
    du premier qui le couvre : sa clé `language`, le nom du fichier à
    défaut."""
    res: dict[str, str] = {}
    for c in chemins:
        p = cible / c
        if not p.is_file():
            continue
        try:
            langage = str(config.lire_toml(p.read_text(encoding="utf-8")).get("language") or Path(c).stem)
        except (tomllib.TOMLDecodeError, OSError):
            langage = Path(c).stem
        res.setdefault(langage, c)
    return res


def adaptateurs_sans_langage(cible: Path, ch: config.Chemins) -> list[str]:
    """Les adaptateurs que le projet a déjà et qui ne déclarent pas
    `language` : le nom de leur fichier en tient lieu, et ne dit pas quel
    langage ils couvrent."""
    res = []
    for c in [ch.adaptateur, *config.fichiers_adaptateurs(cible, ch.adaptateurs)]:
        p = cible / c
        try:
            if p.is_file() and not config.lire_toml(p.read_text(encoding="utf-8")).get("language"):
                res.append(c)
        except (tomllib.TOMLDecodeError, OSError):
            continue
    return res


def sous_dossiers_sans_adaptateur(cible: Path, couverts: set[str], sans_langage: list[str] | tuple = ()) -> list[str]:
    """Ce que l'installeur dit, en automatique comme avec `--adapter`
    (B-0178), de chaque langage qu'aucun adaptateur ne couvre parce que son
    manifeste n'est que dans un sous-dossier : où, et les deux issues
    (B-0168). Un manifeste sous un chemin tiers déclaré ne compte pas (les
    fichiers tiers sont hors du projet). Si des adaptateurs posés ne
    déclarent pas leur langage (`sans_langage`), l'installeur les nomme au
    lieu d'affirmer qu'aucun ne couvre ce langage."""
    res = []
    for langage, chemins in langages_en_sous_dossier(cible).items():
        if langage in couverts:
            continue
        dossiers = sorted({c.rsplit("/", 1)[0] for c in chemins})
        issues = trad("Deux issues : lui donner un adaptateur propre au projet, dont les commandes entrent dans "
                      "{dossiers}, en relançant l'installeur avec `--adapter <principal> --adapter <fichier.toml>` ; "
                      "ou déclarer le sous-dossier tiers, qu'aucun contrôle ne juge alors, par `[thirdparty] paths "
                      "= [{motifs}]` des garde-fous, une décision de l'humain",
                      dossiers=", ".join(f"{d}/" for d in dossiers), motifs=", ".join(f'"{d}/**"' for d in dossiers))
        if sans_langage:
            res.append(trad("!! {langage} : son manifeste n'est que dans un sous-dossier ({manifestes}), et {liste} "
                            "ne déclare pas `language` : si cet adaptateur couvre {langage}, ajouter "
                            "`language = \"{langage}\"` à ce fichier et relancer l'installeur. Sinon : {issues}",
                            langage=langage, manifestes=", ".join(chemins), liste=", ".join(sans_langage),
                            issues=issues))
            continue
        res.append(trad("!! {langage} : son manifeste n'est que dans un sous-dossier ({manifestes}) ; aucun adaptateur "
                        "ne lui est posé, ses commandes se lanceraient à la racine. {issues}",
                        langage=langage, manifestes=", ".join(chemins), issues=issues))
    return res


# Un module que les commandes JVM de l'adaptateur `kotlin` ne servent pas
# (B-0147, D-0191) : multiplateforme, sans tâche `test`, dont les tests
# seraient sautés sans erreur à côté d'un module JVM tant que la commande
# des tests ne nomme ni `allTests` ni `jvmTest` ; ou Android, où la
# compilation par `testClasses` échoue. Son greffon s'écrit en clair dans
# un build, ou par son identifiant dans le catalogue des versions.
GREFFON_MULTIPLATEFORME = re.compile(r'kotlin\(\s*"multiplatform"\s*\)|org\.jetbrains\.kotlin\.multiplatform\b'
                                     r'|com\.android\.kotlin\.multiplatform\.library\b')
GREFFON_ANDROID = re.compile(r'com\.android\.(?:application|library|test|dynamic-feature'
                             r'|kotlin\.multiplatform\.library)\b')
FICHIERS_GRADLE = re.compile(r'(?:^|/)(?:build\.gradle(?:\.kts)?|libs\.versions\.toml)$')
TACHES_DES_TESTS_MULTIPLATEFORMES = {"allTests", "jvmTest"}
# Une tâche que le build de la racine définit lui-même, en Kotlin ou en Groovy
# (B-0537) : `tasks.register("test") { … }`, `tasks.create`, `register` dans un
# bloc `tasks { … }`, `val test by tasks.registering`, `task test { … }`.
BUILDS_DE_LA_RACINE = ("build.gradle.kts", "build.gradle")
TACHE_DEFINIE = re.compile(r"""\b(?:register|tasks\.create)\s*(?:<[^<>]*>\s*)?\(?\s*["'](\w+)["']"""
                           r"""|\bval\s+(\w+)\s+by\s+(?:tasks\.)?(?:registering|creating)\b"""
                           r"""|(?m:^\s*task\s*(?:<[^<>]*>\s*)?\(?\s*["']?(\w+))""")


def _taches_de_la_racine(cible: Path) -> set[str]:
    """Les tâches que le build de la racine définit, hors de ses
    commentaires : un projet y réunit les tests de tous ses modules sous
    `test`, que les commandes JVM de l'adaptateur lancent alors."""
    res = set()
    for nom in BUILDS_DE_LA_RACINE:
        try:
            texte = (cible / nom).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        nu = tests_lecture.sans_commentaires(texte, {"block_comment": r"/\*[\s\S]*?\*/", "line_comment": r"//.*$"})
        res |= {g for m in TACHE_DEFINIE.finditer(nu) for g in m.groups() if g}
    return res


def modules_hors_jvm(cible: Path, ch: config.Chemins) -> list[str]:
    """Ce que l'installeur dit, à l'installation comme à chaque mise à
    jour, quand le build déclare un module multiplateforme ou Android que
    les commandes d'une copie de l'adaptateur `kotlin` ne servent pas : des
    tests qui ne nomment ni `allTests` ni `jvmTest` pour un module
    multiplateforme, une compilation par `testClasses` sous Android. Il dit
    les fichiers qui déclarent ces modules, et renvoie aux commandes que la
    spécification des adaptateurs donne (D-0191). Il avertit sans
    bloquer ; une copie adaptée selon elle ne déclenche rien, ni une commande
    dont la racine définit elle-même la tâche (B-0537)."""
    copies, multiplateforme, android = [], False, False
    racine = _taches_de_la_racine(cible)
    for c in [ch.adaptateur, *config.fichiers_adaptateurs(cible, ch.adaptateurs)]:
        try:
            d = config.lire_toml((cible / c).read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, OSError):
            continue
        if d.get("language") != "kotlin":
            continue
        capacites = d.get("capabilities", {})
        tests = str(capacites.get("tests", {}).get("command", "")).split()
        build = str(capacites.get("build", {}).get("command", "")).split()
        m = not (TACHES_DES_TESTS_MULTIPLATEFORMES | ({"test"} & racine)) & set(tests)
        a = "testClasses" in build and "testClasses" not in racine
        if m or a:
            copies.append(c)
            multiplateforme, android = multiplateforme or m, android or a
    if not copies:
        return []
    declarants = []
    for f in _fichiers_du_projet(cible):
        if not FICHIERS_GRADLE.search(f):
            continue
        try:
            texte = (cible / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if (multiplateforme and GREFFON_MULTIPLATEFORME.search(texte)) or (android and GREFFON_ANDROID.search(texte)):
            declarants.append(f)
    if not declarants:
        return []
    return [trad("!! kotlin : {fichiers} déclare un module multiplateforme ou Android, que les commandes JVM de "
                 "{copies} ne servent pas : `./gradlew -q test` ne lance pas les tests d'un module multiplateforme, "
                 "sautés sans erreur à côté d'un module JVM, et `testClasses` n'existe pas sous Android. La section "
                 "« Kotlin » de {specification} donne deux issues : définir `test` et `testClasses` dans le build de "
                 "la racine, chacune dépendant des tâches de tous les modules, ce qui fait taire cet avertissement ; "
                 "ou mettre dans la copie, par une demande à l'humain, les commandes de ces modules : les tests d'un "
                 "module multiplateforme par `allTests`, `test` gardé tant "
                 "qu'un module JVM ou Android reste ; la compilation par `jvmTestClasses`, ou par celle d'une "
                 "variante sous Android ; la mutation déclarée absente hors JVM",
                 fichiers=", ".join(declarants), copies=", ".join(copies),
                 specification=f"{ch.moteur}/socle/adapters/README.md")]


def _langage_de(nom: str) -> str:
    """Le langage qu'un adaptateur couvre : sa clé `language`, son nom à
    défaut."""
    try:
        return str(tomllib.loads(charger_adaptateur(nom)[0]).get("language") or nom)
    except (SystemExit, tomllib.TOMLDecodeError):
        return nom


class AdaptateursConnus(NamedTuple):
    """Ce que le projet a porté des adaptateurs maintenus, lu avant que le
    moteur ne soit remplacé (ADR-0052)."""
    installes: dict[str, str]  # nom → texte, dans le moteur installé
    versions: dict[str, set[str]]  # nom → chaque texte que le moteur du projet en a porté
    moteur: str  # le dossier du moteur installé
    commit: str = ""  # le dernier commit avant la mise à jour : ce qui a changé se lit depuis lui
    superficiel: bool = False  # un clone superficiel : l'historique, et ses versions, sont incomplets


def versions_maintenues(cible: Path, dossier_moteur: str) -> AdaptateursConnus:
    """Les adaptateurs maintenus du moteur installé, et chaque version que
    l'historique git du projet en a eue sous `**/socle/adapters/` : une copie
    identique à l'une d'elles n'est pas adaptée (ADR-0052, point 2). Le
    moteur installé est celui du dernier commit, sinon celui de l'arbre :
    l'installeur relancé avant ce commit trouve déjà le nouveau dans l'arbre
    (revue du lot d'ADR-0052, constat 1)."""
    d = cible / dossier_moteur / "socle/adapters"
    arbre = {p.stem: p.read_text(encoding="utf-8") for p in sorted(d.glob("*.toml"))} if d.is_dir() else {}
    installes = dict(arbre)
    commit = outils.git(cible, "rev-parse", "--verify", "-q", "HEAD", check=False).strip()
    if commit:
        for chemin in outils.git(cible, "ls-tree", "-z", "--name-only", commit, "--",
                                 f"{dossier_moteur}/socle/adapters/", check=False).split("\0"):
            if chemin.endswith(".toml"):
                installes[Path(chemin).stem] = outils.git(cible, "show", f"{commit}:{chemin}", check=False)
    versions: dict[str, set[str]] = {}
    for textes in (arbre, installes):
        for nom, texte in textes.items():
            versions.setdefault(nom, set()).add(texte)
    sortie = outils.git(cible, "log", "--raw", "--no-abbrev", "--format=", "--",
                        ":(glob)**/socle/adapters/*.toml", check=False)
    blobs: dict[str, str] = {}
    for ligne in sortie.splitlines():
        champs, _, chemins = ligne.partition("\t")
        champs = champs.split()
        if len(champs) < 4 or not chemins or set(champs[3]) == {"0"}:
            continue
        blobs.setdefault(champs[3], Path(chemins.split("\t")[-1]).stem)
    for blob, nom in blobs.items():
        texte = outils.git(cible, "cat-file", "blob", blob, check=False)
        if texte:
            versions.setdefault(nom, set()).add(texte)
    superficiel = outils.git(cible, "rev-parse", "--is-shallow-repository", check=False).strip() == "true"
    return AdaptateursConnus(installes, versions, dossier_moteur, commit[:12], superficiel)


def adaptateur_de_base(texte: str, versions: dict[str, set[str]]) -> str | None:
    """L'adaptateur maintenu d'où vient la copie principale : celui dont elle
    porte une version ; adaptée, celui de son langage dont le texte est le
    plus proche du sien ; `None` si aucun maintenu n'a son langage (ADR-0052,
    point 3)."""
    for nom in sorted(versions):
        if texte in versions[nom]:
            return nom
    try:
        langage = str(config.lire_toml(texte).get("language") or "")
    except tomllib.TOMLDecodeError:
        return None
    candidats = {}
    for p in sorted(ADAPTATEURS.glob("*.toml")):
        maintenu = p.read_text(encoding="utf-8")
        if langage and str(tomllib.loads(maintenu).get("language") or "") == langage:
            candidats[p.stem] = maintenu
    if not candidats:
        return None
    lignes = texte.splitlines()
    return max(candidats, key=lambda nom: difflib.SequenceMatcher(None, lignes, candidats[nom].splitlines()).ratio())


def rafraichir_copie(cible: Path, chemin: str, base: str | None, connus: AdaptateursConnus) -> list[str]:
    """Une copie d'adaptateur que le projet a déjà, à la mise à jour : non
    adaptée, elle prend l'adaptateur maintenu de cette version ; adaptée, elle
    se garde, et l'installeur dit quand son adaptateur maintenu a changé
    depuis le moteur installé (ADR-0052)."""
    p = cible / chemin
    maintenu = ADAPTATEURS / f"{base}.toml" if base else None
    if maintenu is None or not maintenu.is_file():
        return [trad("{nom} existe : conservé (comparer au gabarit à la main si besoin)", nom=chemin)]
    texte, nouveau = p.read_text(encoding="utf-8"), maintenu.read_text(encoding="utf-8")
    if texte == nouveau:
        return []
    if texte in connus.versions.get(base, ()):
        outils.ecrire(p, nouveau)
        return [trad("{nom} rafraîchi depuis l'adaptateur maintenu {base}, que le projet n'avait pas adapté : un "
                     "changement protégé, à approuver", nom=chemin, base=base)]
    source = f"{connus.moteur}/socle/adapters/{base}.toml"
    if base not in connus.installes:
        # Un `git diff` ne montrerait rien d'un fichier que le moteur installé
        # n'avait pas (revue du lot d'ADR-0052, constat 4).
        return [trad("!! {nom} : conservé ; l'adaptateur maintenu {base} n'était pas dans le moteur installé : le "
                     "comparer à la copie (`diff {nom} {source}`), et proposer à l'humain, par une demande, ce "
                     "qu'il faut en reprendre", nom=chemin, base=base, source=source)]
    if connus.installes[base] != nouveau:
        # Depuis le commit d'avant la mise à jour : la commande montre encore
        # ce qui a changé une fois la mise à jour commitée.
        voir = f"git diff {connus.commit} -- {source}" if connus.commit else f"diff {chemin} {source}"
        return [trad("!! {nom} adapté par le projet : conservé ; l'adaptateur maintenu {base} a changé depuis le "
                     "moteur installé : proposer à l'humain, par une demande, d'y reporter ses corrections (ce qui "
                     "a changé : `{voir}`)", nom=chemin, base=base, voir=voir)]
    return [trad("{nom} adapté par le projet : conservé ; l'adaptateur maintenu {base} n'a pas changé",
                 nom=chemin, base=base)]


def _balayage_planifie(cible: Path, texte_adaptateur: str, autres: list[str] = ()) -> tuple[bool, str]:
    """(poser, ce qu'en dit le journal) : le workflow de mutation se pose
    quand un adaptateur déclare un balayage, sauf si un workflow du projet
    le lance déjà ; celui du socle, déjà posé, se met à jour."""
    caps = [c for x in (texte_adaptateur, *autres)
            if "command" in (c := tomllib.loads(x).get("capabilities", {}).get("mutation", {}))]
    if not caps:
        return False, ""
    if copie_publique.declaree(config.Projet.charger(cible)):
        return False, trad("balayage de mutation non planifié : dans un projet à copie publique, il prendrait des "
                           "heures de minutes privées")
    flux = sorted(str(p.relative_to(cible)).replace(os.sep, "/") for p in (cible / ".github/workflows").glob("*")
                  if p.is_file()) if (cible / ".github/workflows").is_dir() else []
    if mutation.WORKFLOW in flux:
        return True, ""
    # Un workflow du projet qui lance l'outil d'un seul langage ne balaie pas
    # les autres : celui du socle se pose tant qu'un outil n'a pas le sien.
    autres = [mutation.workflow_de_balayage(c, flux, lambda f: outils.lire_a(cible, None, f), sauf_le_sien=True)
              for c in caps]
    autre = autres[0] if all(autres) else None
    if autre:
        return False, (trad("balayage de mutation : `{autre}` le lance déjà, le socle n'en pose pas un second "
                            "; la CI vérifie qu'il tourne encore", autre=autre))
    return True, trad("balayage de mutation hebdomadaire posé : {workflow}", workflow=mutation.WORKFLOW)


def declarer_tiers(texte: str, chemins: list[str]) -> str:
    """Les garde-fous, avec ces chemins tiers ajoutés à leur liste."""
    actuels = (tomllib.loads(texte).get("thirdparty") or {}).get("paths", [])
    manquants = [c for c in chemins if c not in actuels]
    if not manquants:
        return texte
    liste = json.dumps(list(actuels) + manquants)
    if re.search(r"(?m)^\[thirdparty\]\s*$", texte):
        return re.sub(r"(?ms)^(\[thirdparty\]\s*$.*?^paths\s*=\s*)\[[^\]]*\]", lambda m: m.group(1) + liste,
                      texte, count=1)
    return texte.rstrip("\n") + "\n\n[thirdparty]\n" + f"paths = {liste}\n"


def lire_plafonds(fichier: Path) -> dict[str, dict]:
    """Des plafonds de mutation déjà mesurés, à reprendre à l'installation :
    la table `[mutation.caps]` d'un fichier TOML, chaque module avec son
    `max` entier et, s'il en a une, sa raison (B-0009). Une erreur dit ce qui
    ne va pas, avant que rien ne s'écrive."""
    try:
        caps = tomllib.loads(fichier.read_text(encoding="utf-8")).get("mutation", {}).get("caps", {})
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise ValueError(trad("{fichier} illisible : {erreur}", fichier=fichier, erreur=e)) from e
    if not caps:
        raise ValueError(trad("{fichier} n'a aucune table `[mutation.caps]`", fichier=fichier))
    res = {}
    for module, c in caps.items():
        maxi = c.get("max") if isinstance(c, dict) else None
        if not isinstance(maxi, int) or isinstance(maxi, bool) or maxi < 0:
            raise ValueError(trad("{fichier} : le plafond de « {module} » n'est pas un `max` entier positif ou nul",
                                  fichier=fichier, module=module))
        res[module] = {"max": maxi, "reason": str(c.get("reason", "")).strip()}
    return res


def garde_fous_initiaux(cible: Path, texte_adaptateur: str, ch: config.Chemins = config.FORMAT_ACTUEL,
                        lg: str = "fr", plafonds: dict[str, dict] | None = None, source: str = "",
                        autres: list[str] = ()) -> str:
    """Les garde-fous du gabarit, avec chaque module qui porte déjà du code
    posé « à mesurer » au cliquet de mutation : une installation sur un
    projet existant finit verte, et le premier balayage pose les plafonds
    mesurés. Un module dont `plafonds` donne la mesure, faite ailleurs, la
    reprend au lieu d'attendre ce balayage (B-0009)."""
    texte = gabarit("guardrails.toml", lg)
    # Chaque adaptateur pose les modules de son langage (ADR-0051, point 5).
    modules = modules_a_mesurer(cible, [texte_adaptateur, *autres])
    if not modules:
        return texte
    plafonds = plafonds or {}

    def entree(m: str) -> str:
        cle = json.dumps(m, ensure_ascii=False)
        if m not in plafonds:
            return f"{cle} = {{ pending = true }}\n"
        raison = plafonds[m]["reason"] or trad("repris de {source} à l'installation", source=source)
        return f"{cle} = {{ max = {plafonds[m]['max']}, reason = {json.dumps(raison, ensure_ascii=False)} }}\n"

    exemple = '# "src/lib.rs" = { max = 0 }\n'
    return texte.replace(exemple, exemple + "".join(entree(m) for m in sorted(modules)), 1)


def nom_de_l_humain(cible: Path, donne: str = "") -> str:
    """Le nom qui signe les réponses que l'agent relaie : celui que l'humain
    donne (`--human`), sinon son nom git. En session cloud, l'identité git du
    conteneur est celle de l'agent (« Claude »), pas celle de l'humain : elle
    ne se prend pas (B-0094)."""
    from socle import hooks

    if donne.strip():
        return donne.strip()
    if os.environ.get(hooks.SESSION_CLOUD) == "true":
        return ""
    return outils.git(cible, "config", "user.name", check=False).strip()


def politique_nom(texte: str, nom: str) -> str:
    """La politique d'un projet neuf, avec le nom de l'humain qui l'installe :
    il signe les réponses que l'agent relaie. Sans nom, la ligne
    reste en commentaire."""
    if not nom:
        return texte
    return re.sub(r'(?m)^# name = "[^"\n]*"$', lambda m: f"name = {json.dumps(nom, ensure_ascii=False)}", texte,
                  count=1)


def politique_langue(texte: str, lg: str) -> str:
    """La politique du gabarit, avec la langue de la mémoire choisie à
    l'installation au lieu de son exemple en commentaire."""
    return texte.replace('# [memory]\n# language = "fr"\n', f'[memory]\nlanguage = "{lg}"\n', 1)


def diff_politique(cible: Path, modele: str | None = None) -> list[str]:
    """Ce qui sépare la politique du projet de celle du gabarit de cette
    version : affiché à la mise à jour, jamais appliqué. La politique est à
    l'humain. `modele` : le texte d'un autre gabarit de la politique, dans la
    langue du projet, au lieu de celui de cette version (celui de la copie du
    moteur remplacée, `politique_d_avant`)."""
    import difflib

    p = cible / config.FORMAT_ACTUEL.politique
    if not p.is_file():
        return []
    # Le gabarit tel que l'installeur le poserait pour ce projet : dans sa
    # langue, qu'il écrit dans la politique.
    projet = config.Projet.charger(cible)
    lg = langue.du_projet(projet)
    gab = gabarit("policy.toml", lg) if modele is None else modele
    gab = politique_langue(gab, lg) if lg != "fr" else gab
    # Le nom de l'humain, que l'installeur y a écrit, n'est pas un écart.
    gab = politique_nom(gab, str(projet.pol("human", "name", defaut="") or ""))
    lignes, gab = p.read_text(encoding="utf-8").splitlines(), gab.splitlines()
    return list(difflib.unified_diff(lignes, gab, trad("politique du projet"), trad("gabarit de cette version"),
                                     lineterm=""))


def _gabarit_de_politique(cible: Path, dossier_moteur: str, lg: str) -> str:
    """Le chemin, sous le dossier du moteur, du gabarit de la politique dans
    la langue `lg`, comme `gabarit` le choisit : sa version traduite si le
    moteur en a une, sinon le français."""
    traduit = f"{dossier_moteur}/socle/templates/policy.{lg}.toml"
    return traduit if lg != "fr" and (cible / traduit).is_file() else f"{dossier_moteur}/socle/templates/policy.toml"


def politique_d_avant(cible: Path, dossier_moteur: str) -> str | None:
    """Le gabarit de la politique de la copie du moteur du dernier commit,
    dans la langue du projet s'il en a une version, lu par git comme ses
    notes de version (`notes_deja_lues`) : quand l'installeur compare la
    politique, la copie nouvelle est déjà dans l'arbre. None sans commit, ou
    sans gabarit commité sous `dossier_moteur`."""
    commit = outils.git(cible, "rev-parse", "--verify", "-q", "HEAD", check=False).strip()
    if not commit:
        return None
    lg = langue.du_projet(config.Projet.charger(cible))
    noms = dict.fromkeys([f"policy.{lg}.toml"] * (lg != "fr") + ["policy.toml"])
    for nom in noms:
        chemin = f"{dossier_moteur}/socle/templates/{nom}"
        if outils.git(cible, "ls-tree", "--name-only", commit, "--", chemin, check=False).strip():
            return outils.git(cible, "show", f"{commit}:{chemin}", check=False)
    return None


def politique_de_la_copie(texte: str, depot: str, motifs: list[str]) -> str:
    """La politique, avec la copie publique que l'humain choisit : sa section
    récrite, ou ajoutée à la fin ; rien d'autre n'y change."""
    m = re.search(rf"(?m)^\[{copie_publique.SECTION}\][ \t]*$", texte)
    avant, apres = texte, ""
    if m:
        suivante = re.search(r"(?m)^\[", texte[m.end():])
        avant, apres = texte[:m.start()], texte[m.end() + suivante.start():] if suivante else ""
    commentaire = trad("# La copie publique du code, où tourne la CI (la référence, « La copie publique du\n"
                       "# code ») : le dépôt qui la reçoit, et ce qui a le droit d'y partir.")
    lignes = [f"[{copie_publique.SECTION}]", *commentaire.splitlines(), f"repo = {json.dumps(depot)}", "paths = [",
              *(f"  {json.dumps(m_, ensure_ascii=False)}," for m_ in motifs), "]"]
    return avant.rstrip("\n") + "\n\n" + "\n".join(lignes) + "\n" + (f"\n{apres}" if apres else "")


def refus_de_la_copie(cible: Path, depot: str, motifs: list[str]) -> str | None:
    """Pourquoi cette copie publique ne se déclare pas ; `None` si rien ne
    s'y oppose. Se demande avant que rien ne s'écrive."""
    projet = config.Projet.charger(cible)
    projet.politique = {**projet.politique, copie_publique.SECTION: {"repo": depot, "paths": motifs}}
    fautes = copie_publique.fautes(projet, outils.fichiers_courants(cible) if outils.est_depot(cible) else [])
    return trad("copie publique : {fautes}", fautes=" ; ".join(fautes)) if fautes else None


def lignes_changees(ecart: list[str]) -> list[str]:
    """Les lignes changées d'un diff unifié, avec leur signe : sans ses deux
    lignes d'en-tête, ses repères de bloc ni son contexte."""
    return [l for l in ecart[2:] if l.startswith(("+", "-"))]


def ecart_deja_montre(ecart: list[str], avant: list[str] | None) -> bool:
    """Chaque ligne changée de l'écart `ecart` de la politique au gabarit de
    cette version figurait déjà dans son écart `avant` au gabarit de la
    copie du moteur remplacée : la mise à jour précédente l'a montré, ce
    sont les lignes que l'humain a écrites exprès. Faux sans écart d'avant
    lisible (`None`)."""
    return bool(ecart) and avant is not None and set(lignes_changees(ecart)) <= set(lignes_changees(avant))


_ENTETE = re.compile(r"^#?\s*\[\[?([\w.]+)\]\]?\s*$")
_CLE = re.compile(r"^(#\s*)?([A-Za-z_][\w-]*)\s*=\s*\S")


def _reglages(texte: str) -> list[tuple[str, str, str]]:
    """Les réglages d'un fichier de garde-fous, écrits ou en commentaire :
    (section, clé, explication), l'explication étant le commentaire qui les
    précède. Les clés entre guillemets (motifs de budget, modules d'un
    plafond) sont des données du projet, pas des réglages."""
    reglages, section, avant_section, courant = [], "", "", []
    for ligne in texte.splitlines():
        brute = ligne.strip()
        entete = _ENTETE.match(brute)
        cle = _CLE.match(brute)
        if entete:
            section, avant_section, courant = entete[1], " ".join(courant), []
        elif cle:
            reglages.append((section, cle[2], " ".join(courant) or avant_section))
            courant = []
        elif brute.startswith("#"):
            courant.append(brute.lstrip("#").strip())
        else:
            courant = []
    return reglages


def reglages_nouveaux(projet: str, modele: str) -> list[tuple[str, str]]:
    """Les réglages du gabarit des garde-fous que le fichier du projet
    n'écrit pas, même en commentaire : (`[section] clé`, ce qu'il fait). Une
    mise à jour garde les garde-fous du projet ; sans ce relevé, l'agent ne
    saurait pas qu'un réglage nouveau existe."""
    connus = {(s, c) for s, c, _ in _reglages(projet)}
    try:
        donnees = tomllib.loads(projet)
    except tomllib.TOMLDecodeError:
        donnees = {}

    def parcourir(table: dict, chemin: str) -> None:
        for cle, valeur in table.items():
            if isinstance(valeur, dict):
                parcourir(valeur, f"{chemin}.{cle}" if chemin else cle)
            elif isinstance(valeur, list) and valeur and all(isinstance(v, dict) for v in valeur):
                for element in valeur:
                    parcourir(element, f"{chemin}.{cle}" if chemin else cle)
            else:
                connus.add((chemin, cle))

    parcourir(donnees, "")
    nouveaux, vus = [], set()
    for section, cle, explication in _reglages(modele):
        if (section, cle) in connus or (section, cle) in vus:
            continue
        vus.add((section, cle))
        nouveaux.append((f"[{section}] {cle}" if section else cle, explication))
    return nouveaux


def alerte_chantier_actif(cible: Path) -> list[str]:
    """Un budget du chantier actif que les garde-fous gardés d'un projet
    installé avant mettent au-dessus de sa part de la sortie du démarrage
    (ADR-0071) : à son budget, le chantier actif y serait coupé à chaque
    session. La mise à jour ne réécrit pas les garde-fous du projet ; elle le
    dit, avec la valeur qui tient, comme l'état à chaque démarrage."""
    from socle import state as etat

    return etat.alerte_budget_actif(config.Projet.charger(cible))


def _refus_cible(cible: Path) -> str | None:
    """Pourquoi le socle ne s'installe pas là, ou `None`."""
    if not outils.est_depot(cible):
        return trad("{cible} n'est pas un dépôt git", cible=cible)
    haut = outils.git(cible, "rev-parse", "--show-toplevel", check=False).strip()
    if haut and Path(haut).resolve() != cible.resolve():
        # Les hooks git (core.hooksPath) et le workflow de CI ne se lisent
        # qu'à la racine du dépôt : posés plus bas, ils ne tireraient pas.
        return trad("{cible} n'est pas la racine du dépôt git ({haut}) ; le socle s'installe à la racine",
                    cible=cible, haut=haut)
    # Une mémoire privée que ce moteur ne lit plus : la mise à jour la ferait
    # disparaître de l'état et des contrôles. Rien n'est posé (ADR-0178).
    from socle import private as prive

    garde = prive.modes_retires(config.Projet.charger(cible)) if (cible / config.FORMAT_ACTUEL.politique).is_file() \
        else None
    return prive.dire_les_modes_retires(garde) if garde else None


# Les notes de version du moteur, dans son dossier `socle`, comme le guide :
# une entrée par changement qui touche un projet installé, sous un titre qui
# porte son identifiant, la date du changement et une lettre (ADR-0078).
NOTES = "CHANGES.md"
TITRE_DE_NOTE = re.compile(r"^## (?P<id>\d{4}-\d{2}-\d{2}-[a-z]) — (?P<titre>\S.*?)\s*$")
# La version qui a publié les entrées qui suivent, ou celles qui attendent la
# prochaine (ADR-0164) : un titre de niveau 1.
TITRE_DE_VERSION = re.compile(r"^# (?:(?P<version>\d+\.\d+\.\d+) — (?P<date>\d{4}-\d{2}-\d{2})|À venir|Unreleased)\s*$")
# Le paragraphe d'une entrée qui dit ce que l'agent du projet doit faire, et
# les deux seules formes qui ne demandent rien : « rien. », le paragraphe
# entier, ou « rien ; » suivi d'une précision (« nothing » en anglais).
# « rien. » suivi d'une consigne, « rien, sauf si … », « rien dans un
# projet dont … » ou une action demandent quelque chose : dans le doute,
# l'entrée s'imprime en entier (B-0324).
A_FAIRE = re.compile(r"^(?:À faire[   ]?:|To do:)[   ]*(?P<suite>.*)$", re.MULTILINE)
RIEN_A_FAIRE = re.compile(r"(?:rien|nothing)(?:\.$|[   ]?;)")


def fichier_des_notes(paquet: Path, lg: str = "fr") -> Path:
    """Les notes de version du moteur `paquet` (son dossier `socle`) dans la
    langue `lg` quand il en a une version (`CHANGES.en.md`), sinon en
    français."""
    traduit = paquet / f"CHANGES.{lg}.md"
    return traduit if traduit.is_file() else paquet / NOTES


def entrees_des_notes(texte: str) -> list[tuple[str, str]]:
    """Les entrées des notes de version, dans l'ordre du texte : leur
    identifiant, et leur texte entier, titre compris. Un titre de niveau 2
    qui n'a pas la forme d'une entrée clôt la précédente sans en être une ;
    un titre de version aussi."""
    entrees: list[tuple[str, list[str]]] = []
    courante = None
    for ligne in texte.splitlines():
        if ligne.startswith("## "):
            m = TITRE_DE_NOTE.match(ligne)
            courante = (m.group("id"), [ligne]) if m else None
            if courante:
                entrees.append(courante)
        elif TITRE_DE_VERSION.match(ligne):
            courante = None
        elif courante:
            courante[1].append(ligne)
    return [(ident, "\n".join(lignes).strip()) for ident, lignes in entrees]


def identifiants_des_notes(paquet: Path) -> set[str]:
    """Les identifiants des notes de version du moteur `paquet`, dans l'une
    et l'autre langue ; vide s'il n'en a pas."""
    return {ident for f in paquet.glob("CHANGES*.md") if f.is_file()
            for ident, _ in entrees_des_notes(f.read_text(encoding="utf-8", errors="replace"))}


def notes_deja_lues(cible: Path, dossier_moteur: str) -> set[str]:
    """Les identifiants des notes de version de la copie du moteur que le
    projet a, lus dans le dernier commit, comme l'historique des adaptateurs
    (ADR-0052) : relancé avant le commit d'une mise à jour, l'installeur
    trouve déjà dans l'arbre la copie nouvelle, et ses notes s'y perdaient
    (B-0225). Dans l'arbre quand le dépôt n'a pas de commit, ou que le
    dernier n'a pas de copie du moteur."""
    paquet = f"{dossier_moteur}/socle"
    commit = outils.git(cible, "rev-parse", "--verify", "-q", "HEAD", check=False).strip()
    chemins = [c for c in outils.git(cible, "ls-tree", "-z", "--name-only", commit, "--", f"{paquet}/",
                                     check=False).split("\0") if c] if commit else []
    if not chemins:
        return identifiants_des_notes(cible / paquet)
    # Une copie commitée sans notes, d'avant ADR-0078, n'en a lu aucune.
    return {ident for c in chemins if fnmatch.fnmatch(Path(c).name, "CHANGES*.md")
            for ident, _ in entrees_des_notes(outils.git(cible, "show", f"{commit}:{c}", check=False))}


def derniere_note(identifiants) -> str | None:
    """La plus récente des notes de version `identifiants` : la date, puis
    la lettre, comme leur ordre dans les notes ; `None` sans note."""
    return max(identifiants, default=None)


def note_dite(identifiant: str | None) -> str:
    """La dernière note d'une copie du moteur, telle que l'installeur et
    l'état la disent (B-0435)."""
    return (trad("dernière note {note}", note=identifiant) if identifiant
            else trad("sans notes de version"))


def ligne_de_mise_a_jour(avant: str, lues: set[str] | None, paquet: Path) -> str:
    """La ligne qui dit la mise à jour du moteur : sa version d'avant et
    la nouvelle, puis, quand le projet a une copie du moteur (`lues`, ses
    notes d'avant, n'est pas `None`), la dernière note de version de chaque
    copie, celle d'avant et celle de `paquet`, le dossier `socle` de la
    nouvelle : toutes les copies d'avant les versions numérotées (ADR-0164) se
    disent de la même version, que seule leur dernière note distingue
    (B-0435)."""
    if lues is None:
        return trad("mise à jour : moteur {avant} → {version}", avant=avant, version=VERSION)
    nouvelle = derniere_note(identifiants_des_notes(paquet))
    return trad("mise à jour : moteur {avant} ({note_avant}) → {version} ({note})", avant=avant, version=VERSION,
                note_avant=note_dite(derniere_note(lues)), note=note_dite(nouvelle))


def notes_nouvelles(deja: set[str], paquet: Path, lg: str = "fr") -> list[tuple[str, str]]:
    """Les entrées des notes de version du moteur `paquet`, dans la langue
    `lg`, que `deja` ne nomme pas : ce que la copie nouvelle du moteur a en
    plus de celle qu'elle remplace."""
    f = fichier_des_notes(paquet, lg)
    if not f.is_file():
        return []
    return [(ident, texte) for ident, texte in entrees_des_notes(f.read_text(encoding="utf-8"))
            if ident not in deja]


def ne_demande_rien(entree: str) -> bool:
    """L'entrée des notes de version `entree` ne demande rien à l'agent du
    projet : son paragraphe « À faire » (« To do ») est « rien. » en entier,
    ou commence par « rien ; » (« nothing. », « nothing; »). Sans ce
    paragraphe, ou sous toute autre forme, « rien. » suivi d'une consigne
    compris, elle demande quelque chose."""
    m = A_FAIRE.search(entree)
    if not m:
        return False
    paragraphe = " ".join(entree[m.start("suite"):].split("\n\n", 1)[0].split())
    return bool(RIEN_A_FAIRE.match(paragraphe))


def date_de_la_copie(cible: Path, dossier_moteur: str) -> str | None:
    """Le jour (`AAAA-MM-JJ`) du dernier commit qui a changé la copie du
    moteur que le projet a ; None sans commit qui la porte, ou quand ce
    commit est la limite d'un clone superficiel, que git voit ajouter tous
    ses fichiers : sa date suivrait celle de la copie (B-0361)."""
    ligne = outils.git(cible, "log", "-1", "--format=%H %cs", "HEAD", "--", f"{dossier_moteur}/socle",
                       check=False).strip()
    m = re.fullmatch(r"(?P<sha>[0-9a-f]{40,64}) (?P<jour>\d{4}-\d{2}-\d{2})", ligne)
    if not m:
        return None
    limites = cible / outils.git(cible, "rev-parse", "--git-path", "shallow", check=False).strip()
    if limites.is_file() and m["sha"] in limites.read_text(encoding="utf-8").split():
        return None
    return m["jour"]


def texte_des_notes(notes: list[tuple[str, str]], fichier: str, toutes: bool, depuis: str | None = None) -> str:
    """Les notes de version qu'une mise à jour apporte, telles que
    l'installeur les imprime : une ligne qui dit quoi en faire, puis entière
    chaque entrée qui demande quelque chose ; de celles qui ne demandent rien
    (`ne_demande_rien`), le titre seul, sous une ligne qui dit combien elles
    sont et le fichier où les lire. `toutes` : la copie remplacée n'avait pas
    de notes ; `depuis`, alors, le jour de son dernier commit : une entrée
    datée d'avant décrit ce que le projet a déjà, et n'a que son titre, sous
    une ligne qui les compte (B-0361)."""
    if toutes:
        tete = trad("Notes de version : la copie du moteur remplacée n'en avait pas ; voici toutes leurs entrées "
                    "({n}), dans `{fichier}`, dont certaines décrivent ce que le projet a déjà : leur date le dit, à "
                    "comparer à celle de sa mise à jour précédente. Les lire, et faire ce que chacune demande :",
                    n=len(notes), fichier=fichier)
    else:
        tete = trad("Notes de version : ce que cette mise à jour change pour le projet, {n} entrée(s) que la copie "
                    "du moteur remplacée n'avait pas, dans `{fichier}`. Les lire, et faire ce que chacune demande :",
                    n=len(notes), fichier=fichier)
    anciennes = [texte.splitlines()[0] for ident, texte in notes if toutes and depuis and ident[:10] < depuis]
    recentes = [texte for ident, texte in notes if not (toutes and depuis and ident[:10] < depuis)]
    blocs = [tete, *(texte for texte in recentes if not ne_demande_rien(texte))]
    titres = [texte.splitlines()[0] for texte in recentes if ne_demande_rien(texte)]
    if titres:
        blocs.append("\n".join([trad("{n} entrée(s) ne demandent rien (« À faire : rien ») : leur titre seul, et "
                                     "leur texte dans `{fichier}`, à lire au besoin :", n=len(titres),
                                     fichier=fichier), *titres]))
    if anciennes:
        blocs.append("\n".join([trad("{n} entrée(s) datées d'avant le {jour}, jour du dernier commit de la copie "
                                     "remplacée, décrivent ce que le projet a déjà : leur titre seul, et leur texte "
                                     "dans `{fichier}`, à lire au besoin :", n=len(anciennes), jour=depuis,
                                     fichier=fichier), *anciennes]))
    return "\n\n".join(blocs)


def _poser_moteur(cible: Path, mode: str, source: Path, ch: config.Chemins,
                  ancien: dict | None = None) -> tuple[str, list[str], bool]:
    """Le moteur, remplacé en bloc, et son verrou ; rend le dossier du moteur,
    ce qu'il dit, et s'il a recopié le moteur. `ancien` : le verrou d'avant
    ce passage."""
    journal = []
    copie = False
    # 1. Le moteur, remplacé en bloc.
    if mode == config.MODE_AMONT:
        dossier_moteur = str(source.relative_to(cible)) if source.is_relative_to(cible) else "engine"
    else:
        dossier_moteur = ch.moteur
        dest = cible / dossier_moteur / "socle"
        if dest.exists() and dest.resolve() == (source / "socle").resolve():
            # Lancé depuis le projet lui-même : la source est la destination,
            # et la supprimer avant la copie effaçait le moteur.
            journal.append(trad("moteur déjà en place dans {dossier_moteur}/socle (installeur lancé depuis le "
                                "projet) : conservé ; pour une autre version, lancer l'installeur depuis le "
                                "clone du socle", dossier_moteur=dossier_moteur))
        else:
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(source / "socle", dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".*"))
            copie = True
            journal.append(trad("moteur {version} copié dans {dossier_moteur}/socle", version=VERSION,
                                dossier_moteur=dossier_moteur))
    # Le message du lanceur sous un Python trop ancien s'écrit avant que le
    # moteur ne se charge : il prend la langue du projet ici.
    outils.ecrire(cible / config.LANCEUR, gabarit("launcher.py").replace(PYTHON_ANCIEN, trad(PYTHON_ANCIEN)),
                  executable=True)

    # 2. Le verrou et son empreinte. En mode amont, le moteur est la source :
    # une empreinte figée y changerait à chaque modification du moteur, et
    # ferait de chacune un changement de fichier protégé.
    if mode == config.MODE_AMONT:
        outils.ecrire(cible / ch.lock, (
            trad("# Verrou du moteur — écrit par l'installeur, jamais à la main.\n"
                 "# Mode amont : ce dépôt fabrique le moteur, dont l'empreinte n'est pas figée ici.\n")
            + f'mode = "{mode}"\n'
            f'engine_dir = "{dossier_moteur}"\n'
            f"format = {config.FORMAT}\n"
        ))
        journal.append(trad("verrou en mode amont : le moteur est la source, sous {dossier_moteur}/socle",
                            dossier_moteur=dossier_moteur))
    else:
        calculee, n = empreinte.calculer(cible, dossier_moteur)
        # L'empreinte du moteur que ce passage a copié, ou qu'un passage
        # précédent a copié, s'il n'a pas changé depuis : un passage lancé
        # depuis le projet garde le moteur tel quel et en recalcule
        # l'empreinte, ce qui n'en fait pas celui d'une mise à jour
        # (ADR-0077).
        copiee = calculee if copie else (ancien or {}).get("copied")
        ligne_copie = f'copied = "{calculee}"\n' if copiee == calculee else ""
        outils.ecrire(cible / ch.lock, (
            trad("# Verrou du moteur — écrit par l'installeur, jamais à la main.\n"
                 "# La CI recalcule l'empreinte ; un moteur altéré dans le projet fait échouer "
                 "`moteur.empreinte`.\n")
            + f'version = "{VERSION}"\n'
            f'mode = "{mode}"\n'
            f'engine_dir = "{dossier_moteur}"\n'
            f'fingerprint = "{calculee}"\n'
            + ligne_copie
            + f"files = {n}\n"
            f"format = {config.FORMAT}\n"
        ))
        journal.append(trad("verrou : {empreinte} sur {n} fichiers", empreinte=empreinte.courte(calculee), n=n))

    return dossier_moteur, journal, copie


def _empreintes_protegees(cible: Path) -> dict[str, str]:
    """Les fichiers protégés de l'arbre et l'empreinte de chacun, hors du
    verrou, des réponses humaines et de ce que l'empreinte du moteur couvre
    (le moteur et son lanceur)."""
    from socle import memory as memoire

    projet = config.Projet.charger(cible)
    paquet = projet.dossier_moteur + "/socle/"
    hors = {projet.chemins.lock, config.LANCEUR}
    return {c: empreinte.fichier(cible / c)
            for c in outils.filtrer(outils.fichiers_courants(cible), projet.chemins_proteges())
            if not c.startswith(paquet) and c not in hors and not memoire.est_reponse(c)}


def _etat_des_proteges(cible: Path) -> tuple[dict[str, str], set[str]]:
    """Avant le passage de l'installeur : l'empreinte de chaque fichier
    protégé, et ceux qui ont déjà changé depuis la base (sans commit, tous)."""
    empreintes = _empreintes_protegees(cible)
    base = outils.base_de_travail(cible) or ("HEAD" if outils.a_des_commits(cible) else None)
    return empreintes, set(outils.fichiers_changes(cible, base)) if base else set(empreintes)


def _consigner_installes(cible: Path, avant: tuple[dict[str, str], set[str]], ancien: dict,
                         sauf: frozenset[str] = frozenset()) -> None:
    """Consigne au verrou, sous `[installed]`, les fichiers protégés que ce
    passage a posés hors du moteur, avec leur empreinte : la fin de tour les
    reconnaît comme ceux de la mise à jour tant qu'ils l'ont (ADR-0077). Un
    fichier n'y entre que si ce passage l'a changé et qu'il était, avant
    lui, tel que la base ou un passage précédent l'avait laissé : changé par
    l'agent avant, il n'y entre pas, même fusionné ensuite. L'entrée d'un
    passage précédent reste tant qu'elle vaut. Ceux de `sauf`, qu'une demande
    validée couvre déjà (ADR-0127), gardent leur entrée d'avant telle quelle,
    ou n'en ont pas : le verrou n'en change pas. Périmée, elle ne fait rien
    reconnaître."""
    empreintes, changes_avant = avant
    anciens = ancien.get("installed") if isinstance(ancien.get("installed"), dict) else {}
    installes = {c: h for c, h in _empreintes_protegees(cible).items()
                 if c not in sauf and (anciens.get(c) == h or (empreintes.get(c) != h and (
                     c not in changes_avant or empreintes.get(c) == anciens.get(c))))}
    installes |= {c: anciens[c] for c in sauf if isinstance(anciens.get(c), str)}
    installes = dict(sorted(installes.items()))
    if not installes:
        return
    p = cible / config.FORMAT_ACTUEL.lock
    lignes = [trad("# Les fichiers protégés que l'installeur a posés hors du moteur, et l'empreinte de chacun : "
                   "tant qu'ils l'ont, la fin de tour les compte à la mise à jour."), "[installed]"]
    lignes += [f"{json.dumps(c, ensure_ascii=False)} = {json.dumps(h)}" for c, h in installes.items()]
    outils.ecrire(p, p.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + "\n".join(lignes) + "\n")


def _poser_configuration(cible: Path, texte_adaptateur: str, ancien: dict,
                         langue_memoire: str | None, ch: config.Chemins,
                         plafonds: dict[str, dict] | None = None, source: str = "",
                         humain: str = "", autres: list[tuple[str, str]] = (),
                         connus: AdaptateursConnus | None = None,
                         remplacer: tuple[str, str] | None = None,
                         publique: tuple[str, list[str]] | None = None) -> tuple[str, list[str]]:
    """La politique, les adaptateurs et les garde-fous, posés s'ils manquent ;
    rend la langue de la mémoire. `autres` : (nom, texte) des adaptateurs des
    autres langages, posés dans `.socle/adapters/` (ADR-0051). `remplacer` :
    (texte, demande) qui remplace le principal en place, sur cette demande
    validée (ADR-0127). `connus` : à la
    mise à jour, ce que le projet a porté des adaptateurs maintenus ; une copie
    qu'il n'a pas adaptée s'en rafraîchit (ADR-0052). `publique` : le dépôt et
    les motifs d'une copie publique, que l'humain demande (ADR-0181)."""
    journal = []
    neuf = not (cible / ch.politique).is_file()
    politique = gabarit("policy.toml", langue_memoire if langue_memoire and neuf else "fr")
    if langue_memoire and not (cible / ch.politique).is_file():
        politique = politique_langue(politique, langue_memoire)
    if neuf:
        politique = politique_nom(politique, nom_de_l_humain(cible, humain))
    # La langue de la mémoire : celle choisie ici pour un projet neuf, sinon
    # celle que sa politique dit déjà.
    lg = langue_memoire if langue_memoire and not (cible / ch.politique).is_file() else (
        langue.du_projet(config.Projet.charger(cible)) if (cible / ch.politique).is_file() else "fr")
    if ancien and (cible / ch.politique).is_file():
        ecart = diff_politique(cible)
        # Un écart que la mise à jour précédente a déjà montré, les lignes
        # que l'humain a écrites exprès, ne se redit qu'en une ligne (B-0195).
        dossier = str(ancien.get("engine_dir") or ch.moteur)
        modele = politique_d_avant(cible, dossier) if ecart else None
        if ecart_deja_montre(ecart, None if modele is None else diff_politique(cible, modele)):
            journal.append(trad("la politique du projet diffère du gabarit de cette version de {n} ligne(s), toutes "
                                "déjà dans son écart au gabarit de la copie du moteur remplacée, montré à la mise à "
                                "jour précédente : rien de nouveau, rien n'est écrit. Pour le revoir en entier : `git "
                                "diff --no-index {politique} {gabarit}` (le nom de l'humain et la langue, que "
                                "l'installeur y a écrits, s'y ajoutent)", n=len(lignes_changees(ecart)),
                                politique=ch.politique, gabarit=_gabarit_de_politique(cible, dossier, lg)))
        elif ecart:
            journal.append(trad("la politique du projet diffère du gabarit de cette version ; rien n'est écrit, "
                                "elle est à l'humain — à relire :\n      {ecart}", ecart="\n      ".join(ecart)))
    for nom, contenu in (
        (ch.politique, politique),
        (ch.adaptateur, texte_adaptateur),
        (ch.garde_fous, garde_fous_initiaux(cible, texte_adaptateur, ch, lg, plafonds, source,
                                            [x for _, x in autres])),
    ):
        p = cible / nom
        if p.is_file() and nom == ch.adaptateur and remplacer:
            outils.ecrire(p, remplacer[0])
            journal.append(trad("{nom} remplacé, sur la demande validée {demande} qui cite son empreinte nouvelle",
                                nom=nom, demande=remplacer[1]))
        elif p.is_file() and nom == ch.adaptateur and connus is not None:
            journal += rafraichir_copie(cible, nom, adaptateur_de_base(p.read_text(encoding="utf-8"),
                                                                       connus.versions), connus)
        elif p.is_file():
            journal.append(trad("{nom} existe : conservé (comparer au gabarit à la main si besoin)", nom=nom))
            if nom == ch.garde_fous and plafonds:
                journal.append(trad("!! plafonds de {source} non repris : les garde-fous existent déjà",
                                    source=source))
            # Le pilote les avait déclarés avant que son moteur nouveau soit commité :
            # l'ancien, qui jugeait la CI, les a pris pour un assouplissement.
            if nom == ch.garde_fous:
                nouveaux = reglages_nouveaux(p.read_text(encoding="utf-8"), gabarit("guardrails.toml", lg))
                if nouveaux:
                    journal.append(trad(
                        "!! réglages du gabarit absents de {nom} ({n}) : à déclarer s'ils servent au projet, une "
                        "fois ce moteur commité (la CI juge avec le moteur commité, et un réglage qu'il ne connaît "
                        "pas compte pour un assouplissement) ; ce qui durcit est libre, un assouplissement attend "
                        "une demande validée :\n      {liste}",
                        nom=nom, n=len(nouveaux),
                        liste="\n      ".join(f"`{cle}` — {quoi}" if quoi else f"`{cle}`"
                                              for cle, quoi in nouveaux)))
                journal += alerte_chantier_actif(cible)
        else:
            outils.ecrire(p, contenu)
            journal.append(trad("{nom} posé", nom=nom))
            if nom == ch.garde_fous and plafonds:
                poses = tomllib.loads(contenu).get("mutation", {}).get("caps", {})
                repris = [m for m in plafonds if "max" in poses.get(m, {})]
                journal.append(trad("plafonds de mutation repris de {source} : {n}", source=source, n=len(repris)))
                ecartes = sorted(set(plafonds) - set(repris))
                if ecartes:
                    journal.append(trad("!! plafonds de {source} écartés, faute d'un module de ce nom qui porte du "
                                        "code : {liste}", source=source, liste=", ".join(ecartes)))
    if publique:
        p = cible / ch.politique
        with messages.dans(lg):
            outils.ecrire(p, politique_de_la_copie(p.read_text(encoding="utf-8"), *publique))
        journal.append(trad("copie publique déclarée dans la politique ({depot}), un changement protégé à approuver ; "
                            "ce qui partirait, à montrer à l'humain : `python3 .socle/socle public-copy files`",
                            depot=publique[0]))
    poses, sortie = _poser_autres_adaptateurs(cible, autres, ch, connus)
    journal += sortie
    gf = cible / ch.garde_fous
    if poses and gf.is_file():
        # Une mise à jour qui ajoute un langage : ses modules entrent « à
        # mesurer » au cliquet, comme ceux d'une installation neuve (revue du
        # lot de B-0095, constat 2). Ajouter un plafond durcit.
        texte = gf.read_text(encoding="utf-8")
        modules = [m for m in modules_a_mesurer(cible, poses)
                   if m not in (tomllib.loads(texte).get("mutation", {}).get("caps", {}) or {})]
        if modules:
            outils.ecrire(gf, ajouter_a_mesurer(texte, modules))
            journal.append(trad("plafonds de mutation : {n} module(s) des adaptateurs ajoutés posé(s) à mesurer",
                                n=len(modules)))
    return lg, journal


def modules_a_mesurer(cible: Path, textes: list[str]) -> list[str]:
    """Les modules qui portent du code, pour chaque adaptateur qui déclare un
    balayage de mutation."""
    fichiers = [f for f in outils.fichiers_courants(cible) if not f.startswith(config.DOSSIER + "/")]
    modules = []
    for x in textes:
        cap = tomllib.loads(x).get("capabilities", {}).get("mutation", {})
        if "command" not in cap:
            continue
        porte = re.compile(cap.get("has_code", r"."))
        modules += [m for m in outils.filtrer(fichiers, cap.get("modules", []), cap.get("modules_exclude", []))
                    if porte.search(outils.lire_a(cible, None, m) or "") and m not in modules]
    return sorted(modules)


def ajouter_a_mesurer(texte: str, modules: list[str]) -> str:
    """Les garde-fous, avec ces modules « à mesurer » sous `[mutation.caps]`,
    la table ajoutée si elle manque."""
    lignes = "".join(f"{json.dumps(m, ensure_ascii=False)} = {{ pending = true }}\n" for m in modules)
    m = re.search(r"(?m)^\[mutation\.caps\]\s*\n", texte)
    if m:
        return texte[:m.end()] + lignes + texte[m.end():]
    return texte.rstrip("\n") + "\n\n[mutation.caps]\n" + lignes


def _poser_autres_adaptateurs(cible: Path, autres: list[tuple[str, str]], ch: config.Chemins,
                              connus: AdaptateursConnus | None = None) -> tuple[list[str], list[str]]:
    """Les adaptateurs des autres langages, `.socle/adapters/<nom>.toml` :
    posés s'ils manquent. À la mise à jour, une copie d'un adaptateur maintenu
    que le projet n'a pas adaptée s'en rafraîchit, et l'humain l'approuve comme
    tout fichier protégé ; une copie adaptée, ou un adaptateur propre au
    projet, se garde (ADR-0052)."""
    journal, poses = [], []
    a_poser = dict(autres)
    for chemin in config.fichiers_adaptateurs(cible, ch.adaptateurs):
        nom = Path(chemin).stem
        if nom not in a_poser and (ADAPTATEURS / f"{nom}.toml").is_file():
            a_poser[nom] = (ADAPTATEURS / f"{nom}.toml").read_text(encoding="utf-8")
    for nom, texte in a_poser.items():
        p = cible / ch.adaptateurs / f"{nom}.toml"
        if not p.is_file():
            outils.ecrire(p, texte)
            poses.append(texte)
            journal.append(trad("{nom} posé", nom=f"{ch.adaptateurs}/{nom}.toml"))
        elif connus is not None:
            journal += rafraichir_copie(cible, f"{ch.adaptateurs}/{nom}.toml", nom, connus)
        else:
            journal.append(trad("{nom} existe : conservé (comparer au gabarit à la main si besoin)",
                                nom=f"{ch.adaptateurs}/{nom}.toml"))
    return poses, journal


def _poser_memoire(cible: Path, lg: str, nom_adaptateur: str, adoption: bool, ch: config.Chemins) -> list[str]:
    """La mémoire initiale : chaque couche absente, et le journal ouvert. À la
    mise à jour aussi : une couche que le moteur nouveau apporte (les
    consignes de l'humain) se pose vide sous son en-tête."""
    journal = []
    jour = date.today().isoformat()
    for nom, lieu in (("canonical.md", ch.canonique), ("active.md", ch.actif), ("directives.md", ch.consignes)):
        p = cible / lieu
        if not p.is_file():
            outils.ecrire(p, gabarit(f"memory/{nom}", lg))
    # Le backlog est un dossier, un fichier par sujet.
    for lieu in (ch.decisions, ch.demandes, ch.backlog):
        d = cible / lieu
        d.mkdir(parents=True, exist_ok=True)
        if not any(d.iterdir()):
            outils.ecrire(d / ".gitkeep", "")
    jdir = cible / ch.journal
    if not jdir.is_dir() or not any(jdir.glob("*.md")):
        from socle import memory as memoire

        ident = memoire.Memoire.charger(cible).prochain_id("J", date=jour)
        outils.ecrire(jdir / f"{jour[:7]}.md", gabarit("memory/journal.md", lg)
                .replace("@@MOIS@@", jour[:7]).replace("@@ID@@", ident).replace("@@VERSION@@", VERSION)
                .replace("@@ADAPTATEUR@@", nom_adaptateur)
                .replace("@@ADOPTION@@", ("" if not adoption else ", in adoption mode" if lg == "en"
                                          else ", en mode adoption")))
        journal.append(trad("mémoire initiale posée, journal ouvert par {ident}", ident=ident))

    return journal


# Le dossier des skills de Claude Code ; un autre agent les lit à ces
# chemins, que les instructions donnent.
SKILLS = ".claude/skills"
# Ceux qu'une version d'avant posait et que le socle n'a plus : la mise à jour
# les retire, avec leurs commandes qui n'existent plus.
SKILLS_RETIRES = ("socle-private-memory",)


def skills_du_socle(lg: str = "fr") -> dict[str, str]:
    """Les skills du socle tels que l'installeur les pose, par leur chemin
    dans le projet, dans la langue de la mémoire."""
    return {f"{SKILLS}/{d.name}/SKILL.md": gabarit(f"skills/{d.name}/SKILL.md", lg)
            for d in sorted(p for p in (MODELES / "skills").iterdir() if p.is_dir())}


def poser_skills(cible: Path, lg: str = "fr") -> list[str]:
    """Les skills du socle, dans la langue de la mémoire : ses procédures
    rares, que l'agent charge sur leur description au lieu de les relire à
    chaque session (ADR-0034). Posés par l'installeur comme les hooks, et
    remplacés à chaque mise à jour, qui retire ceux que le socle n'a plus."""
    noms = []
    for chemin, texte in skills_du_socle(lg).items():
        outils.ecrire(cible / chemin, texte)
        noms.append(chemin.rsplit("/", 2)[-2])
    res = [trad("skills du socle posés dans {dossier} : {noms}", dossier=SKILLS, noms=", ".join(noms))]
    for nom in SKILLS_RETIRES:
        fichier = cible / SKILLS / nom / "SKILL.md"
        if fichier.is_file():
            fichier.unlink()
            if not any(fichier.parent.iterdir()):
                fichier.parent.rmdir()
            res.append(trad("skill retiré, que le socle n'a plus : {chemin}", chemin=f"{SKILLS}/{nom}/SKILL.md"))
    return res


def ignorer_aux_envois(projet: config.Projet) -> str:
    """Les lignes du workflow de CI qui écartent les branches jetables des
    envois ; une pull request qui en part la lance toujours (D-0087). Un
    préfixe n'a aucun caractère de motif (`Projet.branches_jetables`) : `**`
    le prolonge comme `startswith`. Les étiquettes se nomment, faute de quoi
    GitHub ne lancerait plus la CI pour elles."""
    motifs = [p + "**" for p in projet.branches_jetables()]
    if not motifs:
        return ""
    return f"    branches-ignore: [{', '.join(json.dumps(m) for m in motifs)}]\n    tags: [\"**\"]\n"


def envois_juges(projet: config.Projet, principale: str | None) -> str:
    """Les lignes du workflow de CI sous `push:`. Un push n'y est jugé que sur
    la branche par défaut, `principale`, ou pour une étiquette : une branche
    de travail l'est par sa pull request, une fois par push et non deux
    (B-0524). Son nom s'écrit en toutes lettres, GitHub n'admettant pas
    d'expression à cet endroit, et chaque caractère qu'il lirait en motif est
    échappé. Un projet à copie publique n'a pas de travail sous
    `pull_request` : chaque push y reste jugé, comme partout où la branche
    par défaut est inconnue, un nom faux lui retirant sa CI."""
    if principale is None or copie_publique.declaree(projet):
        return ignorer_aux_envois(projet)
    motif = re.sub(r"[*?+!\[\\]", r"\\\g<0>", principale)
    return f"    branches: [{json.dumps(motif, ensure_ascii=False)}]\n    tags: [\"**\"]\n"


# La ligne qu'écrit `envois_juges`, relue dans le workflow en place.
BRANCHE_EN_PLACE = re.compile(r'^  push:\n    branches: \[("(?:[^"\\]|\\.)*")\]$', re.M)


def branche_des_envois(cible: Path, demander: bool = False) -> str | None:
    """La branche par défaut à écrire dans le workflow de CI de `cible` :
    celle que donne l'origine, quand il faut la lui `demander`, puis celle du
    workflow en place, qu'elle a donnée, puis celle que lit git, jamais
    devinée, puis la branche d'un dépôt encore sans commit, qui sera la
    première poussée. `None` quand rien ne la dit. Git répond `main` dès que
    cette branche existe : il n'est cru que s'il tient le nom de l'origine
    (`origin/HEAD`, l'événement d'une CI), ou si le projet n'en a pas."""
    if demander and (nom := outils.branche_par_defaut_de_l_origine(cible)):
        return nom
    m = BRANCHE_EN_PLACE.search((outils.lire_a(cible, None, CI_DU_SOCLE) or "").replace("\r\n", "\n"))
    if m:
        return re.sub(r"\\(.)", r"\1", json.loads(m.group(1)))
    su = (outils.rev_existe(cible, "refs/remotes/origin/HEAD") or outils.branche_de_l_evenement()
          or not outils.git_reussit(cible, "remote", "get-url", "origin"))
    nom = outils.branche_par_defaut(cible) if su else None
    if nom and not outils.branche_par_defaut_devinee(cible):
        return nom.removeprefix("origin/")
    return None if outils.a_des_commits(cible) else outils.branche_courante(cible)


def etapes_de_ci(textes: list[str]) -> str:
    """Les étapes de CI des adaptateurs, l'une après l'autre ; une étape que
    deux adaptateurs déclarent à l'identique ne se répète pas (ADR-0051,
    point 4)."""
    res = []
    for x in textes:
        setup = tomllib.loads(x).get("ci_setup", "")
        for bloc in re.split(r"(?m)^(?=      - )", setup):
            if bloc.strip() and bloc not in res:
                res.append(bloc if bloc.endswith("\n") else bloc + "\n")
    return "".join(res)


CI_DU_SOCLE = ".github/workflows/socle.yml"


def etapes_traduites(textes: list[str]) -> str:
    """Les étapes de CI des adaptateurs `textes`, prêtes à remplacer leur
    marque dans un gabarit de workflow : leurs noms dans la langue des
    messages."""
    setup = noms_d_etapes_traduits(etapes_de_ci(textes))
    return setup.strip("\n") + "\n" if setup.strip() else ""


def workflow_adapte(modele: str, textes: list[str]) -> str:
    """Le gabarit de workflow `modele` rendu pour les adaptateurs `textes` :
    leurs étapes de CI à la place de leur marque, et la machine que nomme le
    `ci_runner` du premier d'entre eux qui en déclare un, le principal
    d'abord. Sans lui, celle du gabarit, la dernière Ubuntu de GitHub, qui
    change de version d'elle-même (B-0531)."""
    machine = next((m for x in textes if (m := tomllib.loads(x).get("ci_runner"))), None)
    if machine:
        modele = modele.replace("    runs-on: ubuntu-latest\n", f"    runs-on: {json.dumps(machine)}\n", 1)
    return modele.replace("@@ETAPES_ADAPTATEUR@@\n", etapes_traduites(textes))


def ci_du_socle(cible: Path, textes: list[str], lg: str = "fr",
                principale: str | None = None) -> tuple[str, str | None]:
    """Le workflow de CI du socle tel que l'installeur le pose dans `cible` :
    les étapes et la machine des adaptateurs `textes`, les envois qu'il juge,
    d'après la branche par défaut `principale` (à défaut, celle que `cible`
    donne sans interroger l'origine), dans la langue de la mémoire ; et le nom
    du travail en place, quand il le garde au lieu du sien (`None` sinon)."""
    projet = config.Projet.charger(cible)
    # Un projet à copie publique n'en joue ici que la moitié (ADR-0181).
    nom = "socle-with-copy.yml" if copie_publique.declaree(projet) else "socle.yml"
    workflow = workflow_adapte(gabarit(nom, lg), textes)
    workflow = workflow.replace("@@ENVOIS@@", envois_juges(projet, principale or branche_des_envois(cible)))
    # Le nom du travail est celui qu'une protection de branche exige : une
    # mise à jour garde celui qui est en place, quelle que soit la langue.
    existant = cible / CI_DU_SOCLE
    avant = outils.nom_du_travail(existant.read_text(encoding="utf-8")) if existant.is_file() else None
    nouveau = outils.nom_du_travail(workflow)
    if avant and nouveau and avant != nouveau:
        return workflow.replace(f"    name: {nouveau}\n", f"    name: {avant}\n", 1), avant
    return workflow, None


def copies_du_socle(cible: Path) -> dict[str, str]:
    """Les copies protégées que l'installeur poserait dans `cible` telle
    qu'elle est, par leur chemin : les skills du socle, ses hooks git et sa
    CI, rendus comme une mise à jour les rendrait (la langue de la mémoire,
    les adaptateurs en place, le nom du travail de CI gardé)."""
    projet = config.Projet.charger(cible)
    lg = langue.du_projet(projet)
    ch = projet.chemins
    textes = [t for c in (ch.adaptateur, *config.fichiers_adaptateurs(cible, ch.adaptateurs))
              if (t := outils.lire_a(cible, None, c)) is not None]
    res = skills_du_socle(lg)
    res.update({f"{config.GIT_HOOKS}/{h.name}": h.read_text(encoding="utf-8")
                for h in sorted((MODELES / "git-hooks").iterdir())})
    with messages.dans(lg):
        res[CI_DU_SOCLE] = ci_du_socle(cible, textes, lg)[0]
    return res


def copies_en_retard(projet: config.Projet) -> list[str]:
    """En mode amont, les copies protégées du projet qui diffèrent de ce que
    l'installeur y poserait, ou qui manquent : le moteur y change sans que
    l'installeur ne repasse, et rien d'autre ne le dirait (B-0218). Rien en
    mode projet, où chaque mise à jour les pose."""
    if projet.mode != config.MODE_AMONT:
        return []
    return [c for c, attendu in copies_du_socle(projet.racine).items()
            if (outils.lire_a(projet.racine, None, c) or "").replace("\r\n", "\n") != attendu]


def _poser_etages(cible: Path, texte_adaptateur: str, dossier_moteur: str, proprietaire: str,
                  balayage: bool, motif: str, ch: config.Chemins, lg: str = "fr",
                  autres: list[tuple[str, str]] = ()) -> list[str]:
    """Les étages d'application : hooks de l'agent, hooks git, CI, balayage
    de mutation, CODEOWNERS, .gitignore. Les workflows sont dans la langue de
    la mémoire."""
    journal = []
    journal += _settings(cible)
    journal += poser_skills(cible, lg)
    for h in (MODELES / "git-hooks").iterdir():
        outils.ecrire(cible / config.GIT_HOOKS / h.name, h.read_text(encoding="utf-8"), executable=True)
    if outils.git(cible, "config", "--get", "core.hooksPath", check=False).strip() in ("", config.GIT_HOOKS):
        outils.git(cible, "config", "core.hooksPath", config.GIT_HOOKS)
        journal.append(trad("hooks git branchés (core.hooksPath)"))
    else:
        journal.append(trad("!! core.hooksPath pointe ailleurs : hooks git NON branchés"))
    textes = [texte_adaptateur, *(x for _, x in autres)]
    principale = branche_des_envois(cible, demander=True)
    workflow, garde = ci_du_socle(cible, textes, lg, principale)
    if copie_publique.declaree(config.Projet.charger(cible)):
        pass  # chaque push y est jugé, quelle que soit la branche par défaut
    elif principale is None:
        journal.append(trad("!! branche par défaut inconnue, l'origine ne la donnant pas : la CI du socle se lance à "
                            "chaque push, deux fois pour une branche qui a sa pull request ; relancer l'installeur "
                            "une fois le dépôt poussé"))
    else:
        journal.append(trad("CI du socle lancée par toute pull request, et au push sur `{branche}`, la branche par "
                            "défaut", branche=principale))
    if garde:
        journal.append(trad("nom du travail de CI gardé : « {nom} », celui qu'une protection de branche exige "
                            "peut-être", nom=garde))
    outils.ecrire(cible / CI_DU_SOCLE, workflow)
    if balayage:
        outils.ecrire(cible / mutation.WORKFLOW, workflow_de_balayage(textes, lg))
    elif copie_publique.declaree(config.Projet.charger(cible)) and (cible / mutation.WORKFLOW).is_file():
        (cible / mutation.WORKFLOW).unlink()
        journal.append(trad("{workflow} retiré", workflow=mutation.WORKFLOW))
    if motif:
        journal.append(motif)
    journal += _codeowners(cible, proprietaire)
    journal += _gitignore(cible)
    journal += _non_ignores(cible, [config.LANCEUR, ch.lock, ch.politique, ch.adaptateur, ch.garde_fous,
                                    *config.fichiers_adaptateurs(cible, ch.adaptateurs),
                                    f"{config.GIT_HOOKS}/pre-commit", ".github/workflows/socle.yml", mutation.WORKFLOW,
                                    ".claude/settings.json", f"{SKILLS}/socle-request/SKILL.md", config.INSTRUCTIONS,
                                    "CLAUDE.md", ch.canonique,
                                    f"{dossier_moteur}/socle/cli.py"])
    return journal


def workflow_de_balayage(textes: list[str], lg: str = "fr") -> str:
    """Le workflow du balayage de mutation que l'installeur pose pour les
    adaptateurs `textes`, le principal d'abord."""
    installations = [i for x in textes
                     if (i := tomllib.loads(x).get("capabilities", {}).get("mutation", {}).get("install", ""))]
    # En bloc littéral : la commande peut porter ce que YAML lirait autrement.
    etape = "".join(f"      - name: {trad('Outil de mutation')}\n        run: |\n          {i}\n"
                    for i in dict.fromkeys(installations))
    return workflow_adapte(gabarit("mutation.yml", lg), textes).replace("@@INSTALLATION@@\n", etape)


def empreinte_du_texte(texte: str) -> str:
    """L'empreinte qu'une demande cite pour un fichier écrit de ce texte, celle
    que `protege.fichiers` calcule sur le fichier."""
    return empreinte.courte("sha256:" + outils.sha256(texte))


def validation_du_remplacement(cible: Path, chemin: str, texte: str):
    """La demande validée sous laquelle le fichier protégé `chemin`, récrit de
    `texte`, passerait `protege.fichiers`, jugé comme à la fin de tour :
    l'arbre de travail contre la base de travail (ADR-0127). `None` sans
    elle, ou dans un dépôt sans commit."""
    from socle import checks_ratchet, context as contexte

    if not outils.a_des_commits(cible):
        return None
    ctx = contexte.Contexte(config.Projet.charger(cible), etage="agent", base=outils.base_de_travail(cible))
    return checks_ratchet.validation_d_un_fichier(ctx, chemin, empreinte_du_texte(texte))


def fichiers_du_remplacement(cible: Path, ch: config.Chemins, lg: str, texte: str,
                             autres: list[str]) -> list[tuple[str, str]]:
    """Chaque fichier protégé que remplacer le principal par `texte`
    changerait, et l'empreinte qu'il aurait : le principal, puis les
    workflows du socle qui s'en génèrent, avec les adaptateurs `autres` en
    place, quand leur texte change (ADR-0127)."""
    generes = {CI_DU_SOCLE: ci_du_socle(cible, [texte, *autres], lg)[0]}
    if _balayage_planifie(cible, texte, autres)[0]:
        generes[mutation.WORKFLOW] = workflow_de_balayage([texte, *autres], lg)
    res = [(ch.adaptateur, empreinte_du_texte(texte))]
    for chemin, contenu in generes.items():
        p = cible / chemin
        if not p.is_file() or p.read_text(encoding="utf-8") != contenu:
            res.append((chemin, empreinte_du_texte(contenu)))
    return res


def installer(cible: Path, adaptateur: str | list[str], proprietaire: str = "", adoption: bool = False,
              mode: str = config.MODE_PROJET, source: Path | None = None,
              langue_memoire: str | None = None, plafonds: Path | None = None, humain: str = "",
              publique: tuple[str, list[str]] | None = None) -> int:
    """Installe ou met à jour le socle dans `cible`. Ses messages sont dans la
    langue de la mémoire du projet : celle qu'il a déjà, ou celle choisie pour
    un projet neuf."""
    existant = (cible / config.FORMAT_ACTUEL.politique).is_file()
    lg = langue.du_projet(config.Projet.charger(cible)) if existant else (langue_memoire or "fr")
    with messages.dans(lg):
        # Les plafonds déjà mesurés se lisent avant que rien ne s'écrive.
        try:
            caps = lire_plafonds(plafonds) if plafonds else None
        except ValueError as e:
            print(trad("refus : {erreur}", erreur=e), file=sys.stderr)
            return 2
        refus = refus_de_la_copie(cible, *publique) if publique else None
        if refus:
            print(trad("refus : {refus}", refus=refus), file=sys.stderr)
            return 2
        return _installer(cible, adaptateur, proprietaire, adoption, mode, source, langue_memoire, caps,
                          plafonds.name if plafonds else "", humain, publique)


def _installer(cible: Path, adaptateur: str | list[str], proprietaire: str, adoption: bool, mode: str,
               source: Path | None,
               langue_memoire: str | None, plafonds: dict[str, dict] | None = None, source_plafonds: str = "",
               humain: str = "", publique: tuple[str, list[str]] | None = None) -> int:
    ch = config.FORMAT_ACTUEL

    refus = _refus_cible(cible)
    if refus:
        print(trad("refus : {refus}", refus=refus), file=sys.stderr)
        return 2
    source = source or Path(__file__).resolve().parent.parent
    # Plusieurs `--adapter` : un par langage, le premier nommé prend
    # `.socle/adapter.toml` ; `auto` en pose un par langage reconnu
    # (ADR-0051, point 6).
    demandes_ = [adaptateur] if isinstance(adaptateur, str) else list(adaptateur) or ["auto"]
    noms, detectes, nommes = [], False, set()
    principal = cible / ch.adaptateur
    for n in demandes_:
        if n != "auto":
            noms += [n] if n not in noms else []
            nommes.add(n)
            continue
        trouves = detecter_adaptateurs(cible)
        if not trouves and not noms and n == demandes_[-1] and principal.is_file():
            # Un projet équipé dont rien ne dit le langage, un adaptateur qui
            # lui est propre : la mise à jour garde son principal, tel quel
            # (B-0408).
            continue
        if not trouves and not noms and n == demandes_[-1]:
            connus = "|".join(sorted(x.stem for x in ADAPTATEURS.glob("*.toml")))
            print(trad("refus : langage non détecté (aucun de Cargo.toml, pyproject.toml, go.mod, pom.xml, "
                       "Gemfile, composer.json, *.sln, *.csproj, package.json, ni fichier Python) : le demander "
                       "à l'humain, puis `--adapter <{connus}>` ou le chemin d'un .toml", connus=connus), file=sys.stderr)
            return 2
        detectes = True
        noms += [x for x in trouves if x not in noms]
    from socle.checks_tests import ecarts_au_contrat

    charges, de_fichier, sans_cle, donnes = [], set(), {}, {}
    for n in noms:
        texte, nom = charger_adaptateur(n)
        try:
            donnees = tomllib.loads(texte)
        except tomllib.TOMLDecodeError as e:
            print(trad("refus : adaptateur « {nom} » illisible : {erreur}", nom=nom, erreur=e), file=sys.stderr)
            return 2
        # Un adaptateur propre au projet se juge avant d'être posé : protégé
        # ensuite, il ne se corrigerait plus à la main (B-0168).
        ecarts = ecarts_au_contrat(donnees) if est_un_fichier(n) else []
        if ecarts:
            print(trad("refus : l'adaptateur {chemin} ne tient pas le contrat des adaptateurs :\n  - {ecarts}",
                       chemin=n, ecarts="\n  - ".join(ecarts)), file=sys.stderr)
            return 2
        charges.append((nom, texte, str(donnees.get("language") or nom), n in nommes))
        if not donnees.get("language"):
            sans_cle[nom] = n
        if est_un_fichier(n):
            de_fichier.add(nom)
            donnes.setdefault(nom, n)
    # Le principal : celui que le projet a déjà, sinon le premier nommé. Un
    # autre adaptateur du même langage que lui ne s'ajoute pas.
    texte_principal = principal.read_text(encoding="utf-8") if principal.is_file() else ""
    langage_principal = (str(config.lire_toml(texte_principal).get("language") or "") if principal.is_file()
                         else charges[0][2])
    if not charges:
        # Rien de détecté ni de nommé, sur un projet équipé : son principal
        # seul, gardé tel quel (B-0408).
        charges.append((langage_principal or principal.stem, texte_principal, langage_principal, False))
    texte_adaptateur, nom_adaptateur = charges[0][1], charges[0][0]
    langages, autres, sans_langage = {langage_principal}, [], []
    # Les copies déjà posées pour les autres langages : un adaptateur de leur
    # langage, détecté ou nommé, est la copie, que la mise à jour rafraîchit
    # ou garde ; posé à côté, il en ferait deux du même langage, dont les
    # motifs se recouvrent (B-0144).
    copies = _langages_des(cible, config.fichiers_adaptateurs(cible, ch.adaptateurs))
    # Un adaptateur nommé par `--adapter` que la copie de son langage
    # remplace : l'installeur le dit, comme pour la copie principale ;
    # détecté, personne ne l'a demandé (B-0327). Un fichier donné du même nom
    # que la copie l'est aussi, s'il en diffère : la mise à jour garde la
    # copie, et le perdrait sans le dire (revue de L-0021) ; un adaptateur
    # maintenu de ce nom, lui, est la copie, qui s'en rafraîchit.
    remplaces = []
    for nom, texte, langage, nomme in charges[1:] if not principal.is_file() else charges:
        if langage in langages:
            continue
        if principal.is_file() and not langage_principal and not nomme:
            # Un principal qui ne dit pas son langage : un adaptateur détecté
            # pourrait le doubler (revue du lot de B-0095, constat 9).
            sans_langage.append(nom)
            continue
        langages.add(langage)
        if langage in copies and (Path(copies[langage]).stem != nom or nom in de_fichier):
            copie = (cible / copies[langage]).read_text(encoding="utf-8")
            if nomme and texte != copie:
                remplaces.append((nom, copies[langage], langage))
            nom, texte = Path(copies[langage]).stem, copie
        autres.append((nom, texte))
    if principal.is_file() and autres and charges[0][2] != langage_principal:
        # Le premier nommé n'est pas le principal du projet : la CI part du
        # principal, qui reste (constat 3).
        texte_adaptateur, nom_adaptateur = texte_principal, langage_principal or Path(ch.adaptateur).stem
    # Un fichier d'adaptateur donné pour le langage d'un principal déjà en
    # place n'est pas posé : le principal se garde. L'installeur le dit, au
    # lieu d'afficher son nom comme s'il l'était (revue de B-0168).
    ecartes = [nom for nom, texte, langage, _ in charges if nom in de_fichier and texte_principal
               and langage == langage_principal and texte != texte_principal]
    # Le premier de ces fichiers remplace le principal quand une demande
    # validée cite son chemin et l'empreinte de son texte : celle que
    # `protege.fichiers` accepterait (ADR-0127).
    remplacant = next(((nom, texte) for nom, texte, _, _ in charges if nom in ecartes), None)
    validation = validation_du_remplacement(cible, ch.adaptateur, remplacant[1]) if remplacant else None
    remplacer = (remplacant[1], validation.id) if validation else None
    if remplacer:
        ecartes.remove(remplacant[0])
        if nom_adaptateur == remplacant[0]:
            texte_adaptateur = remplacant[1]
    if nom_adaptateur in ecartes:
        texte_adaptateur, nom_adaptateur = texte_principal, langage_principal or Path(ch.adaptateur).stem
    ancien = config.Projet.charger(cible).lock if (cible / config.FORMAT_ACTUEL.lock).is_file() else {}
    journal = [trad("adaptateur : {nom}", nom=", ".join([nom_adaptateur, *(n for n, _ in autres)]))
               + (trad(" (détecté)") if detectes else "")]
    if sans_langage:
        journal.append(trad("!! {adaptateur} ne déclare pas `language` : aucun autre adaptateur ne s'ajoute en "
                            "automatique ({liste}) ; les nommer par `--adapter`, ou y déclarer son langage",
                            adaptateur=ch.adaptateur, liste=", ".join(sans_langage)))
    for nom, copie, langage in remplaces:
        journal.append(trad("!! {nom} non posé : {copie} existe déjà pour {langage}, et se garde. Pour le "
                            "remplacer : sur un essai, le commiter sur sa branche, revenir à la branche de départ "
                            "par `git switch` et relancer l'installeur sur une branche neuve ; sur un projet "
                            "équipé, proposer à l'humain, par une demande, de retirer {copie}, protégé, puis "
                            "relancer l'installeur avec le même `--adapter`", nom=nom, copie=copie, langage=langage))
    # Les langages couverts : ceux de cet appel, et ceux des copies déjà
    # posées (revue de B-0168), détectés ou nommés par `--adapter` (B-0178).
    poses_sans_cle = [sans_cle[n] for n in [nom_adaptateur, *(n for n, _ in autres)] if n in sans_cle]
    journal += sous_dossiers_sans_adaptateur(cible, langages | {c[2] for c in charges}
                                             | langages_en_place(cible, ch),
                                             sorted(set(poses_sans_cle) | set(adaptateurs_sans_langage(cible, ch))))
    # Les notes de version de la copie du moteur que le projet a, lues dans
    # le dernier commit avant qu'elle ne soit remplacée : la mise à jour
    # donne celles que la copie nouvelle a en plus (ADR-0078), relancée
    # avant son commit comme au premier passage (B-0225), et la ligne de la
    # mise à jour nomme la dernière de chaque copie (B-0435).
    lues = (notes_deja_lues(cible, str(ancien.get("engine_dir") or ch.moteur))
            if ancien and mode != config.MODE_AMONT else None)
    if ancien:
        journal.append(ligne_de_mise_a_jour(ancien.get("version", "amont"), lues, source / "socle"))
        # Le backlog en quatre formes (ADR-0083), puis les entrées closes
        # hors des ouvertes : à la mise à jour, puis par `socle archive`.
        # L'index n'est pas touché : la demande seule se commite avant les
        # fichiers de la mise à jour (T-0200).
        from socle import archive as archivage, memory as memoire, migration

        bilan = migration.migrer_backlog(cible)
        if bilan.renumerotees:
            journal.append(trad("backlog : {n} lot(s) et jalon(s) renumérotés ({liste}) ; l'ancien numéro se "
                                "résout", n=len(bilan.renumerotees),
                                liste=", ".join(f"{a} → {n}" for a, n in bilan.renumerotees)))
        if bilan.priorites:
            journal.append(trad("backlog : priorité retirée de {n} lot(s) et jalon(s) ({liste}) : ils n'étaient "
                                "déjà jamais prêts, elle ne changeait aucun ordre ; elle se donne à un besoin ou à "
                                "une tâche", n=len(bilan.priorites), liste=", ".join(bilan.priorites)))
        if bilan.taches:
            journal.append(trad("backlog : {n} tâche(s) posée(s) pour les besoins des lots ouverts ({premiere} à "
                                "{derniere}), leurs critères à récrire en livrables", n=len(bilan.taches),
                                premiere=bilan.taches[0], derniere=bilan.taches[-1]))
        if bilan.sections:
            journal.append(trad("backlog : « Fait quand » devient « Satisfait quand » dans {n} besoin(s)",
                                n=bilan.sections))
        ranges = archivage.ranger_backlog(cible, indexer=False)
        if ranges:
            journal.append(trad("backlog : {n} entrée(s) close(s) rangée(s) dans `{dossier}/`", n=len(ranges),
                                dossier=memoire.DOSSIER_CLOS))

    # Ce que le projet a porté des adaptateurs maintenus se lit avant que le
    # moteur installé ne soit remplacé (ADR-0052).
    connus = versions_maintenues(cible, str(ancien.get("engine_dir") or ch.moteur)) if ancien else None
    if connus is not None and connus.superficiel:
        journal.append(trad("!! clone superficiel : l'historique du moteur y est incomplet, et une copie d'adaptateur "
                            "que le projet n'a pas adaptée peut y être prise pour adaptée, et gardée ; "
                            "`git fetch --unshallow`, puis relancer l'installeur"))

    # Les fichiers protégés tels qu'ils sont avant ce passage : le verrou ne
    # consignera que ceux qu'il change (ADR-0077).
    avant = _etat_des_proteges(cible) if ancien and mode != config.MODE_AMONT else None

    # Une copie sans notes : le jour de son dernier commit date ce qu'elle a
    # déjà (B-0361).
    depuis = date_de_la_copie(cible, str(ancien.get("engine_dir") or ch.moteur)) if lues == set() else None

    # 1. Le moteur, remplacé en bloc, et son verrou.
    dossier_moteur, poses, copie = _poser_moteur(cible, mode, source, ch, ancien)
    journal += poses

    # 2. Les fichiers du projet : posés s'ils manquent, jamais écrasés.
    lg, poses = _poser_configuration(cible, texte_adaptateur, ancien, langue_memoire, ch, plafonds, source_plafonds,
                                     humain, autres, connus, remplacer, publique)
    journal += poses
    # Rien quand le moteur n'est pas recopié : en mode amont, ou lancé depuis
    # le projet, la copie en place est celle que les notes décriraient.
    paquet = cible / dossier_moteur / "socle"
    notes = notes_nouvelles(lues, paquet, lg) if lues is not None and copie else []

    # 3. La mémoire initiale.
    journal += _poser_memoire(cible, lg, ", ".join([nom_adaptateur, *(n for n, _ in autres)]), adoption, ch)

    # 4. Les instructions : AGENTS.md fait foi, CLAUDE.md l'importe. La CI et
    # le balayage partent des copies telles qu'elles sont désormais : une
    # copie adaptée, gardée, y garde ses adaptations. Nommer pour le langage
    # du principal un autre adaptateur maintenu que le sien en fait la CI,
    # comme avant ; détecté, il ne la fait pas (ADR-0052, point 5). Ceux
    # qu'il vient de nommer d'abord.
    if texte_principal and (texte_adaptateur == texte_principal or not charges[0][3] or (
            connus is not None and adaptateur_de_base(texte_principal, connus.versions) == nom_adaptateur)):
        texte_adaptateur = principal.read_text(encoding="utf-8")
    en_place = {Path(c).stem: (cible / c).read_text(encoding="utf-8")
                for c in config.fichiers_adaptateurs(cible, ch.adaptateurs)}
    tous_autres = [(nom, en_place[nom]) for nom in dict.fromkeys([*(n for n, _ in autres), *en_place])
                   if nom in en_place]
    balayage, motif = _balayage_planifie(cible, texte_adaptateur, [x for _, x in tous_autres])
    section_avant = sum(_taille_section((cible / nom).read_text(encoding="utf-8")) for nom in INSTRUCTIONS
                        if (cible / nom).is_file())
    journal += _instructions(cible, dossier_moteur, lg, balayage, ch)

    # 5. Les étages d'application.
    journal += _poser_etages(cible, texte_adaptateur, dossier_moteur, proprietaire, balayage, motif, ch, lg,
                             tous_autres)
    # Un fichier donné que le principal garde : ce qu'il faut demander pour
    # qu'il le remplace, chaque fichier protégé que le remplacement changera
    # et son empreinte nouvelle, calculée comme le passage qui remplace
    # l'écrira (ADR-0127).
    for nom in ecartes:
        texte = next(t for n, t, _, _ in charges if n == nom)
        lignes = fichiers_du_remplacement(cible, ch, lg, texte, [x for _, x in tous_autres])
        journal.append(trad("!! {nom} non posé : {adaptateur} existe déjà pour {langage}, et se garde. Pour le "
                            "remplacer : sur un essai, le commiter sur sa branche, revenir à la branche de départ "
                            "par `git switch` et relancer l'installeur sur une branche neuve ; sur un projet "
                            "équipé, poser une demande que l'humain valide, qui donne à lire {fichier} et cite "
                            "chacun de ces fichiers protégés sur sa ligne, son chemin et son empreinte nouvelle, "
                            "puis relancer l'installeur depuis le projet, `{commande}`, qui remplace alors "
                            "{adaptateur} :\n      {lignes}",
                            nom=nom, adaptateur=ch.adaptateur, langage=langage_principal, fichier=donnes[nom],
                            commande=f"python3 {config.LANCEUR} install --target . --adapter {donnes[nom]}",
                            lignes="\n      ".join(f"`{c}` `{e}`" for c, e in lignes)))
    if avant is not None:
        # Ce que la demande du remplacement couvre déjà, l'adaptateur et les
        # workflows qu'elle cite à leur empreinte nouvelle, n'entre pas au
        # verrou : il n'en change pas (ADR-0127).
        couverts = frozenset(c for c in (ch.adaptateur, CI_DU_SOCLE, mutation.WORKFLOW)
                             if validation and (cible / c).is_file() and c in validation.texte
                             and empreinte_du_texte((cible / c).read_text(encoding="utf-8")) in validation.texte)
        _consigner_installes(cible, avant, ancien, couverts)

    # 6. La trace : l'installation se voit dans `Socle-Hooks` d'une session
    # en cours (SessionStart a tiré avant que le hook n'existe).
    from socle.hooks import tracer

    tracer(cible, "Install", "", VERSION)

    # 7. Adoption : budgets au niveau actuel, contrôles en échec en avertissement.
    if adoption:
        journal += _adopter(cible)
    if adoption or ancien:
        journal += consigner_tolerances(cible, mise_a_jour=not adoption)
    journal += _alerte_budget(cible, section_avant)
    # Les copies posées : un module que la copie `kotlin` ne sert pas (D-0191).
    journal += modules_hors_jvm(cible, ch)

    print(trad("socle {version} installé dans {cible}", version=VERSION, cible=cible))
    for l in journal:
        print(f"  - {l}")
    if notes:
        print("\n" + texte_des_notes(notes, fichier_des_notes(paquet, lg).relative_to(cible).as_posix(), not lues,
                                      depuis))
    print(trad("\nAudit :"))
    code, echecs = _audit(cible)
    print(note_d_audit())
    print(trad("\nEt maintenant :"))
    for i, etape in enumerate(et_maintenant(cible, bool(ancien), echecs, [i for i, _ in notes]), 1):
        print(f"  {i}. {etape}")
    return code_de_sortie(code, echecs, ATTENTES_DE_L_HUMAIN)


# Le contrôle qu'une installation réussie laisse en échec jusqu'à un geste de
# l'humain que « Et maintenant » lui dit, ni à corriger ni à passer en
# adoption : l'approbation des fichiers protégés qu'elle a changés.
ATTENTES_DE_L_HUMAIN = frozenset({"protege.fichiers"})


def code_de_sortie(code: int, echecs: list[str], attentes: frozenset[str]) -> int:
    """Le code de l'installeur, d'après celui de son audit : 0 quand
    l'installation a réussi et que seuls attendent les gestes de l'humain,
    1 quand un autre contrôle échoue, à corriger (B-0150, ADR-0056)."""
    if code and echecs and set(echecs) <= attentes:
        return 0
    return code


# La ligne qui nomme le balayage planifié, là où l'installeur le pose : un
# chemin cité qui n'existe pas serait refusé.
LIGNE_MUTATION = {
    "fr": "| `.github/workflows/socle-mutation.yml` | balayage de mutation, chaque semaine : les survivants de chaque "
          "module contre son plafond ; une issue s'ouvre quand le cliquet casse, et la CI dit quand il cesse de "
          "tourner |\n",
    "en": "| `.github/workflows/socle-mutation.yml` | weekly mutation sweep: each module's survivors against its cap; "
          "an issue opens when the ratchet breaks, and the CI says when it stops running |\n",
}


def _instructions(cible: Path, dossier_moteur: str, lg: str = "fr", balayage: bool = False,
                  ch: config.Chemins = config.FORMAT_ACTUEL) -> list[str]:
    res = []
    agents = cible / config.INSTRUCTIONS
    claude = cible / "CLAUDE.md"
    backlog = ch.backlog + "/"
    section = (gabarit("AGENTS.md", lg).replace("@@VERSION@@", VERSION).replace("@@MOTEUR@@", dossier_moteur)
               .replace("@@BACKLOG@@", backlog)
               .replace("@@LIGNE_MUTATION@@\n", LIGNE_MUTATION.get(lg, LIGNE_MUTATION["fr"]) if balayage else ""))
    socle = section.split("@@SECTION_PROJET@@", 1)[1].strip("\n")
    bloc = f"{DEBUT_SOCLE}\n\n{socle}\n\n{FIN_SOCLE}\n"
    if not agents.is_file() and claude.is_file() and claude.read_text(encoding="utf-8").strip() != "@AGENTS.md":
        dependants = _qui_nomme(cible, "CLAUDE.md")
        if dependants:
            # Le renommer casserait le projet : ses propres fichiers le lisent
            #. La section du socle va dans
            # CLAUDE.md, et le renommage devient une décision humaine.
            dit = _section_dans(claude, bloc)
            if dit.startswith("!!"):
                return [dit]
            res.append(trad("!! CLAUDE.md gardé : {n} fichier(s) du projet le nomment ({liste}) ; le renommer en "
                            "AGENTS.md est une décision humaine — section du socle ajoutée à CLAUDE.md",
                            n=len(dependants),
                            liste=", ".join(dependants[:5]) + (" …" if len(dependants) > 5 else "")))
            return res
    if not agents.is_file():
        if claude.is_file() and claude.read_text(encoding="utf-8").strip() != "@AGENTS.md":
            # Le CLAUDE.md existant devient AGENTS.md, historique compris.
            if not outils.git_reussit(cible, "mv", "CLAUDE.md", config.INSTRUCTIONS):
                shutil.move(str(claude), str(agents))
            res.append(trad("CLAUDE.md existant renommé en AGENTS.md (il fait foi désormais)"))
        else:
            agents.write_text(trad("# {nom}\n\nÀ compléter : ce que fait le projet, sa structure, ses commandes."
                                   "\n\n", nom=cible.name), encoding="utf-8")
        dit = _section_dans(agents, bloc)
        res.append(dit if dit.startswith("!!") else trad("AGENTS.md posé"))
    else:
        res.append(_section_dans(agents, bloc))
    # Un CLAUDE.md qui dit autre chose que l'import : son contenu, propre au
    # projet, passe dans AGENTS.md, qui fait foi, au lieu d'être écrasé.
    # La section du socle qu'il portait, quand l'installeur l'avait gardé, n'en
    # est pas ; sans ses marqueurs, rien ne la borne, et il reste tel quel.
    ancien = claude.read_text(encoding="utf-8") if claude.is_file() else ""
    bornes, refus = _chercher_la_section(claude.name, ancien, bloc)
    if refus:
        return [*res, refus]
    if bornes:
        ancien = ancien[:bornes[0]] + ancien[bornes[1]:]
    propre = "\n".join(l for l in ancien.splitlines() if l.strip() != "@AGENTS.md").strip()
    if propre:
        texte = agents.read_text(encoding="utf-8")
        ajout = trad("## Repris de CLAUDE.md\n\n{propre}\n\n", propre=propre)
        bornes = config.section_du_socle(texte)
        texte = texte[:bornes[0]] + ajout + texte[bornes[0]:] if bornes else texte.rstrip("\n") + "\n\n" + ajout
        agents.write_text(texte, encoding="utf-8")
        res.append(trad("le contenu de CLAUDE.md, propre au projet, est repris dans AGENTS.md, qui fait foi ; "
                        "CLAUDE.md n'importe plus qu'AGENTS.md"))
    claude.write_text("@AGENTS.md\n", encoding="utf-8")
    return res


# Les fichiers d'instructions qui peuvent porter la section du socle :
# AGENTS.md, ou CLAUDE.md tant qu'une adoption le garde comme source.
INSTRUCTIONS = (config.INSTRUCTIONS, "CLAUDE.md")


def _taille_section(texte: str) -> int:
    """La taille, en octets, de la section du socle d'un fichier
    d'instructions, ses marqueurs compris ; 0 sans elle."""
    bornes = config.section_du_socle(texte)
    return len(texte[slice(*bornes)].encode("utf-8")) if bornes else 0


def _alerte_budget(cible: Path, section_avant: int) -> list[str]:
    """B-0129 : le fichier d'instructions que la section du socle, posée ou
    régénérée, fait passer au-delà de son budget : sans ce que la section a
    gagné, il tenait. Le cliquet ne laisse un budget que baisser :
    l'installeur dit ce que l'humain peut faire, au lieu que l'audit le dise
    seulement rouge. Le contenu repris d'un CLAUDE.md n'est pas la section."""
    budgets = config.Projet.charger(cible).gf("budgets", defaut={}) or {}
    res = []
    for nom in INSTRUCTIONS:
        f = cible / nom
        if not f.is_file():
            continue
        texte = f.read_text(encoding="utf-8")
        octets, ecart = len(texte.encode("utf-8")), _taille_section(texte) - section_avant
        # Le plus bas des budgets qui le couvrent : le contrôle les juge tous.
        budget = min((int(b["max_bytes"]) for motif, b in budgets.items()
                      if "max_bytes" in b and outils.correspond(nom, [motif])), default=None)
        if budget is not None and ecart > 0 and octets > budget >= octets - ecart:
            res.append(trad("!! {fichier} dépasse son budget : {octets} octets pour {budget}, la section du socle, "
                            "posée ou régénérée, ayant grossi de {ecart} ; resserrer la partie propre au projet, hors "
                            "de cette section, ou relever le budget par une demande validée, puisque le relever "
                            "assouplit un garde-fou", fichier=nom, octets=octets, budget=budget, ecart=ecart))
    return res


def _chercher_la_section(nom: str, texte: str, bloc: str) -> tuple[tuple[int, int] | None, str | None]:
    """Où tient la section du socle dans `texte`, le fichier d'instructions
    `nom` : ses bornes, celles de ses marqueurs, ou de son titre à sa fin
    quand seul le marqueur de début manque. Sinon, ce que l'installeur dit
    quand elle y est sans bornes sûres (privée d'un autre marqueur, ou en
    double), et `None` deux fois quand elle n'y est pas (ADR-0193)."""
    bornes = config.section_du_socle(texte)
    if bornes:
        return bornes, None
    titre = next(l for l in bloc.splitlines() if l.startswith("## "))
    debuts, fins, titres = (list(m.finditer(texte)) for m in (
        config.MARQUEUR_DE_DEBUT, config.MARQUEUR_DE_FIN, re.compile(rf"(?m)^{re.escape(titre)}[ \t]*$")))
    if not debuts and len(fins) == len(titres) == 1 and titres[0].start() < fins[0].start():
        return (titres[0].start(), fins[0].end()), None
    if not (debuts or fins or titres):
        return None, None
    return None, trad("!! {fichier} : la section du socle n'y tient plus entre ses deux marqueurs ({n} de début, {m} "
                      "de fin) ; l'installeur n'y touche pas, pour ne pas la poser en double. N'y garder qu'une "
                      "section, la ligne `{debut}` juste avant « {titre} » et la ligne `{fin}` juste après son "
                      "texte, puis relancer l'installeur", fichier=nom, n=len(debuts), m=len(fins),
                      debut=DEBUT_SOCLE, titre=titre.lstrip("# "), fin=FIN_SOCLE)


def _section_dans(fichier: Path, bloc: str) -> str:
    """Pose la section du socle, ou la régénère en place. Sans bornes sûres,
    rien ne dit où finit le texte du projet : le fichier reste tel quel,
    jamais avec une section de plus (ADR-0193)."""
    texte = fichier.read_text(encoding="utf-8")
    bornes, refus = _chercher_la_section(fichier.name, texte, bloc)
    if refus:
        return refus
    if bornes:
        fichier.write_text(texte[:bornes[0]] + bloc.rstrip("\n") + texte[bornes[1]:], encoding="utf-8")
        return trad("section du socle de {fichier} régénérée", fichier=fichier.name)
    fichier.write_text(texte.rstrip("\n") + "\n\n" + bloc, encoding="utf-8")
    return trad("section du socle ajoutée à {fichier}", fichier=fichier.name)


def _qui_nomme(cible: Path, nom: str) -> list[str]:
    """Les fichiers du projet, hors documentation et hors socle, qui citent `nom`."""
    res = []
    for c in outils.fichiers_courants(cible):
        if c.endswith(".md") or c.startswith((".socle/", ".git/")):
            continue
        p = cible / c
        if outils.est_texte(p) and nom in p.read_text(encoding="utf-8", errors="replace"):
            res.append(c)
    return res


def _settings(cible: Path) -> list[str]:
    p = cible / ".claude/settings.json"
    modele = json.loads(gabarit("settings.json"))
    avant = None
    if p.is_file():
        try:
            conf = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return [trad("!! .claude/settings.json illisible : hooks NON déclarés")]
        avant = json.loads(p.read_text(encoding="utf-8"))
    else:
        conf = {"$schema": modele["$schema"]}
    gardees = fenetres_de_compactage(conf, modele["modelSettings"], modele["autoCompactWindow"])
    hooks = conf.setdefault("hooks", {})
    for evt, blocs in modele["hooks"].items():
        existants = hooks.setdefault(evt, [])
        # Les commandes du socle sont remplacées, celles du projet gardées,
        # même dans un bloc qu'elles partagent avec une du socle : le bloc
        # ne tombe que s'il ne lui reste rien (B-0328).
        existants[:] = [b for b in map(_sans_le_socle, existants) if b is not None]
        existants.extend(blocs)
    fusion = autoriser_la_fusion(conf, *_fusion_et_origine(cible))
    # À contenu égal, le fichier reste tel que l'humain l'a écrit : réécrit
    # dans une autre forme, ce fichier protégé demanderait son approbation
    # pour rien (T-0265).
    if conf != avant:
        outils.ecrire(p, json.dumps(conf, ensure_ascii=False, indent=2) + "\n")
    res = [trad("hooks de Claude Code déclarés dans .claude/settings.json")]
    if fusion:
        res.append(fusion)
    posees = fenetres_posees(avant or {}, conf)
    if posees:
        res.append(trad("fenêtre de compactage automatique de Claude Code posée dans .claude/settings.json, pour "
                        "qu'une session ne compacte qu'à celle, entière, de son modèle : {fenetres}",
                        fenetres=" ; ".join(posees)))
    if gardees:
        res.append(trad("!! le projet règle lui-même la fenêtre de compactage automatique de Claude Code ({fenetres}) : "
                        "l'installeur la garde, et une session y compacte avant la fenêtre entière de son modèle",
                        fenetres=", ".join(gardees)))
    propres = etats_du_projet(conf)
    if propres:
        # Chaque session recevrait alors deux états, qui se recoupent.
        res.append(trad("!! le projet a déjà son propre état au démarrage ({commandes}) : chaque session reçoit "
                        "aussi celui du socle, et les deux se recoupent (branche, commits, ce qui revient à "
                        "l'humain). Pour n'en garder qu'un, l'humain retire le sien de .claude/settings.json, ou "
                        "n'y laisse que ce qui est propre au projet", commandes=", ".join(propres)))
    fins = fins_de_tour_du_projet(conf)
    if fins:
        # Chacun tire à chaque fin de tour à côté de celui du socle : s'il
        # lance les mêmes vérifications, chaque fin de tour les paie deux
        # fois (B-0183).
        res.append(trad("!! le projet a déjà son propre hook de fin de tour ({commandes}) : il tire à chaque fin "
                        "de tour à côté de celui du socle, et peut le doubler, les mêmes vérifications lancées "
                        "deux fois. Pour n'en garder qu'un, l'humain retire le sien de .claude/settings.json, ou "
                        "n'y laisse que ce qui est propre au projet", commandes=", ".join(fins)))
    return res


# La seule autorisation que l'installeur pose : la commande de fusion du guide
# (« La fusion par l'agent »), pour le dépôt de l'origine. Le hook juge
# toujours la pull request et sa tête (ADR-0166).
AUTORISATION_FUSION = "Bash(gh api -X PUT repos/{depot}/pulls/*/merge -f sha=*)"
AUTORISATION_DU_SOCLE = re.compile(re.escape(AUTORISATION_FUSION).replace(r"\{depot\}", r"[^/\s]+/[^/\s]+"))
ORIGINE_EN_LIGNE = re.compile(r"(?:(?:https?|ssh|git)://|[\w.-]+@[\w.-]+:)(?:\S*[/:])?([^/:\s]+/[^/:\s]+?)(?:\.git)?/?")


def _fusion_et_origine(cible: Path) -> tuple[bool, str | None]:
    """La politique de `cible` permet-elle à l'agent de fusionner sa pull
    request, et le dépôt de son origine, « <propriétaire>/<dépôt> » dans sa
    casse, que Claude Code compare ; `None` sans origine, ou quand elle n'est
    qu'un dossier."""
    from socle import hooks

    origine = ORIGINE_EN_LIGNE.fullmatch(outils.git(cible, "remote", "get-url", "origin", check=False).strip())
    return hooks.fusion_permise(config.Projet.charger(cible)), origine.group(1) if origine else None


def autoriser_la_fusion(conf: dict, permise: bool, depot: str | None) -> str | None:
    """Pose dans les réglages de Claude Code `conf` l'autorisation de la seule
    commande de fusion, pour `depot`, sous une politique qui la permet, et
    retire la sienne sous une autre. Sans elle, le mode automatique de Claude
    Code peut redemander à l'humain une fusion que sa politique permet déjà
    (B-0502). Les autorisations du projet restent telles quelles ; celle du
    socle aussi, quand l'origine ne dit pas le dépôt. Rend la ligne qui le dit
    à l'installation, `None` quand rien ne change."""
    permissions = conf.get("permissions", {})
    accordees = permissions.get("allow", []) if isinstance(permissions, dict) else None
    if not isinstance(accordees, list) or (permise and not depot):
        return None
    voulue = [AUTORISATION_FUSION.format(depot=depot)] if permise else []
    en_place = [r for r in accordees if isinstance(r, str) and AUTORISATION_DU_SOCLE.fullmatch(r)]
    if en_place == voulue:
        return None
    conf["permissions"] = {**permissions, "allow": [r for r in accordees if r not in en_place] + voulue}
    if voulue:
        return trad("la fusion par l'agent, que la politique permet, est autorisée d'avance dans "
                    ".claude/settings.json, pour que le mode automatique de Claude Code ne la redemande pas à "
                    "l'humain (`{regle}`)", regle=voulue[0])
    # Rien ne reste d'une liste que l'installeur avait ouverte.
    if not conf["permissions"]["allow"]:
        del conf["permissions"]["allow"]
    if not conf["permissions"]:
        del conf["permissions"]
    return trad("la politique ne permet pas la fusion par l'agent : son autorisation est retirée de "
                ".claude/settings.json")


def fenetres_de_compactage(conf: dict, modeles: dict, generale: int | None = None) -> list[str]:
    """Pose dans les réglages de Claude Code `conf`, pour chaque modèle de
    `modeles` (ceux du gabarit), sa fenêtre de compactage automatique
    entière, sans toucher aux autres réglages du modèle (T-0265). Une
    fenêtre que le projet a choisie lui-même se garde : rend chacune,
    « <modèle> : <fenêtre> ». `generale`, celle du gabarit pour tout modèle
    que la liste ne nomme pas, se pose de même ; quand le projet a choisi la
    sienne, aucun modèle absent ne se pose, qui l'emporterait sur elle
    (T-0338, ADR-0156)."""
    gardees = []
    if generale is not None and conf.setdefault("autoCompactWindow", generale) != generale:
        gardees.append(f"autoCompactWindow : {conf['autoCompactWindow']}")
        poses = conf.get("modelSettings")
        modeles = {nom: voulu for nom, voulu in modeles.items() if isinstance(poses, dict) and nom in poses}
    reglages = conf.setdefault("modelSettings", {})
    if not isinstance(reglages, dict):
        return gardees
    for nom, voulu in modeles.items():
        reglage = reglages.setdefault(nom, {})
        if not isinstance(reglage, dict):
            continue
        fenetre = reglage.setdefault("autoCompactWindow", voulu["autoCompactWindow"])
        if fenetre != voulu["autoCompactWindow"]:
            gardees.append(f"{nom} : {fenetre}")
    return gardees


def fenetres_posees(avant: dict, apres: dict) -> list[str]:
    """Les fenêtres de compactage que l'installeur a posées, `avant` et
    `apres` étant les réglages de Claude Code avant et après lui : chaque
    valeur une fois, avec les modèles qui la reçoivent, « 1000000 (tout modèle
    non nommé, claude-…) » (B-0533). Vide quand il n'en a posé aucune."""
    def fenetres(conf: dict) -> dict:
        reglages = conf.get("modelSettings")
        res = {nom: r.get("autoCompactWindow") for nom, r in reglages.items() if isinstance(r, dict)} \
            if isinstance(reglages, dict) else {}
        return {None: conf.get("autoCompactWindow"), **res}

    deja, modeles = fenetres(avant), {}
    for nom, valeur in fenetres(apres).items():
        if valeur is not None and deja.get(nom) is None:
            modeles.setdefault(valeur, []).append(nom or trad("tout modèle non nommé"))
    return [f"{valeur} ({', '.join(noms)})" for valeur, noms in modeles.items()]


def _sans_le_socle(bloc: dict) -> dict | None:
    """Le bloc de hooks `bloc` sans les commandes du socle : tel quel s'il
    n'en a pas, None s'il n'avait qu'elles."""
    commandes = bloc.get("hooks", [])
    gardees = [h for h in commandes if ".socle/socle hook" not in h.get("command", "")]
    if len(gardees) == len(commandes):
        return bloc
    return {**bloc, "hooks": gardees} if gardees else None


def _commandes_du_projet(conf: dict, evenement: str) -> list[str]:
    """Les commandes de l'événement `evenement` que le projet déclare
    lui-même dans ses réglages de Claude Code, à côté de celle du socle."""
    return [h.get("command", "") for b in (conf.get("hooks") or {}).get(evenement, [])
            for h in b.get("hooks", []) if h.get("command") and ".socle/socle hook" not in h["command"]]


def etats_du_projet(conf: dict) -> list[str]:
    """Les commandes `SessionStart` que le projet déclare lui-même, à côté de
    celle du socle."""
    return _commandes_du_projet(conf, "SessionStart")


def fins_de_tour_du_projet(conf: dict) -> list[str]:
    """Les commandes `Stop` que le projet déclare lui-même, à côté de celle
    du socle : chacune tire à chaque fin de tour, et peut doubler celle du
    socle (B-0183)."""
    return _commandes_du_projet(conf, "Stop")


def proprietaire_en_place(p: Path) -> str:
    """Le propriétaire que nomme la ligne du CODEOWNERS en place qui protège
    la politique, celle que pose le gabarit ; vide sans fichier ou sans
    cette ligne (B-0358)."""
    if not p.is_file():
        return ""
    for ligne in p.read_text(encoding="utf-8").splitlines():
        champs = ligne.split("#", 1)[0].split()
        if len(champs) > 1 and champs[0] == "/.socle/":
            return " ".join(champs[1:])
    return ""


def _codeowners(cible: Path, proprietaire: str) -> list[str]:
    p = cible / ".github/CODEOWNERS"
    # Une mise à jour sans --owner garde le propriétaire déjà posé (B-0358).
    proprietaire = proprietaire or proprietaire_en_place(p)
    if not proprietaire:
        return [trad("!! aucun propriétaire (--owner) : CODEOWNERS non posé — la politique n'est protégée que "
                     "par la CI")]
    lignes = gabarit("CODEOWNERS").replace("@@OWNER@@", proprietaire).splitlines()
    existant = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
    ajout = [l for l in lignes if l not in existant]
    outils.ecrire(p, "\n".join(existant + ajout).strip("\n") + "\n")
    return [trad("CODEOWNERS : {proprietaire} sur la politique, les hooks et la CI", proprietaire=proprietaire)]


def _gitignore(cible: Path) -> list[str]:
    p = cible / ".gitignore"
    existant = p.read_text(encoding="utf-8") if p.is_file() else ""
    # Le commentaire renvoie au fichier d'instructions qui fait foi : CLAUDE.md
    # quand l'installeur l'a gardé ; celui d'une installation
    # antérieure compte, quel que soit le fichier qu'il nomme.
    source = config.INSTRUCTIONS if (cible / config.INSTRUCTIONS).is_file() else "CLAUDE.md"
    commentaire = trad("# Trace locale des hooks du socle")
    # Le commentaire d'une installation dans une autre langue compte aussi.
    deja = any(l.startswith(("# Trace locale des hooks du socle", commentaire)) for l in existant.splitlines())
    outils.ajouter_lignes(p, ["/.socle/trace/", "__pycache__/"], "" if deja else trad("{commentaire} (voir {source})", commentaire=commentaire, source=source))
    # Le skill socle-batch lance ses sous-agents dans des worktrees, sous ce
    # dossier : non ignorés, ils paraissent à commiter (B-0217).
    if not ignore_deja(p.read_text(encoding="utf-8"), WORKTREES):
        outils.ajouter_lignes(p, [f"/{WORKTREES}/"], trad("# Les worktrees des sous-agents de Claude Code"))
    return []


# Le dossier où Claude Code pose les worktrees de ses sous-agents.
WORKTREES = ".claude/worktrees"


def ignore_deja(texte: str, dossier: str) -> bool:
    """Le `.gitignore` `texte` a déjà une ligne qui ignore `dossier`, ou un
    dossier qui le contient : écrite avec ou sans `/` de tête ou de fin, ou
    `/*`, `/**` au bout. Une telle ligne ne se double pas."""
    parties = dossier.strip("/").split("/")
    parents = {"/".join(parties[:i]) for i in range(1, len(parties) + 1)}
    for ligne in texte.splitlines():
        l = ligne.strip()
        if l and not l.startswith(("#", "!")) and re.sub(r"/\*{1,2}$", "", l).strip("/") in parents:
            return True
    return False


def _non_ignores(cible: Path, chemins: list[str]) -> list[str]:
    """Ce que le socle pose ne doit pas être ignoré par le `.gitignore` du
    projet (un `*.lock` gardait le verrou hors des commits) : une exception
    s'ajoute pour chaque fichier ignoré, et ce qu'elle ne suffit pas à
    rendre (un dossier parent ignoré) se dit."""
    def ignores() -> list[str]:
        presents = [c for c in chemins if (cible / c).exists()]
        if not presents:
            return []
        r = subprocess.run(["git", "check-ignore", "--no-index", "--stdin"], cwd=cible, input="\n".join(presents),
                           capture_output=True, text=True)
        return [l for l in r.stdout.splitlines() if l.strip()]

    pris = ignores()
    if not pris:
        return []
    outils.ajouter_lignes(cible / ".gitignore", [f"!/{c}" for c in pris], trad("# Le socle : ses fichiers se commitent"))
    restes = ignores()
    res = [trad(".gitignore : {n} fichier(s) du socle n'y sont plus ignorés", n=len(pris) - len(restes))]
    if restes:
        res.append(trad("!! encore ignorés par le .gitignore du projet, un dossier parent sans doute : {liste} "
                        "— à rendre à la main, sans quoi ils ne seront pas commités", liste=', '.join(restes)))
    return res


def budget_d_adoption(octets: int) -> int:
    """Le budget qu'une adoption fixe à un fichier de cette taille : la taille
    plus un dixième, arrondie au millier supérieur. Le cliquet ne le laisse
    ensuite que baisser : sans marge, la première ligne ajoutée le casserait
    (B-0168)."""
    return -(-octets * 11 // 10000) * 1000


def _adopter(cible: Path) -> list[str]:
    """Plafonds au niveau actuel ; les contrôles en échec passent en
    avertissement, liste d'où l'on ne retire que pour durcir."""
    from socle import context as contexte

    gf = cible / config.FORMAT_ACTUEL.garde_fous
    texte = gf.read_text(encoding="utf-8")
    res = []
    claude = cible / "CLAUDE.md"
    if claude.is_file() and claude.read_text(encoding="utf-8").strip() != "@AGENTS.md" and '"CLAUDE.md"' not in texte:
        # Gardé comme source le temps du renommage : il a son budget, au
        # niveau actuel avec sa marge.
        octets = len(claude.read_bytes())
        taille = budget_d_adoption(octets)
        texte = texte.replace("[budgets]\n", f'[budgets]\n"CLAUDE.md" = {{ max_bytes = {taille} }}\n', 1)
        res.append(trad("budget de CLAUDE.md, gardé comme source : {taille} octets pour {octets}, sa taille plus un "
                        "dixième, arrondie au millier supérieur (il ne pourra que baisser)", taille=taille,
                        octets=octets))
    gf.write_text(texte, encoding="utf-8")
    projet = config.Projet.charger(cible)
    for motif, b in (projet.gf("budgets", defaut={}) or {}).items():
        tailles = [len((cible / c).read_bytes()) for c in outils.filtrer(outils.fichiers_courants(cible), [motif])]
        if tailles and max(tailles) > b.get("max_bytes", 0):
            nouveau = budget_d_adoption(max(tailles))
            texte = re.sub(rf'^("{re.escape(motif)}"\s*=\s*\{{\s*max_bytes\s*=\s*)\d+', rf"\g<1>{nouveau}", texte, flags=re.M)
            res.append(trad("budget de {motif} fixé au niveau actuel avec sa marge : {nouveau} octets pour {octets}, "
                            "la taille plus un dixième, arrondie au millier supérieur (il ne pourra que baisser)",
                            motif=motif, nouveau=nouveau, octets=max(tailles)))
    gf.write_text(texte, encoding="utf-8")
    projet = config.Projet.charger(cible)
    rapport = contexte.executer(contexte.Contexte(projet, etage="ci", base=None))
    en_echec = [c for c in rapport.controles_en_echec() if c != "config"]
    if en_echec:
        texte = gf.read_text(encoding="utf-8").rstrip("\n")
        deja = projet.gf("adoption", "warn_only", defaut=None)
        if deja is not None:
            # Une adoption déjà faite : sa liste se complète à sa place, une
            # seconde table `[adoption]` rendrait le fichier illisible.
            liste = json.dumps(list(deja) + [c for c in en_echec if c not in deja])
            texte = re.sub(r"(?ms)^(warn_only\s*=\s*)\[[^\]]*\]", lambda m: m.group(1) + liste, texte, count=1)
        else:
            texte += ("\n\n[adoption]\n" + trad("# Contrôles en échec sur l'existant, passés en avertissement. En "
                                                "retirer un\n# durcit (libre) ; en ajouter un assouplit (demande "
                                                "validée).\n") + f"warn_only = {json.dumps(en_echec)}")
        gf.write_text(texte + "\n", encoding="utf-8")
        res.append(trad("adoption : {n} contrôle(s) en avertissement : {liste}",
                        n=len(en_echec), liste=', '.join(en_echec)))
    return res


_TABLE_TOLERES = re.compile(r"(?ms)^\[adoption\.tolerated\][^\n]*\n.*?(?=^\[|\Z)")


def consigner_tolerances(cible: Path, mise_a_jour: bool = False) -> list[str]:
    """Chaque contrôle de `[adoption] warn_only` qui n'a pas encore sa liste
    de constats tolérés reçoit ceux présents maintenant : à l'adoption, et à
    la mise à jour d'un projet adopté avant B-0180, dont les constats anciens
    ne deviennent pas des erreurs. Dit ensuite, par contrôle, combien
    l'adoption en tolère. Une liste déjà là ne s'étend jamais : ce serait
    assouplir."""
    from socle import context as contexte

    projet = config.Projet.charger(cible)
    manquants = [c for c, liste in contexte.tolerances(projet).items() if liste is None]
    res = []
    if manquants:
        gf = cible / config.FORMAT_ACTUEL.garde_fous
        texte = gf.read_text(encoding="utf-8")
        existantes = projet.gf("adoption", "tolerated", defaut={}) or {}
        if existantes and not _TABLE_TOLERES.search(texte):
            # Écrite à la main sous une autre forme : on n'y touche pas.
            return res + contexte.bilan_adoption(projet)
        presents = contexte.constats_presents(projet, manquants)
        if mise_a_jour:
            # Un projet adopté avant B-0180 : ne sont d'avant l'installation
            # que les constats de la base, la branche par défaut ; un constat
            # né sur la branche de travail n'est pas toléré.
            base = outils.base_de_travail(cible)
            if base is None:
                res.append(trad("mise à jour : aucune base lisible (la branche par défaut distante) : les constats "
                                "présents dans l'arbre de travail sont consignés comme tolérés, y compris ceux "
                                "qu'une branche aurait ajoutés"))
            else:
                de_la_base = contexte.constats_presents(projet, manquants, tete=base)
                # Un fichier renommé sur la branche garde ses constats de la
                # base, sous son nouveau nom (B-0189).
                tiers = projet.chemins_tiers()
                renommes = {a: b for a, b in outils.renommes(cible, base).items()
                            if not outils.correspond(b, tiers)}
                deplacees: dict[str, Counter] = {}
                for c in manquants:
                    suivies = [contexte.cle_renommee(k, renommes) for k in de_la_base[c]]
                    deplacees[c] = Counter(n for k, n in zip(de_la_base[c], suivies) if n != k)
                    de_la_base[c] = suivies
                for c in manquants:
                    gardes = list((Counter(presents[c]) & Counter(de_la_base[c])).elements())
                    consignees = list((deplacees[c] & Counter(gardes)).elements())
                    if consignees:
                        res.append(trad("mise à jour : {controle} — {n} constat(s) d'un fichier renommé sur la "
                                        "branche, consigné(s) sous son nouveau nom : {cles}",
                                        controle=c, n=len(consignees), cles="; ".join(consignees)))
                    nes = list((Counter(presents[c]) - Counter(de_la_base[c])).elements())
                    if nes:
                        res.append(trad("mise à jour : {controle} — {n} constat(s) né(s) sur la branche, absent(s) "
                                        "de la branche par défaut, non toléré(s) : à corriger ({cles})",
                                        controle=c, n=len(nes), cles="; ".join(nes)))
                    presents[c] = gardes
        toutes = {**existantes, **presents}
        lignes = ["[adoption.tolerated]",
                  trad("# Les constats présents à l'adoption, que `warn_only` tolère : toute autre erreur de ces\n"
                       "# contrôles échoue. En retirer durcit (libre) ; en ajouter assouplit (demande validée).")]
        for c, cles in toutes.items():
            lignes.append(f"{json.dumps(c, ensure_ascii=False)} = [")
            lignes += [f"    {json.dumps(k, ensure_ascii=False)}," for k in cles]
            lignes.append("]")
        texte = _TABLE_TOLERES.sub("", texte).rstrip("\n") + "\n\n" + "\n".join(lignes) + "\n"
        gf.write_text(texte, encoding="utf-8")
        for c in manquants:
            if mise_a_jour:
                res.append(trad("mise à jour : {controle} était désarmé en entier par l'adoption ; ses {n} "
                                "constat(s) présent(s) sont consignés comme tolérés (`[adoption.tolerated]`), et "
                                "tout constat nouveau échouera désormais (B-0180)", controle=c, n=len(presents[c])))
        projet = config.Projet.charger(cible)
    if not contexte.tolerances(projet) and (not mise_a_jour or projet.gf("adoption") is not None):
        # Une adoption vide le dit : sans cette ligne, l'agent ne savait
        # qu'à l'essai à blanc qu'il n'y avait rien à inscrire (B-0195).
        res.append(trad("adoption : aucun contrôle en `[adoption] warn_only`, aucun constat à tolérer : rien à "
                        "inscrire"))
    return res + contexte.bilan_adoption(projet)


def _audit(cible: Path) -> tuple[int, list[str]]:
    """Les contrôles de la CI, en bref : ce qui échoue ou avertit. Rend le
    code de sortie et les contrôles en échec."""
    r = subprocess.run([sys.executable, str(cible / config.LANCEUR), "check", "--stage", "ci", "--short"],
                       cwd=cible, capture_output=True, text=True)
    print(r.stdout, end="")
    if r.stderr:
        print(r.stderr, end="", file=sys.stderr)
    return r.returncode, en_echec_dans(r.stdout)


def note_d_audit() -> str:
    """Ce que l'audit n'a pas lancé : il lance les contrôles, pas les
    capacités de l'adaptateur (B-0168)."""
    return trad("(l'audit lance les contrôles du socle, pas les capacités de l'adaptateur : la compilation et les "
                "tests du projet n'ont pas été lancés ; `python3 .socle/socle verify --fast` les lance)")


def et_maintenant(cible: Path, mise_a_jour: bool, echecs: list[str], notes: list[str] | tuple = ()) -> list[str]:
    """Ce qui reste à l'humain après l'installation, dans l'ordre où le
    faire : chaque étape avec sa commande. `notes` : les identifiants des
    notes de version que la mise à jour apporte, que le message de commit
    nomme pour la session suivante (ADR-0078)."""
    from socle import hooks

    projet = config.Projet.charger(cible)
    etapes = []
    if "protege.fichiers" in echecs and os.environ.get(hooks.SESSION_CLOUD) == "true":
        # En session cloud, l'humain n'a pas de terminal, et la session qui a
        # ajouté le dépôt du socle ne se reprend pas (B-0107). Aucune session
        # ne commite les fichiers protégés avant la demande : le hook avant
        # commit les refuse (B-0152). Ses trois cas, chacun sur son
        # sous-point : celui qui s'applique se lit sans relire les autres
        # (B-0434).
        cas = [trad("la branche par défaut exige la CI du socle : poussée, la demande laisse commiter et pousser ces "
                    "fichiers ; la CI les refuse jusqu'à la réponse, et l'humain les lit dans la pull request "
                    "(D-0071) ;"),
               trad("elle ne l'exige pas : ils restent dans l'arbre jusqu'à la réponse, puis se commitent avec "
                    "elle ;"),
               trad("Une session qui a dû ajouter le dépôt du socle ne se reprend pas, et n'y commite les fichiers "
                    "protégés qu'après la demande, que le hook avant commit exige : si la branche par défaut exige "
                    "la CI du socle, y poser la demande, puis commiter en deux temps comme à l'étape du commit, "
                    "pousser la branche et ouvrir la pull request, d'une traite et sans rien attendre, l'humain "
                    "répondant dans une session neuve sur le seul dépôt du projet, sur cette branche ; sinon, n'y "
                    "rien commiter, et refaire la mise à jour dans une session neuve sur le seul dépôt du projet, "
                    "le dépôt du socle cloné sans y être ajouté")]
        etapes.append(trad("approuver les fichiers protégés que la mise à jour a changés : en session cloud, "
                           "l'humain n'a pas de terminal pour `socle approve` ; poser une demande qui cite chaque "
                           "fichier protégé changé et son empreinte, que l'humain valide dans la conversation. La "
                           'poser par `python3 .socle/socle new request "<décision>"`, qui en dit le contrat, celui '
                           "du moteur nouveau, en ajoutant `--protected`, qui y écrit chaque fichier sur sa ligne, "
                           "son chemin et son empreinte sans rien d'autre : ces lignes ne comptent pas dans le budget "
                           "de la demande. Poussée seule d'abord, la demande est jugée par la CI avec le moteur "
                           "d'avant, qui peut encore compter ces lignes dans son budget et la refuser : ce refus cesse "
                           "une fois les fichiers protégés commités, avec le moteur nouveau. Puis, selon le cas :")
                      + "".join(f"\n     - {c}" for c in cas))
    elif "protege.fichiers" in echecs:
        etapes.append(trad("approuver les fichiers protégés que la mise à jour a changés (la liste s'affiche, "
                           'à confirmer) : `python3 .socle/socle approve --text "Mise à jour du socle '
                           '{version}"`', version=VERSION))
    autres = [c for c in echecs if c not in ATTENTES_DE_L_HUMAIN]
    if autres:
        etapes.append(trad("{n} contrôle(s) en échec ci-dessus ({liste}) : les corriger, ou relancer "
                           "l'installation avec `--adoption`, qui les passe en avertissement sur l'existant",
                           n=len(autres), liste=', '.join(autres)))
    demandes = cible / projet.chemins.demandes
    if not mise_a_jour and not (demandes.is_dir() and any(demandes.glob("D-*.md"))):
        etapes.append(trad("décrire le projet à l'agent : `python3 .socle/socle init --brief <document> "
                           "--repo` (sans document : `--repo` seul ; un dépôt vide : sans option)"))
    ci = verification.commandes_ci(projet)
    if ci and not mise_a_jour:
        # La CI installe les outils de l'adaptateur ; l'environnement de
        # l'agent en a besoin aussi. En session cloud, le hook de démarrage
        # s'en charge ensuite (D-0048), pas dans la session qui installe.
        etapes.append(trad("donner à l'agent les outils que la CI installe : {commandes}, là où il travaille ; en "
                           "session cloud, dans le script d'installation de l'environnement ou par l'agent, pour "
                           "cette session seulement : le hook de démarrage du socle les installe ensuite dans "
                           "chaque session neuve", commandes=" ; ".join(f"`{x}`" for x in ci)))
    attente = verification.commandes_en_attente(projet)
    if attente and not mise_a_jour:
        etapes.append(trad("ne pas encore lancer les outils de la CI qui attendent leur fichier de build : {ligne}",
                           ligne=verification.attente_dite(attente)))
    # L'audit n'a lancé que les contrôles : la vérification rapide lance les
    # capacités de l'adaptateur, avant que rien ne parte (B-0168).
    verifier = trad(". Avant de commiter, lancer `python3 .socle/socle verify --fast` : il lance la compilation et "
                    "les tests de l'adaptateur, que l'audit n'a pas lancés")
    if not mise_a_jour:
        verifier += trad(". S'ils échouent pour une raison que l'adaptateur porte (ses commandes, lancées à la "
                         "racine) : l'adaptateur posé est protégé, et ne se corrige plus à la main. Laisser l'essai "
                         "sur sa branche, commité, revenir à la branche de départ par `git switch`, jamais fichier "
                         "par fichier, et relancer l'installeur sur une branche neuve avec `--adapter "
                         "<fichier.toml>`")
    message = (trad("Mettre à jour le socle {version}", version=VERSION) if mise_a_jour
               else trad("Installer le socle {version}", version=VERSION))
    commande = f'git add -A && git commit -m "{message}"'
    fichier_notes = ""
    if mise_a_jour and notes:
        # Le message de commit garde les notes de la mise à jour pour une
        # session qui ne l'a pas vue passer : leurs identifiants, et le
        # fichier où les lire (sans accents graves, que les guillemets du
        # shell exécuteraient).
        fichier_notes = fichier_des_notes(cible / projet.dossier_moteur / "socle", messages.langue())
        fichier_notes = fichier_notes.relative_to(cible).as_posix()
        commande += ' -m "' + trad("Notes de version du socle : {liste}, dans {fichier}", liste=", ".join(notes),
                                   fichier=fichier_notes) + '"'
    commande += " && git push"
    if mise_a_jour and "protege.fichiers" in echecs and os.environ.get(hooks.SESSION_CLOUD) == "true":
        # Le hook avant commit juge ce que le commit contient : la note qui
        # cite un fichier protégé part avec lui, la demande avant eux (B-0148).
        etapes.append(trad('dans la session qui pose la demande, commiter en deux temps : d\'abord la demande '
                           'seule, qui ne cite que ce qui est déjà commité, hors les fichiers protégés qu\'elle '
                           'approuve, et la pousser ; puis, quand elle le permet, les fichiers protégés avec ce qui '
                           'les cite (journal, chantier actif) : `{commande}`. Le hook avant commit refuse une '
                           'référence, chemin ou identifiant, que le commit ne contient pas', commande=commande)
                       + verifier)
    else:
        etapes.append(trad("commiter puis pousser : `{commande}`", commande=commande) + verifier)
    if mise_a_jour and notes:
        etapes.append(trad("ouvrir l'agent dans le projet : il lit l'état au démarrage ; s'il n'a pas lancé lui-même "
                           "cette mise à jour, lui dire de lire ses notes de version ({liste}, dans `{fichier}`) et de "
                           "faire ce que chacune demande", liste=", ".join(notes), fichier=fichier_notes))
    else:
        etapes.append(trad("ouvrir l'agent dans le projet : il lit l'état au démarrage") if mise_a_jour
                      else trad("ouvrir l'agent dans le projet : il lit l'état au démarrage, et te donne le lien des "
                                "questions de départ, une demande à laquelle tu réponds dans la conversation"))
    if not mise_a_jour and not str(projet.pol("human", "name", defaut="") or "").strip():
        # Sans lui, chaque réponse relayée doit nommer l'humain (`--by`).
        etapes.append(trad("écrire ton nom dans `{politique}` (`[human] name`) avant de fusionner l'installation : "
                           "il signe les réponses que l'agent relaie. En session cloud, l'identité git est celle "
                           "de l'agent, que l'installeur ne prend pas ; `--human <nom>` le donne à l'installation",
                           politique=projet.chemins.politique))
    if not mise_a_jour:
        from socle import state as etat

        page = etat.page_protection(projet)
        # L'auteur d'une pull request ne peut pas l'approuver, et l'agent ouvre
        # les siennes au nom de l'humain : seul, il ne fusionnerait plus (B-0093).
        etapes.append(trad("après ce premier push, protéger la branche par défaut : un ensemble de règles qui y "
                           "exige la CI « {ci} » ({page}) ; sans lui, une CI rouge n'empêche pas de fusionner, et "
                           "`socle state` le signale. La revue des propriétaires du code ne s'y ajoute que si un "
                           "autre humain relit : l'auteur d'une pull request ne peut pas l'approuver, et l'agent "
                           "ouvre les siennes au nom de l'humain. Dans les réglages généraux, cocher « Automatically "
                           "delete head branches » : une branche fusionnée s'efface alors seule",
                           ci=etat.nom_de_la_ci(projet), page=page or trad("réglages du dépôt")))
    etapes.append(trad("ensuite, tes gestes, chacun avec sa commande : `python3 .socle/socle help`"))
    return etapes
