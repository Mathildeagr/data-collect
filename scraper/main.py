from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


def create_driver(headless=False):
    options = Options()
    if headless:
        options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def scrape(url):
    driver = create_driver(headless=False)

    try:
        driver.get(url)

        # Attendre que la page soit chargée (exemple : attendre le body)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )

        # Exemple : récupérer le titre de la page
        title = driver.title
        print(f"Titre : {title}")

        # TODO : ajouter ta logique de scraping ici
        # Exemple : elements = driver.find_elements(By.CSS_SELECTOR, "div.ma-classe")

    finally:
        driver.quit()


if __name__ == "__main__":
    scrape("https://example.com")
