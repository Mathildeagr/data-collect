import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Timestamp généré une seule fois à l'import — partagé par tous les scripts du même run
RUN_TIMESTAMP = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
INTERMEDIATE_DIR = os.path.join(DATA_DIR, "intermediate")
OUTPUT_DIR = os.path.join(DATA_DIR, "output")

# Source principale : fichier JSON local
JSON_LIST_FILE = os.path.join(BASE_DIR, "liste-centre-commerciaux.json")

# Fichiers intermédiaires (sans timestamp : écrasés à chaque run, usage interne uniquement)
CENTERS_RAW_FILE = os.path.join(INTERMEDIATE_DIR, "centers_raw.csv")
STORES_RAW_FILE = os.path.join(INTERMEDIATE_DIR, "stores_raw.csv")

# Fichiers horodatés — un nouveau fichier est créé à chaque run
SOURCES_FILE = os.path.join(RAW_DIR, f"sources_{RUN_TIMESTAMP}.csv")
CENTERS_OUTPUT_FILE = os.path.join(OUTPUT_DIR, f"centers_{RUN_TIMESTAMP}.csv")
STORES_OUTPUT_FILE = os.path.join(OUTPUT_DIR, f"stores_{RUN_TIMESTAMP}.csv")

# Délai entre les requêtes (secondes) pour ne pas surcharger le serveur
REQUEST_DELAY = 1.0

# Timeout HTTP
REQUEST_TIMEOUT = 15

# Nombre max de centres à traiter pour les pages individuelles (None = tous)
MAX_CENTERS = None

# Classification des magasins par mots-clés dans le nom
STORE_CATEGORIES = {
    "Alimentaire": [
        "carrefour", "leclerc", "monoprix", "franprix", "casino", "aldi",
        "lidl", "picard", "bio", "naturalia", "marché",
    ],
    "Mode & Textile": [
        "zara", "h&m", "mango", "uniqlo", "gap", "kiabi", "c&a", "primark",
        "bershka", "pull", "bear", "stradivarius", "lacoste", "ralph",
        "tommy", "levi", "adidas", "nike",
    ],
    "Électronique & High-Tech": [
        "fnac", "darty", "apple", "samsung", "boulanger", "micro",
        "phone", "orange", "sfr", "bouygues",
    ],
    "Sport": [
        "décathlon", "sport", "intersport", "go sport", "running",
        "foot locker", "columbia", "the north face",
    ],
    "Restauration": [
        "mcdonald", "kfc", "quick", "subway", "burger", "pizza",
        "sushi", "café", "restaurant", "boulangerie", "paul",
    ],
    "Beauté & Santé": [
        "sephora", "yves rocher", "l'occitane", "nocibé", "marionnaud",
        "pharmacie", "opticien", "krys", "alain afflelou",
    ],
    "Maison & Décoration": [
        "ikea", "zara home", "maisons du monde", "habitat", "fly",
        "but", "conforama", "mr bricolage", "leroy",
    ],
    "Loisirs & Culture": [
        "cinéma", "ugc", "pathé", "gaumont", "fnac", "cultura",
        "jouet", "lego", "bowling", "laser",
    ],
    "Services": [
        "banque", "crédit", "assurance", "poste", "la banque", "caisse",
        "coiffeur", "pressing", "laverie",
    ],
}
