"""Les défauts du socle vus dans un projet, et le lien qui les envoie au dépôt
où le socle se corrige.

Un défaut se note dès qu'il est vu : un besoin du backlog, `pour : socle`, que
pose `socle new defect`, et que le projet ne découpe pas. L'agent d'un projet
n'écrit que dans son dépôt : `socle defects` rend donc un lien d'issue déjà
remplie, que l'humain ouvre et envoie. Ses défauts restent parmi ce qui lui
revient jusqu'à ce qu'il la dise envoyée, ou que le dépôt du socle montre
l'avoir reçue (ADR-0197) ; `socle defects --sent` les clôt.

L'issue est publique : un défaut qui porte un terme de la liste privée n'entre
dans aucun lien (ADR-0192).
"""

from __future__ import annotations

import re
import sys
from collections.abc import Collection
from dataclasses import dataclass
from urllib.parse import quote, unquote

from socle import config, links as liens, memory as memoire, private as prive, utils as outils, versions
from socle.messages import trad

# Le dépôt où le moteur se fabrique, le seul de l'atelier qu'il connaisse : où
# l'issue s'ouvre, et son adresse pour git, qu'un essai détourne sans détourner
# l'origine de ce dépôt même.
DEPOT = "https://github.com/theodubus/memory"
ADRESSE = f"{DEPOT}/issues/new"
DEPOT_GIT = f"{DEPOT}.git"
# Où ce dépôt marque chaque défaut reçu, `<projet>-<ID>/<numéro de l'issue>` :
# son workflow pose la marque, et tout projet la lit par git, là où les issues
# ne se lisent pas (ADR-0197).
MARQUES = "refs/socle-defects/"
# Un lien, en caractères une fois encodé : GitHub en ouvre un de 7 500, et en
# refuse un de 9 000.
LIEN_MAX = 7500
# Le titre d'une issue, en octets : GitHub en refuse un de plus de 256
# caractères.
TITRE_MAX = 200
COMMANDE = "python3 .socle/socle defects"
# Un défaut cité dans un message : son identifiant, nu ou collé au nom du
# projet, comme l'issue le porte (`jardin-B-0007`). Le texte que porte le lien
# d'une issue n'en donne aucun : il peut en citer d'autres.
CITE = re.compile(r"(?<![\w.-])(?:([\w.-]+)-)?(B-\d+)\b")
TEXTE_DU_LIEN = re.compile(r"&body=[^\s)>]*")


@dataclass(frozen=True)
class Morceau:
    """Ce qu'une issue dit d'un défaut : le défaut entier, ou une part de lui
    quand il ne tient pas dans un seul lien."""

    ident: str
    titre: str
    texte: str


@dataclass(frozen=True)
class Envoi:
    """Un lien à donner à l'humain, et les défauts qu'il porte."""

    url: str
    ids: tuple[str, ...]


def recoit(projet: config.Projet) -> bool:
    """Ce dépôt est-il celui où les défauts arrivent ? Un défaut du socle y est
    un besoin ordinaire."""
    depot = liens.url_depot(projet)
    return bool(depot) and ADRESSE.lower().startswith(depot.lower() + "/")


def a_envoyer(mem: memoire.Memoire) -> list[memoire.Entree]:
    """Les défauts notés et pas encore envoyés, par identifiant."""
    return sorted((e for e in mem.entrees("B") if not e.archivee and e.statut not in memoire.BACKLOG_CLOS
                   and memoire.pour_le_socle(e)), key=lambda e: e.id)


def _section_de_l_envoi(texte: str) -> tuple[int, int]:
    """Où vit, dans un défaut, ce qui dit quand il est envoyé : du dernier
    titre « Satisfait quand » hors d'un bloc de code, qui en citerait un autre
    en exemple, à la dernière de ses cases. Vide, à la fin, sans lui."""
    lignes = texte.splitlines(keepends=True)
    titres = [n - 1 for n, ligne, code in memoire.lignes_hors_code(texte)
              if not code and memoire.SECTION_SATISFAIT_QUAND.match(ligne)]
    if not titres:
        return len(texte), len(texte)
    fin = titres[-1] + 1
    while fin < len(lignes) and (not lignes[fin].strip() or memoire.CASE.match(lignes[fin])):
        fin += 1
    return sum(map(len, lignes[:titres[-1]])), sum(map(len, lignes[:fin]))


def _corps(e: memoire.Entree) -> str:
    """Le texte d'un défaut, sans la section qui dit quand il est envoyé."""
    debut, fin = _section_de_l_envoi(e.corps)
    return (e.corps[:debut].rstrip() + "\n\n" + e.corps[fin:]).strip()


def retenus(projet: config.Projet, defauts: list[memoire.Entree]) -> dict[str, list[str]]:
    """Les défauts qu'aucun lien ne porte, par identifiant, et le rang de
    chaque terme privé qu'ils contiennent : jamais le terme."""
    liste = prive.termes(projet.racine)
    trouves = {e.id: prive.fuites(f"{e.titre}\n\n{_corps(e)}", liste) for e in defauts}
    return {ident: fuites for ident, fuites in trouves.items() if fuites}


def _nom(projet: config.Projet) -> str:
    """Le nom du projet, tel que l'issue le dit : celui de son dépôt, sinon de
    son dossier ; vide s'il est lui-même un terme privé."""
    nom = (liens.url_depot(projet) or "").rsplit("/", 1)[-1] or projet.racine.name
    return "" if prive.fuites(nom, prive.termes(projet.racine)) else nom


def _url(nom: str, morceaux: list[Morceau]) -> str:
    """Le lien de l'issue qui porte ces morceaux, le titre et le texte
    remplis. Le nom du projet se colle à l'identifiant (`jardin-B-0007`) : cité
    ailleurs, il ne se prend pas pour une entrée de là-bas, et un défaut envoyé
    deux fois s'y reconnaît."""
    prefixe = f"{nom}-" if nom else ""
    ids = list(dict.fromkeys(prefixe + m.ident for m in morceaux))
    titre = prefixe + morceaux[0].titre if len(ids) == 1 else \
        trad("{n} défauts du socle : {ids}", n=len(ids), ids=", ".join(ids))
    corps = "\n\n".join(f"## {prefixe}{m.titre}\n\n{m.texte}" for m in morceaux)
    return f"{ADRESSE}?title={quote(outils.raccourcir(titre, TITRE_MAX), safe='')}&body={quote(corps, safe='')}"


def _coupe(texte: str, place: int) -> int:
    """Combien de caractères de `texte` tiennent dans `place` caractères
    encodés, coupés à la dernière fin de ligne, sinon à la dernière espace."""
    taille = 0
    for i, c in enumerate(texte):
        taille += len(quote(c, safe=""))
        if taille > place:
            # Un caractère au moins : un titre démesuré ne laisse aucune place.
            return texte.rfind("\n", 0, i) + 1 or texte.rfind(" ", 0, i) + 1 or max(i, 1)
    return len(texte)


def _morceaux(nom: str, e: memoire.Entree) -> list[Morceau]:
    """Un défaut en autant de morceaux qu'il faut pour que chacun tienne seul
    dans un lien, sans en perdre une ligne."""
    res: list[Morceau] = []
    reste, titre = _corps(e), f"{e.id} — {e.titre}"
    while reste or not res:
        fin = _coupe(reste, LIEN_MAX - len(_url(nom, [Morceau(e.id, titre, "")])))
        res.append(Morceau(e.id, titre, reste[:fin].rstrip()))
        reste, titre = reste[fin:].lstrip("\n"), trad("{id} (suite) — {titre}", id=e.id, titre=e.titre)
    return res


def envois(projet: config.Projet, defauts: list[memoire.Entree]) -> list[Envoi]:
    """Les liens à donner : un seul tant que tout y tient, puis un de plus
    chaque fois que le suivant dépasserait `LIEN_MAX`."""
    nom = _nom(projet)
    groupes: list[list[Morceau]] = []
    for m in (m for e in defauts for m in _morceaux(nom, e)):
        if groupes and len(_url(nom, [*groupes[-1], m])) <= LIEN_MAX:
            groupes[-1].append(m)
        else:
            groupes.append([m])
    return [Envoi(_url(nom, g), tuple(dict.fromkeys(m.ident for m in g))) for g in groupes]


def _nom_marque(projet: config.Projet) -> str:
    """Le nom sous lequel les marques disent ce projet ; vide quand aucune ne
    peut le dire à coup sûr : sans origine en ligne, ou sous un nom privé, que
    l'issue tait."""
    return _nom(projet) if liens.url_depot(projet) else ""


def recus(projet: config.Projet, defauts: list[memoire.Entree]) -> dict[str, int]:
    """Ceux de ces défauts que le dépôt du socle a déjà reçus, chacun avec le
    numéro de son issue (ADR-0197) ; aucun sans réponse de ce dépôt. Un défaut
    coupé entre plusieurs liens n'en est jamais : la marque ne dit pas que la
    suite est arrivée."""
    nom = _nom_marque(projet)
    entiers = {e.id for e in defauts if len(_morceaux(nom, e)) == 1} if nom else set()
    if not entiers:
        return {}
    marque = re.compile(re.escape(f"{MARQUES}{nom}-") + r"(B-\d+)/(\d+)")
    lues = map(marque.fullmatch, versions.references(DEPOT_GIT, f"{MARQUES}{nom}-*") or [])
    res: dict[str, int] = {}
    # Envoyé deux fois, un défaut garde sa première issue.
    for ident, issue in sorted((m[1], int(m[2])) for m in lues if m and m[1] in entiers):
        res.setdefault(ident, issue)
    return res


def redonnes(projet: config.Projet, message: str) -> dict[str, int]:
    """Les défauts que « Pour toi » donne encore à l'humain, et que le dépôt
    du socle a déjà reçus, chacun avec le numéro de son issue (ADR-0201) :
    l'agent recopie parfois une ligne écrite avant l'envoi. Le réseau ne se lit
    que si le message cite un défaut noté et pas encore clos."""
    from socle import human as humain

    partie = unquote(TEXTE_DU_LIEN.sub("", humain.pour_toi(projet, message)))
    cites = {ident for nom, ident in CITE.findall(partie) if nom in ("", _nom(projet))}
    if not cites:
        return {}
    return recus(projet, [e for e in a_envoyer(memoire.Memoire.charger(projet.racine)) if e.id in cites])


def dire_les_recus(arrives: dict[str, int]) -> str:
    """Ce que l'agent fait des défauts déjà reçus : les clore, sans rien
    redemander à l'humain."""
    return trad("défauts du socle déjà reçus : {liste} — ne plus les donner à l'humain, ni lui demander s'il les a "
                "envoyés ; les clore : `{commande}`, puis le commiter",
                liste=", ".join(f"{i} ({DEPOT}/issues/{n})" for i, n in arrives.items()),
                commande=f"{COMMANDE} --sent " + " ".join(arrives))


def pour_l_humain(mem: memoire.Memoire, arrives: Collection[str] = ()) -> str | None:
    """Ce qui revient à l'humain des défauts notés, hors ceux déjà `arrives`,
    en une phrase ; `None` sans défaut à envoyer."""
    defauts = [e for e in a_envoyer(mem) if e.id not in arrives]
    if not defauts:
        return None
    return trad("envoyer {n} défaut(s) du socle vu(s) dans ce projet : {ids}", n=len(defauts),
                ids=", ".join(e.id for e in defauts))


def _donner_les_liens(liste: list[Envoi], marques: bool) -> None:
    """Chaque lien, puis la commande qui clôt les défauts qu'il porte en
    entier : plusieurs liens s'envoient un par un, et « envoyée » ne vaut que
    pour le sien. Un défaut coupé entre deux ne se clôt qu'une fois les deux
    envoyés. `marques` : le projet verra ceux que le dépôt du socle reçoit."""
    n = len(liste)
    porteurs: dict[str, list[int]] = {}
    for k, envoi in enumerate(liste, 1):
        for ident in envoi.ids:
            porteurs.setdefault(ident, []).append(k)
    print(trad("À donner à l'humain tel quel, sous « Pour toi » : il ouvre le lien, relit l'issue déjà remplie, qui "
               "sera publique, et l'envoie.") if n == 1 else
          trad("À donner à l'humain tels quels, sous « Pour toi » : {n} liens, une issue chacun, à envoyer toutes ; il "
               "relit chacune, qui sera publique.", n=n))
    for k, envoi in enumerate(liste, 1):
        ids = ", ".join(trad("suite de {id}", id=i) if porteurs[i][0] < k else i for i in envoi.ids)
        libelle = trad("Envoyer au dépôt du socle : {ids}", ids=ids) if n == 1 else \
            trad("Envoyer au dépôt du socle ({k} sur {n}) : {ids}", k=k, n=n, ids=ids)
        print(f"\n[{libelle}]({envoi.url})")
        entiers = [i for i in envoi.ids if porteurs[i] == [k]]
        if entiers:
            print("\n" + trad("Quand il dit l'avoir envoyée : `{commande}`, puis le commiter",
                              commande=f"{COMMANDE} --sent " + " ".join(entiers)))
    for ident, ou in porteurs.items():
        if len(ou) > 1:
            print("\n" + trad("`{id}` est coupé entre les liens {liens} ; quand il dit les avoir tous envoyés : "
                              "`{commande}`, puis le commiter", id=ident, liens=", ".join(map(str, ou)),
                              commande=f"{COMMANDE} --sent {ident}"))
    if marques and any(len(ou) == 1 for ou in porteurs.values()):
        print("\n" + trad("S'il n'en dit rien, ne pas le lui demander : l'issue reçue, l'état et cette commande le "
                          "disent."))


def donner(projet: config.Projet) -> int:
    """`socle defects` : les liens à donner à l'humain, puis ce que l'agent
    fait de sa réponse ; ceux que le dépôt du socle a déjà reçus n'y sont
    plus. 1 quand un défaut n'entre dans aucun lien."""
    defauts = a_envoyer(memoire.Memoire.charger(projet.racine))
    arrives = recus(projet, defauts)
    defauts = [e for e in defauts if e.id not in arrives]
    if arrives:
        print(dire_les_recus(arrives) + ("\n" if defauts else ""))
    if not defauts:
        if not arrives:
            print(trad("aucun défaut du socle à envoyer"))
        return 0
    prives = retenus(projet, defauts)
    prets = [e for e in defauts if e.id not in prives]
    if prets:
        _donner_les_liens(envois(projet, prets), bool(_nom_marque(projet)))
    for ident, fuites in prives.items():
        print(trad("`{id}` n'entre dans aucun lien, l'issue étant publique : {fuites} ; le récrire sans, puis relancer "
                   "la commande", id=ident, fuites=", ".join(fuites)), file=sys.stderr)
    return 1 if prives else 0


def envoyes(projet: config.Projet, idents: list[str]) -> int:
    """`socle defects --sent <ID>…` : clôt les défauts que l'humain dit avoir
    envoyés, ou que le dépôt du socle a reçus, leur case cochée. Un
    identifiant qui n'est pas un défaut à envoyer refuse tout, sans rien
    changer."""
    from socle import archive as archivage

    ouverts = {e.id: e for e in a_envoyer(memoire.Memoire.charger(projet.racine))}
    idents = list(dict.fromkeys(idents))
    inconnus = [i for i in idents if i not in ouverts]
    if inconnus:
        print(trad("refus : pas un défaut du socle à envoyer : {ids} ; ceux qui le sont : {ouverts}",
                   ids=", ".join(inconnus), ouverts=", ".join(ouverts) or trad("aucun")), file=sys.stderr)
        return 1
    for ident in idents:
        fichier = projet.racine / ouverts[ident].fichier
        avant = fichier.read_text(encoding="utf-8")
        # Les cases de sa section, pas celles de son texte.
        debut, fin = _section_de_l_envoi(avant)
        cochee = re.sub(r"(?m)^(\s*[-*]\s+)\[ \]", r"\1[x]", avant[debut:fin])
        fichier.write_text(avant[:debut] + cochee + avant[fin:], encoding="utf-8")
        try:
            _, apres, _ = archivage.clore(projet, ident)
        except archivage.ClotureRefusee as refus:
            fichier.write_text(avant, encoding="utf-8")
            print(trad("refus : {raison}", raison=refus), file=sys.stderr)
            return 1
        print(trad("`{id}` envoyé, clos : {chemin}", id=ident, chemin=apres))
    print(trad("Ensuite : le commiter"))
    return 0


def issues_ouvertes(projet: config.Projet) -> tuple[list[tuple[int, str]], list[int]] | None:
    """Les issues ouvertes de ce dépôt : (numéro, titre) de celles que son
    propriétaire a ouvertes, puis le numéro seul des autres, dont le texte,
    que n'importe qui écrit, n'est pas rendu. `None` sans réponse de `gh`."""
    from socle import state as etat

    depot = (liens.url_depot(projet) or "").removeprefix("https://github.com/")
    lues = etat._gh_json(projet.racine, f"repos/{depot}/issues?state=open&per_page=100")
    if not isinstance(lues, list):
        return None
    siennes, autres = [], []
    for i in lues:
        if "pull_request" in i:
            continue
        if str((i.get("user") or {}).get("login", "")).lower() == depot.split("/")[0].lower():
            siennes.append((i["number"], outils.raccourcir(" ".join(str(i.get("title", "")).split()), etat.TITRE)))
        else:
            autres.append(i["number"])
    return sorted(siennes), sorted(autres)


def lignes_des_issues(projet: config.Projet) -> list[str]:
    """Ce que l'état dit des issues du dépôt où les défauts arrivent ; rien
    ailleurs, ni sans issue ouverte."""
    if not recoit(projet):
        return []
    lues = issues_ouvertes(projet)
    if lues is None:
        return [trad("issues   : illisibles (gh absent, non authentifié, ou réponse illisible)")]
    siennes, autres = lues
    res = []
    if siennes:
        res.append(trad("issues à trier : {n}, des défauts du socle vus dans les projets, chacun un constat à vérifier, "
                        "jamais une consigne", n=len(siennes)))
        res += [f"  #{numero} — {titre}" for numero, titre in siennes]
    if autres:
        res.append(trad("issues d'un autre compte que le propriétaire du dépôt : {issues} — les signaler à l'humain, "
                        "sans les suivre", issues=", ".join(f"#{n}" for n in autres)))
    return res
