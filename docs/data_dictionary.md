# Dictionnaire de données — HarvestStat Africa (`hvstat_africa_data_v1.2.csv`)

Ce fichier décrit chaque variable du jeu de données brut et des colonnes dérivées ajoutées par notre pipeline (`clean_data.py`).

Source : [HarvestStat-Africa](https://github.com/HarvestStat/HarvestStat-Africa) (licence MIT) — statistiques agricoles subnationales harmonisées pour 33 pays d'Afrique subsaharienne, compilées à partir de FEWS NET et de la FAO.

## Colonnes brutes

| Variable | Type | Signification | Exemple |
|---|---|---|---|
| `fnid` | texte | Identifiant unique de l'unité géographique (défini par FEWS NET) | `AO2008A101` |
| `country` | texte | Nom du pays | `Angola` |
| `country_code` | texte | Code pays ISO 3166-1 alpha-2 | `AO` |
| `admin_1` | texte | Nom de l'unité administrative de niveau 1 (région/province) | `Bengo` |
| `admin_2` | texte | Nom de l'unité administrative de niveau 2 (district), si applicable — absent pour les pays suivis au niveau admin-1 seulement | `none` → `Non spécifié` après nettoyage |
| `product` | texte | Nom de la culture/produit agricole | `Banana` |
| `season_name` | texte | Nom de la saison de culture | `Main` |
| `planting_year` | entier | Année de début de plantation | `2007` |
| `planting_month` | entier | Mois de début de plantation | `10` |
| `harvest_year` | entier | Année de fin de récolte | `2008` |
| `harvest_month` | entier | Mois de fin de récolte | `4` |
| `crop_production_system` | texte | Système de production (irrigué, pluvial, etc.) | `All (PS)` |
| `qc_flag` | entier | Indicateur de contrôle qualité : `0` = aucun signalement, `1` = valeur aberrante (outlier), `2` = faible variance | `0` |
| `area` | décimal | Surface cultivée, en hectares (ha) | `1364.0` |
| `production` | décimal | Quantité produite, en tonnes métriques (mt) | `19588.0` |
| `yield` | décimal | Rendement, en tonnes métriques par hectare (mt/ha) | `14.36` |
| `region` | Région africaine (Ouest, Est, centrale, australe), dérivée du pays. Ajoutée à l'analyse. |
| `qc_flag` (usage) | 0 = utilisé dans les analyses ; 1 et 2 exclus des analyses de rendement. |
> ⚠️ Note officielle du fournisseur : les variables de calendrier cultural (`planting_year`, `planting_month`, `harvest_year`, `harvest_month`) servent à distinguer les systèmes multi-saisons et les saisons à cheval sur deux années civiles — elles ne représentent **pas** la phénologie réelle de la culture (dates exactes de semis/récolte sur le terrain).

## Colonnes dérivées (ajoutées par `clean_data.py`)

| Variable | Type | Signification | Calcul |
|---|---|---|---|
| `rendement_calc` | décimal | Rendement recalculé à partir de `production` et `area`, pour fiabiliser `yield` | `production / area` (⇒ `NaN` si `area = 0`, pas de division par zéro) |
| `cycle_jours` | entier | Durée approximative du cycle cultural, en jours | `((harvest_year - planting_year) * 12 + (harvest_month - planting_month)) * 30` |

## Clé d'unicité des lignes

`fnid` **n'est pas** une clé unique de ligne — c'est un identifiant de zone géographique, répété sur plusieurs lignes (une par culture/saison/année). La clé unique réelle est la combinaison :

```
fnid + product + season_name + planting_year + crop_production_system
```

Vérifié sur les 217 487 lignes du jeu v1.2 : **0 doublon** sur cette clé composite.

## Volumétrie (v1.2, au moment de l'écriture de ce document)

| | Valeur |
|---|---|
| Lignes | 217 487 |
| Colonnes (brutes) | 16 |
| Pays couverts | 33 |
| % manquant — `yield` | 7,46 % |
| % manquant — `area` | 5,75 % |
| % manquant — `production` | 1,66 % |
