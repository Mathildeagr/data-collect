"""
Étape 2 — Parsing des centres commerciaux
Lit data/raw/centers_list.html et extrait les informations tabulaires.
Sauvegarde :
  - data/intermediate/centers_raw.csv
Colonnes : nom, ville, departement, surface_m2, date_ouverture, date_fermeture,
           proprietaire, url_wikipedia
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

INPUT_FILE = os.path.join(config.RAW_DIR, "centers_list.html")
OUTPUT_FILE = config.CENTERS_RAW_FILE


def clean_text(text: str) -> str:
    """Nettoie les espaces insécables et caractères parasites Wikipedia."""
    if not text:
        return ""
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = re.sub(r"\[.*?\]", "", text)  # Retire les [note] Wikipedia
    return text.strip()


def extract_year(text: str) -> str:
    """Extrait une année (YYYY) ou une date partielle d'un texte."""
    text = clean_text(text)
    match = re.search(r"(\d{4})", text)
    return match.group(1) if match else ""


def parse_table(table) -> list[dict]:
    """Parse un tableau HTML Wikipedia et retourne une liste de dicts."""
    rows = []
    headers = []

    # Récupère les en-têtes (th)
    header_row = table.find("tr")
    if header_row:
        headers = [clean_text(th.get_text()) for th in header_row.find_all(["th", "td"])]

    logger.debug(f"En-têtes détectés : {headers}")

    for tr in table.find_all("tr")[1:]:
        cells = tr.find_all(["td", "th"])
        if len(cells) < 2:
            continue

        row = {}
        for i, cell in enumerate(cells):
            key = headers[i] if i < len(headers) else f"col_{i}"
            row[key] = clean_text(cell.get_text())

        # Récupère le lien Wikipedia dans n'importe quelle cellule (priorité aux liens /wiki/)
        wiki_url = ""
        for cell in cells:
            link = cell.find("a", href=lambda h: h and h.startswith("/wiki/"))
            if link:
                wiki_url = config.WIKIPEDIA_BASE_URL + link["href"]
                break
        row["_url_wikipedia"] = wiki_url
        rows.append(row)

    return rows


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Mappe les colonnes Wikipedia (noms variables) vers un schéma normalisé."""
    # Correspondances possibles selon les versions de la page Wikipedia
    col_map = {
        "nom": ["Nom", "Centre commercial", "Nom du centre"],
        "ville": ["Ville", "Commune", "Localité"],
        "departement": ["Département", "Dep.", "Dép.", "Dép"],
        "surface_m2": ["Surface", "Surface (m²)", "Surface GLA (m²)", "SCU en m²", "m²"],
        "nb_commerces": ["Commerces", "Nombre de commerces", "Boutiques"],
        "date_ouverture": ["Ouverture", "Date d'ouverture", "Année d'ouverture"],
        "date_fermeture": ["Fermeture", "Date de fermeture"],
        "proprietaire": ["Propriétaire", "Gestionnaire", "Exploitant"],
    }

    rename = {}
    for target, candidates in col_map.items():
        for cand in candidates:
            if cand in df.columns:
                rename[cand] = target
                break

    df = df.rename(columns=rename)

    # Assure que toutes les colonnes cibles existent
    for col in ["nom", "ville", "departement", "surface_m2",
                "date_ouverture", "date_fermeture", "proprietaire"]:
        if col not in df.columns:
            df[col] = ""

    df["url_wikipedia"] = df.get("_url_wikipedia", "")

    cols = ["nom", "ville", "departement", "surface_m2", "nb_commerces",
            "date_ouverture", "date_fermeture", "proprietaire", "url_wikipedia"]
    for c in cols:
        if c not in df.columns:
            df[c] = ""
    return df[cols]


def run():
    if not os.path.exists(INPUT_FILE):
        logger.error(f"Fichier source introuvable : {INPUT_FILE}")
        logger.error("Lancez d'abord l'étape 1 (01_extract_list.py)")
        sys.exit(1)

    os.makedirs(config.INTERMEDIATE_DIR, exist_ok=True)

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        html = f.read()

    soup = BeautifulSoup(html, "lxml")
    tables = soup.find_all("table", class_="wikitable")
    logger.info(f"{len(tables)} tableaux wikitable trouvés")

    all_rows = []
    errors = 0

    for i, table in enumerate(tables):
        try:
            rows = parse_table(table)
            # Filtre les lignes vides ou trop courtes
            rows = [r for r in rows if r.get("Nom") or r.get("Centre commercial") or r.get("Nom du centre")]
            all_rows.extend(rows)
            logger.info(f"Table {i+1} : {len(rows)} lignes extraites")
        except Exception as e:
            errors += 1
            logger.warning(f"Erreur parsing table {i+1}: {e}")

    if not all_rows:
        logger.error("Aucune donnée extraite. Vérifiez la structure du HTML source.")
        sys.exit(1)

    df = pd.DataFrame(all_rows)
    df = normalize_columns(df)

    # Nettoyage basique
    df = df[df["nom"].str.strip() != ""]
    df = df.drop_duplicates(subset=["nom", "ville"])
    df = df.reset_index(drop=True)

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info(f"{len(df)} centres sauvegardés → {OUTPUT_FILE}")
    if errors:
        logger.warning(f"{errors} table(s) en erreur ignorée(s)")


if __name__ == "__main__":
    run()
