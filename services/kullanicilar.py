"""Kullanıcı işlemleri (veritabanı + doğrulama). Route'lar sadece bunları çağırır."""
import re
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from database import baglan

VARSAYILAN_KATEGORILER = ["Market", "Fatura", "Ulaşım", "Eğlence", "Sağlık", "Diğer"]
KULLANICI_ADI_DESEN = re.compile(r"^[A-Za-z0-9_]{3,30}$")
EPOSTA_DESEN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_SIFRE = 8


def _sifre_hatalari(sifre):
    hatalar = []
    if len(sifre) < MIN_SIFRE:
        hatalar.append(f"Şifre en az {MIN_SIFRE} karakter olmalı.")
    elif sifre.isdigit() or sifre.isalpha():
        hatalar.append("Şifre hem harf hem rakam içermeli.")
    return hatalar


def _profil_hatalari(kullanici_adi, e_posta):
    hatalar = []
    if not KULLANICI_ADI_DESEN.match(kullanici_adi):
        hatalar.append("Kullanıcı adı 3-30 karakter olmalı (harf, rakam, alt çizgi).")
    if not EPOSTA_DESEN.match(e_posta):
        hatalar.append("Geçerli bir e-posta gir.")
    return hatalar


def dogrula_kayit(kullanici_adi, e_posta, sifre, sifre2):
    hatalar = _profil_hatalari(kullanici_adi, e_posta)
    hatalar += _sifre_hatalari(sifre)
    if sifre != sifre2:
        hatalar.append("Şifreler aynı değil.")
    return hatalar


def _cakisma_var_mi(conn, kullanici_adi, e_posta, haric_id=0):
    satir = conn.execute(
        """SELECT 1 FROM kullanicilar
           WHERE (lower(kullanici_adi) = lower(?) OR e_posta = ?) AND id != ?""",
        (kullanici_adi, e_posta, haric_id),
    ).fetchone()
    return satir is not None


def kullanici_olustur(kullanici_adi, e_posta, sifre, db_path=None):
    """Yeni kullanıcı ekler, id döndürür. İlk kayıt olan admin olur."""
    e_posta = e_posta.lower()
    conn = baglan(db_path)
    try:
        if _cakisma_var_mi(conn, kullanici_adi, e_posta):
            raise ValueError("Bu kullanıcı adı veya e-posta zaten kayıtlı.")
        sayi = conn.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0]
        rol = "admin" if sayi == 0 else "kullanici"
        imlec = conn.execute(
            "INSERT INTO kullanicilar (kullanici_adi, e_posta, sifre_hash, rol) VALUES (?, ?, ?, ?)",
            (kullanici_adi, e_posta, generate_password_hash(sifre), rol),
        )
        kid = imlec.lastrowid
        conn.executemany(
            "INSERT INTO kategoriler (kullanici_id, ad) VALUES (?, ?)",
            [(kid, ad) for ad in VARSAYILAN_KATEGORILER],
        )
        conn.commit()
        return kid
    except sqlite3.IntegrityError:
        raise ValueError("Bu kullanıcı adı veya e-posta zaten kayıtlı.")
    finally:
        conn.close()


def kullanici_getir(kullanici_id, db_path=None):
    conn = baglan(db_path)
    satir = conn.execute(
        "SELECT id, kullanici_adi, e_posta, rol, olusturma_tarihi FROM kullanicilar WHERE id = ?",
        (kullanici_id,),
    ).fetchone()
    conn.close()
    return satir


def giris_kontrol(kimlik, sifre, db_path=None):
    """Kullanıcı adı ya da e-posta + şifre doğruysa kullanıcıyı döndürür, değilse None."""
    conn = baglan(db_path)
    satir = conn.execute(
        "SELECT * FROM kullanicilar WHERE lower(kullanici_adi) = lower(?) OR e_posta = lower(?)",
        (kimlik, kimlik),
    ).fetchone()
    conn.close()
    if satir and check_password_hash(satir["sifre_hash"], sifre):
        return satir
    return None


def profil_guncelle(kullanici_id, kullanici_adi, e_posta, db_path=None):
    """Hata listesi döndürür (boşsa başarılı)."""
    e_posta = e_posta.lower()
    hatalar = _profil_hatalari(kullanici_adi, e_posta)
    if hatalar:
        return hatalar
    conn = baglan(db_path)
    try:
        if _cakisma_var_mi(conn, kullanici_adi, e_posta, haric_id=kullanici_id):
            return ["Bu kullanıcı adı veya e-posta başkası tarafından kullanılıyor."]
        conn.execute(
            "UPDATE kullanicilar SET kullanici_adi = ?, e_posta = ? WHERE id = ?",
            (kullanici_adi, e_posta, kullanici_id),
        )
        conn.commit()
        return []
    finally:
        conn.close()


def sifre_degistir(kullanici_id, eski, yeni, yeni2, db_path=None):
    """Hata listesi döndürür (boşsa başarılı)."""
    conn = baglan(db_path)
    try:
        satir = conn.execute("SELECT sifre_hash FROM kullanicilar WHERE id = ?", (kullanici_id,)).fetchone()
        if not satir or not check_password_hash(satir["sifre_hash"], eski):
            return ["Mevcut şifre yanlış."]
        hatalar = _sifre_hatalari(yeni)
        if yeni != yeni2:
            hatalar.append("Yeni şifreler aynı değil.")
        if hatalar:
            return hatalar
        conn.execute(
            "UPDATE kullanicilar SET sifre_hash = ? WHERE id = ?",
            (generate_password_hash(yeni), kullanici_id),
        )
        conn.commit()
        return []
    finally:
        conn.close()


def sifre_dogru_mu(kullanici_id, sifre, db_path=None):
    conn = baglan(db_path)
    satir = conn.execute("SELECT sifre_hash FROM kullanicilar WHERE id = ?", (kullanici_id,)).fetchone()
    conn.close()
    return bool(satir) and check_password_hash(satir["sifre_hash"], sifre)


def hesap_sil(kullanici_id, db_path=None):
    """Kullanıcıyı siler. ON DELETE CASCADE ile tüm verileri de silinir."""
    conn = baglan(db_path)
    conn.execute("DELETE FROM kullanicilar WHERE id = ?", (kullanici_id,))
    conn.commit()
    conn.close()


def tum_kullanicilar(db_path=None):
    conn = baglan(db_path)
    satirlar = conn.execute(
        "SELECT id, kullanici_adi, e_posta, rol, olusturma_tarihi FROM kullanicilar ORDER BY id"
    ).fetchall()
    conn.close()
    return satirlar
