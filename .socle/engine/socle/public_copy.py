"""La copie publique du code d'un projet privé, où tourne la moitié longue de
sa CI (ADR-0181).

La CI d'un dépôt public est gratuite et sans plafond, celle d'un dépôt privé
non. Un projet qui déclare `[public_copy]` dans sa politique garde donc son
dépôt, sa mémoire et son historique, et sa CI privée ne joue que les
contrôles, puis pousse le code seul, en un commit sans parent, dans un dépôt
public. Les étapes de l'adaptateur et l'auto-test y tournent ; leur verdict
se lit par git, sans jeton.

Une copie se nomme par l'empreinte de l'arbre qui part, que l'agent recalcule
dans son clone : `ci/<arbre>` tant que les tests tournent, puis
`green/<arbre>` ou `red/<arbre>`. Ce qui sort est une liste, que l'humain
seul écrit ; ce qui ne sort jamais est ici.
"""

from __future__ import annotations

import codecs
import json
import os
import re
import subprocess
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from socle import config, context as contexte, fingerprint as empreinte, private as prive, utils as outils
from socle.context import controle
from socle.messages import trad
from socle.report import AVERTISSEMENT, Rapport

SECTION = "public_copy"
# Le secret du dépôt privé : la moitié privée d'une clé de déploiement du
# dépôt public, qui n'ouvre que lui.
CLE = "SOCLE_PUBLIC_COPY_KEY"
# Le seul workflow de la copie, que le moteur écrit.
WORKFLOW = ".github/workflows/socle-copy.yml"
WORKFLOWS = ".github/workflows/"
# Les instructions de l'agent, où qu'elles soient : un sous-dossier peut avoir
# les siennes.
INSTRUCTIONS_DE_L_AGENT = re.compile(r"(?:^|/)(?:\.claude/|(?:AGENTS|CLAUDE)(?:\.local)?\.md$)")
# Les branches de la copie : à éprouver, éprouvée, et le moteur dont
# l'auto-test y a passé.
A_EPROUVER, VERTE, ROUGE, MOTEUR_EPROUVE = "ci/", "green/", "red/", "selftest/"
PRINCIPALE = "main"
# Au-delà, une branche de la copie se retire : son verdict ne sert plus, et
# l'auto-test se rejoue sur une image de CI qui a pu changer.
JOURS_GARDES = 14
LIGNES_DU_JOURNAL = 400
DEPOT_GITHUB = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+")
# L'auteur de chaque copie : ni l'humain, ni l'agent, ni un compte de GitHub.
AUTEUR = {f"GIT_{r}_{k}": v for r in ("AUTHOR", "COMMITTER")
          for k, v in (("NAME", "socle"), ("EMAIL", "socle@copy.invalid"))}
# Une clé ou un jeton reconnaissable à sa forme. Un mot ne compte ici que
# des lettres sans accent : celui que précède l'octet d'un binaire se voit.
SECRET = re.compile(
    r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"
    r"|\bgh[pousr]_[A-Za-z0-9]{36}|\bgithub_pat_[A-Za-z0-9_]{50}|\bglpat-[A-Za-z0-9_-]{20}"
    r"|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bAIza[A-Za-z0-9_-]{35}|\bxox[abprs]-[A-Za-z0-9-]{20}"
    r"|\bsk-(?:ant|proj)-[A-Za-z0-9_-]{20}", re.A)
# Le codage qu'un texte annonce par sa marque ; celle de l'UTF-32 commence
# comme celle de l'UTF-16.
MARQUES = ((codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"), (codecs.BOM_UTF16_LE, "utf-16"),
           (codecs.BOM_UTF16_BE, "utf-16"))
# Le mode d'un lien symbolique, dans un arbre de git.
LIEN = "120000"
# Un chemin de chaque sorte qui ne part jamais : un motif qui en couvre un
# est refusé, même dans un projet qui ne l'a pas encore.
TEMOINS = (config.FORMAT_ACTUEL.canonique, config.FORMAT_ACTUEL.politique, ".claude/settings.json", "AGENTS.md",
           "CLAUDE.md", WORKFLOWS + "socle.yml")
# Les contrôles dont l'échec retient la copie : ils jugent ce qui décide de
# ce qui devient public, et l'envoi les rejoue lui-même. Un autre contrôle
# rouge ne la retient pas.
RETIENNENT = ("copie.perimetre", "copie.fuites", "prive.mode-retire", "moteur.empreinte")
# Ce qu'une lecture de la copie attend de GitHub, en secondes ; au démarrage
# d'une session, qui la fait à chaque fois, moins longtemps.
DELAI, DELAI_DU_DEMARRAGE = 20, 5
# GitHub arrête un travail au bout de six heures : une branche à éprouver plus
# vieille n'a plus rien qui tourne.
DUREE_D_UNE_EPREUVE = 6 * 3600
# La page où l'humain voit ses minutes et ses paiements.
FACTURATION = "https://github.com/settings/billing"


class CopieImpossible(RuntimeError):
    """La copie n'a pas pu partir, ou son verdict ne se lit pas."""


# --------------------------------------------------------------------------
# Ce qui part
# --------------------------------------------------------------------------


def declaree(projet: config.Projet) -> bool:
    """La politique déclare-t-elle une copie publique ?"""
    return SECTION in projet.politique


def depot(projet: config.Projet) -> str:
    """Le dépôt public, `<propriétaire>/<nom>` ; vide s'il n'est pas dit."""
    valeur = projet.pol(SECTION, "repo")
    return valeur if isinstance(valeur, str) else ""


def motifs(projet: config.Projet) -> list[str]:
    """Les motifs des fichiers du projet qui partent."""
    valeur = projet.pol(SECTION, "paths")
    return [m for m in valeur if isinstance(m, str)] if isinstance(valeur, list) else []


def accompagne(projet: config.Projet, chemin: str) -> bool:
    """Un fichier du socle sans lequel la copie ne lancerait pas ses étapes :
    le moteur que couvre l'empreinte, son lanceur, son verrou et les
    adaptateurs. Un autre fichier rangé avec eux n'en est pas."""
    ch = projet.chemins
    return (chemin in (ch.lock, ch.adaptateur) or empreinte.couvre(chemin, projet.dossier_moteur)
            or re.fullmatch(re.escape(ch.adaptateurs) + r"/[^/]+\.toml", chemin) is not None)


def part(projet: config.Projet, chemin: str) -> bool:
    """Ce fichier du projet part-il dans la copie ?"""
    if accompagne(projet, chemin):
        return True
    return (prive.peut_partir(chemin) and not INSTRUCTIONS_DE_L_AGENT.search(chemin) and not chemin.startswith(WORKFLOWS)
            and outils.correspond(chemin, motifs(projet)))


def peut_devenir_public(projet: config.Projet, chemin: str) -> bool:
    """Ce fichier peut-il devenir public ? Avec une copie déclarée, ce qui
    part, et rien d'autre ; sans elle, tout ce qu'un dépôt privé ne garde pas
    toujours pour lui (ADR-0178)."""
    return part(projet, chemin) if declaree(projet) else prive.peut_partir(chemin)


def _entrees(projet: config.Projet, rev: str) -> list[tuple[str, str, str]]:
    """(mode, objet, chemin) de chaque fichier qui part à cette révision, un
    nom gardé à l'octet près, même hors de l'UTF-8. Un sous-module n'est
    qu'une adresse : il ne part pas."""
    res = []
    arbre_ = _git_octets(projet.racine, "ls-tree", "-r", "-z", rev).decode("utf-8", errors="surrogateescape")
    for ligne in arbre_.split("\0"):
        if ligne:
            entete, chemin = ligne.split("\t", 1)
            mode, sorte, objet = entete.split()
            if sorte == "blob" and part(projet, chemin):
                res.append((mode, objet, chemin))
    return res


def partent(projet: config.Projet, rev: str = "HEAD") -> list[str]:
    """Les fichiers du projet qui partent à cette révision, leurs noms tels
    qu'ils se disent."""
    return [_a_dire(chemin) for _, _, chemin in _entrees(projet, rev)]


def _a_dire(chemin: str) -> str:
    """Un nom de fichier qu'une sortie sait écrire : ce qui n'y est pas en
    UTF-8 remplacé."""
    return chemin.encode("utf-8", "surrogateescape").decode("utf-8", errors="replace")


def fuites(projet: config.Projet, rev: str = "HEAD") -> list[tuple[str, str]]:
    """(fichier, fuite) de tout ce qui part à cette révision, et pas seulement
    de ce qui a changé : un terme privé, dans le contenu ou le nom, ou un
    secret reconnaissable. Ce qui ne se lit pas est une fuite : rien ne part
    sans avoir été relu. Du moteur, public lui-même, seul ce que son empreinte
    vérifie est dispensé ; elle ne voit pas un lien vers un dossier."""
    entrees = [(mode, objet, chemin) for mode, objet, chemin in _entrees(projet, rev)
               if mode == LIEN or not empreinte.couvre(chemin, projet.dossier_moteur)]
    liste, res = prive.termes(projet.racine, rev), []
    for (_, _, chemin), contenu in zip(entrees, _contenus(projet.racine, [objet for _, objet, _ in entrees])):
        nom = _a_dire(chemin)
        if nom != chemin:
            res.append((nom, trad("un nom qui n'est pas en UTF-8, et ne se relit pas")))
        res += [(nom, trad("dans son nom : {fuite}", fuite=f)) for f in prive.fuites(nom, liste)]
        if contenu is None:
            res.append((nom, trad("un contenu que git ne rend pas, et qui ne se relit pas")))
            continue
        texte = _texte(contenu)
        if SECRET.search(texte):
            res.append((nom, trad("ce qui a la forme d'une clé ou d'un jeton")))
        if "\0" not in texte[:4096]:
            res += [(nom, f) for f in prive.fuites(texte, liste)]
    return res


def _contenus(racine: Path, objets: list[str]) -> list[bytes | None]:
    """Le contenu de chaque objet, dans leur ordre ; `None` pour celui que git
    ne rend pas. Par l'objet et non par le nom, qui peut ne pas se dire."""
    sortie = _git_octets(racine, "cat-file", "--batch", entree="".join(f"{o}\n" for o in objets).encode())
    res: list[bytes | None] = []
    i = 0
    for _ in objets:
        fin = sortie.index(b"\n", i)
        entete, i = sortie[i:fin].split(), fin + 1
        if len(entete) != 3 or entete[1] != b"blob":
            res.append(None)
            continue
        fin = i + int(entete[2])
        res.append(sortie[i:fin])
        i = fin + 1
    return res


def _texte(contenu: bytes) -> str:
    """Le contenu d'un fichier, lu dans le codage que dit sa marque, en UTF-8
    sinon, en latin-1 s'il n'en est pas."""
    codage = next((c for marque, c in MARQUES if contenu.startswith(marque)), None)
    try:
        return contenu.decode(codage, errors="replace") if codage else contenu.decode("utf-8")
    except UnicodeDecodeError:
        return contenu.decode("latin-1")


# --------------------------------------------------------------------------
# L'arbre et son commit
# --------------------------------------------------------------------------


def workflow(projet: config.Projet, rev: str) -> str:
    """Le workflow de la copie : les étapes de CI des adaptateurs de cette
    révision, sur la machine qu'ils nomment, puis les siennes, dans la langue
    de la mémoire."""
    from socle import installer as installeur, language as langue, messages
    from socle.templates import gabarit

    lg, ch = langue.du_projet(projet), projet.chemins
    adaptateurs = (ch.adaptateur, *config.fichiers_adaptateurs(projet.racine, ch.adaptateurs, rev))
    textes = [t for c in adaptateurs if (t := outils.lire_a(projet.racine, rev, c)) is not None]
    with messages.dans(lg):
        return installeur.workflow_adapte(gabarit("socle-copy.yml", lg), textes)


def _git(racine: Path, *args: str, entree: bytes | None = None, env: dict[str, str] | None = None,
         delai: float | None = None) -> str:
    """Le texte que rend une commande de git (`_git_octets`)."""
    return _git_octets(racine, *args, entree=entree, env=env, delai=delai).decode("utf-8", errors="replace")


def _git_octets(racine: Path, *args: str, entree: bytes | None = None, env: dict[str, str] | None = None,
                delai: float | None = None) -> bytes:
    """Une commande de git, avec son environnement ; `CopieImpossible` si
    elle échoue. Aucune invite d'identifiants."""
    try:
        r = subprocess.run(["git", *args], cwd=racine, input=entree or b"", capture_output=True, timeout=delai,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    except subprocess.TimeoutExpired:
        raise CopieImpossible(trad("git ne répond pas après {n} s", n=delai)) from None
    if r.returncode != 0:
        erreur = r.stderr.decode("utf-8", errors="replace").strip()
        raise CopieImpossible(erreur[-600:] or trad("git {args} a échoué", args=args[0]))
    return r.stdout


def _ecrire_arbre(racine: Path, entrees: list[tuple[str, str, str]]) -> str:
    """L'arbre de ces fichiers, écrit par un index à part : celui du projet
    ne bouge pas."""
    with tempfile.TemporaryDirectory() as dossier:
        env = {"GIT_INDEX_FILE": str(Path(dossier) / "index")}
        lignes = "".join(f"{mode} {objet}\t{chemin}\0" for mode, objet, chemin in entrees)
        _git(racine, "update-index", "-z", "--add", "--index-info", entree=lignes.encode("utf-8", "surrogateescape"),
             env=env)
        return _git(racine, "write-tree", env=env).strip()


def _objet(racine: Path, texte: str) -> str:
    return _git(racine, "hash-object", "-w", "--stdin", entree=texte.encode("utf-8")).strip()


def arbre(projet: config.Projet, rev: str = "HEAD") -> str:
    """L'arbre exact qui part à cette révision, par la politique qu'elle
    porte, écrit dans le dépôt, et son empreinte : la même en CI et dans le
    clone de l'agent, tant que le moteur, qui écrit le workflow, est le même."""
    projet = config.Projet.charger(projet.racine, rev)
    propre = ("100644", _objet(projet.racine, workflow(projet, rev)), WORKFLOW)
    return _ecrire_arbre(projet.racine, [*_entrees(projet, rev), propre])


def _commit(racine: Path, arbre_: str, message: str) -> str:
    """Un commit sans parent, d'auteur fixe : rien du projet n'y paraît."""
    return _git(racine, "commit-tree", arbre_, "-m", message, env=AUTEUR).strip()


# --------------------------------------------------------------------------
# Les contrôles
# --------------------------------------------------------------------------


def fautes(projet: config.Projet, fichiers: list[str]) -> list[str]:
    """Ce qui rend la section `[public_copy]` inapplicable : son dépôt, sa
    liste, un motif qui couvre ce qui ne part jamais, ou un test du projet qui
    ne part pas, et qu'aucune CI ne lancerait plus."""
    from socle import links as liens

    res, cible = [], depot(projet)
    if not DEPOT_GITHUB.fullmatch(cible):
        res.append(trad("`repo` doit nommer le dépôt public, `<propriétaire>/<nom>`"))
    elif (liens.url_depot(projet) or "").lower().endswith("/" + cible.lower().removesuffix(".git")):
        res.append(trad("`repo` nomme le dépôt du projet lui-même : la copie y remplacerait la branche principale"))
    section = projet.pol(SECTION, defaut={})
    brute = section.get("paths") if isinstance(section, dict) else None
    if not isinstance(brute, list) or not brute or len(motifs(projet)) != len(brute):
        return res + [trad("`paths` doit lister les fichiers qui partent, par des motifs : `[\"src/**\", \"tests/**\"]`")]
    gardes = [*TEMOINS, *(f for f in fichiers if f.startswith((*prive.JAMAIS_PUBLICS, WORKFLOWS))
                          and not accompagne(projet, f))]
    for motif in motifs(projet):
        touche = next((g for g in gardes if outils.correspond(g, [motif])), None)
        if touche:
            res.append(trad("le motif « {motif} » couvre `{chemin}`, qui ne part jamais : nommer les dossiers de code",
                            motif=motif, chemin=touche))
    oublies = [t for t in projet.fichiers_de_tests(projet.hors_tiers(fichiers)) if not part(projet, t)]
    if oublies:
        res.append(trad("{n} fichier(s) de tests ne partent pas, et aucune CI ne les lancerait : {liste}. Les ajouter à "
                        "`paths` ; celui d'un outil tiers se déclare dans `[thirdparty]` des garde-fous", n=len(oublies),
                        liste=_liste(oublies)))
    return res


def _liste(chemins: list[str]) -> str:
    return ", ".join(chemins[:5]) + (" …" if len(chemins) > 5 else "")


@controle("copie.perimetre")
def controle_perimetre(ctx, r):
    """Un projet à copie publique déclare un dépôt et des motifs que la copie
    peut suivre, et sa CI est celle qui la pousse."""
    from socle import installer as installeur

    politique = ctx.projet.chemins.politique
    ci = ctx.lire(installeur.CI_DU_SOCLE) or ""
    if not declaree(ctx.projet):
        if "ci --copy" in ci:
            r.erreur("copie.perimetre", trad("la CI pousse une copie publique que la politique ne déclare plus : "
                                             "relancer l'installeur"), installeur.CI_DU_SOCLE)
        return
    for faute in fautes(ctx.projet, ctx.fichiers):
        r.erreur("copie.perimetre", trad("`[public_copy]` : {faute}", faute=faute), politique)
    if "ci --copy" not in ci:
        r.erreur("copie.perimetre", trad("la politique déclare une copie publique, et la CI posée ne la pousse pas : "
                                         "relancer l'installeur"), installeur.CI_DU_SOCLE)


@controle("copie.fuites", etages=("ci",))
def controle_fuites_de_la_copie(ctx, r):
    """Rien de ce qui part dans la copie publique, changé ou non, ne porte un
    terme privé ni un secret reconnaissable."""
    if not declaree(ctx.projet) or not outils.a_des_commits(ctx.racine):
        return
    for chemin, fuite in fuites(ctx.projet, ctx.tete or "HEAD"):
        r.erreur("copie.fuites", trad("ce fichier part dans la copie publique, et porte {fuite}. L'en retirer, ou "
                                      "l'écrire autrement ; un exemple de clé se compose à l'exécution",
                                      fuite=fuite), chemin)


# --------------------------------------------------------------------------
# L'envoi, depuis la CI du dépôt privé
# --------------------------------------------------------------------------


def adresse(depot_: str) -> str:
    """L'adresse de la copie pour qui y pousse, avec sa clé."""
    return f"git@github.com:{depot_}.git"


def adresse_publique(depot_: str) -> str:
    """L'adresse de la copie pour qui la lit, sans clé."""
    return f"https://github.com/{depot_}.git"


def references(racine: Path, url: str, *noms: str, env: dict[str, str] | None = None,
               delai: float = DELAI) -> dict[str, str]:
    """Les branches d'un dépôt distant, celles de `noms` ou toutes : leur
    nom, et le commit où elles en sont."""
    lues = _git(racine, "ls-remote", "--heads", url, *(f"refs/heads/{n}" for n in noms), env=env, delai=delai)
    return {ref.removeprefix("refs/heads/"): sha for sha, _, ref in (l.partition("\t") for l in lues.splitlines())}


def accord_manquant(projet: config.Projet, rev: str | None = "HEAD") -> str | None:
    """Ce qui manque à la politique de cette révision (l'arbre de travail sans
    `rev`) pour que la copie parte : une demande validée qui la cite telle
    qu'elle est ; `None` si elle est là. `protege.fichiers` ne le dit pas
    toujours : il compare à une base, et se tait à l'installation, sans
    ancêtre commun, sous l'adoption, ou une fois le changement fusionné."""
    from socle import requests as demandes

    chemin = projet.chemins.politique
    cite = empreinte.courte("sha256:" + outils.sha256(outils.lire_a(projet.racine, rev, chemin) or ""))
    if any(chemin in d.texte and cite in d.texte for d in demandes.validations(projet.racine, rev)):
        return None
    return trad("aucune demande validée n'approuve la politique telle qu'elle est ; celle à poser porte la ligne « - "
                "`{chemin}` {empreinte} »", chemin=chemin, empreinte=cite)


def ce_qui_retient(projet: config.Projet, rapport) -> list[str]:
    """Les contrôles en échec qui retiennent la copie. Ceux de `RETIENNENT`
    se rejouent ici sur le dernier commit, sans l'adoption, quoi que le
    rapport de la CI en ait dit ; s'y ajoutent ceux qu'elle a joués contre sa
    base, un terme privé retiré et la politique changée sans validation. Sous
    un périmètre fautif, les fuites ne se disent pas : ce qui part n'est pas
    ce qu'on croit."""
    contexte.charger_controles()
    seuls, ctx = Rapport(), contexte.Contexte(projet, tete="HEAD")
    for ident in RETIENNENT:
        if ident != "copie.fuites" or not seuls.erreurs("copie.perimetre"):
            contexte._lancer(contexte.REGISTRE[ident], ctx, seuls)
    retenue = [c.controle for c in rapport.erreurs() if c.controle in ("config", "prive.termes")
               or (c.controle == "protege.fichiers" and c.chemin == projet.chemins.politique)]
    return list(dict.fromkeys(retenue + seuls.controles_en_echec()))


def preuves_manquantes(projet: config.Projet) -> list[str]:
    """Ce qui manque au dernier commit pour que la copie parte, que ses
    contrôles passent ou non : un fichier publié ne se reprend pas (ADR-0183).
    L'accord de l'humain sur la politique et sur chaque terme privé retiré ;
    un moteur que l'installeur a copié : relancé depuis le projet, il prend
    l'empreinte de ce qu'il y trouve, altéré ou non, et le verrou ne dit plus
    ce moteur copié (ADR-0077)."""
    accord, retires, verrou = accord_manquant(projet), prive.retires_sans_accord(projet.racine), projet.lock
    res = [accord] if accord else []
    if retires:
        chemin = config.FORMAT_ACTUEL.termes
        cite = empreinte.courte("sha256:" + outils.sha256(outils.lire_a(projet.racine, "HEAD", chemin) or ""))
        res.append(trad("{n} terme(s) retiré(s) de la liste privée sans qu'une demande validée l'approuve ; celle à "
                        "poser porte la ligne « - `{chemin}` {empreinte} »", n=retires, chemin=chemin, empreinte=cite))
    if projet.mode != config.MODE_AMONT and verrou.get("copied") != verrou.get("fingerprint"):
        res.append(trad("le moteur du projet a changé depuis sa copie, et l'installeur, relancé depuis le projet, en a "
                        "pris l'empreinte telle quelle (`{verrou}`) : le reposer depuis un clone neuf du dépôt du socle, "
                        "comme une mise à jour", verrou=projet.chemins.lock))
    return res


@contextmanager
def _acces(cle: str):
    """L'environnement qui pousse avec cette clé, écrite le temps d'un push."""
    with tempfile.TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "cle"
        fichier.touch(0o600)
        fichier.write_text(cle.replace("\r\n", "\n").strip() + "\n", encoding="utf-8")
        yield {"GIT_SSH_COMMAND": f"ssh -i {fichier} -o IdentitiesOnly=yes -o BatchMode=yes "
                                  "-o StrictHostKeyChecking=accept-new"}


def envoyer(projet: config.Projet, cle: str, principale: bool, rev: str = "HEAD") -> str:
    """Pousse la copie de cette révision, et rend ce qui a été fait. Un
    contenu déjà éprouvé vert ne se rejoue pas, ni celui dont l'épreuve tourne
    encore : le repousser la reprendrait du début. La branche principale de la
    copie suit celle du projet (`principale`) ; dans un dépôt vide, elle part
    d'abord, seule : GitHub prend la première branche poussée pour celle par
    défaut, et n'en laisse pas supprimer une."""
    racine, url, arbre_ = projet.racine, adresse(depot(projet)), arbre(projet, rev)
    with _acces(cle) as env:
        la = references(racine, url, env=env)
        commit = _commit(racine, arbre_, trad("Copie publique du code, écrite par le socle"))
        # Les hooks de git jugent un push du projet, pas celui de sa copie.
        pousser = ("push", "--quiet", "--force", "--no-verify", url)
        if principale or not la:
            _git(racine, *pousser, f"{commit}:refs/heads/{PRINCIPALE}", env=env)
        if VERTE + arbre_ in la:
            return trad("copie publique : ce contenu y a déjà passé ({arbre}), rien à rejouer", arbre=arbre_[:10])
        if A_EPROUVER + arbre_ in la and _age(racine, url, A_EPROUVER + arbre_, env) < DUREE_D_UNE_EPREUVE:
            return trad("copie publique : les tests de ce contenu y tournent déjà ({arbre})", arbre=arbre_[:10])
        _git(racine, *pousser, f"{commit}:refs/heads/{A_EPROUVER}{arbre_}", env=env)
    return trad("copie publique : {n} fichier(s) poussé(s) dans {depot}, sous {branche} ; son verdict : `python3 "
                ".socle/socle public-copy result --wait`", n=len(partent(projet, rev)), depot=depot(projet),
                branche=A_EPROUVER + arbre_[:10])


def _age(racine: Path, url: str, branche: str, env: dict[str, str]) -> float:
    """Depuis combien de secondes le commit de cette branche a été écrit."""
    local = f"refs/socle/copie/{branche}"
    _git(racine, "fetch", "--quiet", "--depth=1", "--no-write-fetch-head", url, f"+refs/heads/{branche}:{local}", env=env)
    return time.time() - int(_git(racine, "log", "-1", "--format=%ct", local))


def envoi_en_ci(projet: config.Projet, rapport, cle: str, principale: bool) -> None:
    """La fin de `socle ci --copy` : la copie part, sauf si un contrôle la
    retient ; ce qui l'empêche est une erreur du rapport."""
    rapport.execute("copie.envoi")
    if not declaree(projet):
        rapport.erreur("copie.envoi", trad("la politique ne déclare pas de copie publique (`[public_copy]`)"))
        return
    retenue = [trad("{controle} en échec", controle=c) for c in ce_qui_retient(projet, rapport)]
    retenue += preuves_manquantes(projet)
    if retenue:
        rapport.erreur("copie.envoi", trad("rien n'est parti dans la copie publique : {raisons}",
                                           raisons=" ; ".join(retenue)))
    elif not cle.strip():
        rapport.erreur("copie.envoi", trad("rien n'est parti dans la copie publique : le secret `{cle}` manque au "
                                           "dépôt privé. À l'humain de le poser (la référence, « La copie publique "
                                           "du code »)", cle=CLE))
    else:
        try:
            print(envoyer(projet, cle, principale), flush=True)
        except CopieImpossible as e:
            rapport.erreur("copie.envoi", trad("la copie publique n'a pas pu être poussée dans {depot} : {erreur}",
                                               depot=depot(projet), erreur=e))


# --------------------------------------------------------------------------
# L'épreuve, dans la CI de la copie
# --------------------------------------------------------------------------


def moteur_eprouve(projet: config.Projet) -> str:
    """La branche qui dit l'auto-test passé pour le moteur de ce dépôt."""
    return MOTEUR_EPROUVE + _git(projet.racine, "rev-parse", f"HEAD:{projet.dossier_moteur.rstrip('/')}").strip()


def eprouver(projet: config.Projet, note: Path) -> int:
    """`socle public-copy run`, dans la copie : les étapes de l'adaptateur, et
    l'auto-test si ce moteur n'y a pas encore passé. `note` garde la branche
    du moteur que l'auto-test vient d'éprouver, pour le verdict."""
    import sys

    from socle import VERSION, selftest as autotest, verification

    rapport, marque = Rapport(), moteur_eprouve(projet)
    jouer = not references(projet.racine, "origin", marque)
    if jouer:
        os.environ[autotest.ENSUITE] = "1"
    try:
        verification.executer_etapes(projet, False, rapport, flux=sys.stderr)
    finally:
        os.environ.pop(autotest.ENSUITE, None)
    _dire_les_tests_muets(projet, rapport)
    if jouer:
        essai = autotest.executer(projet, bavard=False)
        rapport.fusionner(essai)
        if essai.reussi:
            note.write_text(marque, encoding="utf-8")
    else:
        print(trad("auto-test du socle non joué : ce moteur a déjà passé dans la copie"), flush=True)
    rapport.afficher(trad("socle {version} — étapes de la copie publique", version=VERSION))
    return 0 if rapport.reussi else 1


def _dire_les_tests_muets(projet: config.Projet, rapport) -> None:
    """Une étape de tests qui n'a rien lancé n'est qu'un avertissement dans un
    projet qui commence ; dans la copie d'un projet qui a des tests, c'est un
    échec : sa CI se dirait verte sans eux."""
    fichiers = outils.fichiers_a(projet.racine, "HEAD")
    for a in projet.adaptateurs:
        ident = f"verify.{a.nom}.tests" if projet.plusieurs_adaptateurs else "verify.tests"
        siens = config.Projet(projet.racine, adaptateur=a.donnees).fichiers_de_tests(fichiers)
        if siens and any(c.controle == ident and c.gravite == AVERTISSEMENT for c in rapport.constats):
            rapport.erreur(ident, trad("aucun test n'a tourné, et le projet en a : {liste}", liste=_liste(siens)))


def rendre_verdict(projet: config.Projet, statut: str, journal: Path, note: Path) -> str:
    """`socle public-copy report`, dans la copie : le verdict et la fin du
    journal, poussés sur la branche que l'agent lit, puis le ménage. `statut`
    est celui du travail de GitHub. Une épreuve qu'un push plus récent du
    même contenu a annulée ne dit rien : la suivante le dira."""
    racine, env = projet.racine, os.environ
    arbre_ = env["GITHUB_REF_NAME"].removeprefix(A_EPROUVER)
    a_eprouver, tete = A_EPROUVER + arbre_, env["GITHUB_SHA"]
    if references(racine, "origin", a_eprouver).get(a_eprouver) != tete:
        return trad("verdict non rendu : une épreuve plus récente de ce contenu a pris la suite")
    texte = journal.read_text(encoding="utf-8", errors="replace") if journal.is_file() else trad(
        "l'épreuve s'est arrêtée avant les étapes du socle : une étape de préparation a échoué")
    lien = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}"
    fichiers = {"log.txt": "\n".join(texte.splitlines()[-LIGNES_DU_JOURNAL:]) + "\n",
                "verdict.json": json.dumps({"status": statut, "url": lien}) + "\n"}
    commit = _commit(racine, _ecrire_arbre(racine, [("100644", _objet(racine, t), n) for n, t in fichiers.items()]),
                     trad("Verdict de la copie publique"))
    verte = statut == "success"
    dit, contraire = (VERTE, ROUGE) if verte else (ROUGE, VERTE)
    refs = [f"{commit}:refs/heads/{dit}{arbre_}"]
    if note.is_file():
        refs.append(f"{commit}:refs/heads/{note.read_text(encoding='utf-8').strip()}")
    refs += [f":refs/heads/{n}" for n in references(racine, "origin", contraire + arbre_)]
    _git(racine, "push", "--quiet", "--force", "origin", *refs)
    _git(racine, "push", "--quiet", f"--force-with-lease=refs/heads/{a_eprouver}:{tete}", "origin",
         f":refs/heads/{a_eprouver}")
    try:
        _menage(racine)
    except CopieImpossible as e:
        print(trad("ménage de la copie remis à la prochaine épreuve : {erreur}", erreur=e), flush=True)
    return trad("verdict rendu : {branche}", branche=dit + arbre_[:10])


def _menage(racine: Path, maintenant: float | None = None) -> list[str]:
    """Retire de la copie les branches de plus de `JOURS_GARDES` jours."""
    prefixes = (A_EPROUVER, VERTE, ROUGE, MOTEUR_EPROUVE)
    _git(racine, "fetch", "--quiet", "--depth=1", "origin",
         *(f"+refs/heads/{p}*:refs/socle/copie/{p}*" for p in prefixes))
    limite = (maintenant or time.time()) - JOURS_GARDES * 86400
    vieilles = []
    for ligne in _git(racine, "for-each-ref", "--format=%(committerdate:unix) %(refname)",
                      "refs/socle/copie/").splitlines():
        date, _, ref = ligne.partition(" ")
        if int(date) < limite:
            vieilles.append(ref.removeprefix("refs/socle/copie/"))
    if vieilles:
        _git(racine, "push", "--quiet", "origin", *(f":refs/heads/{v}" for v in vieilles))
    return vieilles


# --------------------------------------------------------------------------
# Le retour, dans la session de l'agent
# --------------------------------------------------------------------------

# Ce que vaut une moitié de la CI, et les deux ensemble.
PASSE, ECHOUE, EN_COURS, ABSENTE, ILLISIBLE = "passe", "echoue", "en-cours", "absente", "illisible"
# De plusieurs états, le premier de cette liste vaut pour tous : un échec se
# dit sans attendre, et ce qui tourne apportera peut-être ce qui manque.
DU_PIRE_AU_MIEUX = (ECHOUE, EN_COURS, ILLISIBLE, ABSENTE, PASSE)
# Le code de sortie de `socle public-copy result` pour chaque bilan.
CODES = {PASSE: 0, ECHOUE: 1, ABSENTE: 2, ILLISIBLE: 2, EN_COURS: 3}


@dataclass
class Moitie:
    """Une moitié de la CI, ou les deux : son état, et ce qu'il y a à en dire ;
    `definitif`, l'attendre n'y changerait rien."""

    etat: str
    lignes: list[str] = field(default_factory=list)
    definitif: bool = False


def moitie_publique(projet: config.Projet, rev: str = "HEAD", detail: bool = True, delai: float = DELAI) -> Moitie:
    """Le verdict de la copie pour le contenu de cette révision ; avec
    `detail`, la fin du journal d'un échec."""
    racine, url = projet.racine, adresse_publique(depot(projet))
    try:
        arbre_ = arbre(projet, rev)
        la = references(racine, url, *(p + arbre_ for p in (A_EPROUVER, VERTE, ROUGE)), delai=delai)
        if A_EPROUVER + arbre_ in la:
            return Moitie(EN_COURS, [trad("copie publique : les tests tournent, https://github.com/{depot}/actions",
                                          depot=depot(projet))])
        if VERTE + arbre_ in la:
            return Moitie(PASSE, [trad("copie publique : les tests ont passé")])
        if ROUGE + arbre_ not in la:
            return Moitie(ABSENTE, [trad("copie publique : ce contenu n'y est pas ({arbre})", arbre=arbre_[:10])])
        lignes = [trad("copie publique : les tests ont échoué")]
        if detail:
            local = f"refs/socle/copie/{ROUGE}{arbre_}"
            _git(racine, "fetch", "--quiet", "--depth=1", "--no-write-fetch-head", url,
                 f"+refs/heads/{ROUGE}{arbre_}:{local}", delai=60)
            verdict = json.loads(outils.lire_a(racine, local, "verdict.json") or "{}")
            lignes[0] += f", {verdict.get('url', '')}"
            lignes += ["", (outils.lire_a(racine, local, "log.txt") or "").rstrip()]
        return Moitie(ECHOUE, lignes)
    except (CopieImpossible, outils.ErreurGit, ValueError) as e:
        return Moitie(ILLISIBLE, [trad("copie publique illisible : {erreur}", erreur=e)])


def _retour_des_minutes(maintenant: datetime | None = None) -> str:
    """Le jour où GitHub rend ses minutes gratuites : le premier du mois
    suivant, à 0 h UTC."""
    m = maintenant or datetime.now(timezone.utc)
    return f"{m.year + m.month // 12}-{m.month % 12 + 1:02d}-01"


def moitie_privee(projet: config.Projet, sha: str) -> Moitie:
    """La moitié du dépôt privé pour ce commit : les contrôles, puis l'envoi
    de la copie. Un commit en a plusieurs exécutions quand deux branches y
    sont passées, chacune jugée contre sa base : la pire compte (B-0334)."""
    from socle import installer as installeur, links as liens, mutation

    url = liens.url_depot(projet) or ""
    if not url.startswith("https://github.com/"):
        return Moitie(ILLISIBLE, [trad("dépôt privé : hors de GitHub, sa CI ne se lit pas")])
    api = f"repos/{url.removeprefix('https://github.com/')}/actions"
    flux = installeur.CI_DU_SOCLE.rsplit("/", 1)[-1]
    lues, faute = mutation._gh_api(projet.racine, f"{api}/workflows/{flux}/runs?head_sha={sha}&per_page=100")
    if not isinstance(lues, dict):
        return Moitie(ILLISIBLE, [trad("dépôt privé : sa CI ne se lit pas ({faute})", faute=faute)])
    executions = lues.get("workflow_runs") or []
    if not executions:
        return Moitie(ABSENTE, [trad("dépôt privé : aucune CI pour {sha}, le commit est-il poussé ?", sha=sha[:10])])
    return min((_execution(projet, api, e) for e in executions), key=lambda m: DU_PIRE_AU_MIEUX.index(m.etat))


def _execution(projet: config.Projet, api: str, execution: dict) -> Moitie:
    """Ce que vaut une exécution de la CI du dépôt privé."""
    from socle import mutation

    lien, conclusion = execution.get("html_url") or "", execution.get("conclusion")
    if execution.get("status") != "completed":
        return Moitie(EN_COURS, [trad("dépôt privé : les contrôles tournent, {lien}", lien=lien)])
    if conclusion == "success":
        return Moitie(PASSE, [trad("dépôt privé : les contrôles ont passé")])
    if conclusion == "cancelled":
        return Moitie(ABSENTE, [trad("dépôt privé : la CI de ce commit a été annulée, {lien} ; la relancer, ou lire celle "
                                     "du dernier commit poussé", lien=lien)], definitif=True)
    # Un travail que GitHub a refusé de lancer échoue sans avoir joué une
    # seule étape. Son message nomme ensemble le paiement et le plafond, sans
    # trancher ; un compte bloqué pour un paiement ne se débloque pas au
    # changement de mois.
    travaux, _ = mutation._gh_api(projet.racine, f"{api}/runs/{execution.get('id')}/jobs")
    travaux = travaux.get("jobs") if isinstance(travaux, dict) else None
    if travaux and not any(t.get("steps") for t in travaux):
        return Moitie(ABSENTE, [trad("dépôt privé : GitHub n'a pas lancé la CI, {lien}. Ou bien les minutes gratuites du "
                                     "mois sont épuisées, et reviennent le {jour} à 0 h UTC ; ou bien un paiement a été "
                                     "refusé, et rien ne repart avant qu'il passe. Ne pas attendre : demander à l'humain "
                                     "ce que dit la page de facturation du compte, {facturation}", lien=lien,
                                     jour=_retour_des_minutes(), facturation=FACTURATION)], definitif=True)
    return Moitie(ECHOUE, [trad("dépôt privé : les contrôles ont échoué, {lien}", lien=lien)])


def bilan(privee: Moitie, publique: Moitie) -> Moitie:
    """Les deux moitiés ensemble : verte seulement si les deux le sont ; un
    échec se dit sans attendre l'autre moitié ; ce qui tourne encore passe
    avant ce qui manque, qu'il apportera peut-être."""
    etat = min(privee.etat, publique.etat, key=DU_PIRE_AU_MIEUX.index)
    if privee.etat == ABSENTE and publique.etat != ECHOUE:
        etat = ABSENTE
    lignes = [*privee.lignes, *publique.lignes]
    if privee.etat == PASSE and publique.etat == ABSENTE:
        lignes.append(trad("La CI a passé avec un autre moteur que celui de ce clone, ou la copie a été vidée : "
                           "relancer la CI du commit"))
    return Moitie(etat, lignes, etat in (PASSE, ECHOUE) or privee.definitif)


def _patienter(secondes: float) -> None:
    """L'attente entre deux lectures, à part de `time.sleep`, dont se sert
    aussi le délai d'une commande de git."""
    time.sleep(secondes)


def resultat(projet: config.Projet, sha: str, attendre: float = 0, pas: float = 30, grace: float = 180) -> Moitie:
    """Le verdict des deux moitiés pour ce commit. `attendre` : combien de
    secondes patienter tant qu'une moitié tourne ; `grace` : combien de temps
    une moitié absente ou illisible peut le rester, GitHub mettant un moment à
    lancer la CI d'un commit qui vient d'être poussé."""
    debut, manque = time.monotonic(), None
    while True:
        b, ici = bilan(moitie_privee(projet, sha), moitie_publique(projet, sha)), time.monotonic()
        manque = None if b.etat == EN_COURS else (manque or ici)
        if b.definitif or ici - debut >= attendre or (manque is not None and ici - manque >= grace):
            return b
        _patienter(min(pas, max(attendre - (ici - debut), 0)))


def en_un_mot(projet: config.Projet, rev: str = "HEAD") -> str:
    """Le verdict de la copie, pour la ligne de l'état."""
    mots = {PASSE: trad("les tests ont passé"), ECHOUE: trad("les tests ont ÉCHOUÉ"), EN_COURS: trad("les tests tournent"),
            ABSENTE: trad("ce contenu n'y est pas"), ILLISIBLE: trad("illisible")}
    return mots[moitie_publique(projet, rev, detail=False, delai=DELAI_DU_DEMARRAGE).etat]


def premiers_departs(projet: config.Projet, base: str | None, rev: str = "HEAD") -> list[str]:
    """Les fichiers du projet qui partiraient pour la première fois avec cette
    révision ; vide sans copie. Ceux de la base se lisent avec la politique
    qu'elle avait : une liste élargie dit tout ce qu'elle ajoute."""
    if not declaree(projet):
        return []
    avant = config.Projet.charger(projet.racine, base) if base else None
    deja = set(partent(avant, base)) if avant is not None and declaree(avant) else set()
    return [c for c in partent(projet, rev) if c not in deja and not accompagne(projet, c)]
