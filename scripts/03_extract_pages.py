"""
Étape 3 — Extraction des pages individuelles
Pour chaque centre ayant une URL Wikipedia, télécharge la page.
Sauvegarde :
  - data/raw/centers/{slug}.html   : HTML brut de chaque page
  - data/raw/sources.csv           : enrichi avec les nouvelles sources
"""

import os
import sys
import csv
import re
import time
import logging
from datetime import datetime

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config
from scraper.fetcher import fetch_html

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

INPUT_FILE = config.CENTERS_RAW_FILE
CENTERS_RAW_DIR = os.path.join(config.RAW_DIR, "centers")


def slugify(name: str) -> str:
    """Génère un nom de fichier sûr à partir du nom du centre."""
    name = re.sub(r"[^\w\s-]", "", name.lower())
    name = re.sub(r"[\s]+", "_", name)
    return name[:80]


def append_source(url: str, local_file: str, statut: str, taille: int):
    fieldnames = ["url", "fichier_local", "date_extraction", "statut", "taille_octets"]
    write_header = not os.path.exists(config.SOURCES_FILE)
    with open(config.SOURCES_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow({
            "url": url,
            "fichier_local": local_file,
            "date_extraction": datetime.now().isoformat(),
            "statut": statut,
            "taille_octets": taille,
        })


def run():
    if not os.path.exists(INPUT_FILE):
        logger.error(f"Fichier source introuvable : {INPUT_FILE}")
        logger.error("Lancez d'abord l'étape 2 (02_parse_centers.py)")
        sys.exit(1)

    os.makedirs(CENTERS_RAW_DIR, exist_ok=True)

    df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")
    centers_with_url = df[df["url_wikipedia"].notna() & (df["url_wikipedia"] != "")]

    max_centers = config.MAX_CENTERS
    if max_centers:
        centers_with_url = centers_with_url.head(max_centers)

    total = len(centers_with_url)
    logger.info(f"{total} centres avec URL Wikipedia à traiter")

    ok, errors = 0, 0

    for i, (_, row) in enumerate(centers_with_url.iterrows(), 1):
        url = row["url_wikipedia"]
        slug = slugify(str(row["nom"]))
        output_file = os.path.join(CENTERS_RAW_DIR, f"{slug}.html")

        # Ne re-télécharge pas si déjà présent
        if os.path.exists(output_file):
            logger.info(f"[{i}/{total}] Déjà présent, skip : {slug}")
            continue

        logger.info(f"[{i}/{total}] Téléchargement : {url}")
        html = fetch_html(url, timeout=config.REQUEST_TIMEOUT, delay=config.REQUEST_DELAY)

        if html is None:
            errors += 1
            append_source(url, output_file, "ERREUR", 0)
            logger.warning(f"Échec pour {url}")
            continue

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html)

        taille = len(html.encode("utf-8"))
        append_source(url, output_file, "OK", taille)
        ok += 1
        logger.info(f"  → Sauvegardé ({taille} octets)")

    logger.info(f"Étape 3 terminée : {ok} OK, {errors} erreurs sur {total} centres")


if __name__ == "__main__":
    run()
