"""Ce qui revient à l'humain : les décisions qu'il doit prendre et les actions
que lui seul peut faire.

Quatre sources, toutes dérivées, rien de recopié :
- les demandes en attente de réponse (décisions) ;
- les défauts du socle notés dans le backlog (`pour : socle`), à envoyer par
  une issue déjà remplie (`socle defects`) ;
- les entrées du backlog marquées `pour : humain` (actions déclarées : un
  réglage de GitHub, un fichier à fournir, une action que le hook refuse à
  l'agent), qui n'attendent plus aucune autre entrée ni demande ;
- ce qui se calcule : les branches distantes que la branche par défaut,
  ou la branche de travail poussée, contient en entier, donc supprimables
  sans rien perdre — une action distante que le hook refuse à l'agent ;
  celles de l'agent, il les supprime lui-même (`socle prune-branches`).

La liste sert deux fois : dans l'état dérivé au démarrage, et dans le récap
que le hook de fin de tour exige quand l'agent a agi.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from socle import config, requests as demandes, language as langue, links as liens, memory as memoire, utils as outils
from socle.messages import a_traduire, trad

# Les lignes qu'un récap de fin d'intervention doit contenir : ce qui revient
# à l'humain, puis la suite ; en gras
# (`**Pour toi** :`) aussi.
MARQUEURS_RECAP = {
    "Pour toi :": r"(?im)^[\W_]*pour toi[\s*_]*:",
    "Ensuite :": r"(?im)^[\W_]*ensuite[\s*_]*:",
}
# Les mêmes, quand la mémoire du projet est en anglais.
MARQUEURS_RECAP_EN = {
    "For you:": r"(?im)^[\W_]*for you[\s*_]*:",
    "Next:": r"(?im)^[\W_]*next[\s*_]*:",
}
# La clôture ouvrante d'un bloc de code délimité : trois accents graves ou
# trois tildes au moins, en début de ligne ; une clôture d'accents graves
# n'en porte pas d'autre sur sa ligne, sinon c'est du code en ligne. Les
# lignes du récap ne se cherchent pas dans un tel bloc (ADR-0089).
CLOTURE_OUVRANTE = re.compile(r"^[ \t]*(?P<cloture>`{3,}(?=[^`]*$)|~{3,})")


# Le genre d'un élément, dit dans la langue du projet à l'affichage.
GENRES = {"décision": a_traduire("décision"), "action": a_traduire("action"), "réponse": a_traduire("réponse")}


@dataclass
class Element:
    genre: str  # « décision », « action » ou « réponse »
    quoi: str
    lien: str = ""  # où l'humain le lit, quand c'est un fichier poussé
    attend: tuple[str, ...] = ()  # ce qu'une action attend encore, par identifiant


def branches_a_supprimer(projet: config.Projet) -> list[str]:
    """Les branches distantes que la branche par défaut contient en entier :
    jamais la branche par défaut, ni la branche de travail, ni celles que la
    politique garde (`[human] keep_branches`). Calculé sur le dernier fetch."""
    racine = projet.racine
    defaut = outils.branche_par_defaut(racine)
    if not defaut or not defaut.startswith("origin/"):
        return []
    courante = outils.git(racine, "rev-parse", "--abbrev-ref", "HEAD", check=False).strip()
    garder = projet.pol("human", "keep_branches", defaut=[]) or []
    res = []
    refs = outils.git(racine, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin", check=False)
    for ref in refs.split():
        nom = ref.removeprefix("origin/")
        if ref in ("origin", "origin/HEAD", defaut) or nom == courante or outils.correspond(nom, garder):
            continue
        absents = outils.git(racine, "rev-list", "--count", f"{defaut}..{ref}", check=False).strip()
        if absents == "0":
            res.append(nom)
    return sorted(res)


def branches_au_contenu_dans_le_defaut(projet: config.Projet) -> list[str]:
    """Les branches distantes que la branche par défaut ne contient pas par
    leurs commits, mais par leur contenu : chaque fichier qu'elles ont changé
    depuis leur base commune y est, identique, arrivé par un autre commit
    (une fusion par squash, un commit refait). Les supprimer ne perd que
    leurs commits propres (B-0445). Mêmes exceptions que
    `branches_a_supprimer`, et calculé comme elle sur le dernier fetch ; la
    suppression par l'agent n'en juge pas (ADR-0114)."""
    racine = projet.racine
    defaut = outils.branche_par_defaut(racine)
    if not defaut or not defaut.startswith("origin/"):
        return []
    courante = outils.branche_courante(racine) or ""
    garder = projet.pol("human", "keep_branches", defaut=[]) or []
    res = []
    refs = outils.git(racine, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin", check=False)
    for ref in refs.split():
        nom = ref.removeprefix("origin/")
        if ref in ("origin", "origin/HEAD", defaut) or nom == courante or outils.correspond(nom, garder):
            continue
        if outils.git(racine, "rev-list", "--count", f"{defaut}..{ref}", check=False).strip() in ("", "0"):
            continue
        if _au_contenu(racine, defaut, ref):
            res.append(nom)
    return sorted(res)


def _au_contenu(racine, defaut: str, ref: str) -> bool:
    """Chaque fichier que `ref` a changé depuis sa base commune avec
    `defaut` y est, identique. Un diff en échec (un clone partiel sans ses
    arbres, par exemple) ne dit rien : non (la revue de L-0077)."""
    base = outils.git(racine, "merge-base", defaut, ref, check=False).strip()
    if not base:
        return False
    try:
        changes = set(outils.git(racine, "diff", "--no-renames", "--name-only", base, ref).split("\n"))
        differents = set(outils.git(racine, "diff", "--no-renames", "--name-only", defaut, ref).split("\n"))
    except outils.ErreurGit:
        return False
    return not (changes & differents) - {""}


def touche_les_tiers(projet: config.Projet, defaut: str, ref: str) -> bool:
    """Un commit propre à `ref` touche-t-il un chemin de `[thirdparty]
    paths` ? Ses commits propres : ceux de sa ligne de premiers parents, de
    sa tête jusqu'à la ligne de premiers parents de `defaut`, sans les
    fusions. Une tête sur cette ligne n'en a aucun. Dans le doute (git en
    échec, aucune ligne commune) : oui, la branche reste gardée."""
    tiers = projet.chemins_tiers()
    if not tiers:
        return False
    racine = projet.racine
    try:
        principale = set(outils.git(racine, "rev-list", "--first-parent", defaut).split())
        ligne = outils.git(racine, "rev-list", "--first-parent", ref).split()
    except outils.ErreurGit:
        return True
    depart = next((c for c in ligne if c in principale), None)
    if depart is None:
        return True
    try:
        fichiers = outils.git(racine, "log", "--first-parent", "--no-merges", "--no-renames", "--format=",
                              "--name-only", f"{depart}..{ref}").split("\n")
    except outils.ErreurGit:
        return True
    return any(f and outils.correspond(f, tiers) for f in fichiers)


def branches_gardees_a_supprimer(projet: config.Projet) -> list[str]:
    """Les branches distantes que `[human] keep_branches` garde, que la
    branche par défaut contient, par leurs commits ou par leur contenu
    (comme `branches_au_contenu_dans_le_defaut`), et dont aucun commit
    propre ne touche un chemin de `[thirdparty] paths` (`touche_les_tiers`) :
    rien de l'outil tiers qu'elles gardaient n'y est (B-0463, D-0303). Sans
    chemin tiers déclaré, rien ne distingue une branche gardée exprès :
    aucune. Elles reviennent à l'humain, jamais à la suppression par
    l'agent. Calculé sur le dernier fetch."""
    racine = projet.racine
    garder = projet.pol("human", "keep_branches", defaut=[]) or []
    defaut = outils.branche_par_defaut(racine)
    if not garder or not projet.chemins_tiers() or not defaut or not defaut.startswith("origin/"):
        return []
    courante = outils.branche_courante(racine) or ""
    res = []
    refs = outils.git(racine, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin", check=False)
    for ref in refs.split():
        nom = ref.removeprefix("origin/")
        if ref in ("origin", "origin/HEAD", defaut) or nom == courante or not outils.correspond(nom, garder):
            continue
        absents = outils.git(racine, "rev-list", "--count", f"{defaut}..{ref}", check=False).strip()
        if not absents or (absents != "0" and not _au_contenu(racine, defaut, ref)):
            continue
        if not touche_les_tiers(projet, defaut, ref):
            res.append(nom)
    return sorted(res)


def branches_contenues_dans_le_travail(projet: config.Projet) -> list[tuple[str, str]]:
    """Les branches distantes que la branche de travail poussée contient en
    entier, sans que la branche par défaut les contienne : (nom, branche
    poussée qui les contient). Leur contenu est déjà sur le distant, dans
    la branche de travail : les supprimer ne le perd pas (B-0145). Mêmes
    exceptions que `branches_a_supprimer`, et calculé comme elle sur le
    dernier fetch. Une branche de travail jetable, qu'on ne fusionne pas,
    n'en garde aucune (D-0087) ; une branche au même sommet qu'elle n'est
    pas dite, chacune contenant l'autre."""
    racine = projet.racine
    defaut = outils.branche_par_defaut(racine)
    courante = outils.branche_courante(racine)
    if not defaut or not defaut.startswith("origin/") or not courante or projet.branche_jetable(courante):
        return []
    poussee = f"origin/{courante}"
    if not outils.rev_existe(racine, poussee):
        return []
    garder = projet.pol("human", "keep_branches", defaut=[]) or []
    res = []
    refs = outils.git(racine, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin", check=False)
    for ref in refs.split():
        nom = ref.removeprefix("origin/")
        if ref in ("origin", "origin/HEAD", defaut, poussee) or outils.correspond(nom, garder):
            continue
        hors_defaut = outils.git(racine, "rev-list", "--count", f"{defaut}..{ref}", check=False).strip()
        hors_travail = outils.git(racine, "rev-list", "--count", f"{poussee}..{ref}", check=False).strip()
        travail_en_plus = outils.git(racine, "rev-list", "--count", f"{ref}..{poussee}", check=False).strip()
        if hors_defaut not in ("", "0") and hors_travail == "0" and travail_en_plus not in ("", "0"):
            res.append((nom, poussee))
    return sorted(res)


# Le délai, en secondes, de la question à l'origine sur ses branches (B-0193).
DELAI_ORIGINE = 5


def branches_de_l_origine(projet: config.Projet) -> set[str] | None:
    """Les branches que l'origine a vraiment, par `git ls-remote --heads
    origin` : les références du dernier fetch gardent une branche supprimée
    sur l'origine tant qu'un fetch ne les élague pas, et l'état la donnait à
    supprimer à l'humain, qui l'avait déjà supprimée (B-0193). `None` quand
    l'origine ne répond pas dans le délai, ou en erreur : les listes restent
    alors celles du dernier fetch, et le disent. Aucune invite d'identifiants
    HTTPS ; une origine SSH qui demande une phrase de passe peut l'afficher
    sur le terminal, jusqu'au délai."""
    tetes = tetes_de_l_origine(projet, DELAI_ORIGINE)
    return None if tetes is None else set(tetes)


def tetes_de_l_origine(projet: config.Projet, delai: float) -> dict[str, str] | None:
    """Les branches que l'origine a vraiment, chacune avec sa tête, par `git
    ls-remote --heads origin` ; `None` quand elle ne répond pas dans le
    délai, ou en erreur. Aucune invite d'identifiants HTTPS."""
    refs = _references_de_l_origine(projet, delai, "--heads")
    if refs is None:
        return None
    return {ref.removeprefix("refs/heads/"): sha for ref, sha in refs.items() if ref.startswith("refs/heads/")}


def _references_de_l_origine(projet: config.Projet, delai: float, quoi: str) -> dict[str, str] | None:
    """Les références de l'origine que `quoi` choisit (`--heads`, ou un
    motif), chacune avec son commit ; `None` sans sa réponse dans le délai."""
    choix = [quoi, "origin"] if quoi.startswith("--") else ["origin", quoi]
    try:
        r = subprocess.run(["git", "ls-remote", *choix], cwd=projet.racine, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                           timeout=delai, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    except (subprocess.TimeoutExpired, OSError):
        return None
    if r.returncode != 0:
        return None
    res = {}
    for ligne in r.stdout.splitlines():
        sha, _, ref = ligne.partition("\t")
        if ref:
            res[ref] = sha.strip()
    return res


def pull_requests_de_l_origine(projet: config.Projet, delai: float) -> dict[str, int] | None:
    """La tête de chaque pull request de l'origine, avec son numéro (`git
    ls-remote origin 'refs/pull/*/head'`, que GitHub tient à jour) ; vide
    sur une origine qui n'en montre pas, `None` sans sa réponse. Elle ne dit
    pas si la pull request est ouverte ; mais une tête que la branche par
    défaut ne contient pas n'est pas fusionnée (ADR-0157)."""
    refs = _references_de_l_origine(projet, delai, "refs/pull/*/head")
    if refs is None:
        return None
    return {sha: int(ref.split("/")[2]) for ref, sha in refs.items() if re.fullmatch(r"refs/pull/\d+/head", ref)}


def pull_request_pas_fusionnee(projet: config.Projet, branche: str, portees: dict[str, int]) -> int | None:
    """Le numéro de la pull request, parmi `portees`, qui part de la branche
    distante `branche`, que la branche par défaut ne contient pas ; `None`
    s'il n'y en a pas, ou si son contenu y est déjà, identique : une fusion
    par squash."""
    tete = outils.git(projet.racine, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branche}^{{commit}}",
                      check=False).strip()
    defaut = outils.branche_par_defaut(projet.racine)
    if tete not in portees or defaut and _au_contenu(projet.racine, defaut, f"origin/{branche}"):
        return None
    return portees[tete]


# Au-delà, une branche non fusionnée qui ne bouge plus se signale (B-0112).
JOURS_INACTIVITE = 7


def branches_inactives(projet: config.Projet, jours: int = JOURS_INACTIVITE,
                       maintenant: float | None = None) -> list[tuple[str, int, int]]:
    """Les branches distantes que la branche par défaut ne contient pas, sans
    commit depuis `jours` jours : (nom, commits absents, jours d'inactivité).
    Leur travail est peut-être à livrer, peut-être à abandonner : l'humain en
    décide. Mêmes exceptions que `branches_a_supprimer` ; calculé sur le
    dernier fetch."""
    import time

    racine = projet.racine
    defaut = outils.branche_par_defaut(racine)
    if not defaut or not defaut.startswith("origin/"):
        return []
    maintenant = time.time() if maintenant is None else maintenant
    courante = outils.git(racine, "rev-parse", "--abbrev-ref", "HEAD", check=False).strip()
    garder = projet.pol("human", "keep_branches", defaut=[]) or []
    res = []
    refs = outils.git(racine, "for-each-ref", "--format=%(refname:short) %(committerdate:unix)",
                      "refs/remotes/origin", check=False)
    for ligne in refs.splitlines():
        ref, _, date = ligne.partition(" ")
        nom = ref.removeprefix("origin/")
        if ref in ("origin", "origin/HEAD", defaut) or nom == courante or outils.correspond(nom, garder):
            continue
        absents = int(outils.git(racine, "rev-list", "--count", f"{defaut}..{ref}", check=False).strip() or 0)
        age = int((maintenant - int(date or maintenant)) // 86400)
        if absents and age >= jours:
            res.append((nom, absents, age))
    return sorted(res)


def commits_cites(projet: config.Projet) -> set[str]:
    """Les SHA que la mémoire cite sous la forme `commit:`."""
    res = set()
    for f in memoire.Memoire.charger(projet.racine).fichiers.values():
        for type_, cible in memoire.references(f.texte):
            if type_ == "commit" and re.fullmatch(r"[0-9a-f]{7,40}", cible):
                res.add(cible)
    return res


def commits_cites_seuls(projet: config.Projet, branche: str, cites: set[str] | None = None) -> list[str]:
    """Les commits que la mémoire cite et que seule la branche distante
    `branche` garde : ni la branche par défaut, ni une autre branche, ni une
    étiquette, ni une pull request de l'origine ne les contient. La supprimer
    les ôterait à la CI, dont le clone ne les retrouverait plus : c'est
    arrivé à ce dépôt le 1er novembre (B-0116)."""
    racine = projet.racine
    defaut = outils.branche_par_defaut(racine)
    if not defaut:
        return []
    ref = f"refs/remotes/origin/{branche}"
    propres = outils.git(racine, "rev-list", f"{defaut}..{ref}", check=False).split()
    cites = commits_cites(projet) if cites is None else cites
    candidats = [(sha, c) for sha in sorted(cites) for c in propres if c.startswith(sha)]
    if not candidats:
        return []
    # Une pull request garde ses commits, que la CI va chercher (B-0117).
    outils.recuperer_pull_requests(racine)
    res = []
    for sha, complet in candidats:
        gardiens = outils.git(racine, "for-each-ref", "--contains", complet, "--format=%(refname)",
                              "refs/remotes/origin", "refs/tags", "refs/socle/pull", check=False).split()
        if not [g for g in gardiens if g not in (ref, "refs/remotes/origin/HEAD")]:
            res.append(sha)
    return res


# Les réponses qui n'approuvent pas ce qu'une demande soumet.
NON_APPROBATIONS = ("refuser", "contexte-insuffisant")


def specifications_non_soumises(projet: config.Projet, toutes: list | None = None) -> list[str]:
    """Les spécifications que le projet déclare (`[specs] paths` des
    garde-fous) et qu'aucune demande ne soumet à l'humain : ni en attente,
    ni approuvée (D-0066). Le pilote avait écrit le code de deux d'entre
    elles sans que l'humain les ait vues."""
    motifs = projet.gf("specs", "paths", defaut=[]) or []
    if not motifs:
        return []
    textes = [d.texte for d in (demandes.toutes(projet.racine) if toutes is None else toutes)
              if d.reponse is None or langue.reponse(str(d.reponse.get("reponse", ""))) not in NON_APPROBATIONS]
    return [c for c in outils.filtrer(outils.fichiers_courants(projet.racine), motifs)
            if not any(c in t for t in textes)]


def a_faire(projet: config.Projet, pour_l_agent: list[str] | None = None,
            plus_tard: list[Element] | None = None,
            tenues: dict[str, list[str]] | None = None,
            arrives: dict[str, int] | None = None) -> list[Element]:
    """Ce qui revient à l'humain. Les branches de l'agent déjà contenues
    ailleurs ne lui reviennent pas : l'agent les supprime (`socle
    prune-branches`, ADR-0114) ; `pour_l_agent`, s'il est donné, les reçoit.
    Une action déclarée qui attend encore une autre entrée ou une demande ne
    lui revient pas encore (ADR-0188) ; `plus_tard`, s'il est donné, la
    reçoit. Une branche distante qu'une entrée ouverte du backlog garde ne
    revient à personne (ADR-0195) ; `tenues`, s'il est donné, reçoit celles
    que le dernier fetch montre, avec leurs entrées. Un défaut du socle que
    son dépôt a déjà reçu ne lui revient plus (ADR-0197) ; `arrives`, s'il est
    donné, reçoit ceux-là, avec leur issue."""
    from socle import branches, defects as defauts

    res = []
    toutes = demandes.toutes(projet.racine)
    for d in toutes:
        if d.reponse is None and d.statut == "en attente" and d.entree:
            url, _ = liens.lien(projet, d.chemin)
            res.append(Element("décision", f"{d.id} — {d.entree.titre}", url or trad("(pas encore poussée : pas de lien)")))
    for c in specifications_non_soumises(projet, toutes):
        url, _ = liens.lien(projet, c)
        res.append(Element("action", trad("approuver la spécification `{chemin}` : aucune demande ne vous l'a "
                                          "soumise ; l'agent la soumet", chemin=c), url or ""))
    mem = memoire.Memoire.charger(projet.racine)
    recus = defauts.recus(projet, defauts.a_envoyer(mem))
    if arrives is not None:
        arrives.update(recus)
    envoi = defauts.pour_l_humain(mem, recus)
    if envoi:
        # La commande, pas le lien : une ligne de l'état se coupe à 1 000
        # octets, et un lien coupé ne s'ouvre plus (ADR-0192).
        res.append(Element("action", envoi, trad("le lien à lui donner : `{commande}`", commande=defauts.COMMANDE)))
    g = memoire.Graphe(mem)
    for e in mem.entrees(memoire.BACKLOG):
        if e.archivee or e.statut in memoire.BACKLOG_CLOS:
            continue
        if memoire.pour_l_humain(e):
            attend = tuple(g.attend(e.id))
            if attend and plus_tard is None:
                continue
            # Le lien de l'entrée, où vit son mode d'emploi : commandes,
            # résultats attendus.
            url, _ = liens.lien(projet, e.id)
            (plus_tard if attend else res).append(
                Element("action", f"{e.id} — {e.titre}", url or trad("(pas encore poussé : pas de lien)"), attend))
    depot = liens.url_depot(projet)
    page = f"{depot}/branches" if depot else ""
    par_le_backlog = memoire.branches_gardees(mem)
    if tenues is not None:
        tenues.update((b, ids) for b, ids in sorted(par_le_backlog.items())
                      if outils.rev_existe(projet.racine, f"refs/remotes/origin/{b}"))
    a_supprimer = [b for b in branches_a_supprimer(projet) if b not in par_le_backlog]
    contenues = [(b, p) for b, p in branches_contenues_dans_le_travail(projet) if b not in par_le_backlog]
    au_contenu = [b for b in branches_au_contenu_dans_le_defaut(projet) if b not in par_le_backlog]
    gardees = [b for b in branches_gardees_a_supprimer(projet) if b not in par_le_backlog]
    inactives = branches_inactives(projet)
    # Calculées sur le dernier fetch : l'origine dit celles qu'elle a encore,
    # interrogée seulement s'il y en a une à dire (B-0193).
    vivantes = (branches_de_l_origine(projet)
                if a_supprimer or contenues or au_contenu or gardees or inactives else set())
    note = ""
    disparues: list[tuple[str, int, int]] = []
    if vivantes is None:
        note = trad(" (liste du dernier fetch, que l'origine n'a pas confirmée : `git fetch --prune origin` la "
                    "rafraîchit)")
    else:
        a_supprimer = [b for b in a_supprimer if b in vivantes]
        # Une branche de travail que l'origine n'a plus ne garde rien :
        # supprimée sans fusion, la branche qu'elle contenait perdrait ses
        # commits (B-0292).
        contenues = [(b, p) for b, p in contenues if b in vivantes and p.removeprefix("origin/") in vivantes]
        au_contenu = [b for b in au_contenu if b in vivantes]
        gardees = [b for b in gardees if b in vivantes]
    # Une branche dite gardée ne se dit pas inactive en plus ; une que la
    # branche de travail disparue ne garde plus peut l'être. Une branche dont
    # la mémoire cite un commit qu'elle seule garde reste aux inactives, qui
    # disent de l'étiqueter d'abord (B-0445).
    dites = {b for b, _ in contenues}
    # Une branche que seule la branche de travail contient, et d'où part une
    # pull request pas encore fusionnée, reste jusqu'à la fusion : la
    # supprimer fermerait la pull request (B-0491, ADR-0157).
    if contenues and vivantes is not None:
        portees = pull_requests_de_l_origine(projet, DELAI_ORIGINE) or {}
        contenues = [(b, p) for b, p in contenues if pull_request_pas_fusionnee(projet, b, portees) is None]
    cites_du_contenu = commits_cites(projet) if au_contenu or gardees else set()
    au_contenu = [b for b in au_contenu if b not in dites and not commits_cites_seuls(projet, b, cites_du_contenu)]
    gardees = [b for b in gardees if not commits_cites_seuls(projet, b, cites_du_contenu)]
    dites |= set(au_contenu)
    inactives = [i for i in inactives if i[0] not in dites]
    # Celles de l'agent, il les supprime lui-même ; un refus de l'origine
    # les redonne à l'humain.
    agent = set(branches.pour_l_agent(projet, a_supprimer + [b for b, _ in contenues]))
    a_supprimer = [b for b in a_supprimer if b not in agent]
    contenues = [(b, p) for b, p in contenues if b not in agent]
    if pour_l_agent is not None:
        pour_l_agent.extend(sorted(agent))

    def refusee(b: str) -> str:
        r = branches.refus_actuel(projet, b)
        return trad(" ; l'origine a refusé à l'agent de la supprimer ({raison})", raison=r.get("raison", "")) \
            if r else ""
    if vivantes is not None:
        disparues = [i for i in inactives if i[0] not in vivantes]
        inactives = [i for i in inactives if i[0] in vivantes]
    # Après `disparues` : une branche gardée que l'origine n'a plus laisse
    # encore dire d'étiqueter le commit cité qu'elle seule garde.
    inactives = [i for i in inactives if i[0] not in par_le_backlog]
    for b in a_supprimer:
        res.append(Element("action", trad("supprimer la branche distante `{branche}`, déjà contenue dans la branche "
                                          "par défaut", branche=b) + refusee(b) + note, page))
    for b, poussee in contenues:
        res.append(Element("action", trad("supprimer la branche distante `{branche}`, déjà contenue dans `{travail}`, "
                                          "la branche de travail poussée : son contenu ne se perd pas ; une pull "
                                          "request ouverte qui en part se fermerait avec elle", branche=b,
                                          travail=poussee) + refusee(b) + note, page))
    for b in au_contenu:
        res.append(Element("action", trad("supprimer la branche distante `{branche}` : chacun des fichiers qu'elle "
                                          "change est déjà, identique, dans la branche par défaut, arrivé par un "
                                          "autre commit ; seuls ses commits propres se perdent avec elle",
                                          branche=b) + refusee(b) + note, page))
    for b in gardees:
        res.append(Element("action", trad("supprimer la branche distante `{branche}`, que `[human] keep_branches` "
                                          "garde mais que la branche par défaut contient déjà, sans commit propre "
                                          "qui touche un chemin tiers (`[thirdparty] paths`)", branche=b) + note,
                           page))
    cites = commits_cites(projet) if inactives or disparues else set()
    # Une branche que l'origine n'a plus ne se propose plus ; mais si sa
    # référence, dans ce clone, garde seule un commit que la mémoire cite, un
    # `git fetch --prune` le perdrait : l'étiqueter d'abord (B-0116, la revue
    # de L-0017).
    for b, _, _ in disparues:
        seuls = commits_cites_seuls(projet, b, cites)
        if seuls:
            res.append(Element("action", trad(
                "étiqueter {cites}, que la mémoire cite et que seule garde, dans ce clone, la référence de la branche "
                "distante `{branche}`, que l'origine n'a plus : `{commande}` ; sans quoi un `git fetch --prune` les "
                "perd, et la CI ne les retrouve plus",
                cites=", ".join(seuls), branche=b, commande=outils.etiqueter(seuls)), page))
    for b, absents, age in inactives:
        garder = trad(" ; à garder, l'agent la nomme dans l'entrée ouverte du backlog qui dit pourquoi "
                      "(`branche : {branche}`), et elle ne revient plus tant que l'entrée est ouverte", branche=b)
        seuls = commits_cites_seuls(projet, b, cites)
        if seuls:
            res.append(Element("action", trad(
                "examiner la branche distante `{branche}` : {n} commit(s) absents de la branche par défaut, sans "
                "activité depuis {jours} jours, dont {cites}, que la mémoire cite et qu'elle seule garde ; la livrer "
                "par une pull request si son travail sert, sinon étiqueter d'abord ces commits (`{commande}`), puis "
                "la supprimer : sans quoi la CI ne les retrouve plus",
                branche=b, n=absents, jours=age, cites=", ".join(seuls), commande=outils.etiqueter(seuls)) + garder
                + note, page))
            continue
        res.append(Element("action", trad("examiner la branche distante `{branche}` : {n} commit(s) absents de la "
                                          "branche par défaut, sans activité depuis {jours} jours ; la livrer par "
                                          "une pull request si son travail sert, sinon la supprimer",
                                          branche=b, n=absents, jours=age) + garder + note, page))
    return res


def dernier_commit_agent(projet: config.Projet, profondeur: int = 500) -> str | None:
    """Le dernier commit de l'agent, en remontant depuis HEAD."""
    from socle.checks_ratchet import est_agent

    if not outils.a_des_commits(projet.racine):
        return None
    sortie = outils.git(projet.racine, "log", f"-{profondeur}", "--format=%H%x00%B%x1e", "HEAD", check=False)
    for bloc in sortie.split("\x1e"):
        sha, _, message = bloc.strip("\n").partition("\0")
        if sha and est_agent(projet, message):
            return sha
    return None


def fait_par_l_humain(projet: config.Projet) -> list[Element]:
    """Les réponses que l'humain a écrites lui-même (`socle answer` dans son
    terminal, une approbation de ses changements protégés), depuis le dernier
    commit de l'agent, commitées ou non : l'agent ne les a pas vues passer,
    et l'humain ne connaît pas toujours le numéro que la commande a donné."""
    depuis = dernier_commit_agent(projet)
    res = []
    for d in demandes.toutes(projet.racine):
        if d.reponse is None or d.reponse.get("canal") != "terminal" or not d.chemin_reponse:
            continue
        if depuis and outils.git_reussit(projet.racine, "cat-file", "-e", f"{depuis}:{d.chemin_reponse}"):
            continue
        r = d.reponse
        quoi = (f"{d.id} — {d.entree.titre if d.entree else d.chemin} : « {r.get('reponse', '')} »"
                f" ({', '.join(x for x in (str(r.get('par', '')), str(r.get('date', ''))) if x)})")
        url, _ = liens.lien(projet, d.chemin)
        res.append(Element("réponse", quoi, url or trad("(pas encore poussée : pas de lien)")))
    return res


def genre(e: Element) -> str:
    """Le genre d'un élément dans la langue du projet."""
    return trad(GENRES[e.genre]) if e.genre in GENRES else e.genre


def lignes(e: Element) -> list[str]:
    """Un élément de ce qui revient à l'humain : son genre et ce qu'il est,
    avec ce qu'il attend encore, puis son lien."""
    attend = trad(" ; attend {liste}", liste=", ".join(e.attend)) if e.attend else ""
    return [f"  {genre(e)} : {e.quoi}{attend}"] + ([f"    {e.lien}"] if e.lien else [])


def texte(elements: list[Element]) -> list[str]:
    """Ce qui revient à l'humain, chaque élément avec son lien (l'état du
    démarrage les plafonne lui-même)."""
    if not elements:
        return [trad("ce qui revient à l'humain : rien")]
    return [trad("ce qui revient à l'humain : {n}", n=len(elements))] + [l for e in elements for l in lignes(e)]


def dernier_message(transcript: Path) -> str | None:
    """Le texte du dernier message de l'agent, lu dans le transcript JSONL de
    Claude Code. `None` si illisible : le format appartient à l'agent, le
    moteur ne fait que le lire."""
    objets = _objets_du_transcript(transcript)
    if objets is None:
        return None
    return next((t for t in map(_texte_de_l_agent, reversed(objets)) if t is not None), None)


def message_refuse(transcript: Path) -> str | None:
    """Le message de l'agent que la fin de tour a refusé en dernier, quand un
    autre message de l'agent l'a suivi : le dernier avant le dernier refus du
    hook `Stop` que le transcript garde (une pièce jointe
    `hook_blocking_error`). `None` sans message après ce refus, sans refus,
    ou si le transcript est illisible : le format appartient à l'agent
    (B-0371)."""
    objets = _objets_du_transcript(transcript)
    if objets is None:
        return None
    suivi = refuse = False
    for obj in reversed(objets):
        if refuse:
            texte = _texte_de_l_agent(obj)
            if texte is not None:
                return texte
        elif _refus_de_fin_de_tour(obj):
            if not suivi:
                return None
            refuse = True
        elif _texte_de_l_agent(obj) is not None:
            suivi = True
    return None


def _objets_du_transcript(transcript: Path) -> list[dict] | None:
    """Les enregistrements du transcript JSONL de Claude Code, dans l'ordre ;
    une ligne illisible est sautée. `None` si le fichier ne se lit pas."""
    try:
        lignes = transcript.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    objets = []
    for ligne in lignes:
        try:
            obj = json.loads(ligne)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            objets.append(obj)
    return objets


def _texte_de_l_agent(obj: dict) -> str | None:
    """Le texte d'un enregistrement de l'agent, `None` s'il n'en porte pas
    (un appel d'outil seul, un message d'un autre)."""
    if obj.get("type") != "assistant":
        return None
    contenu = (obj.get("message") or {}).get("content")
    if isinstance(contenu, str) and contenu.strip():
        return contenu
    if isinstance(contenu, list):
        textes = [b.get("text", "") for b in contenu if isinstance(b, dict) and b.get("type") == "text"]
        if any(t.strip() for t in textes):
            return "\n".join(textes)
    return None


def _refus_de_fin_de_tour(obj: dict) -> bool:
    """Un refus du hook `Stop`, tel que Claude Code le garde dans le
    transcript : une pièce jointe `hook_blocking_error`."""
    piece = obj.get("attachment") if obj.get("type") == "attachment" else None
    return isinstance(piece, dict) and piece.get("type") == "hook_blocking_error" \
        and piece.get("hookEvent", "Stop") == "Stop"


def _hors_des_blocs_de_code(message: str) -> str:
    """Le message sans ses blocs de code délimités, clôtures comprises : de
    la clôture ouvrante à la fermante, du même caractère, au moins aussi
    longue et seule sur sa ligne ; un bloc jamais fermé court jusqu'à la fin
    du message."""
    gardees: list[str] = []
    ouvert: str | None = None
    for ligne in message.splitlines():
        if ouvert is None:
            m = CLOTURE_OUVRANTE.match(ligne)
            if m:
                ouvert = m.group("cloture")
            else:
                gardees.append(ligne)
        elif re.fullmatch(rf"[ \t]*{re.escape(ouvert[0])}{{{len(ouvert)},}}[ \t]*", ligne):
            ouvert = None
    return "\n".join(gardees)


def pour_toi(projet: config.Projet, message: str) -> str:
    """La partie « Pour toi » du message, hors de ses blocs de code : de sa
    ligne à celle de « Ensuite », ou à la fin du message ; vide sans elle."""
    defaut = MARQUEURS_RECAP_EN if langue.du_projet(projet) == "en" else MARQUEURS_RECAP
    motifs = list(projet.pol("human", "recap_markers", defaut=defaut).values())
    texte = _hors_des_blocs_de_code(message)
    debut = re.search(motifs[0], texte) if motifs else None
    if not debut:
        return ""
    reste = texte[debut.start():]
    fin = re.search(motifs[1], reste) if len(motifs) > 1 else None
    return reste[:fin.start()] if fin and fin.start() > 0 else reste


# La langue d'une prose se lit à ses mots outils, ceux qu'une seule des
# langues du moteur emploie ; ceux que les deux partagent (« a », « on »,
# « as », « me », « but », « car », « an ») ne comptent pour aucune (B-0438).
MOTS_OUTILS = {
    "fr": frozenset((
        "le la les un une des du de et est sont été en au aux dans pour par sur avec sans qui que quoi ne pas "
        "ce cette ces cet il elle ils elles nous vous je tu se sa ses son leur leurs mais ou où plus très aussi "
        "comme lui y rien tout tous toute déjà donc cela ça celui celle dont si avant après encore puis être "
        "avoir ont était fait mon ma mes notre nos votre vos").split()),
    "en": frozenset((
        "the and is are was were be been being of to in for with without by from that this these those it its "
        "they their them we you he she his her has have had not no which who what when where will would can "
        "could should there than then into also only all any each do does did so if i our your my just about "
        "after before still").split()),
}
# Le français élide ses mots outils devant une voyelle (« l'état ») ;
# l'anglais contracte les siens après un mot (« don't », « it's »).
ELISIONS = frozenset("l d qu n s c j m t jusqu lorsqu puisqu quoiqu".split())
CONTRACTIONS = frozenset("s t re ll ve m d".split())
# Le jugement ne porte qu'au-delà de ce nombre de mots outils : un message
# plus court se lit mal, et passe.
MOTS_OUTILS_POUR_JUGER = 20
NOMS_DES_LANGUES = {"fr": a_traduire("français"), "en": a_traduire("anglais")}


def prose(message: str) -> str:
    """La prose du message : hors des blocs de code délimités, du code en
    ligne, des citations (lignes `>`, texte entre guillemets) et des liens,
    que l'agent recopie sans les écrire."""
    texte = _hors_des_blocs_de_code(message.replace("’", "'"))
    texte = "\n".join(l for l in texte.splitlines() if not l.lstrip().startswith(">"))
    for motif in (r"(`+).*?\1", r"!?\[[^\]\n]*\]\([^)\n]*\)", r"<?https?://[^\s>]+>?", r"«[^»\n]*»",
                  r"“[^”\n]*”", r"\"[^\"\n]*\""):
        texte = re.sub(motif, " ", texte)
    return texte


def mots_outils(message: str) -> dict[str, int]:
    """Le nombre de mots outils de chaque langue dans la prose du message."""
    compte = {lg: 0 for lg in MOTS_OUTILS}
    for mot in re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", prose(message).lower()):
        parties = mot.split("'")
        if len(parties) > 1 and parties[0] in ELISIONS:
            compte["fr"] += 1
            parties = parties[1:]
        elif len(parties) > 1 and parties[-1] in CONTRACTIONS:
            compte["en"] += 1
            parties = parties[:-1]
        for p in parties:
            for lg, mots in MOTS_OUTILS.items():
                compte[lg] += p in mots
    return compte


def langue_de_la_prose(message: str) -> str | None:
    """La langue que parle surtout la prose du message, à la part de ses mots
    outils : plus de la moitié. `None` en deçà de `MOTS_OUTILS_POUR_JUGER`,
    ou sans langue majoritaire (B-0438)."""
    compte = mots_outils(message)
    total = sum(compte.values())
    if total < MOTS_OUTILS_POUR_JUGER:
        return None
    lg, n = max(compte.items(), key=lambda x: x[1])
    return lg if 2 * n > total else None


def autre_langue(projet: config.Projet, message: str) -> str | None:
    """La langue du message quand sa prose parle surtout une autre langue que
    celle du projet ; `None` sinon. Les messages, les récaps et la mémoire
    s'écrivent dans la langue du projet, même quand l'outil relance dans une
    autre (B-0438)."""
    lg = langue_de_la_prose(message)
    return lg if lg and lg != langue.du_projet(projet) else None


def recap_manquant(projet: config.Projet, message: str) -> list[str]:
    """Les lignes du récap absentes du message ; vide, le récap est complet.
    Elles se cherchent hors des blocs de code délimités : une sortie collée
    dans un bloc ne tient pas lieu de récap (ADR-0089)."""
    defaut = MARQUEURS_RECAP_EN if langue.du_projet(projet) == "en" else MARQUEURS_RECAP
    marqueurs = projet.pol("human", "recap_markers", defaut=defaut)
    texte = _hors_des_blocs_de_code(message)
    return [nom for nom, motif in marqueurs.items() if not re.search(motif, texte)]


def prochaines_etapes(projet: config.Projet) -> str:
    """La section « Prochaines étapes » du chantier actif, telle qu'écrite."""
    texte = outils.lire_a(projet.racine, None, projet.chemins.actif) or ""
    m = re.search(r"^##\s+(?:Prochaines étapes|Next steps)\s*$(.*?)(?=^##\s|\Z)", texte, re.M | re.S)
    return m.group(1).strip() if m else ""
