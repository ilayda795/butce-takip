"""Sunum için örnek veri oluşturur.
Kullanım:  python demo_veri.py
Giriş:     kullanıcı adı: demo   şifre: demo1234
Analiz sayfasında abonelik, alışılmadık harcama ve ay sonu tahmini görünür."""
from datetime import date, timedelta

import config
from database import baglan, veritabani_olustur
from services.kullanicilar import kullanici_olustur
from services.taksitler import gun_ayarla

MARKET_TUTARLARI = [220, 310, 180, 260, 340, 200, 290, 240]
MARKET_GUNLERI = [3, 6, 10, 14, 18, 22, 25, 28]


def _ay_kaydir(bugun, geri):
    indeks = bugun.year * 12 + bugun.month - 1 - geri
    return indeks // 12, indeks % 12 + 1


def demo_olustur(db_path=None, bugun=None):
    bugun = bugun or date.today()
    veritabani_olustur(db_path)
    conn = baglan(db_path)
    if conn.execute("SELECT 1 FROM kullanicilar WHERE kullanici_adi = 'demo'").fetchone():
        conn.close()
        return None
    conn.close()
    kid = kullanici_olustur("demo", "demo@ornek.com", "demo1234", db_path)

    conn = baglan(db_path)
    kat = {s["ad"]: s["id"] for s in conn.execute("SELECT id, ad FROM kategoriler WHERE kullanici_id = ?", (kid,))}
    conn.execute("UPDATE kategoriler SET aylik_limit = 3000 WHERE id = ?", (kat["Market"],))

    kayitlar = []   # (tur, tutar, kategori_id, tarih, aciklama)

    def ekle(tur, tutar, kategori, yil, ay, gun, aciklama):
        tarih = gun_ayarla(yil, ay, gun)
        if tarih <= bugun:
            kayitlar.append((tur, tutar, kat.get(kategori), tarih.isoformat(), aciklama))

    for geri in range(3, -1, -1):
        y, m = _ay_kaydir(bugun, geri)
        ekle("gelir", 25000, None, y, m, 1, "Maaş")
        ekle("gider", 12000, "Fatura", y, m, 5, "Kira")
        ekle("gider", 199.99, "Eğlence", y, m, 10, "Netflix")
        ekle("gider", 59.99, "Eğlence", y, m, 12, "Spotify")
        ekle("gider", 650 + 40 * (geri % 2), "Fatura", y, m, 15, "Elektrik faturası")
        for tutar, gun in zip(MARKET_TUTARLARI, MARKET_GUNLERI):
            ekle("gider", tutar, "Market", y, m, gun, "Market alışverişi")
        ekle("gider", 420, "Ulaşım", y, m, 8, "Akbil yükleme")

    # Bu ay alışılmadık yüksek bir market harcaması
    ekle("gider", 2400, "Market", bugun.year, bugun.month, max(1, bugun.day - 1), "Toplu alışveriş")

    conn.executemany(
        "INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih, aciklama) VALUES (?, ?, ?, ?, ?, ?)",
        [(kid, *k) for k in kayitlar],
    )
    # Hedef
    bitis = (bugun + timedelta(days=180)).isoformat()
    conn.execute("INSERT INTO hedefler (kullanici_id, ad, hedef_tutar, biriken_tutar, bitis_tarihi) VALUES (?, 'Tatil', 20000, 6500, ?)", (kid, bitis))
    # Taksit: 4 ay önce başladı, 3 taksit ödenmiş
    y, m = _ay_kaydir(bugun, 3)
    conn.execute(
        """INSERT INTO taksitler (kullanici_id, ad, toplam_tutar, taksit_sayisi, odenen_taksit, ayin_gunu, baslangic_tarihi)
           VALUES (?, 'Telefon', 24000, 12, 3, 15, ?)""", (kid, date(y, m, 1).isoformat()))
    # Aylık ödemeler: yakın günlere denk gelsin
    conn.execute("INSERT INTO tekrarlayan_odemeler (kullanici_id, ad, tutar, ayin_gunu) VALUES (?, 'Kira', 12000, ?)",
                 (kid, (bugun + timedelta(days=2)).day))
    conn.execute("INSERT INTO tekrarlayan_odemeler (kullanici_id, ad, tutar, ayin_gunu) VALUES (?, 'İnternet', 450, ?)",
                 (kid, (bugun + timedelta(days=5)).day))
    conn.commit()
    conn.close()
    return kid


if __name__ == "__main__":
    if demo_olustur() is None:
        print("'demo' kullanıcısı zaten var.")
    else:
        print("Demo verisi hazır. Giriş: demo / demo1234")
