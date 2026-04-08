"""
Étape 1 — Extraction brute
Télécharge la page Wikipedia listant les centres commerciaux de France.
Sauvegarde :
  - data/raw/centers_list.html    : HTML brut de la page
  - data/raw/sources.csv          : traçabilité des sources (URL, date, statut)
"""

import os
import sys
import csv
import logging
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import config
from scraper.fetcher import fetch_html

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def run():
    os.makedirs(config.RAW_DIR, exist_ok=True)

    url = config.WIKIPEDIA_LIST_URL
    output_file = os.path.join(config.RAW_DIR, "centers_list.html")
    sources_file = config.SOURCES_FILE

    logger.info(f"Téléchargement de la page liste : {url}")
    html = fetch_html(url, timeout=config.REQUEST_TIMEOUT, delay=0)

    sources_rows = []

    if html is None:
        logger.error("Échec du téléchargement. Arrêt de l'étape 1.")
        sources_rows.append({
            "url": url,
            "fichier_local": output_file,
            "date_extraction": datetime.now().isoformat(),
            "statut": "ERREUR",
            "taille_octets": 0,
        })
        _write_sources(sources_file, sources_rows)
        sys.exit(1)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    logger.info(f"HTML sauvegardé : {output_file} ({len(html)} octets)")

    sources_rows.append({
        "url": url,
        "fichier_local": output_file,
        "date_extraction": datetime.now().isoformat(),
        "statut": "OK",
        "taille_octets": len(html.encode("utf-8")),
    })
    _write_sources(sources_file, sources_rows)
    logger.info(f"Sources enregistrées : {sources_file}")


def _write_sources(path: str, rows: list[dict]):
    fieldnames = ["url", "fichier_local", "date_extraction", "statut", "taille_octets"]
    write_header = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    run()
