"""
Utilitaire Selenium pour les pages nécessitant JavaScript.
"""

import time
import logging
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

logger = logging.getLogger(__name__)


def create_driver(headless: bool = True) -> webdriver.Chrome:
    """Crée un driver Chrome (headless par défaut)."""
    options = Options()
    if headless:
        options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def fetch_with_selenium(
    url: str,
    wait_selector: str = "body",
    timeout: int = 15,
    js_render_delay: float = 4.0,
) -> str | None:
    """
    Charge une page avec Selenium et retourne le HTML rendu.

    Args:
        url: URL à charger.
        wait_selector: Sélecteur CSS à attendre avant de récupérer le HTML.
        timeout: Temps max d'attente en secondes.
        js_render_delay: Délai supplémentaire (secondes) après le premier chargement,
                         pour laisser le JavaScript finir de rendre le contenu.

    Returns:
        HTML de la page, ou None en cas d'erreur.
    """
    driver = create_driver(headless=True)
    try:
        driver.get(url)
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, wait_selector))
        )
        if js_render_delay > 0:
            time.sleep(js_render_delay)
        html = driver.page_source
        logger.info(f"Selenium OK: {url}")
        return html
    except Exception as e:
        logger.error(f"Erreur Selenium pour {url}: {e}")
        return None
    finally:
        driver.quit()
