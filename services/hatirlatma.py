"""Yaklaşan ödemeler: aylık ödemeler ve taksitler birlikte. Panelde ve agent'ta kullanılır."""
from datetime import date

from services import odemeler, taksitler


def yaklasan_odemeler(kullanici_id, gun_sayisi=7, bugun=None, db_path=None):
    """Önümüzdeki gun_sayisi gün içindeki ödemeler (bugün dahil), yakın olan önce."""
    bugun = bugun or date.today()
    liste = []
    for o in odemeler.listele(kullanici_id, bugun, db_path):
        if o["aktif"] and o["kalan_gun"] <= gun_sayisi:
            liste.append({"ad": o["ad"], "tutar": o["tutar"], "tarih": o["sonraki_tarih"],
                          "kalan_gun": o["kalan_gun"], "tur": "Aylık ödeme"})
    for t in taksitler.listele(kullanici_id, db_path):
        if t["tamam"]:
            continue
        kalan = (t["sonraki_tarih"] - bugun).days
        if kalan <= gun_sayisi:
            liste.append({"ad": f"{t['ad']} ({t['odenen_taksit'] + 1}/{t['taksit_sayisi']}. taksit)",
                          "tutar": t["taksit_tutari"], "tarih": t["sonraki_tarih"],
                          "kalan_gun": kalan, "tur": "Taksit"})
    return sorted(liste, key=lambda x: x["kalan_gun"])
