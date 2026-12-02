import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "gelistirme-icin-gecici-anahtar")
DB_PATH = os.getenv("DB_PATH", "butce.db")
