"""
Étape 4 — Parsing des magasins
Lit les pages HTML rendues de chaque centre boutiques.
Applique une stratégie générique multi-sélecteurs pour extraire les noms de magasins.
Sauvegarde :
  - data/intermediate/stores_raw.csv
Colonnes : centre_nom, magasin_nom, url_source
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

# Sélecteurs CSS tentés dans l'ordre pour trouver les noms de magasins
# Couvre Klépierre, Westfield et structures génériques
STORE_SELECTORS = [
    # Klépierre (Odysseum, Grand Sud, etc.)
    ".shop-tile",
    ".basic-tile_title",
    # Westfield (La Part-Dieu, Vélizy 2, etc.)
    "[class*='BrandCard_name']",
    ".store-card__name",
    ".store-title",
    "[class*='StoreName']",
    "[class*='store-name']",
    # Génériques
    ".store-name",
    ".boutique-name",
    ".shop-name",
    "[class*='boutique'] [class*='name']",
    "[class*='enseigne']",
    "[class*='brand-name']",
    "article h2",
    "article h3",
    ".card-title",
    ".item-title",
]

# Longueur minimale d'un nom de magasin valide
MIN_NAME_LEN = 2
MAX_NAME_LEN = 80


def clean(text: str) -> str:
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def is_valid_name(name: str) -> bool:
    """Filtre les faux positifs (boutons, navigation, etc.)"""
    if not name or len(name) < MIN_NAME_LEN or len(name) > MAX_NAME_LEN:
        return False
    # Ignore les textes génériques
    blacklist = [
        "voir", "plus", "filtrer", "trier", "rechercher", "accueil",
        "retour", "menu", "fermer", "accepter", "connexion", "panier",
        "chercher", "toutes", "tous", "catégorie", "catégories",
    ]
    return name.lower() not in blacklist


def extract_stores_from_page(html: str, center_name: str, source_url: str) -> list[dict]:
    """
    Tente plusieurs sélecteurs CSS pour extraire les noms de magasins.
    Retourne les résultats du premier sélecteur ayant produit des données.
    """
    soup = BeautifulSoup(html, "lxml")
    stores = []

    for selector in STORE_SELECTORS:
        try:
            elements = soup.select(selector)
        except Exception:
            continue

        candidates = []
        for el in elements:
            name = clean(el.get_text())
            if is_valid_name(name):
                candidates.append(name)

        # Déduplique en gardant l'ordre
        seen = set()
        unique = []
        for n in candidates:
            if n not in seen:
                seen.add(n)
                unique.append(n)

        if len(unique) >= 3:  # Au moins 3 résultats pour valider le sélecteur
            logger.debug(f"  Sélecteur '{selector}' → {len(unique)} résultats")
            stores = [
                {"centre_nom": center_name, "magasin_nom": n, "url_source": source_url}
                for n in unique
            ]
            return stores

    logger.debug(f"Aucun sélecteur n'a produit de résultat pour : {center_name}")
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
        url = str(row.get("url_boutiques", ""))
        slug = slugify(nom)
        html_file = os.path.join(CENTERS_RAW_DIR, f"{slug}.html")

        if not os.path.exists(html_file):
            logger.warning(f"Page HTML absente pour : {nom} (étape 3 non exécutée ?)")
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
                logger.warning(f"{nom} : aucun magasin trouvé (structure non reconnue)")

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
        pd.DataFrame(columns=["centre_nom", "magasin_nom", "url_source"]).to_csv(
            OUTPUT_FILE, index=False, encoding="utf-8-sig"
        )
        logger.warning("Aucun magasin extrait. Fichier vide créé.")


if __name__ == "__main__":
    run()
