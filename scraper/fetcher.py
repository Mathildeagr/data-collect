"""
Utilitaire de téléchargement HTTP avec gestion d'erreurs et headers.
Utilisé pour les pages statiques (Wikipedia, etc.)
"""

import time
import logging
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def fetch_html(url: str, timeout: int = 15, delay: float = 1.0) -> str | None:
    """
    Télécharge le HTML d'une URL.

    Returns:
        Le contenu HTML en string, ou None en cas d'erreur.
    """
    time.sleep(delay)
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        logger.info(f"OK [{response.status_code}] {url}")
        return response.text
    except requests.exceptions.HTTPError as e:
        logger.error(f"Erreur HTTP {e.response.status_code} pour {url}: {e}")
    except requests.exceptions.ConnectionError as e:
        logger.error(f"Erreur de connexion pour {url}: {e}")
    except requests.exceptions.Timeout:
        logger.error(f"Timeout pour {url}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Erreur inconnue pour {url}: {e}")
    return None


def parse_html(html: str) -> BeautifulSoup:
    """Parse le HTML avec lxml."""
    return BeautifulSoup(html, "lxml")
