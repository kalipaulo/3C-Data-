# 🌍 3C Data : AGRiPULSE

**3C Data** : *Collaboration, Comparaison, Croissance (Côte d'Ivoire, Continent, Commerce)*.
Plateforme d'analyse par data science pour produire des insights actionnables.

**AGRiPULSE** est le premier module : l'exploration et la visualisation des **rendements agricoles en Afrique subsaharienne**, avec un focus sur la Côte d'Ivoire, à partir des statistiques harmonisées HarvestStat Africa.

---

## 🎯 Objectifs

1. Construire un **pipeline de données reproductible** (téléchargement, diagnostic qualité, nettoyage).
2. Réaliser une **analyse exploratoire (EDA)** : moyennes, médianes, variances, tendances, comparaisons entre pays et cultures.
3. Déterminer, à partir de l'EDA, si un **modèle de machine learning** est pertinent (cible probable : le rendement `yield`).
4. Présenter les résultats dans un **dashboard Streamlit** interactif.

---


## 📊 Données

- **Source** : HarvestStat Africa v1.2, statistiques de cultures infranationales harmonisées pour l'Afrique subsaharienne, construites à partir du FEWS NET Data Warehouse (USAID) et d'autres sources officielles.
- **Dépôt officiel** : https://github.com/HarvestStat/HarvestStat-Africa
- **Dataset** : https://doi.org/10.5061/dryad.vq83bk42w
- **Fichier utilisé** : `hvstat_africa_data_v1.2.csv` (217 487 lignes, 16 colonnes, ≈ 25 Mo).
- **Couverture dans ce projet** : [X] pays, [Y] cultures, années [min]–[max] *(à compléter après l'EDA)*.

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
| `qc_flag` | Contrôle qualité : 0 = aucun, 1 = outlier, 2 = faible variance |
| `area` | Surface cultivée (hectares) |
| `production` | Production (tonnes) |
| `yield` | Rendement (tonnes/hectare) |

**Colonnes dérivées** (ajoutées au nettoyage) : `rendement_calc` (production / surface) et `cycle_jours` (durée du cycle).

**Clé unique** : `fnid` + `product` + `season_name` + `planting_year` + `crop_production_system`.

**Valeurs manquantes** : `yield` 7,46 %, `area` 5,75 %, `production` 1,66 %.

> Les données brutes ne sont **pas versionnées** dans ce dépôt : elles sont téléchargées par le script `download_data.py`.

---

## 🧱 Structure du projet

```
3C-Data-/
├── data/
│   ├── raw/            # CSV brut (non versionné)
│   └── processed/      # crops_clean.csv (non versionné)
├── src/data/
│   ├── download_data.py   # téléchargement (GitHub, secours Dryad)
│   ├── load_data.py       # chargement + diagnostic qualité
│   ├── clean_data.py      # nettoyage + colonnes dérivées
│   ├── notify_discord.py  # notifications Discord
│   └── main.py            # pipeline complet
├── notebooks/          # EDA (01_cleaning.ipynb, ...)
├── tests/              # tests unitaires (pytest)
├── reports/            # rapports qualité horodatés
├── dashboards/         # application Streamlit
├── docs/               # dictionnaire de données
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

---

## 🚀 Installation et lancement

```bash
git clone https://github.com/[ton-compte]/3C-Data-.git
cd 3C-Data-
python -m venv .venv
.venv\Scripts\activate        # Windows (Linux/Mac : source .venv/bin/activate)
pip install -r requirements.txt

python src/data/main.py        # télécharge, diagnostique, nettoie
streamlit run dashboards/app.py   # lance le dashboard
```

Tests : `pytest tests/`

---

## 🗺️ Roadmap

- [x] **Phase 1 : Pipeline de données** : téléchargement, diagnostic qualité, nettoyage, tests unitaires, notifications Discord
- [ ] **Phase 2 : EDA** : qualité, distributions, tendances temporelles, comparaisons géographiques, corrélations, faisabilité d'un modèle
- [ ] **Phase 3 : Modélisation** (si l'EDA la justifie) : baseline (moyenne par culture et pays), puis RandomForest / LightGBM, validation **temporelle** (entraînement sur le passé, test sur les années récentes)
- [ ] **Phase 4 : Dashboard Streamlit** : filtres pays / culture / période, indicateurs clés, tendances, comparaisons, qualité des données, prédiction (optionnelle)
- [ ] **Phase 5 : Publication** : licence, documentation, dépôt public

### Pistes envisagées

- Prédiction du rendement par zone et par culture.
- Détection des anomalies et des outliers (`qc_flag`).
- Focus Côte d'Ivoire et comparaison avec les pays voisins.
- Intégration de données climatiques ou économiques (extension future).

---

## ⚠️ Limites connues

- Valeurs manquantes sur `yield`, `area` et `production`.
- Qualité et couverture temporelle variables selon les pays.
- Les rendements de cultures différentes ne sont pas comparables entre eux.
- Séries parfois courtes par zone, ce qui limite la prévision temporelle.

---

## 📄 Licences et citation

- **Code** : Licence **MIT** (voir le fichier `LICENSE` à la racine du dépôt).
- **Données** : **HarvestStat Africa** est publié sous licence **Domaine public (CC0)** sur Dryad (`https://doi.org/10.5061/dryad.vq83bk42w`). Les données brutes et traitées ne sont pas redistribuées dans ce dépôt : elles sont téléchargées dynamiquement via le pipeline.

### Citation des données et de l'article

Merci de citer la source des données :
> Lee, D., Anderson, W., Chen, X., Davenport, F., Shukla, S., Sahajpal, R., Budde, M., Rowland, J., Verdin, J., You, L., Ahouangbenon, M., Davis, K. F., Kebede, E., Ehrmann, S., Justice, C., & Meyer, C. (2025). *HarvestStat Africa – Harmonized Subnational Crop Statistics for Sub-Saharan Africa* [Dataset]. Dryad. https://doi.org/10.5061/dryad.vq83bk42w

Publication scientifique associée :
> Lee, D., Anderson, W., Chen, X. *et al.* HarvestStat Africa – Harmonized Subnational Crop Statistics for Sub-Saharan Africa. *Sci Data* **12**, 5001 (2025) / https://doi.org/10.1038/s41597-025-05001-z

## 👤 Auteur

KRE PAUL ROCHE ENOCK: [github](https://github.com/kalipaulo) / paulrochekre200113@gmail.com