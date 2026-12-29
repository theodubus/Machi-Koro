"""Le nom d'une session cloud de l'agent : `python3 .socle/socle
session-title` le calcule, l'agent le pose (`set_session_title`), la
plateforme seule le pouvant (B-0442).

Parmi les sessions de l'humain, qui mêlent plusieurs dépôts, le nom dit
d'un coup d'œil ce qu'il doit faire, l'ordre, le dépôt et le sujet :
`<statut> <JJ/MM HHhMM> · <dépôt> · <lot> · <sujet>`, le format qu'un
humain a choisi parmi plusieurs. Quatre statuts, ce que l'humain doit faire et
non ce qui s'est passé :

- ⏳ `scheduled` : programmée, créée, pas encore partie ;
- ▶️ `running` : le travail continue sans l'humain, un tour qui tourne, ou
  un réveil, une CI, un sous-agent attendus ;
- ✋ `yours` : rien ne repart sans l'humain, une décision, une action ou un
  blocage, que le sujet nomme ; jamais pour un point permanent du récap
  (une branche à supprimer, une action prévue plus tard), que toutes les
  sessions porteraient ;
- ✅ `done` : terminée, rien ne l'y attend ; suivi de `→ <heure>` quand une
  suite est programmée.

L'heure est celle du départ de la session, l'ordre vrai, que le tri de la
liste par dernière activité brouille ; elle se lit dans le fuseau de
l'humain : `--tz`, sinon `[sessions] timezone` des garde-fous, sinon celui
de la machine. Le départ, sans `--start`, est le premier enregistrement de
la transcription de la session, sous Claude Code ; à défaut, l'instant
présent.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone, tzinfo
from pathlib import Path

from socle import config, links as liens, memory as memoire, messages, utils as outils
from socle.messages import trad

STATUTS = {"scheduled": "⏳", "running": "▶️", "yours": "✋", "done": "✅"}
# Le sujet tient en quelques mots : la liste de l'humain coupe un nom long.
SUJET_OCTETS = 80
# Le préfixe d'un titre de lot, qui ne dit rien de son sujet.
PREFIXES_DE_LOT = ("Lot — ", "Batch — ")


class NomRefuse(ValueError):
    """Un argument du nom que le moteur ne sait pas lire."""


def fuseau(projet: config.Projet, nom: str | None = None) -> tzinfo:
    """Le fuseau de l'humain : `nom` (un nom IANA, `--tz`), sinon
    `[sessions] timezone` des garde-fous, sinon celui de la machine. Un nom
    que la base des fuseaux ne connaît pas est refusé : l'heure serait
    fausse sans le dire."""
    nom = nom or projet.gf("sessions", "timezone")
    if not nom:
        return datetime.now().astimezone().tzinfo or timezone.utc
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(str(nom))
    except (ImportError, ValueError, OSError, LookupError) as e:
        raise NomRefuse(trad("fuseau inconnu : {nom} — un nom IANA, `Europe/Paris` par exemple ({erreur})",
                             nom=nom, erreur=type(e).__name__)) from None


def instant(texte: str) -> datetime:
    """Un instant donné à `--start` ou à `--next` : en secondes depuis 1970,
    ou en heure ISO 8601, UTC sans fuseau."""
    texte = texte.strip()
    try:
        if texte.isdigit():
            return datetime.fromtimestamp(int(texte), timezone.utc)
        t = datetime.fromisoformat(texte.replace("Z", "+00:00"))
    except (ValueError, OverflowError, OSError):
        raise NomRefuse(trad("instant illisible : {texte} — une heure ISO 8601 (2026-12-14T21:04:00Z) ou des "
                             "secondes depuis 1970", texte=texte)) from None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def transcription(racine: Path, environnement: dict | None = None) -> Path | None:
    """La transcription de la session en cours, sous Claude Code : celle que
    nomme `CLAUDE_CODE_SESSION_ID`, sinon la plus récente du projet. `None`
    sous un autre agent, ou sans transcription."""
    from socle import consumption as consommation

    environnement = os.environ if environnement is None else environnement
    dossier = consommation.dossier_de_claude_code(racine)
    ident = environnement.get("CLAUDE_CODE_SESSION_ID", "")
    if ident and (dossier / f"{ident}.jsonl").is_file():
        return dossier / f"{ident}.jsonl"
    try:
        toutes = sorted(dossier.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    except OSError:
        return None
    return toutes[-1] if toutes else None


def depart_de_la_session(racine: Path, environnement: dict | None = None) -> datetime | None:
    """L'heure du premier enregistrement daté de la transcription de la
    session ; `None` sans elle. Le format est celui de Claude Code, que le
    moteur ne fait que lire."""
    chemin = transcription(racine, environnement)
    if chemin is None:
        return None
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            for ligne in f:
                try:
                    o = json.loads(ligne)
                except json.JSONDecodeError:
                    continue
                if isinstance(o, dict) and isinstance(o.get("timestamp"), str):
                    try:
                        return instant(o["timestamp"])
                    except NomRefuse:
                        continue
    except OSError:
        return None
    return None


# L'identifiant d'une session cloud, dans le trailer `Claude-Session` que
# Claude Code met à ses commits (`https://claude.ai/code/session_…`) ; la
# variable `CLAUDE_CODE_REMOTE_SESSION_ID` de la session en cours porte le
# même suffixe, sous un autre préfixe (`cse_…`).
SESSION_CLOUD = re.compile(r"\bsession_([A-Za-z0-9]+)\b")


def nommee_par(racine: Path, sha: str) -> str | None:
    """La session cloud que nomme le commit `sha`, par son identifiant
    (`session_…`), lu dans son dernier trailer `Claude-Session` ; `None`
    sans ce trailer. Le format est celui de Claude Code, que le moteur ne
    fait que lire."""
    message = outils.git(racine, "log", "-1", "--format=%B", sha, "--", check=False)
    valeurs = outils.trailers(message).get("claude-session", [])
    m = SESSION_CLOUD.search(valeurs[-1]) if valeurs else None
    return m.group(0) if m else None


def en_cours(environnement: dict | None = None) -> str | None:
    """L'identifiant de la session cloud en cours, sous la forme que nomment
    ses commits (`session_…`) ; `None` hors du cloud."""
    environnement = os.environ if environnement is None else environnement
    courante = environnement.get("CLAUDE_CODE_REMOTE_SESSION_ID", "").rpartition("_")[2]
    return f"session_{courante}" if courante else None


def du_commit(racine: Path, sha: str, environnement: dict | None = None) -> str | None:
    """La session cloud qui a fait le commit `sha` (`nommee_par`) ; `None`
    aussi quand c'est la session en cours (B-0469)."""
    nommee = nommee_par(racine, sha)
    return None if nommee == en_cours(environnement) else nommee


def lien(session: str) -> str:
    """La page où l'humain ouvre une session cloud."""
    return f"https://claude.ai/code/{session}"


def a_nommer(source: str, environnement: dict | None = None) -> list[str]:
    """La ligne qui fait nommer une session cloud avec sa première action,
    que le hook de démarrage met en tête de l'état (B-0520, ADR-0180) : écrite
    dans un skill seul, la règle ne valait qu'une fois ce skill chargé. À
    l'ouverture de la session seulement (`source` à `startup`) : reprise ou
    compactée, elle a son nom. Vide hors du cloud."""
    from socle import hooks

    environnement = os.environ if environnement is None else environnement
    if source != "startup" or environnement.get(hooks.SESSION_CLOUD) != "true":
        return []
    suffixe = environnement.get("CLAUDE_CODE_REMOTE_SESSION_ID", "").rpartition("_")[2]
    ident = f"session_{suffixe}" if suffixe else trad("son identifiant, que donne `get_session`")
    return [trad("!! session à nommer avec ta première action, avant toute lecture : `python3 .socle/socle session-title "
                 "running \"<sujet>\"`, puis `set_session_title` avec la ligne imprimée (`session_id` : {ident}) ; le "
                 "sujet vient du message reçu, même provisoire", ident=ident)]


def depot(projet: config.Projet) -> str:
    """Le nom du dépôt : le dernier morceau de son adresse web, sinon le nom
    du dossier du projet."""
    adresse = liens.url_depot(projet)
    return adresse.rsplit("/", 1)[-1] if adresse else projet.racine.resolve().name


def sujet_du_lot(titre: str) -> str:
    """Le sujet que dit le titre d'un lot : sans son préfixe, jusqu'à ses
    deux-points, qui ouvrent le détail."""
    for prefixe in PREFIXES_DE_LOT:
        titre = titre.removeprefix(prefixe)
    return titre.split(" : ", 1)[0].split(": ", 1)[0].strip()


def lot(projet: config.Projet, statut: str, depuis: datetime | None = None) -> memoire.Entree | None:
    """Le lot du nom : pour une session programmée, le prochain lot que
    l'état donne, qu'elle mènera ; sinon le lot en cours, et, sans lui, le
    dernier lot clos depuis `depuis`, le départ de la session : le lot se
    clôt avant la fin du tour qui le livre, que le nom suit (revue de
    L-0079). Aucun quand aucun ne l'est."""
    mem = memoire.Memoire.charger(projet.racine)
    if statut == "scheduled":
        o = memoire.ordre(mem)
        return o.lot if o else None
    en_cours = [e for e in mem.entrees("L") if e.statut == "en-cours"]
    if en_cours:
        return en_cours[0] if len(en_cours) == 1 else None
    return dernier_lot_clos(projet, mem, depuis) if depuis else None


def dernier_lot_clos(projet: config.Projet, mem: memoire.Memoire, depuis: datetime) -> memoire.Entree | None:
    """Le lot clos le plus récemment depuis `depuis` : rangé avec les clos
    dans l'arbre sans être encore commité, sinon par le commit le plus
    récent qui l'a écrit depuis cet instant (sa date de commit)."""
    clos = {e.fichier: e for e in mem.entrees("L") if e.statut in memoire.BACKLOG_CLOS}
    if not clos:
        return None
    for ligne in outils.git(projet.racine, "status", "--porcelain", "--untracked-files=all", check=False).splitlines():
        chemin = ligne[3:].split(" -> ")[-1].strip().strip('"')
        if chemin in clos:
            return clos[chemin]
    journal = outils.git(projet.racine, "log", f"--since={depuis.astimezone(timezone.utc).isoformat()}",
                         "--format=", "--name-only", "--", *clos, check=False)
    return next((clos[c] for c in journal.splitlines() if c.strip() in clos), None)


def _heure(t: datetime, avec_le_jour: bool) -> str:
    if messages.langue() == messages.FRANCAIS:
        return t.strftime("%d/%m %Hh%M" if avec_le_jour else "%Hh%M")
    return t.strftime("%d/%m %H:%M" if avec_le_jour else "%H:%M")


def nom(statut: str, depart: datetime, fuseau_: tzinfo, depot_: str, lot_: str | None = None,
        sujet: str | None = None, suite: datetime | None = None) -> str:
    """Le nom : `<statut> <JJ/MM HHhMM> · <dépôt> · <lot> · <sujet>`, sans
    les morceaux absents ; `→ <heure>` d'une suite programmée, avec son jour
    quand il n'est pas celui du départ."""
    if statut not in STATUTS:
        raise NomRefuse(trad("statut inconnu : {statut} — {connus}", statut=statut, connus=", ".join(STATUTS)))
    local = depart.astimezone(fuseau_)
    morceaux = [f"{STATUTS[statut]} {_heure(local, True)}", depot_]
    if lot_:
        morceaux.append(lot_)
    if sujet:
        morceaux.append(outils.raccourcir(" ".join(sujet.split()), SUJET_OCTETS))
    texte = " · ".join(morceaux)
    if suite is not None:
        if statut != "done":
            raise NomRefuse(trad("`--next` ne va qu'avec `done` : la suite programmée d'une session terminée"))
        apres = suite.astimezone(fuseau_)
        texte += f" → {_heure(apres, apres.date() != local.date())}"
    return texte


# La valeur de `--batch` qui nomme une session hors lot, une mise à jour
# du socle par exemple, quand une autre session mène le lot en cours (B-0454).
SANS_LOT = "none"


def nom_de_la_session(projet: config.Projet, statut: str, sujet: str | None = None,
                      depart: datetime | None = None, suite: datetime | None = None,
                      lot_: str | None = None, fuseau_nom: str | None = None,
                      environnement: dict | None = None) -> str:
    """Le nom de la session, chaque morceau absent calculé : son départ lu
    dans la transcription, le lot de l'état (`lot`), son sujet tiré du
    titre du lot. `lot_` à `SANS_LOT` : aucun lot, ni son sujet."""
    tz = fuseau(projet, fuseau_nom)
    depart = depart or depart_de_la_session(projet.racine, environnement) or datetime.now(timezone.utc)
    entree = None
    if lot_ == SANS_LOT:
        lot_ = None
    elif lot_ is None:
        entree = lot(projet, statut, depart)
        lot_ = entree.id if entree else None
    elif sujet is None:
        entree = memoire.Memoire.charger(projet.racine).entree(lot_)
    if sujet is None and entree is not None:
        sujet = sujet_du_lot(entree.titre)
    return nom(statut, depart, tz, depot(projet), lot_, sujet, suite)
