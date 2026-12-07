"""Gelir/gider işlemleri. Her sorguda kullanici_id kontrolü vardır."""
from services.dogrulama import gecerli_tarih, pozitif_sayi
from services.hesaplar import ay_araligi
from database import baglan


def kategorileri_getir(kullanici_id, db_path=None):
    conn = baglan(db_path)
    satirlar = conn.execute(
        "SELECT id, ad, aylik_limit FROM kategoriler WHERE kullanici_id = ? ORDER BY ad",
        (kullanici_id,),
    ).fetchall()
    conn.close()
    return satirlar


def dogrula(tur, tutar_metin, tarih, kategori_metin, kullanici_id, db_path=None):
    """(hatalar, tutar, kategori_id) döndürür."""
    hatalar, kategori_id = [], None
    if tur not in ("gelir", "gider"):
        hatalar.append("Tür gelir ya da gider olmalı.")
    tutar, hata = pozitif_sayi(tutar_metin)
    if hata:
        hatalar.append(hata)
    if not gecerli_tarih(tarih):
        hatalar.append("Tarih geçersiz.")
    if kategori_metin:
        try:
            kategori_id = int(kategori_metin)
        except ValueError:
            hatalar.append("Kategori geçersiz.")
        else:
            conn = baglan(db_path)
            var = conn.execute(
                "SELECT 1 FROM kategoriler WHERE id = ? AND kullanici_id = ?",
                (kategori_id, kullanici_id),
            ).fetchone()
            conn.close()
            if not var:
                hatalar.append("Kategori geçersiz.")
    return hatalar, tutar, kategori_id


def islem_ekle(kullanici_id, tur, tutar, kategori_id, tarih, aciklama, db_path=None):
    conn = baglan(db_path)
    conn.execute(
        """INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih, aciklama)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (kullanici_id, tur, tutar, kategori_id, tarih, aciklama),
    )
    conn.commit()
    conn.close()


def islem_getir(kullanici_id, islem_id, db_path=None):
    conn = baglan(db_path)
    satir = conn.execute(
        "SELECT * FROM islemler WHERE id = ? AND kullanici_id = ?",
        (islem_id, kullanici_id),
    ).fetchone()
    conn.close()
    return satir


def islem_guncelle(kullanici_id, islem_id, tur, tutar, kategori_id, tarih, aciklama, db_path=None):
    conn = baglan(db_path)
    imlec = conn.execute(
        """UPDATE islemler SET tur = ?, tutar = ?, kategori_id = ?, tarih = ?, aciklama = ?
           WHERE id = ? AND kullanici_id = ?""",
        (tur, tutar, kategori_id, tarih, aciklama, islem_id, kullanici_id),
    )
    conn.commit()
    degisen = imlec.rowcount
    conn.close()
    return degisen


def islemleri_listele(kullanici_id, yil, ay, db_path=None):
    ay_basi, ay_sonu = ay_araligi(yil, ay)
    conn = baglan(db_path)
    satirlar = conn.execute(
        """SELECT i.id, i.tur, i.tutar, i.tarih, i.aciklama, k.ad AS kategori
           FROM islemler i LEFT JOIN kategoriler k ON k.id = i.kategori_id
           WHERE i.kullanici_id = ? AND i.tarih >= ? AND i.tarih < ?
           ORDER BY i.tarih DESC, i.id DESC""",
        (kullanici_id, ay_basi, ay_sonu),
    ).fetchall()
    conn.close()
    return satirlar


def islem_sil(kullanici_id, islem_id, db_path=None):
    """Sadece kendi kaydını siler (kullanici_id kontrolü şart)."""
    conn = baglan(db_path)
    conn.execute("DELETE FROM islemler WHERE id = ? AND kullanici_id = ?", (islem_id, kullanici_id))
    conn.commit()
    conn.close()
