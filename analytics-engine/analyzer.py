"""
analyzer.py — Orchestrateur principal du moteur d'analyse.
Exécute la chaîne complète : collecte → tendances → recommandations.
Module autonome, sans dépendance vers viral-shorts-bot/.
"""

import logging
import sys
from modules import collector, trends, recommender

logger = logging.getLogger(__name__)


def run_pipeline():
    logger.info("=== DÉBUT DE LA PIPELINE D'ANALYSE ===")
    try:
        collect_result = collector.run()
        logger.info(f"Collecte terminée : {collect_result}")
    except Exception as e:
        logger.error(f"Échec de la collecte : {e}")
        return False

    try:
        trends_result = trends.run()
        logger.info(f"Tendances générées : {trends_result}")
    except Exception as e:
        logger.error(f"Échec de l'analyse des tendances : {e}")
        return False

    try:
        rec_result = recommender.run()
        logger.info(f"Recommandations générées : {rec_result}")
    except Exception as e:
        logger.error(f"Échec des recommandations : {e}")
        return False

    logger.info("=== PIPELINE TERMINÉE AVEC SUCCÈS ===")
    return True


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    success = run_pipeline()
    sys.exit(0 if success else 1)