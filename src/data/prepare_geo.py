"""
prepare_geo.py
--------------
Prépare les frontières pour la carte du dashboard.

1. Télécharge hvstat_africa_boundary_v1.2.gpkg (dépôt officiel HarvestStat) dans data/raw/ s'il est absent.
2. Simplifie les polygones (le fichier d'origine compte plus de 460 000 sommets : trop lourd pour un navigateur).
3. Écrit deux fichiers GeoJSON dans data/processed/ :
   - boundaries.geojson : une entité par zone administrative, clé `fnid` (lien avec les données de rendement)
   - countries.geojson  : une entité par pays, clé `country_code`

Dépendances (utilisées uniquement par ce script, pas par le dashboard) :
    pip install geopandas pyogrio

Utilisation, depuis la racine du projet :
    python src/data/prepare_geo.py
    python src/data/prepare_geo.py --force      # retélécharge et régénère tout
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import requests

SOURCE = ("https://raw.githubusercontent.com/HarvestStat/HarvestStat-Africa/"
          "main/public/hvstat_africa_boundary_v1.2.gpkg")

RACINE = Path(__file__).resolve().parents[2]
BRUT = RACINE / "data" / "raw" / "hvstat_africa_boundary_v1.2.gpkg"
ZONES = RACINE / "data" / "processed" / "boundaries.geojson"
PAYS = RACINE / "data" / "processed" / "countries.geojson"

# Tolérances de simplification en degrés (0,01° ≈ 1 km). Les pays sont simplifiés davantage.
TOLERANCE_ZONES = 0.01
TOLERANCE_PAYS = 0.06
PRECISION = 4  # décimales conservées dans le GeoJSON (≈ 10 m)

# Les polygones d'origine contiennent des milliers de fragments minuscules (îlots, éclats de côte).
# On supprime les morceaux plus petits que ces surfaces (en degrés carrés), en gardant toujours le plus grand.
SURFACE_MIN_ZONES = 0.0005   # ≈ 6 km²
SURFACE_MIN_PAYS = 0.01      # ≈ 120 km²
SURFACE_MIN_TROU = 0.05      # trous plus petits comblés (interstices entre zones) ; le Lesotho, enclave réelle, est conservé


def telecharger(url: str, destination: Path, timeout: int = 120) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"Téléchargement : {url}")
    with requests.get(url, stream=True, timeout=timeout) as reponse:
        reponse.raise_for_status()
        with open(destination, "wb") as f:
            for morceau in reponse.iter_content(chunk_size=1024 * 1024):
                f.write(morceau)
    print(f"Fichier enregistré : {destination} ({destination.stat().st_size / 1e6:.1f} Mo)")
    return destination


def retirer_petites_parties(geometrie, surface_min: float):
    """Garde les morceaux d'un MultiPolygon d'au moins `surface_min`, et au minimum le plus grand."""
    if not hasattr(geometrie, "geoms"):
        return geometrie
    morceaux = list(geometrie.geoms)
    gardes = [m for m in morceaux if m.area >= surface_min] or [max(morceaux, key=lambda m: m.area)]
    return gardes[0] if len(gardes) == 1 else type(geometrie)(gardes)


def combler_petits_trous(geometrie, surface_min: float):
    """Comble les trous intérieurs plus petits que `surface_min` (interstices entre zones voisines)."""
    from shapely.geometry import MultiPolygon, Polygon

    def corriger(polygone: Polygon) -> Polygon:
        trous = [t for t in polygone.interiors if Polygon(t).area >= surface_min]
        return Polygon(polygone.exterior, trous)

    if isinstance(geometrie, MultiPolygon):
        return MultiPolygon([corriger(p) for p in geometrie.geoms])
    return corriger(geometrie) if isinstance(geometrie, Polygon) else geometrie


def preparer(force: bool = False) -> None:
    try:
        import geopandas as gpd
    except ImportError:
        sys.exit("geopandas est requis pour ce script : pip install geopandas pyogrio")

    if force or not BRUT.exists():
        telecharger(SOURCE, BRUT)
    else:
        print(f"Frontières déjà présentes : {BRUT.name}")

    zones = gpd.read_file(BRUT)
    if zones.crs is not None and zones.crs.to_epsg() != 4326:
        zones = zones.to_crs(4326)
    zones = zones[["fnid", "country", "country_code", "admin_1", "admin_2", "geometry"]]
    print(f"Zones lues : {len(zones):,} | fnid uniques : {zones['fnid'].nunique():,}")

    # Pays : on fusionne les zones d'origine, puis on simplifie plus fortement
    pays = zones.dissolve(by=["country_code", "country"], as_index=False)[["country_code", "country", "geometry"]]
    pays["geometry"] = (pays.geometry.apply(lambda g: retirer_petites_parties(g, SURFACE_MIN_PAYS))
                        .apply(lambda g: combler_petits_trous(g, SURFACE_MIN_TROU))
                        .simplify(TOLERANCE_PAYS, preserve_topology=True))

    zones = zones.copy()
    zones["geometry"] = (zones.geometry.apply(lambda g: retirer_petites_parties(g, SURFACE_MIN_ZONES))
                         .simplify(TOLERANCE_ZONES, preserve_topology=True))

    ZONES.parent.mkdir(parents=True, exist_ok=True)
    zones.to_file(ZONES, driver="GeoJSON", COORDINATE_PRECISION=PRECISION)
    pays.to_file(PAYS, driver="GeoJSON", COORDINATE_PRECISION=PRECISION)
    print(f"Zones : {ZONES} ({ZONES.stat().st_size / 1e6:.2f} Mo)")
    print(f"Pays  : {PAYS} ({PAYS.stat().st_size / 1e6:.2f} Mo, {len(pays)} pays)")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prépare les frontières pour la carte du dashboard.")
    parser.add_argument("--force", action="store_true", help="Retélécharge et régénère les fichiers.")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    try:
        preparer(force=args.force)
    except requests.RequestException as erreur:
        sys.exit(f"Échec du téléchargement des frontières : {erreur}")
