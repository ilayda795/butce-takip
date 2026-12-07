import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

SECRET_KEY = os.getenv("SECRET_KEY", "gelistirme-icin-gecici-anahtar")
DB_PATH = os.getenv("DB_PATH", "butce.db")

# Yapay zekâ (Hafta 5). Anahtar .env dosyasına yazılır, koda yazılmaz.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
