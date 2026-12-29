"""La passation d'une session à la suivante (`socle handoff`) : écrite dans
la mémoire (`memory/handoff.md`), que la session neuve trouve sur les
branches distantes, juge et retire.

Le moteur ne connaît que git et la mémoire, et ne lance pas `git fetch`.
Programmer la session suivante revient à la plateforme de l'agent, selon le
skill `socle-handoff` ; la session neuve part sur une demande de reprendre,
quelle qu'en soit la forme, que l'agent reconnaît : aucun contrôle ne lit le
message de l'humain.

- `write` : la passation, son estampille (l'heure `écrite` et la branche,
  qui l'identifient, et la chaîne) et ce qui attend ; l'agent la commite en
  dernier et pousse. Pour une session programmée (`--scheduled`), les bornes
  d'une chaîne sans l'humain : deux lots menés sans message de lui, ou rien
  que l'agent mène sans lui, ni tâche du prochain lot à reprendre, ni ce
  lot qui n'attend plus que sa livraison, ni tâche prête hors de lui
  (B-0473), et rien ne se programme. Puis son heure de
  départ (ADR-0120), sur l'utilisation des deux fenêtres que l'agent lui
  passe, en % (la fraction de la plateforme, fois 100), et le coût estimé du lot : le
  plus grand des trois derniers lots clos mesurés, que `socle start` et
  `socle close` inscrivent sur la ligne du lot, ou celui que l'agent donne.
  Le plafond de la semaine se règle dans la politique (`[handoff]
  week_ceiling`, 75 % sans réglage ; à 100, la semaine ne borne pas), que la
  passation note alors.
- `check`, sans argument : parmi les passations que l'origine connaît (à la
  tête d'une branche distante, ou qu'un commit d'une branche distante a
  retirées), la plus récente. Reprise par une session dont le retrait n'est
  pas encore dans la branche par défaut, elle est refusée ; reprise et
  fusionnée, aucune n'attend ; sinon, sa garde, ses trois arguments tirés du
  dépôt. La passation de ce clone que l'origine n'a pas, ou un changement
  non commité, la fait refuser : c'est la vérification de la session qui
  part, après son push. Quand les commits d'une autre branche qui la rendent
  caduque descendent tous du commit de la passation, le refus dit que la
  session d'avant a continué sans la réécrire.
- `check --ref --head [--since]` : la garde seule, comme la reprise après
  une limite d'usage la donne. La session neuve ne travaille pas si
  quelqu'un a poussé sur sa branche depuis la passation, ou si une autre
  branche distante porte un commit daté d'après elle qui touche la mémoire
  sans être un ancêtre de la tête passée : une autre session travaille sur
  le projet, puisqu'un agent sous le socle écrit toujours sa mémoire. Pour
  une passation, ceux que la branche par défaut a déjà reçus passent quand
  ils n'ont pas touché à son lot, et la reprise les fusionne sitôt la
  passation retirée (B-0525).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from socle import (branches, config, language as langue, links as liens, memory as memoire, messages, sessions, templates,
                   utils as outils)
from socle.messages import a_traduire, trad

DISTANT = "origin"
# Deux lots menés sans message de l'humain, le lot en cours compris : la
# chaîne s'arrête là, et l'humain fait reprendre.
BORNE_DE_LA_CHAINE = 2
FORMAT_HEURE = memoire.FORMAT_HEURE
# Ce qui, dans un lot, se reprend : une tâche prête, ou en cours quand la
# passation coupe le lot près d'une limite.
A_REPRENDRE = ("pret", "en-cours")
# Les commits d'une branche qui touchent la passation, lus au plus pour y
# trouver celui qui a écrit une estampille.
LUS_AU_PLUS = 200

heure = memoire.heure_utc


class PassationRefusee(Exception):
    """La passation ne s'écrit pas : la raison dit quoi faire d'abord."""


# --------------------------------------------------------------------------
# L'utilisation des fenêtres et le coût des lots (ADR-0120). Le moteur ne lit
# rien de la plateforme : l'agent lui passe ses chiffres, en %.
# --------------------------------------------------------------------------

# Les deux fenêtres, dans l'ordre des arguments `--usage` et `--cost`.
FENETRES = (a_traduire("cinq heures"), a_traduire("semaine"))
# Ce que chaque fenêtre laisse à un lot : la limite des cinq heures moins la
# marge du rangement, dix points ; 75 % de la semaine, que la politique
# règle (`plafond_de_la_semaine`, B-0419).
PLAFONDS = (90.0, 75.0)
SEMAINE = 1
# La clé de la politique qui règle le plafond de la semaine ; à 100, la
# semaine ne borne pas : l'humain qui change lui-même de compte quand le
# quota manque n'attend pas sa remise à zéro.
CLE_DU_PLAFOND = "`[handoff] week_ceiling`"
SANS_PLAFOND = 100.0
# Le départ suit la remise à zéro de la fenêtre qui bloque de cinq minutes.
APRES_LA_REMISE = timedelta(minutes=5)
# Les lots clos les plus récents sur lesquels s'estime le prochain.
LOTS_DE_L_ESTIMATION = 3


def _pourcentage(texte: str) -> float:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%?\s*", texte)
    if not m or float(m[1]) > 100:
        raise ValueError(texte)
    return float(m[1])


class Fraction(ValueError):
    """Deux valeurs sous 1, l'une au moins décimale : la fraction que donne
    la plateforme (`utilization`, 0.54 pour 54 %), lue comme des points, ferait
    partir une session à 89 % réels (revue de L-0059)."""


def _pas_une_fraction(textes: list[str], valeurs: tuple[float, float]) -> tuple[float, float]:
    if all(v < 1 for v in valeurs) and any("." in t for t in textes):
        raise Fraction(",".join(textes))
    return valeurs


def note_fraction(erreur: ValueError) -> str:
    """Ce qu'ajoute au refus d'un `--usage` ou d'un `--cost` illisible une
    valeur donnée en fraction ; rien sinon."""
    if not isinstance(erreur, Fraction):
        return ""
    return trad(" ; ces valeurs, sous 1, sont des fractions, comme la plateforme les donne (`utilization` : 0.54 "
                "pour 54 %) : les multiplier par 100")


Mesure = tuple[tuple[float, datetime | None], tuple[float, datetime | None]]


def lire_mesure(texte: str) -> Mesure | None:
    """L'utilisation de chaque fenêtre, les cinq heures puis la semaine,
    chacune avec sa remise à zéro quand elle est donnée (B-0417) : `26,40`,
    `26@1764370800,40@2026-12-01T08:00:00Z`, ou telle que la ligne d'une
    entrée l'écrit, `26 % @ 2026-12-06T17:30:00Z, 40 %` ; `unknown` (ou
    `inconnue`) rend `None`. `ValueError` sinon, `Fraction` pour deux
    valeurs sous 1 dont l'une décimale."""
    t = memoire.nettoyer(texte)
    if langue.valeur(t) == "inconnue":
        return None
    morceaux = t.split(",")
    if len(morceaux) != 2:
        raise ValueError(texte)
    valeurs, res = [], []
    for m in morceaux:
        valeur, sep, remise = m.partition("@")
        valeurs.append(valeur)
        res.append((_pourcentage(valeur), _remise(remise) if sep else None))
    _pas_une_fraction(valeurs, (res[0][0], res[1][0]))
    return res[0], res[1]


def lire_pourcentages(texte: str) -> tuple[float, float] | None:
    """Deux pourcentages, les cinq heures puis la semaine : `26,40`, ou tels
    que la ligne d'une entrée les écrit, `26 %, 40 %`, la remise à zéro de
    chacun laissée ; `unknown` (ou `inconnue`) rend `None`. `ValueError`
    sinon, `Fraction` pour deux valeurs sous 1 dont l'une décimale."""
    m = lire_mesure(texte)
    return None if m is None else (m[0][0], m[1][0])


def _remise(texte: str) -> datetime:
    t = texte.strip()
    try:
        if t.isascii() and t.isdigit():
            return datetime.fromtimestamp(int(t), timezone.utc)
        return heure(t)
    except (OverflowError, OSError) as e:
        raise ValueError(texte) from e


def lire_heure(texte: str) -> datetime:
    """Une heure donnée en secondes depuis 1970 ou en ISO, en UTC ;
    `ValueError` sinon."""
    return _remise(texte)


def lire_utilisation(texte: str) -> tuple[tuple[float, datetime], tuple[float, datetime]]:
    """L'utilisation de chaque fenêtre et sa remise à zéro, les cinq heures
    puis la semaine : `68@1764370800,40@2026-12-01T08:00:00Z`, la remise à
    zéro en secondes depuis 1970 ou en heure ISO, en UTC. `ValueError`
    sinon, `Fraction` pour deux valeurs sous 1 dont l'une décimale."""
    morceaux = texte.split(",")
    if len(morceaux) != 2:
        raise ValueError(texte)
    res, valeurs = [], []
    for m in morceaux:
        valeur, sep, remise = m.partition("@")
        if not sep:
            raise ValueError(texte)
        valeurs.append(valeur)
        res.append((_pourcentage(valeur), _remise(remise)))
    _pas_une_fraction(valeurs, (res[0][0], res[1][0]))
    return res[0], res[1]


def _nombre(v: float) -> str:
    return f"{round(v, 1):g}"


def _pc(v: float, lg: str | None = None) -> str:
    """Un pourcentage dans une langue, celle des messages par défaut : `26 %`
    en français, `26%` en anglais."""
    return f"{_nombre(v)} %" if (lg or messages.langue()) == "fr" else f"{_nombre(v)}%"


def texte_pourcentages(valeurs: tuple[float, float] | None, lg: str) -> str:
    """La valeur de `utilisation-début` ou `utilisation-fin`, dans la langue
    de la mémoire, sans remise à zéro : `26 %, 40 %`, ou `inconnue`."""
    return texte_mesure(None if valeurs is None else ((valeurs[0], None), (valeurs[1], None)), lg)


def texte_mesure(mesure: Mesure | None, lg: str) -> str:
    """La valeur de `utilisation-début` ou `utilisation-fin`, dans la langue
    de la mémoire, chaque remise à zéro donnée notée après son
    pourcentage : `26 % @ 2026-12-06T17:30:00Z, 40 %`, ou `inconnue`."""
    if mesure is None:
        return langue.mot(langue.VALEURS, "inconnue", lg)
    return ", ".join(_pc(v, lg) + (f" @ {r.strftime(FORMAT_HEURE)}" if r else "") for v, r in mesure)


def _mesure(e: memoire.Entree, cle: str) -> Mesure | None:
    try:
        return lire_mesure(e.meta.get(cle, ""))
    except ValueError:
        return None


# Deux remises à zéro d'une fenêtre qui diffèrent de plus d'une minute
# sont deux fenêtres.
MEME_FENETRE = timedelta(minutes=1)


def _deux_fenetres(d: tuple[float, datetime | None], f: tuple[float, datetime | None]) -> bool:
    """Le début et la fin notent chacun sa remise à zéro, et elles
    diffèrent : l'entrée court sur deux fenêtres (B-0417)."""
    return d[1] is not None and f[1] is not None and abs(f[1] - d[1]) > MEME_FENETRE


def cout_mesure(e: memoire.Entree) -> tuple[float | None, float | None]:
    """Le coût d'une entrée du backlog, fenêtre par fenêtre : son utilisation
    à la fin moins celle du début. `None` pour une fenêtre inconnue à l'un
    des deux bouts, dont les deux remises à zéro notées diffèrent (B-0417),
    ou remise à zéro pendant l'entrée (un écart négatif) : elle ne compte
    pas."""
    debut, fin = _mesure(e, "utilisation-debut"), _mesure(e, "utilisation-fin")
    if debut is None or fin is None:
        return None, None
    return tuple(None if _deux_fenetres(d, f) or f[0] < d[0] else f[0] - d[0] for d, f in zip(debut, fin))


def ligne_du_cout(e: memoire.Entree) -> str:
    """Le coût d'une entrée close avec son utilisation, que `socle close`
    imprime pour l'entrée du journal de la clôture."""
    debut, fin = _mesure(e, "utilisation-debut"), _mesure(e, "utilisation-fin")
    if debut is None or fin is None:
        return trad("coût de `{id}` : inconnu, faute de l'utilisation de chaque fenêtre à son départ et à sa fin",
                    id=e.id)
    morceaux = []
    for nom, d, f in zip(FENETRES, debut, fin):
        if _deux_fenetres(d, f):
            morceaux.append(trad("{fenetre} inconnu, le lot courant sur deux fenêtres ({debut} → {fin}), qui ne "
                                 "compte pas", fenetre=trad(nom), debut=_pc(d[0]), fin=_pc(f[0])))
        elif f[0] >= d[0]:
            morceaux.append(trad("{fenetre} +{ecart} points ({debut} → {fin})", fenetre=trad(nom),
                                 ecart=_nombre(f[0] - d[0]), debut=_pc(d[0]), fin=_pc(f[0])))
        else:
            morceaux.append(trad("{fenetre} remise à zéro pendant le lot ({debut} → {fin}), qui ne compte pas",
                                 fenetre=trad(nom), debut=_pc(d[0]), fin=_pc(f[0])))
    return trad("coût de `{id}` : {couts} — pour l'entrée du journal de la clôture", id=e.id,
                couts=", ".join(morceaux))


def _numero(e: memoire.Entree) -> int:
    return int(re.sub(r"\D", "", e.id) or 0)


def estimer(mem: memoire.Memoire) -> tuple[tuple[float, memoire.Entree] | None,
                                           tuple[float, memoire.Entree] | None]:
    """Le coût estimé du prochain lot, fenêtre par fenêtre : le plus grand
    coût des trois lots clos les plus récents, par numéro, dont cette fenêtre
    compte, avec le lot qui le donne ; `None` sans aucun."""
    lots = sorted((e for e in mem.entrees("L") if e.statut in memoire.BACKLOG_CLOS),
                  key=_numero, reverse=True)
    couts = [(cout_mesure(e), e) for e in lots]
    res = []
    for k in range(len(FENETRES)):
        mesures = [(c[k], ident) for c, ident in couts if c[k] is not None][:LOTS_DE_L_ESTIMATION]
        res.append(max(mesures, key=lambda m: m[0]) if mesures else None)
    return res[0], res[1]


def _a_la_minute(t: datetime) -> datetime:
    """`t` arrondi à la minute au-dessus."""
    t = t.astimezone(timezone.utc).replace(microsecond=0)
    return t if t.second == 0 else t.replace(second=0) + timedelta(minutes=1)


def minute_qui_suit(t: datetime) -> datetime:
    return _a_la_minute(t + timedelta(minutes=1))


@dataclass
class Depart:
    """L'heure de départ d'une session programmée, et le jugement de chaque
    fenêtre qui la donne."""

    heure: datetime
    motifs: list[str]


def plafond_de_la_semaine(projet: config.Projet) -> float | None:
    """Le plafond de la semaine que règle la politique (`[handoff]
    week_ceiling`), en % ; `None` sans réglage, celui de `PLAFONDS`. Refusé,
    par `PassationRefusee`, hors d'un nombre de plus de 0 à 100."""
    v = projet.pol("handoff", "week_ceiling")
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 < v <= SANS_PLAFOND:
        raise PassationRefusee(trad("{cle} de la politique vaut {valeur} : un pourcentage, plus de 0 et au plus 100 "
                                    "(100 : la semaine ne borne pas) ; l'humain le corrige dans `.socle/policy.toml`",
                                    cle=CLE_DU_PLAFOND, valeur=repr(v)))
    return float(v)


def verifier_le_cout(cout: tuple[float, float], plafonds: tuple[float, float] = PLAFONDS) -> None:
    """Refuse, par `PassationRefusee`, un coût qui ne tient dans aucune
    fenêtre entière (ADR-0120), quelle que soit l'heure de départ, calculée
    ou demandée (la revue de L-0086)."""
    for nom, c, plafond in zip(FENETRES, cout, plafonds):
        if plafond < SANS_PLAFOND and c > plafond:
            raise PassationRefusee(trad("le coût estimé du lot ({fenetre} : {cout} points) ne tient dans aucune "
                                        "fenêtre entière, qui en laisse {plafond} au plus, la marge comprise : le "
                                        "découper en lots plus petits", fenetre=trad(nom), cout=_nombre(c),
                                        plafond=_nombre(plafond)))


def juger_depart(maintenant: datetime, utilisation: tuple[tuple[float, datetime], tuple[float, datetime]],
                 cout: tuple[float, float], plafonds: tuple[float, float] = PLAFONDS) -> Depart:
    """L'heure de départ (ADR-0120) : la minute qui suit si l'utilisation
    plus le coût tient sous le plafond de chaque fenêtre, bornes comprises ;
    sinon la remise à zéro de la fenêtre qui bloque plus cinq minutes, à
    l'heure de laquelle chaque fenêtre se rejuge, celle dont la remise à
    zéro est passée à zéro. Une fenêtre au plafond de 100 ne bloque jamais
    (B-0419). Refusé, par `PassationRefusee`, pour un coût qui ne tient
    dans aucune fenêtre entière."""
    verifier_le_cout(cout, plafonds)

    def tient(k: int, t: datetime) -> bool:
        if plafonds[k] >= SANS_PLAFOND:
            return True
        u, remise = utilisation[k]
        return round((0.0 if remise <= t else u) + cout[k], 6) <= plafonds[k]

    t = minute_qui_suit(maintenant)
    while not all(tient(k, t) for k in range(len(FENETRES))):
        # Une fenêtre qui bloque se remet à zéro après `t` : `t` avance
        # strictement, et chaque fenêtre ne bloque qu'une fois.
        t = max(_a_la_minute(utilisation[k][1] + APRES_LA_REMISE) for k in range(len(FENETRES))
                if not tient(k, t))
    motifs = []
    for k, (nom, (u, remise), c, plafond) in enumerate(zip(FENETRES, utilisation, cout, plafonds)):
        total = round(u + c, 6)
        if plafond >= SANS_PLAFOND:
            motifs.append(trad("{fenetre} : {u} + {c} = {total}, sans plafond : {cle} vaut 100 dans la politique",
                               fenetre=trad(nom), u=_pc(u), c=_nombre(c), total=_pc(total), cle=CLE_DU_PLAFOND))
        elif total <= plafond:
            motifs.append(trad("{fenetre} : {u} + {c} = {total}, sous {plafond}", fenetre=trad(nom),
                               u=_pc(u), c=_nombre(c), total=_pc(total), plafond=_pc(plafond)))
        elif k == SEMAINE:
            # Le départ qui recule sur la semaine nomme la clé qui le règle.
            motifs.append(trad("{fenetre} : {u} + {c} = {total}, au-delà de {plafond}, le plafond de la semaine "
                               "({cle} de la politique ; 100 : la semaine ne borne pas) : le départ suit sa remise à "
                               "zéro, à {remise}", fenetre=trad(nom), u=_pc(u), c=_nombre(c), total=_pc(total),
                               plafond=_pc(plafond), cle=CLE_DU_PLAFOND, remise=remise.strftime(FORMAT_HEURE)))
        else:
            motifs.append(trad("{fenetre} : {u} + {c} = {total}, au-delà de {plafond} : le départ suit sa remise à "
                               "zéro, à {remise}", fenetre=trad(nom), u=_pc(u), c=_nombre(c), total=_pc(total),
                               plafond=_pc(plafond), remise=remise.strftime(FORMAT_HEURE)))
    return Depart(t, motifs)


def depart_a_programmer(p: memoire.Passation, maintenant: datetime | None = None) -> datetime | None:
    """L'heure que la tâche programmée reçoit (`run_once_at`) : le départ de
    la passation, ou la minute qui suit quand il est passé ; jamais dans le
    passé. `None` sans départ."""
    if p.depart is None:
        return None
    return max(p.depart, minute_qui_suit(maintenant or datetime.now(timezone.utc)))


@dataclass
class Verdict:
    """Le jugement de la garde : ses raisons de refuser, ou la référence où
    la session neuve se place, et sa tête ; `a_fusionner`, la branche par
    défaut quand elle a avancé sans toucher au lot de la passation, que la
    session fusionne dans la sienne, la passation retirée (B-0525)."""

    refus: list[str] = field(default_factory=list)
    place: str | None = None
    sha: str | None = None
    a_fusionner: str | None = None


@dataclass
class Connue:
    """Une passation que l'origine connaît : les branches distantes qui la
    portent à leur tête, et les commits qui l'ont retirée, avec leur date."""

    passation: memoire.Passation
    tetes: list[str] = field(default_factory=list)
    retraits: list[tuple[str, int]] = field(default_factory=list)


@dataclass
class Trouvee:
    """Ce que `check` sans argument trouve : la passation la plus récente,
    `None` quand aucune n'attend, et le verdict de sa garde."""

    passation: memoire.Passation | None
    verdict: Verdict


def lot_de_l_etat(racine: Path) -> tuple[str | None, list[str], bool]:
    """Le prochain lot que l'état donne, ce qui lui reste dans l'ordre de son
    `après`, et si l'agent a de quoi avancer sans l'humain (B-0473) : une
    tâche du lot à reprendre (prête, ou en cours), le lot dont tout ce qu'il
    attend est clos, qui n'attend plus que sa revue, sa livraison et sa
    clôture, ou une tâche prête hors de lui ; une tâche pour l'humain
    (`pour : humain`) ne compte pas. Sans lot, aucun identifiant, et s'il
    reste au backlog une tâche prête qui ne revient pas à l'humain."""
    o = memoire.ordre(memoire.Memoire.charger(racine))
    if o is None:
        return None, [], False
    hors = any(not memoire.pour_l_humain(e) for e in (*o.prets, *o.basses))
    if o.lot is None:
        return None, [], hors
    reste = [(i, a) for i, a in o.avancement if a not in memoire.CLOS_DANS_UN_LOT]
    return o.lot.id, [i for i, _ in reste], not reste or hors or any(a in A_REPRENDRE for _, a in reste)


def branche_de_travail(racine: Path) -> str:
    """La branche que la passation nomme, où elle se pousse : celle que la
    branche courante suit sur l'origine, sauf la branche par défaut, d'où
    une branche de travail part sans y pousser ; sinon le nom de la branche
    courante. Refusé hors de toute branche."""
    branche = outils.branche_courante(racine)
    if not branche:
        raise PassationRefusee(trad("la tête est détachée, sur aucune branche : se placer d'abord sur la branche de "
                                    "travail, que la passation nomme"))
    suivie = outils.git(racine, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}",
                        check=False).strip()
    if suivie.startswith(f"{DISTANT}/") and suivie != outils.branche_par_defaut(racine):
        return suivie.removeprefix(f"{DISTANT}/")
    return branche


def ecrire(projet: config.Projet, chaine: int = 0, attente: str | None = None, programmee: bool = False,
           maintenant: datetime | None = None,
           utilisation: tuple[tuple[float, datetime], tuple[float, datetime]] | None = None,
           cout: tuple[float, float] | None = None, demande: datetime | None = None) -> memoire.Passation:
    """Écrit la passation (`memory/handoff.md`), dans la langue de la
    mémoire, et la rend. `chaine` : les lots menés sans message de
    l'humain, le lot en cours compris ; la passation que l'humain fait
    reprendre porte 0. `programmee` : refusé à la borne de la chaîne ou quand
    rien n'avance sans l'humain (`lot_de_l_etat`), sauf la revue de cap due ; puis sans `utilisation` (celle de chaque
    fenêtre et sa remise à zéro), sans `cout` ni lot clos qui le mesure, ou
    pour un coût qui ne tient dans aucune fenêtre ; sinon, la passation
    porte son heure de départ et ses chiffres (ADR-0120). `demande` :
    l'heure de départ que l'humain a demandée, écrite telle quelle à la
    place de celle qui se calcule, refusée passée (B-0460). Réécrite, elle
    reçoit une heure nouvelle ; programmée sans `utilisation`, `cout` ni
    `demande`, sur une passation programmée de la même branche dont le
    départ est à venir, elle garde ce départ et ses chiffres (ADR-0155)."""
    racine = projet.racine
    if chaine < 0:
        raise PassationRefusee(trad("`--chain` compte des lots : 0 ou plus"))
    if chaine and not programmee:
        raise PassationRefusee(trad("la passation que l'humain fait reprendre porte la chaîne 0, que sa demande remet "
                                    "à zéro : `--chain` va avec `--scheduled`"))
    if (utilisation or cout) and not programmee:
        raise PassationRefusee(trad("l'heure de départ ne se calcule que pour une session programmée : `--usage` et "
                                    "`--cost` vont avec `--scheduled`"))
    if demande and not programmee:
        raise PassationRefusee(trad("l'heure de départ demandée ne vaut que pour une session programmée : `--start` "
                                    "va avec `--scheduled`"))
    if programmee and chaine >= BORNE_DE_LA_CHAINE:
        raise PassationRefusee(trad("chaîne : {n} lots menés sans message de l'humain, sa borne est {borne} : ne rien "
                                    "programmer ; écrire la passation sans `--scheduled`, et le récap dit à l'humain "
                                    "de demander la reprise dans une session neuve",
                                    n=chaine, borne=BORNE_DE_LA_CHAINE))
    if not outils.a_des_commits(racine):
        raise PassationRefusee(trad("aucun commit : rien à passer"))
    branche = branche_de_travail(racine)
    from socle import state as etat

    # La revue de cap due est un travail que l'agent mène seul, sans tâche
    # (B-0488).
    if programmee and not lot_de_l_etat(racine)[2] and \
            etat.revue_de_cap_due(projet, memoire.Memoire.charger(racine)) is None:
        raise PassationRefusee(trad("le prochain lot n'a aucune tâche prête dans l'état (une décision revient à "
                                    "l'humain, ou rien n'est prêt) : ne rien programmer ; écrire la passation sans "
                                    "`--scheduled`, et le récap dit à l'humain de demander la reprise dans une "
                                    "session neuve"))
    quand = (maintenant or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    chemin = racine / projet.chemins.passation
    avant = memoire.lire_passation(chemin.read_text(encoding="utf-8"))[0] if chemin.is_file() else None
    if avant and avant.ecrite >= quand:
        quand = avant.ecrite + timedelta(seconds=1)
    # Récrite sans aucun chiffre, la passation programmée de la même branche
    # dont le départ est à venir garde son départ et ses chiffres : la
    # tâche programmée est déjà à cette heure (B-0485).
    gardee = avant if (programmee and utilisation is None and cout is None and demande is None
                       and avant is not None and avant.depart is not None and avant.branche == branche
                       and avant.depart > quand) else None
    if programmee and utilisation is None and gardee is None:
        raise PassationRefusee(trad("une session programmée part sur l'utilisation de chaque fenêtre : `--usage "
                                    "<cinq heures>@<remise à zéro>,<semaine>@<remise à zéro>`, en % (la fraction "
                                    "`utilization` que donne la plateforme, fois 100), la remise à zéro en secondes "
                                    "depuis 1970 ou en heure ISO, en UTC"))
    lg = langue.du_projet(projet)
    attente = (attente or "").strip().rstrip(".") or langue.mot(langue.TEXTES, "rien", lg)
    attente = langue.mot(langue.TEXTES, "attente-passation", lg).format(attente=attente)
    if gardee is not None:
        p = memoire.Passation(quand, branche, chaine, attente, depart=gardee.depart,
                              motifs=(trad("le départ de la passation écrite à {heure}, gardé avec ses chiffres : il "
                                           "est à venir, sur la même branche", heure=gardee.heure),),
                              utilisation=gardee.utilisation, cout=gardee.cout, plafond=gardee.plafond)
        outils.ecrire(chemin, memoire.texte_passation(p, lg))
        return p
    sources = ["--cost"] * len(FENETRES)
    if programmee and cout is None:
        estime = estimer(memoire.Memoire.charger(racine))
        manquent = [trad(nom) for nom, e in zip(FENETRES, estime) if e is None]
        if manquent:
            raise PassationRefusee(trad("le coût du prochain lot ne s'estime pas : aucun lot clos ne mesure son coût "
                                        "({fenetres}), par `socle start` puis `socle close` avec `--usage` ; `--cost "
                                        "<cinq heures>,<semaine>` le donne, en points de chaque fenêtre",
                                        fenetres=", ".join(manquent)))
        cout = tuple(e[0] for e in estime)
        sources = [e[1].id for e in estime]
    # Le plafond de la semaine que règle la politique : la passation le
    # note, et seulement lui ; sans réglage, elle reste telle qu'avant.
    semaine = plafond_de_la_semaine(projet) if programmee else None
    if demande is not None:
        # L'heure seule se prend telle quelle : un lot qui ne tient dans
        # aucune fenêtre entière reste refusé (la revue de L-0086).
        verifier_le_cout(cout, PLAFONDS if semaine is None else (PLAFONDS[0], semaine))
        demande = demande.astimezone(timezone.utc)
        if demande <= quand:
            raise PassationRefusee(trad("--start {heure} : l'heure de départ demandée est passée (il est {maintenant}, "
                                        "en UTC)", heure=demande.strftime(FORMAT_HEURE),
                                        maintenant=quand.strftime(FORMAT_HEURE)))
        depart = Depart(_a_la_minute(demande) if _a_la_minute(demande) > quand else minute_qui_suit(quand),
                        [trad("l'heure demandée par l'humain, écrite sans calcul")])
    else:
        depart = juger_depart(quand, utilisation, cout,
                              PLAFONDS if semaine is None else (PLAFONDS[0], semaine)) if programmee else None
    chiffres = {}
    if depart:
        chiffres = {"depart": depart.heure, "motifs": tuple(depart.motifs),
                    "utilisation": ", ".join(f"{_pc(u, lg)} @ {r.strftime(FORMAT_HEURE)}" for u, r in utilisation),
                    "cout": ", ".join(f"{_pc(c, lg)} ({s})" for c, s in zip(cout, sources)),
                    "plafond": "" if semaine is None else _pc(semaine, lg)}
    p = memoire.Passation(quand, branche, chaine, attente, **chiffres)
    outils.ecrire(chemin, memoire.texte_passation(p, lg))
    return p


def _branches_distantes(racine: Path, contient: str | None = None) -> list[str]:
    """Les branches distantes de l'origine, par leur nom court
    (`origin/main`), sans la référence symbolique `origin/HEAD` ; avec
    `contient`, celles qui portent ce commit."""
    options = ["--contains", contient] if contient else []
    sortie = outils.git(racine, "for-each-ref", *options, "--format=%(refname)%00%(symref)",
                        f"refs/remotes/{DISTANT}/", check=False)
    res = []
    for ligne in sortie.splitlines():
        nom, _, symbolique = ligne.partition("\0")
        if nom and not symbolique:
            res.append(nom.removeprefix("refs/remotes/"))
    return res


def _ancetre(racine: Path, a: str, b: str) -> bool:
    return outils.git_reussit(racine, "merge-base", "--is-ancestor", a, b)


def _descendent(racine: Path, tete: str, branche: str, shas: list[str]) -> bool:
    """Si chacun de ces commits de `branche` descend de `tete` : sur le
    chemin d'ascendance de l'une à l'autre (un appel git)."""
    chemin = set(outils.git(racine, "rev-list", "--ancestry-path", f"{tete}..{branche}", check=False).split())
    return bool(shas) and all(sha in chemin for sha in shas)


def _ecrits_depuis(racine: Path, branche: str, tete: str, seuil: int, memoire_: str) -> list[tuple[str, str]]:
    """Les commits de `branche`, hors des fusions, datés d'après `seuil`, qui
    touchent la mémoire sans être des ancêtres de `tete` : leur SHA et leur
    sujet, le dernier d'abord."""
    quand = datetime.fromtimestamp(seuil, timezone.utc).strftime(FORMAT_HEURE)
    sortie = outils.git(racine, "log", "--no-merges", "--full-history", f"--since={quand}",
                        "--format=%H%x00%ct%x00%s", branche, f"^{tete}", "--", memoire_, check=False)
    commits = [c.split("\0") for c in sortie.splitlines() if c.count("\0") == 2]
    return [(sha, sujet) for sha, date, sujet in commits if int(date) > seuil]


def _de_sa_branche(projet: config.Projet, tete: str, defaut: str, shas: list[str]) -> bool:
    """Si la branche par défaut a reçu, dans ces commits, la suite de la
    branche de la passation, dont `tete` est le commit (B-0525) : l'un d'eux
    descend de `tete`, sans descendre du commit qui l'a fait entrer dans la
    branche par défaut, d'où partent les sessions d'après ; ou un squash ou
    un rebase y a porté la passation même, que la fusion rendrait à la
    session qui vient de la retirer. Quand `tete` est ce squash ou ce rebase,
    posé sur la branche par défaut, seule la session que nomment les commits
    distingue la suite de la session d'avant (ADR-0184) : la même, ou un
    commit sans nom, et l'on tient la passation pour continuée."""
    racine, chemin = projet.racine, projet.chemins.passation
    droite = outils.git(racine, "rev-list", "--first-parent", defaut, check=False).split()
    if tete in droite:
        partie = sessions.nommee_par(racine, tete)
        return partie is None or any(sessions.nommee_par(racine, sha) in (None, partie) for sha in shas)
    suite = set(outils.git(racine, "rev-list", "--ancestry-path", f"{tete}..{defaut}", check=False).split())
    entree = next((sha for sha in reversed(droite) if sha in suite), None)
    if entree is None:
        return outils.lire_a(racine, defaut, chemin) == outils.lire_a(racine, tete, chemin)
    return any(sha in suite and not _descendent(racine, entree, defaut, [sha]) for sha in shas)


def _lot_inchange(racine: Path, tete: str, defaut: str) -> bool:
    """Si la branche par défaut n'a pas touché au lot de la passation, dont
    `tete` est le commit (B-0525) : le lot que l'état donnait à ce commit et
    ses tâches, ouvertes ou closes, ont le même texte dans leur ancêtre
    commun et dans la branche par défaut. Une session qui mène le lot le
    marque en cours, ou en clôt les tâches. Faux sans lot, ou sans ancêtre
    commun : rien ne dit alors ce qui attend."""
    ordre = memoire.ordre(memoire.Memoire.charger(racine, tete))
    ancetre = outils.git(racine, "merge-base", tete, defaut, check=False).strip()
    if ordre is None or ordre.lot is None or not ancetre:
        return False
    ids = [ordre.lot.id, *(i for i in memoire.dependances(ordre.lot) if memoire.type_d_id(i) == "T")]
    avant, apres = (memoire.Memoire.charger(racine, rev).definitions() for rev in (ancetre, defaut))
    return all([e.texte.strip() for e in avant.get(i, [])] == [e.texte.strip() for e in apres.get(i, [])] for i in ids)


def _retraits(racine: Path, chemin: str, ou: str = f"--remotes={DISTANT}") -> list[tuple[str, int, str]]:
    """Les commits des branches distantes, ou de l'option `ou` de `git log`,
    qui retirent la passation : leur SHA, leur date et le texte retiré, lu dans
    leur diff (un appel git)."""
    sortie = outils.git(racine, "log", ou, "--no-merges", "--full-history", "--diff-filter=D",
                        "--no-renames", "--no-color", "--no-ext-diff", "--format=%x01%H %ct", "-p", "--", chemin,
                        check=False)
    res, sha, date, lignes, hunk = [], None, 0, [], False
    for ligne in sortie.splitlines():
        if ligne.startswith("\x01"):
            if sha:
                res.append((sha, date, "\n".join(lignes)))
            sha, date = ligne[1:].split()[0], int(ligne[1:].split()[1])
            lignes, hunk = [], False
        elif ligne.startswith("diff --git"):
            hunk = False
        elif ligne.startswith("@@"):
            hunk = True
        elif hunk and ligne.startswith("-"):
            lignes.append(ligne[1:])
    if sha:
        res.append((sha, date, "\n".join(lignes)))
    return res


def connues(projet: config.Projet) -> dict[tuple[datetime, str], Connue]:
    """Les passations que le clone sait de l'origine, sans `git fetch`, par
    leur estampille : à la tête de chaque branche distante, la branche par
    défaut comprise, et celles qu'un commit d'une branche distante a
    retirées."""
    racine, chemin = projet.racine, projet.chemins.passation
    res: dict[tuple[datetime, str], Connue] = {}
    branches = _branches_distantes(racine)
    for branche in branches:
        texte = outils.lire_a(racine, branche, chemin)
        p = memoire.lire_passation(texte)[0] if texte else None
        if p:
            res.setdefault(p.estampille, Connue(p)).tetes.append(branche)
    for sha, date, texte in (_retraits(racine, chemin) if branches else []):
        p = memoire.lire_passation(texte)[0]
        if p:
            res.setdefault(p.estampille, Connue(p)).retraits.append((sha, date))
    return res


def _derniere(toutes: dict[tuple[datetime, str], Connue]) -> Connue | None:
    """La plus récente, par son heure `écrite` : la seule qui compte."""
    return max(toutes.values(), key=lambda c: c.passation.estampille) if toutes else None


def _ecrite_par(racine: Path, rev: str, p: memoire.Passation, chemin: str) -> str | None:
    """Le dernier commit de `rev`, hors des fusions, qui a écrit cette
    estampille : celui de la passation, ou le commit de squash ou de rebase
    qui l'a portée ; `None` s'il n'y en a pas."""
    shas = outils.git(racine, "log", "--no-merges", "--full-history", "--format=%H", rev, "--", chemin,
                      check=False).split()
    for sha in shas[:LUS_AU_PLUS]:
        texte = outils.lire_a(racine, sha, chemin)
        q = memoire.lire_passation(texte)[0] if texte else None
        if q and q.estampille == p.estampille:
            return sha
    return None


def _locale(projet: config.Projet, toutes: dict[tuple[datetime, str], Connue]) -> list[str]:
    """La vérification de la session qui part, après son push : la
    passation de ce clone, commitée, poussée, et rien après elle qui ne soit
    sur l'origine. Rien à dire sans passation dans ce clone."""
    racine, chemin = projet.racine, projet.chemins.passation
    texte = outils.lire_a(racine, None, chemin)
    if texte is None:
        return []
    sales = [l[3:] for l in outils.git(racine, "status", "--porcelain", "--untracked-files=no",
                                       check=False).splitlines() if l.strip()]
    if not outils.git_reussit(racine, "ls-files", "--error-unmatch", "--", chemin):
        sales.append(chemin)
    if sales:
        return [trad("des changements ne sont pas commités ({chemins}) : les commiter, la passation en dernier, puis "
                     "pousser ; la session neuve ne repart que du dépôt", chemins=", ".join(sorted(set(sales))))]
    p = memoire.lire_passation(texte)[0]
    if p is None:
        return []  # sa forme se juge par `memoire.format`
    porteur = _ecrite_par(racine, "HEAD", p, chemin)
    # Poussée : l'origine la connaît (en tête d'une branche, ou retirée), ou
    # le commit qui l'a écrite est sur une de ses branches, même réécrite
    # depuis par un commit qui la modifie, dans un clone resté en retard sur
    # sa branche (B-0437).
    if p.estampille not in toutes and not (porteur and _branches_distantes(racine, contient=porteur)):
        return [trad("la passation de ce clone, écrite à {heure}, n'est pas poussée : aucune branche de {distant} ne "
                     "la porte ; pousser, puis relancer `socle handoff check`", heure=p.heure, distant=DISTANT)]
    apres = outils.git(racine, "rev-list", "HEAD", f"^{porteur}", "--not", f"--remotes={DISTANT}",
                       check=False).split() if porteur else []
    if apres:
        return [trad("la tête locale {sha} n'est pas poussée : {n} commit(s) après la passation de ce clone ne sont "
                     "sur aucune branche de {distant} ; un commit nécessaire après la passation la réécrit, puis se "
                     "pousse", sha=apres[0][:10], n=len(apres), distant=DISTANT)]
    return []


def trouver(projet: config.Projet) -> Trouvee:
    """La passation qui attend, après `git fetch`, et le verdict de sa
    garde : la plus récente que l'origine connaît ; reprise, refusée tant
    que son retrait n'est pas dans la branche par défaut ; sinon, sa garde
    sur `origin/<sa branche>`, sa tête le dernier commit qui a écrit son
    estampille, son heure `écrite`. Sa branche supprimée, la tête est le
    commit de la branche par défaut qui l'y a portée. Apporté par un commit
    de fusion, c'est celui de la session qui part, dont les ancêtres sont ce
    qu'elle avait sous les yeux ; posé sur la branche par défaut même, par
    un squash ou un rebase, ses ancêtres portent aussi le travail des
    autres, et la garde les juge (B-0523)."""
    racine, chemin = projet.racine, projet.chemins.passation
    toutes = connues(projet)
    refus = _locale(projet, toutes)
    c = _derniere(toutes)
    if c is None:
        return Trouvee(None, Verdict(refus))
    p, defaut = c.passation, outils.branche_par_defaut(racine)
    ref = f"{DISTANT}/{p.branche}"
    if c.retraits:
        if defaut and any(_ancetre(racine, sha, defaut) for sha, _ in c.retraits):
            return Trouvee(None, Verdict(refus))
        sha, date = max(c.retraits, key=lambda r: r[1])
        refus.append(trad("la passation écrite à {heure} sur {ref} est déjà reprise : {branches} porte son retrait "
                          "({sha}, {quand}), qui n'est pas encore dans {defaut} : une autre session y travaille",
                          heure=p.heure, ref=ref, branches=", ".join(_branches_distantes(racine, sha)), sha=sha[:10],
                          quand=datetime.fromtimestamp(date, timezone.utc).strftime(FORMAT_HEURE),
                          defaut=defaut or trad("la branche par défaut")))
        return Trouvee(p, Verdict(refus))
    tete = _ecrite_par(racine, ref, p, chemin) if outils.rev_existe(racine, ref) else None
    ancetres = False
    if tete is None and defaut:
        tete = _ecrite_par(racine, defaut, p, chemin)
        ancetres = tete in outils.git(racine, "rev-list", "--first-parent", defaut, check=False).split()
    if tete is None:
        refus.append(trad("la passation écrite à {heure} sur {ref} n'a été écrite par aucun commit de {ref} ni de "
                          "{defaut} : `git fetch {distant}` d'abord", heure=p.heure, ref=ref,
                          defaut=defaut or trad("la branche par défaut"), distant=DISTANT))
        return Trouvee(p, Verdict(refus))
    verdict = juger(projet, ref, tete, p.ecrite, ancetres=ancetres, passation=True)
    if refus:
        verdict = Verdict(refus + verdict.refus)
    return Trouvee(p, verdict)


# Ce qu'une session charge à son démarrage, et qu'elle ne relit pas quand
# elle se place ensuite sur la passation : ses instructions, ses skills et
# ses hooks (B-0374).
LUS_AU_DEMARRAGE = (config.INSTRUCTIONS, "CLAUDE.md", ".claude/")
# Les fichiers changés que l'alerte nomme, au plus.
NOMMES_AU_PLUS = 10


def retard(projet: config.Projet, toutes: dict[tuple[datetime, str], Connue] | None = None
           ) -> tuple[str, str, list[str]] | None:
    """La tête locale en retard sur la passation qui attend, d'après le clone
    tel qu'il est (B-0374) : la branche distante qui la porte, la tête
    locale, et les fichiers d'instructions, de skills et de hooks qui
    changent entre les deux ; `None` quand aucune n'attend, ou que la tête
    locale n'est pas un ancêtre strict de cette branche."""
    c = _derniere(connues(projet) if toutes is None else toutes)
    if c is None or c.retraits or not c.tetes:
        return None
    racine = projet.racine
    voulue = f"{DISTANT}/{c.passation.branche}"
    ref = voulue if voulue in c.tetes else sorted(c.tetes)[0]
    tete = outils.git(racine, "rev-parse", "--verify", "-q", "HEAD^{commit}", check=False).strip()
    if not tete:
        return None
    cible = outils.resoudre(racine, ref)
    if tete == cible or not _ancetre(racine, tete, cible):
        return None
    return ref, tete, _lus_qui_changent(racine, tete, cible)


def _lus_qui_changent(racine: Path, tete: str, cible: str) -> list[str]:
    """Les fichiers d'instructions, de skills et de hooks chargés au
    démarrage qui changent de `tete` à `cible`."""
    dossiers = tuple(p for p in LUS_AU_DEMARRAGE if p.endswith("/"))
    return [f for f in outils.fichiers_changes(racine, tete, cible) if f in LUS_AU_DEMARRAGE or f.startswith(dossiers)]


def alerte_retard(projet: config.Projet, toutes: dict[tuple[datetime, str], Connue] | None = None) -> str | None:
    """L'alerte que l'état met en tête quand la tête locale est en retard
    sur la passation qui attend ; `None` sinon."""
    r = retard(projet, toutes)
    if r is None:
        return None
    ref, tete, changes = r
    if changes:
        liste = ", ".join(f"`{f}`" for f in changes[:NOMMES_AU_PLUS]) + (" …" if len(changes) > NOMMES_AU_PLUS
                                                                           else "")
        lus = trad("les instructions, les skills et les hooks chargés au démarrage sont ceux d'avant, et changent "
                   "dans {liste} : avant tout travail, lire ce qui change (`git diff {tete} {ref} -- {chemins}`)",
                   liste=liste, tete=tete[:10], ref=ref, chemins=" ".join(LUS_AU_DEMARRAGE))
    else:
        lus = trad("aucun fichier d'instructions, de skills ni de hooks ne change entre les deux")
    return trad("!! LA TÊTE LOCALE ({tete}) EST EN RETARD SUR {ref}, qui porte la passation en attente : la "
                "mémoire lue ici est celle d'avant ; {lus}. La reprise se place sur la référence que la garde nomme "
                "(`socle handoff check`, après `git fetch`).", tete=tete[:10], ref=ref, lus=lus)


def _posee_sur_la_branche_par_defaut(projet: config.Projet, ref: str, ecrite: str, actuelle: str) -> bool:
    """Si `actuelle`, la tête locale de `ref`, n'est que la branche par défaut
    après la fusion de la passation, dont `ecrite` est le commit (B-0541) :
    le clone d'une session cloud garde une référence de la branche que la
    fusion a supprimée, et la pose là. Faux quand ce clone a lui-même poussé
    la branche à cet endroit (son journal de références le dit) : l'origine
    l'a vraiment, et la garde refusera. Faux aussi quand la fusion a porté un
    commit poussé après la passation."""
    racine = projet.racine
    defaut = outils.branche_par_defaut(racine)
    if not defaut or defaut == ref:
        return False
    if outils.git(racine, "reflog", "show", "-1", "--format=%gs", f"refs/remotes/{ref}", "--",
                  check=False).strip() == "update by push":
        return False
    if actuelle not in outils.git(racine, "rev-list", "--first-parent", f"{ecrite}..{defaut}", check=False).split():
        return False
    apres = outils.git(racine, "rev-list", "--no-merges", f"{ecrite}..{actuelle}", check=False).split()
    return not _de_sa_branche(projet, ecrite, defaut, apres)


def caduque(projet: config.Projet, toutes: dict[tuple[datetime, str], Connue] | None = None
            ) -> tuple[str, str, str] | None:
    """La passation en attente que des commits poussés après elle, sans la
    réécrire, rendent caduque, d'après le clone tel qu'il est (B-0412,
    T-0269) : sa branche distante la porte encore, mais sa tête n'est plus le
    commit qui l'a écrite, et la garde de la session suivante la refusera.
    Rend cette branche, ce commit et la tête ; `None` quand aucune n'attend,
    ou qu'elle est à jour."""
    c = _derniere(connues(projet) if toutes is None else toutes)
    if c is None or c.retraits:
        return None
    racine, ref = projet.racine, f"{DISTANT}/{c.passation.branche}"
    if ref not in c.tetes:
        return None
    ecrite = _ecrite_par(racine, ref, c.passation, projet.chemins.passation)
    actuelle = outils.resoudre(racine, ref)
    if ecrite is None or ecrite == actuelle or _posee_sur_la_branche_par_defaut(projet, ref, ecrite, actuelle):
        return None
    return ref, ecrite, actuelle


def alerte_caduque(projet: config.Projet, toutes: dict[tuple[datetime, str], Connue] | None = None) -> str | None:
    """L'avertissement de la fin de tour quand la passation en attente est
    caduque (`caduque`) : il dit la voie, sans rien refuser (D-0268)."""
    r = caduque(projet, toutes)
    if r is None:
        return None
    ref, ecrite, actuelle = r
    n = outils.git(projet.racine, "rev-list", "--count", f"{ecrite}..{actuelle}", check=False).strip() or "?"
    return trad("La passation en attente sur {ref} est caduque : {n} commit(s) poussé(s) après elle (la tête : "
                "{actuelle}) ne la réécrivent pas, et la garde de la session suivante la refusera. Réécrire la "
                "passation (`python3 .socle/socle handoff write`) dans un commit poussé, puis relancer la garde "
                "(`python3 .socle/socle handoff check`).", ref=ref, n=n, actuelle=actuelle[:10])


def ligne_etat(projet: config.Projet, toutes: dict[tuple[datetime, str], Connue] | None = None) -> str | None:
    """La ligne de l'état, d'après le clone tel qu'il est : la passation qui
    attend, la plus récente que l'origine connaît, sans retrait ; `None`
    quand aucune n'attend."""
    c = _derniere(connues(projet) if toutes is None else toutes)
    if c is None or c.retraits:
        return None
    return trad("passation : en attente sur {ref}, écrite à {heure} — une demande de reprendre (« reprends ») la "
                "reprend", ref=f"{DISTANT}/{c.passation.branche}", heure=c.passation.heure)


def juger(projet: config.Projet, ref: str, tete: str, depuis: datetime | None = None,
          ancetres: bool = False, passation: bool = False) -> Verdict:
    """La garde d'une passation, dans la session neuve après `git fetch` :
    refusée si la tête de `ref` n'est plus `tete` (quelqu'un a poussé
    depuis), ou si une autre branche distante porte un commit, hors des
    fusions, daté d'après `depuis` (par défaut, la date de `tete`), qui
    touche la mémoire sans être un ancêtre de `tete` (une autre session
    travaille ; avec `passation`, quand `tete` est le commit d'une
    passation et que tous descendent de lui, le refus dit que la session
    d'avant a continué sans la réécrire, B-0412). Une pull request fusionnée par un commit de fusion pendant
    l'attente fait de `tete` un ancêtre de la branche par défaut : la
    session repart de celle-ci ; fusionnée par squash, son commit refuse.
    Avec `passation`, les commits que la branche par défaut a déjà reçus
    passent, dans elle comme dans une autre branche qui les porte encore,
    quand ils ne viennent pas de la branche de la passation et n'ont pas
    touché à son lot : une mise à jour du socle, par exemple (B-0525).
    Avec `ancetres`, quand `tete` est un squash ou un rebase de la
    passation, ses ancêtres qui touchent la mémoire, écrits (date d'auteur)
    après `depuis`, refusent aussi : la mémoire d'une autre session,
    fusionnée avant lui. Ceux qui nomment la même session que `tete` sont
    de la session qui part, commités entre `handoff write` et la passation,
    puis rejoués par le rebase (B-0523)."""
    racine = projet.racine
    ref = ref.removeprefix("refs/remotes/")
    if not outils.rev_existe(racine, tete):
        return Verdict([trad("--head {tete} est introuvable dans ce clone : `git fetch {distant}` d'abord ; sinon, "
                             "la branche a été réécrite depuis la passation", tete=tete, distant=DISTANT)])
    tete = outils.resoudre(racine, tete)
    defaut = outils.branche_par_defaut(racine)
    fusionnee = bool(defaut) and defaut != ref and _ancetre(racine, tete, defaut)
    refus = []
    if outils.rev_existe(racine, ref):
        actuelle = outils.resoudre(racine, ref)
        if actuelle != tete:
            refus.append(trad("la tête de {ref} est {actuelle}, plus {tete} : quelqu'un a poussé sur {ref} depuis la "
                              "passation", ref=ref, actuelle=actuelle[:10], tete=tete[:10]))
    elif not fusionnee:
        refus.append(trad("{ref} n'existe plus, et {tete} n'est pas dans {defaut} : la pull request a été fusionnée "
                          "par squash, ou la branche supprimée", ref=ref, tete=tete[:10],
                          defaut=defaut or trad("la branche par défaut")))
    seuil = int(depuis.timestamp()) if depuis else int(outils.git(racine, "log", "-1", "--format=%ct", tete).strip())
    quand = datetime.fromtimestamp(seuil, timezone.utc).strftime(FORMAT_HEURE)
    memoire_ = f"{projet.chemins.memoire}/"
    autres = {b: _ecrits_depuis(racine, b, tete, seuil, memoire_) for b in _branches_distantes(racine) if b != ref}
    recus = [sha for sha, _ in autres.get(defaut, [])] if passation else []
    if recus and (_de_sa_branche(projet, tete, defaut, recus) or not _lot_inchange(racine, tete, defaut)):
        recus = []
    for branche, commits in autres.items():
        if all(sha in recus for sha, _ in commits):
            continue
        if passation and _descendent(racine, tete, branche, [sha for sha, _ in commits]):
            # Tous descendent du commit de la passation : la session d'avant
            # a continué sans la réécrire (B-0412). La reprise (`--ref`,
            # `--head`) juge une autre tête, et garde le refus d'une autre
            # session (ADR-0130).
            refus.append(trad("{branche} porte {n} commit(s) daté(s) d'après {heure} qui touche(nt) {memoire}/ et "
                              "descend(ent) de {tete}, le commit de la passation (le dernier : {sha} {sujet}) : la "
                              "session d'avant a continué après sa passation sans la réécrire, et celle-ci n'est plus "
                              "à jour", branche=branche, n=len(commits), heure=quand, memoire=projet.chemins.memoire,
                              tete=tete[:10], sha=commits[0][0][:10], sujet=commits[0][1]))
        else:
            refus.append(trad("{branche} porte {n} commit(s) daté(s) d'après {heure} qui touche(nt) {memoire}/ sans "
                              "être dans {tete} (le dernier : {sha} {sujet}) : une autre session travaille sur le "
                              "projet", branche=branche, n=len(commits), heure=quand, memoire=projet.chemins.memoire,
                              tete=tete[:10], sha=commits[0][0][:10], sujet=commits[0][1]))
    if ancetres:
        sortie = outils.git(racine, "log", "--no-merges", "--full-history", f"--since={quand}",
                            "--format=%H%x00%at%x00%s", tete, "--", memoire_, check=False)
        commits = [c.split("\0") for c in sortie.splitlines() if c.count("\0") == 2]
        partie = sessions.nommee_par(racine, tete)
        commits = [(sha, sujet) for sha, date, sujet in commits if sha != tete and int(date) > seuil
                   and not (partie and sessions.nommee_par(racine, sha) == partie)]
        if commits:
            refus.append(trad("{tete} porte parmi ses ancêtres {n} commit(s) écrit(s) après {heure} qui touche(nt) "
                              "{memoire}/ (le dernier : {sha} {sujet}) : une autre session a travaillé sur le projet "
                              "depuis la passation", tete=tete[:10], n=len(commits), heure=quand,
                              memoire=projet.chemins.memoire, sha=commits[0][0][:10], sujet=commits[0][1]))
    if refus:
        return Verdict(refus)
    place = defaut if fusionnee else ref
    return Verdict([], place, outils.resoudre(racine, place), defaut if recus and not fusionnee else None)


def consigne_de_la_session_creee() -> str:
    """Ce que la session que crée une passation programmée reçoit en
    `append_system_prompt` (B-0444) : la plateforme fait rendre compte à
    sa créatrice toute session créée par `create_session`, sauf avis
    contraire ; après une passation, la créatrice a fini, et ce compte rendu
    la réveille pour rien, son contexte entier relu. Le travail de la
    session se lit dans la mémoire et dans son récap."""
    return trad("Ne rends pas compte à la session qui t'a créée, ni par un message ni autrement : ton travail se "
                "lit dans la mémoire et dans ton récap.")


def _marque_d_archivage(racine: Path) -> Path:
    """La session à qui `archivage_sans_passation` s'est déjà dit, par son
    identifiant : à côté de la trace des hooks, non versionnée."""
    return config.chemin_trace(racine).with_name("archiving-session.txt")


def _marque_de_la_session_d_avant(racine: Path) -> Path:
    """De même, pour `session_d_avant`."""
    return config.chemin_trace(racine).with_name("previous-session.txt")


def _deja_dit(marque: Path, session: str) -> bool:
    """Si la marque nomme cette session. Jamais dit dans ce clone, ou marque
    illisible : le redire ne coûte qu'une lecture."""
    try:
        return bool(session) and marque.read_text(encoding="utf-8").strip() == session
    except (OSError, UnicodeDecodeError):
        return False


def _noter_dit(marque: Path, session: str) -> None:
    if session:
        try:
            marque.parent.mkdir(parents=True, exist_ok=True)
            marque.write_text(session + "\n", encoding="utf-8")
        except OSError:
            pass


def archivage_sans_passation(projet: config.Projet, environnement: dict | None = None) -> str | None:
    """Ce que `socle session-title running` dit, une fois, à une session cloud
    qui n'a repris aucune passation : archiver les sessions terminées du
    projet (B-0493, ADR-0159), que seules les étapes de la garde font
    archiver sinon. `None` hors du cloud, sans adresse du dépôt, quand la
    session l'a déjà reçu, et quand une passation attend, sauf caduque, ou a
    été retirée depuis le départ de la session : la garde donne ses étapes à
    celle qui la reprend."""
    from socle import hooks

    environnement = os.environ if environnement is None else environnement
    racine, adresse = projet.racine, liens.url_depot(projet)
    if environnement.get(hooks.SESSION_CLOUD) != "true" or not adresse:
        return None
    session, marque = environnement.get("CLAUDE_CODE_SESSION_ID", ""), _marque_d_archivage(racine)
    if _deja_dit(marque, session):
        return None
    toutes = connues(projet)
    derniere = _derniere(toutes)
    if derniere is not None and derniere.retraits:
        depart = sessions.depart_de_la_session(racine, environnement)
        if depart and any(date >= int(depart.timestamp()) for _, date in derniere.retraits):
            return None
    elif derniere is not None and caduque(projet, toutes) is None:
        return None
    _noter_dit(marque, session)
    return trad("socle — cette session n'a repris aucune passation : archiver maintenant, une seule fois, les sessions "
                "terminées du projet {depot} (`archive_session`), parmi celles du compte (`list_sessions`, `mine`, "
                "`limit` 10), autres qu'elle-même et non archivées : seulement celles dont `status_bucket` est "
                "`completed`, sans travail non poussé (`unpushed_work`), qu'aucune tâche programmée ne vise "
                "(`list_triggers`), chacune une fois {adresse} lue dans ses sources (`session_context.sources` de "
                "`get_session`). Une session `blocked` ou `review_ready` reste : l'humain y a peut-être une réponse à "
                "donner. La liste mêle tous les projets du compte : en lire la suite, par pages de 20 (`after_id`, le "
                "`last_id` de la page lue), jusqu'à une session de ce projet archivée et créée depuis plus de deux "
                "jours, quatre pages de plus au plus. Le récap nomme celles qu'elle a archivées.",
                depot=sessions.depot(projet), adresse=adresse)


def _portee_sans_reprise(racine: Path, chemin: str, courante: str) -> tuple[memoire.Passation, str] | None:
    """La passation d'une autre session que la tête locale contient, et cette
    session : la dernière écrite avant celles de la session `courante`. `None`
    quand un commit l'a retirée, ce que fait la session qui la reprend, ou quand
    le commit qui l'a écrite ne nomme pas sa session."""
    shas = outils.git(racine, "log", "--no-merges", "--full-history", "--format=%H", "HEAD", "--", chemin,
                      check=False).split()
    for sha in shas[:LUS_AU_PLUS]:
        texte = outils.lire_a(racine, sha, chemin)
        p = memoire.lire_passation(texte)[0] if texte else None
        session = sessions.nommee_par(racine, sha)
        if p is None or session is None:
            return None
        if session != courante:
            return p, session
    return None


def session_d_avant(projet: config.Projet, environnement: dict | None = None) -> str | None:
    """Ce que `socle session-title` dit, une fois, à la fin d'un tour d'une
    session cloud, de la session qui a écrit une passation avant son départ et
    que rien n'a reprise (B-0550, ADR-0202). Si la tête locale contient cette
    passation, la session en cours porte le travail de l'autre, même quand elle
    a réécrit la passation : elle l'archive. Sinon, elle la laisse à qui la
    reprendra, et le dit à l'humain. `None` hors du cloud, sans la
    transcription qui dit le départ de la session, quand elle l'a déjà reçu,
    quand aucune passation d'une autre n'attend, et quand la session de l'autre
    passation n'est pas nommée. Une passation retirée dans ce clone n'attend
    plus, même avant le push, ou une fois la branche du retrait supprimée après
    un squash : son journal de références le garde."""
    from socle import hooks

    environnement = os.environ if environnement is None else environnement
    racine, courante = projet.racine, sessions.en_cours(environnement)
    if environnement.get(hooks.SESSION_CLOUD) != "true" or not courante:
        return None
    session, marque = environnement.get("CLAUDE_CODE_SESSION_ID", ""), _marque_de_la_session_d_avant(racine)
    depart = sessions.depart_de_la_session(racine, environnement)
    if depart is None or _deja_dit(marque, session):
        return None
    toutes, chemin = connues(projet), projet.chemins.passation
    derniere = _derniere(toutes)
    if derniere is None or derniere.retraits:
        return None
    retirees_ici = {q.estampille for _, _, texte in _retraits(racine, chemin, "--reflog")
                    if (q := memoire.lire_passation(texte)[0])}

    def attendait(p: memoire.Passation) -> bool:
        connue = toutes.get(p.estampille)
        return p.ecrite <= depart and p.estampille not in retirees_ici and not (connue and connue.retraits)

    portee = _portee_sans_reprise(racine, chemin, courante)
    if portee and attendait(portee[0]):
        _noter_dit(marque, session)
        return trad("socle — cette session porte le travail de {session}, qui a écrit la passation de {heure}, sans "
                    "l'avoir reprise : l'archiver maintenant (`archive_session`), si ce n'est déjà fait, qu'aucun tour "
                    "n'y tourne (`session_status` de `get_session` autre que `SESSION_STATUS_RUNNING`) et qu'aucune "
                    "tâche programmée ne la vise (`list_triggers`) ; elle a tout poussé avant sa passation. Le récap "
                    "le dit ; si elle reste ouverte, ou si elle est introuvable (un autre compte), il donne son lien à "
                    "l'humain : {lien}.", session=portee[1], heure=portee[0].heure, lien=sessions.lien(portee[1]))
    # La plus récente que cette session n'a pas écrite : elle a pu pousser la
    # sienne avant de se renommer.
    for c in sorted(toutes.values(), key=lambda c: c.passation.estampille, reverse=True):
        if c.retraits:
            return None
        p, ref = c.passation, f"{DISTANT}/{c.passation.branche}"
        ecrite = _ecrite_par(racine, ref if ref in c.tetes else sorted(c.tetes)[0], p, chemin)
        autre = sessions.nommee_par(racine, ecrite) if ecrite else None
        if autre != courante:
            break
    if autre in (None, courante) or not attendait(p) or _ancetre(racine, ecrite, "HEAD"):
        return None
    _noter_dit(marque, session)
    return trad("socle — la passation que {session} a écrite à {heure} attend encore, et cette session n'en porte pas "
                "le travail : ne pas archiver cette autre session, que celle qui reprendra la passation archivera. Le "
                "récap dit à l'humain qu'elle reste ouverte, avec son lien : {lien}.", session=autre, heure=p.heure,
                lien=sessions.lien(autre))


def reveils_de_reprise(p: memoire.Passation, maintenant: datetime | None = None) -> list[tuple[str, datetime]]:
    """Les réveils de reprise d'une session réveillée par sa passation
    programmée (skill `socle-resume`, T-0267) : pour chaque fenêtre dont la
    passation porte une remise à zéro encore à venir, son nom et l'heure du
    réveil, cinq minutes après elle. Une remise passée se tait : la session
    la relit sur la plateforme."""
    try:
        mesure = lire_mesure(p.utilisation) if p.utilisation else None
    except ValueError:
        return []
    if mesure is None:
        return []
    maintenant = maintenant or datetime.now(timezone.utc)
    return [(nom, remise + APRES_LA_REMISE) for nom, (_, remise) in zip(FENETRES, mesure)
            if remise is not None and remise > maintenant]


# Le gabarit du texte des étapes de la reprise (T-0275, B-0428) : une
# section `## <clé>` par étape, que `etapes` choisit ; son texte dessous.
GABARIT_DES_ETAPES = "handoff-steps.md"
_SECTION_D_ETAPE = re.compile(r"^## +(\S+) *$", re.M)


def textes_des_etapes(langue_: str | None = None) -> dict[str, str]:
    """Le texte de chaque étape de la reprise, par sa clé, lu dans le gabarit
    `handoff-steps.md`, dans la langue des messages (celle de la mémoire du
    projet) sans `langue_` : une section `## <clé>` par étape, ses lignes
    jointes par une espace, ses paramètres `{nom}` à remplir. Le texte vit
    hors du code, et se change sans changer aucun test (B-0428) ; la clé
    que la garde choisit dans un cas reste dans le code."""
    texte = templates.gabarit(GABARIT_DES_ETAPES, langue_ or messages.langue())
    morceaux = _SECTION_D_ETAPE.split(texte)
    return {cle: " ".join(ligne.strip() for ligne in corps.splitlines() if ligne.strip())
            for cle, corps in zip(morceaux[1::2], morceaux[2::2])}


def etapes(projet: config.Projet, p: memoire.Passation, verdict: Verdict, fusion: bool = False,
           maintenant: datetime | None = None) -> list[str]:
    """Les étapes de la reprise, dans l'ordre, que la garde acceptée imprime
    numérotées, pour que la session neuve les suive sans charger le skill
    `socle-handoff` (T-0267, D-0269) : lire ce qui change des instructions
    chargées au démarrage, quand la tête locale est en retard sur la
    référence ; ce que devient la pull request ; le premier commit ; la
    branche par défaut à fusionner, quand le verdict le dit (B-0525) ;
    `prune-branches`, sauf sous une politique qui coupe la suppression des
    branches (B-0511) ; la chaîne ; l'archivage de la chaîne qui a écrit la
    passation, quand le commit qui l'a écrite nomme sa session (B-0469) ;
    le renommage des sessions terminées du
    projet, quand l'adresse du dépôt se déduit, que ses sources donnent
    (T-0295) ; les réveils de reprise d'une passation programmée. La pull
    request suit la branche courante : celle de la
    passation, la branche par défaut ou une tête détachée peuvent se placer
    sur la référence, et la pull request ouverte devient celle de la
    session ; une autre branche est celle de la session, qui ne pousse pas
    sur la branche d'une autre (ADR-0129) : elle attend la fusion de la pull
    request de l'autre, ou, sans pull request ouverte sur elle, ouvre la
    sienne, qui en porte les commits (T-0271). `fusion` : la politique permet
    à l'agent de fusionner sa pull request (ADR-0103). Le module choisit
    chaque étape, par sa clé, et ses paramètres ; leur texte est celui du
    gabarit (`textes_des_etapes`, T-0275)."""
    racine = projet.racine
    defaut = outils.branche_par_defaut(racine)
    ref = f"{DISTANT}/{p.branche}"
    choisies: list[tuple[str, dict]] = []
    tete = outils.git(racine, "rev-parse", "--verify", "-q", "HEAD^{commit}", check=False).strip()
    if tete and verdict.sha and tete != verdict.sha and _ancetre(racine, tete, verdict.sha):
        changes = _lus_qui_changent(racine, tete, verdict.sha)
        if changes:
            liste = ", ".join(f"`{f}`" for f in changes[:NOMMES_AU_PLUS]) + (
                " …" if len(changes) > NOMMES_AU_PLUS else "")
            choisies.append(("retard", dict(liste=liste, tete=tete[:10], place=verdict.place,
                                            chemins=" ".join(LUS_AU_DEMARRAGE))))
    autre = False
    if defaut and verdict.place == defaut:
        choisies.append(("branche-par-defaut", dict(defaut=defaut)))
    else:
        courante = outils.branche_courante(racine)
        suivie = outils.git(racine, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}",
                            check=False).strip() if courante else ""
        autre = bool(courante) and courante != p.branche and suivie != ref and f"{DISTANT}/{courante}" != defaut
        if not autre:
            choisies.append(("sa-pull-request", dict(branche=p.branche)))
        elif fusion:
            choisies.append(("autre-branche-fusion", dict(branche=p.branche, distant=DISTANT,
                                                          defaut=defaut or trad("la branche par défaut"))))
            choisies.append(("partir-de-la-reference", dict(ref=ref, branche=p.branche)))
        else:
            choisies.append(("autre-branche", dict(ref=ref, branche=p.branche)))
    choisies.append(("premier-commit", dict(chemin=projet.chemins.passation)))
    if verdict.a_fusionner:
        choisies.append(("fusionner-la-branche-par-defaut", dict(defaut=verdict.a_fusionner, tete=tete[:10],
                                                                 chemins=" ".join(LUS_AU_DEMARRAGE))))
    # Une politique qui coupe la suppression des branches ne la fait pas
    # demander à la reprise (B-0511).
    if branches.active(projet):
        choisies.append(("prune-apres-fusion", dict(branche=p.branche)) if autre else ("prune", {}))
    choisies.append(("chaine", dict(suite=p.chaine + 1)))
    # La session qui a écrit la passation, que nomme le commit qui l'a
    # écrite : une reprise que l'humain demande archive sa chaîne (B-0469).
    ecrite = _ecrite_par(racine, verdict.sha, p, projet.chemins.passation) if verdict.sha else None
    d_avant = sessions.du_commit(racine, ecrite) if ecrite else None
    if d_avant:
        choisies.append(("chaine-d-avant", dict(session=d_avant)))
    adresse = liens.url_depot(projet)
    if adresse:
        choisies.append(("renommer", dict(depot=sessions.depot(projet), adresse=adresse)))
    reveils = reveils_de_reprise(p, maintenant)
    if reveils:
        choisies.append(("reveils", dict(reveils=(" ; " if messages.langue() == "fr" else "; ").join(
            trad("{fenetre} à {heure}", fenetre=trad(nom), heure=h.strftime(FORMAT_HEURE)) for nom, h in reveils))))
    textes = textes_des_etapes()
    return [messages.remplir(textes[cle], valeurs) for cle, valeurs in choisies]
