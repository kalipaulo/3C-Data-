"""
main.py
-------
AGRiPULSE — Pipeline complet (1 commande = tout reconstruire) :
    1. Télécharge le CSV brut (si absent).
    2. Charge les données et calcule les indicateurs de qualité
       (rapport envoyé sur Discord).
    3. Nettoie les données (colonnes vides, textes, types, doublons,
       colonnes dérivées) et sauvegarde le résultat.
    4. Notifie Discord à chaque étape clé.

Utilisation :
    python src/data/main.py
    python src/data/main.py --force   # retélécharge même si le fichier existe déjà
"""

from __future__ import annotations

import argparse
import sys

from clean_data import clean_pipeline
from download_data import download_data
from load_data import explorer_qualite, load_raw

try:
    from notify_discord import alerte_blocage, alerte_info, alerte_victoire, envoyer_fichier
except ImportError:  # notify_discord optionnel : le pipeline marche quand même sans
    def alerte_blocage(msg: str) -> None:
        pass

    def alerte_info(msg: str) -> None:
        pass

    def alerte_victoire(msg: str) -> None:
        pass

    def envoyer_fichier(chemin, message: str = "") -> None:
        pass


def run_pipeline(force_download: bool = False) -> dict:
    """Exécute le pipeline complet et retourne un résumé."""
    print("=" * 55)
    print("🌍 AGRiPULSE — Pipeline de données")
    print("=" * 55)
    alerte_info("Pipeline démarré : téléchargement + diagnostic + nettoyage.")

    # Étape 1 : téléchargement
    download_data(force=force_download)

    # Étape 2 : chargement + diagnostic qualité (génère le rapport .txt et
    # l'envoie déjà sur Discord via explorer_qualite -> alerte_victoire/blocage)
    df = load_raw()
    resultats_qualite = explorer_qualite(df)

    chemin_rapport = resultats_qualite.get("chemin_rapport")
    if chemin_rapport:
        nb_problemes = len(resultats_qualite.get("problemes", []))
        statut = f"{nb_problemes} problème(s) détecté(s)" if nb_problemes else "aucun problème détecté"
        envoyer_fichier(
            chemin_rapport,
            message=f"📊 Diagnostic brut — {resultats_qualite['nb_lignes']:,} lignes, {statut}.",
        )

    # Étape 3 : nettoyage (notifie Discord en interne via clean_pipeline)
    df_propre, chemin_processed = clean_pipeline(df)

    print("=" * 55)
    print("✅ Pipeline terminé avec succès !")
    print("=" * 55)

    alerte_victoire(f"🎉 Pipeline complet terminé — fichier prêt : {chemin_processed.name}")

    return {
        "qualite": resultats_qualite,
        "chemin_processed": chemin_processed,
        "lignes_finales": len(df_propre),
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pipeline complet AGRiPULSE / HarvestStat Africa.")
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