"""Borç / taksit takibi."""
import calendar
from datetime import date

from database import baglan
from services.dogrulama import gecerli_tarih, pozitif_sayi


def gun_ayarla(yil, ay, gun):
    """Ayın günü o ayda yoksa (örn. 31 Şubat) ayın son gününü verir."""
    return date(yil, ay, min(gun, calendar.monthrange(yil, ay)[1]))


def taksit_tarihi(baslangic, ayin_gunu, kacinci):
    """kacinci=0 ilk taksit. Başlangıç ayından itibaren her ay ayin_gunu'nde."""
    indeks = baslangic.year * 12 + (baslangic.month - 1) + kacinci
    return gun_ayarla(indeks // 12, indeks % 12 + 1, ayin_gunu)


def listele(kullanici_id, db_path=None):
    conn = baglan(db_path)
    satirlar = conn.execute(
        "SELECT * FROM taksitler WHERE kullanici_id = ? ORDER BY id DESC", (kullanici_id,)
    ).fetchall()
    conn.close()
    sonuc = []
    for s in satirlar:
        d = dict(s)
        d["taksit_tutari"] = round(d["toplam_tutar"] / d["taksit_sayisi"], 2)
        d["kalan_taksit"] = d["taksit_sayisi"] - d["odenen_taksit"]
        d["kalan_tutar"] = max(0, d["kalan_taksit"] * d["taksit_tutari"])
        d["tamam"] = d["kalan_taksit"] <= 0
        d["yuzde"] = min(100, d["odenen_taksit"] / d["taksit_sayisi"] * 100)
        d["sonraki_tarih"] = None if d["tamam"] else taksit_tarihi(
            date.fromisoformat(d["baslangic_tarihi"]), d["ayin_gunu"], d["odenen_taksit"])
        sonuc.append(d)
    return sonuc


def ekle(kullanici_id, ad, toplam_metin, sayi_metin, gun_metin, baslangic, db_path=None):
    ad = (ad or "").strip()
    hatalar = []
    if not 1 <= len(ad) <= 50:
        hatalar.append("Ad 1-50 karakter olmalı.")
    toplam, hata = pozitif_sayi(toplam_metin, "Toplam tutar")
    if hata:
        hatalar.append(hata)
    try:
        sayi = int(sayi_metin)
        if not 1 <= sayi <= 120:
            raise ValueError
    except (ValueError, TypeError):
        sayi = None
        hatalar.append("Taksit sayısı 1-120 arasında bir tam sayı olmalı.")
    try:
        gun = int(gun_metin)
        if not 1 <= gun <= 31:
            raise ValueError
    except (ValueError, TypeError):
        gun = None
        hatalar.append("Ayın günü 1-31 arasında olmalı.")
    if not gecerli_tarih(baslangic):
        hatalar.append("Başlangıç tarihi geçersiz.")
    if hatalar:
        return hatalar
    conn = baglan(db_path)
    conn.execute(
        """INSERT INTO taksitler (kullanici_id, ad, toplam_tutar, taksit_sayisi, ayin_gunu, baslangic_tarihi)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (kullanici_id, ad, toplam, sayi, gun, baslangic),
    )
    conn.commit()
    conn.close()
    return []


def ode(kullanici_id, taksit_id, db_path=None):
    """Bir taksiti ödendi sayar. Taksit sayısını aşmaz."""
    conn = baglan(db_path)
    imlec = conn.execute(
        """UPDATE taksitler SET odenen_taksit = odenen_taksit + 1
           WHERE id = ? AND kullanici_id = ? AND odenen_taksit < taksit_sayisi""",
        (taksit_id, kullanici_id),
    )
    conn.commit()
    degisen = imlec.rowcount
    conn.close()
    return [] if degisen else ["Taksit bulunamadı ya da zaten tamamlandı."]


def sil(kullanici_id, taksit_id, db_path=None):
    conn = baglan(db_path)
    conn.execute("DELETE FROM taksitler WHERE id = ? AND kullanici_id = ?", (taksit_id, kullanici_id))
    conn.commit()
    conn.close()
