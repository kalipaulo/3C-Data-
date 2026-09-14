"""
main.py
-------
Orchestre le pipeline complet en une seule commande :
    1. Télécharge le CSV brut (si absent).
    2. Le charge et calcule les indicateurs de qualité.
    3. Envoie le rapport qualité directement dans Discord (fichier joint).

Utilisation :
    python src/data/main.py
    python src/data/main.py --force   # retélécharge même si le fichier existe déjà
"""

from __future__ import annotations

import argparse
import sys

from download_data import download_data
from load_data import explorer_qualite, load_raw

try:
    from notify_discord import alerte_blocage, alerte_info, envoyer_fichier
except ImportError:  # notify_discord optionnel : le pipeline marche quand même sans
    def alerte_blocage(msg: str) -> None:
        pass

    def alerte_info(msg: str) -> None:
        pass

    def envoyer_fichier(chemin, message: str = "") -> None:
        pass


def run_pipeline(force_download: bool = False) -> dict:
    """Exécute le pipeline complet et retourne le résumé qualité."""
    alerte_info("Pipeline démarré : téléchargement + chargement + contrôle qualité.")

    # 1. Téléchargement
    download_data(force=force_download)

    # 2. Chargement + contrôle qualité (génère aussi le rapport .txt dans reports/)
    df = load_raw()
    resultats = explorer_qualite(df)

    # 3. Envoi du rapport directement dans Discord
    chemin_rapport = resultats.get("chemin_rapport")
    if chemin_rapport:
        nb_problemes = len(resultats.get("problemes", []))
        statut = f"{nb_problemes} problème(s) détecté(s)" if nb_problemes else "aucun problème détecté"
        envoyer_fichier(
            chemin_rapport,
            message=f"📊 Pipeline terminé — {resultats['nb_lignes']:,} lignes, {statut}.",
        )

    return resultats


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pipeline complet HarvestStat Africa.")
    parser.add_argument("--force", action="store_true", help="Retélécharge même si le fichier existe déjà.")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    try:
        run_pipeline(force_download=args.force)
    except Exception as erreur:
        alerte_blocage(f"Le pipeline a échoué : {erreur}")
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)