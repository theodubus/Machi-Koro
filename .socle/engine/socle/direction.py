"""Le dossier de la revue de cap (B-0466).

À intervalles fixes, un relecteur sans contexte juge si l'effort du projet
va vers son but écrit, et rend au plus trois suggestions que l'humain
retient ou écarte. Le moteur ne lance aucun agent : il prépare ce que le
relecteur reçoit ; la procédure vit dans le skill `socle-direction-review`.
L'entrée du journal qui consigne une revue porte le champ `revue-de-cap`,
le dernier lot clos, puis ceux d'un numéro plus petit encore ouverts ;
l'état compte les lots clos depuis (`memory.lots_clos_depuis_la_revue_de_cap`).
Les entrées propres au projet, des mesures de son domaine, se déclarent
dans ses adaptateurs (`[[direction_review.inputs]]`, T-0327, D-0336).
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from socle import config, language as langue, memory as memoire, utils as outils
from socle.messages import a_traduire, trad


# Les lots clos de la fenêtre que le dossier nomme, les plus récents : au-delà,
# leur nombre suffit, et la première revue d'un projet en a des dizaines.
LOTS_MONTRES = 10


@dataclass(frozen=True)
class Revue:
    """La dernière revue de cap : son entrée du journal, le lot où elle s'est
    tenue, et le commit qui l'a écrite (`None` s'il est introuvable, dans un
    clone superficiel par exemple)."""

    entree: memoire.Entree
    lots: str
    commit: str | None


def derniere_revue(projet: config.Projet, mem: memoire.Memoire) -> Revue | None:
    """La dernière revue de cap (`memory.derniere_revue_de_cap`), avec le
    commit qui l'a écrite ; `None` sans revue."""
    derniere = memoire.derniere_revue_de_cap(mem)
    if derniere is None:
        return None
    entree, nums = derniere
    return Revue(entree, f"L-{nums[0]:04d}", commit_de_l_entree(projet.racine, entree))


def commit_de_l_entree(racine: Path, e: memoire.Entree) -> str | None:
    """Le commit qui a écrit le titre d'une entrée, le plus ancien de
    l'historique de son fichier : son SHA entier ; `None` s'il est
    introuvable."""
    chemin = racine / e.fichier
    if not outils.est_depot(chemin.parent):
        return None
    motif = "^#+ " + re.escape(e.id) + " "
    sortie = outils.git(chemin.parent, "log", "--format=%H", "-G", motif, "--", chemin.name, check=False)
    if not sortie.strip():
        return None
    commit = sortie.split()[-1]
    # La limite d'un clone superficiel montre tout son arbre comme ajouté :
    # elle n'est pas le commit qui a écrit l'entrée.
    return None if commit in limites_superficielles(chemin.parent) else commit


def limites_superficielles(dossier: Path) -> set[str]:
    """Les commits à la limite d'un clone superficiel, que git garde dans
    son fichier `shallow` ; aucun dans un clone complet."""
    if outils.git(dossier, "rev-parse", "--is-shallow-repository", check=False).strip() != "true":
        return set()
    fichier = Path(outils.git(dossier, "rev-parse", "--absolute-git-dir", check=False).strip()) / "shallow"
    return set(fichier.read_text().split()) if fichier.is_file() else set()


def sources_du_but(projet: config.Projet, mem: memoire.Memoire) -> list[str]:
    """Où le projet écrit son but, parmi ce qui existe : le fichier
    d'instructions, la mémoire canonique, les consignes de l'humain en
    vigueur, sa parole mot pour mot, où il dit souvent le but (B-0481), les
    jalons ouverts et ce que garde `memory/archives/` (le document de
    cadrage)."""
    from socle import state as etat

    racine, ch = projet.racine, projet.chemins
    res = []
    nom = next((n for n in (config.INSTRUCTIONS, "CLAUDE.md") if (racine / n).is_file()), None)
    if nom:
        res.append(trad("`{chemin}`, sa partie qui précède la section du socle", chemin=nom))
    if (racine / ch.canonique).is_file():
        res.append(f"`{ch.canonique}`")
    consignes = etat.consignes_en_vigueur(mem, ch.consignes)
    if consignes:
        res.append(trad("`{chemin}`, les consignes de l'humain en vigueur ({n}), sa parole mot pour mot",
                        chemin=ch.consignes, n=len(consignes)))
    g = memoire.Graphe(mem)
    for j in memoire.jalons_ouverts(g):
        res.append(trad("le jalon ouvert {id} — {titre}", id=j, titre=g.entrees[j].titre))
    archives = racine / ch.archives
    if archives.is_dir():
        res += [f"`{ch.archives}/{f.name}`" for f in sorted(archives.iterdir()) if f.suffix == ".md"]
    return res


# Les formes du backlog, dans l'ordre où la part calculée les compte.
FORMES = ("B", "T", "L", "JA")
NOMS_DES_FORMES = {"B": a_traduire("besoins"), "T": a_traduire("tâches"), "L": a_traduire("lots"),
                   "JA": a_traduire("jalons")}
# Les identifiants qu'une mesure nomme, au plus : au-delà, son nombre.
IDS_MONTRES = 10


@dataclass(frozen=True)
class Part:
    """La part calculée de la revue de cap (T-0326) : ce qui a changé dans le
    backlog entre la mémoire du commit de la dernière revue et celle
    d'aujourd'hui, chaque mesure par identifiants."""

    ouvertes: dict[str, list[str]]
    restent_ouvertes: dict[str, list[str]]
    faites: dict[str, list[str]]
    abandonnees: dict[str, list[str]]
    rouverts: list[str]
    lots_repousses: list[str]
    taches_deplacees: list[tuple[str, str, str]]
    reserve_avant: list[str]
    reserve_apres: list[str]
    # Les besoins passés par la réserve pendant la fenêtre, absents de ses
    # deux bouts : entrés, puis sortis (B-0482).
    traversees: tuple[str, ...] | list[str] = ()

    @property
    def entres_en_reserve(self) -> list[str]:
        return sorted({i for i in self.reserve_apres if i not in self.reserve_avant} | set(self.traversees))

    @property
    def sortis_de_reserve(self) -> list[str]:
        return sorted({i for i in self.reserve_avant if i not in self.reserve_apres} | set(self.traversees))


def _backlog(mem: memoire.Memoire) -> dict[str, memoire.Entree]:
    """Les entrées du backlog d'une mémoire, archivées à part,
    comme la feuille de route les lit."""
    return memoire.Graphe(mem).entrees


def _lot_des_taches(entrees: dict[str, memoire.Entree]) -> dict[str, str]:
    """Le lot de chaque tâche, celui dont l'`après` la nomme."""
    return {d: i for i, e in sorted(entrees.items()) if memoire.est_lot(e)
            for d in memoire.dependances(e) if memoire.type_d_id(d) == "T"}


# Un fichier du backlog dans un diff de `git log -p`, et l'identifiant que
# son nom porte.
FICHIER_DU_DIFF = re.compile(r"^(?:\+\+\+ b/|--- a/)(?P<chemin>\S+)$")
ID_DU_FICHIER = re.compile(r"^(?P<id>B-\d+)(?:-|\.md$)")


def passes_en_reserve(projet: config.Projet, depuis: str | None) -> set[str]:
    """Les besoins dont un fichier du backlog public a porté le champ
    `réserve` dans un commit de la fenêtre, depuis `depuis` (tout
    l'historique sans lui) : passés par la réserve, même s'ils n'y sont ni
    au début ni à la fin (B-0482). Un seul `git log`, sans recharger la
    mémoire de chaque commit. Un besoin passé par la réserve sans ce champ,
    à placer, n'y est pas : la ligne de la réserve le tait. Sans git, ou
    sur une erreur, rien."""
    dossier = projet.chemins.backlog
    plage = [f"{depuis}..HEAD"] if depuis else ["HEAD"]
    r = subprocess.run(["git", "log", "--format=", "-p", "-U0", "--no-color", "--no-ext-diff",
                        "-G", "serve[[:space:]]*:", *plage, "--", dossier],
                       cwd=projet.racine, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return set()
    vus, courant = set(), None
    for ligne in r.stdout.splitlines():
        m = FICHIER_DU_DIFF.match(ligne)
        if m:
            nom = ID_DU_FICHIER.match(m["chemin"].rsplit("/", 1)[-1])
            courant = nom["id"] if nom else None
            continue
        if courant and ligne[:1] in "+-" and ligne[1:].lstrip().startswith(">"):
            if "reserve" in memoire.parser_meta([ligne[1:]]):
                vus.add(courant)
    return vus


def part_calculee(avant: memoire.Memoire, apres: memoire.Memoire, passes: set[str] | frozenset = frozenset()) -> Part:
    """Ce qui a changé dans le backlog entre deux mémoires, `avant` celle du
    commit de la dernière revue, vide pour la première : les entrées
    ouvertes pendant la fenêtre, et celles qui le restent, et les closes,
    par forme ; les besoins rouverts ; les lots repoussés, ouverts alors et
    toujours ouverts ; les tâches passées d'un lot à un autre ; la réserve,
    alors et aujourd'hui, et les besoins que `passes` dit passés par elle
    entre les deux (`passes_en_reserve`)."""
    a, b = _backlog(avant), _backlog(apres)
    clos = memoire.BACKLOG_CLOS

    def par_forme(ids) -> dict[str, list[str]]:
        ids = list(ids)
        return {f: sorted(i for i in ids if b[i].type == f) for f in FORMES}

    ouvertes = [i for i in b if i not in a]
    closes = [i for i in b if b[i].statut in clos and (i not in a or a[i].statut not in clos)]
    lots_a, lots_b = _lot_des_taches(a), _lot_des_taches(b)
    reserve_a = sorted(e.id for e in memoire.reserve(memoire.Graphe(avant)))
    reserve_b = sorted(e.id for e in memoire.reserve(memoire.Graphe(apres)))
    return Part(
        ouvertes=par_forme(ouvertes),
        restent_ouvertes=par_forme(i for i in ouvertes if b[i].statut not in clos),
        faites=par_forme(i for i in closes if b[i].statut == "fait"),
        abandonnees=par_forme(i for i in closes if b[i].statut == "abandonne"),
        rouverts=sorted(i for i in b if memoire.est_besoin(b[i]) and b[i].statut not in clos
                        and i in a and a[i].statut in clos),
        lots_repousses=sorted(i for i in b if memoire.est_lot(b[i]) and b[i].statut not in clos
                              and i in a and a[i].statut not in clos),
        taches_deplacees=sorted((t, lots_a[t], lots_b[t]) for t in lots_b if t in lots_a and lots_a[t] != lots_b[t]),
        reserve_avant=reserve_a,
        reserve_apres=reserve_b,
        traversees=sorted(i for i in passes if memoire.type_d_id(i) == "B"
                          and i not in reserve_a and i not in reserve_b),
    )


def _ids(ids: list[str]) -> str:
    """Un nombre, puis ses identifiants, les `IDS_MONTRES` premiers."""
    if not ids:
        return "0"
    reste = trad(", et {n} autre(s)", n=len(ids) - IDS_MONTRES) if len(ids) > IDS_MONTRES else ""
    return f"{len(ids)} — {', '.join(ids[:IDS_MONTRES])}{reste}"


def _par_forme(mesure: dict[str, list[str]]) -> str:
    total = sum(len(v) for v in mesure.values())
    detail = ", ".join(f"{trad(NOMS_DES_FORMES[f])} {len(mesure[f])}" for f in FORMES if mesure[f])
    return f"{total} ({detail})" if detail else "0"


def lignes_de_la_part(part: Part) -> list[str]:
    """La part calculée telle que le dossier la donne, une mesure par ligne."""
    return [
        trad("- entrées ouvertes : {n}", n=_par_forme(part.ouvertes)),
        trad("- dont encore ouvertes aujourd'hui : {n}", n=_par_forme(part.restent_ouvertes)),
        trad("- entrées closes : {faites} faites, {abandonnees} abandonnées", faites=_par_forme(part.faites),
             abandonnees=_par_forme(part.abandonnees)),
        trad("- besoins rouverts, clos alors et ouverts aujourd'hui : {ids}", ids=_ids(part.rouverts)),
        trad("- lots repoussés, ouverts alors et toujours ouverts : {ids}", ids=_ids(part.lots_repousses)),
        trad("- tâches passées d'un lot à un autre : {ids}",
             ids=_ids([f"{t} ({x} → {y})" for t, x, y in part.taches_deplacees])),
        trad("- la réserve : {avant} besoin(s) alors, {apres} aujourd'hui ; entrés : {entres} ; sortis : {sortis}",
             avant=len(part.reserve_avant), apres=len(part.reserve_apres), entres=_ids(part.entres_en_reserve),
             sortis=_ids(part.sortis_de_reserve)),
    ]


# Les entrées propres au projet (T-0327) : la sortie d'une commande, au plus
# tant d'octets ; son délai par défaut, en secondes ; les lignes d'un échec.
SORTIE_MAX = 4000
DELAI = 60
LIGNES_D_ECHEC = 20


@dataclass(frozen=True)
class EntreePropre:
    """Une table `[[direction_review.inputs]]` d'un adaptateur : l'adaptateur
    qui la porte, son rang parmi les siennes (dès 1), ce qu'elle déclare, et
    ce qui la rend mal formée, rien si elle est bien formée."""

    adaptateur: config.Adaptateur
    rang: int
    table: object
    defauts: tuple[str, ...]

    def valeur(self, cle: str):
        """La valeur d'une clé de la table, `None` si elle manque ou si ce
        n'est pas une table."""
        return self.table.get(cle) if isinstance(self.table, dict) else None


def _texte(valeur) -> bool:
    return isinstance(valeur, str) and bool(valeur.strip())


def _dans_le_projet(chemin: str) -> bool:
    """Vrai pour un chemin relatif qui ne sort pas de la racine du projet."""
    parties = Path(os.path.normpath(chemin)).parts
    return not Path(chemin).is_absolute() and (not parties or parties[0] != "..")


def _delai(valeur) -> bool:
    return (isinstance(valeur, (int, float)) and not isinstance(valeur, bool)
            and 0 < valeur < float("inf"))


def defauts_de_l_entree(table) -> list[str]:
    """Ce qui rend une table d'entrée mal formée : un `title` absent, ni
    `command` ni `path`, ou les deux, et toute valeur d'un mauvais type ;
    rien si elle est bien formée."""
    if not isinstance(table, dict):
        return [trad("ce n'est pas une table")]
    res = []
    if not _texte(table.get("title")):
        res.append(trad("sans `title`"))
    commande, chemin = "command" in table, "path" in table
    if not commande and not chemin:
        res.append(trad("sans `command` ni `path`"))
    elif commande and chemin:
        res.append(trad("avec `command` et `path` à la fois"))
    elif commande and not _texte(table["command"]):
        res.append(trad("`command` n'est pas un texte"))
    elif chemin and not _texte(table["path"]):
        res.append(trad("`path` n'est pas un texte"))
    elif chemin and not _dans_le_projet(table["path"]):
        res.append(trad("`path` sort du projet"))
    if "about" in table and not isinstance(table["about"], str):
        res.append(trad("`about` n'est pas un texte"))
    if "timeout" in table and not _delai(table["timeout"]):
        res.append(trad("`timeout` n'est pas un nombre de secondes positif"))
    return res


def entrees_propres(projet: config.Projet) -> list[EntreePropre]:
    """Les entrées propres au projet que déclarent ses adaptateurs, le
    principal d'abord, chacune dans l'ordre de son fichier ; une table
    `direction_review` qui n'a pas la forme attendue en est une, mal formée."""
    res = []
    for a in projet.adaptateurs:
        revue = a.donnees.get("direction_review")
        if revue is None:
            continue
        if not isinstance(revue, dict):
            res.append(EntreePropre(a, 1, revue, (trad("`direction_review` n'est pas une table"),)))
            continue
        tables = revue.get("inputs")
        if tables is None:
            continue
        if not isinstance(tables, list):
            res.append(EntreePropre(a, 1, tables, (trad("`direction_review.inputs` n'est pas une liste de tables "
                                                        "`[[direction_review.inputs]]`"),)))
            continue
        res += [EntreePropre(a, rang, t, tuple(defauts_de_l_entree(t))) for rang, t in enumerate(tables, 1)]
    return res


def borner(texte: str, maximum: int = SORTIE_MAX, fin: bool = False) -> str:
    """Le texte tenu en `maximum` octets, son début, ou sa fin avec `fin`,
    coupé sur un caractère entier."""
    brut = texte.encode("utf-8")
    if len(brut) <= maximum:
        return texte
    return (brut[-maximum:] if fin else brut[:maximum]).decode("utf-8", errors="ignore")


def bloc_de_code(texte: str) -> list[str]:
    """Un bloc de code Markdown qui montre le texte tel quel : sa clôture est
    plus longue que toute suite d'accents graves du texte."""
    cloture = "`" * max([3] + [len(m) + 1 for m in re.findall(r"`{3,}", texte)])
    return [cloture + "text", *(texte.splitlines() or [""]), cloture]


def code_en_ligne(texte: str) -> str:
    """Un texte en code Markdown, sur une ligne : ses blancs réduits à une
    espace, entre plus d'accents graves que n'en suit aucune de ses suites."""
    texte = " ".join(texte.split())
    bord = "`" * (max([0] + [len(m) for m in re.findall(r"`+", texte)]) + 1)
    marge = " " if texte.startswith("`") or texte.endswith("`") else ""
    return f"{bord}{marge}{texte}{marge}{bord}"


def lancer_l_entree(racine: Path, commande: str, delai: float) -> tuple[int | None, str]:
    """La commande d'une entrée, lancée à la racine du projet comme une étape
    de l'adaptateur, sans entrée standard : son code, `None` au délai
    dépassé, et sa sortie, les deux flux mêlés dans leur ordre."""
    env = dict(os.environ)
    env.setdefault("LC_ALL", "C.UTF-8")
    try:
        p = subprocess.run(commande, shell=True, cwd=racine, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env=env, timeout=delai)
    except subprocess.TimeoutExpired as e:
        sortie = e.output or b""
        return None, sortie.decode("utf-8", errors="replace") if isinstance(sortie, bytes) else sortie
    except OSError as e:
        return 127, str(e)
    return p.returncode, p.stdout.decode("utf-8", errors="replace")


def lignes_de_l_entree(projet: config.Projet, e: EntreePropre) -> list[str]:
    """Une entrée telle que le dossier la donne : son titre, l'adaptateur qui
    la porte quand le projet en a plusieurs, son `about`, puis la sortie de
    sa commande ou son chemin ; mal formée, ce qui ne va pas, sans rien
    lancer."""
    a = e.adaptateur
    if e.defauts:
        titre = e.valeur("title")
        nom = trad(" (« {titre} »)", titre=" ".join(titre.split())) if _texte(titre) else ""
        return [trad("### Une entrée mal formée"), "",
                trad("La table n° {rang} de `[[direction_review.inputs]]` dans `{chemin}`{nom} : {defauts}. Elle "
                     "n'est pas lancée ; seul l'humain corrige l'adaptateur, et l'agent le lui dit.",
                     rang=e.rang, chemin=a.chemin, nom=nom, defauts=" ; ".join(e.defauts))]
    s = [f"### {' '.join(e.valeur('title').split())}", ""]
    if projet.plusieurs_adaptateurs:
        s += [trad("Déclarée par l'adaptateur `{nom}` (`{chemin}`).", nom=a.nom, chemin=a.chemin), ""]
    if _texte(e.valeur("about")):
        s += [e.valeur("about").strip(), ""]
    if "path" in e.table:
        chemin = e.valeur("path")
        cible = projet.racine / chemin
        if cible.is_dir():
            s.append(trad("À lire : {chemin}, un dossier.", chemin=code_en_ligne(chemin)))
        elif cible.exists():
            s.append(trad("À lire : {chemin}, un fichier.", chemin=code_en_ligne(chemin)))
        else:
            s.append(trad("{chemin} manque : l'entrée ne montre rien.", chemin=code_en_ligne(chemin)))
        return s
    commande = e.valeur("command")
    delai = e.valeur("timeout") if "timeout" in e.table else DELAI
    code, sortie = lancer_l_entree(projet.racine, commande, delai)
    montree = code_en_ligne(commande)
    sortie = sortie.rstrip()
    if code == 0:
        taille = len(sortie.encode("utf-8"))
        if not sortie:
            return s + [trad("{commande} n'a rien imprimé.", commande=montree)]
        s += [trad("La sortie de {commande} :", commande=montree), ""] + bloc_de_code(borner(sortie))
        if taille > SORTIE_MAX:
            s += ["", trad("Sortie coupée : ses {max} premiers octets sur {taille}.", max=SORTIE_MAX, taille=taille)]
        return s
    echec = (trad("{commande} a dépassé son délai de {delai} s", commande=montree, delai=delai) if code is None
             else trad("{commande} a rendu {code}", commande=montree, code=code))
    if not sortie:
        return s + [trad("{echec}, sans rien imprimer.", echec=echec)]
    queue = borner("\n".join(sortie.splitlines()[-LIGNES_D_ECHEC:]), fin=True)
    return s + [trad("{echec} ; ses dernières lignes :", echec=echec), ""] + bloc_de_code(queue)


def lignes_des_entrees_propres(projet: config.Projet, entrees: list[EntreePropre]) -> list[str]:
    """La section des entrées propres au projet ; rien sans entrée."""
    if not entrees:
        return []
    s = ["", trad("## Les entrées propres au projet"), "",
         trad("Des mesures du domaine du projet, que déclarent ses adaptateurs (`[[direction_review.inputs]]`) : "
              "chacune dit ce qu'elle mesure, et se lit contre le but écrit.")]
    for e in entrees:
        s += [""] + lignes_de_l_entree(projet, e)
    return s


def dossier(projet: config.Projet) -> str:
    """Ce que reçoit le relecteur de la revue de cap, qui n'a pas la
    conversation, en Markdown."""
    mem = memoire.Memoire.charger(projet.racine)
    champ = langue.mot(langue.CHAMPS, "revue-de-cap", langue.du_projet(projet))
    revue = derniere_revue(projet, mem)
    clos = memoire.lots_clos_depuis_la_revue_de_cap(mem)
    s = [trad("# Le dossier de la revue de cap"), ""]
    s += [trad("## La fenêtre"), ""]
    if revue is None:
        s.append(trad("Première revue : aucune entrée du journal ne porte le champ `{champ}` ; la fenêtre est tout "
                      "l'historique.", champ=champ))
    else:
        commit = revue.commit[:10] if revue.commit else trad("introuvable : l'entrée n'est pas encore commitée, "
                                                              "ou le clone est superficiel (`git fetch --unshallow`)")
        s.append(trad("Depuis la dernière revue de cap, {id} « {titre} », tenue à {lots} ; le commit qui l'a "
                      "écrite : {commit}.", id=revue.entree.id, titre=revue.entree.titre, lots=revue.lots,
                      commit=commit))
    ids = [e.id for e in clos]
    liste = ", ".join(ids[-LOTS_MONTRES:])
    if len(ids) > LOTS_MONTRES:
        liste = trad("… {liste}", liste=liste)
    s.append(trad("Lots clos depuis : {n}{liste}.", n=len(clos), liste=f" — {liste}" if ids else ""))
    s += ["", trad("## La part calculée"), ""]
    avant = memoire.Memoire(projet.racine, None)
    if revue is None:
        s.append(trad("Le backlog d'aujourd'hui, comparé à une mémoire vide : c'est la première revue."))
    elif revue.commit is None:
        s.append(trad("Le backlog d'aujourd'hui, comparé à une mémoire vide : le commit de la dernière revue est "
                      "introuvable."))
    else:
        avant = memoire.Memoire.charger(projet.racine, rev=revue.commit)
        s.append(trad("Le backlog d'aujourd'hui, comparé à celui du commit de la dernière revue ({commit}). Si les "
                      "ouvertures rattrapent les fermetures, c'est la première suggestion.", commit=revue.commit[:10]))
    passes = passes_en_reserve(projet, revue.commit if revue else None)
    s += [""] + lignes_de_la_part(part_calculee(avant, mem, passes))
    s += ["", trad("## Le but écrit"), "",
          trad("La mesure de tout le reste. Un projet qui ne l'a écrit nulle part reçoit d'abord cette suggestion : "
               "l'écrire."), ""]
    s += [f"- {x}" for x in sources_du_but(projet, mem)] or [trad("- rien : aucun de ces fichiers n'existe")]
    entrees = entrees_propres(projet)
    s += lignes_des_entrees_propres(projet, entrees)
    rendre = trad("Au plus trois suggestions, la plus utile d'abord, chacune avec ce qu'elle propose, sa preuve "
                  "(chiffrée, avec les identifiants, commits et commandes qui la redonnent) et ce qu'elle changerait. "
                  "« Rien à suggérer » est une réponse. Puis, en quelques lignes, ce que tu as regardé sans rien "
                  "trouver. Interdits : écrire dans le dépôt, ouvrir une entrée, une suggestion sans preuve.")
    if entrees:
        rendre += " " + trad("Une preuve peut citer une entrée propre au projet par son titre.")
    depuis = f"{revue.commit[:10]}..HEAD " if revue is not None and revue.commit else ""
    s += ["", trad("## Les commandes du reste"), "",
          trad("Le reste se lit par ses commandes, pas en entier :"), "",
          trad("- la feuille de route : `python3 .socle/socle roadmap --format markdown` ;"),
          trad("- l'index du backlog, et l'`origine` de chaque entrée : `python3 .socle/socle show --index "
               "backlog` ;"),
          trad("- l'effort, par dossier : `git log --shortstat --format='%h %ad %s' --date=short {depuis}-- "
               "<dossier>` ;", depuis=depuis),
          trad("- le journal, par mot : `grep -rn \"<mot>\" {journal}/` ;", journal=projet.chemins.journal),
          trad("- les décisions : `python3 .socle/socle show --index decisions` ; une entrée : `python3 "
               ".socle/socle show <ID>`."),
          "", trad("## Ce que tu rends"), "", rendre,
          "", trad("## Le champ de l'entrée du journal"), ""]
    valeur = memoire.valeur_de_revue_de_cap(mem)
    if valeur:
        s.append(trad("L'entrée du journal de cette revue porte, sur sa ligne de métadonnées, `{champ} : {valeur}`.",
                      champ=champ, valeur=valeur))
    else:
        s.append(trad("Aucun lot clos au backlog : l'entrée du journal de cette revue n'a pas de champ `{champ}`.",
                      champ=champ))
    return "\n".join(s) + "\n"
