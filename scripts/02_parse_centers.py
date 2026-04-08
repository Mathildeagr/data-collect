"""
Étape 2 — Parsing des centres commerciaux
Lit data/raw/centers_list.json et extrait les informations.
Sauvegarde :
  - data/intermediate/centers_raw.csv
Colonnes : nom, ville, url_boutiques
"""

import os
import sys
import json
import logging
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

INPUT_FILE = os.path.join(config.RAW_DIR, "centers_list.json")
OUTPUT_FILE = config.CENTERS_RAW_FILE


def run():
    if not os.path.exists(INPUT_FILE):
        logger.error(f"Fichier source introuvable : {INPUT_FILE}")
        logger.error("Lancez d'abord l'étape 1 (01_extract_list.py)")
        sys.exit(1)

    os.makedirs(config.INTERMEDIATE_DIR, exist_ok=True)

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    centers = data.get("centers", [])
    if not centers:
        logger.error("Aucun centre trouvé dans le JSON (clé 'centers' vide ou absente)")
        sys.exit(1)

    rows = []
    errors = 0
    for entry in centers:
        nom = str(entry.get("name", "")).strip()
        ville = str(entry.get("city", "")).strip()
        url = str(entry.get("url", "")).strip()

        if not nom:
            logger.warning(f"Entrée sans nom ignorée : {entry}")
            errors += 1
            continue
        if not url:
            logger.warning(f"Centre sans URL ignoré : {nom}")
            errors += 1
            continue

        rows.append({"nom": nom, "ville": ville, "url_boutiques": url})

    if not rows:
        logger.error("Aucun centre valide extrait.")
        sys.exit(1)

    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["nom", "ville"])
    df = df.reset_index(drop=True)

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info(f"{len(df)} centres sauvegardés → {OUTPUT_FILE}")
    if errors:
        logger.warning(f"{errors} entrée(s) ignorée(s) (données manquantes)")


if __name__ == "__main__":
    run()
