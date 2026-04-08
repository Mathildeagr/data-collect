"""
Étape 5 — Export final
Lit les données intermédiaires, applique la classification des magasins,
nettoie et exporte les CSV finaux exploitables.
Sauvegarde :
  - data/output/centers.csv   : centres commerciaux nettoyés
  - data/output/stores.csv    : magasins avec classification
"""

import os
import sys
import re
import logging

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def classify_store(name: str) -> str:
    """Détermine la catégorie d'un magasin selon son nom ou sa description."""
    name_lower = name.lower()
    # Expressions descriptives fréquentes dans les pages Wikipedia
    descriptive_map = {
        "Alimentaire": ["alimentaire", "hypermarché", "supermarché", "épicerie", "traiteur"],
        "Mode & Textile": ["équipement de la personne", "habillement", "vêtement", "mode", "textile"],
        "Beauté & Santé": ["beauté", "hygiène", "cosmétique", "parfumerie", "santé", "bien-être"],
        "Loisirs & Culture": ["loisirs", "culture", "cadeau", "jouet", "cinéma", "sport"],
        "Maison & Décoration": ["équipement de la maison", "décoration", "meuble", "bricolage"],
        "Services": ["service", "agence", "banque", "assurance", "coiffeur"],
        "Restauration": ["restauration", "restaurant", "boulangerie", "café", "snack"],
    }
    for category, exprs in descriptive_map.items():
        if any(e in name_lower for e in exprs):
            return category
    # Mots-clés par enseigne (config)
    for category, keywords in config.STORE_CATEGORIES.items():
        if any(kw.lower() in name_lower for kw in keywords):
            return category
    return "Autre"


def clean_date(value: str) -> str:
    """Normalise une date ou année au format YYYY ou YYYY-MM-DD."""
    if not value or str(value).strip() in ["", "nan"]:
        return ""
    value = str(value).strip()
    # Déjà un format propre
    if re.match(r"^\d{4}(-\d{2}(-\d{2})?)?$", value):
        return value
    # Extrait l'année
    match = re.search(r"(\d{4})", value)
    return match.group(1) if match else ""


def clean_surface(value: str) -> str:
    """Nettoie la surface (retire espaces, unités, garde le chiffre)."""
    if not value or str(value).strip() in ["", "nan"]:
        return ""
    value = str(value).replace("\xa0", "").replace(" ", "").replace("m²", "").replace(",", "")
    match = re.search(r"(\d+)", value)
    return match.group(1) if match else ""


def export_centers(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage et export des centres."""
    df = df.copy()
    df["date_ouverture"] = df["date_ouverture"].apply(clean_date)
    df["date_fermeture"] = df["date_fermeture"].apply(clean_date)
    df["surface_m2"] = df["surface_m2"].apply(clean_surface)

    # Retire les lignes sans nom
    df = df[df["nom"].notna() & (df["nom"].str.strip() != "")]

    # Ajoute un flag "fermé"
    df["est_ferme"] = df["date_fermeture"].apply(lambda x: "oui" if x else "non")

    cols = ["nom", "ville", "departement", "surface_m2", "nb_commerces",
            "date_ouverture", "date_fermeture", "est_ferme",
            "proprietaire", "url_wikipedia"]
    for c in cols:
        if c not in df.columns:
            df[c] = ""
    return df[cols]


def export_stores(df: pd.DataFrame) -> pd.DataFrame:
    """Classification et export des magasins."""
    df = df.copy()

    # Utilise la categorie_wikipedia si dispo, sinon classifie par mots-clés
    def get_classification(row):
        cat = str(row.get("categorie_wikipedia", "") or "")
        if cat and cat.lower() != "nan":
            return cat
        return classify_store(str(row["magasin_nom"]))

    df["classification"] = df.apply(get_classification, axis=1)

    # Retire lignes sans nom
    df = df[df["magasin_nom"].notna() & (df["magasin_nom"].str.strip() != "")]

    return df[["centre_nom", "magasin_nom", "classification", "url_source"]]


def run():
    for f in [config.CENTERS_RAW_FILE, config.STORES_RAW_FILE]:
        if not os.path.exists(f):
            logger.error(f"Fichier intermédiaire manquant : {f}")
            sys.exit(1)

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    # --- Centres ---
    df_centers = pd.read_csv(config.CENTERS_RAW_FILE, encoding="utf-8-sig", dtype=str)
    df_centers_clean = export_centers(df_centers)
    df_centers_clean.to_csv(config.CENTERS_OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info(f"Centres exportés : {len(df_centers_clean)} lignes → {config.CENTERS_OUTPUT_FILE}")

    # --- Magasins ---
    df_stores = pd.read_csv(config.STORES_RAW_FILE, encoding="utf-8-sig", dtype=str)

    if df_stores.empty:
        logger.warning("Aucun magasin dans le fichier intermédiaire.")
        df_stores_clean = pd.DataFrame(columns=["centre_nom", "magasin_nom", "classification", "url_source"])
    else:
        df_stores_clean = export_stores(df_stores)

    df_stores_clean.to_csv(config.STORES_OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info(f"Magasins exportés : {len(df_stores_clean)} lignes → {config.STORES_OUTPUT_FILE}")

    # --- Résumé ---
    logger.info("=== Résumé final ===")
    logger.info(f"  Centres : {len(df_centers_clean)}")
    logger.info(f"  Magasins : {len(df_stores_clean)}")
    if not df_stores_clean.empty:
        logger.info("  Répartition par classification :")
        for cat, count in df_stores_clean["classification"].value_counts().items():
            logger.info(f"    {cat} : {count}")


if __name__ == "__main__":
    run()
