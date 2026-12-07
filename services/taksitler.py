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
        d["tamam"] = d["kalan_taksit"] <= 0
        d["kalan_tutar"] = 0 if d["tamam"] else round(max(0, d["toplam_tutar"] - d["odenen_taksit"] * d["taksit_tutari"]), 2)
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


def ode(kullanici_id, taksit_id, db_path=None, gider_ekle=True, bugun=None):
    """Bir taksiti ödendi sayar. Taksit sayısını aşmaz ve istenirse gider olarak kaydeder."""
    conn = baglan(db_path)
    try:
        satir = conn.execute(
            """SELECT id, ad, toplam_tutar, taksit_sayisi, odenen_taksit
               FROM taksitler
               WHERE id = ? AND kullanici_id = ? AND odenen_taksit < taksit_sayisi""",
            (taksit_id, kullanici_id),
        ).fetchone()
        if satir is None:
            return ["Taksit bulunamadı ya da zaten tamamlandı."]
        yeni_odenen = satir["odenen_taksit"] + 1
        conn.execute(
            "UPDATE taksitler SET odenen_taksit = ? WHERE id = ? AND kullanici_id = ?",
            (yeni_odenen, taksit_id, kullanici_id),
        )
        if gider_ekle:
            taksit_tutari = round(satir["toplam_tutar"] / satir["taksit_sayisi"], 2)
            if yeni_odenen == satir["taksit_sayisi"]:
                tutar = round(max(0.01, satir["toplam_tutar"] - (yeni_odenen - 1) * taksit_tutari), 2)
            else:
                tutar = taksit_tutari
            tarih = (bugun or date.today()).isoformat()
            aciklama = f"{satir['ad']} ({yeni_odenen}/{satir['taksit_sayisi']}. taksit)"[:200]
            conn.execute(
                """INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih, aciklama)
                   VALUES (?, 'gider', ?, NULL, ?, ?)""",
                (kullanici_id, tutar, tarih, aciklama),
            )
        conn.commit()
        return []
    finally:
        conn.close()


def sil(kullanici_id, taksit_id, db_path=None):
    conn = baglan(db_path)
    conn.execute("DELETE FROM taksitler WHERE id = ? AND kullanici_id = ?", (taksit_id, kullanici_id))
    conn.commit()
    conn.close()
