"""L'état dérivé : calculé à chaque démarrage de session et après chaque
compactage, jamais écrit à la main.

Tout ce qui est imprimé ici vient de git, de la mémoire ou de la trace des
hooks : rien n'est recopié, donc rien ne peut vieillir. Ce script ne doit
jamais empêcher une session de démarrer : un échec se traduit par une ligne
en moins, jamais par un code non nul.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from collections import Counter
from dataclasses import dataclass
from itertools import accumulate
from pathlib import Path
from typing import Callable

from socle import config, requests as demandes, memory as memoire, public_copy as copie, utils as outils
from socle.messages import a_traduire, trad


# L'ordre où se dit l'exécution d'un commit qui en a plusieurs (la CI, la
# distribution) : un échec d'abord, puis ce qui tourne encore, puis le
# succès, puis ce qui n'a pas tourné (B-0334).
ECHECS_CI = ("failure", "cancelled", "timed_out", "startup_failure", "action_required")


def _rang_ci(r: dict) -> int:
    if r.get("conclusion") in ECHECS_CI:
        return 0
    if r.get("status") != "completed":
        return 1
    return 2 if r.get("conclusion") == "success" else 3


def _ligne_ci(racine, sha: str) -> str:
    """L'état de la CI du commit de tête, si `gh` est là et authentifié.
    Ses exécutions se cherchent par le commit (`--commit`), et non par la
    branche, dont la dernière peut être celle d'un commit d'avant : après la
    fusion, la branche repartie de la branche par défaut disait encore
    l'ancienne tête (B-0334). Un commit qui en a plusieurs dit la pire :
    `success sur <sha>` n'est dit qu'une fois toutes réussies. Sinon on le
    dit : le moteur n'exige aucun service externe."""
    if not shutil.which("gh"):
        return trad("non disponible localement (gh absent) — voir la pull request")
    try:
        p = subprocess.run(
            ["gh", "run", "list", "--commit", sha, "--limit", "20",
             "--json", "status,conclusion,workflowName,headSha"],
            cwd=racine, capture_output=True, text=True, timeout=8,
        )
    except (subprocess.TimeoutExpired, OSError):
        return trad("non disponible (gh ne répond pas)")
    if p.returncode != 0 or not p.stdout.strip():
        return trad("non disponible (gh non authentifié, ou en erreur)")
    try:
        executions = [r for r in json.loads(p.stdout) if isinstance(r, dict)]
    except (ValueError, TypeError):
        return trad("non disponible (réponse illisible)")
    if not executions:
        return trad("aucune exécution sur {sha}, le commit de tête", sha=sha[:7])
    r = min(executions, key=_rang_ci)
    return trad("{ci} : {etat} sur {sha}", ci=r.get("workflowName"), etat=r.get("conclusion") or r.get("status"),
                sha=(r.get("headSha") or sha)[:7])


def _gh_json(racine, chemin: str):
    """Une réponse de l'API de GitHub par `gh`, ou `None`."""
    import json

    try:
        p = subprocess.run(["gh", "api", chemin], cwd=racine, capture_output=True, text=True, timeout=5)
        return json.loads(p.stdout) if p.returncode == 0 else None
    except (subprocess.TimeoutExpired, OSError, ValueError):
        return None


def controles_reussis(racine, depot: str, sha: str, raisons: list[str] | None = None) -> bool:
    """GitHub dit-il finis et réussis tous les contrôles du commit `sha` de
    `depot` ? Faux dès qu'il en manque un, ou que GitHub ne le dit pas en
    entier : un travail en cours, en échec, annulé ou neutre, une exécution
    pas finie, dont un travail qui en attend un autre n'existe pas encore,
    un statut externe pas réussi, aucun travail. Un travail sauté par sa
    condition ne retient rien, si au moins un autre a réussi (D-0387) ; sauté
    parce qu'un autre a échoué, c'est cet échec qui retient. `raisons` reçoit
    ce qui manque, dit pour l'agent. Trois lectures à la fois, cinq secondes
    au plus (T-0415)."""
    from concurrent.futures import ThreadPoolExecutor

    def non(raison: str) -> bool:
        if raisons is not None:
            raisons.append(raison)
        return False

    commit = f"repos/{depot}/commits/{sha}"
    chemins = [f"{commit}/check-runs?per_page=100", f"{commit}/check-suites?per_page=100", f"{commit}/status"]
    with ThreadPoolExecutor(len(chemins)) as lecteurs:
        travaux, suites, statuts = lecteurs.map(lambda chemin: _gh_json(racine, chemin), chemins)

    def liste(reponse, cle: str) -> list | None:
        elements = reponse.get(cle) if isinstance(reponse, dict) else None
        entiere = isinstance(elements, list) and reponse.get("total_count") == len(elements)
        return elements if entiere and all(isinstance(x, dict) for x in elements) else None

    def pas_passes(elements: list) -> list:
        return [x for x in elements
                if x.get("status") != "completed" or x.get("conclusion") not in ("success", "skipped")]

    def dits(elements: list, nom) -> str:
        # Un nom vient du projet ou d'une application : une ligne, bornée.
        textes = [f"« {' '.join(str(nom(x)).split())[:60]} » "
                  f"({x.get('conclusion' if x.get('status') == 'completed' else 'status')})" for x in elements]
        return ", ".join(textes[:3]) + (f" (+ {len(textes) - 3})" if len(textes) > 3 else "")

    travaux, suites = liste(travaux, "check_runs"), liste(suites, "check_suites")
    if travaux is None or suites is None or not isinstance(statuts, dict):
        return non(trad("une réponse de GitHub manque, ou n'est pas entière"))
    if not travaux:
        return non(trad("aucun travail sur ce commit"))
    if retenus := pas_passes(travaux):
        return non(trad("travaux pas réussis : {liste}", liste=dits(retenus, lambda x: x.get("name"))))
    if statuts.get("total_count") != 0 and statuts.get("state") != "success":
        return non(trad("statuts externes : {etat}", etat=statuts.get("state")))
    # Une application installée qui ne juge rien laisse une suite vide, en
    # attente pour toujours ; celles de GitHub Actions sont ses exécutions.
    suites = [s for s in suites if s.get("latest_check_runs_count") != 0
              or (s.get("app") or {}).get("slug") == "github-actions"]
    if retenues := pas_passes(suites):
        return non(trad("exécutions pas finies ou pas réussies : {liste}",
                        liste=dits(retenues, lambda x: (x.get("app") or {}).get("slug"))))
    if not any(x.get("conclusion") == "success" for x in travaux):
        return non(trad("tous les travaux sont sautés, aucun n'a réussi"))
    return True


def nom_de_la_ci(projet: config.Projet) -> str:
    """Le nom du travail de la CI du socle, tel que GitHub l'exige."""
    return outils.nom_du_travail(outils.lire_a(projet.racine, None, ".github/workflows/socle.yml") or "") or "Socle"


# Ce que la ligne « branche » de l'état dit du push forcé et de la
# suppression de la branche par défaut : refusés par GitHub, permis, ou
# inconnus (B-0317).
GARDES = {
    "push_force": {True: a_traduire(" ; push forcé refusé"), False: a_traduire(" ; push forcé PERMIS"),
                   None: a_traduire(" ; push forcé : inconnu")},
    "suppression": {True: a_traduire(" ; suppression refusée"), False: a_traduire(" ; suppression PERMISE"),
                    None: a_traduire(" ; suppression : inconnue")},
}
# Ce que l'humain fait refuser, et la case de l'ensemble de règles de GitHub.
REFUS = {"push_force": (a_traduire("le push forcé"), "Block force pushes"),
         "suppression": (a_traduire("la suppression"), "Restrict deletions")}


def protection(projet: config.Projet) -> tuple[dict | None, str]:
    """Ce que GitHub garde de la branche par défaut, par un ensemble de
    règles ou une protection de branche : `ci`, la CI du socle exigée avant
    de fusionner, sans quoi une CI rouge n'empêche pas de fusionner et la
    garantie « seule la CI est incontournable » tombe ; `revue`, celle des
    propriétaires du code ; `push_force` et `suppression`, le push forcé et
    la suppression de la branche refusés côté serveur, seule garantie hors
    du hook de l'agent (B-0317), `None` quand une protection classique ne se
    lit pas ; `nom`, la branche. `None` quand on ne peut pas le savoir, avec
    la raison."""
    from socle import links as liens

    url = liens.url_depot(projet) or ""
    if not url.startswith("https://github.com/"):
        return None, trad("dépôt hors de GitHub")
    nom = (outils.branche_par_defaut(projet.racine) or "").removeprefix("origin/")
    if not nom:
        return None, trad("aucune branche par défaut connue")
    if not shutil.which("gh"):
        return None, trad("gh absent")
    depot = url.removeprefix("https://github.com/")
    regles = _gh_json(projet.racine, f"repos/{depot}/rules/branches/{nom}")
    branche = _gh_json(projet.racine, f"repos/{depot}/branches/{nom}")
    if not isinstance(regles, list) or not isinstance(branche, dict):
        return None, trad("gh non authentifié, ou réponse illisible")
    ci = nom_de_la_ci(projet)
    exigees = [c.get("context") for r in regles if r.get("type") == "required_status_checks"
               for c in (r.get("parameters") or {}).get("required_status_checks", [])]
    protegee = branche.get("protection") or {}
    classique = protegee.get("required_status_checks") or {}
    if classique.get("enforcement_level", "off") != "off":
        exigees += classique.get("contexts", []) + [c.get("context") for c in classique.get("checks", [])]
    types = {r.get("type") for r in regles}
    # Une protection classique refuse le push forcé et la suppression, sauf
    # si on les y permet : ce que seul son détail dit, lisible par un
    # administrateur du dépôt.
    detail = (_gh_json(projet.racine, f"repos/{depot}/branches/{nom}/protection")
              if protegee.get("enabled") and not {"non_fast_forward", "deletion"} <= types else None)

    def refuse(type_: str, permis: str) -> bool | None:
        if type_ in types:
            return True
        if not protegee.get("enabled"):
            return False
        if not isinstance(detail, dict):
            return None
        return not (detail.get(permis) or {}).get("enabled", False)

    return {"nom": nom, "ci": ci in exigees,
            "revue": any((r.get("parameters") or {}).get("require_code_owner_review") for r in regles
                         if r.get("type") == "pull_request"),
            "push_force": refuse("non_fast_forward", "allow_force_pushes"),
            "suppression": refuse("deletion", "allow_deletions")}, ""


def ci_exigee(projet: config.Projet) -> tuple[bool | None, str]:
    """La CI du socle est-elle exigée avant de fusionner sur la branche par
    défaut (`protection`) ? `None` quand on ne peut pas le savoir, avec la
    raison ; sinon le nom de la branche, et si la revue des propriétaires
    du code est exigée aussi."""
    p, raison = protection(projet)
    if p is None:
        return None, raison
    return p["ci"], p["nom"] + (trad(" ; revue des propriétaires du code exigée") if p["revue"] else
                                trad(" ; revue des propriétaires du code non exigée"))


def _balayage(projet: config.Projet, elements: list) -> list[str]:
    """La ligne du balayage de mutation planifié, quand l'adaptateur en
    déclare un ; endormi ou arrêté, le réveiller revient à l'humain."""
    from socle import human as humain, mutation

    niveau, message, _, page = mutation.etat_du_balayage(
        projet, outils.fichiers_courants(projet.racine), lambda f: outils.lire_a(projet.racine, None, f))
    if not message:
        return []
    if niveau == "erreur":
        elements.append(humain.Element("action", trad("remettre en marche le balayage de mutation : {message}",
                                                      message=message), page or ""))
    return [trad("mutation : {message}", message=message)]


def page_protection(projet: config.Projet) -> str | None:
    """La page des réglages de GitHub où l'humain pose ses ensembles de
    règles (rulesets)."""
    from socle import links as liens

    url = liens.url_depot(projet) or ""
    return f"{url}/settings/rules" if url.startswith("https://github.com/") else None


# La sortie du démarrage (ADR-0071) : chaque groupe a sa part de la borne
# `[startup] max_bytes`, en fraction. 9 500 octets donnent 2 375 à l'état
# dérivé, 1 710 au chantier actif, 2 375 aux consignes de l'humain, 1 900
# aux faits, 1 140 aux décisions. Le budget du chantier actif des garde-fous
# (1 600 dans le gabarit) tient dans sa part, son en-tête déduit
# (`budget_actif_permis`) : un chantier actif dans son budget n'est pas
# coupé. Les consignes y sont par leur ligne de résumé, 120 octets au plus.
PARTS = {"etat": 0.25, "actif": 0.18, "consignes": 0.25, "faits": 0.20, "decisions": 0.12}
# Ce qui cède sa place aux consignes de l'humain, dans l'ordre, avant qu'une
# seule soit coupée (B-0489) : un titre se relit à la demande, une règle
# qu'on n'a pas vue ne se cherche pas.
CEDENT_AUX_CONSIGNES = ("faits", "decisions")
# Une ligne de l'état dérivé, en octets au plus (l'alerte des hooks non
# chargés, la plus longue des lignes fixes, en fait 953) ; une ligne de
# titre (un commit, un fait, une décision), bien moins ; le titre d'un sujet
# du backlog, que sa ligne précède et que sa priorité peut suivre, moins
# encore.
LIGNE = 1000
TITRE = 80
TITRE_DE_SUJET = 70
# La ligne d'une consigne : son identifiant et sa ligne de résumé, que le
# contrôle de format borne à 120 octets ; une ligne plus longue, que le
# contrôle refuse, se raccourcit ici.
TITRE_DE_CONSIGNE = 140
# Les éléments montrés de chaque liste de l'état dérivé : `socle state
# --short` donne le reste, et la ligne qui compte les autres le dit.
COMMITS_MONTRES = 5
PRETS_MONTRES = 5
ELEMENTS_MONTRES = 4
BASSES_MONTREES = 10
# Le rang de coupe d'un bloc de l'état dérivé : ce qui se relit ailleurs (les
# commits, les listes du backlog) part d'abord, puis ce qui informe ; ce qui
# demande d'agir (l'humain, les lignes du hook), en dernier. À rang égal,
# depuis la fin.
RELU, INFO, ACTION = 0, 1, 2


def budget_actif_permis(projet: config.Projet) -> int:
    """La taille, en octets, que le chantier actif peut avoir sans être coupé
    au démarrage : sa part de la borne, moins son en-tête."""
    return int(projet.borne_demarrage() * PARTS["actif"]) - _octets(["", f"--- {projet.chemins.actif} ---"])


def alerte_budget_actif(projet: config.Projet) -> list[str]:
    """Un budget du chantier actif au-dessus de sa part de la sortie du
    démarrage, la borne baissée ou le budget d'un projet installé avant : à
    son budget, le chantier actif y serait coupé à chaque session. L'état le
    redit à chaque démarrage, l'installeur à chaque mise à jour."""
    budget, permis = projet.budget_octets(projet.chemins.actif), budget_actif_permis(projet)
    if budget is None or budget <= permis:
        return []
    return [trad("!! le budget de {chemin} ({budget} octets) dépasse la part du chantier "
                 "actif dans la sortie du démarrage ({permis} octets, en-tête déduit) : à son budget, il y serait "
                 "coupé à chaque session ; le baisser à {permis} au plus, ce qui durcit et reste libre, et resserrer "
                 "le chantier actif", chemin=projet.chemins.actif, budget=budget, permis=permis)]


# L'entrée suivante d'une couche bornée qui s'accumule s'estime à la plus
# longue de ses dernières, la ligne vide qui la sépare comprise ; sans entrée
# à mesurer, à la moyenne des consignes de l'atelier (ADR-0154).
ENTREES_MESUREES = 5
ENTREE_SANS_MESURE = 600


def _plus_bas_budget(projet: config.Projet, chemin: str) -> int | None:
    """Le plus bas des plafonds en octets qui couvrent ce chemin :
    `memoire.budgets` les juge tous."""
    plafonds = [int(b["max_bytes"]) for motif, b in (projet.gf("budgets", defaut={}) or {}).items()
                if isinstance(b, dict) and "max_bytes" in b and outils.correspond(chemin, [motif])]
    return min(plafonds, default=None)


def couches_presque_pleines(projet: config.Projet, mem: memoire.Memoire) -> list[str]:
    """B-0405 : chaque couche bornée qui s'accumule, la mémoire canonique et
    les consignes, que son entrée
    suivante, estimée à la plus longue de ses dernières, ferait refuser par
    `memoire.budgets`, sur une ligne qui dit sa voie (ADR-0154)."""
    ch = projet.chemins
    res = []
    for lieu, type_ in ((ch.canonique, "F"), (ch.consignes, "C")):
        f = mem.fichiers.get(lieu)
        budget = _plus_bas_budget(projet, lieu)
        if f is None or budget is None:
            continue
        entrees = [e for e in f.entrees if e.type == type_ and not e.archivee]
        mesurees = [len(e.texte.encode("utf-8")) + 2 for e in entrees][-ENTREES_MESUREES:]
        estimee = max(mesurees, default=ENTREE_SANS_MESURE)
        taille = len(f.texte.encode("utf-8"))
        if taille + estimee <= budget:
            continue
        levees = sum(1 for e in entrees if e.statut == "levee")
        if type_ == "F":
            voie = trad("archiver dans le journal les faits qui ne servent plus, les réfutés d'abord, ou demander "
                        "à l'humain un budget plus grand, par une demande : relever un budget assouplit un "
                        "garde-fou")
        elif levees:
            voie = trad("ranger ses {n} consigne(s) levée(s) dans le journal (`python3 .socle/socle archive`), ou "
                        "demander à l'humain un budget plus grand, par une demande : relever un budget assouplit "
                        "un garde-fou", n=levees)
        else:
            voie = trad("le texte d'une consigne en vigueur ne se resserre pas : demander à l'humain un budget "
                        "plus grand, ou de lever celles qui ne valent plus, par une demande : relever un budget "
                        "assouplit un garde-fou")
        mesure = trad("la plus longue de ses {n} dernière(s)", n=len(mesurees)) if mesurees else \
            trad("faute d'entrée à mesurer")
        res.append(trad("!! {chemin} : {taille} octets pour un budget de {budget} ; son entrée suivante, estimée à "
                        "{estimee} octets ({mesure}), le ferait refuser par `memoire.budgets` : {voie}",
                        chemin=lieu, taille=taille, budget=budget, estimee=estimee, mesure=mesure, voie=voie))
    return res


def _elements(entete: list[str], elements: list[list[str]], plafond: int | None) -> list[list[str]]:
    """Les blocs insécables d'une liste : chaque élément avec ses lignes (son
    lien), l'en-tête avec le premier, et, au-delà de `plafond`, le nombre des
    autres et où les lire avec le dernier montré. Coupée, la liste perd ses
    éléments depuis la fin, et son en-tête avec le dernier : un en-tête ne
    reste jamais sans ses éléments, ni un élément sans son lien."""
    res = [list(e) for e in elements[:plafond]]
    if not res:
        return [list(entete)] if entete else []
    res[0] = list(entete) + res[0]
    if plafond is not None and len(elements) > plafond:
        res[-1].append(trad("  … et {n} autre(s) : `python3 .socle/socle state --short`", n=len(elements) - plafond))
    return res


def _blocs(lignes: list[str]) -> list[list[str]]:
    """Une ligne par bloc."""
    return [[l] for l in lignes]


def chemin_demarrage(racine: Path) -> Path:
    """Les lignes du dernier hook de démarrage, à côté de la trace des hooks,
    non versionnées."""
    return config.chemin_trace(racine).parent / "startup.json"


def retenir_demarrage(projet: config.Projet, supplement: list[str]) -> None:
    """Garde les lignes que le hook de démarrage ajoute à l'état (les outils
    de l'adaptateur, les hooks git) : `socle state` et `socle state --short`,
    qui ne les calculent pas, les redisent, datées, et la ligne de coupe
    peut y renvoyer. Sans lignes, il n'en reste rien."""
    from datetime import datetime, timezone

    chemin = chemin_demarrage(projet.racine)
    try:
        if not supplement:
            chemin.unlink(missing_ok=True)
            return
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(json.dumps({"date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                      "blocs": [str(b) for b in supplement]}, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _retenu(projet: config.Projet) -> tuple[str, list[str]] | None:
    """La date et les blocs du dernier hook de démarrage, ou `None`."""
    try:
        d = json.loads(chemin_demarrage(projet.racine).read_text(encoding="utf-8"))
        blocs = [str(b) for b in d["blocs"]]
        return (str(d["date"]), blocs) if blocs else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def calculer(projet: config.Projet, contenus: bool = True, supplement: list[str] | None = None) -> str:
    """L'état du démarrage : l'état dérivé, puis, avec `contenus`, le
    chantier actif, les consignes en vigueur par leur ligne de résumé, les
    faits par leur titre et les dix dernières décisions,
    chaque groupe dans sa part de la borne des garde-fous (`[startup]
    max_bytes`, ADR-0071), que Claude Code remet entière à l'agent ; l'état
    dérivé y a ses lignes bornées et ses listes plafonnées. En tête, ce qui
    demande d'agir : ce qui revient à l'humain, les demandes, ce qu'il a
    écrit lui-même, les lignes du hook ; puis ce qui informe, puis le
    backlog. La coupe de l'état retire d'abord ce qui se relit ailleurs.
    `supplement` : les lignes que le hook de démarrage ajoute (les outils de
    l'adaptateur, les hooks git) ; sans, celles de son dernier passage,
    datées. Sans `contenus` (`socle state --short`), l'état dérivé seul,
    entier : ni borne, ni plafond."""
    racine = projet.racine
    blocs: list[tuple[int, list[str]]] = []

    def ajouter(rang: int, groupes: list[list[str]]):
        blocs.extend((rang, b) for b in groupes if b)

    plafond = ELEMENTS_MONTRES if contenus else None
    from socle import hooks, human as humain
    from socle.checks_ratchet import REMEDE_HOOKS

    def erreur_(e: Exception) -> str:
        return f"{type(e).__name__}: {e}"

    if hooks.hooks_non_charges(projet):
        # En tête, avant tout le reste : rien de ce qui suit n'est protégé
        # par les hooks de l'agent.
        ajouter(ACTION, [[trad("!! LES HOOKS DE L'AGENT NE SONT PAS CHARGÉS dans cette session : aucun n'a tiré "
                               "pour elle récemment, ni au démarrage ni avant cette commande (une session reprise hors "
                               "de la racine du projet garde ses traces d'avant). Ni le filtre des commandes, ni les "
                               "contrôles de fin de tour, ni l'état au démarrage ne tournent. Le dire à l'humain avant "
                               "tout travail. {remede}", remede=trad(REMEDE_HOOKS)), ""]])
    # Les passations que le clone connaît, lues une fois : l'alerte d'une
    # tête en retard sur la passation, en tête (B-0374), puis sa ligne.
    from socle import handoff as passation

    try:
        passations, erreur_passation = passation.connues(projet), None
    except Exception as e:
        passations, erreur_passation = None, e
    if passations is not None:
        try:
            alerte = passation.alerte_retard(projet, passations)
            if alerte:
                ajouter(ACTION, [[alerte, ""]])
        except Exception as e:
            ajouter(ACTION, [[trad("!! passation : retard de la tête locale incalculable ({erreur})",
                                   erreur=erreur_(e)), ""]])
    ajouter(ACTION, [[trad("== {nom} — état dérivé par `socle state`, rien de recopié ==", nom=racine.name)]])
    # Ce qui revient à l'humain : chaque calcul a son repli, et les demandes
    # en attente se disent quoi qu'il arrive aux autres.
    elements, erreur = None, ""
    # Les branches de l'agent déjà contenues ailleurs : il les supprime
    # lui-même, et l'état le lui dit, hors de ce qui revient à l'humain.
    pour_l_agent: list[str] = []
    # Les actions de l'humain qui attendent encore une autre entrée
    # (ADR-0188).
    plus_tard: list[humain.Element] = []
    # Les branches qu'une entrée ouverte du backlog garde (ADR-0195).
    tenues: dict[str, list[str]] = {}
    # Les défauts du socle que son dépôt a déjà reçus (ADR-0197).
    arrives: dict[str, int] = {}
    try:
        elements = humain.a_faire(projet, pour_l_agent, plus_tard, tenues, arrives)
    except Exception as e:  # l'état ne bloque jamais le démarrage
        erreur = erreur_(e)
    autres, branche, mutation = [], [], []
    try:
        p, raison = protection(projet)
        if p is None:
            branche = [trad("branche  : protection inconnue ({detail})", detail=raison)]
        else:
            nom = p["nom"]
            revue = (trad(" ; revue des propriétaires du code exigée") if p["revue"] else
                     trad(" ; revue des propriétaires du code non exigée"))
            gardes = "".join(trad(GARDES[cle][p[cle]]) for cle in ("push_force", "suppression"))
            if not p["ci"]:
                autres.append(humain.Element(
                    "action", trad("protéger la branche `{nom}` : y exiger la CI « {ci} » avant toute fusion", nom=nom,
                                   ci=nom_de_la_ci(projet)),
                    page_protection(projet) or ""))
            permis = [cle for cle in ("push_force", "suppression") if p[cle] is False]
            if permis:
                autres.append(humain.Element("action", trad(
                    "faire refuser par GitHub {quoi} de la branche `{nom}` : cocher {cases} dans son ensemble de "
                    "règles ; hors du hook de l'agent, rien d'autre ne les refuse",
                    quoi=trad(" et ").join(trad(REFUS[cle][0]) for cle in permis), nom=nom,
                    cases=trad(" et ").join(trad("« {case} »", case=REFUS[cle][1]) for cle in permis)),
                    page_protection(projet) or ""))
            if p["ci"]:
                branche = [trad("branche  : {nom} — CI du socle exigée avant fusion{revue}{gardes}", nom=nom,
                                revue=revue, gardes=gardes)]
            else:
                branche = [trad("branche  : {nom} — CI du socle NON exigée : une CI rouge n'empêche pas de "
                                "fusionner{gardes}", nom=nom, gardes=gardes)]
    except Exception as e:
        branche = [trad("branche  : protection inconnue ({detail})", detail=erreur_(e))]

    try:
        mutation = _balayage(projet, autres)
    except Exception as e:
        mutation = [trad("mutation : état inconnu ({erreur})", erreur=erreur_(e))]
    if elements is not None:
        elements += autres
        entete = [trad("ce qui revient à l'humain : {n}", n=len(elements))] if elements else \
            [trad("ce qui revient à l'humain : rien")]
        ajouter(ACTION, _elements(entete, [humain.lignes(e) for e in elements], plafond))
    else:
        ajouter(ACTION, _elements([trad("ce qui revient à l'humain : incalculable ({erreur})", erreur=erreur)],
                                  [humain.lignes(e) for e in autres], plafond))
    if plus_tard:
        ajouter(ACTION, _elements([trad("plus tard pour l'humain : {n} — il ne peut pas encore le faire ; ne pas le "
                                        "mettre dans « Pour toi » avant", n=len(plus_tard))],
                                  [humain.lignes(e) for e in plus_tard], plafond))
    if arrives:
        from socle import defects as defauts

        ajouter(ACTION, [[defauts.dire_les_recus(arrives)]])
    if pour_l_agent:
        from socle import branches

        ajouter(ACTION, [[trad("branches de l'agent à supprimer : {liste} — déjà contenues ailleurs, l'agent les "
                               "supprime : `{commande}`", liste=", ".join(f"`{b}`" for b in pour_l_agent),
                               commande=branches.COMMANDE)]])
    if tenues:
        ajouter(INFO, [[trad("branches gardées par le backlog : {liste} — à la clôture de l'entrée, chacune se juge "
                             "comme les autres", liste=", ".join(f"`{b}` ({', '.join(ids)})"
                                                                 for b, ids in tenues.items()))]])
    try:
        ajouter(ACTION, _demandes(projet, plafond, dites=elements is not None))
    except Exception as e:
        ajouter(ACTION, [[trad("demandes : illisibles ({erreur})", erreur=erreur_(e))]])
    try:
        faits = humain.fait_par_l_humain(projet)
        if faits:
            ajouter(ACTION, _elements([trad("écrit par l'humain lui-même depuis le dernier commit de l'agent : {n} — à "
                                            "lui citer, avec le lien", n=len(faits))],
                                      [humain.lignes(e) for e in faits], plafond))
    except Exception as e:
        ajouter(ACTION, [[trad("ce que l'humain a écrit lui-même : incalculable ({erreur})", erreur=erreur_(e))]])
    # La passation qui attend une session neuve, d'après le clone tel qu'il
    # est : l'état ne lance pas `git fetch`.
    try:
        if erreur_passation is not None:
            raise erreur_passation
        ligne = passation.ligne_etat(projet, passations)
        if ligne:
            ajouter(ACTION, [[ligne]])
    except Exception as e:
        ajouter(ACTION, [[trad("passation : illisible ({erreur})", erreur=erreur_(e))]])
    # Dans le dépôt où arrivent les défauts du socle vus dans les projets, les
    # issues qui les portent (ADR-0192) ; ailleurs, rien.
    from socle import defects as defauts

    try:
        ajouter(ACTION, _blocs(defauts.lignes_des_issues(projet)))
    except Exception as e:
        ajouter(ACTION, [[trad("issues   : illisibles ({erreur})", erreur=erreur_(e))]])
    # Les lignes du hook, chaque bloc insécable (un échec avec sa sortie).
    if supplement is not None:
        ajouter(ACTION, [str(b).strip("\n").splitlines() for b in supplement])
    else:
        retenu = _retenu(projet)
        if retenu:
            ajouter(ACTION, _elements(
                [trad("au dernier démarrage de session ({date}), le hook a ajouté :", date=retenu[0])],
                [[f"  {l}" for l in b.strip("\n").splitlines()] for b in retenu[1]], None))
    try:
        ajouter(ACTION, _blocs(audit_adaptateur(projet)))
    except Exception as e:
        ajouter(ACTION, [[trad("adaptateur : audit impossible ({erreur})", erreur=erreur_(e))]])
    try:
        ajouter(ACTION, _blocs(copies_en_retard(projet)))
    except Exception as e:
        ajouter(ACTION, [[trad("copies   : comparaison à leurs gabarits impossible ({erreur})", erreur=erreur_(e))]])
    ajouter(ACTION, _blocs(alerte_budget_actif(projet)))
    # La mémoire, lue une fois : un lot ouvert qui ne se mène pas en une
    # session se dit avec ce qui demande d'agir (B-0233), le reste plus bas.
    mem, illisible = None, None
    try:
        mem = memoire.Memoire.charger(racine)
    except Exception as e:
        illisible = e
    # Le retard sur la dernière version publiée (ADR-0164) : à dire à l'humain
    # quand elle vaut la peine et qu'il ne l'a pas écartée (ADR-0200), sinon
    # plus bas, avec la version en place.
    from socle import versions

    try:
        retard = versions.retard(projet, mem)
    except Exception as e:
        retard = (False, trad("mise à jour du socle : retard incalculable ({erreur})", erreur=erreur_(e)))
    if retard and retard[0]:
        ajouter(ACTION, [[retard[1]]])
    if mem is not None:
        try:
            ajouter(ACTION, _blocs(memoire.lots_trop_longs(mem, projet.taches_par_session())))
        except Exception as e:
            ajouter(ACTION, [[trad("lots trop longs : incalculables ({erreur})", erreur=erreur_(e))]])
        try:
            ajouter(ACTION, _blocs(couches_presque_pleines(projet, mem)))
        except Exception as e:
            ajouter(ACTION, [[trad("couches bornées : incalculables ({erreur})", erreur=erreur_(e))]])
    # Tant que le dernier passage complet des étapes rapides, sur cette
    # machine, dépasse le seuil des garde-fous (B-0258).
    try:
        from socle import verification

        alerte = verification.alerte_duree(projet)
        if alerte:
            ajouter(ACTION, [[f"!! {alerte}"]])
    except Exception as e:
        ajouter(ACTION, [[trad("durée des étapes rapides : illisible ({erreur})", erreur=erreur_(e))]])
    # Ce qui informe.
    try:
        blocs.extend(_git(racine, projet, borne=contenus))
    except outils.ErreurGit as e:
        ajouter(INFO, [[trad("git : indisponible ({erreur})", erreur=e)]])
    ajouter(INFO, _blocs(branche + mutation))
    backlog = []
    try:
        if illisible is not None:
            raise illisible
        ajouter(INFO, _blocs(_memoire(mem, projet)))
        backlog = _backlog(mem, borne=contenus, projet=projet)
    except Exception as e:
        ajouter(INFO, [[trad("mémoire : illisible ({erreur}) — lancer `python3 .socle/socle check`",
                             erreur=erreur_(e))]])
    ajouter(INFO, _blocs(_hooks(racine)))
    try:
        ajouter(INFO, _blocs(moteur_en_place(projet)))
    except Exception as e:
        ajouter(INFO, [[trad("moteur   : illisible ({erreur})", erreur=erreur_(e))]])
    if retard and not retard[0]:
        ajouter(INFO, [[retard[1]]])
    try:
        from socle import context as contexte

        ajouter(INFO, _blocs(contexte.bilan_adoption(projet)))
    except Exception as e:
        ajouter(INFO, [[trad("adoption : illisible ({erreur})", erreur=erreur_(e))]])
    blocs.extend(backlog)
    ajouter(INFO, [[trad("vérifier : `python3 .socle/socle verify --fast` (tout : sans `--fast`)")]])
    if not contenus:
        return "\n".join(l for _, b in blocs for l in b)
    etat = Partie("etat", [outils.raccourcir(l, LIGNE) for _, b in blocs for l in b],
                  lambda n, total: trad("{n} ligne(s) sur {total} ; l'état entier : `python3 .socle/socle state "
                                        "--short`", n=n, total=total),
                  unites=[len(b) for _, b in blocs],
                  ordre=sorted(range(len(blocs)), key=lambda k: (blocs[k][0], -k)))
    return "\n".join(borner([etat, *parties_injectees(projet, mem)], projet.borne_demarrage()))


def _sans_entete(montrees: int, total: int) -> list[str]:
    return []


@dataclass
class Partie:
    """Une partie de la sortie du démarrage : le groupe dont elle partage la
    part de la borne (`PARTS`), ses lignes, ce que dit la coupe quand elle en
    retire `n` sur `total`, et son en-tête selon les lignes montrées. Ses
    blocs insécables, `unites`, en nombre de lignes, dans l'ordre (une ligne
    chacun à défaut) ; l'ordre dans lequel la coupe les retire, `ordre`
    (depuis la fin à défaut)."""

    groupe: str
    lignes: list[str]
    manque: Callable[[int, int], str]
    entete: Callable[[int, int], list[str]] = _sans_entete
    unites: list[int] | None = None
    ordre: list[int] | None = None


# Les décisions que le démarrage injecte ; l'index entier se lit à la demande.
DERNIERES_DECISIONS = 10
# Ce que dit la ligne de coupe de chaque groupe.
GROUPES = {"etat": a_traduire("l'état dérivé"), "actif": a_traduire("le chantier actif"),
           "consignes": a_traduire("les consignes"), "faits": a_traduire("les faits"),
           "decisions": a_traduire("les décisions")}


def ligne_de_titre(ident: str, titre: str, suffixe: str = "", taille: int = TITRE) -> str:
    """`ID — titre (suffixe)`, en `taille` octets au plus (`TITRE` à
    défaut) : le titre se raccourcit, l'identifiant et le suffixe restent."""
    debut = f"{ident} — "
    place = taille - len(debut.encode("utf-8")) - len(suffixe.encode("utf-8"))
    return debut + outils.raccourcir(titre, max(place, 3)) + suffixe


def consignes_en_vigueur(mem: memoire.Memoire, chemin: str) -> list[memoire.Entree]:
    """Les consignes d'un fichier qui ne sont pas levées, dans l'ordre du
    fichier : une consigne au statut illisible reste en vigueur, que le
    contrôle de format refuse."""
    f = mem.fichiers.get(chemin)
    return [e for e in (f.entrees if f else []) if e.type == "C" and not e.archivee and e.statut != "levee"]


def parties_injectees(projet: config.Projet, mem: memoire.Memoire | None) -> list[Partie]:
    """Le chantier actif, entier ; les consignes de
    l'humain en vigueur par leur ligne de résumé,
    les levées absentes ; les faits par leur titre, le
    statut dit quand il n'est pas « mesuré » ;
    les dix dernières décisions, la plus récente d'abord, le statut dit
    quand elle n'est pas acceptée ; les titres raccourcis, les statuts dans
    la langue du projet."""
    from socle import language as langue

    racine, ch = projet.racine, projet.chemins
    lg = langue.du_projet(projet)
    res = []
    texte = outils.lire_a(racine, None, ch.actif)
    if texte and texte.strip():
        res.append(Partie("actif", texte.rstrip().splitlines(),
                          lambda n, total: trad("la fin du chantier actif, {n} ligne(s) sur {total} : lire {chemin}",
                                                n=n, total=total, chemin=ch.actif),
                          lambda montrees, total: ["", f"--- {ch.actif} ---"]))
    if mem is None:
        return res

    def statut(e: memoire.Entree, attendu: str) -> str:
        if e.statut == attendu:
            return ""
        table = langue.STATUTS.get(e.type, {})
        libelle = langue.mot(table, e.statut, lg) if e.statut in table else memoire.nettoyer(e.meta.get("statut", ""))
        return f" ({libelle})"

    consignes = consignes_en_vigueur(mem, ch.consignes)
    if consignes:
        res.append(Partie(
            "consignes", [ligne_de_titre(e.id, e.titre, taille=TITRE_DE_CONSIGNE) for e in consignes],
            lambda n, total: trad("{n} consigne(s) sur {total} : lire {chemin}", n=n, total=total,
                                  chemin=ch.consignes),
            lambda montrees, total: ["", trad(
                "--- {chemin} : {n} consigne(s) en vigueur, par leur ligne de résumé ; avant de s'appuyer sur une, "
                "de l'appliquer à un cas que sa ligne ne tranche pas ou de la citer, son texte exact : `python3 "
                ".socle/socle show C-NNNN` ---", chemin=ch.consignes, n=montrees) if montrees == total else trad(
                "--- {chemin} : {n} consigne(s) en vigueur sur {total}, par leur ligne de résumé ; avant de "
                "s'appuyer sur une, de l'appliquer à un cas que sa ligne ne tranche pas ou de la citer, son texte "
                "exact : `python3 .socle/socle show C-NNNN` ---", chemin=ch.consignes, n=montrees, total=total)]))
    f = mem.fichiers.get(ch.canonique)
    faits = [e for e in (f.entrees if f else []) if e.type == "F" and not e.archivee]
    if faits:
        res.append(Partie(
            "faits", [ligne_de_titre(e.id, e.titre, statut(e, "mesure")) for e in faits],
            lambda n, total: trad("{n} fait(s) sur {total} : lire {chemin}", n=n, total=total, chemin=ch.canonique),
            lambda montrees, total: ["", trad(
                "--- {chemin} : {n} fait(s) par leur titre ; un en entier : `python3 .socle/socle show F-NNNN` ---",
                chemin=ch.canonique, n=montrees) if montrees == total else trad(
                "--- {chemin} : {n} fait(s) sur {total} par leur titre ; un en entier : `python3 .socle/socle show "
                "F-NNNN` ---", chemin=ch.canonique, n=montrees, total=total)]))
    decisions = [e for e in mem.entrees("ADR") if not e.archivee]
    if decisions:
        # Les plus récentes : par date, puis par numéro.
        decisions.sort(key=lambda e: (e.meta.get("date", ""), e.id.rsplit("-", 1)[-1]), reverse=True)
        nombre = len(decisions)
        res.append(Partie(
            "decisions", [ligne_de_titre(e.id, e.titre, statut(e, "acceptee"))
                          for e in decisions[:DERNIERES_DECISIONS]],
            lambda n, total: trad("{n} des {total} dernières décisions : `python3 .socle/socle show --index "
                                  "decisions`", n=n, total=total),
            lambda montrees, total: ["", trad(
                "--- la dernière décision sur {total} ; avant toute décision de conception, l'index entier : "
                "`python3 .socle/socle show --index decisions` ---", total=nombre) if montrees == 1 else trad(
                "--- les {n} dernières décisions sur {total}, la plus récente d'abord ; avant toute décision de "
                "conception, l'index entier : `python3 .socle/socle show --index decisions` ---",
                n=montrees, total=nombre)]))
    return res


def _octets(lignes: list[str]) -> int:
    """La taille, en octets UTF-8, de ces lignes imprimées, chacune suivie
    de son saut de ligne : les octets majorent les unités UTF-16 que
    compte Claude Code."""
    return sum(len(l.encode("utf-8")) + 1 for l in lignes)


def borner(parties: list[Partie], borne: int) -> list[str]:
    """Les parties, en `borne` octets au plus, sauts de ligne compris. Chaque
    groupe a sa part de la borne (`PARTS`) ; ce qu'un groupe laisse de sa
    part, ou libère en coupant par blocs entiers, va à ceux qui dépassent la
    leur, dans l'ordre, jusqu'à ce que rien ne change. Un groupe au-delà de
    ce qui lui revient perd des blocs entiers dans l'ordre de ses parties
    (depuis la fin à défaut), un en-tête avec la dernière ligne qu'il
    annonce : jamais une partie ne mange la part d'une autre, sauf les
    consignes, à qui les faits puis les décisions cèdent la leur avant
    qu'une seule soit coupée (`CEDENT_AUX_CONSIGNES`). Une dernière
    ligne dit ce qui est coupé, de quel groupe, sa taille pour sa part, et
    où lire le reste : jamais en silence, jamais au milieu d'une ligne. La
    place de cette ligne se prend sur les groupes coupés. Les tailles se
    tiennent à jour bloc par bloc : linéaire en lignes."""
    n = len(parties)
    unites = [p.unites if p.unites is not None else [1] * len(p.lignes) for p in parties]
    ordres = [p.ordre if p.ordre is not None else list(range(len(u) - 1, -1, -1)) for p, u in zip(parties, unites)]
    debuts = [list(accumulate(u, initial=0))[:-1] for u in unites]
    poids = [[_octets(p.lignes[d:d + k]) for d, k in zip(debuts[i], unites[i])] for i, p in enumerate(parties)]
    retirees = [0] * n  # les blocs retirés de chaque partie : `ordres[i][:retirees[i]]`
    montrees = [len(p.lignes) for p in parties]
    corps = [sum(w) for w in poids]
    groupes = list(dict.fromkeys(p.groupe for p in parties))
    membres = {g: [i for i, p in enumerate(parties) if p.groupe == g] for g in groupes}

    def taille(i: int) -> int:
        p = parties[i]
        return corps[i] + _octets(p.entete(montrees[i], len(p.lignes))) if montrees[i] else 0

    def taille_groupe(g: str) -> int:
        return sum(taille(i) for i in membres[g])

    def retirer(g: str) -> bool:
        """Le bloc suivant du groupe, dans sa dernière partie qui en montre."""
        for i in reversed(membres[g]):
            if retirees[i] < len(unites[i]):
                u = ordres[i][retirees[i]]
                retirees[i] += 1
                corps[i] -= poids[i][u]
                montrees[i] -= unites[i][u]
                return True
        return False

    def remettre(g: str) -> bool:
        """Le dernier bloc retiré du groupe : l'inverse exact de `retirer`."""
        for i in membres[g]:
            if retirees[i]:
                retirees[i] -= 1
                u = ordres[i][retirees[i]]
                corps[i] += poids[i][u]
                montrees[i] += unites[i][u]
                return True
        return False

    def coupe(g: str) -> bool:
        return any(retirees[i] for i in membres.get(g, ()))

    part = {g: int(borne * PARTS.get(g, 0)) for g in groupes}
    demande = {g: taille_groupe(g) for g in groupes}

    def segment(g: str) -> str:
        """Ce que la ligne de coupe dit du groupe : sa taille pour sa part,
        ce qui en est coupé, où le lire."""
        coupees = ", ".join(parties[i].manque(len(parties[i].lignes) - montrees[i], len(parties[i].lignes))
                            for i in membres[g] if retirees[i])
        return trad("{groupe}, {demande} octets pour une part de {part} — {coupees}",
                    groupe=trad(GROUPES.get(g, g)), demande=demande[g], part=part[g], coupees=coupees)

    def place(g: str) -> int:
        """Ce qu'occupe le groupe : ses lignes, et ce que la coupe dit de lui."""
        return taille_groupe(g) + (len(segment(g).encode("utf-8")) + len(" ; ") if coupe(g) else 0)

    def note() -> list[str]:
        manque = [segment(g) for g in groupes if coupe(g)]
        if not manque:
            return []
        return [trad("!! coupé à la borne du démarrage ({borne} octets, `[startup] max_bytes` des garde-fous) : "
                     "{manque}", borne=borne, manque=" ; ".join(manque))]

    def total() -> int:
        return sum(taille(i) for i in range(n)) + _octets(note())

    # Chaque groupe dans sa part ; ce que laissent ceux qui tiennent dans la
    # leur, et ce qu'un groupe coupé n'emploie pas, va aux suivants qui
    # dépassent.
    reste = borne - sum(min(demande[g], part[g]) for g in groupes)
    droit = dict(part)  # la part, moins ce qui en est cédé aux consignes

    def cede(g: str) -> bool:
        """Rien de ce groupe ne se montre tant qu'une consigne manque."""
        return g in CEDENT_AUX_CONSIGNES and coupe("consignes")

    for g in groupes:
        if g == "consignes":
            for c in (c for c in CEDENT_AUX_CONSIGNES if c in groupes):
                pris = max(0, min(demande[g] - part[g] - max(reste, 0), demande[c], droit[c]))
                droit[c] = min(demande[c], droit[c]) - pris if pris else droit[c]
                reste = max(reste, 0) + pris
        if demande[g] <= droit[g]:
            continue
        limite = 0 if cede(g) else droit[g] + max(reste, 0)
        while place(g) > limite and retirer(g):
            pass
        reste = limite - place(g)
    # Le début de la ligne de coupe, sur ce qui reste de la borne, ou sur les
    # groupes coupés, le dernier d'abord.
    while total() > borne:
        if not any(retirer(g) for g in reversed(groupes) if coupe(g)) and \
                not any(retirer(g) for g in reversed(groupes)):
            break
    # Ce qui reste libre revient aux groupes coupés, dans l'ordre, jusqu'à ce
    # que rien ne change.
    change = True
    while change:
        change = False
        for g in groupes:
            while coupe(g) and not cede(g):
                remettre(g)
                if total() > borne:
                    retirer(g)
                    break
                change = True
    res = []
    for i, p in enumerate(parties):
        if not montrees[i]:
            continue
        res += p.entete(montrees[i], len(p.lignes))
        gardes = set(ordres[i][retirees[i]:])
        res += [l for u, (d, k) in enumerate(zip(debuts[i], unites[i])) if u in gardes for l in p.lignes[d:d + k]]
    fin = note()
    if fin:
        # Une borne plus petite que la ligne de coupe : elle, raccourcie à
        # ce qui reste.
        fin = [outils.raccourcir(fin[0], max(0, borne - _octets(res) - 1))]
    return res + fin


def audit_adaptateur(projet: config.Projet) -> list[str]:
    """L'audit de l'adaptateur, à chaque état : un langage dont le
    dépôt porte un fichier marqueur, et que l'adaptateur ne couvre pas, voit
    son code échapper aux capacités ; la décision revient à l'humain."""
    from socle import installer as installeur

    couverts = [str(a.donnees["language"]) for a in projet.adaptateurs if a.donnees.get("language")]
    if not couverts:
        return []
    couvert = ", ".join(couverts)
    presents = installeur.langages_presents(projet.hors_tiers(outils.fichiers_courants(projet.racine)))
    autres = {l: f for l, f in presents.items() if l not in couverts}
    if not autres:
        return []
    liste = ", ".join(f"{l} ({', '.join(f[:2])}{' …' if len(f) > 2 else ''})" for l, f in sorted(autres.items()))
    return [trad("adaptateur : !! langage(s) que l'adaptateur ({couvert}) ne couvre pas : {liste} — leurs tests, leur "
                 "compilation et leur mutation ne passent par aucune capacité ; le dire à l'humain par une demande "
                 "(un autre adaptateur, ou ces fichiers déclarés tiers)", couvert=couvert, liste=liste)]


def copies_en_retard(projet: config.Projet) -> list[str]:
    """En mode amont, les copies protégées que l'installeur pose et qui
    diffèrent de ce qu'il poserait, à chaque état : sans elle, le retard ne
    se voit qu'en relançant l'installeur (B-0218). Une ligne, pas un
    contrôle : leur remise passe par une demande, et ne doit rien rendre
    rouge en attendant."""
    from socle import installer as installeur

    retard = installeur.copies_en_retard(projet)
    if not retard:
        return []
    return [trad("copies   : !! mode amont : {n} copie(s) protégée(s) diffèrent de ce que l'installeur poserait : "
                 "{liste} — le projet ne tourne pas sur ce que le moteur installe ; les remettre, l'installeur "
                 "relancé en mode amont, passe par une demande", n=len(retard), liste=", ".join(retard))]


def moteur_en_place(projet: config.Projet) -> list[str]:
    """La copie du moteur que le projet a : sa version, et sa dernière note
    de version, qui distingue deux copies d'avant les versions numérotées
    (B-0435). Rien en mode amont, où le moteur est la source."""
    if projet.mode == config.MODE_AMONT:
        return []
    from socle import installer as installeur

    note = installeur.derniere_note(installeur.identifiants_des_notes(projet.racine / projet.dossier_moteur / "socle"))
    return [trad("moteur   : {version}, {note}", version=projet.lock.get("version") or "?",
                 note=installeur.note_dite(note))]


def _git(racine, projet, borne: bool = False) -> list[tuple[int, list[str]]]:
    """Le commit, la base et ce qui n'y est pas fusionné, la CI, en blocs de
    l'état avec leur rang de coupe ; avec `borne`, les commits plafonnés et
    leur sujet raccourci. Leur liste se relit (`socle state --short`) : elle
    part la première."""
    if not outils.est_depot(racine) or not outils.a_des_commits(racine):
        return [(INFO, [trad("commit   : aucun (dépôt neuf)")])]
    res = []
    court = outils.git(racine, "rev-parse", "--short", "HEAD").strip()
    branche = outils.git(racine, "rev-parse", "--abbrev-ref", "HEAD").strip()
    sales = [l for l in outils.git(racine, "status", "--porcelain").splitlines() if l.strip()]
    propre = trad("arbre propre") if not sales else trad("ATTENTION, {n} fichier(s) non commité(s)", n=len(sales))
    res.append((INFO, [trad("commit   : {sha} sur {branche} ({propre})", sha=court, branche=branche, propre=propre)]))
    defaut = outils.branche_par_defaut(racine)
    if defaut:
        non = outils.git(racine, "log", "--oneline", f"{defaut}..HEAD", check=False).splitlines()
        res.append((INFO, [trad("base     : {defaut} — non fusionné : {n} commit(s)", defaut=defaut, n=len(non))]))
        if outils.branche_par_defaut_devinee(racine):
            res.append((INFO, [trad("  ^ devinée : ce clone n'a ni `origin/HEAD`, ni `main`, ni `master` ; si la "
                                    "branche par défaut du dépôt distant est une autre, `git fetch origin <elle>` la "
                                    "fait connaître")]))
        res += [(RELU, b) for b in _elements([], [[outils.raccourcir(f"  {l}", TITRE) if borne else f"  {l}"]
                                                   for l in non], COMMITS_MONTRES if borne else None)]
        base = outils.base_de_travail(racine)
        if base:
            changes = projet.hors_tiers(outils.fichiers_changes(racine, base))
            code = outils.filtrer(changes, projet.chemins_code())
            docs = [c for c in changes if c.endswith(".md")]
            mem = [c for c in changes if memoire.est_memoire(c)]
            res.append((INFO, [trad("depuis la base : {code} fichier(s) de code, {docs} de doc, {memoire} de mémoire",
                                    code=len(code), docs=len(docs), memoire=len(mem))]))
            if code and not mem:
                res.append((INFO, [trad("  ^ du code a changé et la mémoire non : la fin de tour le refusera")]))
    else:
        res.append((INFO, [trad("base     : aucune branche par défaut connue")]))
    # La CI du commit de tête, pas la dernière de la branche (B-0334).
    tete = outils.git(racine, "rev-parse", "HEAD").strip()
    ci = _ligne_ci(racine, tete)
    if copie.declaree(projet):
        # L'autre moitié de la CI : elle tourne dans le dépôt public.
        ci = trad("{ci} ; copie publique : {verdict}", ci=ci, verdict=copie.en_un_mot(projet))
    res.append((INFO, [trad("CI       : {ci}", ci=ci)]))
    return res


def _memoire(mem: memoire.Memoire, projet) -> list[str]:
    faits = Counter(e.statut or "?" for e in mem.entrees("F") if not e.archivee)
    libelles = {"mesure": a_traduire("mesuré(s)"), "suppose": a_traduire("supposé(s)"),
                "refute": a_traduire("réfuté(s)"), "valide": a_traduire("validé(s)")}
    detail = ", ".join(f"{n} {trad(libelles[s]) if s in libelles else s}" for s, n in sorted(faits.items()))
    adrs = list(mem.entrees("ADR"))
    journal = sorted((e.id for e in mem.entrees("J")), key=memoire.rang_au_journal)
    res = [
        trad("mémoire  : {faits} fait(s) ({detail}) · {adrs} décision(s) · journal : {journal} entrée(s), dernière "
             "{dernier}", faits=sum(faits.values()), detail=detail or trad("aucun"), adrs=len(adrs),
             journal=len(journal), dernier=journal[-1] if journal else "—")
    ]
    # L'index des décisions, que le cadrage prévoit, ne s'injecte plus en
    # entier : les dix dernières suivent les faits, et l'index se lit par
    # `socle show --index decisions`, qui en donne l'empreinte (ADR-0071).
    jours = projet.gf("staleness", "active_days", defaut=7)
    t = outils.git(mem.racine, "log", "-1", "--format=%ct", "--", config.FORMAT_ACTUEL.actif, check=False).strip() \
        if outils.a_des_commits(mem.racine) else ""
    if t:
        age = (time.time() - float(t)) / 86400
        if age > jours:
            res.append(trad("péremption : chantier actif inchangé depuis {age} jours (seuil {jours})",
                            age=f"{age:.0f}", jours=jours))
    return res


def ligne_sans_lot(mem: memoire.Memoire, backlog: list[memoire.Entree] | None = None) -> str | None:
    """Sans lot en cours, quand une tâche est prête, la ligne qui le dit et
    donne les commandes qui en démarrent un : le prochain lot s'il est formé,
    sinon `socle new batch` puis `socle start` (B-0403). `None` sinon."""
    if backlog is None:
        backlog = [e for e in mem.entrees(memoire.BACKLOG) if not e.archivee]
    if any(memoire.est_lot(e) and e.statut == "en-cours" for e in backlog):
        return None
    o = memoire.ordre(mem)
    if o is None or not (o.prets or o.basses):
        return None
    if o.lot is not None:
        return trad("lot : aucun en cours — démarrer {id} : `python3 .socle/socle start {id} --usage <cinq heures>,"
                    "<semaine>`", id=o.lot.id)
    return trad("lot : aucun en cours — en former un : `python3 .socle/socle new batch \"Lot …\"`, puis le démarrer : "
                "`python3 .socle/socle start L-NNNN --usage <cinq heures>,<semaine>`")


def _backlog(mem: memoire.Memoire, borne: bool = False,
             projet: config.Projet | None = None) -> list[tuple[int, list[str]]]:
    """Le backlog, en blocs de l'état avec leur rang de coupe : ses comptes
    et la commande de la suite, puis ce qui est en cours ou bloqué, et ce qui vient ensuite, qui se
    relisent (`socle show --index backlog`) et partent les premiers ; avec
    `borne`, chaque liste plafonnée et les titres raccourcis. Avec
    `projet`, la revue de cap, quand elle est due."""
    backlog = [e for e in mem.entrees(memoire.BACKLOG) if not e.archivee]
    par = Counter(e.statut for e in backlog)
    res = [(INFO, [trad("backlog  : {ouverts} ouvert(s), {en_cours} en cours, {bloques} bloqué(s), {clos} clos",
                        ouverts=par.get("ouvert", 0), en_cours=par.get("en-cours", 0),
                        bloques=par.get("bloque", 0), clos=par.get("fait", 0) + par.get("abandonne", 0)),
                   # La suite, pour l'humain, se lit à part.
                   trad("  la suite : `python3 .socle/socle roadmap`")])]
    titre = TITRE_DE_SUJET if borne else None
    for statut, libelle in (("en-cours", a_traduire("en cours")), ("bloque", a_traduire("bloqué"))):
        res += [(RELU, b) for b in _elements([], [[f"  {trad(libelle)} : {e.id} — "
                                                   f"{outils.raccourcir(e.titre, titre) if titre else e.titre}"]
                                                  for e in backlog if e.statut == statut],
                                             PRETS_MONTRES if borne else None)]
    sans_lot = ligne_sans_lot(mem, backlog)
    if sans_lot:
        res.append((RELU, [f"  {sans_lot}"]))
    res += [(RELU, [f"  {l}"]) for l in memoire.lignes_ordre(mem, plafond=PRETS_MONTRES if borne else None,
                                                             titre=titre, basses=BASSES_MONTREES if borne else None)]
    # Les besoins de la réserve à trier (ADR-0118), avec le `trié` à écrire.
    # Au rang de ce qui informe : nulle part ailleurs
    # le signal ne se lit, et la borne du démarrage coupe d'abord ce qui se
    # relit.
    places = memoire.a_placer(memoire.Graphe(mem))
    ids = memoire._ids(places, BASSES_MONTREES if borne else None)
    champs = memoire.champs_de_reserve(mem)
    if 0 < len(places) <= memoire.TRIES_PAR_LOT:
        res.append((INFO, ["  " + trad("besoins à placer (en réserve, sans raison ou sans tri depuis {n} lots "
                                       "clos) : {ids} ; à la clôture du lot, chacun dans un jalon, ou {champs}",
                                       n=memoire.LOTS_SANS_TRI, ids=ids, champs=champs)]))
    elif places:
        # Au-delà, la clôture d'un lot n'en trie que les plus anciens : le tri
        # se répartit sur les lots suivants, au lieu de tomber d'un bloc
        # (B-0390).
        anciens = memoire.a_trier_au_lot(places)
        res.append((INFO, ["  " + trad("besoins à placer (en réserve, sans raison ou sans tri depuis {n} lots clos) : "
                                       "{ids} ; à la clôture du lot, les {k} plus anciens, {anciens}, chacun dans un "
                                       "jalon, ou {champs} ; les {reste} autres aux lots suivants",
                                       n=memoire.LOTS_SANS_TRI, ids=ids, k=len(anciens),
                                       anciens=", ".join(e.id for e in anciens), champs=champs,
                                       reste=len(places) - len(anciens))]))
    ligne = jalons_a_clore(mem)
    if ligne:
        res.append((INFO, ["  " + ligne]))
    ligne = revue_de_cap_due(projet, mem) if projet is not None else None
    if ligne:
        res.append((INFO, ["  " + ligne]))
    return res


def revue_de_cap_due(projet: config.Projet, mem: memoire.Memoire) -> str | None:
    """La revue de cap, quand elle est due (B-0466) : au moins un lot clos
    depuis la dernière, et autant que le rythme des garde-fous
    (`[direction_review] every_batches`). Sans revue au journal, tous les
    lots clos comptent. Ni git ni réseau : la mémoire de l'arbre seule."""
    clos = memoire.lots_clos_depuis_la_revue_de_cap(mem)
    rythme = projet.rythme_revue_de_cap()
    if not clos or len(clos) < rythme:
        return None
    derniere = memoire.lot_de_la_revue_de_cap(mem)
    if derniere:
        debut = trad("revue de cap due : {n} lot(s) clos depuis la dernière, tenue à {lots}", n=len(clos),
                     lots=f"L-{derniere:04d}")
    else:
        debut = trad("revue de cap due : {n} lot(s) clos, et aucune au journal", n=len(clos))
    return debut + trad(" (rythme : {rythme}, `[direction_review] every_batches`) ; avant le lot suivant, la tenir "
                        "par le skill `socle-direction-review`", rythme=_nombre(rythme))


def _nombre(valeur: int | float) -> str:
    """Un réglage tel qu'il se lit : un flottant entier sans sa virgule."""
    return str(int(valeur)) if isinstance(valeur, float) and valeur.is_integer() else str(valeur)


def jalons_a_clore(mem: memoire.Memoire) -> str | None:
    """Les jalons ouverts dont tous les besoins sont clos, quand la réserve
    n'est pas vide : leur clôture exige la réserve retriée (ADR-0118), que
    l'état, et `socle close` qui clôt leur dernier besoin, disent avant le
    refus. Un jalon qui ne nomme encore aucun besoin attend les siens."""
    g = memoire.Graphe(mem)
    en_reserve = [e for e in memoire.reserve(g) if not memoire.pour_l_humain(e)]
    besoins = {j: [d for d in memoire.dependances(g.entrees[j]) if memoire.type_d_id(d) == "B"]
               for j in memoire.jalons_ouverts(g)}
    a_clore = [j for j, siens in besoins.items() if siens and not any(g.ouvert(d) for d in siens)]
    if not (a_clore and en_reserve):
        return None
    return trad("jalons à clore, leurs besoins clos : {jalons} ; avant, la réserve se retrie ({n} besoin(s)) : "
                "chacun dans un jalon à venir, ou {champs}, ou son abandon proposé à l'humain par une demande",
                jalons=", ".join(a_clore), n=len(en_reserve), champs=memoire.champs_de_reserve(mem))


def _demandes(projet: config.Projet, plafond: int | None = None, dites: bool = True) -> list[list[str]]:
    """Les demandes en attente, en blocs de l'état : leur nombre ; une
    lisible se dit sous « ce qui revient à l'humain », avec son lien, quand
    il se calcule (`dites`), et ici sinon, avec son lien ; une illisible se
    dit ici, telle, par son chemin. Puis les demandes renvoyées qu'aucune
    autre ne cite dans ses éléments cités. Au-delà de
    `plafond`, le nombre des autres et où les lire."""
    from socle import human as humain, links as liens

    toutes = demandes.toutes(projet.racine)
    attente = [d for d in toutes if d.reponse is None and d.statut == "en attente"]

    def lien(d) -> str:
        try:
            return liens.lien(projet, d.chemin)[0] or trad("(pas encore poussée : pas de lien)")
        except Exception:
            return ""

    if dites and any(d.entree for d in attente):
        entete = [trad("demandes humaines en attente : {n} — sous « ce qui revient à l'humain », avec leur lien",
                       n=len(attente))]
        ici = [d for d in attente if not d.entree]
    else:
        entete = [trad("demandes humaines en attente : {n}", n=len(attente))]
        ici = attente
    res = _elements(entete, [humain.lignes(humain.Element("décision", f"{d.id} — {d.entree.titre}", lien(d)))
                             if d.entree else
                             [trad("  illisible : {chemin} — `python3 .socle/socle check` dit pourquoi",
                                   chemin=d.chemin)] for d in ici], plafond)
    # Une renvoyée que cite une autre demande, dans ses éléments cités, est
    # déjà réécrite : celle qui la cite la remplace (B-0344).
    remplacees = demandes.citees_par_une_autre(toutes)
    res += _elements([], [[trad("  RENVOYÉE (contexte insuffisant) : {id} — à réécrire en une demande qui la "
                                "remplace", id=d.id)] for d in toutes
                          if d.statut == "renvoyée" and d.id not in remplacees], plafond)
    return res


def _hooks(racine) -> list[str]:
    lignes = config.lire_trace(racine)
    if not lignes:
        return [trad("hooks    : aucune trace — ils n'ont encore jamais tiré dans ce clone")]
    dernier = " ".join(lignes[-1].split("\t")[:2])
    return [trad("hooks    : {n} déclenchement(s) tracé(s), dernier : {dernier}", n=len(lignes), dernier=dernier)]

