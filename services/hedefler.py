"""Tasarruf hedefleri."""
from database import baglan
from services.dogrulama import gecerli_tarih, pozitif_sayi


def listele(kullanici_id, db_path=None):
    conn = baglan(db_path)
    satirlar = conn.execute(
        "SELECT * FROM hedefler WHERE kullanici_id = ? ORDER BY id DESC", (kullanici_id,)
    ).fetchall()
    conn.close()
    sonuc = []
    for s in satirlar:
        d = dict(s)
        d["yuzde"] = min(100, d["biriken_tutar"] / d["hedef_tutar"] * 100)
        d["kalan"] = max(0, d["hedef_tutar"] - d["biriken_tutar"])
        d["tamam"] = d["biriken_tutar"] >= d["hedef_tutar"]
        sonuc.append(d)
    return sonuc


def ekle(kullanici_id, ad, hedef_tutar_metin, bitis_tarihi, db_path=None):
    ad = (ad or "").strip()
    hatalar = []
    if not 1 <= len(ad) <= 50:
        hatalar.append("Hedef adı 1-50 karakter olmalı.")
    tutar, hata = pozitif_sayi(hedef_tutar_metin, "Hedef tutar")
    if hata:
        hatalar.append(hata)
    if bitis_tarihi and not gecerli_tarih(bitis_tarihi):
        hatalar.append("Bitiş tarihi geçersiz.")
    if hatalar:
        return hatalar
    conn = baglan(db_path)
    conn.execute(
        "INSERT INTO hedefler (kullanici_id, ad, hedef_tutar, bitis_tarihi) VALUES (?, ?, ?, ?)",
        (kullanici_id, ad, tutar, bitis_tarihi or None),
    )
    conn.commit()
    conn.close()
    return []


def para_ekle(kullanici_id, hedef_id, tutar_metin, db_path=None):
    tutar, hata = pozitif_sayi(tutar_metin, "Eklenecek tutar")
    if hata:
        return [hata]
    conn = baglan(db_path)
    imlec = conn.execute(
        "UPDATE hedefler SET biriken_tutar = biriken_tutar + ? WHERE id = ? AND kullanici_id = ?",
        (tutar, hedef_id, kullanici_id),
    )
    conn.commit()
    degisen = imlec.rowcount
    conn.close()
    return [] if degisen else ["Hedef bulunamadı."]


def sil(kullanici_id, hedef_id, db_path=None):
    conn = baglan(db_path)
    conn.execute("DELETE FROM hedefler WHERE id = ? AND kullanici_id = ?", (hedef_id, kullanici_id))
    conn.commit()
    conn.close()
