import pytest

from app import uygulama_olustur
from database import baglan
from services import hedefler as hedef_servisi
from services.hesaplar import ay_karsilastirma, limit_kontrol, saglik_skoru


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


def satirlar(yol, sorgu, args=()):
    conn = baglan(yol)
    sonuc = conn.execute(sorgu, args).fetchall()
    conn.close()
    return sonuc


GIDER = {"tur": "gider", "tutar": "250,50", "kategori_id": "1", "tarih": "2026-11-02", "aciklama": "migros"}


def test_islem_ekle_ve_listele(yol):
    c = kullanici_ac(yol)
    post(c, "/islemler/yeni", GIDER)
    satir = satirlar(yol, "SELECT * FROM islemler")[0]
    assert satir["tutar"] == 250.5 and satir["kullanici_id"] == 1
    assert "migros" in c.get("/islemler?ay=2026-11").data.decode()


def test_eksi_ve_harfli_tutar_reddedilir(yol):
    c = kullanici_ac(yol)
    post(c, "/islemler/yeni", {**GIDER, "tutar": "-5"})
    post(c, "/islemler/yeni", {**GIDER, "tutar": "abc"})
    post(c, "/islemler/yeni", {**GIDER, "tarih": "2026-13-45"})
    assert satirlar(yol, "SELECT COUNT(*) AS n FROM islemler")[0]["n"] == 0


def test_baskasinin_kategorisi_kullanilamaz(yol):
    kullanici_ac(yol, "ali")
    c2 = kullanici_ac(yol, "veli")
    post(c2, "/islemler/yeni", GIDER)  # kategori 1, Ali'nin
    assert satirlar(yol, "SELECT COUNT(*) AS n FROM islemler")[0]["n"] == 0


def test_baskasinin_kaydi_silinemez_ve_duzenlenemez(yol):
    c1 = kullanici_ac(yol, "ali")
    post(c1, "/islemler/yeni", GIDER)
    c2 = kullanici_ac(yol, "veli")
    post(c2, "/islemler/1/sil", {})
    assert satirlar(yol, "SELECT COUNT(*) AS n FROM islemler")[0]["n"] == 1
    assert c2.get("/islemler/1/duzenle").status_code == 404


def test_islem_duzenle(yol):
    c = kullanici_ac(yol)
    post(c, "/islemler/yeni", GIDER)
    post(c, "/islemler/1/duzenle", {**GIDER, "tutar": "300"})
    assert satirlar(yol, "SELECT tutar FROM islemler")[0]["tutar"] == 300


def test_giris_yapmadan_islemler_kapali(yol):
    c = yeni_client(yol)
    r = c.get("/islemler")
    assert r.status_code == 302 and "/giris" in r.headers["Location"]


def test_limit_uyari_ve_asildi(yol):
    kullanici_ac(yol)
    conn = baglan(yol)
    conn.execute("UPDATE kategoriler SET aylik_limit = 1000 WHERE id = 1")
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih) VALUES (1,'gider',850,1,'2026-11-05')")
    conn.commit()
    assert limit_kontrol(1, 2026, 11, yol)[0]["durum"] == "uyari"
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih) VALUES (1,'gider',150,1,'2026-11-06')")
    conn.commit()
    conn.close()
    assert limit_kontrol(1, 2026, 11, yol)[0]["durum"] == "asildi"
    assert limit_kontrol(1, 2026, 10, yol) == []


def test_ay_karsilastirma(yol):
    kullanici_ac(yol)
    conn = baglan(yol)
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gider',100,'2026-10-10')")
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gider',150,'2026-11-10')")
    conn.commit()
    conn.close()
    k = ay_karsilastirma(1, 2026, 11, yol)
    assert k["gider_fark"] == 50 and k["gider_yuzde"] == 50


def test_yil_basi_karsilastirma(yol):
    kullanici_ac(yol)
    conn = baglan(yol)
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gider',200,'2026-12-31')")
    conn.commit()
    conn.close()
    assert ay_karsilastirma(1, 2027, 1, yol)["once"]["gider"] == 200


def test_saglik_skoru():
    assert saglik_skoru(1000, 800)["skor"] == 100
    assert saglik_skoru(1000, 900)["skor"] == 50
    assert saglik_skoru(1000, 1500)["skor"] == 0
    assert saglik_skoru(0, 100)["skor"] is None


def test_hedef_ekle_ve_birikim(yol):
    c = kullanici_ac(yol)
    post(c, "/hedefler/ekle", {"ad": "Tatil", "hedef_tutar": "20000", "bitis_tarihi": "2027-06-01"})
    post(c, "/hedefler/1/para", {"tutar": "5000"})
    h = hedef_servisi.listele(1, yol)[0]
    assert h["biriken_tutar"] == 5000 and h["yuzde"] == 25


def test_baskasinin_hedefine_para_eklenemez(yol):
    c1 = kullanici_ac(yol, "ali")
    post(c1, "/hedefler/ekle", {"ad": "Tatil", "hedef_tutar": "20000"})
    c2 = kullanici_ac(yol, "veli")
    post(c2, "/hedefler/1/para", {"tutar": "5000"})
    assert hedef_servisi.listele(1, yol)[0]["biriken_tutar"] == 0


def test_kategori_ekle_tekrar_ve_silince_islem_kalir(yol):
    c = kullanici_ac(yol)
    post(c, "/kategoriler/ekle", {"ad": "Kira", "limit": "5000"})
    post(c, "/kategoriler/ekle", {"ad": "kira", "limit": ""})
    assert satirlar(yol, "SELECT COUNT(*) AS n FROM kategoriler WHERE kullanici_id=1 AND lower(ad)='kira'")[0]["n"] == 1
    post(c, "/islemler/yeni", GIDER)
    post(c, "/kategoriler/1/sil", {})
    satir = satirlar(yol, "SELECT * FROM islemler")[0]
    assert satir["kategori_id"] is None


def test_ana_sayfa_giris_sonrasi(yol):
    c = kullanici_ac(yol)
    r = c.get("/")
    assert r.status_code == 200 and "Hoş geldin" in r.data.decode()
    for adres in ("/islemler", "/kategoriler", "/hedefler", "/islemler/yeni"):
        assert c.get(adres).status_code == 200


def test_islem_filtreleme_ve_silme_ayi_korur(yol):
    c = kullanici_ac(yol)
    post(c, "/islemler/yeni", GIDER)
    post(c, "/islemler/yeni", {"tur": "gelir", "tutar": "5000", "kategori_id": "", "tarih": "2026-11-01", "aciklama": "ek iş"})
    sayfa = c.get("/islemler?ay=2026-11&q=MİGROS&tur=gider").data.decode()
    assert "migros" in sayfa and "ek iş" not in sayfa
    kategorisiz = c.get("/islemler?ay=2026-11&kategori_id=yok").data.decode()
    assert "ek iş" in kategorisiz and "migros" not in kategorisiz
    r = post(c, "/islemler/1/sil", {})
    assert r.status_code == 302 and "ay=2026-11" in r.headers["Location"]
