"""
Étape 4 — Parsing des magasins
Lit les pages HTML individuelles de chaque centre.
Extrait les listes/tableaux de magasins quand ils existent.
Sauvegarde :
  - data/intermediate/stores_raw.csv
Colonnes : centre_nom, magasin_nom, categorie_wikipedia, url_source
"""

import os
import sys
import re
import logging

import pandas as pd
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

CENTERS_FILE = config.CENTERS_RAW_FILE
CENTERS_RAW_DIR = os.path.join(config.RAW_DIR, "centers")
OUTPUT_FILE = config.STORES_RAW_FILE

# Mots-clés de sections indiquant une liste de magasins
STORE_SECTION_KEYWORDS = [
    "magasins", "boutiques", "enseignes", "commerces",
    "locataires", "galerie", "liste des",
]


def clean(text: str) -> str:
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = re.sub(r"\[.*?\]", "", text)
    return text.strip()


def is_store_section(heading_text: str) -> bool:
    h = heading_text.lower()
    return any(kw in h for kw in STORE_SECTION_KEYWORDS)


def extract_stores_from_page(html: str, center_name: str, source_url: str) -> list[dict]:
    """
    Cherche des listes ou tableaux de magasins dans une page Wikipedia.
    Stratégies :
      1. Cherche les sections dont le titre contient un mot-clé "magasin"
      2. Dans ces sections, extrait les <li>, <td>, ou liens <a>
    """
    soup = BeautifulSoup(html, "lxml")
    stores = []
    found_section = False

    # Cherche les titres de sections (h2, h3, h4)
    for heading in soup.find_all(["h2", "h3", "h4"]):
        if not is_store_section(heading.get_text()):
            continue

        found_section = True
        logger.debug(f"Section trouvée : {clean(heading.get_text())}")

        # Wikipedia récent encapsule <h2> dans <div class="mw-heading">
        # Il faut partir du conteneur parent pour trouver les frères suivants
        start_node = heading
        if heading.parent and "mw-heading" in (heading.parent.get("class") or []):
            start_node = heading.parent

        # Parcourt les éléments suivants jusqu'au prochain titre ou conteneur de titre
        sibling = start_node.find_next_sibling()
        while sibling and sibling.name not in ["h2", "h3", "h4"] and not (
            sibling.name == "div" and "mw-heading" in (sibling.get("class") or [])
        ):
            # Liste à puces
            if sibling.name in ["ul", "ol"]:
                for li in sibling.find_all("li"):
                    name = clean(li.get_text())
                    if name:
                        stores.append({
                            "centre_nom": center_name,
                            "magasin_nom": name,
                            "categorie_wikipedia": "",
                            "url_source": source_url,
                        })
            # Tableau
            elif sibling.name == "table":
                for td in sibling.find_all("td"):
                    name = clean(td.get_text())
                    if name and len(name) > 1:
                        stores.append({
                            "centre_nom": center_name,
                            "magasin_nom": name,
                            "categorie_wikipedia": "",
                            "url_source": source_url,
                        })
            sibling = sibling.find_next_sibling()

    if not found_section:
        logger.debug(f"Aucune section 'magasins' pour : {center_name}")

    return stores


def slugify(name: str) -> str:
    name = re.sub(r"[^\w\s-]", "", name.lower())
    name = re.sub(r"[\s]+", "_", name)
    return name[:80]


def run():
    if not os.path.exists(CENTERS_FILE):
        logger.error(f"Fichier centres introuvable : {CENTERS_FILE}")
        sys.exit(1)

    if not os.path.isdir(CENTERS_RAW_DIR):
        logger.error(f"Dossier HTML manquant : {CENTERS_RAW_DIR}")
        sys.exit(1)

    os.makedirs(config.INTERMEDIATE_DIR, exist_ok=True)

    df_centers = pd.read_csv(CENTERS_FILE, encoding="utf-8-sig")
    all_stores = []
    processed, found_stores, errors = 0, 0, 0

    for _, row in df_centers.iterrows():
        nom = str(row.get("nom", ""))
        url = str(row.get("url_wikipedia", ""))
        slug = slugify(nom)
        html_file = os.path.join(CENTERS_RAW_DIR, f"{slug}.html")

        if not os.path.exists(html_file):
            continue

        processed += 1
        try:
            with open(html_file, "r", encoding="utf-8") as f:
                html = f.read()

            stores = extract_stores_from_page(html, nom, url)
            if stores:
                all_stores.extend(stores)
                found_stores += 1
                logger.info(f"{nom} : {len(stores)} magasins extraits")
            else:
                logger.info(f"{nom} : aucun magasin trouvé dans la page")

        except Exception as e:
            errors += 1
            logger.error(f"Erreur parsing {html_file}: {e}")

    logger.info(f"Pages traitées : {processed} | Avec magasins : {found_stores} | Erreurs : {errors}")

    if all_stores:
        df = pd.DataFrame(all_stores)
        df = df[df["magasin_nom"].str.strip() != ""]
        df = df.drop_duplicates(subset=["centre_nom", "magasin_nom"])
        df = df.reset_index(drop=True)
        df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
        logger.info(f"{len(df)} magasins sauvegardés → {OUTPUT_FILE}")
    else:
        # Crée un fichier vide avec les en-têtes pour ne pas bloquer l'étape suivante
        pd.DataFrame(columns=["centre_nom", "magasin_nom", "categorie_wikipedia", "url_source"]).to_csv(
            OUTPUT_FILE, index=False, encoding="utf-8-sig"
        )
        logger.warning("Aucun magasin extrait. Fichier vide créé.")


if __name__ == "__main__":
    run()
