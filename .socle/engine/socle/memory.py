"""Lecture de la mémoire : huit couches de markdown qu'un script sait lire.

Le format est décrit dans `engine/socle/FORMAT.md`. En bref :

- chaque fichier de mémoire commence par `<!-- socle: couche=… zone=… -->` ;
- une entrée est un titre `## <ID> — <titre>`, suivi d'une ligne de
  métadonnées `> clé : valeur · clé : valeur` ;
- un identifiant est stable : `F-0001` (fait), `B-0001` (besoin),
  `T-0001` (tâche), `L-0001` (lot), `JA-0001` (jalon), `ADR-0001`
  (décision), `D-0001` (demande), `J-2026-10-10-A` (journal), `C-0001`
  (consigne de l'humain).

Ce module ne juge rien : il lit. Les contrôles vivent dans `controles_memoire`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from socle import config, language as langue, utils as outils
from socle.messages import a_traduire, trad

TYPES = {
    "F": "canonique",
    "B": "backlog",
    "T": "backlog",
    "L": "backlog",
    "JA": "backlog",
    "ADR": "decisions",
    "J": "journal",
    "D": "demandes",
    "C": "consignes",
}
# Les quatre formes d'une entrée du backlog, chacune son préfixe (ADR-0083) :
# un besoin, une tâche, un lot, un jalon. La forme se lit sur l'identifiant.
BACKLOG = ("B", "T", "L", "JA")
FORMES = {"B": "besoin", "T": "tache", "L": "lot", "JA": "jalon"}
COUCHES = ("canonique", "actif", "consignes", "decisions", "journal", "backlog", "demandes", "passation")
ZONES = ("publique",)

# Un identifiant, où qu'il soit. La forme du numéro est vérifiée après coup :
# `J-` exige une date et une lettre, les autres quatre chiffres.
ID_RE = re.compile(
    r"(?<![\w-])(?P<type>ADR|JA|F|B|T|L|D|J|C)-"
    r"(?P<num>\d{4}(?:-\d{2}-\d{2}-[A-Z]{1,2})?)(?![\w-])"
)
NUM_JOURNAL = re.compile(r"^\d{4}-\d{2}-\d{2}-[A-Z]{1,2}$")
NUM_SIMPLE = re.compile(r"^\d{4}$")

# La fermeture d'un titre, des dièses, ne se retire que précédée d'une espace,
# comme en CommonMark : « C# » garde le sien (B-0203).
TITRE_RE = re.compile(r"^(?P<niveau>#{1,6})\s+(?P<reste>.*?)(?:\s+#+)?\s*$")
ENTETE_ENTREE = re.compile(
    r"^(?P<id>(?:ADR|JA|F|B|T|L|D|J|C)-[\d-]+[A-Z]{0,2})\s*[—–-]\s*(?P<titre>.+)$"
)
# Un titre qui commence comme une entrée, lisible ou non.
TITRE_D_ENTREE = re.compile(r"^(?:ADR|JA|F|B|T|L|D|J|C)-\d")
ENTETE_FICHIER = re.compile(r"<!--\s*socle\s*:(?P<corps>.*?)-->")
CLOTURE_CODE = re.compile(r"^\s*(```|~~~)")

# Statuts lisibles par machine, sous leur forme canonique (sans accents).
STATUTS = {
    "F": {"mesure", "suppose", "refute", "valide"},
    **{t: {"ouvert", "en-cours", "bloque", "fait", "abandonne"} for t in BACKLOG},
    "ADR": {"proposee", "acceptee", "remplacee", "rejetee", "abandonnee"},
    "C": {"en-vigueur", "levee"},
}
BACKLOG_CLOS = {"fait", "abandonne"}
# La ligne de résumé d'une consigne de l'humain, son titre, que le démarrage
# injecte : en octets UTF-8 au plus.
RESUME_DE_CONSIGNE = 120
# Le sous-dossier du backlog en dossier où `socle archive` range les sujets
# clos, à l'écart des ouverts.
DOSSIER_CLOS = "closed"

DOSSIER = config.FORMAT_ACTUEL.memoire
SUFFIXE_REPONSE = config.FORMAT_ACTUEL.reponse


def est_memoire(chemin: str) -> bool:
    return chemin.startswith(DOSSIER + "/")


def est_reponse(chemin: str) -> bool:
    """Une réponse humaine, à côté de sa demande."""
    return est_memoire(chemin) and chemin.endswith(SUFFIXE_REPONSE)


def demande_de_reponse(chemin: str) -> str:
    """Le chemin de la demande à laquelle répond un fichier de réponse."""
    return chemin[: -len(SUFFIXE_REPONSE)] + ".md" if chemin.endswith(SUFFIXE_REPONSE) else chemin


def dossier_propre(chemin: str) -> str | None:
    """Le dossier d'un fichier qui porte une seule entrée (une décision, une
    demande, un sujet du backlog) ; `None` pour un fichier qui en porte
    plusieurs."""
    if couche_attendue(chemin) in ("decisions", "demandes", "backlog"):
        return chemin.rsplit("/", 1)[0]
    return None


def nom_de_fichier(titre: str) -> str:
    """Le titre d'une entrée qui a son propre fichier (décision, demande,
    sujet du backlog), réduit pour son nom : `ADR-0003-<ceci>.md`."""
    s = re.sub(r"[^a-z0-9]+", "-", outils.sans_accents(titre).lower()).strip("-")
    return s[:50].rstrip("-") or "sans-titre"


def id_valide(type_: str, num: str) -> bool:
    if type_ == "J":
        return bool(NUM_JOURNAL.match(num))
    return bool(NUM_SIMPLE.match(num))


def decouper_id(ident: str) -> tuple[str, str] | None:
    m = ID_RE.fullmatch(ident)
    if not m or not id_valide(m["type"], m["num"]):
        return None
    return m["type"], m["num"]


def fichier_journal(dossier: Path, mois: str, budget: int | None = None, ajout: int = 0) -> Path:
    """Le fichier du journal où écrire une entrée de `ajout` octets : celui du
    mois (`AAAA-MM.md`), puis `AAAA-MM-2.md`, `AAAA-MM-3.md`… quand le
    précédent dépasserait son budget. Le journal est en ajout seul : un
    fichier plein ne se vide pas, le mois continue dans le suivant."""
    n = 1
    while True:
        p = dossier / (f"{mois}.md" if n == 1 else f"{mois}-{n}.md")
        suivant = dossier / f"{mois}-{n + 1}.md"
        if not suivant.is_file() and (not p.is_file() or budget is None or p.stat().st_size + ajout <= budget):
            return p
        n += 1


def lignes_hors_code(texte: str):
    """(numéro de ligne, ligne, dans_un_bloc_de_code) pour chaque ligne."""
    dedans = False
    for i, ligne in enumerate(texte.splitlines(), start=1):
        if CLOTURE_CODE.match(ligne):
            yield i, ligne, True
            dedans = not dedans
            continue
        yield i, ligne, dedans


# Un texte barré (`~~…~~`, `<s>…</s>`, `<del>…</del>`) dit ce qui n'est plus :
# ses chemins et ses liens ne se jugent pas comme vivants (B-0087).
TEXTE_BARRE = re.compile(r"~~[^~\n]+?~~|<(?P<balise>s|del|strike)>.*?</(?P=balise)>", re.I)


def sans_barre(ligne: str) -> str:
    """La ligne sans ce qu'elle barre."""
    return TEXTE_BARRE.sub(" ", ligne)


def mentions(texte: str) -> list[tuple[str, int]]:
    """Les identifiants mentionnés hors des blocs de code clôturés, avec leur
    ligne. Les blocs clôturés portent des exemples, pas des références."""
    res = []
    for i, ligne, code in lignes_hors_code(texte):
        if code:
            continue
        for m in ID_RE.finditer(ligne):
            if id_valide(m["type"], m["num"]):
                res.append((m.group(0), i))
    return res


def parser_meta(lignes: list[str]) -> dict[str, str]:
    """`> statut : mesuré · preuve : commit:abc1234` → {"statut": "mesuré", …}.

    Clés sans accents ni majuscules, valeurs telles qu'écrites (accents graves
    compris : ils délimitent les commandes). Le séparateur est le point médian
    seul — une barre verticale apparaît trop souvent dans une commande."""
    brut = " · ".join(l.lstrip().removeprefix(">").strip() for l in lignes)
    meta: dict[str, str] = {}
    for morceau in re.split(r"\s+·\s+|^·\s+", brut):
        if ":" not in morceau:
            continue
        k, v = morceau.split(":", 1)
        k = outils.cle(k)
        if not k or " " in k:
            continue
        meta[langue.champ(k)] = v.strip()
    return meta


def nettoyer(valeur: str) -> str:
    return valeur.strip().strip("`").strip()


def ref_ce_commit(e: "Entree") -> str | None:
    """La valeur `ce commit` (`this commit`) telle que le champ `ref` de
    l'entrée l'écrit, seule ou parmi d'autres références : le commit qui
    l'a écrite sur la ligne de métadonnées, celui qui clôt l'entrée
    (ADR-0117) ; `None` sans elle."""
    for morceau in re.split(r"[,;]", e.meta.get("ref", "")):
        if langue.valeur(nettoyer(morceau)) == "ce-commit":
            return nettoyer(morceau)
    return None


# La passation à une session neuve (`memory/handoff.md`) : ni entrée ni
# identifiant, un en-tête, un titre, son estampille sur une ligne `>`, puis
# ce qui attend. `socle handoff write` l'écrit, `socle handoff check` la lit
# sur les branches distantes.
FORMAT_HEURE = "%Y-%m-%dT%H:%M:%SZ"


def heure_utc(texte: str) -> datetime:
    """Une heure ISO 8601 (`2026-11-24T10:05:00Z`), en UTC ; sans fuseau,
    elle est en UTC. `ValueError` sinon."""
    h = datetime.fromisoformat(texte.strip().replace("Z", "+00:00"))
    return h.replace(tzinfo=timezone.utc) if h.tzinfo is None else h.astimezone(timezone.utc)


@dataclass(frozen=True)
class Passation:
    """Une passation : son estampille, l'heure `écrite` et la `branche`, qui
    l'identifie, quel que soit le commit qui la porte ; la chaîne des lots
    menés sans message de l'humain ; ce qui attend, tel qu'écrit. Une
    passation programmée porte aussi son heure de `départ` et ses chiffres,
    l'utilisation des fenêtres et le coût estimé, tels qu'écrits
    (ADR-0120), et le plafond de la semaine quand la politique le règle
    (B-0419) ; `motifs`, le jugement de chaque fenêtre que `socle handoff
    write` imprime, ne s'écrit pas."""

    ecrite: datetime
    branche: str
    chaine: int
    attente: str = ""
    depart: datetime | None = None
    utilisation: str = ""
    cout: str = ""
    plafond: str = ""
    motifs: tuple[str, ...] = field(default=(), compare=False, repr=False)

    @property
    def estampille(self) -> tuple[datetime, str]:
        return self.ecrite, self.branche

    @property
    def heure(self) -> str:
        return self.ecrite.strftime(FORMAT_HEURE)


def lire_passation(texte: str) -> tuple[Passation | None, list[str], int]:
    """La passation d'un `handoff.md`, ses fautes de forme, et la ligne de
    son estampille (sa première ligne `>`, 1 sans elle) : `None` quand
    l'heure, la branche ou la chaîne ne se lit pas."""
    lignes = texte.splitlines()
    debut = next((k for k, l in enumerate(lignes) if l.lstrip().startswith(">")), len(lignes))
    fin = debut
    while fin < len(lignes) and lignes[fin].lstrip().startswith(">"):
        fin += 1
    meta = parser_meta(lignes[debut:fin])
    fautes, ecrite = [], None
    try:
        ecrite = heure_utc(nettoyer(meta.get("ecrite", "")))
    except ValueError:
        fautes.append(trad("la passation n'a pas d'heure `écrite` lisible : une heure ISO 8601 en UTC "
                           "(2026-11-25T03:10:00Z)"))
    branche = nettoyer(meta.get("branche", ""))
    if not branche or any(c.isspace() for c in branche):
        fautes.append(trad("la passation ne nomme pas sa `branche` : un nom de branche, sans espace"))
    chaine = nettoyer(meta.get("chaine", ""))
    if not (chaine.isascii() and chaine.isdigit()):
        fautes.append(trad("la passation n'a pas de `chaîne` lisible : un entier, 0 ou plus"))
    depart = None
    if "depart" in meta:
        try:
            depart = heure_utc(nettoyer(meta["depart"]))
        except ValueError:
            fautes.append(trad("la passation n'a pas d'heure de `départ` lisible : une heure ISO 8601 en UTC "
                               "(2026-11-25T03:10:00Z)"))
    ligne = debut + 1 if debut < len(lignes) else 1
    if fautes or ecrite is None:
        return None, fautes, ligne
    return Passation(ecrite, branche, int(chaine), "\n".join(lignes[fin:]).strip(), depart,
                     meta.get("utilisation", "").strip(), meta.get("cout", "").strip(),
                     meta.get("plafond-semaine", "").strip()), [], ligne


def texte_passation(p: Passation, lg: str) -> str:
    """Le fichier `handoff.md` d'une passation, dans la langue de la mémoire ;
    `p.attente` est le texte qui suit l'estampille. Le départ d'une passation
    programmée et ses chiffres vont sur une seconde ligne `>` (ADR-0120), le
    plafond de la semaine en dernier, quand la politique le règle (B-0419)."""
    def ligne(paires) -> str:
        return "> " + " · ".join(f"{langue.mot(langue.CHAMPS, k, lg)} : {v}" for k, v in paires)

    champs = ligne((("ecrite", p.heure), ("branche", p.branche), ("chaine", p.chaine)))
    if p.depart is not None:
        champs += "\n" + ligne((("depart", p.depart.strftime(FORMAT_HEURE)), ("utilisation", p.utilisation),
                                ("cout", p.cout)) + ((("plafond-semaine", p.plafond),) if p.plafond else ()))
    return (f"{langue.entete_fichier('passation', 'publique', lg)}\n"
            f"# {langue.mot(langue.TEXTES, 'titre-passation', lg)}\n\n{champs}\n\n{p.attente.strip()}\n")


# Une référence dans une valeur de métadonnée : `commit:abc1234`,
# `fichier:chemin[#ancre|:ligne]`, `cmd:outil` ou ``cmd:`commande, avec virgule` ``,
# `url:…` (jamais suivie : aucun service externe). Les identifiants de mémoire
# se reconnaissent seuls.
# Une forme entre accents graves commence sans espace : sinon « `commit:` et
# la suite » se lirait comme une référence qui court jusqu'au prochain accent.
# Le type commence un mot : ni lettre, ni chiffre, ni tiret avant lui. Sinon
# le champ d'un refus du journal des hooks, `git-pre-commit:hooks.filtre`,
# recopié dans une entrée, se lirait comme un commit `hooks.filtre` (B-0388).
REF_RE = re.compile(
    r"(?<![\w-])(?P<type>commit|fichier|file|cmd|url):(?:`(?P<entre>[^`\s][^`]*)`|(?P<nu>[^\s,;`]+))"
)


def sans_ponctuation_finale(cible: str) -> str:
    """Une référence nue en fin de phrase, ou entre parenthèses, sans le point
    ou la parenthèse qui la suit ; une parenthèse ouverte dans la
    référence garde sa fermante."""
    while cible:
        fin = cible[-1]
        if fin in ".:!?»\"'" or (fin == ")" and cible.count(")") > cible.count("(")) \
                or (fin == "]" and cible.count("]") > cible.count("[")):
            cible = cible[:-1]
        else:
            break
    return cible


def references(valeur: str) -> list[tuple[str, str]]:
    """[(type, cible)] : types `commit`, `fichier`, `cmd`, `url`, `id`."""
    res = []
    for m in REF_RE.finditer(valeur):
        cible = m["entre"] if m["entre"] else sans_ponctuation_finale(m["nu"])
        res.append((langue.reference(m["type"]), cible.strip()))
    sans_refs = REF_RE.sub(" ", valeur)
    for m in ID_RE.finditer(sans_refs):
        if id_valide(m["type"], m["num"]):
            res.append(("id", m.group(0)))
    return res


@dataclass
class Entree:
    id: str
    type: str
    titre: str
    barre: bool
    meta: dict[str, str]
    niveau: int
    fichier: str
    ligne: int
    texte: str
    corps: str
    parent: str | None = None  # l'entrée de journal qui l'archive, le cas échéant

    @property
    def statut(self) -> str:
        """Sous sa clé interne, quelle que soit la langue où il est écrit."""
        return langue.statut(self.type, nettoyer(self.meta.get("statut", "")))

    def refs(self, *cles: str) -> list[tuple[str, str]]:
        res = []
        for k in cles:
            if k in self.meta:
                res += references(self.meta[k])
        return res

    @property
    def archivee(self) -> bool:
        return self.parent is not None

    @property
    def anciens(self) -> list[str]:
        """Les numéros qu'une entrée renumérotée a portés (`ancien : B-0235`,
        ADR-0083) : ils se résolvent vers elle, et ne se réattribuent
        jamais."""
        return [c for t, c in self.refs("ancien") if t == "id"]

    @property
    def forme(self) -> str | None:
        """La forme d'une entrée du backlog, lue sur son identifiant :
        `besoin`, `tache`, `lot` ou `jalon` ; `None` hors du backlog."""
        return FORMES.get(self.type)


@dataclass
class FichierMemoire:
    chemin: str
    texte: str
    couche: str | None = None
    zone: str | None = None
    entete: dict[str, str] = field(default_factory=dict)
    entrees: list[Entree] = field(default_factory=list)
    # Les titres qui commencent comme une entrée sans en être une lisible
    # (`## J-2026-10-10 titre`) : (ligne, titre). L'entrée n'est pas lue.
    illisibles: list[tuple[int, str]] = field(default_factory=list)


def couche_attendue(chemin: str) -> str | None:
    """La couche que l'emplacement impose. `None` : pas un fichier de mémoire.
    Les couches gardent leurs noms internes, quel que soit le nom du fichier."""
    if not est_memoire(chemin) or not chemin.endswith(".md"):
        return None
    f = config.FORMAT_ACTUEL
    if chemin.startswith(f.archives + "/") or chemin == f.memoire + "/README.md":
        return None
    if chemin == f.passation:
        return "passation"
    for couche, lieu in (("canonique", f.canonique), ("actif", f.actif), ("consignes", f.consignes)):
        if chemin == lieu:
            return couche
    for couche, lieu in (("backlog", f.backlog), ("decisions", f.decisions),
                         ("journal", f.journal), ("demandes", f.demandes)):
        reste = chemin[len(lieu) + 1:] if chemin.startswith(lieu + "/") else None
        if couche == "backlog" and reste and reste.startswith(DOSSIER_CLOS + "/"):
            reste = reste[len(DOSSIER_CLOS) + 1:]
        if reste is not None and "/" not in reste:
            return couche
    return "inconnue"


def parmi_les_clos(chemin: str) -> bool:
    """Le fichier d'un sujet rangé avec les sujets clos."""
    return couche_attendue(chemin) == "backlog" and chemin.rsplit("/", 2)[-2:-1] == [DOSSIER_CLOS]


def hors_des_clos(chemin: str) -> str:
    """Le chemin d'un sujet comme s'il était parmi les ouverts : ce que
    ses plafonds visent, où qu'il soit rangé."""
    if not parmi_les_clos(chemin):
        return chemin
    dossier, nom = chemin.rsplit("/", 1)
    return dossier.removesuffix("/" + DOSSIER_CLOS) + "/" + nom


def analyser(chemin: str, texte: str) -> FichierMemoire:
    f = FichierMemoire(chemin=chemin, texte=texte)
    lignes = texte.splitlines()
    for ligne in lignes:
        if ligne.strip():
            m = ENTETE_FICHIER.search(ligne)
            if m:
                for paire in m["corps"].split():
                    if "=" in paire:
                        k, v = langue.entete(*paire.split("=", 1))
                        f.entete[k] = v
                f.couche = f.entete.get("couche")
                f.zone = f.entete.get("zone")
            break

    # Les titres hors des blocs de code.
    titres = []
    for i, ligne, code in lignes_hors_code(texte):
        if code:
            continue
        m = TITRE_RE.match(ligne)
        if m:
            titres.append((i, len(m["niveau"]), m["reste"]))

    pile: list[Entree] = []  # entrées ouvertes, pour rattacher les archives
    for k, (i, niveau, reste) in enumerate(titres):
        # Fin du bloc : le prochain titre de niveau inférieur ou égal.
        fin = len(lignes)
        for j, niv2, _ in titres[k + 1 :]:
            if niv2 <= niveau:
                fin = j - 1
                break
        while pile and pile[-1].niveau >= niveau:
            pile.pop()
        m = ENTETE_ENTREE.match(reste)
        morceaux = decouper_id(m["id"]) if m else None
        if morceaux is None:
            if TITRE_D_ENTREE.match(reste):
                f.illisibles.append((i, reste))
            continue
        type_ = morceaux[0]
        titre = m["titre"].strip()
        barre = titre.startswith("~~") and titre.endswith("~~") and len(titre) > 4
        bloc = lignes[i - 1 : fin]
        # La ligne de métadonnées : les lignes `>` qui suivent le titre,
        # après d'éventuelles lignes vides.
        j = 1
        while j < len(bloc) and not bloc[j].strip():
            j += 1
        meta_lignes = []
        while j < len(bloc) and bloc[j].lstrip().startswith(">"):
            meta_lignes.append(bloc[j])
            j += 1
        e = Entree(
            id=m["id"],
            type=type_,
            titre=titre.strip("~").strip() if barre else titre,
            barre=barre,
            meta=parser_meta(meta_lignes),
            niveau=niveau,
            fichier=chemin,
            ligne=i,
            texte="\n".join(bloc).rstrip(),
            corps="\n".join(bloc[j:]).strip(),
        )
        parents = [p for p in pile if p.type == "J"]
        if parents and type_ != "J":
            e.parent = parents[-1].id
        f.entrees.append(e)
        pile.append(e)
    return f


@dataclass
class Memoire:
    """Toute la mémoire d'une révision (ou de l'arbre de travail)."""

    racine: Path
    rev: str | None
    fichiers: dict[str, FichierMemoire] = field(default_factory=dict)
    # Les demandes qui ont leur réponse, par le chemin de la demande : un sujet
    # qui en attend une est prêt une fois qu'elle est répondue (D-0064).
    repondues: set[str] = field(default_factory=set)

    @classmethod
    def charger(cls, racine: Path, rev: str | None = None) -> "Memoire":
        mem = cls(racine=racine, rev=rev)
        if rev is None:
            chemins = sorted(outils.fichiers_courants(racine))
        else:
            chemins = outils.fichiers_a(racine, rev)
        mem.repondues = {demande_de_reponse(c) for c in chemins if est_reponse(c)}
        chemins = [c for c in chemins if couche_attendue(c) is not None]
        # À une révision, tous les fichiers d'un coup : un `git show` par
        # fichier coûtait l'essentiel de la lecture prouvée.
        textes = outils.lire_plusieurs(racine, rev, chemins) if rev is not None else {}
        for c in chemins:
            texte = textes.get(c) if rev is not None else outils.lire_a(racine, rev, c)
            if texte is None:
                continue
            mem.fichiers[c] = analyser(c, texte)
        return mem

    def entrees(self, type_: str | tuple[str, ...] | None = None):
        """Les entrées d'un type, ou de plusieurs (`BACKLOG`, les quatre
        formes du backlog)."""
        types = (type_,) if isinstance(type_, str) else type_
        for f in self.fichiers.values():
            for e in f.entrees:
                if types is None or e.type in types:
                    yield e

    def definitions(self) -> dict[str, list[Entree]]:
        res: dict[str, list[Entree]] = {}
        for e in self.entrees():
            res.setdefault(e.id, []).append(e)
        return res

    def entree(self, ident: str) -> Entree | None:
        defs = self.definitions().get(ident)
        return defs[0] if defs else None

    def anciens(self) -> dict[str, Entree]:
        """{ancien numéro : l'entrée qui le porte désormais} (ADR-0083)."""
        return {a: e for e in self.entrees(BACKLOG) for a in e.anciens}

    def resoudre(self, ident: str) -> Entree | None:
        """L'entrée d'un identifiant, ou celle qu'un ancien numéro désigne
        désormais."""
        return self.entree(ident) or self.anciens().get(ident)

    def prochain_id(self, type_: str, date: str | None = None,
                    pris_ailleurs: set[str] = frozenset()) -> str:
        """Le prochain identifiant libre d'un type. Calculé, jamais deviné :
        deux sessions qui devinent tombent sur le même. `pris_ailleurs` : ceux
        que d'autres branches ont déjà pris. Un ancien numéro reste pris."""
        return prochain_libre(type_, set(self.definitions()) | set(self.anciens()) | set(pris_ailleurs), date)


def prochain_libre(type_: str, pris: set[str], date: str | None = None) -> str:
    """Le premier identifiant d'un type que `pris` ne contient pas : le
    numéro qui suit le plus grand, ou la lettre suivante du jour."""
    prefixe = type_ + "-"
    if type_ == "J":
        if date is None:
            raise ValueError(trad("un identifiant de journal exige une date"))
        for lettre in _lettres():
            cand = f"{prefixe}{date}-{lettre}"
            if cand not in pris:
                return cand
    n = 1 + max(
        (int(i[len(prefixe):]) for i in pris if i.startswith(prefixe) and i[len(prefixe):].isdigit()),
        default=0,
    )
    return f"{prefixe}{n:04d}"


def rang_au_journal(ident: str) -> tuple[str, int, str]:
    """Où se range une entrée du journal : par sa date,
    puis par sa lettre dans l'ordre où `_lettres` les donne, `Z` avant `AA`.
    Triés comme du texte, les identifiants mettaient `Z` après `AD` : dès la
    vingt-septième entrée d'une journée, l'état donnait celle du matin pour
    la dernière (B-0510)."""
    date, _, lettre = ident[2:].rpartition("-")
    return date, len(lettre), lettre


def _lettres():
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    yield from alphabet
    for a in alphabet:
        for b in alphabet:
            yield a + b


# --------------------------------------------------------------------------
# Lecture prouvée
# --------------------------------------------------------------------------
#
# Une entrée a une empreinte : les huit premiers caractères du SHA-256 de son
# texte. Citer `ADR-0003@1a2b3c4d`, c'est montrer qu'on a eu sous les yeux
# CETTE version de l'entrée : l'empreinte ne s'obtient qu'en la lisant
# (`socle show`), et elle change dès que l'entrée change. Un index — la liste
# des décisions, celle du backlog ouvert — a la sienne, `decisions@…` ou
# `backlog@…`, qui prouve qu'on a consulté l'ensemble avant d'y ajouter.
# Ça ne prouve pas qu'on a compris ; ça prouve qu'on a lu, et quelle version.

CITATION_RE = re.compile(
    r"(?<![\w-])(?P<id>(?:ADR|JA|F|B|T|L|D|J|C)-\d{4}(?:-\d{2}-\d{2}-[A-Z]{1,2})?)@(?P<empreinte>[0-9a-f]{8})(?![\w-])"
)
INDEX_RE = re.compile(r"(?<![\w-])(?P<index>decisions|backlog)@(?P<empreinte>[0-9a-f]{8})(?![\w-])")
INDEX_TYPES = {"decisions": ("ADR",), "backlog": BACKLOG}
# Une page imprimée d'un index, en caractères, tout compris (ADR-0196) :
# Claude Code montre en entier 30 000 caractères d'une commande, et 2 Ko
# au-delà. La marge va à ce que `socle new` imprime avec elle.
PAGE_INDEX = 28_000
# Ce qu'une page garde pour son en-tête et ses lignes de coupe.
AUTOUR_DE_LA_PAGE = 1_000
# Un titre, en octets, dans un index qui ne tient pas en une page.
TITRE_INDEX = 100


def _texte_d_avant_rangement(e: Entree) -> str:
    """Le texte d'une entrée archivée, ses titres remontés au niveau 2 des
    entrées de son fichier d'origine : ranger au journal les baisse
    (`archive.ranger_consignes`). Le texte tel quel d'une autre entrée."""
    baisse = e.niveau - 2 if e.archivee else 0
    return re.sub(rf"(?m)^#{{{baisse}}}(?=#+\s)", "", e.texte) if baisse > 0 else e.texte


def empreinte_entree(e: Entree) -> str:
    """L'empreinte d'une entrée : son titre et son corps, sans sa ligne de
    métadonnées (les lignes `>` qui suivent le titre). Changer un statut, ce
    qu'une entrée attend ou ce qu'elle a lu ne périme plus ses citations, et
    deux entrées qui se citent dans leurs métadonnées ne se périment plus
    l'une l'autre (D-0086, ADR-0053). Rangée au journal, une entrée garde la
    sienne (ADR-0194)."""
    return _empreinte_du_corps(_texte_d_avant_rangement(e))


def _empreinte_du_corps(texte: str) -> str:
    lignes = texte.strip().splitlines()
    j = 1
    while j < len(lignes) and not lignes[j].strip():
        j += 1
    k = j
    while k < len(lignes) and lignes[k].lstrip().startswith(">"):
        k += 1
    corps = "\n".join(l.rstrip() for l in lignes[k:]).strip()
    titre = lignes[0].rstrip() if lignes else ""
    return outils.sha256(f"{titre}\n{corps}" if corps else titre)[:8]


def empreinte_texte_entier(e: Entree) -> str:
    """L'empreinte du texte entier de l'entrée, métadonnées comprises : celle
    des citations écrites avant D-0086, qui restent valides tant qu'elles
    correspondent."""
    texte = "\n".join(l.rstrip() for l in e.texte.strip().splitlines())
    return outils.sha256(texte)[:8]


def empreintes_entree(e: Entree) -> set[str]:
    """Les empreintes qu'une citation de cette version peut porter : pour une
    entrée archivée, aussi celle de son texte tel que le journal le porte,
    que donnait `socle show` avant ADR-0194."""
    return {empreinte_entree(e), empreinte_texte_entier(e), _empreinte_du_corps(e.texte)}


def lignes_index(mem: "Memoire", index: str, sauf: set[str] = frozenset(), titre: int | None = None) -> list[str]:
    """Une ligne par entrée : décisions en vigueur ou non, backlog non clos ;
    les titres entiers, dont se calcule l'empreinte, ou en `titre` octets."""
    res = []
    for e in mem.entrees(INDEX_TYPES[index]):
        if e.archivee or e.id in sauf:
            continue
        if index == "backlog" and e.statut in BACKLOG_CLOS:
            continue
        montre = e.titre if titre is None else outils.raccourcir(e.titre, titre)
        res.append(f"{e.id} — {montre} ({e.statut})")
    return sorted(res)


def pages_index(mem: "Memoire", index: str) -> tuple[list[list[str]], bool]:
    """Les lignes de l'index par pages que l'agent voit en entier, et si leurs
    titres sont coupés (ADR-0196) : entiers quand tout tient en une page,
    sinon en `TITRE_INDEX` octets, sur autant de pages qu'il en faut."""
    place = PAGE_INDEX - AUTOUR_DE_LA_PAGE
    lignes = lignes_index(mem, index)
    coupes = sum(len(l) + 1 for l in lignes) > place
    if coupes:
        lignes = lignes_index(mem, index, titre=TITRE_INDEX)
    pages: list[list[str]] = [[]]
    taille = 0
    for ligne in lignes:
        if pages[-1] and taille + len(ligne) + 1 > place:
            pages.append([])
            taille = 0
        pages[-1].append(ligne)
        taille += len(ligne) + 1
    return pages, coupes


# --------------------------------------------------------------------------
# L'ordre du backlog (ADR-0083) : un besoin, une tâche, un lot ou un jalon
# attend d'autres entrées (`après`) ; une tâche nomme son besoin, un lot
# attend ses tâches, un jalon ses besoins ; ce qui vient ensuite se calcule.
# --------------------------------------------------------------------------


def dependances(e: Entree) -> list[str]:
    """Ce qu'une entrée du backlog attend (`après : B-0012, D-0014`) : des
    entrées du backlog, et des demandes, attendues jusqu'à leur réponse
    (D-0064)."""
    return [c for t, c in e.refs("apres") if t == "id"]


def est_besoin(e: Entree) -> bool:
    return e.type == "B"


def est_tache(e: Entree) -> bool:
    return e.type == "T"


def est_lot(e: Entree) -> bool:
    """Un lot (`L-`) : les tâches qu'on mène et relit ensemble, qu'il attend
    par `après`, avec le lot d'avant (ADR-0079, ADR-0083). Il n'est jamais à
    prendre ; il se clôt quand ses tâches le sont."""
    return e.type == "L"


def est_jalon(e: Entree) -> bool:
    """Un jalon (`JA-`) : les besoins qui servent un même but, qu'il attend,
    avec le jalon d'avant."""
    return e.type == "JA"


def besoin_de(e: Entree) -> str | None:
    """Le besoin qu'une tâche sert (`besoin : B-NNNN`)."""
    ids = [c for t, c in e.refs("besoin") if t == "id"]
    return ids[0] if ids else None


def pour_l_humain(e: Entree) -> bool:
    """Une entrée que seul l'humain peut faire (`pour : humain`), quelle que
    soit la langue où elle est écrite."""
    return langue.valeur(nettoyer(e.meta.get("pour", ""))) == "humain"


def branches_gardees(mem: "Memoire") -> dict[str, list[str]]:
    """Les branches distantes que des entrées ouvertes du backlog gardent
    (`branche : <nom>`, plusieurs séparées par des virgules), chacune avec les
    entrées qui la nomment (ADR-0195). Le nom est exact, `origin/` retiré,
    jamais un motif. L'entrée close, elle ne garde plus rien."""
    res: dict[str, list[str]] = {}
    for e in mem.entrees(BACKLOG):
        if e.archivee or e.statut in BACKLOG_CLOS:
            continue
        for morceau in re.split(r"[,;]", e.meta.get("branche", "")):
            nom = nettoyer(morceau).removeprefix("origin/")
            if nom and e.id not in res.setdefault(nom, []):
                res[nom].append(e.id)
    return res


def pour_le_socle(e: Entree) -> bool:
    """Un défaut du socle vu dans ce projet (`pour : socle`), noté pour être
    envoyé au dépôt où le socle se corrige : le projet ne le découpe pas, et
    il n'est pas de sa réserve (ADR-0192)."""
    return est_besoin(e) and langue.valeur(nettoyer(e.meta.get("pour", ""))) == "socle"


def type_d_id(ident: str) -> str | None:
    """Le type d'un identifiant (`T`, `JA`…), `None` s'il n'en est pas un."""
    morceaux = decouper_id(ident)
    return morceaux[0] if morceaux else None


# Ce que chaque forme attend par `après` (D-0123, point 2) : un besoin, des
# besoins et des demandes ; une tâche, des tâches, des besoins et des
# demandes ; un lot, ses tâches, des demandes et le lot d'avant ; un jalon,
# ses besoins, des demandes et le jalon d'avant.
ATTENDUS = {"B": ("B", "D"), "T": ("T", "B", "D"), "L": ("T", "D", "L"), "JA": ("B", "D", "JA")}

PRIORITES = ("haute", "basse")


def priorite(e: Entree) -> str | None:
    """La priorité écrite d'une entrée (`priorité : haute` ou `basse`,
    D-0062), sous sa clé interne ; `None` pour la priorité normale, qui ne
    s'écrit pas."""
    v = nettoyer(e.meta.get("priorite", ""))
    return langue.valeur(v) if v else None


def rang(e: Entree) -> int | None:
    """Le rang d'un jalon (`rang : 1`, D-0270), que l'humain pose : entre
    deux jalons qu'aucun `après` n'ordonne, le plus petit rang passe
    d'abord, puis un jalon qui en a un avant celui qui n'en a pas, sans que
    l'un bloque l'autre. `None` sans rang entier, ou hors d'un jalon."""
    v = nettoyer(e.meta.get("rang", "")) if est_jalon(e) else ""
    return int(v) if v.isdigit() else None


def priorite_effective(e: Entree, entrees: dict[str, Entree]) -> str | None:
    """Celle d'une entrée, et celle de son besoin pour une tâche qui n'en a
    pas (ADR-0083)."""
    p = priorite(e)
    if p is None and est_tache(e) and besoin_de(e) in entrees:
        p = priorite(entrees[besoin_de(e)])
    return p


def demande_close(mem: "Memoire", e: Entree) -> bool:
    """Une demande qui n'est plus attendue : répondue, ou retirée."""
    return e.fichier in mem.repondues or "retiree" in e.meta


def _section(mots: dict) -> re.Pattern:
    return re.compile(r"^#{2,4}\s+(?:%s)\s*$" % "|".join(re.escape(x) for x in mots.values()), re.M | re.I)


SECTION_FAIT_QUAND = _section(langue.FAIT_QUAND)
SECTION_SATISFAIT_QUAND = _section(langue.SATISFAIT_QUAND)
CASE = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+(.+?)\s*$")


def section_de(e: Entree) -> re.Pattern:
    """La section des critères d'une entrée : « Satisfait quand » pour un
    besoin, un résultat ; « Fait quand » pour les autres formes."""
    return SECTION_SATISFAIT_QUAND if est_besoin(e) else SECTION_FAIT_QUAND


def criteres(e: Entree, section: re.Pattern | None = None) -> list[tuple[bool, str]]:
    """Les critères de la section d'une entrée (D-0064, ADR-0083), ou de
    `section` : (coché, texte), dans l'ordre ; vide sans section. Un titre
    cité dans un bloc de code n'en ouvre pas."""
    cites = {n for n, _, code in lignes_hors_code(e.corps) if code}
    m = next((m for m in (section or section_de(e)).finditer(e.corps)
              if len(e.corps[:m.start()].splitlines()) + 1 not in cites), None)
    if not m:
        return []
    res = []
    for ligne in e.corps[m.end():].splitlines():
        if ligne.startswith("#"):
            break
        c = CASE.match(ligne)
        if c:
            res.append((c.group(1) != " ", c.group(2)))
    return res


def se_ferme(besoin: Entree, taches: list[Entree]) -> bool:
    """Vrai quand le besoin, ses tâches toutes closes, se ferme « fait »
    (ADR-0119) : sa section cochée, et l'une de ses tâches faite, ou, s'il
    n'en a jamais eu, une case au moins. Ce qu'il attend encore se juge à
    part."""
    cases = criteres(besoin)
    if not all(coche for coche, _ in cases):
        return False
    return any(t.statut == "fait" for t in taches) if taches else bool(cases)


# --------------------------------------------------------------------------
# Les revues d'un lot (ADR-0084, ADR-0100) : sa section « Revues », une
# passe par dossier de `socle review`, chacune ses bloquants.
# --------------------------------------------------------------------------


def _mots(cle: str) -> str:
    return "|".join(re.escape(m) for m in langue.REVUES[cle].values())


SECTION_REVUES = _section(langue.REVUES["revues"])
TITRE_DE_PASSE = re.compile(r"^#{3,6}\s+(?:%s)\s+(?P<n>\d+)\b\s*(?:[—–-]\s*(?P<date>.*?))?\s*$" % _mots("passe"),
                            re.I)
# `Commits : <début>..<tête>`, suivi, quand la passe a relu des fichiers
# suivis que l'arbre de travail changeait hors de la mémoire, de
# `+ arbre de travail <empreinte>` : l'empreinte de ces changements.
LIGNE_COMMITS = re.compile(r"^\s*(?:%s)\s*:\s*(?P<debut>[0-9a-f]{4,40})\.\.(?P<tete>[0-9a-f]{4,40})"
                           r"(?:\s*\+\s*(?:%s)\s+(?P<arbre>[0-9a-f]{4,64}))?\s*$"
                           % (_mots("commits"), _mots("arbre")), re.I)
LIGNE_BLOQUANT = re.compile(r"^\s*[-*]\s+(?:%s)\s*:\s*(?P<texte>.+?)\s*$" % _mots("bloquant"), re.I)
# Une ligne de liste qui se donne pour un bloquant sans la forme que lit
# `passes` (`- **Bloquant** : …`, `- Bloquant 1 : …`, `1. Bloquant : …`,
# `- Bloquants : …`) : l'historique du lot ne la compterait pas parmi les
# bloquants de sa passe ; le contrôle du backlog la refuse.
BLOQUANT_PRESUME = re.compile(
    # Une puce suivie du mot, comme avant ; ou, puce, citation et case
    # facultatives, le mot suivi d'un séparateur, après un numéro au besoin
    # (`Bloquant : …`, `**Bloquant** : …`, `Bloquant 2 — …`, `-Bloquant : …`).
    r"^\s*(?:>\s*)*(?:(?:[-*+•]|\d+[.)])\s+(?:\[[ xX]\]\s*)?[*_]*(?:{m})s?(?![\w-])"
    r"|(?:(?:[-*+•]|\d+[.)])\s*)?(?:\[[ xX]\]\s*)?[*_]*(?:{m})s?[*_]*(?:\s*\d+)?[*_]*\s*[:—–])"
    .format(m=_mots("bloquant")), re.I)


@dataclass
class Passe:
    """Une passe de revue d'un lot, telle que sa section « Revues » la
    garde : son numéro et sa date, les commits relus (`debut..tete`, tels
    que `socle review` les a écrits, et l'empreinte de l'arbre de travail
    s'il était sale), et ses bloquants, la cause de chacun, telle que
    l'agent l'a consignée."""

    numero: int
    date: str
    debut: str | None = None
    tete: str | None = None
    bloquants: list[str] = field(default_factory=list)
    # L'empreinte des changements de l'arbre de travail hors de la mémoire
    # que la passe a relus en plus de `tete`, `None` s'il n'en avait pas.
    arbre: str | None = None


def _bornes_des_revues(e: Entree, texte: str | None = None) -> tuple[int, int] | None:
    """Où commence et finit la section « Revues » dans le corps d'une
    entrée, ou dans `texte` : jusqu'au titre suivant de même niveau ou plus
    haut."""
    texte = e.corps if texte is None else texte
    m = SECTION_REVUES.search(texte)
    if not m:
        return None
    niveau = len(m.group(0)) - len(m.group(0).lstrip("#"))
    fin = re.compile(r"^#{1,%d}\s" % niveau, re.M).search(texte, m.end())
    return m.start(), fin.start() if fin else len(texte)


def section_des_revues(e: Entree) -> str | None:
    """Le texte de la section « Revues » d'une entrée, titre compris."""
    bornes = _bornes_des_revues(e)
    return e.corps[bornes[0]:bornes[1]].strip() if bornes else None


def bloquants_mal_ecrits(e: Entree) -> list[tuple[int, str]]:
    """Les lignes de la section « Revues » de `e` qui se donnent pour un
    bloquant sans que `passes` les lise comme tel (`BLOQUANT_PRESUME` sans
    `LIGNE_BLOQUANT`) : leur numéro de ligne dans le fichier, et leur
    texte."""
    bornes = _bornes_des_revues(e, e.texte)
    if bornes is None:
        return []
    premiere = e.ligne + e.texte.count("\n", 0, bornes[0])
    return [(premiere + k, ligne.strip()) for k, ligne in enumerate(e.texte[bornes[0]:bornes[1]].split("\n"))
            if BLOQUANT_PRESUME.match(ligne) and not LIGNE_BLOQUANT.match(ligne)]


def passes(e: Entree) -> list[Passe]:
    """Les passes de revue qu'un lot garde, dans l'ordre de sa section."""
    texte = section_des_revues(e)
    if texte is None:
        return []
    res: list[Passe] = []
    for ligne in texte.splitlines()[1:]:
        t = TITRE_DE_PASSE.match(ligne)
        if t:
            res.append(Passe(int(t["n"]), (t["date"] or "").strip()))
            continue
        if not res:
            continue
        p = res[-1]
        c = LIGNE_COMMITS.match(ligne)
        if c and p.debut is None:
            p.debut, p.tete, p.arbre = c["debut"], c["tete"], c["arbre"]
            continue
        b = LIGNE_BLOQUANT.match(ligne)
        if b:
            p.bloquants.append(b["texte"])
    return res


@dataclass
class Ordre:
    """Ce qui vient ensuite : les tâches prêtes (ouvertes, pas encore en
    cours, dont tout ce qu'elles attendent, et ce qu'attend leur besoin, est
    clos), le prochain jalon et ses besoins ouverts, le prochain lot et
    l'avancement de ses tâches, les besoins à découper et à fermer, et le
    nombre d'entrées qui attendent encore, selon ce qu'elles attendent."""

    prets: list[Entree]
    jalon: Entree | None
    restants: list[str]
    en_attente: int
    # Les tâches prêtes de priorité basse, à part : l'agent les prend quand
    # c'est commode, et le dit (D-0062).
    basses: list[Entree] = field(default_factory=list)
    # Le prochain lot, et où en est ce qu'il attend hors des lots :
    # (identifiant, mot interne), dans l'ordre de son `après` (ADR-0079).
    lot: Entree | None = None
    avancement: list[tuple[str, str]] = field(default_factory=list)
    # Parmi celles qui attendent, celles qui attendent une entrée du backlog
    # non close, et celles qui attendent une demande sans réponse (D-0064,
    # B-0153).
    attendent_une_entree: int = 0
    attendent_une_demande: int = 0
    # Les besoins sans tâche ouverte ni rien d'ouvert qu'ils attendent, et
    # ceux que `socle close` accepterait (ADR-0083, ADR-0119).
    a_decouper: list[Entree] = field(default_factory=list)
    a_fermer: list[Entree] = field(default_factory=list)
    # Le prochain jalon n'a rien de prêt ni rien d'attendu de l'humain
    # (B-0425).
    jalon_sans_rien: bool = False
    # Les jalons qui se suivent rangés par leur seul numéro, sans le même
    # rang posé aux deux (D-0270, B-0461).
    jalons_par_numero: list[tuple[str, str]] = field(default_factory=list)


class Graphe:
    """Ce que les entrées du backlog attendent, lu une fois sur leurs
    `après` : l'ordre que l'état dit (`ordre`) et la suite du projet
    (`socle roadmap`) le calculent de même. Une entrée archivée n'y est
    pas."""

    def __init__(self, mem: "Memoire"):
        self.mem = mem
        self.entrees = {e.id: e for e in mem.entrees(BACKLOG) if not e.archivee}
        self.demandes = {e.id: e for e in mem.entrees("D")}
        self.ouverts = sorted(i for i in self.entrees if self.ouvert(i))

    def ouvert(self, i: str) -> bool:
        """Encore attendu : une entrée non close, ou une demande sans réponse."""
        if i in self.demandes:
            return not demande_close(self.mem, self.demandes[i])
        return i in self.entrees and self.entrees[i].statut not in BACKLOG_CLOS

    def deps(self, i: str) -> list[str]:
        """Ce qu'une entrée attend ; pour une tâche, aussi ce qu'attend son
        besoin (ADR-0083)."""
        e = self.entrees[i]
        res = dependances(e)
        b = self.entrees.get(besoin_de(e) or "") if est_tache(e) else None
        return res + [d for d in dependances(b) if d not in res] if b else res

    def attend(self, i: str) -> list[str]:
        """Ce qu'une entrée attend encore : ses attendus pas clos."""
        return [d for d in self.deps(i) if self.ouvert(d)]

    def attendus(self, i: str) -> set[str]:
        """Les entrées et les demandes encore attendues qu'une entrée attend,
        de proche en proche ; un cycle s'arrête (le contrôle de l'ordre le
        refuse)."""
        vus, pile = set(), list(self.deps(i))
        while pile:
            d = pile.pop()
            if d in vus or d == i or (d not in self.entrees and d not in self.demandes):
                continue
            vus.add(d)
            if d in self.entrees:
                pile += self.deps(d)
        return {d for d in vus if self.ouvert(d)}

    def _rang(self, i: str):
        """À choix égal : l'en cours d'abord, puis le rang d'un jalon
        (D-0270), puis l'identifiant."""
        e = self.entrees[i]
        r = rang(e)
        return e.statut != "en-cours", r is None, r or 0, i

    def premier(self, est) -> list[str]:
        """Ceux de cette forme, ouverts, qu'aucun autre de la forme ne précède,
        l'en cours d'abord, puis par identifiant."""
        return sorted((i for i in self.ouverts
                       if est(self.entrees[i])
                       and not any(d in self.entrees and est(self.entrees[d]) for d in self.attendus(i))),
                      key=self._rang)

    def dans_l_ordre(self, est) -> list[str]:
        """Ceux de cette forme, ouverts, dans leur ordre d'exécution : chacun
        après ceux de la forme qu'il attend, de proche en proche ; à choix
        égal, l'en cours d'abord, puis par identifiant. Ce qu'un cycle retient
        (le contrôle de l'ordre le refuse) vient à la fin, par identifiant."""
        reste = [i for i in self.ouverts if est(self.entrees[i])]
        avant = {i: {d for d in self.attendus(i) if d in reste} for i in reste}
        res: list[str] = []
        while reste:
            libres = sorted((i for i in reste if avant[i] <= set(res)), key=self._rang)
            if not libres:
                return res + sorted(reste)
            res.append(libres[0])
            reste.remove(libres[0])
        return res

    def par_numero(self, est) -> list[tuple[str, str]]:
        """Ceux de cette forme qui se suivent dans l'ordre d'exécution sans
        qu'un `après`, l'en cours ni un rang les ordonne : leur ordre vient
        de leur seul numéro, personne ne l'a choisi (D-0270)."""
        ordre = self.dans_l_ordre(est)
        return [(a, b) for a, b in zip(ordre, ordre[1:])
                if a not in self.attendus(b) and b not in self.attendus(a)
                and self._rang(a)[:3] == self._rang(b)[:3]]

    def a_demander(self, est) -> list[tuple[str, str]]:
        """Ceux de `par_numero` dont l'ordre reste à demander à l'humain : un
        même rang qu'il a posé aux deux les mène de front, un ordre donné
        (B-0461)."""
        return [(a, b) for a, b in self.par_numero(est)
                if rang(self.entrees[a]) is None or rang(self.entrees[b]) is None]

    def ou_en_est(self, i: str) -> str:
        """Où en est une entrée qu'on attend, en mot interne : le statut d'une
        tâche qui n'est plus ouverte, sinon `pret` ou `attend` ; pour une
        demande, `repondue` ou `sans-reponse` ; `inconnu` pour le reste."""
        if i in self.demandes:
            return "repondue" if demande_close(self.mem, self.demandes[i]) else "sans-reponse"
        if i not in self.entrees:
            return "inconnu"
        if self.entrees[i].statut != "ouvert":
            return self.entrees[i].statut
        return "attend" if self.attend(i) else "pret"


def ordre(mem: "Memoire") -> Ordre | None:
    """L'ordre du backlog, s'il en a un : sans `après`, tâche, lot, jalon ni
    priorité, rien."""
    g = Graphe(mem)
    if not any(dependances(e) or not est_besoin(e) or priorite(e) for e in g.entrees.values()):
        return None
    return ordre_de(g)


def ordre_de(g: Graphe) -> Ordre:
    """L'ordre que calcule `ordre`, sur un graphe déjà lu, même sans
    structure."""
    entrees, demandes, ouverts = g.entrees, g.demandes, g.ouverts
    jalons = g.premier(est_jalon)
    jalon = jalons[0] if jalons else None
    restants = sorted(d for d in dependances(entrees[jalon])
                      if g.ouvert(d) and (d in demandes or (d in entrees and est_besoin(entrees[d])))) if jalon else []
    du_jalon = set(restants)
    lots = g.premier(est_lot)
    lot = entrees[lots[0]] if lots else None
    rang = {"haute": 0, None: 1}

    def cle(i: str):
        """Celles du prochain jalon d'abord, puis par priorité."""
        e = entrees[i]
        return ((besoin_de(e) if est_tache(e) else i) not in du_jalon,
                rang.get(priorite_effective(e, entrees), 2), i)

    # Une tâche en cours ou bloquée n'est plus à prendre : l'état le dit à
    # part. Un besoin, un lot ni un jalon ne se prennent.
    a_prendre = [i for i in ouverts if est_tache(entrees[i]) and entrees[i].statut == "ouvert"]
    prets = sorted((i for i in a_prendre if not g.attend(i)), key=cle)
    basses = [i for i in prets if priorite_effective(entrees[i], entrees) == "basse"]
    prets = [i for i in prets if i not in basses]
    # Les besoins : ceux qui n'ont plus de tâche ouverte sont à fermer quand
    # `socle close` les accepterait (ADR-0119), ou à découper, s'ils
    # n'attendent plus rien. Un besoin pour l'humain ne se découpe pas :
    # l'humain le mène, l'agent le ferme sur sa parole (B-0363).
    taches: dict[str, list[Entree]] = {}
    for e in entrees.values():
        if est_tache(e) and besoin_de(e):
            taches.setdefault(besoin_de(e), []).append(e)
    a_fermer, a_decouper, attendent = [], [], []
    for i in ouverts:
        if not est_besoin(entrees[i]):
            continue
        siennes = taches.get(i, [])
        if any(t.statut not in BACKLOG_CLOS for t in siennes):
            continue
        if se_ferme(entrees[i], siennes) and not g.attend(i):
            a_fermer.append(i)
        elif g.attend(i):
            attendent.append(i)
        elif entrees[i].statut == "ouvert" and not pour_l_humain(entrees[i]) and not pour_le_socle(entrees[i]):
            a_decouper.append(i)
    # Ce qu'attendent celles qui ne sont pas prêtes : une entrée du backlog,
    # une demande, ou les deux (B-0153).
    attendus_ouverts = {i: g.attend(i)
                        for i in [*(i for i in a_prendre if i not in prets and i not in basses), *attendent]}
    attente_entree = sum(1 for ds in attendus_ouverts.values() if any(d in entrees for d in ds))
    attente_demande = sum(1 for ds in attendus_ouverts.values() if any(d in demandes for d in ds))
    avancement = [(d, g.ou_en_est(d)) for d in dict.fromkeys(dependances(lot))
                  if not (d in entrees and est_lot(entrees[d]))] if lot else []
    return Ordre([entrees[i] for i in prets], entrees[jalon] if jalon else None, restants, len(attendus_ouverts),
                 [entrees[i] for i in basses], lot, avancement, attente_entree, attente_demande,
                 [entrees[i] for i in sorted(a_decouper, key=cle)], [entrees[i] for i in a_fermer],
                 _sans_rien(g, restants, taches, {*prets, *basses}), g.a_demander(est_jalon))


def _sans_rien(g: "Graphe", restants: list[str], taches: dict[str, list[Entree]], pretes: set[str]) -> bool:
    """Le prochain jalon n'a rien de prêt ni rien d'attendu de l'humain
    (B-0425) : des besoins ouverts, et ni tâche prête ou en cours, ni demande
    qu'il ou l'une de ses tâches attend, ni besoin, tâche ou entrée bloquée
    pour l'humain. L'agent travaillerait ailleurs sans que l'humain le sache."""
    besoins = [b for b in restants if b in g.entrees]
    if not besoins or any(r in g.demandes for r in restants):
        return False
    for b in besoins:
        e = g.entrees[b]
        if pour_l_humain(e) or pour_le_socle(e) or e.statut != "ouvert" or any(d in g.demandes for d in g.attend(b)):
            return False
        for t in taches.get(b, []):
            if t.statut in BACKLOG_CLOS:
                continue
            if t.id in pretes or t.statut != "ouvert" or pour_l_humain(t) or any(
                    d in g.demandes for d in g.attend(t.id)):
                return False
    return True


# --------------------------------------------------------------------------
# La réserve (ADR-0118) : les besoins ouverts qu'aucun jalon ouvert
# n'attend. Chacun y entre avec sa raison (`réserve`) et le plus haut lot
# du backlog à son dernier tri (`trié`) ; récrire `trié`, c'est le trier.
# --------------------------------------------------------------------------

# Les lots clos depuis son dernier tri à partir desquels un besoin de la
# réserve est à placer (D-0213).
LOTS_SANS_TRI = 15
# Les besoins à placer que l'état demande de trier à la clôture d'un lot,
# au plus (B-0390) : les autres attendent les lots suivants, et leurs
# `trié` s'échelonnent, d'où ils reviennent par petits groupes.
TRIES_PAR_LOT = 5


def jalons_ouverts(g: Graphe) -> list[str]:
    """Les jalons ouverts, dans leur ordre d'exécution."""
    return g.dans_l_ordre(est_jalon)


def attendus_des_jalons(g: Graphe) -> set[str]:
    """Ce que les jalons ouverts nomment dans leur `après`."""
    return {d for j in g.ouverts if est_jalon(g.entrees[j]) for d in dependances(g.entrees[j])}


def reserve(g: Graphe) -> list[Entree]:
    """Les besoins de la réserve, par identifiant : ouverts, qu'aucun jalon
    ouvert ne nomme dans son `après`. Un défaut du socle, que l'humain
    envoie, n'en est pas. La seule définition : la feuille de route, l'état
    et le contrôle de la réserve la lisent."""
    attendus = attendus_des_jalons(g)
    return [g.entrees[i] for i in g.ouverts
            if est_besoin(g.entrees[i]) and i not in attendus and not pour_le_socle(g.entrees[i])]


def raison_de_reserve(e: Entree) -> str:
    """Pourquoi un besoin attend hors des jalons (`réserve : <raison>`) ;
    vide sans elle."""
    return nettoyer(e.meta.get("reserve", ""))


def _numero_de_lot(ident: str) -> int | None:
    m = ID_RE.fullmatch(nettoyer(ident))
    if m is None or m["type"] != "L" or not NUM_SIMPLE.match(m["num"]):
        return None
    return int(m["num"])


def tri_de(e: Entree) -> int | None:
    """Le numéro du lot que nomme le `trié` d'un besoin ; `None` sans
    lui."""
    return _numero_de_lot(e.meta.get("trie", ""))


def _lots(mem: "Memoire") -> dict[int, Entree]:
    """Les lots, archivés compris, par numéro."""
    res: dict[int, Entree] = {}
    for e in mem.entrees("L"):
        n = _numero_de_lot(e.id)
        if n is not None:
            res.setdefault(n, e)
    return res


def plus_haut_lot(mem: "Memoire") -> int:
    """Le numéro du plus haut lot, ouvert ou clos ; 0 sans lot."""
    return max(_lots(mem), default=0)


def tri_a_ecrire(mem: "Memoire") -> str | None:
    """Le `trié` qu'un tri écrit maintenant : le plus haut identifiant de
    lot ; `None` sans lot."""
    n = plus_haut_lot(mem)
    return f"L-{n:04d}" if n else None


def a_placer(g: Graphe) -> list[Entree]:
    """Les besoins de la réserve à trier, quand un jalon est ouvert : sans
    raison, ou avec `LOTS_SANS_TRI` lots clos ou plus d'un numéro supérieur
    à leur `trié` (sans lui, tous les lots clos comptent). Un
    besoin pour l'humain ne se trie pas : « Pour toi » le montre."""
    if not jalons_ouverts(g):
        return []
    clos = [n for n, e in _lots(g.mem).items() if e.statut in BACKLOG_CLOS]
    return [e for e in reserve(g) if not pour_l_humain(e)
            and (not raison_de_reserve(e) or sum(n > (tri_de(e) or 0) for n in clos) >= LOTS_SANS_TRI)]


def a_trier_au_lot(places: list[Entree]) -> list[Entree]:
    """Parmi des besoins à placer, ceux que la clôture
    d'un lot trie : les `TRIES_PAR_LOT` plus anciens, sans raison d'abord,
    puis par `trié` croissant (sans lui, le plus ancien), puis par
    identifiant (B-0390). Le tri entier qu'exige la clôture d'un jalon ne
    change pas (D-0213)."""
    return sorted(places, key=lambda e: (bool(raison_de_reserve(e)), tri_de(e) or 0, e.id))[:TRIES_PAR_LOT]


def comment_ranger(g: Graphe) -> str:
    """Les deux façons de ranger un besoin : dans un jalon ouvert, ou en
    réserve, avec sa raison et le `trié` à écrire."""
    jalons = jalons_ouverts(g)
    return trad("l'ajouter à l'`après` d'un jalon ouvert{jalons}, ou écrire sur sa ligne de métadonnées {champs}",
                jalons=f" ({', '.join(jalons[:3])})" if jalons else "", champs=champs_de_reserve(g.mem))


def champs_de_reserve(mem: "Memoire") -> str:
    """Ce qu'un tri écrit maintenant sur la ligne d'un besoin gardé en
    réserve : sa raison, et le `trié` du plus haut lot, s'il en est un."""
    tri = tri_a_ecrire(mem)
    return trad("`réserve : <raison> · trié : {tri}`", tri=tri) if tri else trad("`réserve : <raison>`")


# --------------------------------------------------------------------------
# La revue de cap (B-0466) : l'entrée du journal qui la consigne porte le
# champ `revue-de-cap`, le dernier lot clos au moment de la revue, son
# seuil, puis les lots d'un numéro plus petit encore ouverts (B-0551). Les
# lots clos au-delà du seuil comptent, et ceux-là une fois clos ; à
# `[direction_review] every_batches`, la suivante est due.
# --------------------------------------------------------------------------


def derniere_revue_de_cap(mem: "Memoire") -> tuple[Entree, list[int]] | None:
    """L'entrée du journal qui nomme le plus haut lot dans son champ
    `revue-de-cap`, la plus récente à égalité, et les numéros de ce champ, le
    plus haut d'abord ; `None` sans revue."""
    revues = []
    for e in mem.entrees("J"):
        nums = {_numero_de_lot(c) for t, c in e.refs("revue-de-cap") if t == "id"} - {None}
        if nums:
            revues.append((e, sorted(nums, reverse=True)))
    return max(revues, key=lambda r: (r[1][0], rang_au_journal(r[0].id)), default=None)


def lot_de_la_revue_de_cap(mem: "Memoire") -> int:
    """Le seuil de la dernière revue de cap : le plus haut lot de son champ ;
    0 sans revue."""
    revue = derniere_revue_de_cap(mem)
    return revue[1][0] if revue else 0


def lots_clos_depuis_la_revue_de_cap(mem: "Memoire") -> list[Entree]:
    """Les lots clos (`fait`) depuis la dernière revue de cap : ceux d'un
    numéro au-delà de son seuil, et ceux que son champ nomme en dessous,
    encore ouverts quand elle s'est tenue ; sans revue, tous les lots clos."""
    revue = derniere_revue_de_cap(mem)
    seuil, *ouverts = revue[1] if revue else [0]
    return [e for n, e in sorted(_lots(mem).items()) if (n > seuil or n in ouverts) and e.statut == "fait"]


def valeur_de_revue_de_cap(mem: "Memoire") -> str | None:
    """Ce qu'écrit le champ `revue-de-cap` d'une revue tenue maintenant :
    le dernier lot clos, puis les lots d'un numéro plus petit encore ouverts ;
    `None` sans lot clos, d'où tous compteront."""
    lots = _lots(mem)
    clos = [n for n, e in lots.items() if e.statut in BACKLOG_CLOS]
    if not clos:
        return None
    seuil = max(clos)
    ouverts = sorted((n for n, e in lots.items() if n < seuil and e.statut not in BACKLOG_CLOS), reverse=True)
    return ", ".join(f"L-{n:04d}" for n in [seuil, *ouverts])


# Où en est ce qu'un lot attend, tel que l'état le dit ; une tâche close ou
# une demande répondue ne se détaille pas.
AVANCEMENT = {"en-cours": a_traduire("en cours"), "bloque": a_traduire("bloqué"), "pret": a_traduire("prête"),
              "attend": a_traduire("attend"), "sans-reponse": a_traduire("sans réponse"),
              "inconnu": a_traduire("inconnu")}
CLOS_DANS_UN_LOT = ("fait", "abandonne", "repondue")


def _ids(entrees: list[Entree], plafond: int | None) -> str:
    ids = ", ".join(e.id for e in entrees[:plafond])
    if plafond is not None and len(entrees) > plafond:
        ids = trad("{ids} … et {n} autre(s)", ids=ids, n=len(entrees) - plafond)
    return ids


def lignes_ordre(mem: "Memoire", plafond: int | None = 8, titre: int | None = None,
                 basses: int | None = None) -> list[str]:
    """L'ordre du backlog en lignes, pour l'état et le rappel de fin de tour :
    `plafond` tâches prêtes au plus, `basses` tâches de priorité basse et
    besoins par liste, chaque titre en `titre` octets au plus (sans limite :
    `None`)."""
    o = ordre(mem)
    if o is None:
        return []

    def t(e) -> str:
        return outils.raccourcir(e.titre, titre) if titre else e.titre

    res = []
    if o.jalon:
        res.append(trad("prochain jalon : {id} — {titre} ; besoins ouverts : {restants}", id=o.jalon.id,
                        titre=t(o.jalon), restants=", ".join(o.restants) if o.restants else trad("aucun, il se clôt")))
    if o.lot:
        reste = [(i, a) for i, a in o.avancement if a not in CLOS_DANS_UN_LOT]
        res.append(trad("prochain lot : {id} — {titre} ; {clos} close(s) sur {total} ; reste : {restants}",
                        id=o.lot.id, titre=t(o.lot), clos=len(o.avancement) - len(reste), total=len(o.avancement),
                        restants=", ".join(f"{i} ({trad(AVANCEMENT.get(a, a))})" for i, a in reste)
                        if reste else trad("rien, il se clôt")))
    res += [trad("jalons rangés par leur numéro : {a} avant {b}, sans `après` ni rang entre eux — en demander "
                 "l'ordre à l'humain, qui pose un rang", a=a, b=b) for a, b in o.jalons_par_numero]
    if o.jalon and o.jalon_sans_rien:
        # Avant une tâche prête hors du jalon, que l'agent prendrait sans
        # que l'humain sache le jalon arrêté (B-0425).
        res.append(trad("{id} : rien de prêt, rien d'attendu — découper ses besoins, ou demander ce qui manque",
                        id=o.jalon.id))
    besoins = {b.id: b for b in mem.entrees("B")}

    def prete(e: Entree) -> str:
        """La ligne d'une tâche prête, avec son besoin ouvert (B-0423) et sa
        priorité haute."""
        b = besoin_de(e)
        b = b if b in besoins and besoins[b].statut not in BACKLOG_CLOS else None
        haute = priorite_effective(e, besoins) == "haute"
        if b and haute:
            return trad("tâche prête : {id} — {titre} (besoin {besoin}, priorité haute)", id=e.id, titre=t(e),
                        besoin=b)
        if b:
            return trad("tâche prête : {id} — {titre} (besoin {besoin})", id=e.id, titre=t(e), besoin=b)
        if haute:
            return trad("tâche prête : {id} — {titre} (priorité haute)", id=e.id, titre=t(e))
        return trad("tâche prête : {id} — {titre}", id=e.id, titre=t(e))

    res += [prete(e) for e in o.prets[:plafond]]
    if plafond is not None and len(o.prets) > plafond:
        res.append(trad("… et {n} autre(s) tâche(s) prête(s)", n=len(o.prets) - plafond))
    if o.basses:
        res.append(trad("prêtes aussi, de priorité basse : {ids}", ids=_ids(o.basses, basses)))
    if o.a_fermer:
        res.append(trad("besoins à fermer, leurs tâches closes : {ids}", ids=_ids(o.a_fermer, basses)))
    if o.a_decouper:
        res.append(trad("besoins à découper en tâches : {ids}", ids=_ids(o.a_decouper, basses)))
    if o.attendent_une_entree:
        res.append(trad("{n} entrée(s) attendent une entrée ouverte du backlog", n=o.attendent_une_entree))
    if o.attendent_une_demande:
        res.append(trad("{n} entrée(s) attendent une demande sans réponse", n=o.attendent_une_demande))
    return res


def lots_trop_longs(mem: "Memoire", seuil: int | float) -> list[str]:
    """Pour l'état et le rappel de fin de tour, un avertissement, sur une
    ligne, qui nomme chaque lot ouvert attendant encore plus de `seuil`
    tâches ouvertes, en cours ou bloquées : il ne se mène pas en une
    session (B-0233). Seul le nombre se juge : l'état ne sait pas quels
    fichiers touchera une tâche pas encore faite. Rien n'en échoue."""
    g = Graphe(mem)
    longs = []
    for i in g.ouverts:
        if not est_lot(g.entrees[i]):
            continue
        n = sum(1 for d in dict.fromkeys(dependances(g.entrees[i]))
                if d in g.entrees and est_tache(g.entrees[d]) and g.ouvert(d))
        if n > seuil:
            longs.append(trad("{id} ({n} tâches)", id=i, n=n))
    if not longs:
        return []
    return [trad("!! {n} lot(s) attendent encore plus de tâches qu'une session n'en mène (seuil : {seuil}, "
                 "`[batches] max_tasks` des garde-fous) : {lots} ; les couper en lots, ou en faire un jalon et former "
                 "leurs lots dessous", n=len(longs), seuil=seuil, lots=", ".join(longs))]


def empreinte_index(mem: "Memoire", index: str, sauf: set[str] = frozenset()) -> str:
    return outils.sha256("\n".join(lignes_index(mem, index, sauf)))[:8]


def citations(texte: str) -> list[tuple[str, str, int]]:
    """(identifiant, empreinte, ligne) des citations `ID@empreinte`, hors code clôturé."""
    res = []
    for i, ligne, code in lignes_hors_code(texte):
        if not code:
            res += [(m["id"], m["empreinte"], i) for m in CITATION_RE.finditer(ligne)]
    return res


def citations_index(texte: str) -> list[tuple[str, str, int]]:
    res = []
    for i, ligne, code in lignes_hors_code(texte):
        if not code:
            res += [(m["index"], m["empreinte"], i) for m in INDEX_RE.finditer(ligne)]
    return res


def mentions_nues(texte: str, types: tuple[str, ...]) -> list[tuple[str, int]]:
    """Les identifiants de ces types mentionnés hors des blocs de code
    clôturés sans leur empreinte (`C-0003`, pas `C-0003@1a2b3c4d`), avec
    leur ligne."""
    res = []
    for i, ligne, code in lignes_hors_code(texte):
        if code:
            continue
        cites = {m.start() for m in CITATION_RE.finditer(ligne)}
        for m in ID_RE.finditer(ligne):
            if m["type"] in types and id_valide(m["type"], m["num"]) and m.start() not in cites:
                res.append((m.group(0), i))
    return res
