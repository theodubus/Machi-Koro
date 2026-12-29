"""L'empreinte du moteur : rien ne s'altère en silence.

L'empreinte couvre le paquet `socle` (hors caches) et le lanceur. Elle est
enregistrée dans le verrou du moteur (`.socle/engine.lock`) à l'installation, et la CI la recalcule.
Un moteur modifié dans le projet ne se répare pas à la main : on relance
l'installeur, et le diff passe par une demande validée.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from socle import config


def couvre(chemin: str, dossier_moteur: str) -> bool:
    """L'empreinte couvre-t-elle ce chemin du dépôt ? Ni les caches, ni les
    fichiers cachés (un `.DS_Store` du clone source) : l'installeur ne les
    copie pas, un clone frais ne les a pas."""
    paquet = dossier_moteur.rstrip("/") + "/socle/"
    if not chemin.startswith(paquet):
        return chemin == config.LANCEUR
    parties = chemin.removeprefix(paquet).split("/")
    return (not chemin.endswith(".pyc") and "__pycache__" not in parties
            and not any(p.startswith(".") for p in parties))


def fichiers_moteur(racine: Path, dossier_moteur: str) -> list[Path]:
    paquet = racine / dossier_moteur / "socle"
    res = [p for p in paquet.rglob("*") if p.is_file() and couvre(p.relative_to(racine).as_posix(), dossier_moteur)]
    lanceur = racine / config.LANCEUR
    if lanceur.is_file():
        res.append(lanceur)
    return sorted(res)


def calculer(racine: Path, dossier_moteur: str) -> tuple[str, int]:
    h = hashlib.sha256()
    fichiers = fichiers_moteur(racine, dossier_moteur)
    for p in fichiers:
        rel = str(p.relative_to(racine)).replace("\\", "/")
        h.update(rel.encode("utf-8") + b"\0")
        h.update(p.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return "sha256:" + h.hexdigest(), len(fichiers)


def fichier(chemin: Path) -> str:
    return "sha256:" + hashlib.sha256(chemin.read_bytes()).hexdigest()


# L'empreinte nouvelle qu'une demande cite pour un fichier protégé supprimé,
# dans la langue du projet. Les deux mots se reconnaissent partout, quelle
# que soit la langue : la demande de `socle approve` dit `deleted` dans un
# projet en anglais (B-0163).
SUPPRIME = {"fr": "supprimé", "en": "deleted"}


def supprime(langue: str) -> str:
    """Le mot d'un fichier supprimé dans la langue donnée, le français à
    défaut."""
    return SUPPRIME.get(langue, SUPPRIME["fr"])


def courte(empreinte: str) -> str:
    """La forme qu'une demande cite : `sha256:` et seize caractères."""
    return empreinte[: len("sha256:") + 16]
