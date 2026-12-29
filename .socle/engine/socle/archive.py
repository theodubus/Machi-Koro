"""Archivage : `socle archive` range les entrées closes du backlog, de
toutes formes, à l'écart des ouvertes, et les consignes levées de l'humain
dans le journal, comme les faits archivés ; `socle close` clôt une entrée
du backlog en un geste, son statut, sa référence et son rangement
(ADR-0117) ; `socle start` la passe en cours. L'un et l'autre inscrivent
l'utilisation de chaque fenêtre, qu'ils exigent d'un lot, pour mesurer son
coût (ADR-0120)."""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

from socle import config, language as langue, memory as memoire, utils as outils
from socle.messages import trad


def archiver_backlog(projet: config.Projet) -> int:
    deplaces = ranger_backlog(projet.racine)
    for avant, apres in deplaces:
        print(f"{avant} → {apres}")
    print(trad("{n} entrée(s) rangée(s) : les closes dans `{dossier}/`, les ouvertes hors de lui",
               n=len(deplaces), dossier=memoire.DOSSIER_CLOS) if deplaces else trad("le backlog est déjà rangé"))
    rangees = ranger_consignes(projet, date.today().isoformat())
    for ident, journal in rangees:
        print(f"{ident} → {journal}")
    if rangees:
        print(trad("{n} consigne(s) levée(s) rangée(s) dans le journal : leur identifiant reste résolu",
                   n=len(rangees)))
    return 0


def ranger_consignes(projet: config.Projet, jour: str) -> list[tuple[str, str]]:
    """Range chaque consigne levée dans le journal, sous une entrée du jour
    qui le dit, comme un fait archivé : elle garde son identifiant, sa ligne
    de métadonnées et son texte exact, ses titres un niveau plus bas. Rend
    les consignes rangées, (identifiant, fichier du journal)."""
    from socle import identifiers as identifiants

    racine, ch = projet.racine, projet.chemins
    lg = langue.du_projet(projet)
    mem = memoire.Memoire.charger(racine)
    f = mem.fichiers.get(ch.consignes)
    levees = [e for e in (f.entrees if f else []) if e.type == "C" and not e.archivee and e.statut == "levee"]
    if not levees:
        return []
    ident = mem.prochain_id("J", date=jour, pris_ailleurs=identifiants.pris_ailleurs(racine, "J"))
    bloc = (f"\n## {ident} — {langue.mot(langue.TEXTES, 'titre-consignes-rangees', lg)}\n\n"
            f"{langue.mot(langue.TEXTES, 'texte-consignes-rangees', lg)}\n\n"
            + "\n\n".join(re.sub(r"(?m)^(#{1,5})(?=\s)", r"\1#", e.texte) for e in levees) + "\n")
    cible = memoire.fichier_journal(racine / ch.journal, jour[:7], projet.budget_octets(f"{ch.journal}/{jour[:7]}.md"),
                                    len(bloc.encode("utf-8")))
    if not cible.is_file():
        outils.ecrire(cible, f"{langue.entete_fichier('journal', 'publique', lg)}\n"
                             f"# {langue.mot(langue.TEXTES, 'titre-journal', lg)} — {jour[:7]}\n")
    texte = cible.read_text(encoding="utf-8")
    cible.write_text(texte.rstrip("\n") + "\n" + bloc, encoding="utf-8")
    # Chaque consigne rangée quitte son fichier, avec les lignes vides
    # qui la suivent : le texte des autres ne change pas.
    texte = (racine / ch.consignes).read_text(encoding="utf-8")
    for e in levees:
        debut = texte.find(e.texte)
        if debut < 0:
            continue
        fin = debut + len(e.texte)
        while fin < len(texte) and texte[fin] == "\n":
            fin += 1
        texte = texte[:debut] + texte[fin:]
    (racine / ch.consignes).write_text(texte.rstrip("\n") + "\n", encoding="utf-8")
    relatif = str(cible.relative_to(racine)).replace("\\", "/")
    return [(e.id, relatif) for e in levees]


def ranger_backlog(racine: Path, indexer: bool = True) -> list[tuple[str, str]]:
    """Range chaque entrée du backlog selon son statut : une entrée
    close dans le sous-dossier des clos, une ouverte hors de lui. Un
    déplacement suivi par le dépôt est indexé, sauf `indexer` faux, à la mise
    à jour, dont la demande seule se commite avant ses fichiers (T-0200).
    Rend les déplacements, (avant, après) ; idempotent."""
    suivis = set(outils.git(racine, "ls-files", "-z", check=False).split("\0")) - {""} \
        if indexer and outils.est_depot(racine) else set()
    res = []
    for e in memoire.Memoire.charger(racine).entrees(memoire.BACKLOG):
        if memoire.couche_attendue(e.fichier) != "backlog":
            continue
        clos = e.statut in memoire.BACKLOG_CLOS
        if clos == memoire.parmi_les_clos(e.fichier):
            continue
        dossier, nom = e.fichier.rsplit("/", 1)
        cible = f"{dossier}/{memoire.DOSSIER_CLOS}/{nom}" if clos else memoire.hors_des_clos(e.fichier)
        (racine / cible).parent.mkdir(parents=True, exist_ok=True)
        (racine / e.fichier).rename(racine / cible)
        if e.fichier in suivis:
            outils.git(racine, "add", "-A", "--", e.fichier, cible)
        res.append((e.fichier, cible))
    return res



class ClotureRefusee(Exception):
    """`socle close` refuse : sa raison, ou les messages des contrôles."""


# Les contrôles qui jugent une entrée close : ses critères et sa référence,
# les tâches d'un besoin, ce qu'elle attend, et, pour un jalon, la réserve
# triée (ADR-0118), que le contexte juge contre sa base. La commande ne
# copie pas leurs règles : elle les fait juger l'entrée écrite close.
CONTROLES_DE_CLOTURE = ["memoire.backlog", "memoire.formes", "memoire.ordre", "memoire.reserve"]


def cloturer(projet: config.Projet, ident: str, ref: str | None = None, usage: str | None = None) -> int:
    from socle import handoff as passation

    try:
        avant, apres, ajoutee = clore(projet, ident, ref, usage)
    except ClotureRefusee as refus:
        print(trad("refus : {raison}", raison=refus), file=sys.stderr)
        return 1
    print(trad("`{id}` clos « fait », ref : {ref}", id=ident, ref=ajoutee))
    if avant != apres:
        print(f"{avant} → {apres}")
    if usage is not None:
        close = memoire.Memoire.charger(projet.racine).resoudre(ident)
        if close is not None:
            print(passation.ligne_du_cout(close))
    print(trad("Ensuite : le commiter avec le travail qui le fait"))
    return 0


class DemarrageRefuse(Exception):
    """`socle start` refuse : sa raison."""


def _du_backlog(projet: config.Projet, ident: str, commande: str, refus: type[Exception]) -> memoire.Entree:
    """L'entrée ouverte `ident` du backlog, que `socle close` clôt ou que
    `socle start` passe en cours ; `refus` dit pourquoi une autre ne l'est
    pas : inconnue, hors du backlog ou close."""
    e = memoire.Memoire.charger(projet.racine).resoudre(ident)
    if e is None:
        raise refus(trad("{ident} : aucune entrée de ce nom dans la mémoire", ident=ident))
    if e.type not in memoire.BACKLOG or e.archivee or memoire.couche_attendue(e.fichier) != "backlog":
        raise refus(trad("`{id}` n'est pas une entrée du backlog : `socle close` ne clôt que le backlog", id=e.id)
                    if commande == "close" else
                    trad("`{id}` n'est pas une entrée du backlog : `socle start` ne démarre que le backlog", id=e.id))
    if e.statut in memoire.BACKLOG_CLOS:
        raise refus(trad("`{id}` est déjà clos (« {statut} »)", id=e.id, statut=e.statut))
    return e


def _utilisation(e: memoire.Entree, usage: str | None, commande: str, refus: type[Exception],
                 lg: str) -> str | None:
    """La valeur de `utilisation-début` ou `utilisation-fin` que `--usage`
    donne, dans la langue de la mémoire ; `None` sans lui.
    Refusé, par `refus`, pour un lot sans `--usage`, ou un `--usage`
    illisible (ADR-0120)."""
    from socle import handoff as passation

    if usage is None:
        if e.type == "L":
            raise refus(trad("`{id}` est un lot : `socle {commande}` exige l'utilisation de chaque fenêtre, "
                             "`--usage <cinq heures>,<semaine>` (en %), ou `--usage unknown`, pour mesurer son "
                             "coût", id=e.id, commande=commande))
        return None
    try:
        return passation.texte_mesure(passation.lire_mesure(usage), lg)
    except ValueError as erreur:
        raise refus(trad("--usage {valeur} : deux pourcentages, les cinq heures puis la semaine (`26,40`), ou "
                         "`unknown` ; chacun peut porter sa remise à zéro "
                         "(`26@1764370800,40@2026-12-01T08:00:00Z`)", valeur=usage)
                    + passation.note_fraction(erreur)) from None


def _poser(e: memoire.Entree, cle: str, valeur: str, remplacer: dict, ajouter: list, lg: str):
    if cle in e.meta:
        remplacer[cle] = valeur
    else:
        ajouter.append(f"{langue.mot(langue.CHAMPS, cle, lg)} : {valeur}")


def demarrer(projet: config.Projet, ident: str, usage: str | None = None) -> int:
    try:
        valeur = commencer(projet, ident, usage)
    except DemarrageRefuse as refus:
        print(trad("refus : {raison}", raison=refus), file=sys.stderr)
        return 1
    print(trad("`{id}` en cours, utilisation au départ : {valeur}", id=ident, valeur=valeur) if valeur else
          trad("`{id}` en cours", id=ident))
    print(trad("Ensuite : le commiter avec ce qui le commence, l'annonce d'un lot"))
    return 0


def commencer(projet: config.Projet, ident: str, usage: str | None = None) -> str | None:
    """Passe l'entrée ouverte `ident` du backlog en cours (`socle start`) :
    son statut, et, avec `usage`, l'utilisation de chaque fenêtre à son
    départ, son champ `utilisation-début` (ADR-0120). Refuse, par
    `DemarrageRefuse`, une entrée inconnue, hors du backlog, close
    ou déjà en cours, un lot sans `usage`, et un `usage` illisible. Rend la
    valeur écrite, `None` sans `usage`."""
    from socle import migration

    e = _du_backlog(projet, ident, "start", DemarrageRefuse)
    if e.statut == "en-cours":
        raise DemarrageRefuse(trad("`{id}` est déjà en cours", id=e.id))
    lg = langue.du_projet(projet)
    valeur = _utilisation(e, usage, "start", DemarrageRefuse, lg)
    remplacer, ajouter = {"statut": langue.mot(langue.STATUTS[e.type], "en-cours", lg)}, []
    if valeur is not None:
        _poser(e, "utilisation-debut", valeur, remplacer, ajouter, lg)
    source = projet.racine / e.fichier
    texte = source.read_text(encoding="utf-8")
    nouveau = migration._remeta(texte, remplacer=remplacer, ajouter=ajouter)
    if nouveau == texte:
        raise DemarrageRefuse(trad("`{id}` n'a pas de ligne de métadonnées lisible", id=e.id))
    source.write_text(nouveau, encoding="utf-8")
    return valeur


def clore(projet: config.Projet, ident: str, ref: str | None = None, usage: str | None = None
          ) -> tuple[str, str, str]:
    """Clôt « fait » l'entrée ouverte `ident` du backlog en un geste
    (ADR-0117) : son statut, la référence ajoutée à son champ `ref` (`ce
    commit` par défaut, dans la langue du projet) et son rangement parmi
    les closes, indexé si le fichier est suivi ; avec `usage`, l'utilisation
    de chaque fenêtre à sa fin, son champ `utilisation-fin`, qu'un lot exige
    (ADR-0120). Ne coche rien. Refuse, par `ClotureRefusee`, une entrée
    inconnue, hors du backlog ou close, un lot sans `usage`, et
    celle que les contrôles du backlog refuseraient close : son fichier
    revient alors comme avant. Rend (fichier d'avant, fichier d'après,
    référence ajoutée)."""
    from socle import context as contexte, migration

    racine = projet.racine
    e = _du_backlog(projet, ident, "close", ClotureRefusee)
    lg = langue.du_projet(projet)
    fin = _utilisation(e, usage, "close", ClotureRefusee, lg)
    ref = memoire.nettoyer(ref or "") or langue.mot(langue.VALEURS, "ce-commit", lg)
    remplacer = {"statut": langue.mot(langue.STATUTS[e.type], "fait", lg)}
    ajouter = []
    deja = [memoire.nettoyer(m) for m in re.split(r"[,;]", e.meta.get("ref", ""))]
    if "ref" in e.meta:
        remplacer["ref"] = e.meta["ref"].strip() + ("" if ref in deja else f", {ref}")
    else:
        ajouter.append(f"{langue.mot(langue.CHAMPS, 'ref', lg)} : {ref}")
    if fin is not None:
        _poser(e, "utilisation-fin", fin, remplacer, ajouter, lg)
    source = racine / e.fichier
    texte = source.read_text(encoding="utf-8")
    nouveau = migration._remeta(texte, remplacer=remplacer, ajouter=ajouter)
    if nouveau == texte:
        raise ClotureRefusee(trad("`{id}` n'a pas de ligne de métadonnées lisible", id=e.id))
    dossier, nom = e.fichier.rsplit("/", 1)
    relatif = e.fichier if memoire.parmi_les_clos(e.fichier) else f"{dossier}/{memoire.DOSSIER_CLOS}/{nom}"
    cible = racine / relatif
    # Un fichier déjà à la place de l'entrée close (une copie, une fusion) :
    # ni écrasé, ni perdu au refus.
    if cible != source and cible.exists():
        raise ClotureRefusee(trad("`{id}` ne se clôt pas : `{chemin}` existe déjà, à la place où elle se range",
                                  id=e.id, chemin=relatif))
    cree = not cible.parent.is_dir()
    cible.parent.mkdir(parents=True, exist_ok=True)
    cible.write_text(nouveau, encoding="utf-8")
    if cible != source:
        source.unlink()

    def remettre():
        if cible != source:
            cible.unlink()
            if cree:
                cible.parent.rmdir()
        source.write_text(texte, encoding="utf-8")

    try:
        ctx = contexte.Contexte(projet, etage="git", base=outils.base_de_travail(racine))
        fautes = [c.message for c in contexte.executer(ctx, CONTROLES_DE_CLOTURE).erreurs() if c.chemin == relatif]
    except BaseException:
        remettre()
        raise
    if fautes:
        remettre()
        raise ClotureRefusee(trad("`{id}` ne se clôt pas, rien n'est changé ; les contrôles du backlog le "
                                  "refuseraient clos :", id=e.id) + "".join(f"\n  - {f}" for f in fautes))
    if outils.est_depot(racine) and outils.git_reussit(racine, "ls-files", "--error-unmatch", "--", e.fichier):
        outils.git(racine, "add", "-A", "--", e.fichier, relatif)
    return e.fichier, relatif, ref


def commit_qui_clot(racine: Path, e: memoire.Entree) -> str | None:
    """Le commit que désigne la valeur `ce commit` du champ `ref` de
    l'entrée (ADR-0117) : le plus ancien de l'historique de son fichier,
    rangement compris, qui l'a écrite sur une ligne de métadonnées, par son
    SHA court et son titre. `None` sans cette valeur, ou tant qu'aucun
    commit ne l'a écrite."""
    mot = memoire.ref_ce_commit(e)
    if not mot:
        return None
    chemin = racine / e.fichier
    if not outils.est_depot(chemin.parent):
        return None
    # Une expression de git, non de Python ; `--follow` ne va pas avec
    # `--reverse` : le plus ancien est le dernier.
    motif = "^>.*" + re.sub(r"([.\[\]\\*^$])", r"\\\1", mot)
    sortie = outils.git(chemin.parent, "log", "--follow", "--format=%h %s", "-G", motif, "--", chemin.name,
                        check=False)
    return sortie.splitlines()[-1] if sortie.strip() else None
