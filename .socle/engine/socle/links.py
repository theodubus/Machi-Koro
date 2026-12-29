"""Les liens que l'humain peut suivre.

L'humain lit les messages de l'agent dans la conversation ou sur GitHub, pas
dans le conteneur de l'agent : un lien relatif, un chemin qui n'existe pas,
ou un fichier qui n'est pas encore poussé y mènent à un 404. Ce module
calcule le permalien d'un fichier ou d'une entrée de mémoire — au commit
poussé, et non à une branche qui disparaîtra à la fusion — et repère, dans
un message, les liens que l'humain ne pourra pas suivre.

Les URL ont la forme de GitHub : `<dépôt>/blob/<commit>/<chemin>`.
"""

from __future__ import annotations

import functools
import os
import re
import unicodedata
from urllib.parse import quote, unquote, urlsplit

from socle import config, requests as demandes, memory as memoire, utils as outils
from socle.messages import trad

# Un lien markdown, une URL nue, un passage entre accents graves.
LIEN_MD = re.compile(r"\[[^\]\n]*\]\((?P<cible>[^)\s]+)[^)\n]*\)")
URL = re.compile(r"https?://[^\s)>\]`\"'<]+")
CODE = re.compile(r"(?<!`)`(?P<code>[^`\n]+)`(?!`)")
# Une pull request nommée par son numéro (« la PR #2 », « pull request 14 ») :
# l'humain doit pouvoir l'ouvrir d'un clic (B-0110).
PULL_REQUEST = re.compile(r"(?i)\b(?:pull[ -]requests?|PR)\s*(?:n[°o]\s*)?#?(?P<numero>\d+)\b")
SCHEMA = re.compile(r"^[A-Za-z][\w+.-]*:")
CHEMIN = re.compile(r"^[\w.@-]+(?:/[\w.@-]+)*/?$")
LIGNE = re.compile(r":\d+(?:-\d+)?$")
SHA = re.compile(r"^[0-9a-f]{7,40}$")

# Un nom seul, sans répertoire, n'est pris pour un fichier que s'il en a
# l'extension : `outils.git` est un appel, `AGENTS.md` un fichier.
EXTENSIONS = {
    "md", "toml", "py", "rs", "json", "yml", "yaml", "txt", "sh", "lock",
    "log", "cfg", "ini", "js", "ts", "html", "css", "csv",
}


def url_depot(projet: config.Projet) -> str | None:
    """L'adresse web du dépôt : `[human] repo_url` de la politique, sinon
    celle du dépôt `origin`. `None` si elle ne se déduit pas — un relais
    local, par exemple, ne dit pas où l'humain lira."""
    explicite = projet.pol("human", "repo_url")
    if explicite:
        return str(explicite).rstrip("/")
    distant = outils.git(projet.racine, "remote", "get-url", "origin", check=False).strip()
    return depuis_distant(distant)


def depuis_distant(distant: str) -> str | None:
    if not distant:
        return None
    m = re.match(r"^[\w.-]+@(?P<hote>[\w.-]+):(?P<chemin>[^/].*)$", distant)  # git@hote:o/r.git
    if m:
        hote, chemin = m["hote"], m["chemin"]
    else:
        u = urlsplit(distant)
        if u.scheme not in ("http", "https", "ssh", "git") or not u.hostname:
            return None
        hote, chemin = u.hostname, u.path
    chemin = chemin.strip("/").removesuffix(".git")
    if "." not in hote or re.fullmatch(r"[\d.]+", hote) or chemin.count("/") != 1:
        return None
    return f"https://{hote}/{chemin}"


def ancre(titre: str) -> str:
    """L'ancre que GitHub donne à un titre : son texte rendu (sans accents
    graves ni marques de gras), en minuscules, sans ponctuation, les espaces
    changés en tirets (« B-0014 — Exiger » donne `b-0014--exiger`). Seule
    copie : les liens de la mémoire se vérifient avec elle."""
    t = re.sub(r"`|\*\*|__", "", titre.strip().lower())
    t = "".join(c for c in t if c in " -_" or unicodedata.category(c)[0] in "LNM")
    return t.replace(" ", "-")


def _ci_d_une_pull_request(racine) -> bool:
    """`racine` est le dépôt que la CI d'une pull request a extrait :
    `GITHUB_HEAD_REF` est là, et `GITHUB_WORKSPACE` le désigne."""
    espace = os.environ.get("GITHUB_WORKSPACE")
    if not os.environ.get("GITHUB_HEAD_REF") or not espace:
        return False
    try:
        return os.path.realpath(espace) == os.path.realpath(racine)
    except (OSError, ValueError):
        return False


def commit_pousse(racine) -> str | None:
    """Le dernier commit poussé de la branche courante : parmi sa branche
    distante du même nom, celle qu'elle suit et la branche par défaut
    distante, la plus récente qui soit un ancêtre de la branche locale ; à
    défaut, la première qui existe, dans cet ordre. Une branche repartie de
    `origin/main` suit celle-ci tant qu'on ne l'a pas changé, alors qu'elle
    se pousse sous son propre nom (B-0134) ; et repartie après une fusion,
    sa branche distante du même nom garde l'ancien travail jusqu'au push
    suivant. La CI d'une pull request (`GITHUB_HEAD_REF`) tourne sur une
    HEAD détachée, le commit de fusion que GitHub prépare : son second
    parent est la tête de la pull request, poussée, où vit ce que la
    branche a posé (T-0085) ; pour le seul dépôt que la CI a extrait
    (`GITHUB_WORKSPACE`), pas un autre dépôt qu'elle ouvre."""
    defaut = outils.branche_par_defaut(racine)
    branche = outils.git(racine, "rev-parse", "--abbrev-ref", "HEAD", check=False).strip()
    if branche == "HEAD" and _ci_d_une_pull_request(racine) and outils.rev_existe(racine, "HEAD"):
        tete = "HEAD^2" if outils.rev_existe(racine, "HEAD^2") else "HEAD"
        return outils.resoudre(racine, tete)
    distant = outils.git(racine, "config", "--get", f"branch.{branche}.remote", check=False).strip()
    meme_nom = f"{distant if distant not in ('', '.') else 'origin'}/{branche}" \
        if branche and branche != "HEAD" else None
    refs = (meme_nom, "@{upstream}", defaut if defaut and defaut.startswith("origin/") else None)
    shas = list(dict.fromkeys(outils.resoudre(racine, r) for r in refs if r and outils.rev_existe(racine, r)))
    if not shas:
        return None
    ancetres = [s for s in shas if outils.git_reussit(racine, "merge-base", "--is-ancestor", s, "HEAD")]
    for s in ancetres:
        # Le plus récent : celui dont tous les autres sont des ancêtres.
        if all(a == s or outils.git_reussit(racine, "merge-base", "--is-ancestor", a, s) for a in ancetres):
            return s
    return (ancetres or shas)[0]


def lien(projet: config.Projet, cible: str) -> tuple[str | None, str]:
    """Le permalien d'un chemin du dépôt ou d'une entrée de mémoire, et un
    avertissement : ce qui manque, ou que la version poussée n'est pas la
    version locale. L'ancien numéro d'une entrée renumérotée (ADR-0083) mène
    à l'entrée qui le porte, et l'avertissement nomme celle-ci."""
    racine = projet.racine
    depot = url_depot(projet)
    if not depot:
        return None, trad("adresse du dépôt inconnue : l'humain la règle dans la politique (`[human] repo_url`)")
    chemin, suffixe, renumerotee = cible.strip().rstrip("/"), "", ""
    if memoire.decouper_id(chemin):
        e = memoire.Memoire.charger(racine).resoudre(chemin)
        if e is None:
            return None, trad("{cible} : aucune entrée de ce nom dans la mémoire", cible=cible)
        if e.id != chemin:
            renumerotee = trad("{ancien} est l'ancien numéro de {ident}", ancien=chemin, ident=e.id)
        chemin = e.fichier
        if e.niveau > 1:  # une entrée parmi d'autres : son ancre
            m = memoire.TITRE_RE.match(e.texte.splitlines()[0])
            suffixe = "#" + quote(ancre(m["reste"] if m else e.titre), safe="-_")
    sha = commit_pousse(racine)
    if not sha:
        return None, trad("rien n'est poussé : pousser d'abord")
    sorte = outils.git(racine, "cat-file", "-t", f"{sha}:{chemin}", check=False).strip()
    if sorte not in ("blob", "tree"):
        return None, trad("{chemin} n'est pas dans la version poussée ({sha}) : pousser d'abord",
                          chemin=chemin, sha=sha[:7])
    url = f"{depot}/{sorte}/{sha}/{quote(chemin)}{suffixe}"
    avertissement = renumerotee
    local = racine / chemin
    if sorte == "blob" and local.is_file():
        pousse = outils.git(racine, "rev-parse", f"{sha}:{chemin}", check=False).strip()
        if outils.git(racine, "hash-object", "--", chemin, check=False).strip() != pousse:
            avertissement = " ; ".join(filter(None, (renumerotee, trad(
                "{chemin} : la version locale n'est pas poussée, le lien montre la version poussée",
                chemin=chemin))))
    return url, avertissement


# --------------------------------------------------------------------------
# Les liens d'un message
# --------------------------------------------------------------------------


def _hors_code(message: str) -> str:
    """Le message sans ses blocs de code clôturés : des exemples, pas des
    liens donnés à suivre."""
    return "\n".join(l for _, l, code in memoire.lignes_hors_code(message) if not code)


def ressemble_a_un_chemin(texte: str) -> str | None:
    """Le chemin qu'un passage entre accents graves désigne, si c'en est
    un : le client de l'humain en fait un lien."""
    t = LIGNE.sub("", texte.strip())
    if not CHEMIN.match(t) or t.startswith(("/", "../", "~")):
        return None
    dernier = t.rstrip("/").rsplit("/", 1)[-1]
    ext = dernier.rsplit(".", 1)[1].lower() if "." in dernier[1:] else ""
    if t.endswith("/"):
        return t
    if "/" in t:
        return t if ext[:1].isalpha() else None
    return t if ext in EXTENSIONS else None


def _rev_poussee(racine, ref: str) -> str | None:
    if SHA.match(ref):
        if outils.objet_existe(racine, ref) and outils.git(
                racine, "for-each-ref", "--contains", ref, "refs/remotes", check=False).strip():
            return ref
        return None
    distante = f"refs/remotes/origin/{ref}"
    if outils.rev_existe(racine, distante):
        return distante
    # Une étiquette : publiée si une branche distante contient son commit.
    etiquette = f"refs/tags/{ref}"
    if outils.rev_existe(racine, etiquette) and outils.git(
            racine, "branch", "-r", "--contains", f"{etiquette}^{{commit}}", check=False).strip():
        return etiquette
    return None


def url_morte(racine, depot: str, url: str) -> str | None:
    """Pourquoi une URL du dépôt mène à un 404, ou `None`. Seules les URL de
    fichiers et de commits se vérifient ici ; les autres (pull requests…)
    passent."""
    if not url.lower().startswith(depot.lower() + "/"):
        return None
    reste = url[len(depot) + 1:].split("#", 1)[0].split("?", 1)[0]
    parties = [unquote(p) for p in reste.split("/") if p]
    if len(parties) >= 2 and parties[0] == "commit":
        return None if _rev_poussee(racine, parties[1]) else trad("commit {version} inconnu ou pas poussé",
                                                                  version=parties[1][:12])
    if len(parties) < 2 or parties[0] not in ("blob", "tree", "raw"):
        return None
    # Une branche peut contenir des `/` : on essaie chaque découpage.
    for i in range(2, len(parties) + 1):
        ref, chemin = "/".join(parties[1:i]), "/".join(parties[i:])
        rev = _rev_poussee(racine, ref)
        if rev:
            if not chemin or outils.git(racine, "cat-file", "-t", f"{rev}:{chemin}", check=False).strip():
                return None
            return trad("{chemin} n'existe pas dans la version poussée « {ref} »", chemin=chemin, ref=ref[:12])
    return trad("version « {version} » inconnue ou pas poussée", version=parties[1][:12])


# Une ligne de « Pour toi » qui donne une branche à supprimer : elle dit le
# geste et le mot, en français ou en anglais ; une branche locale n'est pas
# sur l'origine (B-0311, D-0178).
SUPPRIMER = re.compile(r"(?i)supprim|\bdelet")
BRANCHE = re.compile(r"(?i)\bbranch")
LOCALE = re.compile(r"(?i)\blocal(?:e|es)?\b")


@functools.cache
def commandes_du_socle() -> frozenset[str]:
    """Les noms des commandes du socle, lus sur son analyseur de ligne de
    commande."""
    from socle import cli

    return frozenset(cli.analyseur()[1])


def branches_a_supprimer_citees(projet: config.Projet, message: str) -> list[str]:
    """Les branches que la partie « Pour toi » du message donne à supprimer :
    sur chaque ligne qui dit supprimer et branche, hors d'une branche
    locale, les noms entre accents graves que git accepte pour une branche,
    `origin/` retiré, hors des noms des commandes du socle, qu'une telle
    ligne cite pour dire qui supprime (B-0360)."""
    from socle import human as humain

    res: list[str] = []
    for ligne in humain.pour_toi(projet, message).splitlines():
        if not (SUPPRIMER.search(ligne) and BRANCHE.search(ligne)) or LOCALE.search(ligne):
            continue
        for m in CODE.finditer(ligne):
            nom = m["code"].strip().removeprefix("origin/")
            if nom and nom not in res and nom not in commandes_du_socle() and outils.git(
                    projet.racine, "check-ref-format", "--branch", nom, check=False).strip() == nom:
                res.append(nom)
    return res


def branches_absentes(projet: config.Projet, message: str) -> tuple[list[str], list[str]]:
    """(celles que l'origine n'a plus, celles qu'elle n'a pas pu confirmer)
    parmi les branches que « Pour toi » donne à supprimer : l'agent les
    reprend parfois d'une entrée du journal ou d'un récap d'avant, sans les
    vérifier, et l'humain n'a rien à supprimer (B-0311, D-0178). L'origine
    n'est interrogée (`git ls-remote`, comme l'état, ADR-0090) que si le
    message en donne une ; sans sa réponse, aucune n'est dite absente."""
    from socle import human as humain

    citees = branches_a_supprimer_citees(projet, message)
    if not citees:
        return [], []
    vivantes = humain.branches_de_l_origine(projet)
    if vivantes is None:
        return [], citees
    return [b for b in citees if b not in vivantes], []


def page_de_modification(projet: config.Projet, chemin: str) -> tuple[str | None, str]:
    """La page où l'humain modifie un fichier sur GitHub,
    `<dépôt>/edit/<branche par défaut>/<chemin>`, et ce qui l'empêche : un
    fichier absent de la branche par défaut distante y mènerait à un 404
    (ADR-0150)."""
    depot = url_depot(projet)
    if not depot:
        return None, trad("adresse du dépôt inconnue : l'humain la règle dans la politique (`[human] repo_url`)")
    chemin = LIGNE.sub("", chemin.strip()).removeprefix("./")
    defaut = outils.branche_par_defaut(projet.racine)
    if not defaut or not outils.git_reussit(projet.racine, "cat-file", "-e", f"{defaut}:{chemin}"):
        return None, trad("absent de la branche par défaut distante : sa page de modification mènerait à un 404")
    nom = defaut.split("/", 1)[1] if "/" in defaut else defaut
    return f"{depot}/edit/{quote(nom)}/{quote(chemin)}", ""


def sans_lien_pour_toi(projet: config.Projet, message: str, depot: str) -> list[str]:
    """Ce que la partie « Pour toi » du message donne à faire à l'humain sans
    le lien où il le fait (B-0472, B-0476, ADR-0150) : une branche à
    supprimer sans la page des branches du dépôt ; un fichier suivi sans une
    adresse qui porte son chemin, permalien ou page de modification."""
    from socle import human as humain

    partie = humain.pour_toi(projet, message)
    if not partie:
        return []
    cibles = [unquote(u) for u in URL.findall(partie)]
    res = []
    page = f"{depot}/branches"
    branches = branches_a_supprimer_citees(projet, message)
    if branches and not any(c.startswith(page) for c in cibles):
        res.append(trad("branche(s) à supprimer sans la page des branches du dépôt ({branches}) : donner {page}, où "
                        "l'humain la supprime", branches=", ".join(f"`{b}`" for b in branches), page=page))
    vus = set()
    for m in CODE.finditer(partie):
        chemin = ressemble_a_un_chemin(m["code"])
        if not chemin or chemin in vus or not (projet.racine / chemin).is_file() \
                or not outils.chemin_suivi(projet.racine, chemin):
            continue
        vus.add(chemin)
        if not any(f"/{chemin}" in c for c in cibles):
            res.append(trad("`{chemin}` nommé dans « Pour toi » sans son lien, que l'humain chercherait : donner sa "
                            "page de modification s'il l'écrit (`socle url --edit {chemin}`), sinon son permalien "
                            "(`socle url {chemin}`)", chemin=chemin))
    return res


def _sans_chemin(racine, code: str, chemin: str, suivis: list[str]) -> str:
    """Le refus d'un passage entre accents graves qui n'est pas un chemin du
    dépôt, avec sa correction (B-0371) : le chemin complet du seul fichier
    suivi qu'il désigne par la fin de son chemin (`FORMAT.md`,
    `socle/FORMAT.md`), son numéro de ligne gardé ; faute d'un seul, l'écrire
    sans accents graves."""
    fin = "/" + chemin
    candidats = [] if chemin.endswith("/") else [
        f for f in suivis if (f == chemin or f.endswith(fin)) and (racine / f).is_file()]
    if len(candidats) == 1:
        ligne = LIGNE.search(code.strip())
        return trad("`{code}` : aucun chemin de ce nom dans le dépôt, le lien qu'en fait le client mène à un 404 ; "
                    "le seul fichier suivi de ce nom est `{complet}` : écrire ce chemin complet", code=code,
                    complet=candidats[0] + (ligne.group(0) if ligne else ""))
    return trad("`{code}` : aucun chemin de ce nom dans le dépôt, le lien qu'en fait le client mène à un 404 ; il "
                "ne désigne pas un seul fichier suivi : l'écrire sans accents graves", code=code)


def problemes(projet: config.Projet, message: str) -> tuple[list[str], list[str]]:
    """(liens morts, demandes sans lien) du message de l'agent."""
    racine = projet.racine
    texte = memoire.sans_barre(_hors_code(message))
    morts = []
    suivis: list[str] | None = None  # lus une fois, au premier passage qui n'est pas un chemin du dépôt
    for m in LIEN_MD.finditer(texte):
        cible = m["cible"]
        if not SCHEMA.match(cible) and not cible.startswith("#"):
            morts.append(trad("lien relatif « {cible} » : hors du conteneur, il ne mène nulle part", cible=cible))
    for m in CODE.finditer(texte):
        chemin = ressemble_a_un_chemin(m["code"])
        # Suivi par git, ou livré par le prochain `git add`, et non présent
        # sur le disque : un dossier que git ignore, une règle locale
        # comprise, n'est que dans le conteneur (B-0166).
        # Suivi mais supprimé du disque (`rm` sans `git rm`) : le prochain
        # commit le retirera, refusé comme le contrôle de la mémoire le fait.
        if chemin and not (outils.chemin_suivi(racine, chemin, a_ajouter=True) and (racine / chemin).exists()):
            imbrique = outils.depot_imbrique(racine, chemin)
            if imbrique:
                morts.append(trad("`{code}` : dans le dépôt git imbriqué `{depot}/`, que le dépôt ne suit pas, le "
                                  "lien qu'en fait le client mène à un 404 : ne pas le citer", code=m['code'],
                                  depot=imbrique))
            elif (racine / chemin).exists():
                morts.append(trad("`{code}` : présent sur le disque du conteneur mais ignoré par git, le lien "
                                  "qu'en fait le client mène à un 404 : ne pas le citer", code=m['code']))
            else:
                if suivis is None:
                    suivis = outils.fichiers_suivis(racine) or []
                morts.append(_sans_chemin(racine, m["code"], chemin, suivis))
    depot = url_depot(projet)
    urls = URL.findall(texte)
    tirees = {m["numero"] for m in PULL_REQUEST.finditer(texte)}
    for numero in sorted(tirees, key=int):
        if not any(re.search(rf"/pull/{numero}(?!\d)", u) for u in urls):
            morts.append(trad("la pull request {numero} citée sans son lien : donner son adresse, que l'humain ouvre "
                              "d'un clic", numero=numero))
    if depot:
        for u in urls:
            pourquoi = url_morte(racine, depot, u.rstrip(".,;:"))
            if pourquoi:
                morts.append(f"{u} : {pourquoi}")
        morts += sans_lien_pour_toi(projet, message, depot)
    sans_lien = []
    if depot:
        cibles = [unquote(u) for u in urls]
        for d in demandes.toutes(racine):
            if d.reponse is not None or d.statut != "en attente" or not d.id:
                continue
            if re.search(rf"(?<![\w-]){re.escape(d.id)}(?![\w-])", texte) and not any(d.chemin in u for u in cibles):
                sans_lien.append(d.id)
    return morts, sans_lien
