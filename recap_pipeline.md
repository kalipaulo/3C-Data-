# Récap — Pipeline de données HarvestStat Africa (AGRiPULSE)

## Où on en est

Le pipeline complet est **fonctionnel de bout en bout**, en une seule commande :
```
python src/data/main.py
```

## Ce qui a été mis en place

### 1. Téléchargement automatique (`download_data.py`)
- Récupère le CSV brut HarvestStat Africa (217 487 lignes, 16 colonnes, ~25 Mo) depuis GitHub, avec repli automatique sur Dryad en cas d'échec.
- Ne retélécharge pas si le fichier existe déjà (sauf `--force`).

### 2. Diagnostic qualité (`load_data.py`)
- Charge le CSV et calcule : % de valeurs manquantes par colonne, doublons, valeurs `'none'` littérales.
- **Point clé identifié** : `fnid` (zone géographique) n'est pas une clé unique de ligne — chaque zone a plusieurs lignes (une par culture/saison/année). Le vrai test de doublons utilise une **clé composite** : `fnid + product + season_name + planting_year + crop_production_system`.
- Résultat confirmé : **0 doublon réel** sur les 217 487 lignes.
- Les valeurs `'none'` dans `admin_2` et `crop_production_system` sont des manquants légitimes (pas des erreurs), converties en `NaN`.
- Génère un rapport `.txt` horodaté dans `reports/` à chaque exécution.

### 3. Nettoyage (`clean_data.py`)
- Supprime les colonnes entièrement vides.
- Normalise les colonnes texte (`'none'` → `"Non spécifié"`).
- Force les bons types numériques (`area`, `production`, `yield`, années/mois).
- Déduplique sur la clé composite validée.
- Ajoute 2 colonnes dérivées utiles pour le ML/dashboard : `rendement_calc` (production/surface) et `cycle_jours` (durée du cycle cultural).
- Sauvegarde le résultat dans `data/processed/crops_clean.csv`.

### 4. Notifications Discord (`notify_discord.py`)
- Webhook configuré sur le canal `#pipeline-data`.
- Chaque étape du pipeline envoie un message : démarrage, diagnostic (avec le rapport en pièce jointe), nettoyage, fin.
- Alertes automatiques en cas d'échec à n'importe quelle étape.

## Configuration nécessaire pour chaque membre de l'équipe

1. `pip install -r requirements.txt` (inclut `python-dotenv`, `requests`, `pandas`)
2. Créer un fichier `.env` à la racine du projet avec :
   ```
   DISCORD_WEBHOOK_URL=<url du webhook du canal #pipeline-data>
   ```
   (demander l'URL au responsable du canal — ne jamais la partager en clair dans un chat ou un commit)
3. `.env` et `data/raw/` sont dans `.gitignore` — jamais versionnés.

## Prochaine étape possible
Décider quoi faire des colonnes encore partiellement manquantes (`yield` 7,46 %, `area` 5,75 %, `production` 1,66 %) : les garder en `NaN`, les imputer, ou filtrer certaines lignes selon l'usage du dataset (ML, dashboard, etc.).
