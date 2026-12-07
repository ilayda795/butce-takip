"""Gelir/gider işlemleri. Her sorguda kullanici_id kontrolü vardır."""
from services.dogrulama import gecerli_tarih, pozitif_sayi, sadelestir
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


def islemleri_listele(kullanici_id, yil, ay, db_path=None, arama="", tur="", kategori_id=""):
    ay_basi, ay_sonu = ay_araligi(yil, ay)
    kosullar = ["i.kullanici_id = ?", "i.tarih >= ?", "i.tarih < ?"]
    paramlar = [kullanici_id, ay_basi, ay_sonu]
    if tur in ("gelir", "gider"):
        kosullar.append("i.tur = ?")
        paramlar.append(tur)
    if kategori_id == "yok":
        kosullar.append("i.kategori_id IS NULL")
    elif kategori_id:
        try:
            kid_int = int(kategori_id)
        except ValueError:
            kid_int = None
        if kid_int is not None:
            kosullar.append("i.kategori_id = ?")
            paramlar.append(kid_int)
    conn = baglan(db_path)
    satirlar = conn.execute(
        f"""SELECT i.id, i.tur, i.tutar, i.tarih, i.aciklama, k.ad AS kategori
            FROM islemler i LEFT JOIN kategoriler k ON k.id = i.kategori_id
            WHERE {' AND '.join(kosullar)}
            ORDER BY i.tarih DESC, i.id DESC""",
        tuple(paramlar),
    ).fetchall()
    conn.close()
    aranan = sadelestir(arama)
    if not aranan:
        return satirlar
    return [
        s for s in satirlar
        if aranan in sadelestir(s["aciklama"]) or aranan in sadelestir(s["kategori"])
    ]


def islem_sil(kullanici_id, islem_id, db_path=None):
    """Sadece kendi kaydını siler (kullanici_id kontrolü şart)."""
    conn = baglan(db_path)
    conn.execute("DELETE FROM islemler WHERE id = ? AND kullanici_id = ?", (islem_id, kullanici_id))
    conn.commit()
    conn.close()
