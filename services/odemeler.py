"""Aylık tekrarlayan ödemeler (kira, fatura, abonelik)."""
from datetime import date

from database import baglan
from services.dogrulama import pozitif_sayi
from services.taksitler import gun_ayarla


def sonraki_odeme_tarihi(ayin_gunu, bugun):
    """Bugün dahil, bir sonraki ödeme tarihi."""
    d = gun_ayarla(bugun.year, bugun.month, ayin_gunu)
    if d >= bugun:
        return d
    yil, ay = (bugun.year + 1, 1) if bugun.month == 12 else (bugun.year, bugun.month + 1)
    return gun_ayarla(yil, ay, ayin_gunu)


def listele(kullanici_id, bugun=None, db_path=None):
    bugun = bugun or date.today()
    conn = baglan(db_path)
    satirlar = conn.execute(
        "SELECT * FROM tekrarlayan_odemeler WHERE kullanici_id = ? ORDER BY ayin_gunu, ad", (kullanici_id,)
    ).fetchall()
    conn.close()
    sonuc = []
    for s in satirlar:
        d = dict(s)
        d["sonraki_tarih"] = sonraki_odeme_tarihi(d["ayin_gunu"], bugun)
        d["kalan_gun"] = (d["sonraki_tarih"] - bugun).days
        sonuc.append(d)
    return sonuc


def ekle(kullanici_id, ad, tutar_metin, gun_metin, db_path=None):
    ad = (ad or "").strip()
    hatalar = []
    if not 1 <= len(ad) <= 50:
        hatalar.append("Ad 1-50 karakter olmalı.")
    tutar, hata = pozitif_sayi(tutar_metin)
    if hata:
        hatalar.append(hata)
    try:
        gun = int(gun_metin)
        if not 1 <= gun <= 31:
            raise ValueError
    except (ValueError, TypeError):
        gun = None
        hatalar.append("Ayın günü 1-31 arasında olmalı.")
    if hatalar:
        return hatalar
    conn = baglan(db_path)
    conn.execute(
        "INSERT INTO tekrarlayan_odemeler (kullanici_id, ad, tutar, ayin_gunu) VALUES (?, ?, ?, ?)",
        (kullanici_id, ad, tutar, gun),
    )
    conn.commit()
    conn.close()
    return []


def aktiflik_degistir(kullanici_id, odeme_id, db_path=None):
    conn = baglan(db_path)
    imlec = conn.execute(
        "UPDATE tekrarlayan_odemeler SET aktif = 1 - aktif WHERE id = ? AND kullanici_id = ?",
        (odeme_id, kullanici_id),
    )
    conn.commit()
    degisen = imlec.rowcount
    conn.close()
    return degisen


def sil(kullanici_id, odeme_id, db_path=None):
    conn = baglan(db_path)
    conn.execute("DELETE FROM tekrarlayan_odemeler WHERE id = ? AND kullanici_id = ?", (odeme_id, kullanici_id))
    conn.commit()
    conn.close()


def gider_kaydet(kullanici_id, odeme_id, bugun=None, db_path=None):
    """Aylık ödemeyi bugünkü tarihle gider olarak işlemlere ekler."""
    conn = baglan(db_path)
    try:
        satir = conn.execute(
            "SELECT ad, tutar FROM tekrarlayan_odemeler WHERE id = ? AND kullanici_id = ?",
            (odeme_id, kullanici_id),
        ).fetchone()
        if satir is None:
            return ["Ödeme bulunamadı."]
        tarih = (bugun or date.today()).isoformat()
        conn.execute(
            """INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih, aciklama)
               VALUES (?, 'gider', ?, NULL, ?, ?)""",
            (kullanici_id, satir["tutar"], tarih, satir["ad"][:200]),
        )
        conn.commit()
        return []
    finally:
        conn.close()
