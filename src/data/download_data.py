"""
  download_data.py
-----------------
Ce script télécharge le fichier de données brutes (CSV) du projet AGRiPULSE
depuis Dryad, et l'enregistre dans data/raw/.
 
Source : HarvestStat Africa - Statistiques harmonisées des cultures
         infranationales pour l'Afrique subsaharienne
Page du dataset : https://datadryad.org/dataset/doi:10.5061/dryad.vq83bk42w
DOI : 10.5061/dryad.vq83bk42w
 
Pourquoi un script et pas un simple clic sur "Télécharger" ?
--------------------------------------------------------------
1. Reproductibilité : toi, B et C obtenez exactement le même fichier,
   sans avoir à s'échanger un CSV de 25 Mo par mail/Slack.
2. Le fichier ne sera PAS versionné sur GitHub (voir explication plus bas) :
   chacun le télécharge localement en exécutant ce script.
 
Utilisation :
    python src/data/download_data.py
    
"""
from pathlib import Path
import sys
import requests
