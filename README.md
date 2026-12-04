# 🌍 3C Data : AGRiPULSE

**3C Data** : *Collaboration, Comparaison, Croissance (Côte d'Ivoire, Continent, Commerce)*.
Plateforme d'analyse par data science pour produire des insights actionnables.

**AGRiPULSE** est le premier module : l'exploration et la visualisation des **rendements agricoles en Afrique subsaharienne**, à partir des statistiques harmonisées HarvestStat Africa. L'analyse est organisée par **grandes régions** (Afrique de l'Ouest, de l'Est, centrale, australe), selon la couverture réelle des données.

> La Côte d'Ivoire est absente du jeu de données HarvestStat : le projet porte donc sur le continent, par régions et par pays disponibles.
---
## 🚀 Dashboard interactif

Découvrez AGRiPULSE à travers notre tableau de bord interactif :

[![Ouvrir le dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://agripulse13.streamlit.app/)
---

## 🎯 Objectifs

1. Construire un **pipeline de données reproductible** (téléchargement, diagnostic qualité, nettoyage).
2. Réaliser une **analyse exploratoire (EDA)** : moyennes, médianes, variances, tendances, comparaisons entre régions, pays et cultures.
3. Évaluer un **modèle de prévision à un an** du rendement (LightGBM) face à des baselines simples, avec une validation temporelle, et décider s'il est utile.
4. Présenter les résultats dans un **dashboard Streamlit** interactif.
---

## 📊 Données

- **Source** : HarvestStat Africa v1.2, statistiques de cultures infranationales harmonisées pour l'Afrique subsaharienne, construites à partir du FEWS NET Data Warehouse (USAID) et d'autres sources officielles.
- **Dépôt officiel** : https://github.com/HarvestStat/HarvestStat-Africa
- **Dataset** : https://doi.org/10.5061/dryad.vq83bk42w
- **Fichier utilisé** : `hvstat_africa_data_v1.2.csv` (217 487 lignes, 16 colonnes, ≈ 25 Mo).
- **Couverture** : 33 pays, 92 cultures, 419 unités `admin_1`, 1 041 zones `fnid`, de 1960 à 2025. Elle est très inégale : les années 1960-1979 sont peu fournies, et le Bénin (14,58 %), le Niger (8,05 %) et le Burkina Faso (7,97 %) concentrent à eux seuls plus de 30 % des lignes.

| Colonne | Description |
|---|---|
| `fnid` | Identifiant FEWS NET de l'unité géographique (non unique seul) |
| `country`, `country_code` | Pays (code ISO 3166-1 alpha-2) |
| `admin_1`, `admin_2` | Subdivisions administratives |
| `product` | Culture |
| `season_name` | Saison agricole |
| `planting_year`, `planting_month` | Début des semis |
| `harvest_year`, `harvest_month` | Fin de la récolte |
| `crop_production_system` | Système de production (irrigué, pluvial...) |
| `qc_flag` | Contrôle qualité : 0 = aucun problème, 1 = outlier, 2 = faible variance |
| `area` | Surface cultivée (hectares) |
| `production` | Production (tonnes) |
| `yield` | Rendement (tonnes/hectare) |

**Colonnes dérivées** : `rendement_calc` (production / surface) et `cycle_jours` (durée du cycle) au nettoyage ; `region` (région africaine) et `famille` (famille de cultures) pendant l'EDA.

**Clé unique** : `fnid` + `product` + `season_name` + `planting_year` + `crop_production_system`.

**Valeurs manquantes** : `yield` 7,46 %, `area` 5,75 %, `production` 1,66 %.

> Les données ne sont **pas versionnées** dans ce dépôt : elles sont téléchargées par le script `download_data.py`.

---

## 🧱 Structure du projet

```
3C-Data-/
├── data/
│   ├── raw/               # CSV brut (non versionné)
│   └── processed/         # crops_clean.csv, crops_analysis.csv, predictions_test.csv (non versionnés)
├── models/                # lgbm_rendement.joblib (modèle de prévision)
├── src/data/
│   ├── download_data.py   # téléchargement (GitHub, secours Dryad)
│   ├── load_data.py       # chargement + diagnostic qualité
│   ├── clean_data.py      # nettoyage + colonnes dérivées
│   ├── notify_discord.py  # notifications Discord
│   ├── prepare_geo.py     # frontières pour la carte (optionnel)
│   └── main.py            # pipeline complet
├── notebooks/             # 01_cleaning, 02_eda_v2, 03_modelisation
├── tests/                 # tests unitaires (pytest)
├── reports/               # rapports qualité, attrition, métriques du modèle
├── dashboards/            # application Streamlit
├── docs/                  # dictionnaire de données
├── recap_pipeline.md      # récapitulatif du pipeline
├── requirements.txt
└── README.md
```

---

## ⚙️ Pipeline de données

Une seule commande reconstruit tout :

```bash
python src/data/main.py
```

1. **Téléchargement** du CSV brut (GitHub, avec bascule automatique sur Dryad en cas d'échec).
2. **Diagnostic qualité** : % de valeurs manquantes, doublons sur la clé composite, valeurs `none` ; rapport `.txt` horodaté dans `reports/`.
3. **Nettoyage** : suppression des colonnes vides, normalisation des textes (`none` → `Non spécifié`), forçage des types numériques, déduplication, colonnes dérivées.
4. **Sauvegarde** dans `data/processed/crops_clean.csv`.

Option : `--force` pour retélécharger le fichier brut.

---

## 🔔 Notifications Discord

Le pipeline envoie sur un canal Discord, via un **webhook**, des alertes de démarrage, de succès et d'échec, ainsi que le rapport qualité en pièce jointe. C'est optionnel : sans configuration, les scripts fonctionnent normalement.

1. Discord : Paramètres du serveur → Intégrations → Webhooks → Nouveau webhook → copier l'URL.
2. Créer un fichier `.env` à la racine :
   ```
   DISCORD_WEBHOOK_URL=ton_url_de_webhook
   ```
3. Vérifier que `.env` est dans `.gitignore`. **Ne jamais publier l'URL du webhook.**

---

## 🛠️ Technologies

| Usage | Outils |
|---|---|
| Langage | Python 3.12 |
| Manipulation de données | pandas, NumPy |
| Téléchargement / HTTP | requests |
| Configuration | python-dotenv |
| Notifications | Discord (webhook) |
| Analyse exploratoire | Jupyter Notebook, matplotlib, seaborn |
| Visualisation interactive | Plotly |
| Dashboard | Streamlit |
| Machine learning (si retenu) | scikit-learn, LightGBM |
| Tests | pytest |
| Versionnement | Git, GitHub |
| Machine learning | scikit-learn, LightGBM, joblib |
| Cartographie | Plotly (cartes), geopandas + pyogrio (préparation des frontières) |
---

## 🚀 Installation et lancement

```bash
git clone https://github.com/kalipaulo/3C-Data-.git
cd 3C-Data-
python -m venv .venv
.venv\Scripts\activate        # Windows (Linux/Mac : source .venv/bin/activate)
pip install -r requirements.txt
pip install geopandas pyogrio        # uniquement pour préparer la carte

python src/data/main.py              # télécharge, diagnostique, nettoie
# Exécute les notebooks 02_eda_v2 puis 03_modelisation (Run All dans VS Code, ou :)
jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda_v2.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_modelisation.ipynb
python src/data/prepare_geo.py       # frontières pour la carte par zones
streamlit run dashboards/app.py      # lance le dashboard
```
---

## 🔍 Premiers constats de l'EDA

- **Couverture inégale** : l'Afrique de l'Ouest est très bien représentée (Bénin, Niger, Burkina Faso, Sénégal, Nigeria). Les cultures dominantes sont le maïs (11,85 %), le sorgho (8,68 %), le mil (6,61 %), l'arachide en coque (6,49 %) et le riz (5,95 %).
- **Complétude très variable** : `yield` est presque complet au Bénin (0,15 % de manquants), en Éthiopie, en Afrique du Sud et au Niger, mais manquant à 100 % en Guinée, 91 % en Sierra Leone, 78 % au Burundi et 67 % en RDC.
- **Cohérence** : `yield` est identique à `production / area` (écart médian 0 %).
- **Contrôle qualité** : 98,51 % des lignes ont `qc_flag = 0`, 1,18 % une faible variance (surtout Ghana, Madagascar, Nigeria) et 0,32 % sont des outliers.

---

## 🗺️ Roadmap

- [x] **Phase 1 : Pipeline de données** : téléchargement, diagnostic qualité, nettoyage, tests unitaires, notifications Discord
- [x] **Phase 2 : EDA** : qualité, valeurs aberrantes, distributions, tendances, comparaisons par région et par pays, couverture, faisabilité d'un modèle
- [x] **Phase 3 : Modélisation** : baselines, Ridge et LightGBM, validation temporelle ; LightGBM retenu (gain de 8,8 % sur « année précédente »)
- [x] **Phase 4 : Dashboard Streamlit** *(en cours)* : filtres région / pays / culture / période, indicateurs clés, tendances, couverture, qualité des données, prévision

## 🤖 Modélisation

**Tâche** : prévoir le rendement d'une série (zone × culture × saison × système) pour l'année suivante, à partir des observations précédentes. Périmètre : céréales et légumineuses & oléagineux, 1980–2022 (127 906 lignes, 11 148 séries).

**Validation** : découpage temporel (apprentissage avant 2015, validation 2015–2017, test 2018–2022 évalué une seule fois) et contrôle automatique anti-fuite d'information.

| Modèle | Écart log10 moyen | Erreur typique |
|---|---|---|
| Médiane par culture | 0,259 | × 1,82 |
| Médiane pays × culture | 0,191 | × 1,55 |
| Médiane zone × culture | 0,177 | × 1,50 |
| Année précédente | 0,129 | × 1,34 |
| Moyenne des 3 dernières observations | 0,127 | × 1,34 |
| **LightGBM** | **0,117** | **× 1,31** |

LightGBM réduit l'erreur de 8,8 % par rapport à « année précédente » (intervalle à 95 % : +7,3 % à +10,1 %) et de 7,6 % par rapport à la moyenne des 3 dernières observations (+6,5 % à +8,6 %). Il fait mieux sur 8 des 10 cultures principales et sur la plupart des pays testés, mais moins bien au Nigeria, en Éthiopie et au Mozambique. Le gain est réel mais modeste : sans données météo, l'essentiel des variations d'une année à l'autre reste inexpliqué.

Notebook : `notebooks/03_modelisation.ipynb`.

### Pistes envisagées

- Prévision pour l'année à venir (variables d'historique pour l'année suivante), avec intervalle d'incertitude.
- Carte de l'erreur de prévision par zone, pour voir où le modèle aide et où il n'aide pas.
- Détection des anomalies et des valeurs recopiées ou estimées.
- Intégration de données climatiques ou économiques.

---

## 🧪 Choix méthodologiques

**Valeurs manquantes**
- `yield` est manquant sur 7,46 % des lignes, `area` sur 5,75 %, `production` sur 1,66 %. Le manque est concentré sur quelques pays (Guinée 100 %, Sierra Leone 91 %, Burundi 78 %, RDC 67 %).
- Aucune imputation : `yield` est cohérent avec `production / area` (écart médian 0 %), mais les 110 lignes où `yield` manque alors que `area` et `production` sont renseignés ont `area = 0`, donc rien n'est récupérable.

**Lignes exclues des analyses de rendement**
- Seules les lignes avec `qc_flag = 0` et `yield` renseigné sont utilisées, après trois filtres : surface ≤ 10 millions d'ha ; rendement compris entre 0,05 et 15 t/ha pour les céréales et légumineuses (0,01 à 150 t/ha pour les autres cultures) ; années de semis 1980–2022. Le contrôle qualité de la source ne détecte pas ces erreurs (surfaces gonflées en RDC, rendements inférieurs à 0,001 t/ha, rendements de plusieurs centaines de t/ha). Le détail des lignes retirées par règle est dans `reports/eda_attrition.csv`.
- Les lignes `qc_flag = 1` (outliers, 0,32 %) faussent moyennes et variances. Les lignes `qc_flag = 2` (faible variance, 1,18 %) peuvent contenir des valeurs répétées ou estimées.
- Ce filtre pénalise surtout le Ghana (≈ 21 % de ses lignes en faible variance), Madagascar et le Nigeria.
- Les données ne sont jamais supprimées dans le pipeline : le filtre s'applique dans le notebook et le dashboard, et l'onglet Qualité montre les lignes exclues.

**Régions**
- La colonne `region` (Afrique de l'Ouest, de l'Est, centrale, australe) est dérivée du pays. La région Est regroupe des contextes très différents (Éthiopie, Somalie, Zambie, Malawi) ; le Soudan y est rangé par choix.
**Familles de cultures**
- Les cultures sont regroupées à la main en quatre familles : céréales, légumineuses & oléagineux, racines & tubercules, autres. Les rendements ne se comparent qu'à l'intérieur d'une famille (céréales et légumineuses autour de 1 t/ha, racines et tubercules autour de 10 t/ha). La famille « Autres » reste mélangée (coton, café, légumes, fruits, canne à sucre).
---

## ⚠️ Limites connues

- La Côte d'Ivoire n'est pas présente dans le jeu de données.
- Valeurs manquantes sur `yield`, `area` et `production`, très concentrées sur certains pays.
- Couverture temporelle et géographique inégale : certaines régions et périodes sont peu représentées.
- Les rendements de cultures différentes ne sont pas comparables entre eux.
- Séries parfois courtes par zone, ce qui limite la prévision temporelle.
- Le modèle de prévision n'utilise aucune donnée météo, d'intrants ou de prix, et son test (2018–2022) ne couvre qu'une quinzaine de pays, dominés par le Bénin, le Burkina Faso, le Kenya, la Somalie et l'Éthiopie.
---

## 📄 Licences et citation

- **Code** : licence **MIT** (voir le fichier `LICENSE`).
- **Données** : HarvestStat Africa, publié sur Dryad (https://doi.org/10.5061/dryad.vq83bk42w) ; se référer à la page du dataset pour les conditions d'utilisation. Les données ne sont pas redistribuées dans ce dépôt : elles sont téléchargées par le pipeline.

### Citation

Merci de citer la source des données et l'article associé :

> Lee, D., Anderson, W., Chen, X., Davenport, F., Shukla, S., Sahajpal, R., Budde, M., Rowland, J., Verdin, J., You, L., Ahouangbenon, M., Davis, K. F., Kebede, E., Ehrmann, S., Justice, C., & Meyer, C. (2025). *HarvestStat Africa – Harmonized Subnational Crop Statistics for Sub-Saharan Africa*. Scientific Data, 12, 690. https://doi.org/10.1038/s41597-025-05001-z

Données : https://doi.org/10.5061/dryad.vq83bk42w

---

## 👤 Auteur

KRE PAUL ROCHE ENOCK : [GitHub](https://github.com/kalipaulo)