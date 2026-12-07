"""Hesaplamalar. Route içine gömülmez; Hafta 5'te agent bunları araç olarak kullanır."""
from database import baglan


def ay_araligi(yil, ay):
    ay_basi = f"{yil:04d}-{ay:02d}-01"
    ay_sonu = f"{yil + (ay == 12):04d}-{(ay % 12) + 1:02d}-01"
    return ay_basi, ay_sonu


def onceki_ay(yil, ay):
    return (yil - 1, 12) if ay == 1 else (yil, ay - 1)


def sonraki_ay(yil, ay):
    return (yil + 1, 1) if ay == 12 else (yil, ay + 1)


def aylik_ozet(kullanici_id, yil, ay, db_path=None):
    ay_basi, ay_sonu = ay_araligi(yil, ay)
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


def ay_karsilastirma(kullanici_id, yil, ay, db_path=None):
    """Bu ay ile geçen ayı karşılaştırır."""
    bu = aylik_ozet(kullanici_id, yil, ay, db_path)
    oy, oa = onceki_ay(yil, ay)
    once = aylik_ozet(kullanici_id, oy, oa, db_path)
    fark = bu["gider"] - once["gider"]
    yuzde = (fark / once["gider"] * 100) if once["gider"] else None
    return {"bu": bu, "once": once, "gider_fark": fark, "gider_yuzde": yuzde}


def durum_hesapla(harcama, limit):
    """Limit yoksa None; %100 ve üstü 'asildi'; %80 ve üstü 'uyari'; değilse 'normal'."""
    if not limit:
        return None
    yuzde = harcama / limit * 100
    if yuzde >= 100:
        return "asildi"
    if yuzde >= 80:
        return "uyari"
    return "normal"


def kategori_harcamalari(kullanici_id, yil, ay, db_path=None):
    """Her kategorinin o ayki gider toplamı, limiti, yüzdesi ve durumu."""
    ay_basi, ay_sonu = ay_araligi(yil, ay)
    conn = baglan(db_path)
    satirlar = conn.execute(
        """SELECT k.id, k.ad, k.aylik_limit, COALESCE(SUM(i.tutar), 0) AS harcama
           FROM kategoriler k
           LEFT JOIN islemler i ON i.kategori_id = k.id AND i.tur = 'gider'
                AND i.tarih >= ? AND i.tarih < ?
           WHERE k.kullanici_id = ?
           GROUP BY k.id ORDER BY k.ad""",
        (ay_basi, ay_sonu, kullanici_id),
    ).fetchall()
    conn.close()
    sonuc = []
    for s in satirlar:
        limit = s["aylik_limit"]
        sonuc.append({
            "id": s["id"], "ad": s["ad"], "aylik_limit": limit, "harcama": s["harcama"],
            "yuzde": (s["harcama"] / limit * 100) if limit else None,
            "durum": durum_hesapla(s["harcama"], limit),
        })
    return sonuc


def limit_kontrol(kullanici_id, yil, ay, db_path=None):
    """Sadece uyarı veren (%80+) ya da limiti aşan kategorileri döndürür."""
    return [k for k in kategori_harcamalari(kullanici_id, yil, ay, db_path)
            if k["durum"] in ("uyari", "asildi")]


def saglik_skoru(gelir, gider):
    """Tasarruf oranı %20 ve üstüyse 100 puan; %0 ve altıysa 0 puan; arası doğrusal."""
    if gelir <= 0:
        return {"skor": None, "oran": None, "yorum": "Skor için bu ay gelir girmelisin."}
    oran = (gelir - gider) / gelir
    skor = max(0, min(100, round(oran / 0.20 * 100)))
    if skor >= 80:
        yorum = "Çok iyi: gelirinin önemli kısmını biriktiriyorsun."
    elif skor >= 50:
        yorum = "İyi: biraz daha tasarruf edebilirsin."
    elif skor >= 25:
        yorum = "Dikkat: giderlerin gelirine yaklaşıyor."
    else:
        yorum = "Zayıf: giderlerin gelirine çok yakın ya da fazla."
    return {"skor": skor, "oran": oran * 100, "yorum": yorum}
