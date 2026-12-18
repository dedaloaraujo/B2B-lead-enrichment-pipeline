import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "").strip()
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "database" / "leads.db")))
TARGET_DDD = os.getenv("TARGET_DDD", "").strip()
SEARCH_COUNTRY = os.getenv("SEARCH_COUNTRY", "br").strip()
SEARCH_LANGUAGE = os.getenv("SEARCH_LANGUAGE", "pt-br").strip()
REQUEST_DELAY_SECONDS = float(os.getenv("REQUEST_DELAY_SECONDS", "1.0"))

SERPER_SEARCH_URL = "https://google.serper.dev/search"
SERPER_PLACES_URL = "https://google.serper.dev/places"


def configurar_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def validar_chave_serper() -> bool:
    if not SERPER_API_KEY or SERPER_API_KEY == "sua_chave_serper_aqui":
        logging.error("❌ Configure SERPER_API_KEY no arquivo .env antes de executar.")
        return False
    return True
