"""
Étape 1 — Extraction brute
Lit le fichier JSON local liste-centre-commerciaux.json.
Sauvegarde :
  - data/raw/centers_list.json   : copie horodatée du JSON source
  - data/raw/sources_{ts}.csv    : traçabilité (fichier source, date, statut)
"""

import os
import sys
import csv
import json
import shutil
import logging
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def run():
    os.makedirs(config.RAW_DIR, exist_ok=True)

    source_file = config.JSON_LIST_FILE
    output_file = os.path.join(config.RAW_DIR, "centers_list.json")

    if not os.path.exists(source_file):
        logger.error(f"Fichier JSON introuvable : {source_file}")
        sys.exit(1)

    # Valide que c'est un JSON bien formé
    try:
        with open(source_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        nb_centers = len(data.get("centers", []))
        logger.info(f"JSON valide : {nb_centers} centres trouvés dans {source_file}")
    except json.JSONDecodeError as e:
        logger.error(f"JSON invalide : {e}")
        _write_source(source_file, output_file, "ERREUR_JSON", 0)
        sys.exit(1)

    # Copie dans raw/ pour traçabilité
    shutil.copy2(source_file, output_file)
    taille = os.path.getsize(output_file)
    logger.info(f"Copie sauvegardée : {output_file} ({taille} octets)")

    _write_source(source_file, output_file, "OK", taille)
    logger.info(f"Source enregistrée : {config.SOURCES_FILE}")


def _write_source(source: str, local_file: str, statut: str, taille: int):
    fieldnames = ["source", "fichier_local", "date_extraction", "statut", "taille_octets"]
    write_header = not os.path.exists(config.SOURCES_FILE)
    with open(config.SOURCES_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow({
            "source": source,
            "fichier_local": local_file,
            "date_extraction": datetime.now().isoformat(),
            "statut": statut,
            "taille_octets": taille,
        })


if __name__ == "__main__":
    run()
