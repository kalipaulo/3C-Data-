"""
app.py
------
AGRiPULSE : dashboard des rendements agricoles (HarvestStat Africa).

Lancement, depuis la racine du projet :
    streamlit run dashboards/app.py

Prérequis (dans l'ordre) :
    1. python src/data/main.py              -> data/processed/crops_clean.csv
    2. notebooks/02_eda_v2.ipynb exécuté    -> data/processed/crops_analysis.csv, reports/eda_attrition.csv
    3. notebooks/03_modelisation.ipynb      -> data/processed/predictions_test.csv, reports/model_metrics.csv
    4. python src/data/prepare_geo.py       -> data/processed/boundaries.geojson, countries.geojson (carte par zones)

Seul crops_analysis.csv est indispensable ; les autres fichiers activent des onglets ou des blocs en plus.
Sans les frontières (étape 4), la carte par pays reste disponible, sans zoom ni détail par zone.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

RACINE = Path(__file__).resolve().parents[1]
ANALYSE = RACINE / "data" / "processed" / "crops_analysis.csv"
CLEAN = RACINE / "data" / "processed" / "crops_clean.csv"
PREDICTIONS = RACINE / "data" / "processed" / "predictions_test.csv"
ATTRITION = RACINE / "reports" / "eda_attrition.csv"
METRIQUES = RACINE / "reports" / "model_metrics.csv"
ZONES_GEO = RACINE / "data" / "processed" / "boundaries.geojson"
PAYS_GEO = RACINE / "data" / "processed" / "countries.geojson"

COLONNES_REQUISES = ["fnid", "country", "country_code", "region", "admin_1", "admin_2", "product", "famille",
                     "planting_year", "yield", "area", "production", "season_name", "crop_production_system"]
FAMILLES = ["Céréales", "Légumineuses & oléagineux", "Racines & tubercules", "Autres"]
TOUTES = "Toutes les cultures de la famille"
COULEURS_REGION = {
    "Afrique de l'Ouest": "#1f6f5c",
    "Afrique de l'Est": "#c9822b",
    "Afrique centrale": "#4a6fa5",
    "Afrique australe": "#8a4f7d",
}
COULEUR_PRINCIPALE = "#1f6f5c"

# Indicateurs de la carte
RENDEMENT = "Rendement médian (t/ha)"
PRODUCTION = "Production moyenne par an (t)"
SURFACE = "Surface moyenne par an (ha)"
TENDANCE = "Évolution du rendement (% par an)"
INDICATEURS = {
    RENDEMENT: {"echelle": "YlGn", "unite": "t/ha", "decimales": 2},
    PRODUCTION: {"echelle": "YlOrBr", "unite": "t", "decimales": 0},
    SURFACE: {"echelle": "Purples", "unite": "ha", "decimales": 0},
    TENDANCE: {"echelle": "RdYlGn", "unite": "% par an", "decimales": 2},
}
NOM_TOUTE_LA_ZONE = "Toute la zone d'étude"

# Utilisé seulement si les frontières ne sont pas préparées (carte par pays sans zoom)
ISO3 = {"AO": "AGO", "BF": "BFA", "BI": "BDI", "BJ": "BEN", "CD": "COD", "CF": "CAF", "CM": "CMR", "ET": "ETH",
        "GH": "GHA", "GN": "GIN", "KE": "KEN", "LR": "LBR", "LS": "LSO", "MG": "MDG", "ML": "MLI", "MR": "MRT",
        "MW": "MWI", "MZ": "MOZ", "NE": "NER", "NG": "NGA", "RW": "RWA", "SD": "SDN", "SL": "SLE", "SN": "SEN",
        "SO": "SOM", "SS": "SSD", "TD": "TCD", "TG": "TGO", "TZ": "TZA", "UG": "UGA", "ZA": "ZAF", "ZM": "ZMB",
        "ZW": "ZWE"}

st.set_page_config(page_title="AGRiPULSE", page_icon="🌾", layout="wide")


# ------------------------------------------------------------------
# Utilitaires d'affichage
# ------------------------------------------------------------------
def fr(valeur, decimales: int = 0) -> str:
    """Format français : espace pour les milliers, virgule pour les décimales."""
    if valeur is None or (isinstance(valeur, float) and np.isnan(valeur)):
        return "n.d."
    return f"{valeur:,.{decimales}f}".replace(",", "\u202f").replace(".", ",")


def afficher_graphique(fig: go.Figure) -> None:
    """Compatible avec les versions de Streamlit qui changent le nom du paramètre de largeur."""
    try:
        st.plotly_chart(fig, width="stretch")
    except Exception:
        st.plotly_chart(fig, use_container_width=True)


def afficher_tableau(donnees: pd.DataFrame, **options) -> None:
    try:
        st.dataframe(donnees, width="stretch", **options)
    except Exception:
        st.dataframe(donnees, use_container_width=True, **options)


def mise_en_forme(fig: go.Figure, hauteur: int = 380) -> go.Figure:
    fig.update_layout(template="plotly_white", height=hauteur, margin=dict(l=10, r=10, t=40, b=10),
                      legend_title_text="")
    return fig


def q25(s: pd.Series) -> float:
    return s.quantile(0.25)


def q75(s: pd.Series) -> float:
    return s.quantile(0.75)


# ------------------------------------------------------------------
# Chargement des données (mis en cache)
# ------------------------------------------------------------------
@st.cache_data(show_spinner="Chargement des données…")
def charger_analyse() -> pd.DataFrame:
    return pd.read_csv(ANALYSE)


@st.cache_data
def charger_predictions() -> pd.DataFrame | None:
    return pd.read_csv(PREDICTIONS) if PREDICTIONS.exists() else None


@st.cache_data
def charger_metriques() -> pd.DataFrame | None:
    return pd.read_csv(METRIQUES, index_col=0) if METRIQUES.exists() else None


@st.cache_data
def charger_attrition() -> pd.DataFrame | None:
    return pd.read_csv(ATTRITION) if ATTRITION.exists() else None


@st.cache_data(show_spinner="Calcul de la qualité par pays…")
def qualite_par_pays() -> pd.DataFrame | None:
    """Qualité du fichier nettoyé complet (avant tout filtre d'analyse)."""
    if not CLEAN.exists():
        return None
    brut = pd.read_csv(CLEAN, usecols=["country", "qc_flag", "yield"])
    groupes = brut.groupby("country")
    return pd.DataFrame({
        "lignes": groupes.size(),
        "% rendement manquant": groupes["yield"].agg(lambda s: s.isna().mean() * 100),
        "% lignes signalées (qc_flag ≠ 0)": groupes["qc_flag"].agg(lambda s: (s != 0).mean() * 100),
    }).sort_values("% rendement manquant", ascending=False)


# ------------------------------------------------------------------
# Carte : frontières, agrégation, figure
# ------------------------------------------------------------------
@st.cache_resource(show_spinner="Chargement des frontières…")
def charger_geo() -> tuple[dict | None, dict | None]:
    """Frontières des zones (clé fnid) et des pays (clé country_code), ou None si non préparées."""
    zones = json.loads(ZONES_GEO.read_text(encoding="utf-8")) if ZONES_GEO.exists() else None
    pays = json.loads(PAYS_GEO.read_text(encoding="utf-8")) if PAYS_GEO.exists() else None
    return zones, pays


def _plus_grand_morceau(geometrie: dict) -> list[list[float]]:
    """Contour extérieur du plus grand morceau d'une géométrie (ignore les îles lointaines pour le cadrage)."""
    if geometrie["type"] == "Polygon":
        return geometrie["coordinates"][0]
    contours = [polygone[0] for polygone in geometrie["coordinates"]]

    def etendue(contour: list[list[float]]) -> float:
        xs, ys = [p[0] for p in contour], [p[1] for p in contour]
        return (max(xs) - min(xs)) * (max(ys) - min(ys))

    return max(contours, key=etendue)


def emprise(geojson: dict, codes_pays: tuple[str, ...]) -> tuple[float, float, float, float] | None:
    """Rectangle (ouest, sud, est, nord) du plus grand morceau des entités dont le code pays est dans `codes_pays`."""
    xs, ys = [], []
    for entite in geojson["features"]:
        if entite["properties"].get("country_code") in codes_pays:
            for x, y in _plus_grand_morceau(entite["geometry"]):
                xs.append(x)
                ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def centre_et_zoom(bornes: tuple[float, float, float, float], largeur: int = 900, hauteur: int = 600):
    """Centre et niveau de zoom (cartes MapLibre, tuiles de 512 px) pour cadrer un rectangle."""
    ouest, sud, est, nord = bornes
    centre = {"lon": (ouest + est) / 2, "lat": (sud + nord) / 2}
    ecart_x, ecart_y = max(est - ouest, 0.2), max(nord - sud, 0.2)
    zoom_x = math.log2(360 * largeur / 512 / ecart_x)
    zoom_y = math.log2(360 * hauteur / 512 * math.cos(math.radians(centre["lat"])) / ecart_y)
    return centre, max(1.0, min(zoom_x, zoom_y) - 0.3)


def nom_zone(admin_1: str, admin_2) -> str:
    if pd.isna(admin_2) or admin_2 in ("", "Non spécifié"):
        return str(admin_1)
    return f"{admin_1}, {admin_2}"


def agreger_carte(donnees: pd.DataFrame, cle: str, indicateur: str, annee: int | None) -> pd.DataFrame:
    """Une ligne par pays (cle = country_code) ou par zone (cle = fnid), avec la valeur de l'indicateur."""
    if annee is not None:
        donnees = donnees[donnees["planting_year"] == annee]
    if donnees.empty:
        return pd.DataFrame(columns=["cle", "valeur", "lignes", "annees"])

    base = donnees.groupby(cle).agg(lignes=("yield", "size"), annees=("planting_year", "nunique"))
    if indicateur == RENDEMENT:
        base["valeur"] = donnees.groupby(cle)["yield"].median()
    elif indicateur in (PRODUCTION, SURFACE):
        colonne = "production" if indicateur == PRODUCTION else "area"
        par_an = donnees.groupby([cle, "planting_year"])[colonne].sum(min_count=1)
        base["valeur"] = par_an.groupby(level=0).mean()
    else:  # TENDANCE : pente de la médiane annuelle, en % de la médiane, pour au moins 8 années
        par_an = donnees.groupby([cle, "planting_year"])["yield"].median().reset_index()
        pentes = {}
        for identifiant, groupe in par_an.groupby(cle):
            if len(groupe) >= 8 and groupe["yield"].median() > 0:
                pente = np.polyfit(groupe["planting_year"], groupe["yield"], 1)[0]
                pentes[identifiant] = pente / groupe["yield"].median() * 100
        base["valeur"] = pd.Series(pentes)
    return base.dropna(subset=["valeur"]).reset_index().rename(columns={cle: "cle"})


def barre_de_couleur(indicateur: str, plage: tuple[float, float] | None) -> dict:
    barre = {"title": INDICATEURS[indicateur]["unite"]}
    if indicateur in (PRODUCTION, SURFACE) and plage:
        puissances = list(range(math.ceil(plage[0]), math.floor(plage[1]) + 1))
        if puissances:
            barre.update(tickvals=puissances, ticktext=[fr(10 ** k) for k in puissances])
    return barre


def figure_carte(donnees: pd.DataFrame, indicateur: str, geojson: dict | None, cle_geo: str,
                 bornes: tuple[float, float, float, float] | None, fond_en_ligne: bool = True) -> go.Figure:
    """Carte choroplèthe. Avec frontières : fond de carte zoomable ; sans : carte des pays seulement."""
    reglages = INDICATEURS[indicateur]
    echelle_log = indicateur in (PRODUCTION, SURFACE)  # valeurs très asymétriques : couleurs en log10
    donnees = donnees.assign(couleur=np.log10(donnees["valeur"].clip(lower=1)) if echelle_log else donnees["valeur"])
    bas, haut = donnees["couleur"].quantile(0.05), donnees["couleur"].quantile(0.95)
    if indicateur == TENDANCE:
        ecart = max(abs(bas), abs(haut)) or 1.0
        plage = (-ecart, ecart)
    else:
        plage = (bas, haut) if haut > bas else None
    format_valeur = f":,.{reglages['decimales']}f"
    survol = {"cle": False, "couleur": False, "valeur": format_valeur, "lignes": True, "annees": True}
    etiquettes = {"valeur": reglages["unite"], "lignes": "Lignes", "annees": "Années"}

    if geojson is None:
        donnees = donnees.assign(iso3=donnees["cle"].map(ISO3)).dropna(subset=["iso3"])
        fig = px.choropleth(donnees, locations="iso3", color="couleur", hover_name="nom", hover_data=survol,
                            scope="africa", color_continuous_scale=reglages["echelle"], range_color=plage,
                            labels=etiquettes)
        fig.update_geos(fitbounds="locations", showcountries=True, countrycolor="#c9d1cd")
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=600,
                          coloraxis_colorbar=barre_de_couleur(indicateur, plage))
        return fig

    presentes = set(donnees["cle"])
    geo = {"type": "FeatureCollection",
           "features": [e for e in geojson["features"] if e["properties"][cle_geo] in presentes]}
    fond = "carto-positron" if fond_en_ligne else "white-bg"
    construire, style = getattr(px, "choropleth_map", None), {"map_style": fond}
    if construire is None:  # anciennes versions de Plotly
        construire, style = px.choropleth_mapbox, {"mapbox_style": fond}
    centre, zoom = centre_et_zoom(bornes) if bornes else ({"lon": 15, "lat": 2}, 2.6)
    fig = construire(donnees, geojson=geo, locations="cle", featureidkey=f"properties.{cle_geo}",
                     color="couleur", hover_name="nom", hover_data=survol, labels=etiquettes,
                     color_continuous_scale=reglages["echelle"], range_color=plage, opacity=0.85,
                     center=centre, zoom=zoom, **style)
    fig.update_traces(marker_line_width=0.4, marker_line_color="#ffffff")
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=620,
                      coloraxis_colorbar=barre_de_couleur(indicateur, plage))
    return fig


# ------------------------------------------------------------------
# Données et filtres
# ------------------------------------------------------------------
if not ANALYSE.exists():
    st.title("AGRiPULSE")
    st.error(f"Fichier introuvable : {ANALYSE.name}")
    st.markdown(
        "Génère-le dans cet ordre :\n"
        "1. `python src/data/main.py`\n"
        "2. exécute `notebooks/02_eda_v2.ipynb` (il écrit `data/processed/crops_analysis.csv`)\n"
    )
    st.stop()

df = charger_analyse()
manquantes = [c for c in COLONNES_REQUISES if c not in df.columns]
if manquantes:
    st.error(f"Colonnes absentes de {ANALYSE.name} : {', '.join(manquantes)}. Relance le notebook 02.")
    st.stop()

st.sidebar.title("AGRiPULSE")
st.sidebar.caption("Rendements agricoles en Afrique subsaharienne (HarvestStat Africa)")
st.sidebar.header("Filtres")

regions = sorted(df["region"].dropna().unique())
regions_choisies = st.sidebar.multiselect("Région", regions, default=regions)

pays_disponibles = sorted(df.loc[df["region"].isin(regions_choisies), "country"].unique())
pays_choisis = st.sidebar.multiselect("Pays", pays_disponibles, default=pays_disponibles)

famille = st.sidebar.selectbox("Famille de cultures", FAMILLES, index=0,
                               help="Les rendements ne se comparent qu'à l'intérieur d'une famille.")
cultures_famille = df.loc[df["famille"] == famille, "product"].value_counts().index.tolist()
options_cultures = [TOUTES] + cultures_famille
culture = st.sidebar.selectbox("Culture", options_cultures, index=1 if cultures_famille else 0)

annee_min_data, annee_max_data = int(df["planting_year"].min()), int(df["planting_year"].max())
periode = st.sidebar.slider("Période (année de semis)", annee_min_data, annee_max_data,
                            (max(annee_min_data, 1980), min(annee_max_data, 2022)))

st.sidebar.divider()
st.sidebar.caption(
    "Source : Lee et al. (2025), HarvestStat Africa, Scientific Data. "
    "https://doi.org/10.1038/s41597-025-05001-z"
)

masque = (
    df["region"].isin(regions_choisies)
    & df["country"].isin(pays_choisis)
    & (df["famille"] == famille)
    & df["planting_year"].between(*periode)
)
if culture != TOUTES:
    masque &= df["product"] == culture
d = df[masque]

# ------------------------------------------------------------------
# En-tête
# ------------------------------------------------------------------
st.title("AGRiPULSE")
objet = culture if culture != TOUTES else f"{famille.lower()} (toutes cultures)"
st.markdown(f"Rendements en tonnes par hectare : **{objet}**, années de semis {periode[0]} à {periode[1]}.")

if famille == "Autres":
    st.info("La famille « Autres » mélange des cultures aux rendements très différents (coton, café, légumes, "
            "canne à sucre…). Choisis une culture précise pour des chiffres interprétables.")
if culture == TOUTES and famille in ("Céréales", "Légumineuses & oléagineux", "Racines & tubercules"):
    st.caption("Plusieurs cultures de la même famille sont regroupées : les médianes mélangent leurs niveaux.")

if d.empty:
    st.warning("Aucune ligne ne correspond à ces filtres. Élargis la période, la région ou la culture.")
    st.stop()

onglet_carte, onglet_vue, onglet_tendances, onglet_qualite, onglet_modele = st.tabs(
    ["Carte", "Vue d'ensemble", "Tendances", "Qualité et couverture", "Modèle de prévision"])

# ------------------------------------------------------------------
# Onglet : carte
# ------------------------------------------------------------------
with onglet_carte:
    zones_geo, pays_geo = charger_geo()
    pays_presents = sorted(d["country"].unique())

    colonne_niveau, colonne_indicateur, colonne_zoom = st.columns([1.1, 1.3, 1.1])
    niveau = colonne_niveau.radio("Niveau", ["Pays", "Zones administratives"], horizontal=True)
    indicateur = colonne_indicateur.selectbox("Indicateur", list(INDICATEURS))
    zoom_pays = colonne_zoom.selectbox("Zoom sur", [NOM_TOUTE_LA_ZONE] + pays_presents)

    colonne_annee, colonne_fond = st.columns([2, 1])
    annee = None
    with colonne_annee:
        if indicateur == TENDANCE:
            st.caption("L'évolution est calculée sur toute la période choisie, pour les entités qui ont au moins "
                       "8 années.")
        elif periode[0] < periode[1] and st.checkbox("Afficher une seule année", value=False):
            annee = st.slider("Année de semis", periode[0], periode[1], periode[1], key="annee_carte")
    fond_en_ligne = colonne_fond.toggle("Fond de carte en ligne", value=True,
                                        help="Désactive-le si la carte reste blanche (pas d'accès à internet).")

    niveau_zones = niveau == "Zones administratives"
    if niveau_zones and zones_geo is None:
        st.info("Les frontières des zones ne sont pas préparées : lance `python src/data/prepare_geo.py`. "
                "La carte par pays est affichée à la place.")
        niveau_zones = False
    cle = "fnid" if niveau_zones else "country_code"
    geojson = zones_geo if niveau_zones else pays_geo

    donnees_carte = agreger_carte(d, cle, indicateur, annee)
    if donnees_carte.empty:
        st.info("Aucune donnée pour cet indicateur avec ces filtres.")
    else:
        if niveau_zones:
            repere = d.drop_duplicates("fnid").set_index("fnid")
            donnees_carte["pays"] = donnees_carte["cle"].map(repere["country"])
            donnees_carte["nom"] = [
                f"{nom_zone(repere.at[c, 'admin_1'], repere.at[c, 'admin_2'])} ({repere.at[c, 'country']})"
                for c in donnees_carte["cle"]]
        else:
            repere = d.drop_duplicates("country_code").set_index("country_code")
            donnees_carte["pays"] = donnees_carte["cle"].map(repere["country"])
            donnees_carte["nom"] = donnees_carte["pays"]

        codes_zoom = tuple(d.loc[d["country"] == zoom_pays, "country_code"].unique()) \
            if zoom_pays != NOM_TOUTE_LA_ZONE else tuple(d["country_code"].unique())
        source_bornes = pays_geo or zones_geo
        bornes = emprise(source_bornes, codes_zoom) if source_bornes else None

        afficher_graphique(figure_carte(donnees_carte, indicateur, geojson, cle, bornes, fond_en_ligne))
        if geojson is None:
            st.caption("Frontières non préparées : carte par pays sans zoom. Lance `python src/data/prepare_geo.py` "
                       "pour zoomer et afficher les zones.")
        st.caption("Les couleurs couvrent de 5 % à 95 % des valeurs, pour que quelques valeurs extrêmes n'écrasent "
                   "pas la carte" + (" ; pour la production et la surface, l'échelle est logarithmique (chaque palier "
                                     "multiplie par 10)" if indicateur in (PRODUCTION, SURFACE) else "")
                   + ". Les zones sans données restent transparentes.")
        if indicateur in (PRODUCTION, SURFACE):
            part_multiple = d.groupby(["fnid", "product", "season_name", "planting_year"]).size().gt(1).mean()
            st.caption(f"Somme des lignes déclarées, moyennée sur les années. {fr(part_multiple * 100, 1)} % des "
                       "combinaisons zone, culture, saison et année ont plusieurs lignes (systèmes de production) : "
                       "si une même récolte est déclarée au total et par système, la somme la compte deux fois. "
                       "Le nombre de zones qui déclarent varie aussi d'une année à l'autre.")
        if indicateur == TENDANCE:
            st.caption("Pente de la médiane annuelle, en % de la médiane. Descriptif : aucun test statistique.")

        st.subheader("Classement")
        classement_carte = donnees_carte if zoom_pays == NOM_TOUTE_LA_ZONE else \
            donnees_carte[donnees_carte["pays"] == zoom_pays]
        classement_carte = classement_carte.sort_values("valeur", ascending=False)
        decimales = INDICATEURS[indicateur]["decimales"]
        tableau_carte = classement_carte[["nom", "valeur", "lignes", "annees"]].rename(
            columns={"nom": "Entité", "valeur": f"{indicateur}", "lignes": "Lignes", "annees": "Années"})
        colonne_haut, colonne_bas = st.columns(2)
        with colonne_haut:
            st.markdown("**Les plus élevés**")
            afficher_tableau(tableau_carte.head(10).round(decimales), hide_index=True)
        with colonne_bas:
            st.markdown("**Les plus faibles**")
            afficher_tableau(tableau_carte.tail(10).iloc[::-1].round(decimales), hide_index=True)
        st.download_button("Télécharger le classement (CSV)", tableau_carte.to_csv(index=False).encode("utf-8"),
                           file_name="classement_carte.csv", mime="text/csv")

    st.subheader("Évolution dans le temps")
    pays_defaut = pays_presents.index(zoom_pays) if zoom_pays in pays_presents else 0
    pays_evolution = st.selectbox("Pays (évolution)", pays_presents, index=pays_defaut)
    zones_du_pays = (d[d["country"] == pays_evolution].drop_duplicates("fnid")
                     .sort_values(["admin_1", "admin_2"]))
    options_zones = {"Tout le pays": None}
    for ligne in zones_du_pays.itertuples():
        options_zones[f"{nom_zone(ligne.admin_1, ligne.admin_2)} [{ligne.fnid}]"] = ligne.fnid
    zone_choisie = st.selectbox("Zone (évolution)", list(options_zones))

    portee = d[d["country"] == pays_evolution]
    if options_zones[zone_choisie] is not None:
        portee = portee[portee["fnid"] == options_zones[zone_choisie]]
    par_annee = portee.groupby("planting_year").agg(
        rendement=("yield", "median"), production=("production", lambda s: s.sum(min_count=1)),
        zones=("fnid", "nunique"), lignes=("yield", "size")).reset_index()

    graphe_rendement, graphe_production = st.columns(2)
    with graphe_rendement:
        fig = px.line(par_annee, x="planting_year", y="rendement", markers=True,
                      hover_data={"zones": True, "lignes": True},
                      labels={"planting_year": "Année de semis", "rendement": "Rendement médian (t/ha)",
                              "zones": "Zones", "lignes": "Lignes"},
                      title="Rendement médian")
        fig.update_traces(line_color=COULEUR_PRINCIPALE)
        afficher_graphique(mise_en_forme(fig, 340))
    with graphe_production:
        fig = px.bar(par_annee, x="planting_year", y="production", hover_data={"zones": True, "lignes": True},
                     labels={"planting_year": "Année de semis", "production": "Production (t)",
                             "zones": "Zones", "lignes": "Lignes"},
                     title="Production déclarée (somme des lignes)")
        fig.update_traces(marker_color="#c9822b")
        afficher_graphique(mise_en_forme(fig, 340))
    st.caption("Le total de production d'un pays dépend du nombre de zones qui déclarent chaque année "
               "(survole les barres) : une baisse peut venir d'un arrêt de déclaration, pas d'une baisse réelle.")

# ------------------------------------------------------------------
# Onglet 1 : vue d'ensemble
# ------------------------------------------------------------------
with onglet_vue:
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Lignes", fr(len(d)))
    k2.metric("Pays", fr(d["country"].nunique()))
    k3.metric("Zones (admin_1)", fr(d.groupby(["country", "admin_1"]).ngroups))
    k4.metric("Rendement médian", f"{fr(d['yield'].median(), 2)} t/ha")
    k5.metric("Écart interquartile", f"{fr(q25(d['yield']), 2)} à {fr(q75(d['yield']), 2)}")
    st.caption("La médiane et l'écart interquartile (25 % à 75 % des lignes) résistent mieux que la moyenne "
               "aux valeurs extrêmes.")

    st.subheader("Rendement par pays")
    minimum = st.slider("Nombre minimal de lignes par pays", 1, 300, 30,
                        help="Un pays avec peu de lignes donne une médiane peu fiable.")
    par_pays = (d.groupby(["region", "country"])["yield"]
                .agg(lignes="count", mediane="median", q25=q25, q75=q75).reset_index())
    classement = par_pays[par_pays["lignes"] >= minimum].sort_values("mediane")

    if classement.empty:
        st.info("Aucun pays n'atteint ce nombre de lignes. Baisse le minimum.")
    else:
        colonne_gauche, colonne_droite = st.columns(2)
        with colonne_gauche:
            fig = px.bar(classement, x="mediane", y="country", color="region", orientation="h",
                         color_discrete_map=COULEURS_REGION,
                         hover_data={"lignes": True, "q25": ":.2f", "q75": ":.2f", "region": False},
                         labels={"mediane": "Rendement médian (t/ha)", "country": "", "lignes": "Lignes",
                                 "q25": "25 %", "q75": "75 %"},
                         title="Médiane par pays")
            afficher_graphique(mise_en_forme(fig, max(320, 24 * len(classement) + 90)))
        with colonne_droite:
            echelle_log = st.checkbox("Échelle logarithmique", value=False,
                                      help="Utile quand les rendements s'étalent sur plusieurs ordres de grandeur.")
            ordre = classement.sort_values("mediane", ascending=False)["country"].tolist()
            quantiles = (d[d["country"].isin(ordre)].groupby(["region", "country"])["yield"]
                         .quantile([0.05, 0.25, 0.5, 0.75, 0.95]).unstack().reset_index())
            quantiles.columns = ["region", "country", "p05", "p25", "p50", "p75", "p95"]
            fig = go.Figure()
            for nom_region, bloc in quantiles.groupby("region"):
                fig.add_trace(go.Box(
                    x=bloc["country"], q1=bloc["p25"], median=bloc["p50"], q3=bloc["p75"],
                    lowerfence=bloc["p05"], upperfence=bloc["p95"], name=nom_region,
                    marker_color=COULEURS_REGION.get(nom_region, COULEUR_PRINCIPALE)))
            fig.update_xaxes(categoryorder="array", categoryarray=ordre, tickangle=-60)
            fig.update_yaxes(title="Rendement (t/ha)", type="log" if echelle_log else "linear")
            fig.update_layout(title="Dispersion par pays")
            afficher_graphique(mise_en_forme(fig, 420))
            st.caption("Boîte : 25 % à 75 % des lignes, trait : médiane, moustaches : 5 % à 95 %.")

        st.download_button("Télécharger le tableau par pays (CSV)",
                           classement.sort_values("mediane", ascending=False).to_csv(index=False).encode("utf-8"),
                           file_name="rendement_par_pays.csv", mime="text/csv")

        st.subheader("Écarts entre zones d'un même pays")
        pays_zone = st.selectbox("Pays", classement.sort_values("lignes", ascending=False)["country"].tolist())
        zones = (d[d["country"] == pays_zone].groupby("admin_1")["yield"]
                 .agg(lignes="count", mediane="median", q25=q25, q75=q75).reset_index())
        zones = zones[zones["lignes"] >= 5].sort_values("mediane")
        if len(zones) < 2:
            st.info("Moins de deux zones ont au moins 5 lignes dans ce pays.")
        else:
            rapport = zones["mediane"].max() / zones["mediane"].min()
            st.markdown(f"La meilleure zone (**{zones.iloc[-1]['admin_1']}**) rend **{fr(rapport, 1)} fois** plus "
                        f"que la moins bonne (**{zones.iloc[0]['admin_1']}**).")
            fig = px.bar(zones.tail(30), x="mediane", y="admin_1", orientation="h",
                         hover_data={"lignes": True, "q25": ":.2f", "q75": ":.2f"},
                         labels={"mediane": "Rendement médian (t/ha)", "admin_1": "", "lignes": "Lignes",
                                 "q25": "25 %", "q75": "75 %"},
                         title=f"Médiane par zone : {pays_zone} (30 meilleures zones au plus)")
            fig.update_traces(marker_color=COULEUR_PRINCIPALE)
            afficher_graphique(mise_en_forme(fig, max(320, 22 * min(len(zones), 30) + 90)))

# ------------------------------------------------------------------
# Onglet 2 : tendances
# ------------------------------------------------------------------
with onglet_tendances:
    st.markdown("Une courbe « tous pays confondus » mélange l'évolution réelle et le **changement de pays "
                "présents** d'une année à l'autre. Le panel ne garde que les pays suivis sur la plus grande "
                "partie de la période.")

    n_annees = periode[1] - periode[0] + 1
    par_pays_annee = d.groupby(["country", "planting_year"])["yield"].median().reset_index()
    couverture = par_pays_annee.groupby("country")["planting_year"].nunique() / n_annees

    seuil_panel = st.slider("Couverture minimale pour entrer dans le panel (% des années)", 10, 100, 50, step=5) / 100
    pays_panel = couverture[couverture >= seuil_panel].index

    if len(pays_panel) == 0:
        st.info("Aucun pays n'atteint cette couverture sur la période. Baisse le seuil ou élargis la période.")
    else:
        panel = (par_pays_annee[par_pays_annee["country"].isin(pays_panel)]
                 .groupby("planting_year")["yield"].median())
        toutes_lignes = d.groupby("planting_year")["yield"].median()
        fig = go.Figure()
        fig.add_scatter(x=panel.index, y=panel.values, mode="lines+markers", line=dict(width=3, color=COULEUR_PRINCIPALE),
                        name=f"Médiane du panel ({len(pays_panel)} pays)")
        fig.add_scatter(x=toutes_lignes.index, y=toutes_lignes.values, mode="lines",
                        line=dict(width=2, dash="dash", color="#b23a48"), name="Médiane de toutes les lignes")
        fig.update_layout(title="Rendement médian par année", xaxis_title="Année de semis",
                          yaxis_title="Rendement (t/ha)")
        afficher_graphique(mise_en_forme(fig, 400))
        st.caption("Plus les deux courbes s'écartent, plus l'évolution des pays présents pèse sur la tendance.")

    st.subheader("Pays par pays")
    pays_par_lignes = d["country"].value_counts().index.tolist()
    pays_courbes = st.multiselect("Pays à tracer", sorted(pays_par_lignes), default=sorted(pays_par_lignes[:6]))
    if pays_courbes:
        fig = px.line(par_pays_annee[par_pays_annee["country"].isin(pays_courbes)], x="planting_year", y="yield",
                      color="country", markers=True,
                      labels={"planting_year": "Année de semis", "yield": "Rendement médian (t/ha)", "country": ""})
        afficher_graphique(mise_en_forme(fig, 400))

    colonne_a, colonne_b = st.columns(2)
    with colonne_a:
        st.subheader("Évolution par pays")
        lignes_pente = []
        for pays, groupe in par_pays_annee.groupby("country"):
            if len(groupe) < 10:
                continue
            pente = np.polyfit(groupe["planting_year"], groupe["yield"], 1)[0]
            mediane = groupe["yield"].median()
            lignes_pente.append({"pays": pays, "années": len(groupe), "médiane (t/ha)": mediane,
                                 "pente (t/ha par an)": pente, "pente (% par an)": pente / mediane * 100})
        if lignes_pente:
            afficher_tableau(pd.DataFrame(lignes_pente).sort_values("pente (% par an)", ascending=False)
                             .round(3).set_index("pays"))
            st.caption("Régression linéaire sur les médianes annuelles, pour les pays avec au moins 10 années. "
                       "Descriptif seulement : aucun test statistique.")
        else:
            st.info("Aucun pays n'a 10 années de données avec ces filtres.")
    with colonne_b:
        st.subheader("Pays présents par année")
        presents = d.groupby("planting_year")["country"].nunique().reset_index(name="pays")
        fig = px.bar(presents, x="planting_year", y="pays",
                     labels={"planting_year": "Année de semis", "pays": "Pays"})
        fig.update_traces(marker_color=COULEUR_PRINCIPALE)
        afficher_graphique(mise_en_forme(fig, 320))

# ------------------------------------------------------------------
# Onglet 3 : qualité et couverture
# ------------------------------------------------------------------
with onglet_qualite:
    st.subheader("Couverture : quels pays ont des données, et quand")
    annees = list(range(periode[0], periode[1] + 1))
    comptes = (d.pivot_table(index="country", columns="planting_year", values="yield", aggfunc="count")
               .reindex(columns=annees).fillna(0))
    presence = (comptes > 0).astype(int)
    part = (presence.mean(axis=1) * 100).sort_values(ascending=False)
    presence = presence.loc[part.index]

    fig = px.imshow(presence, aspect="auto", color_continuous_scale=[[0, "#edf1ef"], [1, COULEUR_PRINCIPALE]],
                    labels={"x": "Année de semis", "y": "", "color": "Présence"})
    fig.update_coloraxes(showscale=False)
    fig.update_layout(title="Années avec au moins un rendement valide")
    afficher_graphique(mise_en_forme(fig, max(300, 22 * len(presence) + 100)))
    afficher_tableau(part.round(1).rename("% d'années couvertes").to_frame())

    st.subheader("Combien de lignes sont écartées, et pourquoi")
    attrition = charger_attrition()
    if attrition is None:
        st.info("Exécute `notebooks/02_eda_v2.ipynb` : il écrit `reports/eda_attrition.csv`.")
    else:
        afficher_tableau(attrition)
        regles = attrition.iloc[1:]
        fig = px.bar(regles, x="lignes retirées", y="étape", orientation="h",
                     labels={"lignes retirées": "Lignes retirées", "étape": ""},
                     title="Lignes retirées à chaque étape (jeu complet)")
        fig.update_traces(marker_color="#b23a48")
        fig.update_yaxes(autorange="reversed")
        afficher_graphique(mise_en_forme(fig, 330))
        st.caption("Ce tableau porte sur tout le fichier, pas sur les filtres choisis. "
                   "La plus grande perte vient des rendements manquants, pas des règles de valeurs aberrantes.")

    st.subheader("Qualité du fichier nettoyé par pays")
    qualite = qualite_par_pays()
    if qualite is None:
        st.info("Ce tableau lit `data/processed/crops_clean.csv`, produit par `python src/data/main.py`.")
    else:
        afficher_tableau(qualite.round(1))
        st.caption("Calculé sur le fichier nettoyé complet, avant tout filtre d'analyse. "
                   "Un pays à 100 % de rendements manquants n'a pas de surface renseignée : seule sa production est utilisable.")

    with st.expander("Limites connues de la source"):
        st.markdown(
            "- Le contrôle qualité de la source (`qc_flag`) ne détecte pas toutes les erreurs : surfaces gonflées "
            "en RDC, rendements inférieurs à 0,001 t/ha, rendements de plusieurs centaines de t/ha.\n"
            "- Des valeurs sont probablement recopiées ou estimées (production identique à l'observation précédente, "
            "rendements égaux à 15 t/ha).\n"
            "- Les noms de saison et de système de production sont souvent propres à un pays.\n"
            "- Le nombre de pays déclarants varie beaucoup d'une année à l'autre : les totaux de surface et de "
            "production ne mesurent pas une croissance."
        )

# ------------------------------------------------------------------
# Onglet 4 : modèle de prévision
# ------------------------------------------------------------------
with onglet_modele:
    predictions = charger_predictions()
    metriques = charger_metriques()

    if predictions is None or metriques is None:
        st.info("Exécute `notebooks/03_modelisation.ipynb` : il écrit `data/processed/predictions_test.csv` "
                "et `reports/model_metrics.csv`.")
    else:
        st.markdown("Le modèle prévoit le rendement d'une série (zone, culture, saison, système) pour l'année "
                    "suivante à partir des années précédentes. Il est évalué sur 2018 à 2022, années que le "
                    "modèle n'a jamais vues.")

        if "LightGBM" in metriques.index and "Année précédente" in metriques.index:
            erreur = metriques.loc["LightGBM", "erreur typique (×)"]
            gain = metriques.loc["LightGBM", "gain vs année précédente"]
            m1, m2, m3 = st.columns(3)
            m1.metric("Erreur typique du modèle", f"× {fr(erreur, 2)}",
                      help="Un facteur de 1,31 signifie une erreur d'environ 30 % en plus ou en moins.")
            m2.metric("Gain sur « année précédente »", f"{fr(gain * 100, 1)} %")
            m3.metric("Lignes de test", fr(len(predictions)))

        st.subheader("Comparaison des méthodes")
        classement_modeles = metriques["écart log10 moyen"].sort_values(ascending=False)
        fig = px.bar(classement_modeles.reset_index(), x="écart log10 moyen", y="modèle", orientation="h",
                     labels={"écart log10 moyen": "Écart moyen (log10 du rendement), plus petit = meilleur",
                             "modèle": ""})
        fig.update_traces(marker_color=[COULEUR_PRINCIPALE if m == "LightGBM" else "#9aa5a0"
                                        for m in classement_modeles.index])
        afficher_graphique(mise_en_forme(fig, 300))
        afficher_tableau(metriques.round(3))

        st.subheader("Prévu contre observé, série par série")
        produits_famille = set(cultures_famille) if culture == TOUTES else {culture}
        sous_ensemble = predictions[predictions["region"].isin(regions_choisies)
                                    & predictions["country"].isin(pays_choisis)
                                    & predictions["product"].isin(produits_famille)].copy()
        if sous_ensemble.empty:
            st.info("Aucune ligne de test pour ces filtres (le test porte sur 2018 à 2022 et sur les pays "
                    "qui ont encore des données à cette période).")
        else:
            sous_ensemble["erreur_modele"] = (np.log10(sous_ensemble["yield"]) - np.log10(sous_ensemble["pred_lgbm"])).abs()
            sous_ensemble["erreur_annee_prec"] = (
                np.log10(sous_ensemble["yield"]) - np.log10(sous_ensemble["pred_annee_precedente"])).abs()
            comparables = sous_ensemble.dropna(subset=["erreur_annee_prec"])
            if len(comparables):
                e_m, e_p = comparables["erreur_modele"].mean(), comparables["erreur_annee_prec"].mean()
                st.markdown(f"Sur les **{fr(len(comparables))}** lignes de test de ces filtres : erreur du modèle "
                            f"**× {fr(10 ** e_m, 2)}**, erreur de « année précédente » **× {fr(10 ** e_p, 2)}**.")

            if len(comparables):
                st.markdown("**Où le modèle aide, où il n'aide pas** (pays avec au moins 30 lignes de test)")
                par_pays_test = comparables.groupby("country").agg(
                    lignes=("erreur_modele", "size"), erreur_modele=("erreur_modele", "mean"),
                    erreur_annee_prec=("erreur_annee_prec", "mean"))
                par_pays_test = par_pays_test[par_pays_test["lignes"] >= 30]
                if par_pays_test.empty:
                    st.caption("Aucun pays n'a assez de lignes de test avec ces filtres.")
                else:
                    tableau_pays = pd.DataFrame({
                        "lignes de test": par_pays_test["lignes"],
                        "erreur du modèle (×)": 10 ** par_pays_test["erreur_modele"],
                        "erreur année précédente (×)": 10 ** par_pays_test["erreur_annee_prec"],
                        "gain du modèle (%)": (1 - par_pays_test["erreur_modele"] / par_pays_test["erreur_annee_prec"]) * 100,
                    }).sort_values("gain du modèle (%)", ascending=False).round(2)
                    afficher_tableau(tableau_pays)
                    st.caption("Un gain négatif signifie que recopier l'année précédente fait mieux que le modèle.")

            pays_test = st.selectbox("Pays", sorted(sous_ensemble["country"].unique()), key="pays_test")
            serie = sous_ensemble[sous_ensemble["country"] == pays_test].copy()
            if culture == TOUTES:
                produit_test = st.selectbox("Culture", sorted(serie["product"].unique()), key="culture_test")
                serie = serie[serie["product"] == produit_test]
            serie["série"] = serie["admin_1"] + " | " + serie["season_name"] + " | " + serie["crop_production_system"]
            choix_serie = st.selectbox("Zone | saison | système", sorted(serie["série"].unique()), key="serie_test")
            courbe = serie[serie["série"] == choix_serie].sort_values("planting_year")

            fig = go.Figure()
            fig.add_scatter(x=courbe["planting_year"], y=courbe["yield"], mode="lines+markers", name="Observé",
                            line=dict(width=3, color="#1f2a24"))
            fig.add_scatter(x=courbe["planting_year"], y=courbe["pred_lgbm"], mode="lines+markers",
                            name="Modèle (LightGBM)", line=dict(color=COULEUR_PRINCIPALE))
            fig.add_scatter(x=courbe["planting_year"], y=courbe["pred_annee_precedente"], mode="lines+markers",
                            name="Année précédente", line=dict(color="#b23a48", dash="dash"))
            fig.update_layout(title=choix_serie, xaxis_title="Année de semis", yaxis_title="Rendement (t/ha)",
                              xaxis=dict(dtick=1))
            afficher_graphique(mise_en_forme(fig, 380))
            afficher_tableau(courbe[["planting_year", "yield", "pred_lgbm", "pred_annee_precedente"]]
                             .rename(columns={"planting_year": "année", "yield": "observé",
                                              "pred_lgbm": "modèle", "pred_annee_precedente": "année précédente"})
                             .round(3).set_index("année"))

        st.warning("Cette évaluation porte sur 2018 à 2022 : elle ne contient pas de prévision pour l'avenir. "
                   "Le modèle n'utilise aucune donnée de météo, d'intrants ou de prix, et le test ne couvre "
                   "qu'une quinzaine de pays. Il fait mieux que « année précédente » en moyenne, mais pas dans "
                   "tous les pays : voir le tableau par pays ci-dessus.")
