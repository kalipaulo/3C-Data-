"""
clean_data.py
--------------
Étape 2 du pipeline : nettoyage des données HarvestStat Africa.
Chaque fonction corrige UN problème précis. Prend en entrée le DataFrame
déjà chargé par load_data.load_raw() (pas de rechargement ici).

Utilisation autonome (optionnelle, pour tester ce module seul) :
    python src/data/clean_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

try:
    from notify_discord import alerte_blocage, alerte_info, alerte_victoire
except ImportError:  # notify_discord optionnel : le script marche quand même sans
    def alerte_blocage(msg: str) -> None:
        pass

    def alerte_info(msg: str) -> None:
        pass

    def alerte_victoire(msg: str) -> None:
        pass

RACINE = Path(__file__).resolve().parents[2]
PROCESSED_DIR = RACINE / "data" / "processed"
PROCESSED_FILE = PROCESSED_DIR / "crops_clean.csv"

# Même clé composite que dans load_data.py : 'fnid' seul n'est PAS une clé
# unique (c'est une zone géographique, présente sur plusieurs lignes).
CLE_COMPOSITE = ["fnid", "product", "season_name", "planting_year", "crop_production_system"]

# Colonnes texte où 'none'/'' doivent devenir une valeur explicite plutôt
# qu'un NaN silencieux, pour rester exploitables telles quelles en aval
# (dashboard, groupby, etc.).
COLONNES_TEXTE = ["admin_1", "admin_2", "product", "season_name", "country", "crop_production_system"]


# ------------------------------------------------------------------
# Nettoyage
# ------------------------------------------------------------------
def drop_empty_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Supprime les colonnes 100% vides."""
    avant = df.shape[1]
    df = df.dropna(axis=1, how="all")
    supprimees = avant - df.shape[1]
    print(f"🗑️  Colonnes vides supprimées : {supprimees}")
    return df


def fix_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """'none', 'None', '' → 'Non spécifié' dans les colonnes texte connues."""
    for col in COLONNES_TEXTE:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()
            df[col] = df[col].replace(["none", "None", "NONE", ""], np.nan)
            df[col] = df[col].fillna("Non spécifié")
    return df


def fix_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Force les types numériques. Les valeurs non convertibles deviennent NaN."""
    colonnes_float = ["area", "production", "yield"]
    colonnes_int = ["planting_year", "planting_month", "harvest_year", "harvest_month"]

    for col in colonnes_float + colonnes_int:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # qc_flag : 0 = ok, 1 = outlier, 2 = faible variance (doc officielle HarvestStat)
    if "qc_flag" in df.columns:
        df["qc_flag"] = pd.to_numeric(df["qc_flag"], errors="coerce").astype("Int64")

    return df


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Supprime les doublons sur la clé composite validée (zone + culture +
    saison + année + système de production) — pas sur la ligne entière,
    car 'fnid' seul se répète normalement (voir load_data.py).
    """
    avant = len(df)
    colonnes_cle_presentes = [c for c in CLE_COMPOSITE if c in df.columns]

    if colonnes_cle_presentes:
        df = df.drop_duplicates(subset=colonnes_cle_presentes, keep="first")
    else:
        df = df.drop_duplicates()  # repli si la clé composite n'est pas disponible

    supprimes = avant - len(df)
    print(f"🧹 Doublons supprimés (clé composite) : {supprimes:,}")
    return df


# ------------------------------------------------------------------
# Colonnes dérivées
# ------------------------------------------------------------------
def add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Crée les colonnes utiles pour le ML et le dashboard."""
    # Rendement recalculé (fiable), NaN si area = 0 pour éviter la division par zéro
    if {"production", "area"}.issubset(df.columns):
        df["rendement_calc"] = df["production"] / df["area"].replace(0, np.nan)

    # Durée du cycle en jours (~30 jours par mois)
    colonnes_cycle = {"harvest_year", "planting_year", "harvest_month", "planting_month"}
    if colonnes_cycle.issubset(df.columns):
        duree_mois = (df["harvest_year"] - df["planting_year"]) * 12 + (df["harvest_month"] - df["planting_month"])
        df["cycle_jours"] = duree_mois * 30

    return df


# ------------------------------------------------------------------
# Sauvegarde
# ------------------------------------------------------------------
def save_processed(df: pd.DataFrame, chemin: Path = PROCESSED_FILE) -> Path:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
    print(f"💾 Données propres sauvegardées : {chemin} ({len(df):,} lignes)")
    return chemin


# ------------------------------------------------------------------
# Orchestration du nettoyage (utilisé par main.py)
# ------------------------------------------------------------------
def clean_pipeline(df: pd.DataFrame) -> tuple[pd.DataFrame, Path]:
    """Enchaîne toutes les étapes de nettoyage et notifie Discord du résultat."""
    lignes_avant, colonnes_avant = df.shape

    alerte_info("Nettoyage démarré.")
    try:
        df = drop_empty_columns(df)
        df = fix_text_columns(df)
        df = fix_numeric_columns(df)
        df = remove_duplicates(df)
        df = add_derived_columns(df)
        chemin = save_processed(df)
    except Exception as erreur:
        alerte_blocage(f"clean_data.py : le nettoyage a échoué — {erreur}")
        raise

    lignes_apres, colonnes_apres = df.shape
    alerte_victoire(
        f"Nettoyage terminé : {lignes_avant:,} → {lignes_apres:,} lignes, "
        f"{colonnes_avant} → {colonnes_apres} colonnes. Fichier : {chemin.name}"
    )

    return df, chemin


if __name__ == "__main__":
    # Test autonome : suppose que load_data.py a déjà été lancé au moins une
    # fois (ou lance-le directement depuis main.py pour le pipeline complet).
    from load_data import load_raw

    donnees = load_raw()
    clean_pipeline(donnees)