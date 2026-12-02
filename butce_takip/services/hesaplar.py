"""İş mantığı fonksiyonları. Route içine gömülmez; Hafta 5'te agent bunları araç olarak kullanır."""
from database import baglan


def aylik_ozet(kullanici_id, yil, ay, db_path=None):
    ay_basi = f"{yil:04d}-{ay:02d}-01"
    ay_sonu = f"{yil + (ay == 12):04d}-{(ay % 12) + 1:02d}-01"
    conn = baglan(db_path)
    satirlar = conn.execute(
        """SELECT tur, COALESCE(SUM(tutar), 0) AS toplam
           FROM islemler
           WHERE kullanici_id = ? AND tarih >= ? AND tarih < ?
           GROUP BY tur""",
        (kullanici_id, ay_basi, ay_sonu),
    ).fetchall()
    conn.close()
    toplamlar = {s["tur"]: s["toplam"] for s in satirlar}
    gelir = toplamlar.get("gelir", 0)
    gider = toplamlar.get("gider", 0)
    return {"gelir": gelir, "gider": gider, "kalan": gelir - gider}
