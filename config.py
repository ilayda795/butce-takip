import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "gelistirme-icin-gecici-anahtar")
DB_PATH = os.getenv("DB_PATH", "butce.db")

# Yapay zekâ (Hafta 5). Anahtar .env dosyasına yazılır, koda yazılmaz.
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5").strip()
