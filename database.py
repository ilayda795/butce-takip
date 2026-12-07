import sqlite3
import config

SEMA = """
CREATE TABLE IF NOT EXISTS kullanicilar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_adi TEXT NOT NULL UNIQUE,
    e_posta TEXT NOT NULL UNIQUE,
    sifre_hash TEXT NOT NULL,
    rol TEXT NOT NULL DEFAULT 'kullanici',   -- 'kullanici' veya 'admin'
    olusturma_tarihi TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS kategoriler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id INTEGER NOT NULL,
    ad TEXT NOT NULL,
    aylik_limit REAL,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS islemler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id INTEGER NOT NULL,
    tur TEXT NOT NULL CHECK (tur IN ('gelir', 'gider')),
    tutar REAL NOT NULL CHECK (tutar > 0),
    kategori_id INTEGER,
    tarih TEXT NOT NULL,                      -- YYYY-MM-DD
    aciklama TEXT,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE,
    FOREIGN KEY (kategori_id) REFERENCES kategoriler(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS tekrarlayan_odemeler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id INTEGER NOT NULL,
    ad TEXT NOT NULL,
    tutar REAL NOT NULL CHECK (tutar > 0),
    ayin_gunu INTEGER NOT NULL CHECK (ayin_gunu BETWEEN 1 AND 31),
    aktif INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS hedefler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id INTEGER NOT NULL,
    ad TEXT NOT NULL,
    hedef_tutar REAL NOT NULL CHECK (hedef_tutar > 0),
    biriken_tutar REAL NOT NULL DEFAULT 0,
    bitis_tarihi TEXT,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS taksitler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id INTEGER NOT NULL,
    ad TEXT NOT NULL,
    toplam_tutar REAL NOT NULL CHECK (toplam_tutar > 0),
    taksit_sayisi INTEGER NOT NULL CHECK (taksit_sayisi > 0),
    odenen_taksit INTEGER NOT NULL DEFAULT 0,
    ayin_gunu INTEGER NOT NULL CHECK (ayin_gunu BETWEEN 1 AND 31),
    baslangic_tarihi TEXT NOT NULL,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS belgeler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id INTEGER NOT NULL,
    ad TEXT NOT NULL,
    yuklenme_tarihi TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS belge_parcalari (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    belge_id INTEGER NOT NULL,
    kullanici_id INTEGER NOT NULL,
    sira INTEGER NOT NULL,
    metin TEXT NOT NULL,
    FOREIGN KEY (belge_id) REFERENCES belgeler(id) ON DELETE CASCADE,
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar(id) ON DELETE CASCADE
);
"""


def baglan(db_path=None):
    """Veritabanı bağlantısı döndürür. Satırlara sütun adıyla erişilir: satir["tutar"]"""
    conn = sqlite3.connect(db_path or config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def veritabani_olustur(db_path=None):
    conn = baglan(db_path)
    conn.executescript(SEMA)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    veritabani_olustur()
    print("Veritabanı hazır:", config.DB_PATH)
