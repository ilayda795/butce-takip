import pytest

from app import uygulama_olustur
from database import baglan

GECERLI = {"kullanici_adi": "ali", "e_posta": "ali@test.com", "sifre": "sifre1234", "sifre2": "sifre1234"}


@pytest.fixture
def ctx(tmp_path):
    yol = str(tmp_path / "test.db")
    app = uygulama_olustur(yol)
    app.config["TESTING"] = True
    return app.test_client(), yol


def post(client, url, data):
    """CSRF token'ı oturumdan alıp forma ekleyerek POST yapar."""
    client.get("/giris")
    with client.session_transaction() as s:
        token = s["_csrf"]
    return client.post(url, data={**data, "csrf_token": token})


def kayit_ol(client, **degisen):
    return post(client, "/kayit", {**GECERLI, **degisen})


def test_kayit_basarili_ve_ilk_kullanici_admin(ctx):
    client, yol = ctx
    r = kayit_ol(client)
    assert r.status_code == 302
    conn = baglan(yol)
    assert conn.execute("SELECT rol FROM kullanicilar WHERE kullanici_adi='ali'").fetchone()["rol"] == "admin"


def test_ikinci_kullanici_admin_degil(ctx):
    client, yol = ctx
    kayit_ol(client)
    c2 = ctx_yeni_client(yol)
    kayit_ol(c2, kullanici_adi="veli", e_posta="veli@test.com")
    conn = baglan(yol)
    assert conn.execute("SELECT rol FROM kullanicilar WHERE kullanici_adi='veli'").fetchone()["rol"] == "kullanici"


def ctx_yeni_client(yol):
    app = uygulama_olustur(yol)
    app.config["TESTING"] = True
    return app.test_client()


def test_kisa_sifre_reddedilir(ctx):
    client, yol = ctx
    kayit_ol(client, sifre="abc1", sifre2="abc1")
    assert baglan(yol).execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0] == 0


def test_ayni_kullanici_adi_reddedilir(ctx):
    client, yol = ctx
    kayit_ol(client)
    c2 = ctx_yeni_client(yol)
    kayit_ol(c2, e_posta="baska@test.com")
    assert baglan(yol).execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0] == 1


def test_csrf_olmadan_post_reddedilir(ctx):
    client, _ = ctx
    r = client.post("/kayit", data=GECERLI)
    assert r.status_code == 400


def test_sifre_hashli_saklanir(ctx):
    client, yol = ctx
    kayit_ol(client)
    satir = baglan(yol).execute("SELECT sifre_hash FROM kullanicilar").fetchone()
    assert satir["sifre_hash"] != "sifre1234"
    assert "sifre1234" not in satir["sifre_hash"]


def test_varsayilan_kategoriler_olusur(ctx):
    client, yol = ctx
    kayit_ol(client)
    sayi = baglan(yol).execute("SELECT COUNT(*) FROM kategoriler WHERE kullanici_id=1").fetchone()[0]
    assert sayi == 6


def test_giris_dogru_ve_yanlis(ctx):
    client, yol = ctx
    kayit_ol(client)
    c2 = ctx_yeni_client(yol)
    assert post(c2, "/giris", {"kimlik": "ali", "sifre": "yanlis123"}).status_code == 200
    assert post(c2, "/giris", {"kimlik": "ali", "sifre": "sifre1234"}).status_code == 302


def test_giris_yapmadan_profil_yonlendirir(ctx):
    client, _ = ctx
    r = client.get("/profil")
    assert r.status_code == 302 and "/giris" in r.headers["Location"]


def test_cikis_yapinca_profil_kapanir(ctx):
    client, _ = ctx
    kayit_ol(client)
    assert client.get("/profil").status_code == 200
    post(client, "/cikis", {})
    assert client.get("/profil").status_code == 302


def test_sifre_degistir(ctx):
    client, yol = ctx
    kayit_ol(client)
    post(client, "/profil/sifre", {"eski": "sifre1234", "yeni": "yenisifre99", "yeni2": "yenisifre99"})
    c2 = ctx_yeni_client(yol)
    assert post(c2, "/giris", {"kimlik": "ali", "sifre": "yenisifre99"}).status_code == 302


def test_hesap_sil_tum_veriyi_siler(ctx):
    client, yol = ctx
    kayit_ol(client)
    post(client, "/profil/sil", {"sifre": "sifre1234"})
    conn = baglan(yol)
    assert conn.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM kategoriler").fetchone()[0] == 0


def test_normal_kullanici_admin_sayfasina_giremez(ctx):
    client, yol = ctx
    kayit_ol(client)  # admin
    c2 = ctx_yeni_client(yol)
    kayit_ol(c2, kullanici_adi="veli", e_posta="veli@test.com")
    assert c2.get("/admin/kullanicilar").status_code == 403
    assert client.get("/admin/kullanicilar").status_code == 200
