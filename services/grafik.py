"""Grafik verileri (Chart.js bunları çizer)."""
from database import baglan
from services.hesaplar import aylik_ozet, ay_araligi, kategori_harcamalari, onceki_ay

AY_KISA = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def kategori_dagilimi(kullanici_id, yil, ay, db_path=None):
    """Pasta grafik: o ayki gider toplamının kategorilere dağılımı."""
    liste = [(k["ad"], k["harcama"]) for k in kategori_harcamalari(kullanici_id, yil, ay, db_path) if k["harcama"] > 0]
    ay_basi, ay_sonu = ay_araligi(yil, ay)
    conn = baglan(db_path)
    kategorisiz = conn.execute(
        """SELECT COALESCE(SUM(tutar), 0) AS t FROM islemler
           WHERE kullanici_id = ? AND tur = 'gider' AND kategori_id IS NULL AND tarih >= ? AND tarih < ?""",
        (kullanici_id, ay_basi, ay_sonu),
    ).fetchone()["t"]
    conn.close()
    if kategorisiz > 0:
        liste.append(("Kategorisiz", kategorisiz))
    return {"etiketler": [a for a, _ in liste], "degerler": [round(d, 2) for _, d in liste]}


def aylik_seri(kullanici_id, yil, ay, adet=6, db_path=None):
    """Çubuk grafik: son 'adet' ayın gelir ve gideri (eskiden yeniye)."""
    aylar, y, m = [], yil, ay
    for _ in range(adet):
        aylar.append((y, m))
        y, m = onceki_ay(y, m)
    aylar.reverse()
    gelir, gider = [], []
    for y, m in aylar:
        ozet = aylik_ozet(kullanici_id, y, m, db_path)
        gelir.append(round(ozet["gelir"], 2))
        gider.append(round(ozet["gider"], 2))
    return {"etiketler": [f"{AY_KISA[m - 1]} {y}" for y, m in aylar], "gelir": gelir, "gider": gider}
