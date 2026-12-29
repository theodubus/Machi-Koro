"""Contrôles de la mémoire et des demandes humaines.

Chaque fonction est un contrôle déterministe : elle ajoute des constats au
rapport, et un constat de gravité « erreur » fait échouer le passage.
"""

from __future__ import annotations

import re
import subprocess
import time
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

from socle import config, requests as demandes, language as langue, links as liens, memory as memoire, utils as outils
from socle.messages import a_traduire, trad
from socle.context import controle

# Les types qu'une couche porte : le backlog en a quatre, un par forme
# (ADR-0083).
TYPES_DE_COUCHE: dict[str, set[str]] = {}
for _type, _couche in memoire.TYPES.items():
    TYPES_DE_COUCHE.setdefault(_couche, set()).add(_type)
TRANSITIONS_ADR = {
    ("proposee", "acceptee"), ("proposee", "rejetee"), ("proposee", "abandonnee"),
    ("acceptee", "remplacee"), ("acceptee", "abandonnee"),
}


# --------------------------------------------------------------------------
# Format
# --------------------------------------------------------------------------


@controle("memoire.format")
def format_memoire(ctx, r):
    """En-têtes, couches, identifiants, statuts : la mémoire se lit par script."""
    ch = ctx.projet.chemins
    # Le backlog est un dossier, qu'aucun sujet ne rend requis.
    for requis in (ch.canonique, ch.actif):
        if requis not in ctx.fichiers:
            r.erreur("memoire.format", trad("fichier de mémoire requis absent"), requis)
    for chemin, f in sorted(ctx.memoire.fichiers.items()):
        attendue = memoire.couche_attendue(chemin)
        if attendue == "inconnue":
            r.erreur("memoire.format", trad("fichier hors des couches connues de la mémoire"), chemin)
            continue
        if f.couche is None:
            r.erreur("memoire.format", trad("en-tête `<!-- socle: couche=… zone=… -->` absent"), chemin, 1)
            continue
        if f.couche != attendue:
            r.erreur("memoire.format", trad("couche déclarée « {couche} », l'emplacement impose « {attendue} »",
                                            couche=f.couche, attendue=attendue), chemin, 1)
        if f.zone not in memoire.ZONES:
            r.erreur("memoire.format", trad("zone non déclarée (`zone=publique`)"), chemin, 1)
        _format_entrees(r, chemin, f, attendue)
        # Un titre mal formé fait disparaître l'entrée de toute lecture
        #.
        for ligne, titre in f.illisibles:
            r.erreur("memoire.format", trad("titre d'entrée illisible : « {titre} » — l'entrée n'est pas lue ; "
                                            "forme attendue : `## J-AAAA-MM-JJ-X — titre`", titre=titre[:60]), chemin, ligne)

    defs = ctx.memoire.definitions()
    for ident, defs_ in defs.items():
        if len(defs_) > 1:
            lieux = ", ".join(f"{d.fichier}:{d.ligne}" for d in defs_)
            # Deux branches fusionnées qui ont pris le même identifiant : la
            # commande qui répare se dit ici, non dans `socle-batch`.
            r.erreur("memoire.format", trad("`{ident}` est défini {n} fois ({lieux}) : `python3 .socle/socle renumber "
                                            "{ident}` donne au second le prochain libre",
                                            ident=ident, n=len(defs_), lieux=lieux), defs_[0].fichier, defs_[0].ligne)
    # Un ancien numéro ne se réattribue jamais (ADR-0083) : il se résout vers
    # l'entrée renumérotée, et une entrée nouvelle qui le prendrait
    # détournerait chaque citation du journal.
    for e in ctx.memoire.entrees(memoire.BACKLOG):
        for ancien in e.anciens:
            if ancien in defs:
                d = defs[ancien][0]
                r.erreur("memoire.format", trad("`{ancien}` est l'ancien numéro de `{id}` : il ne se réattribue "
                                                "jamais, `socle renumber {ancien}` donne à l'entrée qui le prend le "
                                                "prochain libre", ancien=ancien, id=e.id), d.fichier, d.ligne)


def _format_entrees(r, chemin, f, couche):
    nom = chemin.rsplit("/", 1)[-1]
    if couche == "actif":
        for e in f.entrees:
            r.erreur("memoire.format", trad("`{id}` défini dans le chantier actif, qui est réécrit : un "
                                            "identifiant stable vit dans une couche durable", id=e.id), chemin, e.ligne)
        return
    if couche == "passation":
        # Un seul fichier, `memory/handoff.md`, que l'emplacement impose ; ni
        # entrée ni identifiant ; son estampille lisible, que la session
        # neuve compare sur toutes les branches distantes.
        for e in f.entrees:
            r.erreur("memoire.format", trad("`{id}` défini dans la passation, que la session neuve retire : un "
                                            "identifiant stable vit dans une couche durable", id=e.id), chemin, e.ligne)
        _, fautes, ligne = memoire.lire_passation(f.texte)
        for faute in fautes:
            r.erreur("memoire.format", faute, chemin, ligne)
        return
    attendus = TYPES_DE_COUCHE[couche]
    # `AAAA-MM.md`, puis `AAAA-MM-2.md`… quand le mois dépasse son budget.
    if couche == "journal" and not re.match(r"^\d{4}-\d{2}(?:-[2-9]|-[1-9]\d+)?\.md$", nom):
        r.erreur("memoire.format", trad("un fichier de journal se nomme `AAAA-MM.md`, ou `AAAA-MM-N.md` quand "
                                        "le mois continue (N à partir de 2)"), chemin)
    premiers = [e for e in f.entrees if e.parent is None]
    if couche in ("decisions", "demandes"):
        if len(premiers) != 1:
            r.erreur("memoire.format", trad("un fichier de {couche} porte exactement une entrée ({n} "
                                            "trouvée(s))", couche=couche, n=len(premiers)), chemin)
        elif not nom.startswith(premiers[0].id):
            r.erreur("memoire.format", trad("le nom du fichier doit commencer par {id}", id=premiers[0].id), chemin)
    for e in f.entrees:
        if e.parent is not None:
            if couche != "journal" or e.type not in ("F", "C", *memoire.BACKLOG):
                r.erreur("memoire.format", trad("`{id}` imbriqué hors d'une archive de journal", id=e.id), chemin, e.ligne)
            continue
        if e.type not in attendus:
            r.erreur("memoire.format", trad("`{id}` n'a pas sa place dans la couche « {couche} »",
                                            id=e.id, couche=couche), chemin, e.ligne)
            continue
        if couche == "journal":
            date = e.id[2:12]
            if not nom.startswith(date[:7]):
                r.erreur("memoire.format", trad("`{id}` est daté hors du mois de son fichier", id=e.id), chemin, e.ligne)
        statuts = memoire.STATUTS.get(e.type)
        if statuts is not None:
            if not e.statut:
                r.erreur("memoire.format", trad("`{id}` sans `statut` (attendu : {liste})",
                                                id=e.id, liste=', '.join(sorted(statuts))), chemin, e.ligne)
            elif e.statut not in statuts:
                r.erreur("memoire.format", trad("`{id}` : statut « {statut} » inconnu (attendu : {liste})",
                                                id=e.id, statut=e.statut, liste=', '.join(sorted(statuts))), chemin, e.ligne)
        if e.barre and e.type == "F" and e.statut != "refute":
            r.erreur("memoire.format", trad("`{id}` est barré sans être « réfuté »", id=e.id), chemin, e.ligne)
        if e.type == "C":
            _format_consigne(r, chemin, e)


def _format_consigne(r, chemin: str, e: memoire.Entree):
    """Une consigne de l'humain : sa ligne de résumé, que le démarrage
    injecte, dans sa borne ; sa source, l'entrée du journal ou la demande où
    sa parole est consignée ; son texte exact, cité dans le corps."""
    octets = len(e.titre.encode("utf-8"))
    if octets > memoire.RESUME_DE_CONSIGNE:
        r.erreur("memoire.format", trad("`{id}` : sa ligne de résumé fait {octets} octets, {borne} au plus : le "
                                        "démarrage la donne à chaque session ; la resserrer, le texte exact reste "
                                        "dans le corps", id=e.id, octets=octets, borne=memoire.RESUME_DE_CONSIGNE),
                 chemin, e.ligne)
    if not [c for t, c in e.refs("source") if t == "id" and memoire.type_d_id(c) in ("J", "D")]:
        r.erreur("memoire.format", trad("`{id}` sans `source` qui nomme l'entrée du journal (`J-…`) ou la demande "
                                        "(`D-…`) où la parole de l'humain est consignée", id=e.id), chemin, e.ligne)
    if not any(l.lstrip().startswith(">") for l in e.corps.splitlines()):
        r.erreur("memoire.format", trad("`{id}` sans le texte exact de l'humain : le corps le cite mot pour mot, sur "
                                        "une ligne `>` séparée de la ligne de métadonnées par une ligne vide",
                                        id=e.id), chemin, e.ligne)


# --------------------------------------------------------------------------
# Références
# --------------------------------------------------------------------------

LIEN_RE = re.compile(r"!?\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
CODE_EN_LIGNE = re.compile(r"`([^`\n]+)`")
INTERDITS_CHEMIN = set("*?[]{}<>$|~\"' =,;()")


def ancres(texte: str) -> set[str]:
    res, vus = set(), {}
    for _, ligne, code in memoire.lignes_hors_code(texte):
        if code:
            continue
        m = memoire.TITRE_RE.match(ligne)
        if m:
            s = liens.ancre(m["reste"])
            n = vus.get(s, 0)
            res.add(s if n == 0 else f"{s}-{n}")
            vus[s] = n + 1
    return res


def _existe(ctx, chemin: str, historique: bool = False) -> bool:
    """Le chemin existe. Avec `historique` (une couche qui ne se réécrit
    pas), un chemin qui a existé dans l'historique du dépôt vaut aussi : la
    mémoire ne suit pas un renommage."""
    chemin = chemin.strip("/")
    if _existe_tel_quel(ctx, chemin) or historique and _a_existe(ctx, chemin):
        return True
    return _dans_une_rustine(ctx, chemin)


RUSTINE = re.compile(r"^\+\+\+ b/(\S+)", re.M)


def _dans_une_rustine(ctx, chemin: str) -> bool:
    """Le chemin est un fichier qu'une rustine suivie du dépôt (`*.patch`,
    `*.diff`) écrit, ou l'un de ses dossiers : il existe une fois la rustine
    appliquée."""
    ecrits = ctx._cache.get("rustines")
    if ecrits is None:
        ecrits = set()
        for f in outils.filtrer(ctx.fichiers, ["**/*.patch", "**/*.diff"]):
            for m in RUSTINE.finditer(ctx.lire(f) or ""):
                parts = m.group(1).split("/")
                ecrits |= {"/".join(parts[:i]) for i in range(1, len(parts) + 1)}
        ctx._cache["rustines"] = ecrits
    return chemin in ecrits


# Les couches qui ne se réécrivent pas : ce qu'elles citent a existé quand
# elles l'ont écrit.
COUCHES_GELEES = ("journal", "decisions", "demandes", "canonique")


def _a_existe(ctx, chemin: str) -> bool:
    """Le chemin, ou un dossier, a existé dans l'historique du dépôt, toutes
    branches comprises. Un seul `git log` par contexte, au premier besoin."""
    connus = ctx._cache.get("historique")
    if connus is None:
        sortie = outils.git(ctx.racine, "log", "--all", "--no-renames", "--format=", "--name-only", check=False)
        connus = set()
        for f in sortie.splitlines():
            if f:
                parts = f.split("/")
                connus.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
        ctx._cache["historique"] = connus
    return chemin in connus


def _lien_d_un_ancien_nom(ctx, chemin_doc: str, lien: str) -> bool:
    """Un lien relatif d'une couche gelée, écrit quand son fichier avait un
    autre nom : lu depuis l'un de ses anciens emplacements, il mène à un
    chemin qui a existé."""
    anciens = ctx._cache.setdefault("anciens-noms", {})
    if chemin_doc not in anciens:
        sortie = outils.git(ctx.racine, "log", "--follow", "--name-only", "--format=", "--", chemin_doc, check=False)
        anciens[chemin_doc] = {c for c in sortie.splitlines() if c and c != chemin_doc}
    return any(_a_existe(ctx, _normaliser_chemin(c.rpartition("/")[0], lien)) for c in anciens[chemin_doc])


def _citables(ctx) -> set[str]:
    """Les fichiers qu'une référence peut désigner : ceux de l'arbre jugé
    (un commit, l'index au commit) ; sur l'arbre de travail, ceux que git
    suit, l'index compris. Un fichier présent sur le disque seulement manque à
    un clone neuf : la CI le dirait absent (B-0166). Hors d'un dépôt, ceux du
    disque."""
    ens = ctx._cache.get("ensemble")
    if ens is None:
        ens = set(ctx.fichiers)
        # Un dépôt sans commit, celui qu'on vient d'équiper : tout y est
        # neuf, et le premier commit jugera son index.
        if ctx.tete is None and outils.a_des_commits(ctx.racine):
            suivis = outils.fichiers_suivis(ctx.racine)
            if suivis is not None:
                ens &= set(suivis)
        ctx._cache["ensemble"] = ens
    return ens


def _existe_tel_quel(ctx, chemin: str) -> bool:
    if chemin in _citables(ctx) or chemin == "":
        return True
    dossiers = ctx._cache.get("dossiers")
    if dossiers is None:
        dossiers = set()
        for f in _citables(ctx):
            parts = f.split("/")
            for i in range(1, len(parts)):
                dossiers.add("/".join(parts[:i]))
        ctx._cache["dossiers"] = dossiers
    return chemin in dossiers


@lru_cache(maxsize=4096)
def _ignore(racine, rev: str, chemin: str) -> bool:
    """Le chemin est ignoré par une règle d'un `.gitignore` de la version
    jugée : un dossier produit (`/tools/arbiters/`) se cite sans exister. La
    version jugée est l'arbre `rev` (un commit, l'index figé), ou l'index si
    `rev` est vide : une règle écrite sur le disque sans `git add`, comme une
    règle locale (`.git/info/exclude`, `core.excludesFile`), manque à un
    clone neuf, celui de la CI, et ne compte pas (B-0166, ADR-0063)."""
    r = subprocess.run(["git", "check-ignore", "-v", "--no-index", chemin], cwd=racine,
                       capture_output=True, text=True)
    if r.returncode != 0:
        return False
    # `source:ligne:motif<TAB>chemin`
    source, _, reste = r.stdout.partition("\t")[0].partition(":")
    motif = reste.partition(":")[2]
    if motif.startswith("!") or source.rsplit("/", 1)[-1] != ".gitignore" or source.startswith(("/", ".git/")):
        return False
    juge = subprocess.run(["git", "show", f"{rev}:{source}"], cwd=racine, capture_output=True, text=True)
    return juge.returncode == 0 and motif in {l.rstrip() for l in juge.stdout.splitlines()}


def _racines(ctx) -> set[str]:
    if "racines" not in ctx._cache:
        ctx._cache["racines"] = {f.split("/", 1)[0] for f in ctx.fichiers}
    return ctx._cache["racines"]


def _normaliser_chemin(base_dir: str, cible: str) -> str:
    parts = [] if cible.startswith("/") else [p for p in base_dir.split("/") if p]
    for p in cible.split("/"):
        if p in ("", "."):
            continue
        if p == "..":
            if parts:
                parts.pop()
            continue
        parts.append(p)
    return "/".join(parts)


def textes_scannes(ctx) -> dict[str, str]:
    motifs = ctx.projet.gf("references", "scan", defaut=["**/*.md"])
    res = ctx.textes(motifs, ctx.projet.exclusions_docs())
    for chemin, f in ctx.memoire.fichiers.items():
        res.setdefault(chemin, f.texte)
    return res


@controle("memoire.references")
def references(ctx, r):
    """Tout identifiant, commit, fichier, lien ou chemin cité existe ; un
    ancien numéro se résout vers l'entrée renumérotée (ADR-0083)."""
    defs = ctx.memoire.definitions()
    anciens = ctx.memoire.anciens()
    autres: dict[str, list[tuple[str, int, str]]] = {}
    textes = textes_scannes(ctx)
    connus = depots_connus(ctx, textes.values())
    essais = ajoutes_par_une_branche_jetable(ctx, textes)

    def signaler(faute: str, chemin: str, ligne: int, objet: str):
        # Sur une branche jetable, hors de la CI, un fichier qu'elle ajoute
        # n'est qu'averti, quelle que soit la faute de référence ; sa pull
        # request le rejuge en entier (D-0087). Un fichier qu'un `git add`
        # livrerait n'est qu'averti sur l'arbre de travail : le commit, qui
        # juge l'index, le refuse s'il ne l'ajoute pas (ADR-0063).
        if isinstance(faute, AAjouter):
            r.avertir("memoire.references", faute, chemin, ligne, objet)
        elif chemin in essais:
            r.avertir("memoire.references", trad("{faute} — branche jetable, fichier qu'elle ajoute : averti, sa "
                                                 "pull request le jugera", faute=faute), chemin, ligne, objet)
        else:
            r.erreur("memoire.references", faute, chemin, ligne, objet)
    for chemin, texte in sorted(textes.items()):
        dossier = chemin.rsplit("/", 1)[0] if "/" in chemin else ""
        gele = memoire.couche_attendue(chemin) in COUCHES_GELEES
        demande = memoire.couche_attendue(chemin) == "demandes"
        for ident, ligne in memoire.mentions(texte):
            if ident not in defs and ident not in anciens:
                signaler(trad("`{ident}` ne désigne aucune entrée de la mémoire", ident=ident), chemin, ligne, ident)
        for i, ligne, code in memoire.lignes_hors_code(texte):
            if code:
                continue
            for type_, cible in memoire.references(ligne):
                if type_ == "id":
                    continue
                faute = verifier_ref(ctx, type_, cible, gele)
                if faute:
                    signaler(faute, chemin, i, f"{type_}:{cible}")
            vivante = memoire.sans_barre(ligne)
            for m in LIEN_RE.finditer(vivante):
                faute = _verifier_lien(ctx, chemin, dossier, m.group(1), gele)
                if faute:
                    signaler(faute, chemin, i, m.group(1))
            sans_refs = memoire.REF_RE.sub(" ", vivante)
            for m in CODE_EN_LIGNE.finditer(sans_refs):
                faute = _verifier_chemin_cite(ctx, m.group(1), gele)
                if faute and demande and protege_cite(ctx, m.group(1)):
                    faute = None
                if faute:
                    # Le genre de faute dans l'objet : un lien mort vers la même
                    # cible n'a pas la même clé d'adoption (B-0189).
                    signaler(faute, chemin, i, f"chemin:{m.group(1)}")
                depot = depot_non_declare(ctx, m.group(1), connus)
                if depot:
                    autres.setdefault(depot, []).append((chemin, i, m.group(1)))
    # Un avertissement par dépôt, au premier endroit qui le cite.
    for depot, ou in sorted(autres.items()):
        chemin, i, jeton = ou[0]
        r.avertir("memoire.references", trad("`{jeton}` : dépôt « {depot} » non déclaré, {n} chemin(s) cité(s) "
                                             "que rien ne vérifie, et aucune adresse du projet ne le lie : un "
                                             "lien vers ce dépôt le fait connaître ; sinon ce n'est pas un "
                                             "dépôt, et la forme `x:chemin` ne lui convient pas",
                                             jeton=jeton, depot=depot, n=len(ou)), chemin, i)


def ajoutes_par_une_branche_jetable(ctx, chemins) -> set[str]:
    """Hors de la CI, sur une branche jetable, les fichiers qu'elle ajoute :
    absents de la base, son point de divergence avec la branche par défaut
    (D-0087). Un ensemble vide sinon : sans base, rien ne dit ce qu'elle
    ajoute ; avant un push, chaque branche qui part doit être jetable."""
    noms = ctx.branches if ctx.branches is not None else [outils.branche_courante(ctx.racine)]
    if ctx.etage == "ci" or not ctx.base or not noms or not all(ctx.projet.branche_jetable(n) for n in noms):
        return set()
    base = set(ctx.fichiers_base)
    return {c for c in chemins if c not in base}


def verifier_ref(ctx, type_: str, cible: str, historique: bool = False) -> str | None:
    if re.search(r"[<>…]", cible):
        return None  # un gabarit (`commit:<sha>`), pas une référence
    if type_ == "commit":
        if not re.fullmatch(r"[0-9a-f]{7,40}", cible):
            return trad("`commit:{cible}` n'est pas un SHA", cible=cible)
        # Absent du clone, il peut n'être plus que dans une pull request :
        # on les récupère avant de le dire absent, de GitHub ou de l'origine
        # qui les a récupérées (B-0117, B-0175).
        if not outils.objet_existe(ctx.racine, cible) and not (
                outils.recuperer_pull_requests(ctx.racine) and outils.objet_existe(ctx.racine, cible)):
            # Sa branche supprimée sans pull request, un clone qui l'a encore
            # le rend par une étiquette (B-0116).
            return trad("`commit:{cible}` n'existe pas dans ce dépôt, ni dans ses pull requests (historique "
                        "complet ? `fetch-depth: 0` ; sa branche supprimée sans pull request ? depuis un clone qui "
                        "l'a encore, `{commande}` le rend)", cible=cible, commande=outils.etiqueter([cible]))
    elif type_ == "fichier":
        chemin = re.split(r"[#]|:(?=\d)", cible, maxsplit=1)[0]
        if not _existe(ctx, chemin, historique) and not _ignore(ctx.racine, ctx.tete or "", chemin):
            return _faute_absent(ctx, chemin, trad("`fichier:{cible}` : {chemin} n'existe pas", cible=cible,
                                                   chemin=chemin))
    elif type_ == "cmd":
        premier = cible.split()[0] if cible.split() else ""
        if "/" in premier and not _existe(ctx, premier.removeprefix("./"), historique):
            return _faute_absent(ctx, premier.removeprefix("./"),
                                 trad("`cmd:{cible}` : {premier} n'existe pas", cible=cible, premier=premier))
    return None


def _verifier_lien(ctx, chemin_doc: str, dossier: str, cible: str, historique: bool = False) -> str | None:
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", cible) or cible.startswith("//"):
        return None  # URL : jamais suivie, aucun service externe
    # Un lien s'écrit encodé (`%20` pour une espace, `%C3%A9` pour un « é ») :
    # il désigne le chemin et l'ancre décodés. Un paramètre (`?v=…`) ne fait
    # pas partie du nom du fichier : il se retire avant le décodage, comme
    # l'ancre ; un `?` du nom s'écrit `%3F` (B-0440).
    brut, _, ancre = cible.partition("#")
    chemin, ancre = unquote(brut.partition("?")[0]), unquote(ancre)
    if chemin:
        cible_n = _normaliser_chemin(dossier, chemin)
        if not _existe(ctx, cible_n, historique) and not _ignore(ctx.racine, ctx.tete or "", cible_n) \
                and not (historique and _lien_d_un_ancien_nom(ctx, chemin_doc, chemin)):
            return _faute_absent(ctx, cible_n, trad("lien mort : {cible}", cible=cible))
    else:
        cible_n = chemin_doc
    # Une couche gelée ne voit vérifiés que ses fichiers : le titre qu'une
    # ancre visait a pu changer depuis.
    if ancre and cible_n.endswith(".md") and not historique:
        texte = ctx.lire(cible_n)
        if texte is not None and ancre not in ancres(texte):
            return trad("ancre morte : {cible}", cible=cible)
    return None


# Ce qui précède `:` sans désigner un dépôt : un schéma d'URL, un type de
# référence de la mémoire, une révision de git (`HEAD:chemin`).
SCHEMAS = {"http", "https", "ftp", "file", "mailto", "ssh", "git", "data", "commit", "fichier", "cmd", "url"}
REVISION = re.compile(r"^(?:[A-Z_]*HEAD|[0-9a-f]{7,40})(?:[~^]\d*)*$")


# Un dépôt que le projet lie par son adresse : `https://hôte/propriétaire/dépôt`,
# ou `git@hôte:propriétaire/dépôt.git`.
DEPOT_LIE = re.compile(r"(?:\bhttps?://[\w.-]+\.[A-Za-z]{2,}(?::\d+)?/|\bgit@[\w.-]+:)[\w.-]+/([\w.-]+?)(?:\.git)?"
                       r"(?=[/#?\s)\]>\"'`]|$)")


def depots_connus(ctx, textes) -> set[str]:
    """Les dépôts que le projet connaît déjà, sans réglage : ceux qu'il lie
    par leur adresse, dans les textes lus ou dans `.gitmodules`, et ceux que
    les garde-fous déclarent (`[references] repos`), pour un dépôt qu'aucune
    adresse ne nomme. L'outil s'adapte au projet : il ne demande pas ce que
    le projet dit déjà."""
    connus = set(ctx.projet.gf("references", "repos", defaut=[]) or [])
    for texte in [*textes, ctx.lire(".gitmodules") or ""]:
        connus |= {m.group(1).rstrip(".") for m in DEPOT_LIE.finditer(texte)}  # une adresse en fin de phrase
    return connus


def depot_non_declare(ctx, jeton: str, connus: set[str] | None = None) -> str | None:
    """Le dépôt d'un `depot:chemin` cité, si le projet ne le connaît pas
    (`depots_connus`) : son chemin n'est vérifié nulle part, et n'importe
    quelle chaîne `x:chemin` passerait."""
    m = re.match(r"^([A-Za-z0-9][\w.+-]*):([^:\s]*/[^\s]*|[^:\s/]+\.\w+)$", jeton.strip())
    if not m or m.group(1).lower() in SCHEMAS or m.group(2).startswith("//") or REVISION.match(m.group(1)):
        return None
    if m.group(1) in config.ETAGES_DE_LA_TRACE:
        return None  # le champ d'un refus de la trace des hooks, `git-pre-commit:hooks.filtre` (B-0388)
    if connus is None:
        connus = set(ctx.projet.gf("references", "repos", defaut=[]) or [])
    return None if m.group(1) in connus else m.group(1)


def protege_cite(ctx, jeton: str) -> bool:
    """Un fichier protégé, cité par une demande : elle peut proposer de
    l'ajouter ou de le retirer, et `protege.fichiers` juge le changement avec
    son empreinte. Une mise à jour du socle qui pose un fichier protégé
    nouveau, un skill par exemple, ne se faisait pas valider : sa demande,
    qui citait un chemin encore absent, était refusée (B-0127)."""
    j = jeton.strip().strip("/")
    return bool(j) and bool(outils.filtrer([j], ctx.projet.chemins_proteges()))


def _verifier_chemin_cite(ctx, jeton: str, historique: bool = False) -> str | None:
    """Un chemin du dépôt cité entre accents graves. Ne juge que ce qui en a
    clairement la forme et commence par une racine du dépôt."""
    j = jeton.strip()
    if "/" not in j or any(c in INTERDITS_CHEMIN for c in j):
        return None
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", j) or j.startswith(("/", "../")):
        return None
    j = j.removeprefix("./")
    j = re.sub(r"(:\d+)+$", "", j).split("#", 1)[0]
    dossier = j.endswith("/")
    j = j.rstrip("/")
    if not j or j.split("/", 1)[0] not in _racines(ctx):
        return None
    if _existe(ctx, j, historique):
        return None
    # Un répertoire ignoré (`/tools/arbiters/`) ne se reconnaît qu'avec sa
    # barre finale : sans elle, git ne sait pas que c'est un répertoire,
    # sauf s'il est sur le disque, et un clone neuf ne l'a pas. Cité sans
    # elle, présent ici, il serait jugé autrement dans la CI (B-0166).
    if not dossier and (Path(ctx.racine) / j).is_dir() and not (ctx.tete is None and _a_ajouter(ctx, j)):
        return trad("dossier non suivi cité sans barre finale : `{jeton}` — sans elle, il ne se juge pas comme dans "
                    "un clone neuf : écrire `{j}/`", jeton=jeton, j=j)
    if _ignore(ctx.racine, ctx.tete or "", j + "/" if dossier else j):
        return None
    imbrique = outils.depot_imbrique(ctx.racine, j) if ctx.tete is None else None
    if imbrique:
        return trad("chemin cité dans le dépôt git imbriqué `{depot}/` : `{jeton}` — le dépôt ne le suit pas, et "
                    "`git add` n'en ferait qu'un lien de sous-module : ne pas le citer", depot=imbrique, jeton=jeton)
    if ctx.tete is None and _a_ajouter(ctx, j):
        return AAjouter(trad("chemin cité non suivi par git : `{jeton}` — à ajouter (`git add`) : le commit qui ne "
                             "l'ajoute pas sera refusé, et la CI le dirait inexistant", jeton=jeton))
    if ctx.tete is None and (Path(ctx.racine) / j).exists():
        return trad("chemin cité ignoré par git : `{jeton}` — présent sur le disque seulement (une règle locale, "
                    "ou d'un `.gitignore` pas encore ajouté à l'index, l'ignore), il manquera à un clone neuf, celui "
                    "de la CI : ne pas le citer, ou ajouter la règle (`git add` du `.gitignore`)", jeton=jeton)
    return trad("chemin cité inexistant : `{jeton}`", jeton=jeton)


class AAjouter(str):
    """La faute d'un chemin cité qu'un `git add` livrerait : avertie sur
    l'arbre de travail ; le commit, qui juge l'index, la refuse s'il ne
    l'ajoute pas (ADR-0063)."""


def _faute_absent(ctx, chemin: str, faute: str) -> str:
    """La faute d'un fichier lié ou référencé hors des fichiers suivis :
    avertie s'il est à ajouter (`AAjouter`), refusée sinon."""
    c = chemin.strip("/")
    if ctx.tete is None and _a_ajouter(ctx, c):
        return AAjouter(trad("{faute} — non suivi par git, à ajouter (`git add`)", faute=faute))
    return faute


def _a_ajouter(ctx, chemin: str) -> bool:
    """Le chemin est un fichier non suivi de l'arbre de travail qu'aucune
    règle de git n'ignore, ou un dossier qui en contient : `git add` le
    livre."""
    hors_index = ctx._cache.get("a-ajouter")
    if hors_index is None:
        hors_index = set()
        for f in set(ctx.fichiers) - _citables(ctx):
            parts = f.split("/")
            hors_index.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
        ctx._cache["a-ajouter"] = hors_index
    return chemin in hors_index


# --------------------------------------------------------------------------
# Lecture prouvée
# --------------------------------------------------------------------------



# Une décision prise en séance, et sa question : la conversation que
# l'humain a lue, recopiée telle quelle ; ou la décision qu'il a donnée de
# lui-même, son texte exact (B-0185).
SEANCE = re.compile(r"(?m)^> .*\b(?:forme : séance|form: session)\b")
QUESTION_SEANCE = re.compile(r"(?ms)^## (?:Question posée|Question asked|Décision donnée|Decision given)\n.*?"
                             r"(?=^## |\Z)")


def sans_question_de_seance(texte: str) -> str:
    """Le texte d'une entrée, sans la question d'une décision prise en séance :
    elle recopie ce que l'humain a lu dans la conversation, et ne se corrige
    plus une fois sa réponse écrite (B-0100). La lecture se prouve dans ce que
    l'agent écrit lui-même. Le titre, qui nomme la question, peut nommer ce
    qu'elle cite (B-0103) ; ce que seul le titre cite se prouve encore."""
    if not SEANCE.search(texte):
        return texte
    m = QUESTION_SEANCE.search(texte)
    cites = {i for i, _ in memoire.mentions(m.group(0))} if m else set()
    titre, _, corps = QUESTION_SEANCE.sub("", texte).partition("\n")
    if titre.startswith("#"):
        for ident in cites:
            titre = re.sub(rf"\b{re.escape(ident)}\b(?!@)", "", titre)
    return f"{titre}\n{corps}"

@controle("memoire.lectures", base=True)
def lectures(ctx, r):
    """Une citation `ID@empreinte` ou `index@empreinte` ajoutée désigne une
    version que l'agent a pu lire (`socle.readings`) ; une
    décision, une demande ou une entrée du backlog nouvelles prouvent ce
    qu'elles ont lu avant d'être écrites. Une consigne de l'humain citée
    dans la mémoire porte toujours son empreinte."""
    from socle import readings as lp

    mem, base = ctx.memoire, ctx.memoire_base
    defs = mem.definitions()
    nouveaux = set(defs) - set(base.definitions())
    plage = lp.Plage(ctx.racine, base, mem, [c["sha"] for c in ctx.commits])
    # Un ancien numéro (ADR-0083) se résout, et son empreinte se juge contre
    # l'entrée qui le porte désormais.
    anciens = mem.anciens()

    for chemin, texte in sorted(textes_scannes(ctx).items()):
        avant = ctx.lire_base(chemin) or ""
        for ident, h, ligne in memoire.citations(texte):
            soi = lp.entree_englobante(mem, chemin, ligne)
            if (ident not in defs and ident not in anciens) or lp.deja_citee(soi, f"{ident}@{h}", base, avant):
                continue
            if not lp.entree_lue(plage, chemin, soi, ident, h):
                r.erreur("memoire.lectures", trad("`{ident}@{h}` ne correspond pas à la version actuelle de "
                                                  "{ident} (lue avant un changement, ou inventée) : la relire, "
                                                  "`python3 .socle/socle show {ident}`, et citer l'empreinte "
                                                  "affichée", ident=ident, h=h), chemin, ligne)
        for index, h, ligne in memoire.citations_index(texte):
            soi = lp.entree_englobante(mem, chemin, ligne)
            if lp.deja_citee(soi, f"{index}@{h}", base, avant):
                continue
            if not lp.index_lu(plage, chemin, soi, index, h):
                r.erreur("memoire.lectures", trad("`{index}@{h}` ne correspond à aucune version récente de "
                                                  "l'index : le relire, `python3 .socle/socle show --index "
                                                  "{index}`, et citer l'empreinte affichée", index=index, h=h),
                         chemin, ligne)

    _consignes_citees(ctx, r, mem, base, defs)

    # Ce que les entrées nouvelles doivent prouver avoir lu.
    for ident in sorted(nouveaux):
        e = defs[ident][0]
        if e.archivee:
            continue
        if e.type == "ADR" and not any(i == "decisions" for i, _, _ in memoire.citations_index(e.texte)):
            r.erreur("memoire.lectures", trad("décision nouvelle `{ident}` sans `lu : decisions@…` : consulter "
                                              "l'index des décisions avant d'en ajouter une (`socle show "
                                              "--index decisions`)", ident=ident), e.fichier, e.ligne)
        # Une entrée renumérotée (ADR-0083) n'est pas nouvelle : son ancien
        # numéro était à la base.
        if e.type in memoire.BACKLOG and not any(a in base.definitions() for a in e.anciens) \
                and not any(i == "backlog" for i, _, _ in memoire.citations_index(e.texte)):
            r.erreur("memoire.lectures", trad("entrée nouvelle du backlog `{ident}` sans `lu : backlog@…` : "
                                              "consulter le backlog avant d'y ajouter, pour ne pas dupliquer "
                                              "(`socle show --index backlog`)", ident=ident), e.fichier, e.ligne)
        if e.type in ("ADR", "D"):
            texte = sans_question_de_seance(e.texte)
            prouves = {i for i, _, _ in memoire.citations(texte)}
            for cite in sorted({i for i, _ in memoire.mentions(texte)} - prouves - {ident}):
                r.erreur("memoire.lectures", trad("`{ident}` s'appuie sur `{cite}` sans montrer l'avoir lu : "
                                                  "citer `{cite}@<empreinte>`, l'empreinte que donne `socle "
                                                  "show {cite}`", ident=ident, cite=cite), e.fichier, e.ligne)


def _consignes_citees(ctx, r, mem: memoire.Memoire, base: memoire.Memoire, defs: dict):
    """Une consigne de l'humain citée dans un fichier de la mémoire, journal
    et chantier actif compris, porte l'empreinte de la version lue
    (`C-0003@1a2b3c4d`), que seul `socle show` imprime avec son texte exact :
    une mention nue ajoutée est refusée ; l'empreinte, elle, se juge comme
    toute citation, plus haut. Ce qui était là à la base, dans la même entrée
    (hors de toute entrée, dans le même fichier), ne se rejuge pas ; la
    question d'une décision prise en séance, recopiée de la conversation,
    non plus ; ni une consigne née dans la plage jugée, que l'agent vient
    d'écrire (B-0372). Le refus donne l'empreinte de la version actuelle."""
    from socle import readings as lp

    defs_base = base.definitions()

    def nee_dans_la_plage(i: str) -> bool:
        # Une consigne renumérotée (ADR-0083) n'est pas neuve : son autre
        # numéro était à la base.
        return i not in defs_base and not any(a in defs_base for a in defs[i][0].anciens)

    def nues_a_la_base(i: str) -> set[str]:
        return {x for x, _ in memoire.mentions_nues(defs_base[i][0].texte, ("C",))} if i in defs_base else set()

    for chemin, f in sorted(mem.fichiers.items()):
        nues = memoire.mentions_nues(f.texte, ("C",))
        if not nues:
            continue
        exemptes = _mentions_de_seance(f)
        avant = None
        for ident, ligne in nues:
            if ident not in defs or (ident, ligne) in exemptes:
                continue  # inventée : `memoire.references` le dit
            if nee_dans_la_plage(ident):
                continue
            soi = lp.entree_englobante(mem, chemin, ligne)
            if soi is not None and soi.id == ident and soi.ligne == ligne:
                continue  # sa définition
            if soi is None:
                if avant is None:
                    avant = {i for i, _ in memoire.mentions_nues(ctx.lire_base(chemin) or "", ("C",))}
                if ident in avant:
                    continue
            elif any(ident in nues_a_la_base(i) for i in (soi.id, *soi.anciens)):
                continue
            r.erreur("memoire.lectures", trad("`{ident}`, une consigne de l'humain, cité sans son empreinte : son "
                                              "texte exact se lit avant de s'appuyer sur elle, `python3 "
                                              ".socle/socle show {ident}`, et se cite `{ident}@{h}`, l'empreinte "
                                              "de sa version actuelle", ident=ident,
                                              h=memoire.empreinte_entree(defs[ident][0])), chemin, ligne)


def _mentions_de_seance(f: memoire.FichierMemoire) -> set[tuple[str, int]]:
    """Dans une décision prise en séance, les mentions que porte sa question,
    recopiée de la conversation, et celles du titre qu'elle cite aussi
    (comme `sans_question_de_seance`)."""
    if memoire.couche_attendue(f.chemin) != "demandes" or not SEANCE.search(f.texte):
        return set()
    res: set[tuple[str, int]] = set()
    for m in QUESTION_SEANCE.finditer(f.texte):
        debut = f.texte.count("\n", 0, m.start())
        res |= {(i, debut + ligne) for i, ligne in memoire.mentions(m.group(0))}
    cites = {i for i, _ in res}
    for e in f.entrees:
        if e.parent is None:
            res |= {(i, e.ligne) for i in cites}
    return res


# --------------------------------------------------------------------------
# Preuves, backlog
# --------------------------------------------------------------------------

TYPES_PREUVE = {"commit", "fichier", "cmd", "id"}


@controle("memoire.preuves")
def preuves(ctx, r):
    """Un fait mesuré pointe vers sa preuve ; un fait réfuté garde sa trace ; un
    fait validé cite la demande que l'humain a validée. Une consigne levée
    cite celle qui la lève."""
    par_id = {d.id: d for d in ctx.demandes if d.id}
    for e in ctx.memoire.entrees("C"):
        if e.statut != "levee":
            continue
        cites = [c for t, c in e.refs("levee-par") if t == "id" and memoire.type_d_id(c) == "D"]
        if not cites:
            r.erreur("memoire.preuves", trad("`{id}` levée sans `levée-par : D-NNNN` — une consigne ne se lève que "
                                             "par la parole de l'humain : une demande qu'il a validée, en séance "
                                             "comme en file", id=e.id), e.fichier, e.ligne)
        for c in cites:
            d = par_id.get(c)
            if d is None or not d.validee:
                r.erreur("memoire.preuves", trad("`{id}` cite `{demande}`, qui n'a pas de réponse « valider »",
                                                 id=e.id, demande=c), e.fichier, e.ligne)
    for e in ctx.memoire.entrees("F"):
        if e.statut == "mesure":
            if not {t for t, _ in e.refs("preuve")} & TYPES_PREUVE:
                r.erreur("memoire.preuves", trad("`{id}` est « mesuré » sans `preuve` (commit:, fichier:, cmd: "
                                                 "ou identifiant)", id=e.id), e.fichier, e.ligne)
        elif e.statut == "refute":
            if not e.barre:
                r.erreur("memoire.preuves", trad("`{id}` réfuté : son titre se barre (`~~…~~`), il ne s'efface "
                                                 "pas", id=e.id), e.fichier, e.ligne)
            if not {t for t, _ in e.refs("refutation", "preuve")} & TYPES_PREUVE:
                r.erreur("memoire.preuves", trad("`{id}` réfuté sans `refutation` qui pointe vers la mesure",
                                                 id=e.id), e.fichier, e.ligne)
        elif e.statut == "valide":
            cites = [c for t, c in e.refs("validation") if t == "id" and c.startswith("D-")]
            if not cites:
                r.erreur("memoire.preuves", trad("`{id}` « validé » sans `validation : D-NNNN` — ce statut ne "
                                                 "s'écrit que par l'humain, via une demande", id=e.id), e.fichier, e.ligne)
            for c in cites:
                d = par_id.get(c)
                if d is None or not d.validee:
                    r.erreur("memoire.preuves", trad("`{id}` cite `{demande}`, qui n'a pas de réponse « valider »",
                                                     id=e.id, demande=c), e.fichier, e.ligne)


@controle("memoire.collisions", base=True)
def collisions(ctx, r):
    """Un identifiant que la branche définit et que la branche par défaut a
    pris aussi depuis leur divergence, pour une autre entrée, serait défini
    deux fois à la fusion : dit avant, avec la commande qui répare."""
    from socle import identifiers as identifiants

    bases = identifiants.bases_a_comparer(ctx.racine, ctx.base)
    for ident, ici, la_bas in identifiants.collisions(ctx.racine, ctx.tete, ctx.memoire, bases):
        r.erreur("memoire.collisions", trad("`{ident}` est pris aussi sur la branche par défaut, depuis que "
                                            "cette branche s'en est séparée, pour « {titre} » : à la fusion, "
                                            "il serait défini deux fois. `python3 .socle/socle renumber "
                                            "{ident}` lui donne le prochain libre et le reporte",
                                            ident=ident, titre=la_bas.titre), ici.fichier, ici.ligne)


@controle("memoire.backlog")
def backlog(ctx, r):
    """Chaque entrée du backlog a une origine ; une entrée close a une référence, et elle est rangée avec les
    closes ; une entrée faite a coché tout ce que dit sa section, « Satisfait quand » pour un besoin, « Fait
    quand » pour les autres formes (ADR-0083).

    Un lot relu se clôt sans recul (ADR-0100) ; à tout statut, une ligne de sa section « Revues » qui se donne pour
    un bloquant sans la forme `- Bloquant : <sa cause>` est refusée : l'historique du lot ne la compterait pas parmi
    les bloquants de sa passe."""
    for e in ctx.memoire.entrees(memoire.BACKLOG):
        if not e.refs("origine"):
            r.erreur("memoire.backlog", trad("`{id}` sans `origine` (entrée de journal, commit ou demande)",
                                             id=e.id), e.fichier, e.ligne)
        clos = e.statut in memoire.BACKLOG_CLOS
        # Faite quand ce que dit sa section est fait (D-0064).
        ouverts = [texte for coche, texte in memoire.criteres(e) if not coche]
        if e.statut == "fait" and ouverts:
            r.erreur("memoire.backlog", trad("`{id}` est clos « fait » avec un critère de « {section} » non coché : "
                                             "{criteres}", id=e.id, criteres=" ; ".join(ouverts[:3]),
                                             section=SECTIONS[memoire.est_besoin(e)]),
                     e.fichier, e.ligne)
        # Une ligne de bloquant que `passes` ne lit pas, à tout statut :
        # l'historique du lot ne la compterait pas parmi les bloquants.
        for ligne, texte in memoire.bloquants_mal_ecrits(e) if memoire.est_lot(e) else []:
            r.erreur("memoire.backlog", trad("`{id}` : « {ligne} », dans sa section « Revues », se donne pour un "
                                             "bloquant sans la forme que lit l'historique du lot, une ligne `- "
                                             "Bloquant : <sa cause>` par bloquant, ni gras, ni numéro, ni pluriel",
                                             id=e.id, ligne=texte), e.fichier, ligne)
        # `ce commit` désigne le commit qui la clôt (ADR-0117).
        if clos and not e.refs("ref") and not memoire.ref_ce_commit(e):
            r.erreur("memoire.backlog", trad("`{id}` est clos (« {statut} ») sans `ref` vers ce qui l'a clos",
                                             id=e.id, statut=e.statut), e.fichier, e.ligne)
        # Une entrée close quitte les ouvertes.
        if memoire.couche_attendue(e.fichier) == "backlog" and clos != memoire.parmi_les_clos(e.fichier):
            r.erreur("memoire.backlog", trad("`{id}` est clos (« {statut} ») mais reste parmi les entrées ouvertes : "
                                             "`python3 .socle/socle archive` le range dans `{dossier}/`",
                                             id=e.id, statut=e.statut, dossier=memoire.DOSSIER_CLOS) if clos else
                     trad("`{id}` est rangé parmi les entrées closes alors qu'il est « {statut} » : `python3 "
                          ".socle/socle archive` le remet parmi les ouvertes", id=e.id, statut=e.statut),
                     e.fichier, e.ligne)


# Le nom de la section des critères, selon que l'entrée est un besoin.
SECTIONS = {True: langue.SATISFAIT_QUAND["fr"], False: langue.FAIT_QUAND["fr"]}


@controle("memoire.ordre")
def ordre(ctx, r):
    """Une entrée du backlog n'attend (`après`) que des entrées du backlog ou
    des demandes, jamais elle-même de proche en proche, et ne se dit faite
    qu'une fois clos ce qu'elle attend : un jalon ne se clôt pas sur des
    besoins ouverts, ni un lot sur des tâches ouvertes, ni une entrée sur une
    demande sans réponse. Sa priorité, si elle en a une, est haute ou
    basse."""
    sujets = {e.id: e for e in ctx.memoire.entrees(memoire.BACKLOG) if not e.archivee}
    demandes = {e.id: e for e in ctx.memoire.entrees("D")}
    for e in sujets.values():
        p = memoire.priorite(e)
        if p is not None and p not in memoire.PRIORITES:
            r.erreur("memoire.ordre", trad("`{id}` : `priorité` vaut `haute` ou `basse`, la normale ne s'écrit pas "
                                           "({valeur})", id=e.id, valeur=e.meta["priorite"]), e.fichier, e.ligne)
        if "apres" not in e.meta:
            continue
        refs = e.refs("apres")
        if not refs or any(t != "id" or not re.fullmatch(r"(?:B|T|L|JA|D)-\d{4}", c) for t, c in refs):
            r.erreur("memoire.ordre", trad("`{id}` : `après` ne nomme que des entrées du backlog ou des demandes "
                                           "({valeur})", id=e.id, valeur=e.meta["apres"]), e.fichier, e.ligne)
        if e.statut == "fait":
            for d in memoire.dependances(e):
                if d in sujets and sujets[d].statut not in memoire.BACKLOG_CLOS:
                    r.erreur("memoire.ordre", trad("`{id}` est fait avant `{dep}`, qu'il attend, encore « {statut} »",
                                                   id=e.id, dep=d, statut=sujets[d].statut), e.fichier, e.ligne)
                elif d in demandes and not memoire.demande_close(ctx.memoire, demandes[d]):
                    r.erreur("memoire.ordre", trad("`{id}` est fait avant `{dep}`, qu'il attend, encore sans réponse",
                                                   id=e.id, dep=d), e.fichier, e.ligne)
    # Un cycle se dit une fois, depuis la plus petite de ses entrées.
    for depart in sorted(sujets):
        pile = [[depart]]
        while pile:
            chemin = pile.pop()
            suivants = memoire.dependances(sujets[chemin[-1]])
            if depart in suivants:
                e = sujets[depart]
                r.erreur("memoire.ordre", trad("`{id}` s'attend lui-même : {cycle}", id=depart,
                                               cycle=" → ".join(chemin + [depart])), e.fichier, e.ligne)
                break
            pile += [chemin + [d] for d in suivants if d in sujets and d > depart and d not in chemin]


# Le nom d'une forme, dans un message.
NOMS_DE_FORME = {"B": a_traduire("besoin"), "T": a_traduire("tâche"), "L": a_traduire("lot"),
                 "JA": a_traduire("jalon"), "D": a_traduire("demande")}
# Ce que chaque forme attend, dans un message (D-0123, point 2).
REGLES_D_ATTENTE = {
    "B": a_traduire("un besoin attend des besoins et des demandes"),
    "T": a_traduire("une tâche attend des tâches, des besoins et des demandes"),
    "L": a_traduire("un lot attend ses tâches, des demandes et le lot d'avant"),
    "JA": a_traduire("un jalon attend ses besoins, des demandes et le jalon d'avant"),
}


@controle("memoire.formes")
def formes(ctx, r):
    """Le backlog en quatre formes, chacune son préfixe (ADR-0083). Une entrée
    ouverte n'écrit pas de `forme`, ni un champ que sa forme n'a pas ; une
    tâche nomme son besoin et n'est que dans un lot ; chaque forme n'attend
    que ce qu'elle attend, par son identifiant actuel ; un besoin porte
    « Satisfait quand », une tâche « Fait quand », et l'entrée nouvelle sa
    section ; un besoin ne se clôt qu'une fois ses tâches closes, et « fait »
    que si l'une l'est, ou, sans tâche, sur ses cases (ADR-0119). Ce qui est
    clos avant la migration reste tel quel :
    la forme se juge sur les entrées ouvertes, la clôture sur une clôture
    nouvelle."""
    mem, base = ctx.memoire, ctx.memoire_base
    entrees = {e.id: e for e in mem.entrees(memoire.BACKLOG) if not e.archivee}
    anciens = mem.anciens()
    defs_base = base.definitions() if base is not None else None
    lots_de: dict[str, list[str]] = {}
    taches_de: dict[str, list[memoire.Entree]] = {}
    for e in entrees.values():
        if memoire.est_lot(e):
            for d in dict.fromkeys(memoire.dependances(e)):
                lots_de.setdefault(d, []).append(e.id)
        if memoire.est_tache(e) and memoire.besoin_de(e):
            taches_de.setdefault(memoire.besoin_de(e), []).append(e)

    def nom(type_: str) -> str:
        return trad(NOMS_DE_FORME.get(type_, type_))

    def actuel(e, champ: str, d: str) -> bool:
        """`d` n'est pas un ancien numéro ; sinon, le dire."""
        if d in anciens and d not in entrees:
            r.erreur("memoire.formes", trad("`{id}` : `{champ}` nomme `{ancien}`, ancien numéro de `{actuel}` : il "
                                            "nomme l'identifiant actuel", id=e.id, champ=champ, ancien=d,
                                            actuel=anciens[d].id), e.fichier, e.ligne)
            return False
        return True

    for e in sorted(entrees.values(), key=lambda x: x.id):
        clos = e.statut in memoire.BACKLOG_CLOS
        if not clos:
            if "forme" in e.meta:
                r.erreur("memoire.formes", trad("`{id}` écrit `forme : {valeur}` : la forme d'une entrée du backlog "
                                                "se lit sur son préfixe, `B-` besoin, `T-` tâche, `L-` lot, `JA-` "
                                                "jalon", id=e.id, valeur=memoire.nettoyer(e.meta["forme"])),
                         e.fichier, e.ligne)
            if "besoin" in e.meta and not memoire.est_tache(e):
                r.erreur("memoire.formes", trad("`{id}` ({forme}) écrit `besoin` : seule une tâche nomme le besoin "
                                                "qu'elle sert", id=e.id, forme=nom(e.type)), e.fichier, e.ligne)
            if memoire.priorite(e) and (memoire.est_lot(e) or memoire.est_jalon(e)):
                r.erreur("memoire.formes", trad("`{id}` ({forme}) écrit une priorité : un lot ni un jalon ne sont "
                                                "jamais prêts, elle se donne à un besoin ou à une tâche",
                                                id=e.id, forme=nom(e.type)), e.fichier, e.ligne)
            if memoire.est_tache(e):
                b = memoire.besoin_de(e)
                if b is None:
                    r.erreur("memoire.formes", trad("`{id}` est une tâche sans besoin : elle nomme celui qu'elle sert, "
                                                    "`besoin : B-NNNN`", id=e.id), e.fichier, e.ligne)
                elif actuel(e, "besoin", b) and not (b in entrees and memoire.est_besoin(entrees[b])):
                    r.erreur("memoire.formes", trad("`{id}` : `besoin : {besoin}` ne nomme pas un besoin du backlog",
                                                    id=e.id, besoin=b), e.fichier, e.ligne)
                lots = lots_de.get(e.id, [])
                if len(lots) > 1:
                    r.erreur("memoire.formes", trad("`{id}` est dans {n} lots ({lots}) : une tâche est dans un lot "
                                                    "au plus", id=e.id, n=len(lots), lots=", ".join(lots)),
                             e.fichier, e.ligne)
            for d in memoire.dependances(e):
                type_d = memoire.type_d_id(d)
                if not actuel(e, "après", d) or type_d is None:
                    continue
                if type_d not in memoire.ATTENDUS[e.type]:
                    r.erreur("memoire.formes", trad("`{id}` ({forme}) attend `{dep}` ({forme_dep}) : {regle}",
                                                    id=e.id, forme=nom(e.type), dep=d, forme_dep=nom(type_d),
                                                    regle=trad(REGLES_D_ATTENTE[e.type])), e.fichier, e.ligne)
            if memoire.est_besoin(e) and memoire.SECTION_FAIT_QUAND.search(e.corps):
                r.erreur("memoire.formes", trad("`{id}` est un besoin : sa section est « Satisfait quand », un "
                                                "résultat ; « Fait quand » est celle d'une tâche", id=e.id),
                         e.fichier, e.ligne)
            if memoire.est_tache(e) and memoire.SECTION_SATISFAIT_QUAND.search(e.corps):
                r.erreur("memoire.formes", trad("`{id}` est une tâche : sa section est « Fait quand », qu'un test "
                                                "vérifie ; « Satisfait quand » est celle d'un besoin", id=e.id),
                         e.fichier, e.ligne)
        if defs_base is None:
            continue
        # L'entrée à la base, sous son numéro ou sous l'ancien.
        avant = next((defs_base[i][0] for i in (e.id, *e.anciens) if i in defs_base), None)
        if avant is None and (memoire.est_besoin(e) or memoire.est_tache(e)) \
                and not memoire.section_de(e).search(e.corps):
            r.erreur("memoire.formes", trad("`{id}` : entrée nouvelle ({forme}) sans sa section « {section} »", id=e.id,
                                            forme=nom(e.type), section=SECTIONS[memoire.est_besoin(e)]),
                     e.fichier, e.ligne)
        if memoire.est_besoin(e) and clos and (avant is None or avant.statut not in memoire.BACKLOG_CLOS):
            siennes = taches_de.get(e.id, [])
            ouvertes = [t.id for t in siennes if t.statut not in memoire.BACKLOG_CLOS]
            if ouvertes:
                r.erreur("memoire.formes", trad("`{id}` est clos (« {statut} ») avec une tâche ouverte : {taches}",
                                                id=e.id, statut=e.statut, taches=", ".join(ouvertes)),
                         e.fichier, e.ligne)
            elif e.statut == "fait" and siennes and not any(t.statut == "fait" for t in siennes):
                r.erreur("memoire.formes", trad("`{id}` est fait sans tâche faite : un besoin qui a eu des tâches "
                                                "se ferme quand elles sont closes, l'une au moins faite ; toutes "
                                                "abandonnées, il s'abandonne", id=e.id), e.fichier, e.ligne)
            elif e.statut == "fait" and not siennes and not memoire.criteres(e):
                # Sans tâche, le besoin se ferme sur ses cases (ADR-0119) ;
                # `memoire.backlog` refuse celui dont une case reste vide.
                r.erreur("memoire.formes", trad("`{id}` est fait sans tâche ni case : un besoin sans tâche se ferme "
                                                "sur sa section « Satisfait quand », cochée ; sinon il s'abandonne",
                                                id=e.id), e.fichier, e.ligne)


# Ce qu'est un besoin que le contrôle de la réserve refuse sans place.
SANS_PLACE = {"nouveau": a_traduire("un besoin nouveau"), "sorti": a_traduire("un besoin sorti d'un jalon ouvert")}


def _est_nouvelle(e: memoire.Entree, connus: dict) -> bool:
    """Une entrée que la base ne connaît pas. Renumérotée (ADR-0083), elle
    n'est pas nouvelle : son autre numéro était à la base."""
    return e.id not in connus and not any(a in connus for a in e.anciens)


def _paragraphes(texte: str) -> list[str]:
    """Les paragraphes d'un texte, leurs blancs réduits ; chaque case d'une
    liste (`- [ ]`) est le sien."""
    res: list[list[str]] = [[]]
    for ligne in texte.splitlines():
        if not ligne.strip() or ligne.lstrip().startswith("- ["):
            res.append([])
        res[-1] += ligne.split()
    return [" ".join(mots) for mots in res if mots]


@lru_cache(maxsize=1)
def _gabarits() -> dict[str, tuple[frozenset[str], frozenset[str]]]:
    """Par type d'entrée, ce que `socle new` laisse à remplir, dans les deux
    langues : les paragraphes qui portent un trou, et les trous eux-mêmes."""
    paragraphes: dict[str, set[str]] = {}
    defauts = [{"B": s} for s in langue.SQUELETTE_DEFAUT.values()]
    for squelettes in [*langue.SQUELETTES.values(), *defauts]:
        for type_, squelette in squelettes.items():
            paragraphes.setdefault(type_, set()).update(p for p in _paragraphes(squelette) if demandes.TROU.search(p))
    return {type_: (frozenset(ps), frozenset(m for p in ps for m in demandes.TROU.findall(p)))
            for type_, ps in paragraphes.items()}


@controle("memoire.gabarit", base=True)
def gabarit(ctx, r):
    """Une entrée nouvelle ne garde rien du gabarit de `socle new` : ni un
    paragraphe à remplir, ni un champ. Une phrase qui cite le gabarit passe,
    et une entrée d'avant la base ne se juge pas : son reste de gabarit peut
    encore se remplir (`_seulement_rempli`), sans que rien l'exige."""
    defs, defs_base = ctx.memoire.definitions(), ctx.memoire_base.definitions()
    for _, (e, *_) in sorted(defs.items()):
        if e.archivee or e.type not in _gabarits() or not _est_nouvelle(e, defs_base):
            continue
        paragraphes, trous = _gabarits()[e.type]
        reste = next((p for p in _paragraphes(e.corps) if p in paragraphes), None) \
            or next((v for v in map(str.strip, e.meta.values()) if v in trous), None)
        if reste:
            r.erreur("memoire.gabarit", trad("`{id}` garde le gabarit de `socle new`, « {reste} » : écrire son texte "
                                             "maintenant, tant qu'il est dans la conversation ; son écriture a pu "
                                             "être refusée, ou viser un autre fichier", id=e.id, reste=reste),
                     e.fichier, e.ligne)


@controle("memoire.reserve", base=True)
def reserve(ctx, r):
    """Un besoin de la réserve a sa raison quand il y entre, et la réserve
    est triée quand un jalon se clôt. Quand un jalon est ouvert, un besoin
    ouvert nouveau dans la plage, ou sorti d'un jalon ouvert à la base,
    qu'aucun jalon ouvert n'attend, porte sa raison de réserve : il naît
    rangé (ADR-0118), et le contrôle ne fait que rattraper l'oubli. Un
    jalon ouvert à la base et clos à la tête exige chaque besoin de la
    réserve avec sa raison et un `trié` au moins égal au plus haut lot de
    la base, que des lots clos ensuite sur la branche ne dépassent pas. Un
    besoin d'avant sans raison ne se refuse pas ; un besoin pour l'humain
    ne se trie pas."""
    mem, base = ctx.memoire, ctx.memoire_base
    g, gb = memoire.Graphe(mem), memoire.Graphe(base)
    a_trier = [e for e in memoire.reserve(g) if not memoire.pour_l_humain(e)]
    seuil = memoire.plus_haut_lot(base)
    non_tries = [e for e in a_trier if not memoire.raison_de_reserve(e) or (memoire.tri_de(e) or 0) < seuil]
    dits: set[str] = set()
    for i, j in sorted(g.entrees.items()):
        if not non_tries or not memoire.est_jalon(j) or j.statut not in memoire.BACKLOG_CLOS or not gb.ouvert(i):
            continue
        dits |= {e.id for e in non_tries}
        r.erreur("memoire.reserve", trad("`{jalon}` se clôt sur une réserve non triée : {ids} ; avant de clore un "
                                         "jalon, chaque besoin de la réserve rejoint un jalon à venir, reste en "
                                         "réserve, sa raison et son tri récrits ({champs}), ou se propose à "
                                         "l'humain pour abandon, par une demande que sa raison nomme",
                                         jalon=i, ids=", ".join(e.id for e in non_tries),
                                         champs=memoire.champs_de_reserve(mem)), j.fichier, j.ligne)
    if not memoire.jalons_ouverts(g):
        return
    defs_base, sortis = base.definitions(), memoire.attendus_des_jalons(gb)
    for e in a_trier:
        if e.id in dits or memoire.raison_de_reserve(e):
            continue
        nouveau = _est_nouvelle(e, defs_base)
        if nouveau or e.id in sortis:
            r.erreur("memoire.reserve", trad("`{id}`, {quoi}, n'a pas de place : {ranger} ; à sa création, `socle new "
                                             "need \"…\" --milestone JA-NNNN` ou `--reserve \"<raison>\"`", id=e.id,
                                             quoi=trad(SANS_PLACE["nouveau" if nouveau else "sorti"]),
                                             ranger=memoire.comment_ranger(g)), e.fichier, e.ligne)


# --------------------------------------------------------------------------
# Budgets, péremption, retard
# --------------------------------------------------------------------------


@controle("memoire.budgets")
def budgets(ctx, r):
    """Chaque couche et le fichier d'instructions ont un plafond de taille."""
    budgets = ctx.projet.gf("budgets", defaut={}) or {}
    couverts = set()
    ch = ctx.projet.chemins
    # Un sujet rangé avec les clos garde le plafond d'un sujet.
    miroirs = {c: memoire.hors_des_clos(c) for c in ctx.fichiers if memoire.parmi_les_clos(c)}
    for motif, b in budgets.items():
        vises = set(outils.filtrer(ctx.fichiers, [motif])) | {c for c, m in miroirs.items() if outils.correspond(m, [motif])}
        for chemin in sorted(vises):
            couverts.add(chemin)
            texte = ctx.lire(chemin) or ""
            # Les lignes d'empreinte d'une demande, un fichier protégé et son
            # empreinte, ne comptent pas : l'humain lit les fichiers dans la
            # pull request, et la liste d'une mise à jour ne doit rien
            # coûter au contexte (ADR-0058).
            demande = miroirs.get(chemin, chemin).startswith(ch.demandes + "/") and not memoire.est_reponse(chemin)
            if demande:
                texte = demandes.hors_empreintes(texte, ctx.projet)
            octets = len(texte.encode("utf-8"))
            lignes = texte.count("\n") + (0 if texte.endswith("\n") or not texte else 1)
            # Rien ne s'archive d'un fichier d'instructions, et la section du
            # socle s'y régénère à chaque mise à jour (B-0129).
            instructions_ = chemin in (config.INSTRUCTIONS, "CLAUDE.md")
            if "max_bytes" in b and octets > b["max_bytes"] and instructions_:
                r.erreur("memoire.budgets", trad("{octets} octets pour un budget de {budget} ({motif}) : resserrer "
                                                 "la partie propre au projet, hors de la section du socle, ou "
                                                 "relever le budget par une demande validée", octets=octets,
                                                 budget=b['max_bytes'], motif=motif), chemin)
            elif "max_bytes" in b and octets > b["max_bytes"] and demande:
                r.erreur("memoire.budgets", trad("{octets} octets pour un budget de {budget} ({motif}), les lignes "
                                                 "d'empreinte mises à part : resserrer la demande, ou y ramener à "
                                                 "une ligne d'empreinte, le chemin et l'empreinte sans rien "
                                                 "d'autre, chaque fichier protégé qu'elle fait approuver",
                                                 octets=octets, budget=b['max_bytes'], motif=motif), chemin)
            elif "max_bytes" in b and octets > b["max_bytes"]:
                r.erreur("memoire.budgets", trad("{octets} octets pour un budget de {budget} ({motif}) : archiver "
                                                 "dans le journal", octets=octets, budget=b['max_bytes'], motif=motif), chemin)
            if "max_lines" in b and lignes > b["max_lines"] and instructions_:
                r.erreur("memoire.budgets", trad("{lignes} lignes pour un budget de {budget} ({motif}) : resserrer "
                                                 "la partie propre au projet, hors de la section du socle, ou "
                                                 "relever le budget par une demande validée", lignes=lignes,
                                                 budget=b['max_lines'], motif=motif), chemin)
            elif "max_lines" in b and lignes > b["max_lines"]:
                r.erreur("memoire.budgets", trad("{lignes} lignes pour un budget de {budget} ({motif}) : archiver "
                                                 "dans le journal", lignes=lignes, budget=b['max_lines'], motif=motif), chemin)
    # Le fichier d'instructions est AGENTS.md ; tant qu'une adoption garde
    # CLAUDE.md comme source (renommage en attente), c'est lui qui est relu.
    instructions = [config.INSTRUCTIONS]
    if (ctx.lire("CLAUDE.md") or "").strip() not in ("", "@AGENTS.md"):
        instructions.append("CLAUDE.md")
    # La passation, que le moteur écrit d'une forme fixe et que la session
    # neuve retire, ne s'injecte pas au démarrage : l'état n'en dit qu'une
    # ligne. Aucun budget ne lui est exigé.
    for chemin in list(ctx.memoire.fichiers) + instructions:
        if chemin in ctx.fichiers and chemin not in couverts and chemin != ch.passation:
            r.erreur("memoire.budgets", trad("aucun budget ne couvre ce fichier (`[budgets]` des garde-fous)"), chemin)


def date_derniere_modif(ctx, chemin: str) -> float | None:
    if ctx.tete is None and chemin in ctx._cache.setdefault("sales", _sales(ctx)):
        return time.time()
    rev = ctx.rev_commit
    if not outils.a_des_commits(ctx.racine):
        return time.time()
    sortie = outils.git(ctx.racine, "log", "-1", "--format=%ct", rev, "--", chemin, check=False).strip()
    return float(sortie) if sortie else None


def _sales(ctx) -> set[str]:
    if not outils.a_des_commits(ctx.racine):
        return set(ctx.fichiers)
    sortie = outils.git(ctx.racine, "status", "--porcelain", "-z", check=False)
    return {e[3:] for e in sortie.split("\0") if len(e) > 3}


@controle("memoire.peremption")
def peremption(ctx, r):
    """Un chantier actif qui ne bouge plus est signalé — un avertissement, pas un échec."""
    jours = ctx.projet.gf("staleness", "active_days", defaut=7)
    chemin = ctx.projet.chemins.actif
    if chemin not in ctx.fichiers:
        return
    t = date_derniere_modif(ctx, chemin)
    if t is None:
        return
    age = (time.time() - t) / 86400
    if age > jours:
        r.avertir("memoire.peremption", trad("chantier actif inchangé depuis {age} jours (seuil : {jours})",
                                             age=format(age, '.0f'), jours=jours), chemin)


@controle("memoire.retard", etages=("agent",), base=True)
def retard(ctx, r):
    """Du code a changé et la mémoire non : la fin de tour attend sa mise à jour."""
    if not ctx.projet.gf("memory", "require_update_on_code_change", defaut=True):
        return
    code = outils.filtrer(ctx.changes, ctx.projet.chemins_code())
    if code and not any(memoire.est_memoire(c) for c in ctx.changes):
        r.erreur("memoire.retard", trad("{n} fichier(s) de code changé(s) depuis la base et aucun de "
                                        "`{memoire}/` : mettre à jour le chantier actif ou le journal avant de "
                                        "conclure", n=len(code), memoire=ctx.projet.chemins.memoire))


# --------------------------------------------------------------------------
# Ajout seul : comparé à la base
# --------------------------------------------------------------------------


def _corps_sans_meta(e: memoire.Entree) -> str:
    """Le texte de l'entrée sans son titre ni sa ligne de métadonnées, celle
    qui suit le titre. Une citation du corps en fait partie : la réécrire,
    c'est réécrire la décision."""
    lignes = e.texte.splitlines()[1:]
    j = 0
    while j < len(lignes) and not lignes[j].strip():
        j += 1
    while j < len(lignes) and lignes[j].lstrip().startswith(">"):
        j += 1
    return "\n".join(lignes[j:]).strip()


def _norm(t: str) -> str:
    return "\n".join(l.rstrip() for l in t.strip().splitlines())


def _titres_a_plat(t: str) -> str:
    """Les titres d'un texte, tous au même niveau : une entrée rangée dans
    le journal descend d'un niveau, son texte ne change pas pour autant."""
    return re.sub(r"(?m)^#{1,6}(?=\s)", "#", t)


@controle("memoire.ajout-seul", base=True)
def ajout_seul(ctx, r):
    """Journal et décisions en ajout seul ; un fait ne disparaît pas, ne change
    qu'avec une nouvelle preuve, et se barre quand il est réfuté."""
    _comparer(ctx, r, ctx.memoire_base.definitions(), ctx.memoire.definitions())
    reponses_base = {c for c in ctx.fichiers_base if memoire.est_reponse(c)}
    for c in sorted(reponses_base):
        if ctx.lire(c) != ctx.lire_base(c):
            r.erreur("memoire.ajout-seul", trad("réponse humaine modifiée ou supprimée : elle est définitive"), c)


def _comparer(ctx, r, avant: dict, apres: dict):
    # Une entrée du backlog renumérotée (ADR-0083) se retrouve par son
    # ancien numéro.
    anciens = {x: d[0] for d in apres.values() for x in d[0].anciens}
    for ident, defs in avant.items():
        a = defs[0]
        b = apres.get(ident, [anciens.get(ident)])[0]
        if a.type == "J":
            if b is None:
                r.erreur("memoire.ajout-seul", trad("entrée de journal `{ident}` supprimée (le journal est en "
                                                    "ajout seul)", ident=ident), a.fichier, a.ligne)
            elif _norm(a.texte) != _norm(b.texte) and not _seulement_ajouts(a.texte, b.texte) \
                    and not _seulement_rempli(a, b):
                r.erreur("memoire.ajout-seul", trad("entrée de journal `{ident}` modifiée (le journal est en "
                                                    "ajout seul)", ident=ident), b.fichier, b.ligne)
        elif a.type == "ADR":
            if b is None:
                r.erreur("memoire.ajout-seul", trad("décision `{ident}` supprimée (une décision se remplace, "
                                                    "elle ne s'efface pas)", ident=ident), a.fichier, a.ligne)
                continue
            if (_norm(_corps_sans_meta(a)) != _norm(_corps_sans_meta(b)) or a.titre != b.titre) \
                    and not _seulement_rempli(a, b):
                r.erreur("memoire.ajout-seul", trad("décision `{ident}` réécrite : seul son statut peut "
                                                    "changer, une décision nouvelle la remplace", ident=ident), b.fichier, b.ligne)
            if a.statut != b.statut and (a.statut, b.statut) not in TRANSITIONS_ADR:
                r.erreur("memoire.ajout-seul", trad("décision `{ident}` : passage « {statut} » → « {apres} » "
                                                    "interdit", ident=ident, statut=a.statut, apres=b.statut), b.fichier, b.ligne)
            if b.statut == "remplacee" and not [c for t, c in b.refs("remplacee-par") if t == "id"]:
                r.erreur("memoire.ajout-seul", trad("décision `{ident}` remplacée sans `remplacée-par : "
                                                    "ADR-NNNN`", ident=ident), b.fichier, b.ligne)
        elif a.type == "F":
            if b is None:
                r.erreur("memoire.ajout-seul", trad("fait `{ident}` effacé : un fait se barre (réfuté) ou "
                                                    "s'archive dans le journal, jamais ne disparaît",
                                                    ident=ident), a.fichier, a.ligne)
                continue
            if b.archivee:
                continue
            if _norm(a.texte) == _norm(b.texte):
                continue
            nouvelles = set(b.refs("preuve", "refutation", "validation")) - set(a.refs("preuve", "refutation", "validation"))
            if not nouvelles and not _seulement_rempli(a, b):
                r.erreur("memoire.ajout-seul", trad("fait `{ident}` modifié sans référence de preuve nouvelle",
                                                    ident=ident), b.fichier, b.ligne)
            if b.statut == "refute" and a.statut != "refute":
                if _norm(a.corps) and _norm(a.corps) not in _norm(b.corps):
                    r.erreur("memoire.ajout-seul", trad("fait `{ident}` réfuté : son texte se garde, barré ; "
                                                        "il ne se réécrit pas", ident=ident), b.fichier, b.ligne)
        elif a.type in memoire.BACKLOG:
            # Une entrée ne quitte pas le backlog : close, elle se range avec
            # les closes.
            if b is None or b.archivee and not a.archivee:
                r.erreur("memoire.ajout-seul", trad("entrée `{ident}` disparue du backlog : une entrée close se "
                                                    "range par `socle archive`, elle ne s'efface pas", ident=ident),
                         a.fichier, a.ligne)
        elif a.type == "D":
            if b is None:
                r.erreur("memoire.ajout-seul", trad("demande `{ident}` supprimée (la retirer : `retirée : "
                                                    "<raison>` dans ses métadonnées)", ident=ident), a.fichier, a.ligne)
        elif a.type == "C":
            if b is None:
                r.erreur("memoire.ajout-seul", trad("consigne `{ident}` effacée : une consigne ne disparaît pas ; "
                                                    "levée par la parole de l'humain, elle se range dans le journal "
                                                    "par `socle archive`", ident=ident), a.fichier, a.ligne)
                continue
            if b.archivee and not a.archivee and b.statut != "levee":
                r.erreur("memoire.ajout-seul", trad("consigne `{ident}` rangée dans le journal sans être levée : "
                                                    "seule une consigne levée quitte les consignes", ident=ident),
                         b.fichier, b.ligne)
            if _norm(_titres_a_plat(_corps_sans_meta(a))) != _norm(_titres_a_plat(_corps_sans_meta(b))) \
                    and not _seulement_rempli(a, b):
                r.erreur("memoire.ajout-seul", trad("consigne `{ident}` : son texte exact a changé ; il ne change "
                                                    "jamais. Une consigne que l'humain modifie est une consigne "
                                                    "nouvelle, et sa parole lève l'ancienne", ident=ident),
                         b.fichier, b.ligne)


def _seulement_rempli(a: memoire.Entree, b: memoire.Entree) -> bool:
    """L'entrée `a` gardait à la base un reste du gabarit de `socle new`, et
    `b` n'a fait que le remplacer, ou le retirer : un trou n'est la parole de
    personne, et l'ajout seul interdisait de corriger ce que
    `memoire.gabarit` refuse sur une branche déjà poussée (ADR-0165). Tout ce
    qui était écrit d'autre y est encore, à sa place. Rien ne s'y ajoute, hors
    du trou, sauf à la suite d'une entrée du journal, comme sans trou."""
    paragraphes, trous = _gabarits().get(a.type, (frozenset(), frozenset()))
    motif, reste = "", False
    for i, bloc in enumerate(re.split(r"\n\s*\n", _norm(a.texte))):
        if i and " ".join(bloc.split()) in paragraphes and not (bloc.startswith(">") and " · " in bloc):
            motif, reste = motif + r"(?:\n\n.+)?", True
            continue
        ecrit = re.escape(bloc)
        for trou in trous if bloc.startswith(">") else ():
            if trou in bloc:
                ecrit, reste = ecrit.replace(re.escape(trou), r"[^\n]+"), True
        motif += (r"\n\n" if i else "") + ecrit
    suite = r"(?:\n.*)?" if a.type == "J" else ""
    return reste and re.fullmatch(motif + suite, re.sub(r"\n\s*\n", "\n\n", _norm(b.texte)), re.S) is not None


def _seulement_ajouts(avant: str, apres: str) -> bool:
    """Une entrée de journal qui reçoit une archive imbriquée à la suite de son
    texte reste en ajout seul ; un ajout commence sur une ligne nouvelle,
    jamais au milieu d'une phrase."""
    a, b = _norm(avant), _norm(apres)
    return b == a or b.startswith(a + "\n")


# --------------------------------------------------------------------------
# Demandes
# --------------------------------------------------------------------------


@controle("demandes.contrat")
def contrat(ctx, r):
    """Toute demande en attente est autonome : huit champs, aucun identifiant nu."""
    for d in ctx.demandes:
        if d.reponse is not None:
            continue  # gelée : elle a été lintée quand elle a été écrite
        for faute in demandes.linter(d, ctx.projet):
            r.erreur("demandes.contrat", faute, d.chemin)


@controle("demandes.reponses")
def reponses(ctx, r):
    """Une réponse porte sur le texte exact de sa demande et en est une réponse possible."""
    for d in ctx.demandes:
        for faute in demandes.verifier_reponse(d):
            r.erreur("demandes.reponses", faute, d.chemin_reponse or d.chemin)
    for c in ctx.fichiers:
        if memoire.est_reponse(c):
            if memoire.demande_de_reponse(c) not in ctx.fichiers:
                r.erreur("demandes.reponses", trad("réponse sans demande"), c)


@controle("instructions.source-unique")
def source_unique(ctx, r):
    """Un seul fichier d'instructions fait foi : `AGENTS.md`, que `CLAUDE.md`
    importe en une ligne ; ou, sans `AGENTS.md`, `CLAUDE.md` qui porte la
    section du socle, quand l'installeur l'a gardé parce que le projet le
    nomme. Cette section y tient une fois, entre ses deux marqueurs : sans eux,
    la mise à jour ne la régénère pas (ADR-0193)."""
    def juger_la_section(chemin: str, texte: str):
        if config.section_du_socle(texte) is None:
            r.erreur("instructions.source-unique", trad(
                "la section du socle doit y tenir une seule fois, entre `{debut}` et `{fin}`, chacun seul sur sa "
                "ligne ; trouvés : {n} de début, {m} de fin. Remettre la ligne retirée (`git log -p -- {chemin}` la "
                "montre), ou retirer la section en double, la plus ancienne ; absente, l'installeur relancé la "
                "repose", debut=config.DEBUT_SOCLE, fin=config.FIN_SOCLE, chemin=chemin,
                n=len(config.MARQUEUR_DE_DEBUT.findall(texte)), m=len(config.MARQUEUR_DE_FIN.findall(texte))), chemin)

    if config.INSTRUCTIONS not in ctx.fichiers:
        texte = (ctx.lire("CLAUDE.md") or "") if "CLAUDE.md" in ctx.fichiers else ""
        if config.MARQUEUR_DE_DEBUT.search(texte) or config.MARQUEUR_DE_FIN.search(texte):
            juger_la_section("CLAUDE.md", texte)
            return
        r.erreur("instructions.source-unique", trad("AGENTS.md absent, et CLAUDE.md ne porte pas la section du "
                                                    "socle : aucun fichier d'instructions ne fait foi"))
        return
    juger_la_section(config.INSTRUCTIONS, ctx.lire(config.INSTRUCTIONS) or "")
    if "CLAUDE.md" in ctx.fichiers:
        texte = (ctx.lire("CLAUDE.md") or "").strip()
        if texte != "@AGENTS.md":
            r.erreur("instructions.source-unique", trad("CLAUDE.md doit contenir la seule ligne `@AGENTS.md` "
                                                        "(aucune copie à synchroniser)"), "CLAUDE.md")
