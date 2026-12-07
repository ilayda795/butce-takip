"""Ortak doğrulama fonksiyonları."""
import math
from datetime import date


def pozitif_sayi(metin, alan="Tutar"):
    """(değer, None) ya da (None, hata_mesajı) döndürür. Virgül de kabul edilir: 250,50"""
    try:
        deger = float((metin or "").strip().replace(",", "."))
    except ValueError:
        return None, f"{alan} sayı olmalı (örn. 250 ya da 250,50)."
    if not math.isfinite(deger) or deger <= 0:
        return None, f"{alan} 0'dan büyük olmalı."
    if deger > 1e12:
        return None, f"{alan} çok büyük."
    return deger, None


def gecerli_tarih(metin):
    try:
        date.fromisoformat(metin)
        return True
    except (ValueError, TypeError):
        return False
