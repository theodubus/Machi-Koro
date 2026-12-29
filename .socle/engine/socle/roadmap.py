"""La suite du projet (`socle roadmap`), pour que l'humain pilote son
projet, lue sur un téléphone : ce qui se fait maintenant, les étapes qui
suivent, chacune avec ses besoins clos sur son total, la prochaine dépliée
en ses besoins, ce qui revient à l'humain, et la réserve comptée. Elle se
calcule depuis le backlog comme l'état, par les mêmes fonctions
(`memory.Graphe`, `memory.ordre_de`) : rien n'y est écrit à la main.

Une seule forme (D-0212, D-0214), un seul texte : aligné, chaque titre
suivi de son identifiant, aucune demande nommée par le sien (collé dans
une réponse, il ne citerait pas une demande en attente sans son lien).
Le terminal le reçoit tel quel (`text`), passé à la ligne à `LARGEUR` ;
la conversation et le résumé d'une exécution de la CI, dans un bloc de
code (`markdown`), où il garde son alignement (rendu en Markdown, il
n'était pas lisible sur un téléphone, D-0228), marqué `diff`, qu'un
téléphone fait défiler, chaque entrée sur sa ligne, sans coupure, et les
besoins d'un jalon retirés de `RETRAIT_BLOC` espaces (B-0477, D-0329,
D-0318).
Sa spécification :
`docs/fabrication/feuille-de-route-specification.md` dans l'atelier du
socle. Un message qui la recopie sous une autre forme, sans sa ligne de
titre (`recopie`), la fin de tour le refuse (B-0392)."""

from __future__ import annotations

import datetime
import functools
import re
import sys
import textwrap
from dataclasses import dataclass, field
from itertools import combinations

from socle import config, memory as memoire
from socle.messages import a_traduire, trad

FORMATS = ("text", "markdown")
# La largeur d'une ligne du rendu du terminal, en caractères. Une ligne
# plus longue passe à la suivante, sous sa propre colonne.
LARGEUR = 48
# Le bloc de code ne passe pas à la ligne : marqué `diff`, un téléphone
# le fait défiler, quand il recoupe un bloc marqué `text` vers 34
# caractères, la suite en colonne 0 (B-0477, D-0329). Les besoins d'un
# jalon y viennent à `RETRAIT_BLOC` espaces, sous le crochet de son
# compte, au lieu de s'aligner sous son titre (D-0318).
RETRAIT_BLOC = 3
# Un titre se lit jusqu'à son premier « : » suivi d'une espace, hors d'une
# citation entre guillemets ou d'un code en ligne : ce qui suit le précise.
# Sa tête se coupe au-delà de `TITRE` caractères.
SEPARATEURS = re.compile(r"«|»|`|\s*:(?=\s|$)")
TITRE = 72
# Les tâches ouvertes qu'un lot en cours nomme sous lui, au plus.
RESTE = 3
# La marque d'un besoin d'une étape dépliée : clos, servi par une tâche d'un
# lot en cours, autre.
CLOS, SERVI, AUTRE = "✓", "▶", "·"
# Les marques qu'un téléphone dessine plus larges qu'un caractère, de près
# des trois quarts : une ligne qui les porte se mesure en les comptant pour
# deux, sans quoi il la recoupe et sa fin repart en colonne 0 (B-0471).
LARGES = (CLOS, SERVI)
MOIS = (a_traduire("janvier"), a_traduire("février"), a_traduire("mars"), a_traduire("avril"), a_traduire("mai"),
        a_traduire("juin"), a_traduire("juillet"), a_traduire("août"), a_traduire("septembre"),
        a_traduire("octobre"), a_traduire("novembre"), a_traduire("décembre"))
# Les comptes, au singulier et au pluriel.
BESOINS = (a_traduire("{n} besoin"), a_traduire("{n} besoins"))
PRIORITAIRES = (a_traduire("dont {n} prioritaire"), a_traduire("dont {n} prioritaires"))
AUTRES = (a_traduire("et {n} autre"), a_traduire("et {n} autres"))
CLOS_N = (a_traduire("{n} besoin clos"), a_traduire("{n} besoins clos"))
VOYELLES = "aeiouyàâäéèêëîïôöûüù"


@dataclass
class Tache:
    entree: memoire.Entree
    # Où elle en est (son statut, ou, ouverte, `pret` ou `attend`), et ce
    # qu'elle attend encore : des entrées du backlog, des demandes sans
    # réponse.
    avancement: str
    attend: list[str]
    priorite: str | None
    lot: str | None = None

    @property
    def besoin(self) -> str | None:
        return memoire.besoin_de(self.entree)

    @property
    def close(self) -> bool:
        return self.avancement in memoire.BACKLOG_CLOS


@dataclass
class Lot:
    entree: memoire.Entree
    taches: list[Tache]
    # Les demandes sans réponse que le lot attend lui-même.
    demandes: list[str]

    @property
    def en_cours(self) -> bool:
        return self.entree.statut == "en-cours"

    @property
    def closes(self) -> int:
        return sum(t.close for t in self.taches)


@dataclass
class Jalon:
    entree: memoire.Entree
    clos: int
    total: int


@dataclass
class Suite:
    jalons: list[Jalon]
    lots: list[Lot]
    # Le rang du lot en cours parmi les lots : le premier en cours, sinon le
    # premier.
    courant: int
    hors_lot: list[Tache]
    # Toutes les tâches, par identifiant, et les besoins qu'elles servent.
    taches: dict[str, Tache]
    besoins: dict[str, memoire.Entree]
    a_decouper: list[memoire.Entree]
    a_fermer: list[memoire.Entree]
    bloques: list[memoire.Entree]
    pour_l_humain: list[memoire.Entree]
    demandes: list[memoire.Entree]
    sans_jalon: list[memoire.Entree]
    # (lot, lot, le lot qu'ils attendent tous deux), sans ordre entre eux.
    alertes: list[tuple[str, str, str]]
    # La première tâche prête, dans l'ordre de l'état ; de priorité basse
    # s'il n'en est pas d'autre.
    prete: memoire.Entree | None = None
    # Les autres tâches prêtes du besoin de celle-là, s'il est ouvert
    # (B-0423).
    prete_autres: int = 0
    # La réserve, les besoins ouverts d'aucun jalon ouvert, qu'il y ait des
    # jalons ou non, et ceux d'entre eux à placer (ADR-0118).
    reserve: list[memoire.Entree] = field(default_factory=list)
    a_placer: list[memoire.Entree] = field(default_factory=list)
    # Le prochain jalon, quand il n'a rien de prêt ni rien d'attendu de
    # l'humain (B-0425).
    jalon_sans_rien: memoire.Entree | None = None
    # Les jalons qui se suivent rangés par leur seul numéro (D-0270).
    jalons_par_numero: list[tuple[str, str]] = field(default_factory=list)
    # Parmi celles pour l'humain, celles qui attendent encore, et les
    # entrées et demandes qu'elles attendent (ADR-0188).
    plus_tard: list[tuple[memoire.Entree, list[memoire.Entree]]] = field(default_factory=list)
    # Les défauts du socle à envoyer, en une phrase (ADR-0192).
    defauts: str | None = None


def calculer(mem: memoire.Memoire) -> Suite:
    """La suite, depuis le backlog d'une mémoire."""
    from socle import defects as defauts

    g = memoire.Graphe(mem)
    o = memoire.ordre_de(g)
    entrees = g.entrees

    def tache(i: str) -> Tache:
        e = entrees[i]
        reste = g.attend(i) if e.statut == "ouvert" else []
        avancement = e.statut if e.statut != "ouvert" else ("attend" if reste else "pret")
        return Tache(e, avancement, reste, memoire.priorite_effective(e, entrees))

    taches = {i: tache(i) for i in sorted(entrees) if memoire.est_tache(entrees[i])}
    lots = []
    for i in g.dans_l_ordre(memoire.est_lot):
        attendus = list(dict.fromkeys(memoire.dependances(entrees[i])))
        siennes = [taches[d] for d in attendus if d in taches]
        for t in siennes:
            t.lot = t.lot or i
        lots.append(Lot(entrees[i], siennes, [d for d in attendus if d in g.demandes and g.ouvert(d)]))
    courant = next((k for k, lot in enumerate(lots) if lot.en_cours), 0)
    jalons = []
    for i in g.dans_l_ordre(memoire.est_jalon):
        besoins = [d for d in dict.fromkeys(memoire.dependances(entrees[i])) if memoire.type_d_id(d) == "B"]
        jalons.append(Jalon(entrees[i], sum(not g.ouvert(b) for b in besoins), len(besoins)))
    reserve = memoire.reserve(g)
    ouverts = [entrees[i] for i in g.ouverts]
    pour_l_humain = [e for e in ouverts if memoire.pour_l_humain(e)]
    return Suite(
        jalons=jalons, lots=lots, courant=courant,
        hors_lot=[t for t in taches.values() if t.lot is None and not t.close],
        taches=taches, besoins={e.id: e for e in entrees.values() if memoire.est_besoin(e)},
        a_decouper=o.a_decouper, a_fermer=o.a_fermer,
        bloques=[e for e in ouverts if e.statut == "bloque" and not memoire.est_tache(e)],
        pour_l_humain=pour_l_humain,
        demandes=[e for i, e in sorted(g.demandes.items()) if g.ouvert(i)],
        sans_jalon=reserve if jalons else [],
        alertes=alertes(g, [lot.entree.id for lot in lots]),
        prete=next(iter([*o.prets, *o.basses]), None),
        prete_autres=_autres_pretes([*o.prets, *o.basses], g),
        reserve=reserve, a_placer=memoire.a_placer(g),
        jalon_sans_rien=o.jalon if o.jalon_sans_rien else None,
        jalons_par_numero=o.jalons_par_numero,
        plus_tard=[(e, [entrees.get(d) or g.demandes[d] for d in g.attend(e.id)])
                   for e in pour_l_humain if g.attend(e.id)],
        defauts=defauts.pour_l_humain(mem),
    )


def _autres_pretes(pretes: list[memoire.Entree], g: memoire.Graphe) -> int:
    """Les tâches prêtes qui servent le besoin ouvert de la première,
    elle exceptée ; aucune si son besoin est clos ou inconnu."""
    if not pretes:
        return 0
    b = memoire.besoin_de(pretes[0])
    if b not in g.entrees or not g.ouvert(b):
        return 0
    return sum(memoire.besoin_de(e) == b for e in pretes[1:])


def alertes(g: memoire.Graphe, lots: list[str]) -> list[tuple[str, str, str]]:
    """Deux lots ouverts qui attendent le même lot sans que l'un attende
    l'autre, de proche en proche : leur ordre n'est pas déduit, il est
    choisi par leur identifiant."""
    attendants: dict[str, list[str]] = {}
    for i in lots:
        for d in dict.fromkeys(memoire.dependances(g.entrees[i])):
            if memoire.type_d_id(d) == "L":
                attendants.setdefault(d, []).append(i)
    return [(a, b, p) for p, ws in sorted(attendants.items()) for a, b in combinations(ws, 2)
            if a not in g.attendus(b) and b not in g.attendus(a)]


def besoins_dans_l_ordre(s: Suite) -> list[str]:
    """Les besoins qui ont des tâches, dans l'ordre des lots qui les mènent ;
    puis ceux dont les tâches ouvertes ne sont dans aucun lot."""
    vus = [t.besoin for lot in s.lots for t in lot.taches] + [t.besoin for t in s.hors_lot]
    return [b for b in dict.fromkeys(vus) if b in s.besoins and s.besoins[b].statut not in memoire.BACKLOG_CLOS]


def taches_du_besoin(s: Suite, b: str) -> list[Tache]:
    return [t for t in s.taches.values() if t.besoin == b]


def besoins_du_jalon(j: Jalon) -> list[str]:
    return [d for d in dict.fromkeys(memoire.dependances(j.entree)) if memoire.type_d_id(d) == "B"]


def court(titre: str, largeur: int = TITRE) -> str:
    """La tête d'un titre : sa partie avant le premier « : » (suivi d'une
    espace ou en fin) hors de guillemets et de code en ligne, coupée à
    `largeur` caractères avec « … » ; une tête plus courte reste entière."""
    tete, guillemets, code = titre, 0, False
    for m in SEPARATEURS.finditer(titre):
        if m.group() == "`":
            code = not code
        elif m.group() in "«»":
            guillemets = max(guillemets + (1 if m.group() == "«" else -1), 0)
        elif not code and not guillemets:
            tete = titre[:m.start()]
            break
    tete = tete.strip() or titre.strip()
    return tete if len(tete) <= largeur else tete[:max(largeur - 1, 0)].rstrip() + "…"


# --- La forme -------------------------------------------------------------


@dataclass
class Mene:
    """Un besoin qu'un lot en cours mène : ses tâches ouvertes de ce lot
    nommées, et combien d'autres. Une tâche dont le besoin est inconnu va
    sous `None`."""
    besoin: memoire.Entree | None
    reste: list[memoire.Entree]
    autres: int


@dataclass
class EnCours:
    """Un lot en cours, et les besoins qu'il mène, dans l'ordre de ses
    tâches (D-0230)."""
    lot: memoire.Entree
    besoins: list[Mene]


@dataclass
class Etape:
    """Un jalon ouvert, à son rang : s'il est déplié, ses besoins clos
    comptés sur une ligne (D-0231), puis les autres avec leur marque ;
    sinon, aucun."""
    rang: int
    jalon: Jalon
    besoins: list[tuple[str, memoire.Entree]] = field(default_factory=list)
    clos: int = 0


@dataclass
class Forme:
    """Ce que disent les deux rendus, dans leur ordre : Maintenant, Ensuite,
    Pour toi, En réserve, et les alertes."""
    en_cours: list[EnCours]
    prete: memoire.Entree | None
    etapes: list[Etape]
    # Les entrées pour l'humain, puis les demandes en attente.
    pour_toi: list[memoire.Entree]
    demandes: list[memoire.Entree]
    # Les besoins en réserve, et parmi eux ceux de priorité haute.
    reserve: int
    prioritaires: int
    bloques: list[memoire.Entree]
    alertes: list[tuple[str, str, str]]
    # Parmi ceux de la réserve, ceux à placer (ADR-0118).
    a_placer: int = 0
    # Le prochain jalon sans rien de prêt ni d'attendu (B-0425).
    sans_rien: memoire.Entree | None = None
    # Les jalons qui se suivent rangés par leur seul numéro (D-0270).
    par_numero: list[tuple[str, str]] = field(default_factory=list)
    # Le besoin ouvert de la tâche prête, et ses autres tâches prêtes
    # (B-0423).
    prete_besoin: memoire.Entree | None = None
    prete_autres: int = 0
    # Celles pour l'humain qu'il ne peut pas encore faire, et ce qu'elles
    # attendent (ADR-0188).
    plus_tard: list[tuple[memoire.Entree, list[memoire.Entree]]] = field(default_factory=list)
    # Les défauts du socle à envoyer, en une phrase (ADR-0192).
    defauts: str | None = None


def forme(s: Suite, tout: bool = False) -> Forme:
    """La forme de la suite : les lots en cours dans leur ordre d'exécution,
    chacun avec les besoins qu'il mène et leurs premières tâches ouvertes,
    ou à défaut la première tâche prête ; les jalons ouverts, le premier seul déplié (tous avec `tout`) ;
    ce qui revient à l'humain ; la réserve, les besoins ouverts d'aucun jalon
    que rien ne montre plus haut ; les entrées bloquées et les alertes."""
    en_cours = []
    for lot in s.lots:
        if lot.en_cours:
            par_besoin: dict[str | None, list[Tache]] = {}
            for t in lot.taches:
                par_besoin.setdefault(t.besoin if t.besoin in s.besoins else None, []).append(t)
            menes = []
            for b, taches in par_besoin.items():
                ouvertes = [t.entree for t in taches if not t.close]
                menes.append(Mene(s.besoins.get(b), ouvertes[:RESTE], max(len(ouvertes) - RESTE, 0)))
            en_cours.append(EnCours(lot.entree, menes))
    servis = {t.besoin for lot in s.lots if lot.en_cours for t in lot.taches}
    prete = None if en_cours else s.prete
    etapes = []
    for k, j in enumerate(s.jalons):
        etape = Etape(k + 1, j)
        if tout or k == 0:
            for b in besoins_du_jalon(j):
                e = s.besoins.get(b)
                if e is not None and e.statut in memoire.BACKLOG_CLOS:
                    etape.clos += 1
                elif e is not None:
                    etape.besoins.append((SERVI if b in servis else AUTRE, e))
        etapes.append(etape)
    humain = {e.id for e in s.pour_l_humain}
    attendent = {e.id for e, _ in s.plus_tard}
    # La réserve, qu'il y ait des jalons ou non : sans jalon, elle dit encore
    # ce qui attend ; ce que « Maintenant » ou « Pour toi » montrent n'y est
    # pas compté.
    reserve = [e for e in s.reserve if e.id not in servis and e.id not in humain]
    places = {e.id for e in s.a_placer}
    return Forme(en_cours=en_cours, prete=prete, etapes=etapes,
                 pour_toi=[e for e in s.pour_l_humain if e.id not in attendent],
                 plus_tard=list(s.plus_tard), demandes=list(s.demandes), defauts=s.defauts, reserve=len(reserve),
                 prioritaires=sum(memoire.priorite(e) == "haute" for e in reserve), bloques=list(s.bloques),
                 alertes=list(s.alertes), a_placer=sum(e.id in places for e in reserve),
                 # Sans lot en cours, là où la tâche prête s'affiche : le
                 # choix du prochain lot (B-0425).
                 sans_rien=None if en_cours else s.jalon_sans_rien, par_numero=list(s.jalons_par_numero),
                 prete_besoin=_besoin_ouvert(s, s.prete) if prete else None,
                 prete_autres=s.prete_autres if prete else 0)


def _besoin_ouvert(s: Suite, e: memoire.Entree) -> memoire.Entree | None:
    """Le besoin ouvert d'une tâche, s'il est connu."""
    b = s.besoins.get(memoire.besoin_de(e) or "")
    return b if b is not None and b.statut not in memoire.BACKLOG_CLOS else None


def _nombre(n: int, formes: tuple[str, str]) -> str:
    """Un compte, au singulier ou au pluriel."""
    return trad(formes[0] if n == 1 else formes[1], n=n)


def entete(nom: str, jour: datetime.date | None = None) -> str:
    """« La suite de <projet> — <jour> <mois> » : le jour, celui de
    l'appel ; « de » s'élide devant une voyelle."""
    jour = jour or datetime.date.today()
    date = f"{jour.day} {trad(MOIS[jour.month - 1])}"
    if not nom:
        return trad("La suite — {date}", date=date)
    if nom[0].lower() in VOYELLES:
        return trad("La suite d'{nom} — {date}", nom=nom, date=date)
    return trad("La suite de {nom} — {date}", nom=nom, date=date)


def _reserve(f: Forme) -> str | None:
    if not f.reserve:
        return None
    compte = _nombre(f.reserve, BESOINS)
    if f.prioritaires:
        compte += ", " + _nombre(f.prioritaires, PRIORITAIRES)
    if f.a_placer:
        compte += ", " + trad("{n} à placer", n=f.a_placer)
    return trad("En réserve : {compte}", compte=compte)


def _attention(mot: str, alerte: str) -> str:
    """Une ligne d'alerte : « Attention : <alerte> »."""
    return trad("{attention} : {alerte}", attention=mot, alerte=alerte)


def _alerte(a: str, b: str, p: str) -> str:
    return trad("ordre ambigu : {a} et {b} attendent tous deux {p}, sans ordre entre eux — que l'un attende "
                "l'autre", a=a, b=b, p=p)


def _par_numero(a: str, b: str) -> str:
    return trad("{a} et {b} sont rangés par leur numéro, sans `après` ni rang entre eux — leur ordre reste à "
                "choisir, par un rang", a=a, b=b)


def _crochets(etapes: list[Etape]) -> tuple[int, int]:
    """La largeur des numéros des étapes, et celle de chaque nombre de
    `[K/N]` : celle du plus grand total, pour que tous les crochets aient la
    même largeur et que les titres s'alignent."""
    return (max((len(str(e.rang)) for e in etapes), default=1),
            max((len(str(e.jalon.total)) for e in etapes), default=1))


def _compte(e: Etape, largeur: int) -> str:
    """« [K/N] », K aligné à droite et N à gauche sur `largeur`."""
    return f"[{e.jalon.clos:>{largeur}}/{e.jalon.total:<{largeur}}]"


# --- Le rendu du terminal ---------------------------------------------------


def _plier(texte_: str, tete: str, retrait: int | None = None, largeur: int | None = LARGEUR) -> list[str]:
    """Un texte derrière sa tête, passé à la ligne à `largeur`, sur une
    seule ligne si elle vaut `None` : les lignes
    qui suivent commencent sous sa première lettre, ou à `retrait`. Une
    marque large de la tête (`LARGES`) compte pour deux caractères. Un mot
    plus long que la place qui reste se coupe. L'identifiant collé au
    dernier mot (`_nomme`) passe seul à la ligne quand les deux ne tiennent
    plus d'un morceau sur une ligne : sinon le mot, qui tiendrait seul, se
    couperait en son milieu (la revue de L-0091)."""
    retrait = len(tete) if retrait is None else retrait
    largeur = sys.maxsize if largeur is None else largeur
    premiere = len(tete) + sum(tete.count(m) for m in LARGES)
    enveloppe = textwrap.TextWrapper(max(largeur, premiere + 16, retrait + 16), initial_indent="\x00" * premiere,
                                     subsequent_indent=" " * retrait, break_on_hyphens=False)
    lignes = enveloppe.wrap(texte_) or ["\x00" * premiere]
    colle = next((m for m in texte_.split(" ") if "\u00a0" in m), None)
    if colle is not None and not any(colle in l for l in lignes):
        lignes = enveloppe.wrap(texte_.replace("\u00a0", " "))
    return [(tete + lignes[0][premiere:]).replace("\u00a0", " "), *(l.replace("\u00a0", " ") for l in lignes[1:])]


def _nomme(e: memoire.Entree) -> str:
    """Une entrée dans le terminal : son titre, puis son identifiant, collé
    au dernier mot par une espace insécable que `_plier` rend ordinaire."""
    return f"{court(e.titre)}\u00a0({e.id})"


def texte(s: Suite, tout: bool = False, nom: str = "", jour: datetime.date | None = None,
          largeur: int | None = LARGEUR, sous_jalon: int | None = None) -> str:
    """Le rendu du terminal, en texte brut aligné : chaque titre suivi de son
    identifiant, une demande en attente dite par son titre seul ; chaque
    entrée passée à la ligne à `largeur`, ou sur sa ligne si elle vaut
    `None`, l'en-tête sur la sienne ; les
    besoins d'un jalon sous son titre, ou à `sous_jalon` espaces."""
    plier = functools.partial(_plier, largeur=largeur)
    f = forme(s, tout)
    blocs = [[entete(nom, jour)]]
    if f.en_cours or f.prete or f.sans_rien:
        maintenant = [trad("Maintenant")]
        for c in f.en_cours:
            maintenant += plier(_nomme(c.lot), " ▶ ")
            for m in c.besoins:
                retrait = 3
                if m.besoin is not None:
                    maintenant += plier(_nomme(m.besoin), "   " + trad("besoin :") + " ")
                    retrait = 5
                tete = " " * retrait + trad("reste :") + " "
                for k, t in enumerate(m.reste):
                    maintenant += plier(_nomme(t), tete if k == 0 else " " * len(tete), len(tete))
                if m.autres:
                    maintenant += plier(_nombre(m.autres, AUTRES), " " * len(tete))
        if f.sans_rien:
            # Avant une tâche prête, hors du jalon (B-0425).
            maintenant += plier(trad("{jalon} : rien de prêt, rien d'attendu — découper ses besoins, ou demander "
                                      "ce qui manque", jalon=_nomme(f.sans_rien)), "   ! ")
        if f.prete:
            # Comme sous un lot en cours : le besoin, puis la tâche, puis
            # les autres prêtes de ce besoin (B-0423).
            retrait = 3
            if f.prete_besoin is not None:
                maintenant += plier(_nomme(f.prete_besoin), "   " + trad("besoin :") + " ")
                retrait = 5
            tete = " " * retrait + trad("prête :") + " "
            maintenant += plier(_nomme(f.prete), tete)
            if f.prete_autres:
                maintenant += plier(_nombre(f.prete_autres, AUTRES), " " * len(tete))
        blocs.append(maintenant)
    else:
        blocs.append([trad("{maintenant} : rien en cours", maintenant=trad("Maintenant"))])
    if f.etapes:
        numero, largeur = _crochets(f.etapes)
        ensuite = [trad("Ensuite")]
        for e in f.etapes:
            tete = f"{e.rang:>{numero}}. {_compte(e, largeur)} "
            ensuite += plier(_nomme(e.jalon.entree), tete)
            marge = " " * (len(tete) if sous_jalon is None else sous_jalon)
            if e.clos:
                ensuite += plier(_nombre(e.clos, CLOS_N), marge + CLOS + " ")
            for marque, b in e.besoins:
                ensuite += plier(_nomme(b), marge + marque + " ")
        blocs.append(ensuite)
    fin = []
    gestes = [_nomme(e) for e in f.pour_toi] + [court(e.titre) for e in f.demandes] + ([f.defauts] if f.defauts else [])
    tete = trad("Pour toi :") + " "
    for k, g in enumerate(gestes):
        fin += plier(g, tete if k == 0 else " " * len(tete), len(tete))
    # Ce que l'humain ne peut pas encore faire : il sait que cela viendra, et
    # après quoi ; une demande s'y dit par son titre seul, comme plus haut.
    tete = trad("Pour toi, plus tard :") + " "
    for k, (e, attendus) in enumerate(f.plus_tard):
        apres = ", ".join(court(d.titre) if d.type == "D" else _nomme(d) for d in attendus)
        fin += plier(trad("{geste}, après : {attendus}", geste=_nomme(e), attendus=apres),
                     tete if k == 0 else " " * len(tete), len(tete))
    reserve = _reserve(f)
    if reserve:
        fin += plier(reserve, "")
    attention = _attention(trad("Attention"), "")
    fin += [l for e in f.bloques for l in plier(trad("bloqué : {entree}", entree=_nomme(e)), attention)]
    fin += [l for a in f.alertes for l in plier(_alerte(*a), attention)]
    fin += [l for a, b in f.par_numero for l in plier(_par_numero(a, b), attention)]
    if fin:
        blocs.append(fin)
    return "\n\n".join("\n".join(b) for b in blocs)


# --- Le bloc de code -------------------------------------------------------


def markdown(s: Suite, tout: bool = False, nom: str = "", jour: datetime.date | None = None) -> str:
    """Le texte du terminal dans un bloc de code marqué `diff`, pour la
    conversation et le résumé de la CI : un téléphone le fait défiler, et
    chaque entrée y tient sur sa ligne, sans coupure ; les besoins d'un
    jalon y viennent à `RETRAIT_BLOC` espaces (B-0477, D-0329). Aucune ligne
    ne commence par une marque qu'un rendu `diff` colore (`+`, `-`, `@`,
    `!`) : chacune s'ouvre par une lettre, un chiffre ou une espace. Sa
    clôture, plus longue que toute suite d'accents graves d'un titre, ne se
    ferme pas en route."""
    corps = texte(s, tout, nom, jour, largeur=None, sous_jalon=RETRAIT_BLOC)
    cloture = "`" * max([3, *(len(m) + 1 for m in re.findall(r"`+", corps))])
    return f"{cloture}diff\n{corps}\n{cloture}\n"


def rendre(projet: config.Projet, format_: str = "text", tout: bool = False,
           jour: datetime.date | None = None) -> str:
    """La suite du projet, dans le rendu demandé, sous le nom du dossier de
    sa racine."""
    s = calculer(memoire.Memoire.charger(projet.racine))
    rendu = markdown if format_ == "markdown" else texte
    return rendu(s, tout, projet.racine.name, jour)


# --- La feuille recopiée ----------------------------------------------------

# Les lignes de titre de la sortie, celles d'`entete` ; elles se
# reconnaissent dans la langue courante.
TITRES = (a_traduire("La suite de {nom} — {date}"), a_traduire("La suite d'{nom} — {date}"),
          a_traduire("La suite — {date}"))
# Un compte d'avancement, `[1/4]` ou `[ 0/2 ]`, comme ceux des étapes.
COMPTE = re.compile(r"\[\s*\d+\s*/\s*\d+\s*\]")
# Les étapes numérotées sous « Ensuite » qu'un message nomme, au moins, sur
# des lignes de rang numérotées, pour les recopier.
NOMMEES = 3
# Une ligne de rang numérotée, la forme des étapes sous « Ensuite » : `1. …`
# ou `2) …` en tête de ligne, derrière une marque de liste ou de citation
# (D-0266).
RANG = re.compile(r"^[ \t>*+-]*\d+[.)]\s")


@dataclass
class Recopie:
    """Ce qui montre, dans un message, la feuille de route recopiée sous une
    autre forme que sa sortie : la ligne d'un compte d'avancement, ou les
    étapes nommées."""
    ligne: str = ""
    etapes: list[str] = field(default_factory=list)


def _titres(message: str) -> list[re.Match]:
    """Les lignes de titre de la sortie que porte le message, en début
    d'une ligne, dans la langue courante, dans l'ordre du message."""
    trouves = []
    for modele in TITRES:
        motif = re.escape(trad(modele, nom="\x01", date="\x02"))
        motif = motif.replace("\x01", r"\S[^\n]*?").replace("\x02", r"\d")
        trouves += re.finditer(r"(?m)^[\W_]*" + motif + r"[^\n]*", message)
    return sorted(trouves, key=lambda m: m.start())


def porte_le_titre(message: str) -> bool:
    """Le message porte-t-il, en début d'une ligne, dans un bloc de code ou
    non, la ligne de titre de la sortie, « La suite de <projet> — <jour> »
    dans la langue courante ? Le nom du projet n'est pas jugé : la sortie
    lancée d'un worktree porte celui de son dossier."""
    return bool(_titres(message))


def porte_la_sortie(message: str, charger) -> bool:
    """Le message porte-t-il, à la suite d'une ligne de titre de la sortie,
    la sortie entière, telle que `socle roadmap` la calcule maintenant, avec
    ou sans `--all` (B-0397) ? Le titre suivi d'un résumé, d'une sortie
    coupée, ou d'une sortie que la mémoire a changée depuis, ne la porte
    pas. Les lignes se comparent sans leurs espaces de fin ; ce qui suit la
    sortie, un résumé compris, ne se juge pas. La sortie du bloc de code,
    sans coupure, les besoins d'un jalon à `RETRAIT_BLOC` espaces, se
    reconnaît comme celle du terminal, coupée à `LARGEUR` (B-0477).
    `charger` rend la mémoire, lue seulement quand le message porte un
    titre."""
    titres = _titres(message)
    if not titres:
        return False
    s = calculer(charger())
    attendus = []
    for tout in (False, True):
        for largeur, sous_jalon in ((LARGEUR, None), (None, RETRAIT_BLOC)):
            corps = [l.rstrip() for l in texte(s, tout, largeur=largeur, sous_jalon=sous_jalon).splitlines()[1:]]
            if corps not in attendus:
                attendus.append(corps)
    for m in titres:
        suite_ = [l.rstrip() for l in message[m.end():].splitlines()[1:]]
        if any(suite_[:len(corps)] == corps for corps in attendus):
            return True
    return False


def _rangs(message: str) -> str:
    """Les lignes de rang numérotées du message, chacune suivie des lignes
    en retrait qui la prolongent, là où la sortie plie un titre long. Hors
    des blocs de code : un texte à copier qui y numérote des constats ne
    recopie pas la feuille de route (B-0458)."""
    garde, dans = [], False
    for _, ligne, code in memoire.lignes_hors_code(message):
        if code:
            dans = False
            continue
        if RANG.match(ligne):
            dans = True
        elif not (dans and ligne[:1].isspace() and ligne.strip()):
            dans = False
        if dans:
            garde.append(ligne)
    return "\n".join(garde)


def recopie(message: str, charger) -> Recopie | None:
    """La feuille de route que le message donne sous une autre forme que sa
    sortie (B-0392), faute d'en porter la ligne de titre : une de ses lignes
    porte un compte d'avancement avec un identifiant du backlog, sur elle ou
    sur les lignes en retrait qui la prolongent, là où le terminal plie un
    titre (B-0471), ou ses lignes de rang numérotées nomment par leur
    identifiant au moins
    `NOMMEES` des étapes que la sortie numérote sous « Ensuite ». Un message
    qui les nomme en prose, pour en discuter l'ordre, ne la recopie pas
    (D-0266). `charger` rend la mémoire, lue seulement quand le message cite
    assez d'identifiants du backlog sur ces lignes. `None` sinon."""
    if porte_le_titre(message):
        return None

    def du_backlog(texte_: str) -> list[str]:
        return [m.group(0) for m in memoire.ID_RE.finditer(texte_) if m.group("type") in memoire.BACKLOG]

    lignes = message.splitlines()
    for i, ligne in enumerate(lignes):
        if not COMPTE.search(ligne):
            continue
        for fin in range(i, len(lignes)):
            if fin > i and not (lignes[fin][:1].isspace() and lignes[fin].strip()):
                break
            if du_backlog(lignes[fin]):
                return Recopie(ligne=" ".join(" ".join(lignes[i:fin + 1]).split()))
    cites = set(du_backlog(_rangs(message)))
    if len(cites) < NOMMEES:
        return None
    nommees = [e.jalon.entree.id for e in forme(calculer(charger())).etapes if e.jalon.entree.id in cites]
    return Recopie(etapes=nommees) if len(nommees) >= NOMMEES else None
