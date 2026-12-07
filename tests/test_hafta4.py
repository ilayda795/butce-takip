from datetime import date

import pytest

from app import uygulama_olustur
from database import baglan
from demo_veri import demo_olustur
from services import odemeler, taksitler
from services.analiz import abonelik_tespiti, anormal_harcamalar, ay_sonu_tahmini
from services.hatirlatma import yaklasan_odemeler


@pytest.fixture
def yol(tmp_path):
    yol = str(tmp_path / "test.db")
    uygulama_olustur(yol)
    return yol


def yeni_client(yol):
    app = uygulama_olustur(yol)
    app.config["TESTING"] = True
    return app.test_client()


def post(c, url, data):
    c.get("/giris")
    with c.session_transaction() as s:
        token = s["_csrf"]
    return c.post(url, data={**data, "csrf_token": token})


def kullanici_ac(yol, ad="ali"):
    c = yeni_client(yol)
    post(c, "/kayit", {"kullanici_adi": ad, "e_posta": f"{ad}@test.com", "sifre": "sifre1234", "sifre2": "sifre1234"})
    return c


def sorgu(yol, sql, args=()):
    conn = baglan(yol)
    s = conn.execute(sql, args).fetchall()
    conn.close()
    return s


def test_sonraki_odeme_tarihi():
    assert odemeler.sonraki_odeme_tarihi(15, date(2026, 11, 10)) == date(2026, 11, 15)
    assert odemeler.sonraki_odeme_tarihi(15, date(2026, 11, 15)) == date(2026, 11, 15)
    assert odemeler.sonraki_odeme_tarihi(5, date(2026, 11, 10)) == date(2026, 12, 5)
    assert odemeler.sonraki_odeme_tarihi(5, date(2026, 12, 10)) == date(2027, 1, 5)
    assert odemeler.sonraki_odeme_tarihi(31, date(2027, 2, 10)) == date(2027, 2, 28)


def test_odeme_ekle_dogrulama(yol):
    c = kullanici_ac(yol)
    post(c, "/odemeler/ekle", {"ad": "Kira", "tutar": "12000", "gun": "5"})
    post(c, "/odemeler/ekle", {"ad": "Hatali", "tutar": "-1", "gun": "5"})
    post(c, "/odemeler/ekle", {"ad": "Hatali2", "tutar": "100", "gun": "40"})
    assert [r["ad"] for r in sorgu(yol, "SELECT ad FROM tekrarlayan_odemeler")] == ["Kira"]


def test_baskasinin_odemesi_degistirilemez(yol):
    c1 = kullanici_ac(yol, "ali")
    post(c1, "/odemeler/ekle", {"ad": "Kira", "tutar": "12000", "gun": "5"})
    c2 = kullanici_ac(yol, "veli")
    post(c2, "/odemeler/1/durum", {})
    post(c2, "/odemeler/1/sil", {})
    satir = sorgu(yol, "SELECT aktif FROM tekrarlayan_odemeler")
    assert len(satir) == 1 and satir[0]["aktif"] == 1


def test_odeme_pasif_yapilir_ve_yaklasanda_gorunmez(yol):
    c = kullanici_ac(yol)
    post(c, "/odemeler/ekle", {"ad": "Kira", "tutar": "12000", "gun": "15"})
    bugun = date(2026, 11, 13)
    assert len(yaklasan_odemeler(1, 7, bugun, yol)) == 1
    post(c, "/odemeler/1/durum", {})
    assert yaklasan_odemeler(1, 7, bugun, yol) == []


def test_yaklasan_odemeler_sinir_ve_siralama(yol):
    kullanici_ac(yol)
    odemeler.ekle(1, "Yakin", "100", "14", yol)
    odemeler.ekle(1, "Uzak", "100", "30", yol)
    odemeler.ekle(1, "Bugun", "100", "13", yol)
    sonuc = yaklasan_odemeler(1, 7, date(2026, 11, 13), yol)
    assert [s["ad"] for s in sonuc] == ["Bugun", "Yakin"]


def test_taksit_tarihleri_ve_odeme(yol):
    kullanici_ac(yol)
    assert taksitler.ekle(1, "Telefon", "24000", "12", "15", "2026-10-01", yol) == []
    t = taksitler.listele(1, yol)[0]
    assert t["taksit_tutari"] == 2000 and t["sonraki_tarih"] == date(2026, 10, 15)
    taksitler.ode(1, 1, yol)
    t = taksitler.listele(1, yol)[0]
    assert t["odenen_taksit"] == 1 and t["kalan_tutar"] == 22000 and t["sonraki_tarih"] == date(2026, 11, 15)


def test_taksit_sayisini_asmaz_ve_yilbasi(yol):
    kullanici_ac(yol)
    taksitler.ekle(1, "Kucuk", "300", "3", "31", "2026-12-01", yol)
    for _ in range(5):
        taksitler.ode(1, 1, yol)
    t = taksitler.listele(1, yol)[0]
    assert t["odenen_taksit"] == 3 and t["tamam"] and t["sonraki_tarih"] is None
    taksitler.ekle(1, "Yil", "300", "3", "31", "2026-12-01", yol)
    y = [x for x in taksitler.listele(1, yol) if x["ad"] == "Yil"][0]
    assert y["sonraki_tarih"] == date(2026, 12, 31)
    assert taksitler.taksit_tarihi(date(2026, 12, 1), 31, 2) == date(2027, 2, 28)


def test_taksit_dogrulama_ve_izolasyon(yol):
    c1 = kullanici_ac(yol, "ali")
    post(c1, "/taksitler/ekle", {"ad": "T", "toplam": "1000", "sayi": "0", "gun": "5", "baslangic": "2026-10-01"})
    post(c1, "/taksitler/ekle", {"ad": "T", "toplam": "1000", "sayi": "4", "gun": "5", "baslangic": "gecersiz"})
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM taksitler")[0]["n"] == 0
    post(c1, "/taksitler/ekle", {"ad": "T", "toplam": "1000", "sayi": "4", "gun": "5", "baslangic": "2026-10-01"})
    c2 = kullanici_ac(yol, "veli")
    post(c2, "/taksitler/1/ode", {})
    post(c2, "/taksitler/1/sil", {})
    s = sorgu(yol, "SELECT odenen_taksit FROM taksitler")
    assert len(s) == 1 and s[0]["odenen_taksit"] == 0


def test_yaklasan_taksit_gorunur(yol):
    kullanici_ac(yol)
    taksitler.ekle(1, "Telefon", "1200", "12", "15", "2026-11-01", yol)
    sonuc = yaklasan_odemeler(1, 7, date(2026, 11, 13), yol)
    assert len(sonuc) == 1 and sonuc[0]["tur"] == "Taksit" and sonuc[0]["tutar"] == 100


def test_ay_sonu_tahmini(yol):
    kullanici_ac(yol)
    conn = baglan(yol)
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gider',1000,'2026-11-05')")
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gelir',20000,'2026-11-01')")
    conn.commit()
    conn.close()
    t = ay_sonu_tahmini(1, 2026, 11, date(2026, 11, 10), yol)
    assert t["tahmini_gider"] == 3000 and t["tahmini_kalan"] == 17000
    assert ay_sonu_tahmini(1, 2026, 10, date(2026, 11, 10), yol)["tahmini_gider"] == 0


def test_demo_veri_analizleri(yol):
    bugun = date(2026, 11, 20)
    assert demo_olustur(yol, bugun) == 1
    assert demo_olustur(yol, bugun) is None   # ikinci kez oluşturmaz
    adlar = [a["ad"] for a in abonelik_tespiti(1, bugun, yol)]
    assert "Netflix" in adlar and "Spotify" in adlar
    anormal = anormal_harcamalar(1, 2026, 11, db_path=yol)
    assert len(anormal) == 1 and anormal[0]["tutar"] == 2400
    assert any(y["ad"] == "Kira" for y in yaklasan_odemeler(1, 7, bugun, yol))


def test_market_abonelik_sayilmaz(yol):
    bugun = date(2026, 11, 20)
    demo_olustur(yol, bugun)
    assert "Market alışverişi" not in [a["ad"] for a in abonelik_tespiti(1, bugun, yol)]


def test_eski_abonelik_listelenmez(yol):
    kullanici_ac(yol)
    conn = baglan(yol)
    for tarih in ("2026-05-10", "2026-06-10", "2026-07-10"):
        conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih, aciklama) VALUES (1,'gider',100,?, 'Eski abonelik')", (tarih,))
    conn.commit()
    conn.close()
    assert abonelik_tespiti(1, date(2026, 11, 20), yol) == []
    assert len(abonelik_tespiti(1, date(2026, 8, 20), yol)) == 1


def test_farkli_tutar_abonelik_degil(yol):
    kullanici_ac(yol)
    conn = baglan(yol)
    for tarih, tutar in (("2026-09-10", 100), ("2026-10-10", 300), ("2026-11-10", 100)):
        conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih, aciklama) VALUES (1,'gider',?,?, 'Degisken')", (tutar, tarih))
    conn.commit()
    conn.close()
    assert abonelik_tespiti(1, date(2026, 11, 20), yol) == []


def test_hafta4_sayfalari(yol):
    c = kullanici_ac(yol)
    post(c, "/odemeler/ekle", {"ad": "Kira", "tutar": "12000", "gun": "5"})
    post(c, "/taksitler/ekle", {"ad": "T", "toplam": "1000", "sayi": "4", "gun": "5", "baslangic": "2026-10-01"})
    for adres in ("/odemeler", "/taksitler", "/analiz", "/"):
        assert c.get(adres).status_code == 200
    assert "Kira" in c.get("/odemeler").data.decode()


def test_taksit_ve_odeme_otomatik_gider_kaydeder(yol):
    c1 = kullanici_ac(yol, "ali")
    taksitler.ekle(1, "Kulaklık", "1000", "3", "10", "2026-11-01", yol)
    assert taksitler.listele(1, yol)[0]["kalan_tutar"] == 1000
    for _ in range(3):
        taksitler.ode(1, 1, yol, bugun=date(2026, 11, 10))
    tutarlar = [r["tutar"] for r in sorgu(yol, "SELECT tutar FROM islemler WHERE kullanici_id = 1 ORDER BY id")]
    assert tutarlar == [333.33, 333.33, 333.34] and sum(tutarlar) == 1000

    post(c1, "/odemeler/ekle", {"ad": "İnternet", "tutar": "450", "gun": "15"})
    post(c1, "/odemeler/1/ode", {})
    c2 = kullanici_ac(yol, "veli")
    post(c2, "/odemeler/1/ode", {})  # başkasının ödemesini kaydedemez
    assert len(sorgu(yol, "SELECT * FROM islemler WHERE aciklama = 'İnternet'")) == 1
    assert len(sorgu(yol, "SELECT * FROM islemler WHERE kullanici_id = 2")) == 0
