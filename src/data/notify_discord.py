"""
notify_discord.py
------------------
Envoie des notifications dans un canal Discord via un webhook,
pour suivre l'avancement des scripts (téléchargement, traitement, etc.)
sans avoir à surveiller le terminal.

Configuration
-------------
1. Dans Discord : Paramètres du serveur -> Intégrations -> Webhooks
   -> "Nouveau webhook" -> choisir le canal -> "Copier l'URL du webhook".
2. Ne JAMAIS mettre cette URL directement dans le code (elle donne le
   droit de poster dans ton canal à qui la possède). Elle se met dans
   un fichier .env à la racine du projet :

       DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/XXXX/YYYY

3. Ajouter .env à .gitignore pour ne jamais le pousser sur GitHub.
4. Installer la dépendance : pip install python-dotenv requests

Utilisation
-----------
    from notify_discord import alerte_victoire, alerte_blocage

    alerte_victoire("Téléchargement terminé.")
    alerte_blocage("Le fichier CSV est introuvable.")
"""

from __future__ import annotations

import os

import requests

try:
    from dotenv import load_dotenv
    load_dotenv()  # charge le fichier .env s'il existe
except ImportError:
    pass  # python-dotenv non installé : on lira quand même les variables d'env système

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")


def _envoyer(message: str, emoji: str = "") -> None:
    """Poste un message dans le canal Discord configuré."""
    if not WEBHOOK_URL:
        print("ℹ️  DISCORD_WEBHOOK_URL non configuré — notification ignorée.")
        return

    payload = {"content": f"{emoji} {message}".strip()}

    try:
        reponse = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        reponse.raise_for_status()
    except requests.RequestException as erreur:
        # On ne veut jamais qu'un souci Discord fasse planter le script principal
        print(f"⚠️  Échec de l'envoi Discord : {erreur}")


def alerte_victoire(message: str) -> None:
    """Notifie un succès (ex : téléchargement/traitement terminé)."""
    _envoyer(message, emoji="✅")


def alerte_blocage(message: str) -> None:
    """Notifie un échec ou un blocage nécessitant une attention."""
    _envoyer(message, emoji="🚨")


def alerte_info(message: str) -> None:
    """Notifie une information neutre (ex : début d'un traitement long)."""
    _envoyer(message, emoji="ℹ️")


def envoyer_fichier(chemin, message: str = "") -> None:
    """
    Envoie un fichier en pièce jointe dans le canal Discord (ex : le
    rapport qualité .txt généré par load_data.py), avec un message
    optionnel qui l'accompagne.

    Discord limite les webhooks à 8 Mo par fichier (10 Mo sur les
    serveurs boostés) : suffisant pour un rapport texte, pas pour le
    CSV brut de 25 Mo — celui-ci ne doit pas être envoyé ainsi.
    """
    from pathlib import Path
    chemin = Path(chemin)

    if not WEBHOOK_URL:
        print("ℹ️  DISCORD_WEBHOOK_URL non configuré — envoi de fichier ignoré.")
        return

    if not chemin.exists():
        print(f"⚠️  Fichier introuvable, envoi Discord annulé : {chemin}")
        return

    taille_mo = chemin.stat().st_size / 1e6
    if taille_mo > 8:
        print(f"⚠️  Fichier trop volumineux pour un webhook Discord ({taille_mo:.1f} Mo > 8 Mo) : {chemin.name}")
        return

    try:
        with open(chemin, "rb") as f:
            fichiers = {"file": (chemin.name, f)}
            data = {"content": message} if message else {}
            reponse = requests.post(WEBHOOK_URL, data=data, files=fichiers, timeout=30)
            reponse.raise_for_status()
    except requests.RequestException as erreur:
        print(f"⚠️  Échec de l'envoi du fichier vers Discord : {erreur}")


if __name__ == "__main__":
    # Test rapide : python notify_discord.py
    alerte_info("Test de connexion au webhook Discord.")