import sqlite3
import pytest
from database import baglan, veritabani_olustur
from services.hesaplar import aylik_ozet


@pytest.fixture
def db(tmp_path):
    yol = str(tmp_path / "test.db")
    veritabani_olustur(yol)
    conn = baglan(yol)
    conn.execute("INSERT INTO kullanicilar (kullanici_adi, e_posta, sifre_hash) VALUES ('ali','a@a.com','x')")
    conn.execute("INSERT INTO kullanicilar (kullanici_adi, e_posta, sifre_hash) VALUES ('veli','v@v.com','x')")
    conn.commit()
    conn.close()
    return yol


def test_tablolar_olusur(db):
    conn = baglan(db)
    tablolar = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"kullanicilar", "kategoriler", "islemler", "tekrarlayan_odemeler", "hedefler", "taksitler"} <= tablolar


def test_ayni_kullanici_adi_olmaz(db):
    conn = baglan(db)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO kullanicilar (kullanici_adi, e_posta, sifre_hash) VALUES ('ali','b@b.com','x')")


def test_aylik_ozet_sadece_kendi_verisi(db):
    conn = baglan(db)
    conn.executemany(
        "INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (?,?,?,?)",
        [(1, "gelir", 1000, "2026-10-01"), (1, "gider", 300, "2026-10-05"), (2, "gider", 999, "2026-10-05")],
    )
    conn.commit()
    conn.close()
    assert aylik_ozet(1, 2026, 10, db) == {"gelir": 1000, "gider": 300, "kalan": 700}
