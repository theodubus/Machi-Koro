"""Ligne de commande du socle : `python3 .socle/socle <commande>`.

Les commandes portent des noms anglais (identifiants), leurs messages sont en
français. Toute commande de contrôle rend un code de sortie : 0 si tout passe.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

from socle import VERSION, config, hooks, language as langue, messages, utils as outils
from socle.messages import a_traduire, trad

# La marge que `socle new journal` garde à l'entrée qu'il pose, pour qu'elle
# tienne une fois remplie : le budget d'une entrée du backlog (T-0244). Plus
# petite, le refus de budget tombait après coup, sur l'entrée écrite.
MARGE_JOURNAL = 8000


def _projet(args) -> config.Projet:
    """Le projet ; ses messages, dès lors, dans la langue de sa mémoire."""
    projet = config.Projet.charger(Path(args.root) if getattr(args, "root", None) else None)
    messages.choisir(langue.du_projet(projet))
    return projet


def _base(projet: config.Projet, valeur: str | None) -> str | None:
    """La base demandée, ou le point de divergence avec la branche par défaut.
    Une base nulle (`0000…`, premier push d'une branche) retombe sur celui-ci."""
    if valeur and set(valeur) != {"0"} and outils.rev_existe(projet.racine, valeur):
        return outils.resoudre(projet.racine, valeur)
    if valeur and set(valeur) != {"0"}:
        print(trad("!! base « {valeur} » introuvable — repli sur la branche par défaut", valeur=valeur), file=sys.stderr)
    return outils.base_de_travail(projet.racine)


# --------------------------------------------------------------------------


def cmd_state(args) -> int:
    from socle import state as etat

    print(etat.calculer(_projet(args), contenus=not args.short))
    return 0


def cmd_roadmap(args) -> int:
    from socle import roadmap as suite

    print(suite.rendre(_projet(args), format_=args.format, tout=args.all).rstrip("\n"))
    return 0


def cmd_consumption(args) -> int:
    """Ce qu'une session de Claude Code a coûté, lu dans ses transcriptions :
    celles du dossier donné, ou de celui que Claude Code tient pour le
    projet."""
    from socle import consumption as consommation

    dossier = args.folder or consommation.dossier_de_claude_code(_projet(args).racine)
    poids = consommation.Poids(args.weight_input, args.weight_write_5m, args.weight_write_1h, args.weight_read,
                               args.weight_output)
    texte = consommation.mesurer(dossier, args.session, set(args.day) if args.day else None, args.until,
                                 args.point, args.control, poids, args.bytes_per_token)
    if texte is None:
        print(trad("aucune transcription de Claude Code dans {dossier} : donner le dossier des transcriptions en "
                   "argument", dossier=dossier), file=sys.stderr)
        return 1
    print(texte)
    return 0


def cmd_check(args) -> int:
    from socle import context as contexte

    projet = _projet(args)
    base = _base(projet, args.base)
    ctx = contexte.Contexte(projet, etage=args.stage, base=base, tete=args.rev, rapide=args.fast)
    ids = [i.strip() for i in args.only.split(",")] if args.only else None
    rapport = contexte.executer(ctx, ids)
    titre = trad("socle {version} — contrôles, étage {etage}", version=VERSION, etage=args.stage) + (
        f", base {base[:10]}" if base else trad(", sans base"))
    # En bref, les constats d'une même cause se disent une fois : l'audit de
    # l'installeur imprimait une ligne par fichier protégé (ADR-0189).
    court = getattr(args, "court", False)
    rapport.afficher(titre, court=court, regrouper=court)
    return 0 if rapport.reussi else 1


def cmd_verify(args) -> int:
    from socle import context as contexte, verification
    from socle.report import Rapport

    projet = _projet(args)
    base = _base(projet, args.base)
    rapport = Rapport()
    if args.fast:
        verification.etapes_rapides(projet, rapport, flux=sys.stderr, refaire=args.refaire)
    else:
        verification.executer_etapes(projet, False, rapport, flux=sys.stderr)
    etage = "git" if args.fast else "ci"
    rapport.fusionner(contexte.executer(contexte.Contexte(projet, etage=etage, base=base, rapide=args.fast)))
    if args.fast:
        # La plage que le hook avant push jugera, depuis la branche distante,
        # sur l'arbre, sans redire ce qui est déjà dit (B-0407) ; même
        # partie de la base de travail, l'étage de la CI y juge ce que
        # l'étage git ne lance pas (ADR-0135).
        from socle import hooks

        for constat in hooks.plage_poussee(projet, hooks.push_de_la_branche(projet, None), arbre=True).constats:
            if constat not in rapport.constats:
                rapport.constats.append(constat)
    titre = (trad("socle {version} — vérification rapide", version=VERSION) if args.fast
             else trad("socle {version} — vérification complète", version=VERSION))
    rapport.afficher(titre + (f", base {base[:10]}" if base else ""))
    return 0 if rapport.reussi else 1


def _branche_par_defaut_en_ci(racine: Path) -> str | None:
    """Le nom de la branche par défaut : celui que donne l'événement de
    GitHub, qu'un clone de la CI n'a pas toujours, sinon celui que lit git."""
    return outils.branche_de_l_evenement() or (outils.branche_par_defaut(racine) or "").removeprefix("origin/") or None


def autotest_a_jouer(projet: config.Projet, base: str | None) -> bool:
    """Vrai quand `socle ci` joue l'auto-test (B-0508). Son verdict ne dépend
    que du moteur, de Python et de git, jamais du projet : un projet le
    rejoue quand le moteur, son verrou ou le workflow du socle a changé
    depuis la base, et sur la branche par défaut ou une étiquette, où se voit
    une image de CI qui a changé. Le mode amont, qui fabrique le moteur, le
    joue toujours ; de même sans base, ou sans branche connue."""
    from socle import installer as installeur

    if projet.mode == config.MODE_AMONT or base is None:
        return True
    courante = outils.branche_courante(projet.racine)
    ref = os.environ.get("GITHUB_REF") or (f"refs/heads/{courante}" if courante else None)
    defaut = _branche_par_defaut_en_ci(projet.racine)
    if ref is None or defaut is None or ref.startswith("refs/tags/") or ref == f"refs/heads/{defaut}":
        return True
    motifs = [f"{projet.dossier_moteur}/**", projet.chemins.lock, installeur.CI_DU_SOCLE]
    return bool(outils.filtrer(outils.fichiers_changes(projet.racine, base), motifs))


def cmd_ci(args) -> int:
    from socle import selftest as autotest, context as contexte, verification
    from socle.report import Rapport

    projet = _projet(args)
    base = _base(projet, args.base)
    rapport = Rapport()
    if getattr(args, "copy", False):
        return _ci_de_la_copie(projet, base)
    jouer = not args.no_selftest and autotest_a_jouer(projet, base)
    # L'auto-test tourne une fois, ici, pas aussi dans la suite de tests du
    # projet qui le contient : il y coûterait une seconde fois.
    if jouer:
        os.environ[autotest.ENSUITE] = "1"
    try:
        verification.executer_etapes(projet, False, rapport, flux=sys.stderr)
    finally:
        os.environ.pop(autotest.ENSUITE, None)
    rapport.fusionner(contexte.executer(contexte.Contexte(projet, etage="ci", base=base)))
    if jouer:
        rapport.fusionner(autotest.executer(projet, bavard=False))
    elif not args.no_selftest:
        print(trad("auto-test du socle non joué : ni le moteur, ni son verrou, ni le workflow du socle n'ont changé "
                   "depuis la base ; il se joue sur la branche par défaut, et par `socle selftest`"), flush=True)
    rapport.afficher(f"socle {VERSION} — CI" + (f", base {base[:10]}" if base else trad(", sans base")))
    return 0 if rapport.reussi else 1


def _ci_de_la_copie(projet: config.Projet, base: str | None) -> int:
    """`socle ci --copy`, la moitié privée de la CI d'un projet à copie
    publique (ADR-0181) : les contrôles, puis l'envoi de la copie. La clé sort
    de l'environnement d'abord : les tests d'un correctif, que rejoue
    `tests.regression`, n'ont pas à la voir."""
    from socle import context as contexte, public_copy as copie

    cle = os.environ.pop(copie.CLE, "")
    rapport = contexte.executer(contexte.Contexte(projet, etage="ci", base=base))
    defaut = _branche_par_defaut_en_ci(projet.racine)
    copie.envoi_en_ci(projet, rapport, cle, principale=os.environ.get("GITHUB_REF") == f"refs/heads/{defaut}")
    rapport.afficher(trad("socle {version} — CI, contrôles et copie publique", version=VERSION)
                     + (f", base {base[:10]}" if base else trad(", sans base")))
    return 0 if rapport.reussi else 1


# L'attente la plus longue de `socle public-copy result --wait`, en secondes :
# une épreuve plus longue se redemande.
ATTENTE_DU_VERDICT = 5400


def cmd_copie_publique(args) -> int:
    """`socle public-copy` : `files`, ce qui part ; `result`, le verdict des
    deux moitiés de la CI d'un commit ; `run` et `report`, dans la CI de la
    copie, l'épreuve et son verdict."""
    from socle import links as liens, public_copy as copie

    projet = _projet(args)
    if args.language:
        messages.choisir(args.language)
    temporaire = Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir())
    note = temporaire / "socle-selftest"
    if args.action == "run":
        return copie.eprouver(projet, note)
    if args.action == "report":
        print(copie.rendre_verdict(projet, args.status, temporaire / "socle.log", note))
        return 0
    if not copie.declaree(projet):
        print(trad("ce projet n'a pas de copie publique : sa politique n'a pas de section `[public_copy]`"),
              file=sys.stderr)
        return 2
    if args.action == "files":
        return _ce_qui_part(projet)
    sha = liens.commit_pousse(projet.racine) if not args.commit else outils.git(
        projet.racine, "rev-parse", "--verify", "--quiet", f"{args.commit}^{{commit}}", check=False).strip()
    if not sha:
        print(trad("commit introuvable : {commit}", commit=args.commit or "HEAD"), file=sys.stderr)
        return 2
    verdict = copie.resultat(projet, sha, ATTENTE_DU_VERDICT if args.wait else 0)
    mots = {copie.PASSE: trad("CI VERTE"), copie.ECHOUE: trad("CI ROUGE"), copie.EN_COURS: trad("CI en cours")}
    print(f"{mots.get(verdict.etat, trad('CI sans verdict'))} — {sha[:10]}")
    print("\n".join(f"  {l}".rstrip() for bloc in verdict.lignes for l in bloc.splitlines() or [""]))
    return copie.CODES[verdict.etat]


def _ce_qui_part(projet: config.Projet) -> int:
    """Les fichiers du dernier commit qui partent dans la copie, avec la
    politique de l'arbre de travail : la liste se montre à l'humain avant
    qu'il ne l'approuve. Ce qui l'empêcherait de partir se dit à la suite."""
    from socle import public_copy as copie

    courants = outils.fichiers_courants(projet.racine)
    fautes = copie.fautes(projet, courants)
    tous = copie.partent(projet)
    siens = [c for c in tous if not copie.accompagne(projet, c)]
    print(trad("{n} fichier(s) du projet partent dans {depot}, avec le moteur du socle et les adaptateurs :",
               n=len(siens), depot=copie.depot(projet) or "?"))
    print("\n".join(f"  {c}" for c in siens))
    for motif in copie.motifs(projet):
        if not outils.filtrer(siens, [motif]):
            print("\n" + trad("Le motif « {motif} » ne désigne aucun fichier.", motif=motif))
    # Un test que nul adaptateur ne désigne (du C++ sous l'adaptateur Python)
    # manquerait à la copie, et sa CI serait verte sans lui.
    print("\n" + trad("Les adaptateurs désignent {n} fichier(s) de tests, qui doivent tous partir. Un test qu'ils ne "
                      "connaissent pas, d'un autre langage par exemple, manquerait ici sans qu'aucun contrôle ne le "
                      "dise : chercher dans cette liste chaque test que la CI doit lancer.",
                      n=len(projet.fichiers_de_tests(projet.hors_tiers(courants)))))
    maux = [*fautes, *(f"{c} : {f}" for c, f in copie.fuites(projet))]
    if maux:
        print("\n" + trad("Rien ne partirait tant que :") + "\n" + "\n".join(f"  !! {m}" for m in maux))
    attend = copie.accord_manquant(projet, None)
    if attend:
        print("\n" + trad("Rien ne part avant l'accord de l'humain : {attend}", attend=attend))
    return 1 if maux else 0


def cmd_hook(args) -> int:
    from socle import hooks

    projet = _projet(args)
    evt = args.event
    if evt.startswith("git-"):
        outils.isoler_du_hook(projet.racine)
    if evt == "session-start":
        return hooks.session_start(projet, hooks.lire_entree())
    if evt == "pre-tool-use":
        return hooks.pre_tool_use(projet, hooks.lire_entree())
    if evt == "stop":
        return hooks.stop(projet, hooks.lire_entree())
    if evt == "git-pre-commit":
        return hooks.git_pre_commit(projet)
    if evt == "git-prepare-commit-msg":
        return hooks.git_prepare_commit_msg(projet, *args.rest[:2])
    if evt == "git-pre-push":
        return hooks.git_pre_push(projet)
    if evt == "git-commit-msg":
        return hooks.git_commit_msg(projet, *args.rest[:1])
    print(trad("hook inconnu : {evt}", evt=evt), file=sys.stderr)
    return 2


def cmd_next_id(args) -> int:
    from socle import memory as memoire

    projet = _projet(args)
    mem = memoire.Memoire.charger(projet.racine)
    type_ = TYPES_CLI[args.type]
    print(mem.prochain_id(type_, date=date.today().isoformat()))
    return 0


# Les quatre formes du backlog ont chacune leur commande (ADR-0083) ;
# `backlog` n'en est plus une.
TYPES_CLI = {"fact": "F", "need": "B", "defect": "B", "task": "T", "batch": "L", "milestone": "JA", "adr": "ADR", "journal": "J",
             "request": "D", "directive": "C"}


def cmd_new(args) -> int:
    from socle import memory as memoire

    projet = _projet(args)
    racine = projet.racine
    mem = memoire.Memoire.charger(racine)
    type_ = TYPES_CLI[args.type]
    jour = date.today().isoformat()
    questions = getattr(args, "questions", False)
    if questions and type_ != "D":
        print(trad("`--questions` ne vaut que pour une demande (`request`)"), file=sys.stderr)
        return 2
    empreintes = None
    depuis = getattr(args, "from_ref", None)
    if depuis is not None and not getattr(args, "protected", False):
        print(trad("`--from` ne vaut qu'avec `--protected` : il dit d'où viennent les fichiers protégés à approuver"),
              file=sys.stderr)
        return 2
    if getattr(args, "protected", False):
        if type_ != "D":
            print(trad("`--protected` ne vaut que pour une demande (`request`)"), file=sys.stderr)
            return 2
        # B-0434 : la demande qui approuve une mise à jour reçoit ses lignes
        # d'empreinte, sans recopie à la main ; sans fichier à approuver,
        # rien ne s'écrit.
        if depuis is not None:
            empreintes, refus = lignes_d_empreinte_a(projet, depuis)
            if refus:
                print(refus, file=sys.stderr)
                return 2
        else:
            empreintes = lignes_d_empreinte(projet)
        if not empreintes:
            print(trad("refus : `--protected` sans fichier protégé à approuver : aucun n'a changé depuis le dernier "
                       "commit sans validation ni demande en attente"), file=sys.stderr)
            return 2
    besoin, tache = getattr(args, "need", None), getattr(args, "task", None)
    if (besoin is not None) != (type_ == "T"):
        print(trad("une tâche nomme son besoin : `socle new task \"…\" --need B-NNNN`, et `--need` ne vaut "
                   "que pour elle"), file=sys.stderr)
        return 2
    if tache is not None and type_ != "B":
        print(trad("`--task` ne vaut que pour un besoin (`need`) : il crée le besoin et sa tâche"), file=sys.stderr)
        return 2
    if besoin is not None:
        cible = mem.entree(besoin)
        if cible is None or not memoire.est_besoin(cible) or cible.statut in memoire.BACKLOG_CLOS:
            print(trad("`--need {besoin}` : aucun besoin ouvert de ce nom ; une tâche nomme le besoin ouvert "
                       "qu'elle sert", besoin=besoin), file=sys.stderr)
            return 2
    # Un besoin naît rangé (ADR-0118) : dans un jalon ouvert, ou en réserve
    # avec sa raison. Tout refus vient avant la moindre écriture.
    jalon, raison = getattr(args, "milestone", None), getattr(args, "reserve", None)
    # Un défaut du socle vu dans ce projet : un besoin que l'humain envoie,
    # ni découpé ni rangé (ADR-0192).
    defaut = args.type == "defect"
    if defaut:
        from socle import defects as defauts

        if tache is not None or jalon is not None or raison is not None:
            print(trad("`socle new defect` ne prend ni `--task`, ni `--milestone`, ni `--reserve` : l'humain l'envoie, le "
                       "projet ne le mène pas"), file=sys.stderr)
            return 2
        if defauts.recoit(projet):
            print(trad("refus : ce dépôt est celui du socle, un défaut du socle y est un besoin : `socle new need`"),
                  file=sys.stderr)
            return 2
    if (jalon is not None or raison is not None) and type_ != "B":
        print(trad("`--milestone` et `--reserve` ne valent que pour un besoin (`need`) : ils le rangent"),
              file=sys.stderr)
        return 2
    cible_jalon = mem.entree(jalon) if jalon is not None else None
    if jalon is not None and (cible_jalon is None or not memoire.est_jalon(cible_jalon) or cible_jalon.archivee
                              or not cible_jalon.meta
                              or memoire.couche_attendue(cible_jalon.fichier) != "backlog"
                              or cible_jalon.statut in memoire.BACKLOG_CLOS):
        print(trad("`--milestone {jalon}` : aucun jalon ouvert de ce nom ; un besoin rejoint un jalon ouvert",
                   jalon=jalon), file=sys.stderr)
        return 2
    if raison is not None:
        raison = " ".join(raison.split())
        if not raison or "·" in raison:
            print(trad("`--reserve` : une raison, non vide et sans « · », qui dit pourquoi le besoin attend hors "
                       "des jalons"), file=sys.stderr)
            return 2
    from socle import identifiers as identifiants

    # Ceux que les branches distantes ont déjà pris aussi.
    ident = mem.prochain_id(type_, date=jour, pris_ailleurs=identifiants.pris_ailleurs(racine, type_))
    titre = args.title
    zone = "publique"
    ch = projet.chemins
    # La langue de la mémoire du projet : les mots-clés et les
    # gabarits s'écrivent dans la sienne.
    lg = langue.du_projet(projet)
    squelette = langue.SQUELETTE_DEFAUT[lg] if defaut else langue.SQUELETTES[lg].get(type_, "")
    # Ce qui s'affiche avant l'identifiant, imprimé une fois l'entrée
    # écrite : une sortie coupée (`| head -1`) ne l'empêche plus.
    index, ensuite, rangement = "", "", ""
    if type_ == "F":
        chemin = racine / ch.canonique
        _ajouter(chemin, f"\n## {ident} — {titre}\n\n{squelette}\n", langue.entete_fichier("canonique", zone, lg))
    elif type_ == "C":
        # Une consigne de l'humain : sa ligne de résumé en titre, sa source et
        # son texte exact, mot pour mot, à remplir.
        chemin = racine / ch.consignes
        _ajouter(chemin, f"\n## {ident} — {titre}\n\n{squelette.format(date=jour)}\n",
                 langue.entete_fichier("consignes", zone, lg))
    elif type_ in memoire.BACKLOG:
        # Le backlog s'affiche avec l'entrée ajoutée : un doublon se voit ici.
        # L'empreinte citée est celle du dernier commit (ADR-0116), qu'un
        # statut changé avant le commit ne périme pas.
        citable = memoire_citable(mem)
        index = _texte_index(mem, "backlog", citable)
        lu = memoire.empreinte_index(citable, "backlog")
        chemin = _poser_backlog(racine / ch.backlog, zone, lg, ident, titre, squelette, lu, besoin)
        if type_ == "B" and not defaut:
            rangement = _ranger_besoin(mem, lg, ident, chemin, cible_jalon, raison)
        if tache is not None:
            # Le besoin et sa tâche quand la correction est évidente : tous
            # deux citent le même index.
            apres = memoire.Memoire.charger(racine)
            ident_t = apres.prochain_id("T", pris_ailleurs=identifiants.pris_ailleurs(racine, "T"))
            chemin_t = _poser_backlog(racine / ch.backlog, zone, lg, ident_t, tache, langue.SQUELETTES[lg]["T"],
                                      lu, ident)
            ensuite = f"{ident_t}\t{chemin_t.relative_to(racine)}"
    elif type_ == "J":
        bloc = f"\n## {ident} — {titre}\n\n{squelette}\n"
        dossier = racine / ch.journal
        # Le squelette grandira : de la marge, pour que l'entrée remplie tienne.
        chemin = memoire.fichier_journal(dossier, jour[:7], projet.budget_octets(f"{ch.journal}/{jour[:7]}.md"),
                                         len(bloc.encode("utf-8")) + MARGE_JOURNAL)
        if not chemin.is_file():
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(f"{langue.entete_fichier('journal', zone, lg)}\n"
                              f"# {langue.mot(langue.TEXTES, 'titre-journal', lg)} — {jour[:7]}\n", encoding="utf-8")
        _ajouter(chemin, bloc)
    elif type_ == "ADR":
        # Les décisions s'affichent avec celle qu'on ajoute : on ne rouvre pas
        # une décision prise sans fait nouveau.
        citable = memoire_citable(mem)
        index = _texte_index(mem, "decisions", citable)
        chemin = racine / ch.decisions / f"{ident}-{memoire.nom_de_fichier(titre)}.md"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        bloc = squelette.format(date=jour, lu=memoire.empreinte_index(citable, "decisions"))
        chemin.write_text(f"{langue.entete_fichier('decisions', zone, lg)}\n# {ident} — {titre}\n\n{bloc}\n",
                          encoding="utf-8")
    else:
        from socle.templates import gabarit

        chemin = racine / ch.demandes / f"{ident}-{memoire.nom_de_fichier(titre)}.md"
        chemin.parent.mkdir(parents=True, exist_ok=True)
        # Des questions de cadrage (D-0067) : ouvertes, sur le modèle des
        # questions de départ, quand l'intention de l'humain manque.
        texte = gabarit("questions.md" if questions else "request.md", lg).format(id=ident, titre=titre, date=jour)
        if empreintes:
            titre_section = f"## {langue.mot(langue.SECTIONS, 'elements-cites', lg)}\n\n"
            texte = texte.replace(titre_section, titre_section + "\n".join(empreintes) + "\n\n", 1)
        entete = texte.split("\n", 1)[0]
        chemin.write_text(texte.replace(entete, langue.entete_fichier("demandes", zone, lg), 1), encoding="utf-8")
    if index:
        print(index)
    print(f"{ident}\t{chemin.relative_to(racine)}")
    if ensuite:
        print(ensuite)
    if rangement:
        print(rangement)
    if type_ == "D":
        # Le contrat, avant qu'elle soit écrite et non au refus du lint ;
        # après l'identifiant, que la première ligne garde (ADR-0058).
        from socle import requests as demandes

        print(demandes.contrat(projet, str(Path(ch.demandes) / chemin.name), questions=questions))
    return 0


def _poser_backlog(dossier: Path, zone: str, lg: str, ident: str, titre: str, squelette: str, lu: str,
                   besoin: str | None) -> Path:
    """Une entrée du backlog dans son propre fichier, comme une décision."""
    from socle import memory as memoire

    chemin = dossier / f"{ident}-{memoire.nom_de_fichier(titre)}.md"
    bloc = squelette.format(lu=lu, besoin=besoin or "", version=VERSION)
    outils.ecrire(chemin, f"{langue.entete_fichier('backlog', zone, lg)}\n# {ident} — {titre}\n\n{bloc}\n")
    return chemin


def _ranger_besoin(mem, lg: str, ident: str, chemin: Path, jalon, raison: str | None) -> str:
    """Range le besoin neuf `ident` (ADR-0118) : à la fin de l'`après` du
    jalon ouvert `jalon`, ou en réserve, sa raison et son tri (le plus haut
    lot) sur sa ligne de métadonnées. Rend la ligne à imprimer :
    ce qui est fait ; sans l'un ni l'autre, quand un jalon est ouvert,
    comment le ranger ; sinon, rien."""
    from socle import memory as memoire, migration

    if jalon is not None:
        source = mem.racine / jalon.fichier
        texte = source.read_text(encoding="utf-8")
        deja = jalon.meta.get("apres", "").strip()
        if "apres" in jalon.meta:
            texte = migration._remeta(texte, remplacer={"apres": f"{deja}, {ident}" if deja else ident})
        else:
            texte = migration._remeta(texte, ajouter=[f"{langue.mot(langue.CHAMPS, 'apres', lg)} : {ident}"])
        source.write_text(texte, encoding="utf-8")
        return trad("`{id}` rangé dans le jalon `{jalon}`, à la fin de son `après`", id=ident, jalon=jalon.id)
    if raison is not None:
        tri = memoire.tri_a_ecrire(mem)
        champs = [f"{langue.mot(langue.CHAMPS, 'reserve', lg)} : {raison}"]
        if tri:
            champs.append(f"{langue.mot(langue.CHAMPS, 'trie', lg)} : {tri}")
        chemin.write_text(migration._remeta(chemin.read_text(encoding="utf-8"), ajouter=champs), encoding="utf-8")
        return trad("`{id}` en réserve : {champs}", id=ident, champs=" · ".join(champs))
    g = memoire.Graphe(mem)
    if not memoire.jalons_ouverts(g):
        return ""
    return trad("`{id}` n'a pas de place, que le commit exige : {ranger} ; à la création, `--milestone JA-NNNN` ou "
                "`--reserve \"<raison>\"` le font", id=ident, ranger=memoire.comment_ranger(g))


def _ajouter(chemin: Path, bloc: str, entete: str | None = None):
    """Ajoute une entrée au fichier ; un fichier neuf reçoit d'abord son
    en-tête."""
    if chemin.is_file():
        texte = chemin.read_text(encoding="utf-8")
    else:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        texte = f"{entete}\n" if entete else ""
    chemin.write_text(texte.rstrip("\n") + "\n" + bloc, encoding="utf-8")


def cmd_show(args) -> int:
    """Une entrée de mémoire par son identifiant, où qu'elle soit (archivée
    comprise) ; pour une demande, sa réponse aussi."""
    from socle import requests as demandes, memory as memoire

    projet = _projet(args)
    mem = memoire.Memoire.charger(projet.racine)
    code = 0
    if args.index:
        page = getattr(args, "page", 1)
        texte = _texte_index(mem, args.index, page=page)
        if texte is None:
            print(trad("`--page {page}` : l'index `{index}` n'a pas cette page", page=page, index=args.index),
                  file=sys.stderr)
            return 2
        print(texte)
    for ident in args.ids:
        e = mem.entree(ident)
        if e is None and mem.resoudre(ident) is not None:
            # Un ancien numéro (ADR-0083) : l'entrée qui le porte désormais.
            e = mem.resoudre(ident)
            print(trad("{ancien} est l'ancien numéro de {ident}", ancien=ident, ident=e.id))
            ident = e.id
        if e is None:
            print(trad("{ident} : aucune entrée de ce nom dans la mémoire", ident=ident), file=sys.stderr)
            code = 1
            continue
        lieu = f"{e.fichier}:{e.ligne}" + (trad(", archivée dans {parent}", parent=e.parent) if e.parent else "")
        # L'empreinte s'imprime avec le texte : la citer (`ID@empreinte`)
        # montre qu'on a lu cette version-là.
        print(f"--- {ident}@{memoire.empreinte_entree(e)} ({lieu}) ---")
        print(e.texte)
        if memoire.ref_ce_commit(e):
            from socle import archive as archivage

            commit = archivage.commit_qui_clot(projet.racine, e)
            print(trad("\n--- ref « {mot} » : {commit} ---", mot=memoire.ref_ce_commit(e),
                       commit=commit or trad("pas encore commité, le commit à venir")))
        if e.type == "D":
            d = next((d for d in demandes.toutes(projet.racine) if d.id == ident), None)
            if d and d.chemin_reponse:
                print(trad("\n--- réponse ({chemin}) : {statut} ---", chemin=d.chemin_reponse, statut=d.statut_affiche))
                print((projet.racine / d.chemin_reponse).read_text(encoding="utf-8").rstrip())
            elif d:
                print(f"\n--- {d.statut_affiche} ---")
    return code


def cmd_prive(args) -> int:
    """`socle private term <terme>` : un terme de plus dans la liste des
    termes privés, que rien de ce qui peut devenir public ne contient."""
    from socle import private as prive

    projet = _projet(args)
    ajoute = prive.ajouter_terme(projet.racine, " ".join(args.terme))
    print(trad("terme ajouté à `{chemin}`", chemin=projet.chemins.termes) if ajoute else
          trad("terme déjà dans `{chemin}`", chemin=projet.chemins.termes))
    return 0


def cmd_defects(args) -> int:
    """Les défauts du socle vus dans ce projet : le lien d'issue déjà remplie
    à donner à l'humain ; `--sent` clôt ceux qu'il dit avoir envoyés."""
    from socle import defects as defauts

    projet = _projet(args)
    return defauts.envoyes(projet, args.sent) if args.sent else defauts.donner(projet)


def cmd_url(args) -> int:
    """Le permalien d'un fichier ou d'une entrée, à donner à l'humain : il
    lit sur GitHub, pas dans le conteneur de l'agent."""
    from socle import links as liens

    projet = _projet(args)
    code = 0
    donner = liens.page_de_modification if getattr(args, "edit", False) else liens.lien
    for cible in args.cibles:
        url, avertissement = donner(projet, cible)
        if avertissement:
            print(f"{cible} : {avertissement}", file=sys.stderr)
        if url is None:
            code = 1
            continue
        print(f"[{cible}]({url})")
    return code


def cmd_direction(args) -> int:
    """Le dossier de la revue de cap (B-0466) : ce que reçoit le relecteur,
    qui n'a pas la conversation. Le moteur ne le lance pas : le skill
    `socle-direction-review` dit comment."""
    from socle import direction

    print(direction.dossier(_projet(args)), end="")
    return 0


def cmd_review(args) -> int:
    """Le dossier de la revue adversariale d'un lot (ADR-0042) : ce que
    reçoit le relecteur, qui n'a pas la conversation. Avec `--request`, celui
    de la relecture à froid d'une demande (ADR-0046). Le moteur ne lance pas
    le lecteur : les skills `socle-review` et `socle-request` disent comment."""
    from socle import review as revue

    demande = getattr(args, "request", None)
    if demande:
        texte = revue.dossier_demande(_projet(args), demande)
        if texte is None:
            print(trad("aucune demande {id}", id=demande), file=sys.stderr)
            return 2
        print(texte, end="")
        return 0
    try:
        texte, note = revue.relire(_projet(args), args.base, args.max_bytes, getattr(args, "since", None),
                                   getattr(args, "batch", None), court=getattr(args, "short", False))
    except (revue.ReferenceRefusee, revue.PasseRefusee, revue.CourtRefuse) as refus:
        # Une référence qui ne mesure pas le lot (ADR-0081) : un dossier vide
        # ou étranger, qu'un relecteur jugerait sans constat, ne part pas. Une
        # passe que l'historique du lot refuse (ADR-0084) non plus, ni le
        # dossier court d'un lot qui touche un garde-fou (B-0288).
        print(refus, file=sys.stderr, end="" if str(refus).endswith("\n") else "\n")
        return 2
    print(texte, end="")
    if note:
        print(note, file=sys.stderr)
    return 0


def memoire_citable(mem):
    """La mémoire dont l'index se cite (ADR-0116) : celle du dernier commit,
    la base du travail ou un commit de sa plage, que `memoire.lectures`
    accepte quoi que l'arbre change avant le commit suivant ; sans base de
    travail (sans commit, ou sans branche par défaut), l'arbre, la seule
    version que le hook de l'agent juge alors."""
    from socle import memory as memoire

    if mem.rev is not None or outils.base_de_travail(mem.racine) is None:
        return mem
    return memoire.Memoire.charger(mem.racine, "HEAD")


def _texte_index(mem, index: str, citable=None, page: int = 1) -> str | None:
    """Une page de l'index de l'arbre, où un doublon du tour se voit, sous
    l'empreinte à citer, celle du dernier commit (ADR-0116) ; ce qu'elle ne
    montre pas se dit, avec la commande qui le rend (ADR-0196). `None` quand
    l'index n'a pas cette page."""
    from socle import memory as memoire

    pages, coupes = memoire.pages_index(mem, index)
    if not 1 <= page <= len(pages):
        return None
    lignes = pages[page - 1]
    h = memoire.empreinte_index(citable if citable is not None else memoire_citable(mem), index)
    if h == memoire.empreinte_index(mem, index):
        entete = trad("--- index {index}@{empreinte} — à citer `lu : {index}@…` ---", index=index, empreinte=h)
    else:
        entete = trad("--- index {index}@{empreinte}, celui du dernier commit — à citer `lu : {index}@…` ; "
                      "les lignes sont celles de l'arbre ---", index=index, empreinte=h)
    res = [entete, *(lignes or [trad("(vide)")])]
    if coupes:
        res.append(trad("!! titres coupés à {n} octets ; un titre entier : `python3 .socle/socle show <ID>`",
                        n=memoire.TITRE_INDEX))
    if page < len(pages):
        res.append(trad("!! page {page} sur {total} ; la suite, à lire avant de s'appuyer sur l'index : `python3 "
                        ".socle/socle show --index {index} --page {suivante}`", page=page, total=len(pages),
                        index=index, suivante=page + 1))
    elif page > 1:
        res.append(trad("page {page} sur {total}, la dernière", page=page, total=len(pages)))
    return "\n".join(res)


def cmd_answer(args) -> int:
    """L'humain répond lui-même, ou l'agent relaie (`--relayed`) une réponse
    donnée dans la conversation, en citant son texte exact."""
    from socle import requests as demandes

    projet = _projet(args)
    cible = [d for d in demandes.toutes(projet.racine) if d.id == args.request]
    if not cible:
        print(trad("demande introuvable : {demande}", demande=args.request), file=sys.stderr)
        return 2
    d = cible[0]
    citation = args.quote or ""
    if args.quote_file:
        citation = Path(args.quote_file).read_text(encoding="utf-8")
    par = _signataire(projet, args)
    if args.relayed and not par:
        print(trad(REFUS_SANS_NOM), file=sys.stderr)
        return 2
    if not args.relayed and hooks.sous_un_agent(trad("répondre sans --relayed")):
        return 2
    if args.relayed:
        pourquoi = demande_illisible(projet, d)
        if pourquoi:
            print(trad("refus : {id} n'a pas pu être lue par l'humain — {pourquoi}. Une réponse ne se relaie "
                       "qu'à une demande qu'il a pu lire : la pousser, lui donner son lien (`socle url {id}`), "
                       "puis consigner la réponse qu'il donne ensuite. Il peut aussi répondre lui-même, sans "
                       "--relayed, dans son terminal.", id=d.id, pourquoi=pourquoi), file=sys.stderr)
            return 2
    if not args.relayed:
        print(d.texte)
        print("\n" + "=" * 72)
    try:
        chemin = demandes.ecrire_reponse(projet.racine, d, args.answer, args.text or "", par,
                                         date.today().isoformat(),
                                         canal="conversation" if args.relayed else "terminal", citation=citation)
    except ValueError as e:
        print(f"refus : {e}", file=sys.stderr)
        return 2
    print(trad("réponse « {answer} » écrite dans {chemin} — à commiter avec la suite.",
               answer=args.answer, chemin=chemin))
    return 0


def cmd_decision(args) -> int:
    """Une décision prise en séance : l'humain a lu la question
    dans la conversation et y a répondu ; l'agent la consigne avec sa réponse
    mot pour mot (`--relayed`), ou l'humain le fait lui-même. `--about` nomme
    ce qu'elle approuve. Avec `--unprompted`, une décision que l'humain a
    donnée de lui-même : son texte exact, sans question ni réponse à
    choisir (B-0185)."""
    from socle import requests as demandes

    projet = _projet(args)
    citation = args.quote or ""
    if args.quote_file:
        citation = Path(args.quote_file).read_text(encoding="utf-8")
    par = _signataire(projet, args)
    if args.relayed and not par:
        print(trad(REFUS_SANS_NOM), file=sys.stderr)
        return 2
    if not args.relayed and hooks.sous_un_agent(trad("consigner une décision sans --relayed")):
        return 2
    sujet = ""
    if args.about:
        chemin = args.about
        texte = outils.lire_a(projet.racine, None, chemin)
        if texte is None:
            print(trad("refus : « {chemin} » n'existe pas dans le dépôt", chemin=chemin), file=sys.stderr)
            return 2
        sujet = chemin
    canal = "conversation" if args.relayed else "terminal"
    if getattr(args, "unprompted", False):
        if args.answer or args.question_file:
            print(trad("refus : une décision donnée sans question n'a ni réponse à choisir ni question posée ; "
                       "son texte exact va dans --quote ou --quote-file"), file=sys.stderr)
            return 2
        try:
            chemin, reponse = demandes.ecrire_decision_donnee(projet, args.question, citation, par,
                                                              date.today().isoformat(), canal, sujet)
        except ValueError as e:
            print(trad("refus : {erreur}", erreur=e), file=sys.stderr)
            return 2
        print(trad("décision donnée par l'humain consignée : {chemin}, validée, sa réponse dans {reponse} — à "
                   "commiter avec la suite.", chemin=chemin, reponse=reponse))
        return 0
    if not args.answer:
        print(trad("refus : la réponse de l'humain manque ; une décision qu'il a donnée sans question se consigne "
                   "avec --unprompted"), file=sys.stderr)
        return 2
    question = Path(args.question_file).read_text(encoding="utf-8") if args.question_file else ""
    try:
        chemin, reponse = demandes.ecrire_seance(projet, args.question, question, args.answer,
                                                 par, date.today().isoformat(), canal, citation, sujet)
    except ValueError as e:
        print(trad("refus : {erreur}", erreur=e), file=sys.stderr)
        return 2
    print(trad("décision en séance consignée : {chemin}, et sa réponse « {answer} » — à commiter avec la suite.",
               chemin=chemin, answer=args.answer))
    return 0


def demande_illisible(projet, d) -> str | None:
    """Pourquoi l'humain n'a pas pu lire la demande telle qu'elle est,
    ou `None` : `demandes.illisible`."""
    from socle import requests as demandes

    return demandes.illisible(projet, d)


def fichiers_a_approuver(projet) -> list[str]:
    """Les fichiers protégés changés depuis le dernier commit, que rien ne
    valide encore : ceux que `socle approve` approuverait."""
    from socle import context as contexte
    from socle.checks_ratchet import proteges
    from socle.report import Rapport

    if not outils.a_des_commits(projet.racine):
        return []
    r = Rapport()
    proteges(contexte.Contexte(projet, etage="agent", base="HEAD"), r)
    return sorted({c.chemin for c in r.erreurs("protege.fichiers") if c.chemin})


def lignes_d_empreinte(projet) -> list[str]:
    """Les lignes d'empreinte (ADR-0058) des fichiers que `socle approve`
    approuverait (`fichiers_a_approuver`), une par fichier : son chemin et
    son empreinte nouvelle, celle que `protege.fichiers` attend, ou le mot
    du projet pour un fichier supprimé. Ce que `socle new request
    --protected` écrit dans « Éléments cités » (B-0434)."""
    from socle import fingerprint as empreinte

    lg = langue.du_projet(projet)
    lignes = []
    for f in fichiers_a_approuver(projet):
        p = projet.racine / f
        nouvelle = empreinte.courte(empreinte.fichier(p)) if p.is_file() else empreinte.supprime(lg)
        lignes.append(f"- `{f}` {nouvelle}")
    return lignes


def lignes_d_empreinte_a(projet, ref: str) -> tuple[list[str], str]:
    """Les lignes d'empreinte des fichiers protégés que fusionner `ref`, une
    branche ou un commit de l'humain, apporterait à la tête : chacun avec son
    empreinte à cette référence, celle que `protege.fichiers` attendra une
    fois la fusion faite, ou le mot du projet pour un fichier qu'elle
    supprime ; et le refus, vide sinon (B-0483).

    Un fichier compte si la référence l'a changé depuis son ancêtre commun
    avec la tête, et s'il diffère encore de la base contre laquelle la fusion
    se jugera (ADR-0121, point 4) : ce qu'une branche partie d'une branche
    par défaut plus récente en apporte y est déjà approuvé. Changé aussi de
    ce côté, il n'aurait, fusionné, l'empreinte d'aucun des deux : refusé."""
    from socle import context as contexte, fingerprint as empreinte, memory as memoire
    from socle.checks_ratchet import suit_son_gabarit

    racine = projet.racine
    if not outils.a_des_commits(racine) or not outils.rev_existe(racine, ref):
        return [], trad("refus : `--from {ref}` : ni une branche ni un commit que ce clone connaît ; `git fetch "
                        "origin`, puis la nommer `origin/<branche>`", ref=ref)
    sha = outils.resoudre(racine, ref)
    ancetre = outils.git(racine, "merge-base", "HEAD", sha, check=False).strip()
    if not ancetre:
        return [], trad("refus : `--from {ref}` : aucun ancêtre commun avec la tête dans ce clone (`git fetch "
                        "--unshallow` s'il est partiel)", ref=ref)
    defaut = outils.branche_par_defaut(racine)
    base = (outils.git(racine, "merge-base", defaut, "HEAD", sha, check=False).strip() if defaut else "") or ancetre
    ctx = contexte.Contexte(projet, base=ancetre, tete=sha)
    motifs = sorted({m for p in (projet, ctx.projet_base, config.Projet.charger(racine, sha))
                     for m in p.chemins_proteges()})
    lg = langue.du_projet(projet)
    lignes, des_deux_cotes = [], []
    for f in outils.filtrer(ctx.changes, motifs):
        if (memoire.est_reponse(f) or suit_son_gabarit(ctx, f) is not None
                or (projet.mode == config.MODE_AMONT and f.startswith(projet.dossier_moteur + "/socle/"))):
            continue  # ce que `protege.fichiers` laisse passer sans demande
        texte, ici = outils.lire_a(racine, sha, f), outils.lire_a(racine, "HEAD", f)
        if texte in (ici, outils.lire_a(racine, base, f)):
            continue
        if ici != outils.lire_a(racine, ancetre, f):
            des_deux_cotes.append(f)
        nouvelle = empreinte.supprime(lg) if texte is None else empreinte.courte("sha256:" + outils.sha256(texte))
        lignes.append(f"- `{f}` {nouvelle}")
    if des_deux_cotes:
        return [], trad("refus : `--from {ref}` : {liste} a changé aussi sur cette branche, et n'aurait pas, une fois "
                        "fusionné, l'empreinte qu'il a à cette référence ; l'humain refait son changement sur la "
                        "version de cette branche, poussée", ref=ref, liste=", ".join(f"`{f}`" for f in des_deux_cotes))
    if not lignes:
        return [], trad("refus : `--from {ref}` : cette référence ne change aucun fichier protégé à approuver", ref=ref)
    return lignes, ""


def _auteur(projet) -> str:
    """L'humain : son nom dans la politique, sinon celui de git."""
    return (str(projet.pol("human", "name", defaut="") or "").strip()
            or outils.git(projet.racine, "config", "user.name", check=False).strip() or "humain")


def _signataire(projet, args) -> str | None:
    """Qui signe une réponse : `--by`, sinon le nom que la politique donne à
    l'humain. Relayée sans l'un ni l'autre, personne : l'agent ne
    devine pas un nom. Un `--by` qui diffère de la politique est dit."""
    nom = str(projet.pol("human", "name", defaut="") or "").strip()
    if args.by and nom and args.by.strip() != nom:
        print(trad("note : --by « {by} » n'est pas le nom que la politique donne à l'humain (« {nom} »)",
                   by=args.by, nom=nom), file=sys.stderr)
    return args.by or nom or (None if args.relayed else _auteur(projet))


REFUS_SANS_NOM = a_traduire("refus : une réponse relayée nomme l'humain qui l'a donnée (--by), à moins que la "
                            "politique ne le nomme (`[human] name`)")


def cmd_approve(args) -> int:
    """Réservé à l'humain : valide d'un coup un changement qu'il fait lui-même
    (fichier protégé, clé de garde-fou), en écrivant la demande et sa réponse."""
    from socle import requests as demandes, fingerprint as empreinte, memory as memoire
    from socle.templates import gabarit

    if hooks.sous_un_agent("`socle approve`"):
        return 2
    projet = _projet(args)
    racine = projet.racine
    if not args.files and not getattr(args, "keys", None):
        # Sans liste : les fichiers protégés que l'humain vient de changer,
        # montrés avant d'être approuvés.
        args.files = fichiers_a_approuver(projet)
        if not args.files:
            print(trad("rien à approuver : aucun fichier protégé changé depuis le dernier commit"))
            return 0
        print(trad("{n} fichier(s) protégé(s) changé(s) depuis le dernier commit :", n=len(args.files)))
        for f in args.files:
            print(f"  - {f}")
        if not getattr(args, "oui", False):
            if not sys.stdin.isatty():
                print(trad("refus : confirmer par `--yes`, ou nommer les fichiers par `--files`"), file=sys.stderr)
                return 2
            if input(trad("Les approuver ? [o/N] ")).strip().lower() not in ("o", "oui", "y", "yes"):
                print(trad("rien n'est approuvé"))
                return 1
    mem = memoire.Memoire.charger(racine)
    ident = mem.prochain_id("D")
    jour = date.today().isoformat()
    # La raison peut citer des entrées : elles se citent avec leur empreinte,
    # comme dans toute demande nouvelle. Une entrée qui n'existe
    # pas ici, ou un fichier qui n'existe ni ici ni au dernier commit, arrête
    # tout avant d'écrire.
    inconnus = []

    def citer(m) -> str:
        e = mem.entree(m.group(0)) if memoire.decouper_id(m.group(0)) else None
        if e is None:
            inconnus.append(m.group(0))
            return m.group(0)
        return f"{m.group(0)}@{memoire.empreinte_entree(e)}"

    raison = re.sub(memoire.ID_RE.pattern + r"(?!@)", citer, args.text)
    absents = [f for f in args.files or [] if not (racine / f).is_file()
               and not outils.git_reussit(racine, "cat-file", "-e", f"HEAD:{f}")]
    if inconnus or absents:
        for i in inconnus:
            print(trad("refus : la raison cite {i}, qui n'existe pas dans cette mémoire", i=i), file=sys.stderr)
        for f in absents:
            print(trad("refus : {f} n'existe ni ici ni au dernier commit : rien à approuver", f=f), file=sys.stderr)
        return 2
    lg = langue.du_projet(projet)
    en = lg == "en"
    cites = []
    for f in args.files or []:
        p = racine / f
        nouvelle = empreinte.courte(empreinte.fichier(p)) if p.is_file() else empreinte.supprime(lg)
        cites.append(f"- `{f}` — protected file changed by the human themselves; new fingerprint `{nouvelle}`."
                     if en else f"- `{f}` — fichier protégé modifié par l'humain lui-même ; empreinte nouvelle "
                     f"`{nouvelle}`.")
    for k in args.keys or []:
        cites.append(f"- `{k}` — guardrail key loosened by the human themselves, knowingly." if en else
                     f"- `{k}` — clé des garde-fous assouplie par l'humain lui-même, en connaissance de cause.")
    if not cites:
        print(trad("rien à approuver : --files ou --keys"), file=sys.stderr)
        return 2
    texte = gabarit("approval.md", lg).format(id=ident, date=jour, raison=raison, elements="\n".join(cites),
                                                 moteur=projet.dossier_moteur)
    chemin = racine / projet.chemins.demandes / f"{ident}-approbation-humaine.md"
    chemin.write_text(texte, encoding="utf-8")
    d = demandes.charger(racine, None, str(chemin.relative_to(racine)), texte)
    demandes.ecrire_reponse(racine, d, langue.mot(langue.REPONSES, "valider", lg), args.text, _auteur(projet), jour)
    print(trad("{ident} écrite et validée : {chemin}", ident=ident, chemin=chemin.relative_to(racine)))
    return 0


def cmd_install(args) -> int:
    from socle import installer as installeur

    motifs = [m.strip() for m in (getattr(args, "public_copy_paths", None) or "").split(",") if m.strip()]
    publique = getattr(args, "public_copy", None)
    if bool(publique) != bool(motifs):
        print(trad("refus : `--public-copy` et `--public-copy-paths` vont ensemble, le dépôt public et ce qui y part"),
              file=sys.stderr)
        return 2
    return installeur.installer(
        cible=Path(args.target).resolve(),
        adaptateur=args.adapter or "auto",
        proprietaire=args.owner,
        adoption=args.adoption,
        mode=args.mode,
        source=Path(__file__).resolve().parent.parent,
        langue_memoire=getattr(args, "language", None),
        plafonds=Path(args.mutation_caps).resolve() if getattr(args, "mutation_caps", None) else None,
        humain=getattr(args, "human", None) or "",
        publique=(publique, motifs) if motifs else None,
    )


def cmd_init(args) -> int:
    """L'initialisation : un document de cadrage, rien, un dépôt existant, ou
    le document et le dépôt ensemble."""
    from socle import initialization as initialisation

    projet = _projet(args)
    return initialisation.initialiser(projet, Path(args.cadrage).resolve() if args.cadrage else None, args.depot)


def cmd_selftest(args) -> int:
    from socle import selftest as autotest

    rapport = autotest.executer(_projet(args), bavard=args.verbose)
    rapport.afficher(trad("socle {version} — auto-test par injection de défauts", version=VERSION))
    return 0 if rapport.reussi else 1


def cmd_fingerprint(args) -> int:
    from socle import fingerprint as empreinte

    projet = _projet(args)
    calculee, n = empreinte.calculer(projet.racine, projet.dossier_moteur)
    print(trad("{calculee}  ({n} fichiers sous {dossier_moteur}/socle et le lanceur)",
               calculee=calculee, n=n, dossier_moteur=projet.dossier_moteur))
    for f in args.files or []:
        p = projet.racine / f
        print(f"{empreinte.courte(empreinte.fichier(p)) if p.is_file() else trad('supprimé')}  {f}")
    return 0


def cmd_mutation_verdict(args) -> int:
    from socle import mutation

    projet = _projet(args)
    if getattr(args, "adaptateur", None):
        a = next((a for a in projet.adaptateurs if a.nom == args.adaptateur), None)
        if a is None:
            print(trad("adaptateur inconnu : « {nom} » (ceux du projet : {liste})", nom=args.adaptateur,
                       liste=", ".join(a.nom for a in projet.adaptateurs)), file=sys.stderr)
            return 2
        projet = projet.pour(a)
    rapport = mutation.verdict(projet, Path(args.results), poser=getattr(args, "poser", False))
    rapport.afficher(trad("socle {version} — verdict de mutation", version=VERSION))
    return 0 if rapport.reussi else 1


def cmd_mutation_run(args) -> int:
    from socle import mutation

    rapport = mutation.balayer(_projet(args), poser=getattr(args, "poser", False))
    rapport.afficher(trad("socle {version} — balayage de mutation", version=VERSION))
    return 0 if rapport.reussi else 1


def cmd_renumber(args) -> int:
    from socle import identifiers as identifiants

    try:
        lignes = identifiants.renumeroter(_projet(args), args.id)
    except ValueError as e:
        print(f"refus : {e}", file=sys.stderr)
        return 1
    print("\n".join(lignes))
    return 0


def cmd_archive(args) -> int:
    from socle import archive as archivage

    return archivage.archiver_backlog(_projet(args))


def cmd_close(args) -> int:
    """Clôt « fait » une entrée ouverte du backlog en un geste : statut,
    référence et rangement (ADR-0117)."""
    from socle import archive as archivage, memory as memoire, state as etat

    projet = _projet(args)
    code = archivage.cloturer(projet, args.id, args.ref, getattr(args, "usage", None))
    if code == 0 and args.id.startswith("B-"):
        # Le dernier besoin d'un jalon clos, sa clôture exige la réserve
        # retriée : le dire maintenant, avant le refus (revue de L-0056).
        ligne = etat.jalons_a_clore(memoire.Memoire.charger(projet.racine))
        if ligne:
            print(ligne)
    if code == 0 and args.id.startswith("L-"):
        # Un lot clos : la fin de tour suivante exige la feuille de route (B-0392).
        hooks.marquer_lot_clos(projet.racine, args.id)
        print(trad("Le récap de la clôture colle telle quelle la sortie de "
                   "`python3 .socle/socle roadmap --format markdown` : la fin de tour l'exige."))
    return code


def cmd_handoff(args) -> int:
    """La passation à une session neuve (skill `socle-handoff`) : `write`
    l'écrit dans la mémoire ; `check`, sans argument, la trouve sur les
    branches distantes et juge sa garde, dans la session neuve comme dans
    celle qui part, après son push ; avec `--ref` et `--head`, il juge la
    garde seule. Le moteur ne programme rien : la plateforme de l'agent le
    fait, ou l'humain demande la reprise."""
    from socle import handoff as passation

    projet = _projet(args)
    if args.action == "write":
        if args.ref or args.head or args.since:
            print(trad("`socle handoff write` : --ref, --head et --since vont avec `check`"), file=sys.stderr)
            return 2
        chiffres = _chiffres_du_depart(args)
        if chiffres is None:
            return 2
        try:
            p = passation.ecrire(projet, args.chain, args.waiting, args.scheduled, **chiffres)
        except passation.PassationRefusee as refus:
            print(trad("pas de passation : {raison}", raison=refus), file=sys.stderr)
            return 1
        print(trad("passation écrite : {chemin} — écrite à {heure}, branche {branche}, chaîne {n}",
                   chemin=projet.chemins.passation, heure=p.heure, branche=p.branche, n=p.chaine))
        if p.depart:
            print(trad("départ : {heure} — {motifs}", heure=p.depart.strftime(passation.FORMAT_HEURE),
                       motifs=" ; ".join(p.motifs)))
        print(trad("Ensuite : la commiter en dernier, pousser, puis `python3 .socle/socle handoff check` doit la "
                   "trouver en attente ; plus rien ne se pousse après"))
        return 0
    if args.chain or args.waiting or args.scheduled:
        print(trad("`socle handoff check` : --chain, --waiting et --scheduled vont avec `write`"), file=sys.stderr)
        return 2
    if args.usage or args.cost:
        print(trad("`socle handoff check` : --usage et --cost vont avec `write --scheduled`"), file=sys.stderr)
        return 2
    if args.start:
        print(trad("`socle handoff check` : --start va avec `write --scheduled`"), file=sys.stderr)
        return 2
    if args.ref or args.head or args.since:
        if not args.ref or not args.head:
            print(trad("`socle handoff check` : --ref et --head vont ensemble, --since avec eux ; sans argument, la "
                       "commande trouve la passation"), file=sys.stderr)
            return 2
        try:
            depuis = passation.heure(args.since) if args.since else None
        except ValueError:
            print(trad("--since {valeur} : une heure ISO 8601, en UTC (2026-11-24T10:05:00Z)", valeur=args.since),
                  file=sys.stderr)
            return 2
        return _verdict_de_passation(passation.juger(projet, args.ref, args.head, depuis))
    trouvee = passation.trouver(projet)
    p = trouvee.passation
    if p:
        print(trad("passation : écrite à {heure} sur {ref}, chaîne {n}", heure=p.heure,
                   ref=f"{passation.DISTANT}/{p.branche}", n=p.chaine))
    elif not trouvee.verdict.refus:
        print(trad("aucune passation n'attend : faire ce que fait une session neuve, et le dire dans le premier "
                   "message"))
        return 0
    code = _verdict_de_passation(trouvee.verdict)
    if code:
        return code
    depart = passation.depart_a_programmer(p)
    if depart:
        # L'heure que reçoit la tâche programmée, jamais dans le passé
        # (ADR-0120).
        if p.plafond:
            print(trad("départ : {heure} (`run_once_at`) — utilisation {utilisation} ; coût {cout} ; plafond de la "
                       "semaine {plafond} ({cle})", heure=depart.strftime(passation.FORMAT_HEURE),
                       utilisation=p.utilisation, cout=p.cout, plafond=p.plafond, cle=passation.CLE_DU_PLAFOND))
        else:
            print(trad("départ : {heure} (`run_once_at`) — utilisation {utilisation} ; coût {cout}",
                       heure=depart.strftime(passation.FORMAT_HEURE), utilisation=p.utilisation, cout=p.cout))
        if depart != p.depart:
            print(trad("  l'heure de départ écrite, {heure}, est passée : la minute qui suit",
                       heure=p.depart.strftime(passation.FORMAT_HEURE)))
        # Le nom de la session à créer, à son heure de départ (B-0442) :
        # `socle-handoff` le passe à `create_session`.
        from socle import sessions

        try:
            print(trad("titre : {nom}", nom=sessions.nom_de_la_session(projet, "scheduled", depart=depart)))
        except sessions.NomRefuse as refus:
            print(trad("titre : incalculable — {raison}", raison=refus))
        # La consigne de la session à créer (`append_system_prompt`, B-0444) :
        # la plateforme lui fait rendre compte à sa créatrice, sauf avis
        # contraire ; après une passation, personne ne lit ce compte rendu,
        # qui réveille pourtant la créatrice.
        print(trad("consigne : {texte}", texte=passation.consigne_de_la_session_creee()))
    if p.attente:
        print(p.attente)
    # Chaque étape de la reprise, numérotée : la session neuve les suit sans
    # charger le skill `socle-handoff` (T-0267, D-0269).
    from socle import hooks

    print(trad("Étapes de la reprise :"))
    for i, etape in enumerate(passation.etapes(projet, p, trouvee.verdict, hooks.fusion_permise(projet)), 1):
        print(f"{i}. {etape}")
    return 0


def cmd_session_title(args) -> int:
    """Le nom d'une session cloud (B-0442, module `sessions`) : l'agent le
    pose par `set_session_title`, à la fin de chaque tour qui agit (skill
    `socle-resume`). Sur la sortie d'erreur, une fois chacun, deux rappels à une
    session cloud : avec `running`, le statut du premier tour, ouverte sans
    passation, la règle qui archive les sessions terminées (ADR-0159) ; avec un
    autre, à la fin d'un tour, ce que devient la session dont elle n'a pas
    repris la passation (ADR-0202)."""
    from socle import handoff as passation, sessions

    projet = _projet(args)
    try:
        depart = sessions.instant(args.start) if args.start else None
        suite = sessions.instant(args.next) if args.next else None
        print(sessions.nom_de_la_session(projet, args.status, " ".join(args.subject) or None, depart, suite,
                                         args.batch, args.tz))
    except sessions.NomRefuse as refus:
        print(trad("`socle session-title` : {raison}", raison=refus), file=sys.stderr)
        return 2
    consigne = (passation.archivage_sans_passation if args.status == "running" else passation.session_d_avant)(projet)
    if consigne:
        print(consigne, file=sys.stderr)
    return 0


def _chiffres_du_depart(args) -> dict | None:
    """Les chiffres de `socle handoff write` d'où se calcule l'heure de
    départ d'une session programmée (ADR-0120) : `--usage` et `--cost`, lus ;
    `None`, l'erreur dite, quand l'un est illisible."""
    from socle import handoff as passation

    res = {}
    if args.usage:
        try:
            res["utilisation"] = passation.lire_utilisation(args.usage)
        except ValueError as erreur:
            print(trad("--usage {valeur} : l'utilisation de chaque fenêtre en %, et sa remise à zéro, en secondes "
                       "depuis 1970 ou en heure ISO, en UTC, les cinq heures puis la semaine "
                       "(`68@1764370800,40@2026-12-01T08:00:00Z`)", valeur=args.usage)
                  + passation.note_fraction(erreur), file=sys.stderr)
            return None
    if args.cost:
        note = ""
        try:
            cout = passation.lire_pourcentages(args.cost)
        except ValueError as erreur:
            cout, note = None, passation.note_fraction(erreur)
        if cout is None:
            print(trad("--cost {valeur} : le coût du lot en points de chaque fenêtre, les cinq heures puis la "
                       "semaine (`25,6`)", valeur=args.cost) + note, file=sys.stderr)
            return None
        res["cout"] = cout
    if getattr(args, "start", None):
        try:
            res["demande"] = passation.lire_heure(args.start)
        except ValueError:
            print(trad("--start {valeur} : l'heure de départ demandée, en secondes depuis 1970 ou en heure ISO, en "
                       "UTC (`2026-12-17T03:25:00Z`)", valeur=args.start), file=sys.stderr)
            return None
    return res


def cmd_start(args) -> int:
    """Passe une entrée ouverte du backlog en cours ; un lot inscrit
    l'utilisation de chaque fenêtre à son départ (ADR-0120)."""
    from socle import archive as archivage

    return archivage.demarrer(_projet(args), args.id, args.usage)


def cmd_prune_branches(args) -> int:
    """Supprime sur l'origine les branches de l'agent déjà contenues dans la
    branche par défaut ou dans la branche de travail poussée, vérifiées sur
    l'origine au moment même (ADR-0114) ; `--dry-run` dit ce qu'elle
    supprimerait."""
    from socle import branches

    projet = _projet(args)
    try:
        bilan = branches.elaguer(projet, essai=args.dry_run)
    except branches.SuppressionRefusee as refus:
        print(trad("rien n'est supprimé : {raison}", raison=refus), file=sys.stderr)
        return 1
    for ligne in branches.lignes(bilan, essai=args.dry_run):
        print(ligne)
    return 1 if bilan.refusees else 0


def _verdict_de_passation(verdict) -> int:
    """Le verdict de la garde : ses refus, ou où se placer."""
    for raison in verdict.refus:
        print(trad("passation refusée — {raison}", raison=raison), file=sys.stderr)
    if verdict.refus:
        return 1
    print(trad("passation acceptée : se placer sur {ref} ({sha})", ref=verdict.place, sha=verdict.sha[:10]))
    return 0


def cmd_checks(args) -> int:
    from socle import context as contexte

    for c in contexte.charger_controles().values():
        premiere = trad(contexte.resume(c.doc)) if c.doc else ""
        print(f"{c.id:<28} {','.join(c.etages):<12} {'base ' if c.base else '     '}{'lent ' if c.lent else '     '}{premiere}")
    return 0


# Les commandes par public : l'humain en a peu, l'agent
# davantage, le reste sert aux hooks, à la CI et au moteur lui-même.
GROUPES = {
    a_traduire("pour l'humain"): ["help", "install", "init", "state", "roadmap", "consumption", "answer", "decision",
                                  "approve"],
    a_traduire("pour l'agent"): ["new", "show", "url", "review", "direction", "verify", "check", "next-id", "private",
                                 "defects", "mutation-verdict", "mutation-run", "renumber", "archive", "start",
                                 "close", "handoff", "session-title", "prune-branches", "public-copy", "checks"],
    a_traduire("internes (hooks, CI, moteur)"): ["hook", "ci", "selftest", "fingerprint"],
}


def aide_groupee(aides: dict[str, str], groupes: list[str] | None = None) -> str:
    """Les commandes rangées par public, une ligne chacune."""
    lignes = []
    for groupe, noms in GROUPES.items():
        if groupes is not None and groupe not in groupes:
            continue
        lignes.append(trad("{groupe} :", groupe=trad(groupe)))
        lignes += [f"  {n:<17} {aides[n]}" for n in noms]
        lignes.append("")
    return "\n".join(lignes).rstrip()


def cmd_aide(args) -> int:
    """Le guide de l'humain, dans la langue de la mémoire du projet quand il
    en a une version (`HELP.en.md`), puis où sont le fonctionnement et la
    référence : un terminal ne suit pas les liens du guide."""
    dossier = Path(__file__).resolve().parent

    def page(nom: str) -> Path:
        traduit = dossier / f"{nom}.{messages.langue()}.md"
        return traduit if traduit.is_file() else dossier / f"{nom}.md"

    def ou(nom: str) -> str:
        p = page(nom)
        return str(p.relative_to(Path.cwd())) if p.is_relative_to(Path.cwd()) else str(p)

    print(page("HELP").read_text(encoding="utf-8").rstrip())
    print(trad("\nLe fonctionnement, et ce que chaque protection laisse passer : {fonctionnement}\n"
               "La référence, le détail de chaque règle : {reference}",
               fonctionnement=ou("HOW-IT-WORKS"), reference=ou("REFERENCE")))
    return 0


class _Analyseur(argparse.ArgumentParser):
    """Un analyseur qui refuse les abréviations d'options (`--mo` pour
    `--mode`), et ses sous-commandes de même : le hook de l'agent lit les
    options par leur nom entier (ADR-0062), et une abréviation qu'il ne
    reconnaîtrait pas passerait sans être jugée."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)


def analyseur() -> tuple[argparse.ArgumentParser, dict[str, str]]:
    """L'analyseur de la ligne de commande, et l'aide d'une ligne de chaque
    commande."""
    p = _Analyseur(prog="socle", description=trad("socle {version} — mémoire, documentation et "
                                                               "tests fiables", version=VERSION),
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", help=trad("racine du projet (défaut : le dépôt git courant)"))
    sp = p.add_subparsers(dest="cmd", required=True, metavar="<commande>")

    s = sp.add_parser("help", help=trad("le guide de l'humain : ses gestes, chacun avec sa commande"))
    s.set_defaults(f=cmd_aide)

    s = sp.add_parser("state", help=trad("où en est le projet, calculé à chaque fois (injecté au démarrage de "
                                         "l'agent)"))
    s.add_argument("--short", action="store_true", help=trad("l'état dérivé seul, entier : sans le chantier actif, les "
                                                             "faits ni les décisions, sans borne ni plafond"))
    s.set_defaults(f=cmd_state)

    from socle import roadmap as suite

    s = sp.add_parser("roadmap", help=trad("la suite du projet, pour la piloter : ce qui se fait maintenant, les "
                                           "étapes qui suivent, ce qui revient à l'humain, calculés depuis le "
                                           "backlog"))
    s.add_argument("--format", choices=suite.FORMATS, default="text",
                   help=trad("text : pour le terminal (défaut) ; markdown : le même texte dans un bloc de code, pour "
                             "la conversation et la CI"))
    s.add_argument("--all", action="store_true", help=trad("déplier chaque étape en ses besoins, pas seulement la "
                                                           "prochaine"))
    s.set_defaults(f=cmd_roadmap)

    from socle import consumption as consommation

    s = sp.add_parser("consumption", help=trad("ce qu'une session de Claude Code a coûté, et ce qui l'a fait coûter, "
                                               "lu dans ses transcriptions"))
    s.add_argument("folder", nargs="?", type=Path,
                   help=trad("le dossier des transcriptions, les <id>.jsonl et leurs sous-agents (défaut : celui que "
                             "Claude Code tient pour ce projet)"))
    s.add_argument("--session", help=trad("le début de l'identifiant d'une session : le nom de son fichier .jsonl"))
    s.add_argument("--day", action="append", help=trad("un jour UTC à garder (AAAA-MM-JJ), répétable"))
    s.add_argument("--until", type=consommation.instant,
                   help=trad("ignorer ce qui suit cet instant (AAAA-MM-JJTHH:MM:SSZ ; UTC sans fuseau)"))
    s.add_argument("--point", action="append", default=[], type=consommation.releve,
                   help=trad("un relevé de la fenêtre de cinq heures : INSTANT,PART[/SEMAINE], point décimal "
                             "(répétable)"))
    s.add_argument("--control", action="append", default=[], type=consommation.releve,
                   help=trad("un relevé hors échantillon, prédit depuis le dernier --point (même forme, répétable)"))
    s.add_argument("--weight-input", type=float, default=consommation.Poids.entree,
                   help=trad("le poids d'un jeton d'entrée non cachée (défaut : %(default)s)"))
    s.add_argument("--weight-write-5m", type=float, default=consommation.Poids.ecriture_5m,
                   help=trad("le poids d'un jeton écrit au cache pour cinq minutes (défaut : %(default)s)"))
    s.add_argument("--weight-write-1h", type=float, default=consommation.Poids.ecriture_1h,
                   help=trad("le poids d'un jeton écrit au cache pour une heure (défaut : %(default)s)"))
    s.add_argument("--weight-read", type=float, default=consommation.Poids.lecture,
                   help=trad("le poids d'un jeton lu dans le cache (défaut : %(default)s)"))
    s.add_argument("--weight-output", type=float, default=consommation.Poids.sortie,
                   help=trad("le poids d'un jeton de sortie (défaut : %(default)s)"))
    s.add_argument("--bytes-per-token", type=float, default=3.5,
                   help=trad("les octets d'un jeton, pour estimer en jetons ce que le socle injecte (défaut : "
                             "%(default)s, une hypothèse)"))
    s.set_defaults(f=cmd_consumption)

    s = sp.add_parser("check", help=trad("contrôles du socle, un code de sortie"))
    s.add_argument("--stage", choices=("agent", "git", "ci"), default="ci")
    s.add_argument("--base", help=trad("révision de base (défaut : divergence avec la branche par défaut)"))
    s.add_argument("--rev", help=trad("révision contrôlée (défaut : l'arbre de travail)"))
    s.add_argument("--only", help=trad("liste de contrôles, séparés par des virgules"))
    s.add_argument("--fast", action="store_true", help=trad("sans les contrôles lents"))
    s.add_argument("--short", action="store_true", dest="court", help=trad("ne montrer que ce qui échoue ou "
                                                                           "avertit"))
    s.set_defaults(f=cmd_check)

    s = sp.add_parser("verify", help=trad("le contrat verify : capacités de l'adaptateur puis contrôles"))
    s.add_argument("--fast", action="store_true", dest="fast")
    s.add_argument("--redo", action="store_true", dest="refaire",
                   help=trad("relancer les étapes rapides même si elles ont déjà passé sur cet arbre exact"))
    s.add_argument("--base")
    s.set_defaults(f=cmd_verify)

    s = sp.add_parser("ci", help=trad("tout : capacités, contrôles, et l'auto-test si le moteur a changé, ou "
                                        "sur la branche par défaut"))
    s.add_argument("--base")
    s.add_argument("--no-selftest", action="store_true")
    s.add_argument("--copy", action="store_true",
                   help=trad("dans un projet à copie publique : les contrôles seuls, puis l'envoi de la copie, où "
                             "tournent les étapes de l'adaptateur et l'auto-test"))
    s.set_defaults(f=cmd_ci)

    s = sp.add_parser("hook", help=trad("point d'entrée des hooks de l'agent et de git"))
    s.add_argument("event")
    s.add_argument("rest", nargs="*")
    s.set_defaults(f=cmd_hook)

    s = sp.add_parser("next-id", help=trad("prochain identifiant libre"))
    s.add_argument("type", choices=sorted(TYPES_CLI))
    s.set_defaults(f=cmd_next_id)

    s = sp.add_parser("new", help=trad("ajoute une entrée squelette avec son identifiant"))
    s.add_argument("type", choices=sorted(TYPES_CLI))
    s.add_argument("title")
    s.add_argument("--questions", action="store_true",
                   help=trad("avec `request` : des questions de cadrage d'un besoin, ouvertes, auxquelles "
                             "l'humain répond librement"))
    s.add_argument("--protected", action="store_true",
                   help=trad("avec `request` : écrit dans « Éléments cités » chaque fichier protégé à approuver, "
                             "son chemin et son empreinte nouvelle, sur sa ligne"))
    s.add_argument("--from", dest="from_ref", metavar="REF",
                   help=trad("avec `--protected` : les fichiers protégés que l'humain a commités lui-même sur cette "
                             "branche ou ce commit, à leur empreinte là-bas, avant de la fusionner"))
    s.add_argument("--need", metavar="B-NNNN", help=trad("avec `task` : le besoin ouvert que la tâche sert"))
    s.add_argument("--task", metavar=trad("TITRE"), help=trad("avec `need` : crée aussi sa tâche, quand la "
                                                             "correction est évidente"))
    place = s.add_mutually_exclusive_group()
    place.add_argument("--milestone", metavar="JA-NNNN", help=trad("avec `need` : le range dans ce jalon ouvert, à "
                                                                    "la fin de son `après`"))
    place.add_argument("--reserve", metavar=trad("RAISON"), help=trad("avec `need` : le garde en réserve, hors des "
                                                                      "jalons, avec sa raison et son tri"))
    s.set_defaults(f=cmd_new)

    s = sp.add_parser("show", help=trad("afficher une entrée de mémoire, avec son empreinte, ou un index"))
    s.add_argument("ids", nargs="*")
    s.add_argument("--index", choices=("decisions", "backlog"), help=trad("l'index des décisions ou du backlog "
                                                                          "ouvert"))
    s.add_argument("--page", type=int, default=1, metavar="N",
                   help=trad("avec `--index` : la page à lire, quand l'index en a plusieurs"))
    s.set_defaults(f=cmd_show)

    s = sp.add_parser("private", help=trad("`private term <terme>` : ajoute un terme à la liste des termes privés, que "
                                           "rien de ce qui peut devenir public ne contient"))
    s.add_argument("action", choices=("term",))
    s.add_argument("terme", nargs="+", help=trad("le terme, ou `re:` et une expression régulière"))
    s.set_defaults(f=cmd_prive)

    s = sp.add_parser("defects", help=trad("les défauts du socle vus dans ce projet (`new defect`) et pas encore envoyés : "
                                           "le lien d'une issue déjà remplie, que l'humain ouvre et envoie"))
    s.add_argument("--sent", nargs="+", metavar="B-NNNN", help=trad("clôt ces défauts, que l'humain dit avoir envoyés ou que l'état dit reçus"))
    s.set_defaults(f=cmd_defects)

    s = sp.add_parser("public-copy", help=trad("la copie publique du code d'un projet privé, où tourne sa CI : ce qui y "
                                               "part (`files`), le verdict d'un commit (`result --wait`)"))
    s.add_argument("action", choices=("files", "result", "run", "report"))
    s.add_argument("commit", nargs="?", help=trad("avec `result` : le commit poussé (défaut : le dernier poussé de la "
                                                  "branche)"))
    s.add_argument("--wait", action="store_true", help=trad("avec `result` : attendre la fin des deux moitiés, une "
                                                            "heure et demie au plus"))
    s.add_argument("--status", default="failure", help=trad("avec `report`, dans la CI de la copie : le statut de son "
                                                            "travail"))
    s.add_argument("--language", choices=("fr", "en"), help=trad("avec `run` et `report` : la langue du journal"))
    s.set_defaults(f=cmd_copie_publique)

    s = sp.add_parser("url", help=trad("le permalien d'un fichier ou d'une entrée, à donner à l'humain"))
    s.add_argument("cibles", nargs="+", metavar="chemin|ID")
    s.add_argument("--edit", action="store_true",
                   help=trad("la page de modification d'un fichier sur la branche par défaut, où l'humain l'écrit "
                             "sur GitHub"))
    s.set_defaults(f=cmd_url)

    s = sp.add_parser("review", help=trad("le dossier de la revue adversariale d'un lot, pour un relecteur sans "
                                          "contexte"))
    s.add_argument("--base", help=trad("la base du lot, qui se mesure depuis son ancêtre commun avec HEAD (par "
                                       "défaut : la branche distante, sinon la branche par défaut ; l'ancêtre commun "
                                       "avec celle-ci quand la branche distante contient déjà le lot)"))
    s.add_argument("--max-bytes", type=int, default=60_000, help=trad("le plafond du diff montré"))
    s.add_argument("--since", metavar="REF", help=trad("une seconde revue : le diff depuis ce commit, celui de la "
                                                       "première revue, et les tâches du lot entier"))
    s.add_argument("--request", metavar="D-NNNN", help=trad("le dossier de la relecture à froid de cette demande, "
                                                            "pour un lecteur qui n'a que son texte"))
    s.add_argument("--batch", metavar="L-NNNN", help=trad("le lot dont c'est la passe de revue, qui s'écrit dans sa "
                                                          "section « Revues » (par défaut : le lot en cours du "
                                                          "backlog)"))
    s.add_argument("--short", action="store_true", help=trad("le dossier court d'un petit lot : le diff et les "
                                                             "critères de ses tâches, à juger sans explorer "
                                                             "au-delà des fichiers touchés ; refusé pour un lot "
                                                             "qui touche un garde-fou"))
    s.set_defaults(f=cmd_review)

    s = sp.add_parser("direction", help=trad("le dossier de la revue de cap, pour un relecteur sans contexte qui "
                                             "juge si le projet va vers son but"))
    s.set_defaults(f=cmd_direction)

    s = sp.add_parser("answer", help=trad("répondre à une demande ; l'agent y relaie (--relayed) ta réponse "
                                          "donnée dans la conversation"))
    s.add_argument("request")
    s.add_argument("answer")
    s.add_argument("--text", default="")
    s.add_argument("--by")
    s.add_argument("--relayed", action="store_true", help=trad("réponse donnée par l'humain dans la "
                                                               "conversation"))
    s.add_argument("--quote", help=trad("texte exact de l'humain (avec --relayed)"))
    s.add_argument("--quote-file", help=trad("fichier qui contient le texte exact de l'humain"))
    s.set_defaults(f=cmd_answer)

    s = sp.add_parser("decision", help=trad("consigner une décision prise en séance, avec la réponse de l'humain ; "
                                            "l'agent y relaie (--relayed) ta réponse mot pour mot"))
    s.add_argument("question")
    s.add_argument("answer", nargs="?")
    s.add_argument("--question-file", help=trad("fichier qui contient la question telle que l'humain l'a lue"))
    s.add_argument("--unprompted", action="store_true",
                   help=trad("une décision que l'humain a donnée de lui-même, sans question : son texte exact "
                             "(--quote ou --quote-file), sans réponse à choisir"))
    s.add_argument("--about", help=trad("ce que la décision approuve (le chemin du document)"))
    s.add_argument("--by")
    s.add_argument("--relayed", action="store_true", help=trad("réponse donnée par l'humain dans la "
                                                               "conversation"))
    s.add_argument("--quote", help=trad("texte exact de l'humain (avec --relayed)"))
    s.add_argument("--quote-file", help=trad("fichier qui contient le texte exact de l'humain"))
    s.set_defaults(f=cmd_decision)

    s = sp.add_parser("approve", help=trad("(humain seul) approuver tes changements protégés ; sans --files, "
                                           "ceux qui ont changé"))
    s.add_argument("--files", nargs="*")
    s.add_argument("--keys", nargs="*")
    s.add_argument("--text", required=True)
    s.add_argument("--yes", action="store_true", dest="oui", help=trad("sans --files : approuver sans demander "
                                                                       "confirmation"))
    s.set_defaults(f=cmd_approve)

    s = sp.add_parser("install", help=trad("installer ou mettre à jour le socle dans un projet"))
    s.add_argument("--target", default=".")
    s.add_argument("--adapter", action="append",
                   help=trad("`auto`, le défaut (un par langage du dépôt), un adaptateur maintenu ({adaptateurs}) "
                             "ou le chemin d'un .toml ; répété, un par langage, le premier nommé étant le "
                             "principal", adaptateurs=", ".join(sorted(
                                 x.stem for x in (Path(__file__).resolve().parent / "adapters").glob("*.toml")))))
    s.add_argument("--owner", default="", help=trad("propriétaire pour CODEOWNERS, ex. @theodubus"))
    s.add_argument("--human", help=trad("le nom de l'humain, qui signe les réponses que l'agent relaie (défaut : son "
                                        "nom git, hors session cloud)"))
    s.add_argument("--adoption", action="store_true", help=trad("projet existant : plafonds au niveau actuel"))
    s.add_argument("--mode", choices=(config.MODE_PROJET, config.MODE_AMONT), default=config.MODE_PROJET)
    s.add_argument("--language", choices=("fr", "en"),
                   help=trad("langue de la mémoire d'un projet neuf : mots-clés, gabarits et messages du moteur "
                             "(défaut : fr)"))
    s.add_argument("--mutation-caps", help=trad("des plafonds de mutation déjà mesurés, à reprendre au lieu de poser "
                                                "ces modules « à mesurer » : un fichier TOML de `[mutation.caps]`"))
    s.add_argument("--public-copy", metavar="depot",
                   help=trad("faire tourner la CI d'un projet privé dans une copie publique de son code : le dépôt "
                             "public, `<propriétaire>/<nom>`, qui se déclare dans la politique"))
    s.add_argument("--public-copy-paths", metavar="motifs",
                   help=trad("avec `--public-copy` : ce qui part, des motifs séparés par des virgules, par exemple "
                             "`src/**,tests/**`"))
    s.set_defaults(f=cmd_install)

    s = sp.add_parser("init", help=trad("initialiser la mémoire depuis un cadrage, rien, ou le dépôt existant"))
    s.add_argument("--brief", dest="cadrage", help=trad("le document de cadrage, archivé tel quel"))
    s.add_argument("--repo", action="store_true", dest="depot", help=trad("auditer le dépôt existant, en lecture "
                                                                          "seule"))
    s.set_defaults(f=cmd_init)

    s = sp.add_parser("selftest", help=trad("injecte des défauts connus et vérifie qu'ils sont attrapés"))
    s.add_argument("--verbose", action="store_true")
    s.set_defaults(f=cmd_selftest)

    s = sp.add_parser("fingerprint", help=trad("empreinte du moteur et de fichiers"))
    s.add_argument("files", nargs="*")
    s.set_defaults(f=cmd_fingerprint)

    s = sp.add_parser("mutation-verdict", help=trad("survivants d'un balayage contre les plafonds"))
    s.add_argument("results")
    s.add_argument("--adapter", dest="adaptateur",
                   help=trad("dans un projet à plusieurs adaptateurs, celui dont l'outil a écrit ces résultats "
                             "(le principal sinon)"))
    s.add_argument("--record", action="store_true", dest="poser",
                   help=trad("écrire le plafond mesuré des modules « à mesurer » dans les garde-fous"))
    s.set_defaults(f=cmd_mutation_verdict)

    s = sp.add_parser("mutation-run", help=trad("lance le balayage de mutation de chaque adaptateur, puis "
                                                "son verdict"))
    s.add_argument("--record", action="store_true", dest="poser",
                   help=trad("écrire le plafond mesuré des modules « à mesurer » dans les garde-fous"))
    s.set_defaults(f=cmd_mutation_run)

    s = sp.add_parser("renumber", help=trad("donne le prochain identifiant libre à une entrée qu'une autre "
                                            "branche a prise aussi"))
    s.add_argument("id")
    s.set_defaults(f=cmd_renumber)

    s = sp.add_parser("archive", help=trad("range les entrées closes du backlog à l'écart des ouvertes, et les "
                                           "consignes levées dans le journal"))
    s.set_defaults(f=cmd_archive)

    # L'utilisation de chaque fenêtre au départ et à la fin d'une entrée du
    # backlog, qu'un lot exige (ADR-0120). Le `%` d'une aide s'échappe :
    # argparse 3.14 la formate dès sa déclaration, et un `%` seul y plante
    # toute commande, les hooks compris (CI de L-0059).
    usage = trad("l'utilisation de chaque fenêtre, en % (son `utilization` fois 100, skill `socle-resume`), les cinq "
                 "heures puis la semaine (`26,40`), chacune avec sa remise à zéro si elle est connue "
                 "(`26@1764370800,40@2026-12-01T08:00:00Z`), ou `unknown` ; exigée d'un lot, pour mesurer son "
                 "coût").replace("%", "%%")
    s = sp.add_parser("start", help=trad("passe une entrée ouverte du backlog en cours ; un lot inscrit "
                                         "l'utilisation de chaque fenêtre à son départ"))
    s.add_argument("id")
    s.add_argument("--usage", metavar="5H,SEMAINE", help=usage)
    s.set_defaults(f=cmd_start)

    s = sp.add_parser("close", help=trad("clôt « fait » une entrée du backlog dont les critères sont cochés : son "
                                         "statut, sa référence et son rangement, en un geste"))
    s.add_argument("id")
    s.add_argument("--ref", metavar="REF", help=trad("ce qui la clôt : une entrée du journal, une demande, "
                                                     "`commit:<sha>` ; « ce commit » par défaut, le commit qui "
                                                     "la clôt"))
    s.add_argument("--usage", metavar="5H,SEMAINE", help=usage)
    s.set_defaults(f=cmd_close)

    s = sp.add_parser("handoff", help=trad("la passation à une session neuve : `write` l'écrit dans la mémoire ; "
                                           "`check`, sans argument, la trouve sur les branches distantes et juge "
                                           "sa garde"))
    s.add_argument("action", choices=("write", "check"))
    s.add_argument("--chain", type=int, default=0, help=trad("avec `write` : les lots menés sans message de "
                                                             "l'humain, le lot en cours compris (0 par défaut)"))
    s.add_argument("--waiting", metavar="TEXTE", help=trad("avec `write` : ce qui attend (un compte rendu, une "
                                                           "CI, une demande) ; « rien » par défaut"))
    s.add_argument("--scheduled", action="store_true", help=trad("avec `write` : pour une session programmée, "
                                                                 "refusé à la borne de la chaîne ou quand rien "
                                                                 "n'avance sans l'humain"))
    s.add_argument("--usage", metavar="5H@REMISE,SEMAINE@REMISE",
                   help=trad("avec `write --scheduled`, exigé : l'utilisation de chaque fenêtre en %, et sa remise "
                             "à zéro (secondes depuis 1970, ou heure ISO en UTC), d'où se calcule l'heure de "
                             "départ").replace("%", "%%"))
    s.add_argument("--cost", metavar="5H,SEMAINE",
                   help=trad("avec `write --scheduled` : le coût du prochain lot, en points de chaque fenêtre ; par "
                             "défaut, le plus grand des trois derniers lots clos mesurés"))
    s.add_argument("--start", metavar="HEURE",
                   help=trad("avec `write --scheduled` : l'heure de départ que l'humain demande (secondes depuis "
                             "1970, ou heure ISO en UTC), écrite à la place de celle qui se calcule ; refusée "
                             "passée"))
    s.add_argument("--ref", help=trad("avec `check`, pour la garde seule : la branche distante de la passation"))
    s.add_argument("--head", metavar="SHA", help=trad("avec `check`, pour la garde seule : sa tête à la passation"))
    s.add_argument("--since", metavar="HEURE", help=trad("avec `check`, pour la garde seule : l'heure de la "
                                                         "passation, en UTC (par défaut : la date de --head)"))
    s.set_defaults(f=cmd_handoff)

    s = sp.add_parser("session-title", help=trad("le nom d'une session cloud, que l'agent pose "
                                                 "(`set_session_title`) : `<statut> <JJ/MM HHhMM> · <dépôt> · <lot> "
                                                 "· <sujet>`"))
    s.add_argument("status", choices=("scheduled", "running", "yours", "done"),
                   help=trad("ce que l'humain doit faire : `scheduled` (⏳) programmée, pas encore partie ; "
                             "`running` (▶️) le travail continue sans lui ; `yours` (✋) rien ne repart sans lui, une "
                             "décision, une action ou un blocage que le sujet nomme, jamais un point permanent du "
                             "récap ; `done` (✅) rien ne l'y attend"))
    s.add_argument("subject", nargs="*", help=trad("le sujet en quelques mots ; par défaut, celui du titre du lot"))
    s.add_argument("--start", metavar="HEURE", help=trad("le départ de la session (ISO 8601, UTC sans fuseau, ou "
                                                         "secondes depuis 1970) ; par défaut, le premier "
                                                         "enregistrement de sa transcription"))
    s.add_argument("--next", metavar="HEURE", help=trad("avec `done` : l'heure de la suite programmée, `→ <heure>`"))
    s.add_argument("--batch", metavar="L-NNNN|none", help=trad("le lot ; par défaut, le lot en cours, ou le prochain "
                                                               "pour `scheduled` ; `none` : aucun, pour une session "
                                                               "hors lot, comme une mise à jour du socle"))
    s.add_argument("--tz", metavar="FUSEAU", help=trad("le fuseau de l'humain (IANA) ; par défaut, `[sessions] "
                                                       "timezone` des garde-fous, sinon celui de la machine"))
    s.set_defaults(f=cmd_session_title)

    s = sp.add_parser("prune-branches", help=trad("supprime sur l'origine les branches de l'agent déjà contenues "
                                                  "dans la branche par défaut ou la branche de travail poussée, "
                                                  "vérifiées au moment même"))
    s.add_argument("--dry-run", action="store_true", dest="dry_run",
                   help=trad("dire ce qu'elle supprimerait, sans rien supprimer"))
    s.set_defaults(f=cmd_prune_branches)

    s = sp.add_parser("checks", help=trad("liste des contrôles"))
    s.set_defaults(f=cmd_checks)

    # L'aide liste les commandes par public, au lieu de la liste d'argparse.
    aides = {a.dest: a.help for a in sp._choices_actions}
    sp._choices_actions.clear()
    p.epilog = aide_groupee(aides)
    return p, aides


def _langue_de(argv: list[str]) -> str:
    """La langue de la mémoire du projet que vise la commande (`--root`, ou
    le dépôt courant) : l'aide et ce qui s'imprime avant le chargement du
    projet la suivent aussi. Le français hors d'un projet lisible."""
    racine = next((argv[i + 1] for i, x in enumerate(argv[:-1]) if x == "--root"), None) or next(
        (x.split("=", 1)[1] for x in argv if x.startswith("--root=")), None)
    try:
        return langue.du_projet(config.Projet.charger(Path(racine) if racine else None))
    except Exception:
        return messages.FRANCAIS


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    # La langue que la commande pose ne lui survit pas : un appel suivant,
    # dans le même processus, part du français.
    avant = messages.choisir(_langue_de(argv))
    try:
        p, aides = analyseur()
        # Le lanceur passe `--root <racine>` devant ce que l'humain a tapé.
        if not [x for i, x in enumerate(argv) if x != "--root" and (i == 0 or argv[i - 1] != "--root")]:
            # Sans commande : l'aide courte, celle de l'humain.
            print(trad("socle {version} — mémoire, documentation et tests fiables\n", version=VERSION))
            print(aide_groupee(aides, ["pour l'humain"]))
            print(trad("\nLe guide : `python3 .socle/socle help` ; toutes les commandes : `python3 .socle/socle "
                       "--help`."))
            return 0
        args = p.parse_args(argv)
        try:
            code = args.f(args)
            # Une sortie tamponnée (128 Kio depuis Python 3.14) ne part qu'ici :
            # le tube fermé se constate dans ce bloc, pas à l'arrêt de
            # l'interpréteur, qui le dirait et rendrait 120.
            sys.stdout.flush()
            return code
        except BrokenPipeError:
            # Le lecteur s'en est allé (`| head -1`) : ce n'est pas une
            # panne. La sortie restante part dans le vide, pour que l'arrêt de
            # l'interpréteur ne retombe pas sur le même tube fermé.
            vide = os.open(os.devnull, os.O_WRONLY)
            os.dup2(vide, sys.stdout.fileno())
            return 0
    finally:
        messages.choisir(avant)
