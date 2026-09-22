"""
test_cleaning.py
-----------------
Tests unitaires pour clean_data.py — au moins 5-6 tests qui passent au vert.
 
Utilise un petit DataFrame fabriqué à la main plutôt que le vrai CSV de
25 Mo : plus rapide, indépendant du téléchargement, et permet de tester
CHAQUE fonction individuellement avec des cas précis (valeur invalide,
colonne vide, division par zéro, etc.).
 
Lancer les tests :
    pytest tests/test_cleaning.py -v
"""
from pathlib import Path 
import sys 
import pandas as pd
import pytest


# Permet d'importer clean_data.py même si pytest est lancé depuis la
# racine du projet.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "data"))

from clean_data import (  # noqa: E402
    add_derived_columns,
    drop_empty_columns,
    fix_numeric_columns,
    fix_text_columns,
    remove_duplicates,
)

@pytest.fixture
def df_exemple() -> pd.DataFrame:
    """Petit jeu de données avec les problèmes typiques à corriger."""
    return pd.DataFrame({
        "fnid": ["A001", "A002", "A003", "A004", "A004"],
        "country": ["Kenya", "Kenya", "Mali", "Mali", "Mali"],
        "admin_1": ["Nairobi", "none", None, "Bamako", "Bamako"],
        "admin_2": ["Westlands", "Kibra", "Segou", "none", "none"],
        "product": ["maize", "maize", "millet", "sorghum", "sorghum"],
        "season_name": ["Main", "Main", "Main", "Main", "Main"],
        "crop_production_system": ["A", "A", "A", "A", "A"],
        "planting_year": ["1998", "1999", "2000", "2001", "2001"],
        "planting_month": ["3", "3", "3", "3", "3"],
        "harvest_year": ["1998", "1999", "2000", "2001", "2001"],
        "harvest_month": ["8", "8", "8", "8", "8"],
        "area": ["100", "#VALEUR!", "0", "50", "50"],
        "production": ["500", "300", "200", "150", "150"],
        "colonne_totalement_vide": [None, None, None, None, None],
    })
 
 
def test_fix_numeric_columns_remplace_valeurs_invalides(df_exemple): # 
    resultat = fix_numeric_columns(df_exemple)
    # "#VALEUR!" doit devenir NaN, pas planter le script
    assert pd.isna(resultat.loc[1, "area"])
    # Les valeurs numériques valides ne doivent pas être touchées
    assert resultat.loc[0, "area"] == 100
 
 
def test_fix_numeric_columns_convertit_les_types(df_exemple):
    resultat = fix_numeric_columns(df_exemple)
    assert pd.api.types.is_float_dtype(resultat["area"])
    assert pd.api.types.is_integer_dtype(resultat["planting_year"])
 
 
def test_drop_empty_columns_supprime_colonne_vide(df_exemple):
    resultat = drop_empty_columns(df_exemple)
    assert "colonne_totalement_vide" not in resultat.columns
    # Les colonnes non vides doivent rester
    assert "fnid" in resultat.columns
 
 
def test_fix_text_columns_remplace_none(df_exemple):
    resultat = fix_text_columns(df_exemple)
    assert resultat.loc[1, "admin_1"] == "Non spécifié"  # était "none"
    assert resultat.loc[2, "admin_1"] == "Non spécifié"  # était None
    assert resultat.loc[3, "admin_2"] == "Non spécifié"  # était "none"
    # Une vraie valeur ne doit pas être touchée
    assert resultat.loc[0, "admin_1"] == "Nairobi"
 
 
def test_add_derived_columns_gere_area_zero(df_exemple):
    propre = fix_numeric_columns(df_exemple)
    resultat = add_derived_columns(propre)
    # Ligne 2 a area=0 -> rendement_calc doit être NaN, pas une erreur de division
    assert pd.isna(resultat.loc[2, "rendement_calc"])
    # Ligne 0 : 500 / 100 = 5.0
    assert resultat.loc[0, "rendement_calc"] == 5.0
 
 
def test_remove_duplicates_sur_cle_composite(df_exemple):
    # Les lignes 3 et 4 (index) sont identiques sur la clé composite
    resultat = remove_duplicates(df_exemple)
    assert len(resultat) == 4  # 5 lignes -> 4 après déduplication
    assert resultat["fnid"].tolist().count("A004") == 1
 
 
def test_pipeline_partiel_pas_de_colonnes_vides(df_exemple):
    """Test d'intégration léger : enchaîne plusieurs étapes du nettoyage."""
    resultat = drop_empty_columns(df_exemple)
    resultat = fix_text_columns(resultat)
    resultat = fix_numeric_columns(resultat)
    colonnes_vides = [c for c in resultat.columns if resultat[c].isna().all()]
    assert colonnes_vides == []