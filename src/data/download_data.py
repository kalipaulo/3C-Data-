"""
  download_data.py
-----------------
Ce script télécharge le fichier de données brutes (CSV) du projet AGRiPULSE
depuis le dépôt officiel HarvestStat (GitHub, avec Dryad en secours),
et l'enregistre dans data/raw/.
 
Source : HarvestStat Africa - Statistiques harmonisées des cultures
         infranationales pour l'Afrique subsaharienne
Page du dataset : https://datadryad.org/dataset/doi:10.5061/dryad.vq83bk42w
DOI : 10.5061/dryad.vq83bk42w
 
Pourquoi un script et pas un simple clic sur "Télécharger" ?
--------------------------------------------------------------
1. Reproductibilité : toi, B et C obtenez exactement le même fichier,
   sans avoir à s'échanger un CSV de 25 Mo par mail/Slack.
2. Le fichier ne sera PAS versionné sur GitHub (voir explication plus bas) :
   chacun le télécharge localement en exécutant ce script.
 
Utilisation :
    python src/data/download_data.py
    
"""
from __future__ import annotations # Permet d'utiliser les annotations de type du futur (Python 3.10+)

import sys 
import argparse # permet de gérer les arguments passés au script depuis la ligne de commande

from pathlib import Path

import requests
try:
    from notify_discord import alerte_blocage, alerte_victoire
except ImportError:
    def alerte_blocage(msg: str) -> None:
        pass

    def alerte_victoire(msg: str) -> None:
        pass



#-------------------sources de données-------------------
# 1) GitHub : dépôt officiel, branche principale (attention : le fichier peut être modifié sans changement de version)
SOURCE_GITHUB = (
    "https://raw.githubusercontent.com/HarvestStat/HarvestStat-Africa/"
    "main/public/hvstat_africa_data_v1.2.csv"
)
# 2) Dryad : secours si GitHub est indisponible ou modifie sa structure
SOURCE_DRYAD = "https://datadryad.org/downloads/file_stream/4864223"
 
SOURCES = {"github": SOURCE_GITHUB, "dryad": SOURCE_DRYAD}
 #-------------------CHEMIN DES RÉPERTOIRES-------------------

RACINE = Path(__file__).resolve().parents[2]  # Répertoire racine du projet (3C-Data)

RAW_DIR = RACINE / "data" / "raw"  
RAW_FILE = RAW_DIR / "hvstat_africa_data_v1.2.csv" # Chemin complet du fichier CSV téléchargé

LIGNES_ATTENDUES = 217_487  # HarvestStat Africa v1.2 (journal des modifications du dépôt officiel)


def verifier_version(chemin: Path) -> None:
    """Avertit si le fichier n'a pas le nombre de lignes de la v1.2 utilisée dans les analyses."""
    with open(chemin, "rb") as f:
        lignes = sum(1 for _ in f) - 1  # on retire la ligne d'en-tête
    if lignes != LIGNES_ATTENDUES:
        print(f"⚠️  {lignes:,} lignes au lieu de {LIGNES_ATTENDUES:,} attendues : le fichier a changé depuis la "
              f"v1.2, les chiffres du README peuvent différer.")

def _telecharger_depuis(url: str, dest: Path, timeout: int = 300) -> Path:
    """Télécharge un fichier par morceaux avec affichage de la progression."""
    print(f"Téléchargement depuis : {url}")
    print(f"Destination : {dest}")
 
    with requests.get(url, stream=True, timeout=timeout) as reponse:
        reponse.raise_for_status()  # lève une erreur claire si ça échoue (404, etc.)
 
        taille_totale = int(reponse.headers.get("content-length", 0))
        taille_telechargee = 0
 
        with open(dest, "wb") as f:
            for morceau in reponse.iter_content(chunk_size=1024 * 1024):  # 1 Mo à la fois
                f.write(morceau)
                taille_telechargee += len(morceau)
                if taille_totale:
                    pourcentage = 100 * taille_telechargee / taille_totale
                    print(f"\r  ... {pourcentage:5.1f}%", end="", flush=True)
 
    print("\nTéléchargement terminé.")
    return dest


def download_data(
    dest: Path = RAW_FILE,
    force: bool = False,
    source: str = "github",
    timeout: int = 300,
) -> Path:
    """
    Télécharge le CSV brut HarvestStat Africa si absent en local.
 
    Paramètres
    ----------
    dest : Path
        Chemin local où enregistrer le fichier.
    force : bool
        Si True, retélécharge même si le fichier existe déjà.
    source : str
        "github" (officielle, défaut) ou "dryad" (secours).
    timeout : int
        Délai maximum en secondes pour la requête.
 
    Retourne
    --------
    Path : le chemin du fichier téléchargé.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
 
    if dest.exists() and not force:
        taille_mo = dest.stat().st_size / 1e6
        print(f"✅ Fichier déjà présent : {dest} ({taille_mo:.1f} Mo). "
              f"Rien à faire (utilise --force pour retélécharger).")
        verifier_version(dest)
        return dest
 
    url_principale = SOURCES[source]
    autre_source = "dryad" if source == "github" else "github"
 
    try:
        _telecharger_depuis(url_principale, dest, timeout=timeout)
    except requests.RequestException as erreur:
        print(f"⚠️  Échec avec la source '{source}' : {erreur}")
        print(f"↪️  Nouvelle tentative avec la source de secours '{autre_source}'...")
        _telecharger_depuis(SOURCES[autre_source], dest, timeout=timeout)
 
    taille_mo = dest.stat().st_size / 1e6
    print(f"✅ Téléchargé : {dest.name} ({taille_mo:.1f} Mo)")
    verifier_version(dest)
    return dest
 

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Télécharge les données brutes HarvestStat Africa.")
    parser.add_argument("--force", action="store_true", help="Retélécharge même si le fichier existe déjà.")
    parser.add_argument("--source", choices=["github", "dryad"], default="github",
                         help="Source à utiliser en priorité (défaut : github).")
    return parser.parse_args()
 
 
if __name__ == "__main__":
    args = _parse_args()
    try:
        chemin = download_data(force=args.force, source=args.source)
        print(f"\nFichier prêt à être utilisé : {chemin}")
        alerte_victoire(f"CSV brut téléchargé avec succès ({chemin.name}).")
    except requests.RequestException as erreur:
        print(f"Échec du téléchargement : {erreur}", file=sys.stderr)
        alerte_blocage(f"Échec du téléchargement du CSV brut : {erreur}")
        sys.exit(1)

