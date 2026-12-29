"""Garde-fous de tests : un test ne prouve rien tant qu'un contrôle n'a pas
montré qu'il peut échouer.

- `tests.creux`      : test sans assertion, assertion tautologique, test
                       désactivé sans raison écrite ;
- `tests.attendus`   : test supprimé ou valeur attendue changée sans
                       changement de spécification ni validation humaine ;
- `tests.regression` : tout correctif livre un test qui échoue sur le commit
                       parent et passe sur le correctif ;
- `mutation.couverture` : tout module qui porte du code a un plafond de
                       mutants survivants ;
- `adaptateur.capacites` : chaque capacité est déclarée, ou absente avec sa
                       raison et son contrôle de remplacement ;
- `adaptateur.recouvrement` : dans un projet à plusieurs adaptateurs, aucun
                       fichier n'est désigné par deux d'entre eux ;
- `tests.code-teste` : une fonction publique ajoutée ou modifiée est nommée
                       par au moins un test, ou dispensée avec sa raison.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

from socle import config, language as langue, utils as outils, tests_reader as tests_lecture, verification
from socle.messages import a_traduire, trad
from socle.context import controle

CAPACITES = ("format", "lint", "build", "tests", "mutation", "coverage", "regression")
# `f(x) == f(x)` est creux… sauf dans un test de déterminisme, qui appelle
# deux fois pour comparer. La raison s'écrit, comme pour un test désactivé.
VOULU = re.compile(r"socle\s*:\s*(?:voulu|intended)\s*[—–:-]\s*\S.{2,}", re.I)
FIX_DEFAUT = r"(?i)^(fix|corrige|correctif|correction)\b"


def cfg_tests(projet) -> dict | None:
    t = projet.adaptateur.get("tests")
    if not t or "function" not in t:
        return None
    return t


def fonctions(ctx, chemins, rev_tete=True) -> list[tests_lecture.Fonction]:
    cfg = cfg_tests(ctx.projet)
    res = []
    for c in chemins:
        texte = ctx.lire(c) if rev_tete else ctx.lire_base(c)
        if texte is not None:
            res += tests_lecture.extraire(texte, c, cfg)
    return res


def fichiers_tests(ctx, liste) -> list[str]:
    cfg = cfg_tests(ctx.projet)
    return outils.filtrer(liste, cfg.get("paths", []), cfg.get("exclude", []))


@controle("adaptateur.capacites", par_adaptateur=True)
def capacites(ctx, r):
    """Aucune capacité n'est omise en silence : déclarée, ou absente avec sa
    raison et son contrôle de remplacement."""
    if not ctx.projet.adaptateur:
        r.erreur("adaptateur.capacites", trad("aucun adaptateur (`{adaptateur}`)",
                                              adaptateur=ctx.projet.chemins.adaptateur))
        return
    for message in ecarts_au_contrat(ctx.projet.adaptateur):
        r.erreur("adaptateur.capacites", message, ctx.projet.chemins.adaptateur)


def ecarts_au_contrat(adaptateur: dict) -> list[str]:
    """Ce qu'un adaptateur, lu, omet du contrat des adaptateurs : chaque
    capacité déclarée, ou absente avec sa raison et son remplacement, et la
    lecture des tests. Le contrôle et l'installeur, qui juge un adaptateur
    propre au projet avant de le poser (B-0168), le lisent."""
    res = []
    caps = adaptateur.get("capabilities", {})
    for nom in CAPACITES:
        c = caps.get(nom)
        if not isinstance(c, dict):
            res.append(trad("capacité « {nom} » non déclarée : une commande, ou `absent` + `replacement`", nom=nom))
        elif "command" not in c and not ("absent" in c and "replacement" in c):
            res.append(trad("capacité « {nom} » : ni `command`, ni `absent` avec `replacement`", nom=nom))
    t = adaptateur.get("tests")
    if not isinstance(t, dict) or "function" not in t:
        res.append(trad("section `[tests]` sans `function` : les tests creux ne peuvent pas être détectés"))
    return res


@controle("tests.creux", par_adaptateur=True)
def creux(ctx, r):
    """Pas de test sans assertion, d'assertion tautologique, ni de test
    désactivé sans raison écrite. Sur le diff aux étages agent et git ; partout en CI."""
    cfg = cfg_tests(ctx.projet)
    if cfg is None:
        r.indisponible("tests.creux", trad("adaptateur sans `[tests]` : détection impossible"))
        return
    tous = fichiers_tests(ctx, ctx.fichiers)
    cibles = tous if ctx.etage == "ci" or not ctx.base else fichiers_tests(ctx, ctx.changes)
    cibles = [c for c in cibles if c in set(ctx.fichiers)]
    # Les aides se cherchent dans TOUS les fichiers de test et de source : une
    # aide qui affirme peut vivre ailleurs que le test qui l'appelle. Mais
    # dans un fichier de code, seulement dans ses lignes de test (le module
    # de tests de Rust) : un `assert` du code de production n'affirme rien
    # pour le test qui l'appelle.
    sources = outils.filtrer(ctx.fichiers, ctx.projet.adaptateur.get("sources", []))
    toutes = fonctions(ctx, sorted(set(tous) | set(sources)))
    assertion = re.compile(cfg.get("assertion", r"assert"))
    chemins_code, exclus_code, _ = config_code(ctx.projet)
    zones: dict[str, list[tuple[int, int]]] = {}

    def de_test(f) -> bool:
        if not outils.filtrer([f.fichier], chemins_code, exclus_code):
            return True
        if f.fichier not in zones:
            zones[f.fichier] = tests_lecture.zones_de_test(ctx.lire(f.fichier) or "", f.fichier, cfg)
        return any(d <= f.ligne - 1 < e for d, e in zones[f.fichier])

    aides = tests_lecture.aides_qui_affirment([f for f in toutes if de_test(f)], assertion, cfg)
    ignore = re.compile(cfg["ignore"]) if cfg.get("ignore") else None
    raison = re.compile(cfg["ignore_reason"]) if cfg.get("ignore_reason") else None
    tautos = [re.compile(t) for t in cfg.get("tautology", [])]
    for f in [f for f in toutes if f.fichier in cibles and f.est_test]:
        # Un test se désactive par un attribut (`#[ignore]`, `@Disabled`), sur
        # la ligne qui le définit (`test.skip(…)`, `xit "…"`) ou dans son corps
        # (`t.Skip(…)`, `markTestSkipped(…)`).
        # Dans le corps, la marque se cherche hors des chaînes : un test qui
        # parle d'un `skip` ne se désactive pas.
        litteraux = cfg.get("strings", tests_lecture.LITTERAUX)
        corps_nu = [re.sub(litteraux, '""', l) for l in f.lignes_corps]
        marques = [*f.attributs, f.entete, *f.lignes_corps]
        desactive = ignore and any(ignore.search(a) for a in [*f.attributs, f.entete, *corps_nu])
        if desactive and not (raison and any(raison.search(a) for a in marques)):
            r.erreur("tests.creux", trad("test `{nom}` désactivé sans raison écrite", nom=f.nom), f.fichier, f.ligne,
                     f"désactivé {f.nom}")
        if not tests_lecture.affirme(f, assertion, aides, cfg):
            r.erreur("tests.creux", trad("test `{nom}` sans assertion : il passe sans rien mesurer", nom=f.nom), f.fichier, f.ligne,
                     f"sans assertion {f.nom}")
        for k, ligne in enumerate(f.lignes_corps):
            precedente = f.lignes_corps[k - 1] if k else ""
            if VOULU.search(ligne) or VOULU.search(precedente):
                continue  # une tautologie voulue, raison écrite (un test de déterminisme)
            for t in tautos:
                if t.search(ligne):
                    r.erreur("tests.creux", trad("assertion tautologique dans `{nom}` : « {ligne} » — si elle "
                                                 "est voulue (déterminisme), l'écrire : commentaire `socle: "
                                                 "voulu — <raison>`", nom=f.nom, ligne=ligne.strip()),
                             f.fichier, f.ligne + k + 1, f"tautologie {f.nom} : {ligne.strip()}")
    # Un groupe entier se désactive hors de tout test : une classe sous
    # `@unittest.skip`, un `describe.skip`, un `@Disabled` de classe, un
    # `skip` dans un `before`.
    if ignore is None:
        return
    comm = re.compile(cfg["comment"]) if cfg.get("comment") else None
    for chemin in cibles:
        texte = ctx.lire(chemin) or ""
        dedans = [(f.debut - 1, f.fin) for f in tests_lecture.extraire(texte, chemin, cfg) if f.est_test]
        litteraux = cfg.get("strings", tests_lecture.LITTERAUX)
        for i, ligne in enumerate(texte.splitlines()):
            if not ignore.search(re.sub(litteraux, '""', ligne)) or (comm and comm.match(ligne)) \
                    or any(d <= i < e for d, e in dedans):
                continue
            if not (raison and raison.search(ligne)):
                r.erreur("tests.creux", trad("groupe de tests désactivé sans raison écrite : « {ligne} »",
                                             ligne=ligne.strip()[:80]),
                         chemin, i + 1, f"groupe désactivé : {ligne.strip()[:80]}")


def _nomme(texte: str, nom: str) -> bool:
    """Le nom y est, en mot entier : une validation qui nomme
    `test_double_negatif` ne vaut pas pour `test_double` (relevé de la passe
    de recul, D)."""
    return bool(re.search(rf"(?<![\w]){re.escape(nom)}(?![\w])", texte))


def _justifie(ctx, nom: str) -> str | None:
    """Une validation humaine, ou une spécification que l'humain a changée et
    qui nomme le test (politique, point 2) : une spécification que l'agent écrit dans le même travail ne
    l'autorise pas à changer le test. La validation est de la plage, ou
    d'avant elle sous la règle de `Contexte.hors_plage` (D-0189)."""
    for d in ctx.validations:
        if _nomme(d.texte, nom):
            return trad("validé par {id}", id=d.id)
    d = _hors_plage(ctx, nom)[0]
    if d:
        return trad("validé par {id}", id=d.id)
    for c in _specs_nommant(ctx, nom):
        if _ecrite_par_l_humain(ctx, c, nom):
            return trad("spécification changée par l'humain : {chemin}", chemin=c)
    return None


def _hors_plage(ctx, nom: str):
    """La validation d'avant la plage qui couvre le test ou le fichier de
    cas `nom`, et sinon ce qu'un refus en dit (`Contexte.hors_plage`)."""
    return ctx.hors_plage(lambda texte: _nomme(texte, nom), lambda parent: _intact(ctx, parent, nom))


def _intact(ctx, parent: str, nom: str) -> bool:
    """Le test ou le fichier de cas `nom` est, au point de départ, tel
    qu'au commit `parent` : un fichier de cas en entier ; un test par son
    corps, son en-tête et ses attributs, dans les mêmes fichiers. Un test
    déplacé dans un autre fichier a bougé. Seuls les fichiers de tests
    changés entre les deux se relisent : les autres portent les mêmes
    tests."""
    motifs = ctx.projet.gf("tests", "case_paths", defaut=[]) or []
    if motifs and outils.filtrer([nom], motifs):
        return outils.lire_a(ctx.racine, parent, nom) == outils.lire_a(ctx.racine, ctx.depart, nom)
    cfg = cfg_tests(ctx.projet)
    if cfg is None:
        return False

    def formes(rev: str, chemins: list[str]) -> list[tuple[str, str]]:
        res = []
        for c in chemins:
            for f in tests_lecture.extraire(outils.lire_a(ctx.racine, rev, c) or "", c, cfg):
                if f.est_test and f.nom == nom:
                    res.append((c, re.sub(r"\s+", " ", "\n".join([*f.attributs, f.entete, f.corps]))))
        return sorted(res)

    changes = fichiers_tests(ctx, ctx.projet.hors_tiers(outils.fichiers_changes(ctx.racine, parent, ctx.depart)))
    return formes(parent, changes) == formes(ctx.depart, changes)


def _en_attente(ctx, nom: str) -> str | None:
    """Une demande en attente, poussée telle quelle, qui nomme le test (ou
    cite le fichier de cas) : à la fin du tour (étage agent), le travail qui
    attend la réponse de l'humain peut rester dans l'arbre ; si la branche
    par défaut exige la CI du socle, il se commite (étage git) et se pousse
    aussi (le hook avant push, qui juge la plage comme la CI), la CI le
    refusant jusqu'à la réponse : la tolérance des fichiers protégés de
    D-0071, sous la même condition (D-0147). La CI le refuse toujours."""
    from socle import requests as demandes
    from socle.checks_ratchet import fusion_gardee

    if ctx.etage != "agent" and not (ctx.etage == "git" or ctx.avant_push):
        return None
    for d in ctx.demandes:
        if (d.id and d.reponse is None and d.entree is not None and "retiree" not in d.entree.meta
                and _nomme(d.texte, nom) and demandes.illisible(ctx.projet, d) is None):
            if ctx.etage != "agent" and not fusion_gardee(ctx.projet):
                return None
            return d.id
    return None


def _dire_en_attente(ctx, r, quoi: str, attente: str, fichier: str, ligne: int | None = None):
    """Le changement qu'une demande en attente couvre : un avertissement,
    qui dit s'il se commite et se pousse (la branche par défaut exige la CI
    du socle) ou s'il attend la réponse dans l'arbre."""
    from socle.checks_ratchet import fusion_gardee

    if fusion_gardee(ctx.projet):
        r.avertir("tests.attendus", trad("{quoi}, en attente de {attente} : il se commite et se pousse, la CI le "
                                         "refuse jusqu'à la réponse de l'humain, qui le lit dans la pull request",
                                         quoi=quoi, attente=attente), fichier, ligne)
    else:
        r.avertir("tests.attendus", trad("{quoi}, en attente de {attente} : le tour peut finir, le commit "
                                         "et la CI attendent la réponse de l'humain",
                                         quoi=quoi, attente=attente), fichier, ligne)


def _specs_nommant(ctx, nom: str) -> list[str]:
    """Les spécifications changées dans la plage qui nomment le test."""
    specs = ctx.projet.gf("tests", "spec_paths", defaut=[ctx.projet.chemins.decisions + "/**"])
    return [c for c in outils.filtrer(ctx.changes, specs)
            if _nomme(ctx.lire(c) or "", nom) and not _nomme(ctx.lire_base(c) or "", nom)]


def _ecrite_par_l_humain(ctx, chemin: str, nom: str) -> bool:
    """La mention du test est commitée, et aucun commit d'agent de la plage
    n'a touché la spécification : une écriture en cours est celle de
    l'agent qui travaille."""
    from socle.checks_ratchet import est_agent

    if not _nomme(outils.lire_a(ctx.racine, ctx.rev_commit, chemin) or "", nom):
        return False
    plage = ctx.rev_commit if ctx.base in (None, outils.ARBRE_VIDE) else f"{ctx.base}..{ctx.rev_commit}"
    touches = set(outils.git(ctx.racine, "log", "--format=%H", plage, "--", chemin, check=False).split())
    return not any(c["sha"] in touches and est_agent(ctx.projet, c["message"]) for c in ctx.commits)


def _ligne_de_cas(ligne: str) -> str:
    """Une ligne d'un fichier de cas, sans ses blancs ni sa virgule finale :
    ajouter un cas au bout d'une liste JSON ne change pas la ligne d'avant."""
    return ligne.strip().rstrip(",").strip()


def cas_retires(avant: str, apres: str) -> list[str]:
    """Les lignes d'un fichier de cas que la nouvelle version n'a plus : un
    cas changé ou retiré. Ajouter un cas, le déplacer ou remettre le
    fichier en forme n'en retire aucune (D-0066)."""
    reste = Counter(_ligne_de_cas(l) for l in apres.splitlines())
    res = []
    for l in avant.splitlines():
        k = _ligne_de_cas(l)
        if not k:
            continue
        if reste[k]:
            reste[k] -= 1
        else:
            res.append(l.strip())
    return res


def _fichiers_de_cas(ctx, r):
    """Les fichiers de cas que le projet déclare (`[tests] case_paths`) :
    des données où ses tests lisent leurs résultats attendus. Un cas
    existant ne change ni ne disparaît sans validation humaine, comme une
    valeur attendue écrite dans un test (D-0066) ; en ajouter est libre."""
    motifs = ctx.projet.gf("tests", "case_paths", defaut=[]) or []
    for c in outils.filtrer(sorted(ctx.changes), motifs) if motifs else []:
        avant = ctx.lire_base(c)
        if avant is None:
            continue  # un fichier de cas neuf : aucun cas n'y change
        retires = cas_retires(avant, ctx.lire(c) or "")
        if not retires:
            continue
        quoi = trad("cas changé ou retiré dans `{fichier}` : « {ligne} »", fichier=c, ligne=retires[0][:80])
        pourquoi = _justifie(ctx, c)
        attente = None if pourquoi else _en_attente(ctx, c)
        if pourquoi:
            r.avertir("tests.attendus", f"{quoi} ({pourquoi})", c)
        elif attente:
            _dire_en_attente(ctx, r, quoi, attente, c)
        else:
            r.erreur("tests.attendus", trad("{faute}{note}", faute=trad(
                "{quoi} — {n} ligne(s) d'un fichier de cas changée(s) ou retirée(s) : un cas existant ne change "
                "qu'avec une demande validée qui cite ce fichier (politique, point 2)", quoi=quoi, n=len(retires)),
                note=_hors_plage(ctx, c)[1]), c)


@controle("tests.attendus", base=True, par_adaptateur=True)
def attendus(ctx, r):
    """Supprimer un test ou changer une valeur attendue exige une validation
    humaine, ou un changement de spécification qui le nomme, fait par
    l'humain (politique, point 2)."""
    _fichiers_de_cas(ctx, r)
    cfg = cfg_tests(ctx.projet)
    if cfg is None:
        r.indisponible("tests.attendus", trad("adaptateur sans `[tests]`"))
        return
    # Les lignes qui portent une valeur attendue : les assertions, et ce que
    # l'adaptateur y ajoute (`expected` : en Go, la condition `if got != 4`).
    assertion = re.compile(cfg.get("expected") or cfg.get("assertion", r"assert"))
    changes = set(ctx.changes)
    avant_fichiers = [c for c in fichiers_tests(ctx, ctx.fichiers_base) if c in changes]
    if not avant_fichiers:
        return
    avant = [f for f in fonctions(ctx, avant_fichiers, rev_tete=False) if f.est_test]
    apres_tous = [f for f in fonctions(ctx, fichiers_tests(ctx, ctx.fichiers)) if f.est_test]
    par_corps = {re.sub(r"\s+", " ", f.corps) for f in apres_tous}

    def valeurs(f) -> Counter:
        return Counter({k: len(v) for k, v in tests_lecture.enonces(f.lignes_corps, assertion, cfg).items()})

    # Des tests homonymes dans un fichier (deux classes) s'apparient dans
    # l'ordre où ils viennent, à nombre égal ; sinon chacun avec celui qui
    # lui retire le moins d'assertions.
    groupes_avant, groupes_apres = defaultdict(list), defaultdict(list)
    for f in avant:
        groupes_avant[(f.fichier, f.nom)].append(f)
    for f in apres_tous:
        groupes_apres[(f.fichier, f.nom)].append(f)
    paires = []
    for cle, anciens in groupes_avant.items():
        nouveaux = groupes_apres.get(cle, [])
        if len(nouveaux) == len(anciens):
            paires += zip(anciens, nouveaux)
        else:
            paires += [(a, min(nouveaux, key=lambda b: sum((valeurs(a) - valeurs(b)).values()), default=None))
                       for a in anciens]
    juge = juge_des_skills(ctx)

    def suit(f, enonces_perdus, reste=None) -> str | None:
        """Le gabarit de skill que suit ce que le test `f`, lu à la base,
        perd (ADR-0110, ADR-0111) : il lit un skill, chaque assertion perdue
        a ses phrases, que le juge accepte une à une, et le reste du test
        supprimé les siennes, ensemble ; `None` sinon."""
        if ctx.projet.mode != config.MODE_AMONT:
            return None
        if not lit_un_skill(ctx.lire_base(f.fichier) or "", f.fichier, f, cfg):
            return None
        gabarit = None
        for e in enonces_perdus:
            g = juge(phrases([e], cfg))
            if g is None:
                return None
            gabarit = gabarit or g
        if reste is not None:
            g = juge(phrases(reste, cfg))
            if g is None:
                return None
            gabarit = gabarit or g
        return gabarit

    def signaler(nom, fichier, ligne, quoi, faute, suivi=None):
        pourquoi = _justifie(ctx, nom)
        if not pourquoi and suivi:
            pourquoi = trad("il suit le gabarit `{gabarit}`, en mode amont", gabarit=suivi)
        attente = None if pourquoi else _en_attente(ctx, nom)
        if pourquoi:
            r.avertir("tests.attendus", f"{quoi} ({pourquoi})", fichier, ligne)
        elif attente:
            _dire_en_attente(ctx, r, quoi, attente, fichier, ligne)
        else:
            r.erreur("tests.attendus", trad("{faute}{note}", faute=faute,
                                            note=_note_agent(ctx, nom) + _hors_plage(ctx, nom)[1]), fichier, ligne)

    hors: dict[str, list[tuple[str, str]]] = {}

    def lits(f) -> Counter:
        # La documentation qui ouvre le corps n'affirme rien (B-0430).
        return tests_lecture.litteraux("\n".join([*f.attributs, f.entete, sans_documentation(f.corps)]), cfg)

    for a, b in paires:
        if b is None:
            if re.sub(r"\s+", " ", a.corps) in par_corps:
                continue  # déplacé tel quel
            signaler(a.nom, a.fichier, a.ligne, trad("test `{nom}` supprimé", nom=a.nom),
                     trad("test `{nom}` supprimé sans validation humaine ni changement de spécification qui le "
                          "nomme", nom=a.nom),
                     suit(a, list(tests_lecture.enonces(sans_documentation(a.corps).splitlines(), assertion, cfg)),
                          [*a.attributs, sans_documentation(a.corps)]))
            continue
        disparues = valeurs(a) - valeurs(b)
        if disparues:
            exemple = tests_lecture.enonces(a.lignes_corps, assertion, cfg)[next(iter(disparues))][0]
            signaler(a.nom, b.fichier, b.ligne, trad("assertion changée dans `{nom}`", nom=a.nom),
                     trad("assertion changée ou retirée dans `{nom}` : « {exemple} » — valeur attendue "
                          "modifiée sans spécification ni validation humaine", nom=a.nom, exemple=exemple),
                     suit(a, list(disparues)))
            continue
        # Une valeur attendue vit aussi hors de la ligne d'assertion : une
        # variable, une table, un paramètre. Rien ne la distingue d'une
        # donnée de test : elle est dite, pas refusée.
        valeurs_parties = lits(a) - lits(b)
        if valeurs_parties and not _justifie(ctx, a.nom) and not (
                valeurs_de_phrase(valeurs_parties) and suit(a, [], list(valeurs_parties))):
            hors.setdefault(b.fichier, []).append((b.nom, next(iter(valeurs_parties))))
    _attendus_hors_tests(ctx, cfg, avant_fichiers, [b for _, b in paires if b is not None], hors, suit)
    for fichier, liste in sorted(hors.items()):
        noms = sorted({n for n, _ in liste})
        r.avertir("tests.attendus", trad(
            "valeurs changées hors des assertions dans {n} test(s) — {tests} (« {valeur} ») : si l'une est une "
            "valeur attendue (une variable, une table, un paramètre, une constante), la changer exige une "
            "validation humaine (politique, point 2)", n=len(noms),
            tests=", ".join(f"`{n}`" for n in noms[:5]) + (" …" if len(noms) > 5 else ""), valeur=liste[0][1][:40]),
            fichier)


def _attendus_hors_tests(ctx, cfg, chemins, apres, hors, suit=None):
    """Une valeur des fichiers de test hors de tout test (une constante, une
    aide qui affirme) : retirée ou changée, elle compte pour chaque test qui
    nomme sa constante ou son aide. Dans un fichier de code, seules ses
    lignes de test comptent : le module de tests de Rust, jamais le code de
    production. Une phrase qui suit le gabarit d'un skill, en mode amont,
    ne compte pas (`juge_des_skills`)."""
    chemins_code, exclus_code, _ = config_code(ctx.projet)

    def reste(texte, chemin) -> list[str]:
        lignes = texte.splitlines()
        tests = [(f.debut - 1, f.fin) for f in tests_lecture.extraire(texte, chemin, cfg) if f.est_test]
        dedans = tests_lecture.zones_de_test(texte, chemin, cfg) if outils.filtrer([chemin], chemins_code, exclus_code) \
            else [(0, len(lignes))]
        return [l if any(d <= i < e for d, e in dedans) and not any(d <= i < e for d, e in tests) else ""
                for i, l in enumerate(lignes)]

    for chemin in chemins:
        avant, maintenant = ctx.lire_base(chemin), ctx.lire(chemin)
        if avant is None or maintenant is None:
            continue
        lignes_avant = reste(avant, chemin)
        parties = tests_lecture.litteraux("\n".join(lignes_avant), cfg) - \
            tests_lecture.litteraux("\n".join(reste(maintenant, chemin)), cfg)
        if not parties:
            continue
        aides = [f for f in tests_lecture.extraire(avant, chemin, cfg) if not f.est_test]
        # Chaque ligne qui portait une valeur disparue : la même valeur peut
        # vivre dans une constante et dans une aide.
        for i, valeur in [(k, v) for k, l in enumerate(lignes_avant)
                          for v in parties if v in tests_lecture.litteraux(l, cfg)]:
            m = re.match(r"^\s*(?:(?:pub|const|let|var|static|final|export|private|public)\s+)*([A-Za-z_]\w*)\s*"
                         r"(?::[^=]*)?=(?!=)", lignes_avant[i])
            englobante = next((f.nom for f in aides if f.debut - 1 <= i < f.fin), None)
            nom = englobante or (m.group(1) if m else None)
            touches = [b for b in apres if b.fichier == chemin and nom and _nomme(b.corps, nom)]
            if not touches:
                continue  # une valeur qu'aucun test ne nomme n'en est pas une valeur attendue
            for b in touches:
                if suit is not None and valeurs_de_phrase([valeur]) and suit(b, [], [valeur]):
                    continue
                if not _justifie(ctx, b.nom):
                    hors.setdefault(b.fichier, []).append((b.nom, valeur))


# Une phrase d'un test : une chaîne littérale d'au moins ce nombre de
# caractères, préfixe et guillemets ôtés, blancs réduits (ADR-0110).
PHRASE_MIN = 12
_GUILLEMETS = re.compile(r'[A-Za-z]*("""|\'\'\'|"|\'|`)([\s\S]*)\1')
_DOCUMENTATION = re.compile(r'\A\s*[A-Za-z]*("""|\'\'\'|"|\'|`)(?:\\.|(?!\1)[\s\S])*?\1[ \t]*(?:\n|\Z)')


def phrases(textes, cfg: dict) -> list[str]:
    """Les phrases de textes de test : leurs chaînes littérales d'au moins
    douze caractères, sans préfixe ni guillemets, blancs réduits. Un nombre,
    une clé courte n'en sont pas."""
    res = []
    for texte in textes:
        for lit in tests_lecture.litteraux(texte, cfg):
            m = _GUILLEMETS.fullmatch(lit)
            p = " ".join(m.group(2).split()) if m else ""
            if len(p) >= PHRASE_MIN and p not in res:
                res.append(p)
    return res


def sans_documentation(corps: str) -> str:
    """Le corps d'un test sans la chaîne qui l'ouvre, seule sur sa ligne (la
    docstring de Python) : elle documente le test, elle n'affirme rien."""
    return _DOCUMENTATION.sub("", corps, count=1)


# Les textes de l'agent du produit, dans le paquet du moteur : les gabarits
# des skills (ADR-0110), le gabarit d'`AGENTS.md` et le guide (T-0275), le
# fonctionnement et la référence, où est passé le détail du guide (T-0422).
TEXTES_DE_L_AGENT = ("templates/skills/*/SKILL*.md", "templates/AGENTS*.md", "HELP*.md", "HOW-IT-WORKS*.md",
                     "REFERENCE*.md")
GABARIT_D_AGENTS = "templates/AGENTS*.md"
# Les sections du gabarit d'`AGENTS.md` qui disent les règles qu'aucun
# script n'applique : leurs phrases restent sous validation (B-0428).
_SECTION_GARDEE = re.compile(r"(?:Politique d'autonomie|Ne jamais|Autonomy policy|Never)\b")
_TITRE = re.compile(r"^(#{1,6})[ \t]+(.*)$", re.M)
# Ce qui remplace une section gardée ôtée d'un texte : aucune phrase ne
# l'enjambe.
_COUPURE = "\n\x00\n"


def sections_gardees(texte: str) -> tuple[list[str], str]:
    """Les sections « Politique d'autonomie » et « Ne jamais » d'un gabarit
    d'`AGENTS.md` (« Autonomy policy », « Never »), titre compris, chacune
    jusqu'au titre suivant de même niveau ou plus haut ; et le texte sans
    elles, chaque section ôtée remplacée par une coupure qu'aucune phrase
    n'enjambe."""
    titres = list(_TITRE.finditer(texte))
    gardees, reste, debut = [], [], 0
    for i, t in enumerate(titres):
        if t.start() < debut or not _SECTION_GARDEE.match(t.group(2)):
            continue
        fin = next((u.start() for u in titres[i + 1:] if len(u.group(1)) <= len(t.group(1))), len(texte))
        gardees.append(texte[t.start():fin])
        reste.append(texte[debut:t.start()])
        debut = fin
    reste.append(texte[debut:])
    return gardees, _COUPURE.join(reste)


def juge_des_skills(ctx):
    """En mode amont, le juge des phrases qu'un test perd (ADR-0110,
    T-0275) : il rend le texte de l'agent du produit qu'elles suivent, sinon
    `None`. Les textes de l'agent sont les gabarits de skills, le gabarit
    d'`AGENTS.md`, le guide (`HELP.md`), le fonctionnement
    (`HOW-IT-WORKS.md`) et la référence (`REFERENCE.md`), dans chaque
    langue. Les phrases le suivent quand
    chacune était, à la base, dans un texte de l'agent que la plage change,
    que l'une au moins n'est plus dans aucun texte de l'agent, et qu'aucune
    n'était, à la base, dans un module Python du moteur (une phrase qu'il
    imprime est un comportement), dans un autre fichier du paquet (un
    format que l'humain a validé : `FORMAT.md`, les gabarits des demandes,
    les notes de version), ni dans les sections « Politique d'autonomie »
    et « Ne jamais » du gabarit d'`AGENTS.md`. Hors du mode amont, ou sans
    texte de l'agent changé, il rend toujours `None`."""
    def rien(perdues):
        return None

    if ctx.projet.mode != config.MODE_AMONT:
        return rien
    paquet = ctx.projet.dossier_moteur.rstrip("/") + "/socle/"
    motif = [paquet + m for m in TEXTES_DE_L_AGENT]
    changes = sorted(outils.filtrer(ctx.changes, motif))
    if not changes:
        return rien

    def reduit(texte: str | None) -> str:
        return " ".join((texte or "").split())

    agents = set(outils.filtrer(ctx.fichiers_base, [paquet + GABARIT_D_AGENTS]))
    avant = {c: reduit(sections_gardees(ctx.lire_base(c) or "")[1] if c in agents else ctx.lire_base(c))
             for c in changes}
    maintenant = [reduit(ctx.lire(c)) for c in outils.filtrer(ctx.fichiers, motif)]
    gardees = [reduit(s) for c in sorted(agents) for s in sections_gardees(ctx.lire_base(c) or "")[0]]
    modules: list[str] = []
    autres: list[str] = []

    def juge(perdues: list[str]) -> str | None:
        if not perdues:
            return None
        sources = {}
        for p in perdues:
            source = next((c for c, texte in avant.items() if p in texte), None)
            if source is None:
                return None
            sources[p] = source
        quittee = next((p for p in perdues if not any(p in texte for texte in maintenant)), None)
        if quittee is None:
            return None
        if any(p in s for p in perdues for s in gardees):
            return None
        if not modules:
            for c in outils.filtrer(ctx.fichiers_base, [paquet + "**/*.py"]):
                modules.extend(chaines_du_moteur(ctx.lire_base(c) or ""))
        if any(p in m or m in p for p in perdues for m in modules):
            return None
        if not autres:
            textes = set(outils.filtrer(ctx.fichiers_base, motif))
            autres.extend(reduit(ctx.lire_base(c)) for c in outils.filtrer(ctx.fichiers_base, [paquet + "**"])
                          if c not in textes and not c.endswith(".py"))
        if any(p in texte for p in perdues for texte in autres):
            return None
        return sources[quittee]

    return juge


def chaines_du_moteur(texte: str) -> list[str]:
    """Ce qu'un module Python du moteur peut imprimer : ses chaînes, les
    concaténations assemblées, coupées à leurs paramètres (`{x}`), blancs
    réduits, d'au moins douze caractères ; le texte entier si le module ne
    se lit pas. Le moteur est écrit en Python : le lire ainsi ne fait
    connaître au moteur aucun langage d'un projet."""
    import ast

    try:
        arbre = ast.parse(texte)
    except (SyntaxError, ValueError):
        return [" ".join(texte.split())]
    res = []
    for n in ast.walk(arbre):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            for morceau in re.split(r"\{[^{}]*\}", n.value):
                m = " ".join(morceau.split())
                if len(m) >= PHRASE_MIN:
                    res.append(m)
    return res


# Un test lit un texte de l'agent quand son corps, ou une aide de son
# fichier qu'il nomme, nomme un skill, le gabarit d'`AGENTS.md`, le guide,
# le fonctionnement ou la référence, celle-ci avec son extension : le mot
# seul nomme aussi autre chose qu'un fichier (`REFERENCES`).
_LIT_UN_TEXTE_DE_L_AGENT = re.compile(r"SKILL|skills|AGENTS|HELP|HOW-IT-WORKS|REFERENCE[^\s\"']*\.md")


def lit_un_skill(texte: str, chemin: str, test, cfg: dict) -> bool:
    """Le test `test` du fichier `chemin` (son texte : `texte`) lit un texte
    de l'agent : son corps, ou le corps d'une aide de son fichier qu'il
    nomme, nomme un skill (`SKILL`, `skills`), `AGENTS`, `HELP`,
    `HOW-IT-WORKS` ou `REFERENCE.md`. Un test de comportement qui n'en lit
    aucun n'est jamais jugé sur leur texte (ADR-0111, T-0275)."""
    corps = "\n".join([*test.attributs, test.corps])
    if _LIT_UN_TEXTE_DE_L_AGENT.search(corps):
        return True
    return any(_nomme(corps, a.nom) and _LIT_UN_TEXTE_DE_L_AGENT.search(a.corps)
               for a in tests_lecture.extraire(texte, chemin, cfg) if not a.est_test)


def valeurs_de_phrase(valeurs) -> bool:
    """Toutes les valeurs données (des littéraux) sont des phrases, hors des
    chaînes vides : un nombre, une clé courte n'en sont pas."""
    for v in valeurs:
        m = _GUILLEMETS.fullmatch(v)
        p = " ".join(m.group(2).split()) if m else v
        if p and len(p) < PHRASE_MIN or not m:
            return False
    return True


def _note_agent(ctx, nom: str) -> str:
    specs = _specs_nommant(ctx, nom)
    if not specs:
        return ""
    return (trad(" ; la spécification {specs} le nomme, mais elle est écrite par l'agent : elle ne suffit pas "
                 "(politique, point 2). Poser une demande à l'humain, ou qu'il change lui-même la spécification",
                 specs=specs[0]))


# `Dispense-test: f, g — raison` : les fonctions nommées, puis pourquoi
# aucun test ne les nomme.
DISPENSE_TEST = re.compile(r"^(?P<noms>[\w.]+(?:\s*,\s*[\w.]+)*)\s+[—–-]+\s+(?P<raison>\S.{9,})$")


def config_code(projet) -> tuple[list, list, str | None]:
    """(chemins, exclusions, motif d'une fonction privée) du code soumis à
    `tests.code-teste`. La section `[code]` de l'adaptateur du projet ; à
    défaut, les sources hors fichiers de test, toute fonction comptant comme
    publique."""
    code = projet.adaptateur.get("code")
    # Le dossier du socle n'est jamais du code du projet : le moteur y est
    # installé, immuable, et ses fonctions ne sont pas celles du projet.
    socle = [f"{config.DOSSIER}/**"]
    if code and "paths" in code:
        return code.get("paths", []), code.get("exclude", []) + socle, code.get("private")
    return projet.adaptateur.get("sources", []), (cfg_tests(projet) or {}).get("paths", []) + socle, None


def dispenses_tests(ctx, r) -> set[str]:
    noms = set()
    for c in ctx.commits_du_projet:
        for v in langue.trailers(c["message"]).get("dispense-test", []):
            m = DISPENSE_TEST.match(v.strip())
            if not m:
                r.erreur("tests.code-teste", trad("dispense illisible dans le commit {sha} : « {dispense} » — forme "
                                                  "attendue : `Dispense-test: f, g — <raison d'au moins dix "
                                                  "caractères>`", sha=c['sha'][:7], dispense=v.strip()))
                continue
            noms |= {n.strip() for n in m["noms"].split(",")}
    return noms


def _externes(fns: list[tests_lecture.Fonction]) -> list[tests_lecture.Fonction]:
    """Les fonctions qui ne sont pas imbriquées dans une autre : une
    fonction locale compte pour celle qui la contient."""
    res, fin = [], 0
    for f in sorted(fns, key=lambda f: f.ligne):
        if f.ligne > fin:
            res.append(f)
            fin = f.fin
    return res


@controle("tests.code-teste", etages=("agent", "ci"), base=True, par_adaptateur=True)
def code_teste(ctx, r):
    """Une fonction publique ajoutée ou modifiée est nommée par au moins un
    test — ou une dispense motivée la nomme (`Dispense-test: f — <raison>`).

    Pas à l'étage git : le hook pre-commit ne voit pas le message du commit,
    donc pas la dispense qu'il porte."""
    cfg = cfg_tests(ctx.projet)
    if cfg is None:
        r.indisponible("tests.code-teste", trad("adaptateur sans `[tests]` : fonctions illisibles"))
        return
    chemins, exclus, prive = config_code(ctx.projet)
    prive_re = re.compile(prive) if prive else None
    presents = set(ctx.fichiers)
    code = outils.filtrer([c for c in ctx.changes if c in presents], chemins, exclus)
    if not code:
        return
    # Ce que les tests nomment : tout le texte d'un fichier de test qui n'est
    # pas du code ; le corps des seules fonctions de test d'un fichier qui en
    # est (les tests unitaires de Rust vivent dans les sources).
    nommes = []
    for f in fichiers_tests(ctx, ctx.fichiers):
        texte = ctx.lire(f) or ""
        # Hors des commentaires : y citer une fonction ne la teste pas.
        if outils.filtrer([f], chemins, exclus):
            nommes += [tests_lecture.sans_commentaires(fn.corps, cfg)
                       for fn in tests_lecture.extraire(texte, f, cfg) if fn.est_test]
        else:
            nommes.append(tests_lecture.sans_commentaires(texte, cfg))
    nommes = "\n".join(nommes)
    dispenses = dispenses_tests(ctx, r)
    # Les dispenses écrites hors du dernier paragraphe du message, qui ne
    # valent pas : le refus nomme leur commit, pour dire où les écrire ; au
    # hook commit-msg, c'est le commit en cours.
    egarees = [(trad("en cours") if c["sha"] == "en-cours" else c["sha"][:7], v) for c in ctx.commits_du_projet
               for v in langue.trailers_hors_bloc(c["message"]).get("dispense-test", [])]
    # Un fichier renommé se compare à son ancien nom : ses fonctions n'y sont
    # pas nouvelles.
    ancien_nom = {neuf: ancien for ancien, neuf in ctx.renommes.items()}
    for chemin in code:
        texte = ctx.lire(chemin) or ""
        lignes_texte = texte.splitlines()
        ancien = ancien_nom.get(chemin)
        changees = outils.lignes_changees(ctx.racine, ctx.base, ctx.tete, chemin, ancien)
        avant = {f.nom for f in tests_lecture.extraire(ctx.lire_base(ancien or chemin) or "", chemin, cfg)}
        for f in _externes(tests_lecture.extraire(texte, chemin, cfg)):
            if f.est_test or (prive_re and prive_re.match(lignes_texte[f.ligne - 1])):
                continue
            if changees is not None and not any(f.ligne <= l <= f.fin for l in changees):
                continue
            if f.nom in dispenses or re.search(rf"(?<![\w]){re.escape(f.nom)}(?![\w])", nommes):
                continue
            texte_ = (trad("fonction `{nom}` modifiée, qu'aucun test ne nomme : écrire le test qui l'appelle, ou la "
                           "dispenser par un trailer de commit `Dispense-test: {nom} — <raison>`", nom=f.nom)
                      if f.nom in avant else
                      trad("fonction `{nom}` ajoutée, qu'aucun test ne nomme : écrire le test qui l'appelle, ou la "
                           "dispenser par un trailer de commit `Dispense-test: {nom} — <raison>`", nom=f.nom))
            shas = list(dict.fromkeys(sha for sha, v in egarees
                                      if re.search(rf"(?<![\w]){re.escape(f.nom)}(?![\w])", v)))
            if shas:
                texte_ += trad(" ; le commit {sha} porte une ligne `Dispense-test:` qui la nomme, hors du dernier "
                               "paragraphe de son message, où les trailers ne se lisent pas : la mettre dans ce "
                               "dernier paragraphe, avec les autres trailers (les lignes d'attribution comprises)",
                               sha=", ".join(shas))
            r.erreur("tests.code-teste", texte_, chemin, f.ligne)


def est_correctif(projet, message: str) -> bool:
    """Un correctif : son sujet suit `[regression] fix_subject`, ou il porte
    `Corrige:` ou `Fixes:` dans le dernier paragraphe de son message, comme
    git lit les trailers, ou hors de lui (ADR-0109) : une telle ligne, que
    git ne lit pas, dit encore ce que l'auteur voulait dire, et son test de
    régression se vérifie au lieu d'être sauté en silence."""
    sujet = message.strip().splitlines()[0] if message.strip() else ""
    motif = projet.gf("regression", "fix_subject", defaut=FIX_DEFAUT)
    return (bool(re.search(motif, sujet)) or "corrige" in langue.trailers(message)
            or "corrige" in langue.trailers_hors_bloc(message))


@controle("tests.regression", etages=("ci",), base=True, lent=True, par_adaptateur=True)
def regression(ctx, r):
    """Tout correctif livre un test qui échoue sur le commit parent et passe sur
    le correctif, vérifié en l'exécutant."""
    cap = ctx.projet.adaptateur.get("capabilities", {}).get("regression", {})
    correctifs = correctifs_de(ctx.projet, ctx.commits)
    if ctx.partants is not None:
        correctifs = [c for c in correctifs if c["sha"] in ctx.partants]
    if ctx.projet.plusieurs_adaptateurs:
        correctifs = [c for c in correctifs if corrige_son_code(ctx, c["parents"][0], c["sha"])]
    if not correctifs:
        return
    if "command" not in cap:
        absent = trad(cap["absent"]) if "absent" in cap else trad("non déclarée")
        remplacement = trad(cap["replacement"]) if "replacement" in cap else "?"
        r.indisponible("tests.regression", trad("capacité absente : {absent} — remplacement : {remplacement}",
                                                absent=absent, remplacement=remplacement))
        return
    motifs = cap.get("test_paths") or (cfg_tests(ctx.projet) or {}).get("paths", [])
    for c in correctifs:
        sha, parent = c["sha"], c["parents"][0]
        sujet = c["message"].strip().splitlines()[0]
        changes = outils.fichiers_changes(ctx.racine, parent, sha)
        touches = ctx.projet.hors_tiers(changes)
        if changes and not touches:
            # Il ne touche que des fichiers déclarés tiers, qui échappent à
            # tous les contrôles (ADR-0031) : l'une des issues de D-0088.
            r.avertir("tests.regression", trad("{sha} « {sujet} » : correctif qui ne touche que des fichiers "
                                               "tiers : non jugé", sha=sha[:10], sujet=sujet))
            continue
        memoire = ctx.projet.chemins.memoire.rstrip("/") + "/"
        if touches and all(f.startswith(memoire) for f in touches):
            # Une entrée de la mémoire corrigée : aucun code, rien qu'un test
            # puisse prouver (B-0359).
            r.avertir("tests.regression", trad("{sha} « {sujet} » : correctif qui ne touche que la mémoire : "
                                               "non jugé", sha=sha[:10], sujet=sujet))
            continue
        hors = hors_de_tout_adaptateur(ctx.projet, touches)
        if hors and all(f.startswith(memoire) or est_documentation(f) for f in hors):
            # La documentation, et la mémoire qui l'accompagne : rien qu'un
            # test prouverait (B-0373, D-0235).
            r.avertir("tests.regression", trad("{sha} « {sujet} » : correctif qui ne touche que la documentation "
                                               "et la mémoire : non jugé", sha=sha[:10], sujet=sujet))
            continue
        if hors:
            # Aucun adaptateur ne juge ses fichiers : aucun test ne peut le
            # prouver ici. Une demande validée qui le nomme l'admet (D-0088).
            admise = _admis_par(ctx, sha)
            if admise:
                r.avertir("tests.regression", trad("{sha} « {sujet} » : correctif hors de tout adaptateur, admis "
                                                   "sans test par {id}, une demande validée qui nomme ce commit",
                                                   sha=sha[:10], sujet=sujet, id=admise))
            else:
                r.erreur("tests.regression", trad(REFUS_HORS_ADAPTATEUR, sha=sha[:10], sujet=sujet,
                                                  liste=", ".join(hors[:5]) + (" …" if len(hors) > 5 else "")))
            continue
        tests = [t for t in outils.filtrer(touches, motifs) if outils.lire_a(ctx.racine, sha, t) is not None]
        if tests:
            fichiers = {t: outils.lire_a(ctx.racine, sha, t) or "" for t in tests}
            commande = commande_regression(cap, tests)
        else:
            # Un test écrit dans le module du code :
            # sur le parent, le seul changement de ses fonctions de test.
            fichiers, noms = tests_du_module(ctx, parent, sha, [t for t in touches if t not in tests])
            commande = cap["module_command"].replace("{names}", " ".join(noms)) \
                if noms and "module_command" in cap else None
        if commande is None:
            ailleurs = trad(" ; ni test changé dans un module de code") if "module_command" in cap else ""
            _refuser_ou_admettre(ctx, r, sha, trad(
                "correctif sans test de régression : {sha} « {sujet} » (aucun fichier de {liste} ajouté ou "
                "modifié{ailleurs})", sha=sha[:10], sujet=sujet, liste=', '.join(motifs), ailleurs=ailleurs),
                trad("lui ajouter un test qui échoue sur le commit d'avant"))
            continue
        try:
            sur_parent = _executer_superpose(ctx, parent, fichiers, commande, cap)
        except subprocess.TimeoutExpired:
            if ctx.echeance is not None:
                r.erreur("tests.regression", trad("{sha} « {sujet} » : pas jugé avant l'envoi, trop long ici ; la CI, "
                                                  "elle, le jugera", sha=sha[:10], sujet=sujet))
                continue
            # Le test ne finit pas sur le parent : il y échoue, et le prouve
            # s'il finit sur le correctif, celui d'une boucle sans fin.
            sur_parent = (HORS_DELAI, "")
        if sur_parent is None:
            _refuser_ou_admettre(ctx, r, sha, trad("{sha} : impossible de préparer le commit parent", sha=sha[:10]),
                                 trad("une fois que `git worktree add` passe ici"))
            continue
        code_parent, sortie = sur_parent
        if ctx.partants is not None and (code_parent == 127 or verification.OUTIL_ABSENT.search(sortie)):
            r.avertir("tests.regression", trad("{sha} « {sujet} » : pas jugé avant l'envoi, l'outil de test manque "
                                               "ici ; la CI, elle, le jugera", sha=sha[:10], sujet=sujet))
            continue
        if code_parent == 0:
            _refuser_ou_admettre(ctx, r, sha, trad(
                "{sha} « {sujet} » : son test passe déjà sur le parent, il ne prouve pas le correctif",
                sha=sha[:10], sujet=sujet), trad("récrire son test pour qu'il échoue sans le correctif"))
            continue
        # Un test qui ne se charge pas sur le parent (une compilation cassée,
        # un import manquant) y échoue pour une autre raison que le défaut
        #.
        chargement = re.search(cap["load_error"], sortie) if cap.get("load_error") else None
        if chargement:
            _refuser_ou_admettre(ctx, r, sha, trad(
                "{sha} « {sujet} » : son test ne se charge pas sur le parent (« {erreur} ») : il y échoue pour une "
                "autre raison que le défaut", sha=sha[:10], sujet=sujet, erreur=chargement.group(0).strip()[:80]),
                trad("n'y laisser que les tests écrits contre ce qui existe déjà sur le parent, et mettre les autres "
                     "dans le commit d'après"))
            continue
        try:
            code = (_executer_superpose(ctx, sha, {}, commande, cap) or (None, ""))[0]
        except subprocess.TimeoutExpired:
            if ctx.echeance is None:
                _refuser_ou_admettre(ctx, r, sha, trad(
                    "{sha} « {sujet} » : son test de régression ne finit pas sur le correctif, dans le délai de "
                    "l'adaptateur ({delai} s)", sha=sha[:10], sujet=sujet, delai=cap.get("timeout", DELAI_D_UN_TEST)),
                    trad("y corriger le code ou le test"))
            # Avant l'envoi, le test échoue déjà sur le parent sans y manquer
            # de se charger : le reste est à la CI.
            continue
        if code != 0:
            _refuser_ou_admettre(ctx, r, sha, trad(
                "{sha} « {sujet} » : son test de régression échoue sur le correctif lui-même", sha=sha[:10],
                sujet=sujet), trad("y corriger le code ou le test"))


# Le délai d'un rejeu quand l'adaptateur n'en dit rien, en secondes ; et le
# code d'une commande qui l'a passé, celui de `timeout`.
DELAI_D_UN_TEST, HORS_DELAI = 1800, 124


def correctifs_de(projet, commits: list[dict]) -> list[dict]:
    """Les correctifs de ces commits, sans les fusions."""
    return [c for c in commits if len(c["parents"]) == 1 and est_correctif(projet, c["message"])]


def _refuser_ou_admettre(ctx, r, sha: str, faute: str, remede: str) -> None:
    """Le refus d'un correctif, avec l'issue qui lui reste (B-0521). Pas
    encore poussé, il se refait. Poussé, un commit de plus n'y change rien,
    le contrôle rejouant chaque correctif de la plage, et le refaire
    demanderait un push forcé : seule une demande validée qui le nomme
    l'admet, quelle que soit la faute (ADR-0182)."""
    admise = _admis_par(ctx, sha)
    if admise:
        r.avertir("tests.regression", trad("{faute} ; admis par {id}, une demande validée qui nomme ce commit",
                                           faute=faute, id=admise))
    elif est_pousse(ctx.racine, sha):
        r.erreur("tests.regression", trad("{faute}. Il est déjà poussé : un commit de plus n'y change rien, et le "
                                          "refaire demanderait un push forcé. L'issue : une demande que l'humain "
                                          "valide, qui nomme le commit {sha} et dit ce qui prouve la correction",
                                          faute=faute, sha=sha[:10]))
    else:
        r.erreur("tests.regression", trad("{faute}. Il n'est pas encore poussé : le refaire avant l'envoi, {remede} "
                                          "(`git commit --amend` si c'est le dernier commit, sinon `git reset --soft "
                                          "{sha}~1`, puis recommiter)", faute=faute, remede=remede, sha=sha[:10]))


def est_pousse(racine: Path, sha: str) -> bool:
    """Une branche distante que ce clone connaît contient-elle ce commit ?"""
    return bool(outils.git(racine, "for-each-ref", "--count=1", "--contains", sha, "refs/remotes", check=False).strip())


# Un correctif qui ne touche aucun fichier qu'un adaptateur juge (D-0088).
REFUS_HORS_ADAPTATEUR = a_traduire(
    "{sha} « {sujet} » : correctif qui ne touche aucun fichier qu'un adaptateur juge ({liste}) : aucun test ne "
    "peut le prouver ici. Trois issues : un adaptateur pour leur langage ; ces fichiers déclarés tiers "
    "(`[thirdparty] paths` des garde-fous, un assouplissement, donc par une demande) ; ou une demande que l'humain "
    "valide, qui nomme ce commit et l'admet sans test")


def hors_de_tout_adaptateur(projet, touches: list[str]) -> list[str]:
    """Les fichiers d'un correctif quand aucun d'eux n'est désigné par un
    adaptateur du projet (ni son code, ni ses sources, ni ses tests) ; une
    liste vide sinon (D-0088). Ceux du dossier du socle, de la mémoire et de
    la documentation viennent en dernier : le message nomme d'abord ce que
    le correctif corrige, que la mémoire accompagne."""
    if not touches or any(projet.designes(a, touches) for a in projet.adaptateurs):
        return []
    memoire = projet.chemins.memoire.rstrip("/") + "/"

    def accompagne(f: str) -> bool:
        return f.startswith((config.DOSSIER + "/", memoire)) or f.endswith(".md")

    return sorted(touches, key=lambda f: (accompagne(f), f))


def est_documentation(chemin: str) -> bool:
    """Un fichier de la documentation du projet, pour `tests.regression` :
    un texte Markdown hors du dossier du socle, que nul test ne prouve
    (B-0373)."""
    return chemin.endswith(".md") and not chemin.startswith(config.DOSSIER + "/")


def corrige_son_code(ctx, parent: str, sha: str) -> bool:
    """Dans un projet à plusieurs adaptateurs, un correctif se prouve dans le
    langage du code qu'il corrige, et dans chacun s'il en corrige plusieurs
    (ADR-0051, point 3) : il concerne l'adaptateur de la vue s'il touche ses
    sources. Un correctif qui ne touche les sources d'aucun revient au
    principal, comme dans un projet à un seul langage."""
    return concerne(ctx.projet, ctx.projet.hors_tiers(outils.fichiers_changes(ctx.racine, parent, sha)))


def concerne(projet, touches: list[str]) -> bool:
    """Les fichiers qu'un correctif touche concernent l'adaptateur de la vue
    s'ils comptent de son code (sa section `[code]`, ses sources hors tests
    à défaut) : un test ajouté dans un autre langage ne fait pas de ce
    langage celui du code corrigé. Un correctif qui ne touche le code
    d'aucun concerne ceux dont il touche les sources, ses tests par exemple,
    sinon le principal."""
    courant = projet.adaptateur_courant
    tous = projet.adaptateurs
    hors = [f"{config.DOSSIER}/**"]

    def code_de(a) -> list[str]:
        chemins, exclus, _ = config_code(projet.pour(a))
        return outils.filtrer(touches, chemins, exclus)

    if any(code_de(a) for a in tous):
        return bool(code_de(courant))
    if any(outils.filtrer(touches, a.donnees.get("sources", []), hors) for a in tous):
        return bool(outils.filtrer(touches, courant.donnees.get("sources", []), hors))
    return courant.chemin == tous[0].chemin


@controle("adaptateur.recouvrement")
def recouvrement(ctx, r):
    """Aucun fichier n'est désigné par deux adaptateurs : chacun est jugé par
    celui dont les motifs le désignent, et par lui seul (ADR-0051, point 2)."""
    tous = ctx.projet.adaptateurs
    if len(tous) < 2:
        return
    par_fichier: dict[str, list[str]] = defaultdict(list)
    for a in tous:
        for f in ctx.projet.designes(a, ctx.fichiers):
            par_fichier[f].append(a.nom)
    doubles: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for f, noms in sorted(par_fichier.items()):
        if len(noms) > 1:
            doubles[tuple(noms)].append(f)
    for noms, fichiers in doubles.items():
        for f in fichiers[:10]:
            r.erreur("adaptateur.recouvrement", trad("désigné par plusieurs adaptateurs ({noms}) : resserrer les "
                                                     "motifs d'une copie, par une demande, pour qu'un seul le "
                                                     "juge", noms=", ".join(noms)), f)
        if len(fichiers) > 10:
            r.erreur("adaptateur.recouvrement", trad("… et {n} autre(s) fichier(s) désigné(s) par {noms}",
                                                     n=len(fichiers) - 10, noms=", ".join(noms)))


def _admis_par(ctx, sha: str) -> str | None:
    """La demande validée dans la plage qui nomme ce correctif par son SHA,
    sept caractères au moins, dans son texte et non dans l'adresse d'un
    lien : l'humain y admet un test dont la preuve dépend de l'environnement
    (D-0047), ou un correctif qu'aucun adaptateur ne juge (D-0088). Un
    permalien porte le SHA du dernier commit poussé : une demande sans
    rapport ne l'admet pas pour autant."""
    for d in ctx.validations:
        texte = re.sub(r"https?://\S+", " ", d.texte)
        if any(sha.startswith(m.group(0)) for m in re.finditer(r"\b[0-9a-f]{7,40}\b", texte)):
            return d.id
    return None


def tests_du_module(ctx, parent: str, sha: str, chemins: list[str]) -> tuple[dict[str, str], list[str]]:
    """Les fichiers de code où le correctif ajoute ou change des fonctions de
    test (Rust les écrit dans le module qu'elles testent) : pour chacun, sa
    version du parent où ne s'applique que ce qui touche les lignes de test,
    et les noms de ces fonctions. Un changement qui touche une ligne de test
    et du code à la fois s'applique en entier : il ne se sépare pas."""
    import difflib

    cfg = cfg_tests(ctx.projet)
    if cfg is None:
        return {}, []
    fichiers, noms = {}, []
    for chemin in outils.filtrer(chemins, cfg.get("paths", []), cfg.get("exclude", [])):
        avant, apres = outils.lire_a(ctx.racine, parent, chemin), outils.lire_a(ctx.racine, sha, chemin)
        if avant is None or apres is None:
            continue
        anciens = {f.nom: (f.attributs, f.corps) for f in tests_lecture.extraire(avant, chemin, cfg) if f.est_test}
        changes = [f.nom for f in tests_lecture.extraire(apres, chemin, cfg)
                   if f.est_test and anciens.get(f.nom) != (f.attributs, f.corps)]
        if not changes:
            continue
        zones = tests_lecture.zones_de_test(apres, chemin, cfg)
        a, b = avant.splitlines(keepends=True), apres.splitlines(keepends=True)
        res = []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            # Une suppression pure est dedans si elle tombe entre deux lignes
            # de la même zone.
            dedans = any(debut < j2 and j1 < fin if j2 > j1 else debut < j1 < fin for debut, fin in zones)
            res += b[j1:j2] if op == "equal" or dedans else a[i1:i2]
        fichiers[chemin] = "".join(res)
        noms += [n for n in changes if n not in noms]
    return fichiers, noms


def commande_regression(cap: dict, tests: list[str]) -> str:
    """Remplit `{files}`, `{stems}` et `{test_args}` (un `test_arg` par
    fichier, où `{file}`, `{stem}`, `{module}` et `{dir}`, son dossier, se
    remplacent ; un même argument ne se répète pas). Les arguments se
    joignent par `test_arg_separator`, une espace sinon : Maven veut une
    virgule dans `-Dtest=`, le filtre de `dotnet test` un `|`."""
    gabarit = cap.get("test_arg", "--test {stem}")
    separateur = cap.get("test_arg_separator", " ")
    args = []
    for t in tests:
        module = t[: -len(Path(t).suffix)].replace("/", ".") if Path(t).suffix else t.replace("/", ".")
        dossier = str(Path(t).parent) if str(Path(t).parent) != "." else ""
        arg = (gabarit.replace("{file}", t).replace("{stem}", Path(t).stem).replace("{module}", module)
               .replace("{dir}", dossier))
        if arg not in args:
            args.append(arg)
    return (
        cap["command"]
        .replace("{files}", " ".join(tests))
        .replace("{stems}", " ".join(Path(t).stem for t in tests))
        .replace("{test_args}", separateur.join(args))
    )


def _lancer_en_groupe(commande: str, dossier: Path, delai: float) -> tuple[int, str]:
    """Le code et la sortie d'une commande du shell ; au-delà du délai, elle
    s'arrête avec tout ce qu'elle a lancé, que le shell seul arrêté laisserait
    tourner, et sa sortie se ferait attendre d'autant."""
    p = subprocess.Popen(commande, shell=True, cwd=dossier, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, text=True, errors="replace", start_new_session=True)
    try:
        sortie, _ = p.communicate(timeout=delai)
    except BaseException:  # le délai, ou l'humain qui interrompt : dans sa session, elle n'en sait rien
        with contextlib.suppress(ProcessLookupError):
            os.killpg(p.pid, signal.SIGKILL)
        with contextlib.suppress(subprocess.TimeoutExpired):
            # Un service qu'elle aurait détaché peut garder le tube ouvert.
            p.communicate(timeout=5)
        raise
    return p.returncode, sortie


def _executer_superpose(ctx, rev: str, fichiers: dict[str, str], commande: str, cap: dict) -> tuple[int, str] | None:
    """Exécute `commande` sur l'arbre de `rev`, où `fichiers` (chemin, texte)
    sont posés par-dessus, dans un worktree jetable. Rend le code de sortie
    et la sortie."""
    atelier = Path(tempfile.mkdtemp(prefix="socle-regression-"))
    arbre = atelier / "arbre"
    try:
        if not outils.git_reussit(ctx.racine, "worktree", "add", "--detach", str(arbre), rev):
            return None
        # Les dépendances installées, que git ignore (`node_modules`, `vendor`) :
        # le worktree les partage avec l'arbre de travail au lieu de les
        # réinstaller (`shared` de la capacité), ou les copie (`copied`) quand
        # leur chargeur résout les liens : l'autoload de Composer chargerait
        # sinon le code de l'arbre de travail, pas celui du parent.
        for d in cap.get("shared", []):
            if (ctx.racine / d).exists() and not (arbre / d).exists():
                (arbre / d).symlink_to(ctx.racine / d, target_is_directory=(ctx.racine / d).is_dir())
        for d in cap.get("copied", []):
            if (ctx.racine / d).is_dir() and not (arbre / d).exists():
                shutil.copytree(ctx.racine / d, arbre / d, symlinks=True)
        for t, contenu in fichiers.items():
            cible = arbre / t
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_text(contenu, encoding="utf-8")
        delai = cap.get("timeout", DELAI_D_UN_TEST)
        if ctx.echeance is not None:
            delai = min(delai, max(ctx.echeance - time.monotonic(), 0.1))
        return _lancer_en_groupe(commande, arbre, delai)
    finally:
        outils.git_reussit(ctx.racine, "worktree", "remove", "--force", str(arbre))
        shutil.rmtree(atelier, ignore_errors=True)


@controle("mutation.couverture", par_adaptateur=True)
def couverture_mutation(ctx, r):
    """Tout module qui porte du code est dans le cliquet de mutation, et le
    cliquet ne nomme que des modules qui existent."""
    cap = ctx.projet.adaptateur.get("capabilities", {}).get("mutation", {})
    if "command" not in cap:
        return  # absence déclarée : `adaptateur.capacites` en répond
    caps = ctx.projet.gf("mutation", "caps", defaut={}) or {}
    porte = re.compile(cap.get("has_code", r"."))
    # `modules_exclude` : ce que l'outil ne mute pas (les tests de Go vivent à
    # côté du code qu'ils testent).
    modules = outils.filtrer(ctx.fichiers, cap.get("modules", []), cap.get("modules_exclude", []))
    for m in modules:
        if m not in caps and porte.search(ctx.lire(m) or ""):
            r.erreur("mutation.couverture", trad("module hors du cliquet de mutation : l'y poser à mesurer "
                                                 '(`"{m}" = { pending = true }` sous `[mutation.caps]` des '
                                                 "garde-fous), puis le mesurer par un balayage (`socle "
                                                 "mutation-run --record`)", m=m), m)
        elif m in caps and caps[m].get("pending"):
            # À mesurer : un avertissement, jusqu'au premier
            # balayage, qui pose le plafond mesuré.
            r.avertir("mutation.couverture", trad("module à mesurer : lancer le balayage de mutation et poser "
                                                  "son plafond (`socle mutation-run --record`), ou recopier "
                                                  "celui du dernier balayage planifié"), m)
    for m in caps:
        if m not in ctx.fichiers:
            r.erreur("mutation.couverture", trad("le cliquet nomme `{m}`, qui n'existe pas", m=m), ctx.projet.chemins.garde_fous)
        elif "reason" not in caps[m] and caps[m].get("max", 0) > 0:
            r.erreur("mutation.couverture", trad("plafond non nul sans raison écrite pour `{m}`", m=m), ctx.projet.chemins.garde_fous)


@controle("mutation.vivante", etages=("ci",))
def vivante(ctx, r):
    """Le balayage de mutation planifié tourne encore. GitHub endort les
    workflows planifiés d'un dépôt public après soixante jours sans activité,
    et le verdict ne peut pas signaler sa propre absence : ce contrôle tourne
    à chaque push, quand le code bouge."""
    from socle import mutation

    niveau, message, flux, _ = mutation.etat_du_balayage(ctx.projet, ctx.fichiers, ctx.lire)
    if niveau == "erreur":
        r.erreur("mutation.vivante", message, flux)
    elif niveau == "avertir":
        r.avertir("mutation.vivante", message, flux)
    elif niveau == "indisponible":
        r.indisponible("mutation.vivante", message)
