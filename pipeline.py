"""
Pipeline principal — Centres commerciaux de France
Exécute les 5 étapes dans l'ordre avec gestion des erreurs.

Usage :
    python pipeline.py           # Toutes les étapes
    python pipeline.py --step 2  # Étape spécifique
    python pipeline.py --from 3  # À partir d'une étape
"""

import sys
import time
import logging
import argparse
import importlib

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("pipeline")

STEPS = [
    (1, "scripts.01_extract_list",  "Extraction page liste Wikipedia"),
    (2, "scripts.02_parse_centers", "Parsing des centres commerciaux"),
    (3, "scripts.03_extract_pages", "Extraction pages individuelles"),
    (4, "scripts.04_parse_stores",  "Parsing des magasins"),
    (5, "scripts.05_export",        "Export CSV finaux"),
]


def run_step(num: int, module_path: str, description: str) -> bool:
    logger.info(f"{'='*60}")
    logger.info(f"ÉTAPE {num} — {description}")
    logger.info(f"{'='*60}")
    t0 = time.time()
    try:
        module = importlib.import_module(module_path)
        module.run()
        elapsed = time.time() - t0
        logger.info(f"Étape {num} terminée en {elapsed:.1f}s\n")
        return True
    except SystemExit as e:
        logger.error(f"Étape {num} interrompue (code {e.code})\n")
        return False
    except Exception as e:
        logger.exception(f"Erreur inattendue à l'étape {num} : {e}\n")
        return False


def main():
    parser = argparse.ArgumentParser(description="Pipeline scraping centres commerciaux")
    parser.add_argument("--step", type=int, help="Exécuter uniquement cette étape")
    parser.add_argument("--from", dest="from_step", type=int, default=1,
                        help="Démarrer à partir de cette étape")
    args = parser.parse_args()

    steps_to_run = STEPS

    if args.step:
        steps_to_run = [s for s in STEPS if s[0] == args.step]
        if not steps_to_run:
            logger.error(f"Étape {args.step} inconnue (1-{len(STEPS)})")
            sys.exit(1)
    elif args.from_step > 1:
        steps_to_run = [s for s in STEPS if s[0] >= args.from_step]

    logger.info(f"Pipeline démarré — {len(steps_to_run)} étape(s) à exécuter")
    t_start = time.time()
    failed = []

    for num, module_path, description in steps_to_run:
        success = run_step(num, module_path, description)
        if not success:
            failed.append(num)
            logger.error(f"Arrêt du pipeline à l'étape {num}")
            break

    total = time.time() - t_start
    logger.info(f"{'='*60}")
    if failed:
        logger.error(f"Pipeline échoué à l'étape {failed[0]} (durée : {total:.1f}s)")
        sys.exit(1)
    else:
        logger.info(f"Pipeline terminé avec succès en {total:.1f}s")
        logger.info("Résultats dans : data/output/")


if __name__ == "__main__":
    main()
