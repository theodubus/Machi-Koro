"""Les termes privés d'un dépôt privé dont une part du code peut devenir
publique : un nom de client, un nom de code.

La liste, `.socle/private-terms.txt`, est commitée : elle n'a sa place que dans
un dépôt privé. Tant qu'elle existe, aucun de ses termes n'entre dans un
fichier qui peut partir. La mémoire, les instructions de l'agent et `.socle/`,
hors les adaptateurs, n'en sont jamais, et les termes s'y écrivent librement
(`peut_partir`). L'agent ajoute
un terme librement, seul l'humain en retire.

Le socle a eu deux modes de mémoire privée, un second dépôt et une mémoire
chiffrée ; il ne les sait plus lire (ADR-0178). Un projet qui les nomme encore
l'apprend par `prive.mode-retire`.
"""

from __future__ import annotations

import re
from pathlib import Path

from socle import config, utils as outils
from socle.messages import trad
from socle.context import controle

# L'en-tête du fichier de la liste.
ENTETE_TERMES = "# socle: termes privés"
# Ce qu'un dépôt privé garde pour lui, quoi qu'il publie de son code.
JAMAIS_PUBLICS = (config.FORMAT_ACTUEL.memoire + "/", config.DOSSIER + "/", ".claude/", "AGENTS.md", "CLAUDE.md")
# Les adaptateurs, eux, suivent le code : sans eux, il ne se teste nulle part
# (ADR-0179).
ADAPTATEURS = (config.FORMAT_ACTUEL.adaptateur, config.FORMAT_ACTUEL.adaptateurs + "/")
# La zone et le verrou des modes retirés : un projet qui les a encore les a
# gardés d'une version d'avant.
ZONE_RETIREE = config.FORMAT_ACTUEL.memoire + "/private"
VERROU_RETIRE = config.DOSSIER + "/private.lock"


def peut_partir(chemin: str) -> bool:
    """Ce fichier peut-il devenir public, d'un dépôt privé qui ne dit pas ce
    qu'il publie ?"""
    return chemin.startswith(ADAPTATEURS) or not chemin.startswith(JAMAIS_PUBLICS)


def _lire(texte: str | None) -> list[str]:
    return [l.strip() for l in (texte or "").splitlines() if l.strip() and not l.lstrip().startswith("#")]


def termes(racine: Path, rev: str | None = None) -> list[str]:
    """La liste des termes privés : un par ligne, `#` pour un commentaire,
    `re:` devant une expression régulière ; vide sans fichier."""
    return _lire(outils.lire_a(racine, rev, config.FORMAT_ACTUEL.termes))


def ajouter_terme(racine: Path, terme: str) -> bool:
    """Ajoute un terme à la liste (libre : cela durcit le contrôle). Faux
    s'il y était déjà."""
    p = racine / config.FORMAT_ACTUEL.termes
    texte = outils.lire_a(racine, None, config.FORMAT_ACTUEL.termes)
    if terme.strip() in _lire(texte):
        return False
    texte = texte or f"{ENTETE_TERMES} — un par ligne, `re:` pour une expression régulière.\n"
    outils.ecrire(p, texte.rstrip("\n") + "\n" + terme.strip() + "\n")
    return True


def fuites(texte: str, liste: list[str]) -> list[str]:
    """Les termes privés qu'un texte contient. Le terme trouvé n'est jamais
    réécrit : la réponse ne donne que son rang dans la liste."""
    res = []
    norme = outils.sans_accents(texte)
    for i, terme in enumerate(liste, 1):
        if terme.startswith("re:"):
            try:
                trouve = re.search(terme[3:], texte, re.I)
            except re.error:
                res.append(trad("terme privé n°{i} : expression régulière invalide", i=i))
                continue
        else:
            trouve = _terme_present(terme, norme)
        if trouve:
            res.append(trad("terme privé n°{i} de la liste", i=i))
    return res


def _terme_present(terme: str, texte: str) -> bool:
    """Le terme, sous ses variantes d'écriture : casse et
    accents ignorés, ses mots séparés par n'importe quels séparateurs ou par
    rien (`acme corp`, `acme_corp`, `AcmeCorp`, coupé en fin de ligne d'un
    commentaire). Il commence et finit sur une frontière de mot : un
    séparateur, un passage minuscule-majuscule, ou lettre-chiffre."""
    mots = re.findall(r"[^\W_]+", outils.sans_accents(terme))
    if not mots:
        return False
    for m in re.finditer(r"[\W_]*".join(re.escape(x) for x in mots), texte, re.I):
        if _frontiere(texte, m.start() - 1, m.start()) and _frontiere(texte, m.end() - 1, m.end()):
            return True
    return False


def _frontiere(texte: str, i: int, j: int) -> bool:
    """Une frontière de mot entre les caractères `i` et `j` du texte."""
    if i < 0 or j >= len(texte) or not texte[i].isalnum() or not texte[j].isalnum():
        return True
    a, b = texte[i], texte[j]
    return a.isdigit() != b.isdigit() or (a.islower() and b.isupper())


# --------------------------------------------------------------------------
# Contrôles
# --------------------------------------------------------------------------


@controle("prive.fuites")
def controle_fuites(ctx, r):
    """Aucun terme de la liste privée dans un fichier modifié qui peut
    devenir public, ni dans le nom d'un fichier nouveau. Le terme trouvé n'est
    jamais écrit. Un projet qui déclare une copie publique dit ce qui part :
    le reste se lit librement."""
    from socle import public_copy as copie

    liste = termes(ctx.racine, ctx.tete)
    if not liste:
        return
    moteur = ctx.projet.dossier_moteur.rstrip("/") + "/"
    presents, anciens = set(ctx.fichiers), set(ctx.fichiers_base)
    for c in ctx.changes:
        if c not in presents or not copie.peut_devenir_public(ctx.projet, c) or c.startswith(moteur):
            continue
        if c not in anciens:
            # Le nom d'un fichier nouveau part avec son contenu.
            for f in fuites(c, liste):
                r.erreur("prive.fuites", trad("fuite dans le nom du fichier : {fuite}", fuite=f), c)
        texte = ctx.lire(c)
        if texte is None or "\0" in texte[:4096]:
            continue
        for f in fuites(texte, liste):
            r.erreur("prive.fuites", trad("fuite dans un fichier qui peut devenir public : {fuite}", fuite=f), c)


@controle("prive.termes", base=True)
def controle_termes(ctx, r):
    """Ajouter un terme à la liste privée est libre ; en retirer un exige une
    demande validée qui cite la liste et son empreinte nouvelle."""
    chemin = config.FORMAT_ACTUEL.termes
    texte = outils.lire_a(ctx.racine, ctx.tete, chemin) or ""
    apres = _lire(texte)
    retires = [x for x in termes(ctx.racine, ctx.base) if x not in apres]
    if not retires:
        return
    from socle.checks_ratchet import _valide_par

    cite = "sha256:" + outils.sha256(texte)[:16]
    d = _valide_par(ctx, chemin, cite)
    if d:
        r.avertir("prive.termes", trad("{n} terme(s) retiré(s), validé par {id}", n=len(retires), id=d.id), chemin)
    else:
        r.erreur("prive.termes", trad("{n} terme(s) retiré(s) de la liste privée sans validation humaine : une "
                                      "demande validée doit citer `{chemin}` et `{cite}`",
                                      n=len(retires), chemin=chemin, cite=cite), chemin)


def retires_sans_accord(racine: Path, rev: str = "HEAD") -> int:
    """Combien de termes la branche par défaut a portés, que la liste de cette
    révision n'a plus, sans qu'une demande validée depuis cite une version de
    la liste qui ne les a pas. Une demande d'avant leur arrivée n'en dit rien,
    même si la liste a retrouvé le texte qu'elle citait. `prive.termes`
    compare à la base de la plage : fusionné malgré lui, ou sans base, un
    retrait n'y paraît plus."""
    from socle import requests as demandes

    chemin, defaut = config.FORMAT_ACTUEL.termes, outils.branche_par_defaut(racine)
    depart = outils.git(racine, "merge-base", rev, defaut, check=False).strip() if defaut else ""
    commits = outils.git(racine, "log", "--first-parent", "--format=%H", depart or defaut or rev, "--", chemin).split()
    versions = [(c, texte, _lire(texte)) for c in [rev, *commits] for texte in [outils.lire_a(racine, c, chemin) or ""]]
    manquent = {t for _, _, liste in versions for t in liste} - set(versions[0][2])
    accords = [d for d in demandes.validations(racine, rev) if chemin in d.texte] if manquent else []
    res = 0
    for terme in manquent:
        # La plus récente qui le portait : `git log` les donne de la dernière à la première.
        porteuse = next(c for c, _, liste in versions if terme in liste)
        deja = {demandes.identite(d) for d in demandes.validations(racine, porteuse)}
        sans = ["sha256:" + outils.sha256(texte)[:16] for _, texte, liste in versions if terme not in liste]
        res += not any(demandes.identite(d) not in deja and any(x in d.texte for x in sans) for d in accords)
    return res


def modes_retires(projet: config.Projet) -> str | None:
    """Ce qu'un projet garde d'une mémoire privée que le socle ne lit plus : la
    section de sa politique, son verrou, ou sa zone ; `None` sans rien. Un
    dossier `memory/private/` compte aussi quand git l'ignore : c'est là que
    vivait le clone du second dépôt."""
    if projet.pol("private"):
        return projet.chemins.politique
    for chemin in (VERROU_RETIRE, ZONE_RETIREE):
        if (projet.racine / chemin).exists():
            return chemin
    return None


def dire_les_modes_retires(chemin: str) -> str:
    """Ce qu'un projet doit faire d'une mémoire privée retirée."""
    return trad("`{chemin}` : la mémoire privée, en second dépôt ou chiffrée, a été retirée du socle, qui ne la lit "
                "plus ; rien n'est effacé. Le dire à l'humain, et choisir avec lui : la garder, en restant à la "
                "version 0.3.2 du socle ; ou s'en passer, en déplaçant `{zone}/` hors du dépôt, puis en retirant "
                "`{verrou}` et la section `[private]` de la politique, sous une demande validée",
                chemin=chemin, zone=ZONE_RETIREE, verrou=VERROU_RETIRE)


@controle("prive.mode-retire")
def controle_mode_retire(ctx, r):
    """Un projet qui garde une mémoire privée d'une version d'avant apprend que
    le socle ne la lit plus, et quoi en faire."""
    chemin = modes_retires(ctx.projet)
    if chemin:
        r.erreur("prive.mode-retire", dire_les_modes_retires(chemin), chemin)
