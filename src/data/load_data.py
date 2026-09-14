"""
load_data.py
-------------
Tâche du LUNDI (roadmap Data Engineer) :
    "Créer src/data/load_data.py : fonction load_raw() qui lit le CSV brut
    et affiche (lignes, colonnes, types)."
    + exploration : % de valeurs manquantes, doublons de fnid, valeurs 'none'.

Ce script suppose que data/raw/hvstat_africa_data_v1.2.csv existe déjà.
S'il n'existe pas encore, lance d'abord :
    python src/data/download_data.py

Utilisation :
    python src/data/load_data.py
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

try:
    from notify_discord import alerte_blocage, alerte_victoire
except ImportError:  # notify_discord optionnel : le script marche quand même sans
    def alerte_blocage(msg: str) -> None:
        pass

    def alerte_victoire(msg: str) -> None:
        pass

RACINE = Path(__file__).resolve().parents[2]
RAW_FILE = RACINE / "data" / "raw" / "hvstat_africa_data_v1.2.csv"
REPORT_DIR = RACINE / "reports"

# Valeurs que pandas doit vraiment traiter comme "manquant" (NaN).
# Volontairement restreint : on NE met PAS "none"/"None"/"NA" ici, pour
# pouvoir les repérer nous-mêmes comme des valeurs texte suspectes,
# distinctes des vraies cellules vides.
NA_VALUES_PERSONNALISEES = ["", " "]


def load_raw(path: Path = RAW_FILE) -> pd.DataFrame:
    """
    Charge le CSV brut et affiche un résumé rapide : nombre de lignes,
    nombre de colonnes, et le type de chaque colonne.

    Retourne le DataFrame pandas chargé, pour qu'on puisse continuer à
    travailler dessus (ex: dans clean_data.py).
    """
    if not path.exists():
        message = (
            f"Fichier introuvable : {path}\n"
            f"-> Lance d'abord : python src/data/download_data.py"
        )
        alerte_blocage(f"load_data.py : fichier brut introuvable ({path.name}).")
        raise FileNotFoundError(message)

    # keep_default_na=False + na_values personnalisée : on garde le contrôle
    # total sur ce qui devient NaN, pour pouvoir distinguer "vraiment vide"
    # de "contient littéralement le texte 'none'".
    df = pd.read_csv(
        path,
        low_memory=False,
        keep_default_na=False,
        na_values=NA_VALUES_PERSONNALISEES,
    )

    print(f"Fichier chargé : {path.name}")
    print(f"Lignes   : {df.shape[0]:,}")
    print(f"Colonnes : {df.shape[1]}")
    print("\nTypes de colonnes :")
    print(df.dtypes)

    return df


def explorer_qualite(df: pd.DataFrame, sauvegarder_rapport: bool = True) -> dict:
    """
    Calcule les indicateurs de qualité demandés dans la roadmap du lundi :
    % de valeurs manquantes par colonne, doublons sur la clé 'fnid', et
    présence de la valeur texte 'none'.

    Retourne un dict résumant les problèmes trouvés (utile pour les tests
    et pour clean_data.py ensuite).
    """
    problemes_trouves: list[str] = []
    resultats: dict = {}

    print("\n--- % de valeurs manquantes par colonne ---")
    pourcentage_nan = (df.isna().mean() * 100).round(2).sort_values(ascending=False)
    colonnes_avec_nan = pourcentage_nan[pourcentage_nan > 0]
    print(colonnes_avec_nan if not colonnes_avec_nan.empty else "Aucune valeur manquante.")
    resultats["pourcentage_nan_par_colonne"] = colonnes_avec_nan
    if not colonnes_avec_nan.empty:
        problemes_trouves.append(f"{len(colonnes_avec_nan)} colonnes avec des valeurs manquantes")

    # 'fnid' est un identifiant de zone géographique, pas une clé unique de
    # ligne : chaque zone a normalement plusieurs lignes (une par culture,
    # saison, année). La vraie clé unique est donc composite.
    CLE_COMPOSITE = ["fnid", "product", "season_name", "planting_year", "crop_production_system"]
    colonnes_cle_presentes = [c for c in CLE_COMPOSITE if c in df.columns]
    if colonnes_cle_presentes:
        nb_doublons = df.duplicated(subset=colonnes_cle_presentes).sum()
        print(f"\n--- Doublons sur la clé composite {colonnes_cle_presentes} ---\n{nb_doublons} lignes dupliquées")
        resultats["doublons_cle_composite"] = int(nb_doublons)
        if nb_doublons > 0:
            problemes_trouves.append(f"{nb_doublons} lignes dupliquées sur la clé composite")
    else:
        print("\nAttention : colonnes de la clé composite introuvables dans ce fichier.")
        problemes_trouves.append("clé composite de déduplication introuvable")

    # 'none' dans admin_2 / crop_production_system est un manquant légitime
    # (zone sans sous-division, système de production non renseigné) — on
    # le compte pour info et on le convertit en NaN, sans le traiter comme
    # une anomalie qui déclenche une alerte.
    COLONNES_NONE_ATTENDU = {"admin_2", "crop_production_system"}

    print("\n--- Valeurs textuelles 'none' (colonnes texte uniquement) ---")
    colonnes_texte = df.select_dtypes(include="object").columns
    compte_none_par_colonne = {}
    for colonne in colonnes_texte:
        masque_none = df[colonne].astype(str).str.strip().str.lower() == "none"
        nb_none = masque_none.sum()
        if nb_none > 0:
            compte_none_par_colonne[colonne] = int(nb_none)
            df.loc[masque_none, colonne] = pd.NA  # conversion en vrai manquant
            if colonne in COLONNES_NONE_ATTENDU:
                print(f"  {colonne}: {nb_none} valeurs 'none' (attendu, converties en NaN)")
            else:
                print(f"  {colonne}: {nb_none} valeurs 'none' (inattendu, converties en NaN)")
                problemes_trouves.append(f"{nb_none} valeurs 'none' inattendues dans '{colonne}'")
    if not compte_none_par_colonne:
        print("Aucune valeur 'none' littérale trouvée.")
    resultats["valeurs_none_par_colonne"] = compte_none_par_colonne

    resultats["nb_lignes"] = int(df.shape[0])
    resultats["nb_colonnes"] = int(df.shape[1])
    resultats["problemes"] = problemes_trouves

    if sauvegarder_rapport:
        resultats["chemin_rapport"] = _sauvegarder_rapport(resultats)

    if problemes_trouves:
        resume = "; ".join(problemes_trouves)
        alerte_blocage(
            f"{len(problemes_trouves)} problème(s) de données détecté(s) dans le CSV brut : "
            f"{resume}. -> Pense à créer une issue GitHub pour chacun."
        )
    else:
        alerte_victoire("load_data.py : aucun problème de qualité détecté sur le CSV brut.")

    return resultats


def _sauvegarder_rapport(resultats: dict) -> Path:
    """Écrit un résumé texte horodaté dans reports/, pour garder une trace comparable dans le temps."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    horodatage = datetime.now().strftime("%Y-%m-%d_%Hh%M")
    chemin_rapport = REPORT_DIR / f"qualite_donnees_{horodatage}.txt"

    with open(chemin_rapport, "w", encoding="utf-8") as f:
        f.write(f"Rapport qualité — {horodatage}\n")
        f.write(f"Lignes : {resultats['nb_lignes']:,}\n")
        f.write(f"Colonnes : {resultats['nb_colonnes']}\n\n")
        f.write("Problèmes détectés :\n")
        if resultats["problemes"]:
            for p in resultats["problemes"]:
                f.write(f"  - {p}\n")
        else:
            f.write("  Aucun.\n")

    print(f"\n📄 Rapport sauvegardé : {chemin_rapport}")
    return chemin_rapport


if __name__ == "__main__":
    donnees = load_raw()
    explorer_qualite(donnees)