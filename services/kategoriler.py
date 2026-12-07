"""Kategori işlemleri ve aylık limitler."""
from database import baglan
from services.dogrulama import pozitif_sayi


def _limit_oku(metin):
    """Boşsa (None, None) = limit yok. Doluysa pozitif sayı olmalı."""
    metin = (metin or "").strip()
    if not metin:
        return None, None
    return pozitif_sayi(metin, "Limit")


def ekle(kullanici_id, ad, limit_metin, db_path=None):
    """Hata listesi döndürür (boşsa başarılı)."""
    ad = (ad or "").strip()
    hatalar = []
    if not 1 <= len(ad) <= 30:
        hatalar.append("Kategori adı 1-30 karakter olmalı.")
    limit, hata = _limit_oku(limit_metin)
    if hata:
        hatalar.append(hata)
    if hatalar:
        return hatalar
    conn = baglan(db_path)
    try:
        var = conn.execute(
            "SELECT 1 FROM kategoriler WHERE kullanici_id = ? AND lower(ad) = lower(?)",
            (kullanici_id, ad),
        ).fetchone()
        if var:
            return ["Bu kategori zaten var."]
        conn.execute(
            "INSERT INTO kategoriler (kullanici_id, ad, aylik_limit) VALUES (?, ?, ?)",
            (kullanici_id, ad, limit),
        )
        conn.commit()
        return []
    finally:
        conn.close()


def limit_guncelle(kullanici_id, kategori_id, limit_metin, db_path=None):
    """Boş bırakılırsa limit kaldırılır."""
    limit, hata = _limit_oku(limit_metin)
    if hata:
        return [hata]
    conn = baglan(db_path)
    imlec = conn.execute(
        "UPDATE kategoriler SET aylik_limit = ? WHERE id = ? AND kullanici_id = ?",
        (limit, kategori_id, kullanici_id),
    )
    conn.commit()
    degisen = imlec.rowcount
    conn.close()
    return [] if degisen else ["Kategori bulunamadı."]


def sil(kullanici_id, kategori_id, db_path=None):
    """Kategori silinir, işlemler kalır (kategorisiz olur)."""
    conn = baglan(db_path)
    conn.execute("DELETE FROM kategoriler WHERE id = ? AND kullanici_id = ?", (kategori_id, kullanici_id))
    conn.commit()
    conn.close()
