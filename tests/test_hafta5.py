import io
from datetime import date
from types import SimpleNamespace as NS

import pytest

import config
from app import uygulama_olustur
from database import baglan
from demo_veri import demo_olustur
from services import agent, belgeler
from services.agent import AracKutusu
from services.grafik import aylik_seri, kategori_dagilimi
from services.tavsiye import tavsiye_al


# ---------- yardımcılar ----------
def metin(t):
    return NS(text=t, function_calls=[], candidates=[NS(content=NS(role="model", parts=[NS(text=t)]))])


def arac(ad, girdi, kimlik="t1"):
    fc = NS(id=kimlik, name=ad, args=girdi)
    return NS(
        text="",
        function_calls=[fc],
        candidates=[NS(content=NS(role="model", parts=[NS(function_call=fc)]))],
    )


class Sahte:
    """Gerçek Gemini API yerine geçen sahte istemci: hazır cevapları sırayla verir, aldığı istekleri kaydeder."""
    def __init__(self, *yanitlar):
        self.yanitlar, self.cagrilar, self.models = list(yanitlar), [], self

    def generate_content(self, **kw):
        if isinstance(kw.get("contents"), list):
            kw["contents"] = kw["contents"][:]
        self.cagrilar.append(kw)
        return self.yanitlar.pop(0) if len(self.yanitlar) > 1 else self.yanitlar[0]


@pytest.fixture
def yol(tmp_path):
    yol = str(tmp_path / "test.db")
    uygulama_olustur(yol)
    return yol


def uygulama(yol, sahte=None):
    app = uygulama_olustur(yol)
    app.config["TESTING"] = True
    if sahte is not None:
        app.config["LLM_ISTEMCI"] = sahte
    return app


def post(c, url, data):
    c.get("/giris")
    with c.session_transaction() as s:
        token = s["_csrf"]
    return c.post(url, data={**data, "csrf_token": token})


def kullanici_ac(yol, ad="ali", sahte=None):
    app = uygulama(yol, sahte)
    c = app.test_client()
    post(c, "/kayit", {"kullanici_adi": ad, "e_posta": f"{ad}@test.com", "sifre": "sifre1234", "sifre2": "sifre1234"})
    return c


def sorgu(yol, sql, args=()):
    conn = baglan(yol)
    s = conn.execute(sql, args).fetchall()
    conn.close()
    return s


def yukle(c, ad, veri):
    c.get("/giris")
    with c.session_transaction() as s:
        token = s["_csrf"]
    return c.post("/belgeler/yukle", data={"csrf_token": token, "dosya": (io.BytesIO(veri), ad)},
                  content_type="multipart/form-data")


def pdf_bayt(satirlar):
    from reportlab.pdfgen import canvas
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon)
    y = 800
    for s in satirlar:
        c.drawString(72, y, s)
        y -= 20
    c.save()
    return tampon.getvalue()


class AnahtarsizOrtam:
    """Testin gerçek API'ye gitmemesi için anahtarı geçici olarak boşaltır."""
    def __enter__(self):
        self.eski = config.GEMINI_API_KEY
        config.GEMINI_API_KEY = ""

    def __exit__(self, *a):
        config.GEMINI_API_KEY = self.eski


# ---------- grafik ve CSV ----------
def test_kategori_dagilimi_ve_aylik_seri(yol):
    kullanici_ac(yol)
    conn = baglan(yol)
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih) VALUES (1,'gider',100,1,'2026-11-03')")
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gider',50,'2026-11-04')")
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gelir',900,'2026-10-04')")
    conn.commit()
    conn.close()
    d = kategori_dagilimi(1, 2026, 11, yol)
    assert d["degerler"] == [100, 50] and d["etiketler"][-1] == "Kategorisiz"
    s = aylik_seri(1, 2026, 11, 3, yol)
    assert s["etiketler"] == ["Eyl 2026", "Eki 2026", "Kas 2026"] and s["gelir"] == [0, 900, 0] and s["gider"] == [0, 0, 150]
    assert aylik_seri(1, 2027, 1, 3, yol)["etiketler"] == ["Kas 2026", "Ara 2026", "Oca 2027"]


def test_csv_guvenli_ve_kisisel(yol):
    c1 = kullanici_ac(yol, "ali")
    post(c1, "/islemler/yeni", {"tur": "gider", "tutar": "250,50", "tarih": "2026-11-02", "kategori_id": "", "aciklama": '=HYPERLINK("http://x")'})
    c2 = kullanici_ac(yol, "veli")
    post(c2, "/islemler/yeni", {"tur": "gider", "tutar": "999", "tarih": "2026-11-02", "kategori_id": "", "aciklama": "veli-gizli"})
    r = c1.get("/grafikler/csv?ay=2026-11")
    govde = r.data.decode("utf-8")
    assert govde.startswith("\ufeff") and "'=HYPERLINK" in govde and "250,50" in govde
    assert "veli-gizli" not in govde and "islemler_2026-11.csv" in r.headers["Content-Disposition"]


# ---------- yapay zekâ: cümleyle işlem ----------
def test_dogal_dil_onay_sayfasi_ve_kayit(yol):
    bugun = date.today().isoformat()
    sahte = Sahte(metin('```json\n{"tur":"gider","tutar":250,"kategori":"market","tarih":"%s","aciklama":"Migros"}\n```' % bugun))
    c = kullanici_ac(yol, sahte=sahte)
    r = post(c, "/asistan/giris", {"metin": "Dün markete 250 TL harcadım"})
    html = r.data.decode()
    assert r.status_code == 200 and 'value="250"' in html and 'value="1" selected' in html
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM islemler")[0]["n"] == 0   # henüz kaydedilmedi
    sistem = sahte.cagrilar[0]["config"].system_instruction
    assert bugun in sistem and "Market" in sistem
    post(c, "/islemler/yeni", {"tur": "gider", "tutar": "250", "kategori_id": "1", "tarih": bugun, "aciklama": "Migros"})
    assert sorgu(yol, "SELECT tutar, kategori_id FROM islemler")[0]["kategori_id"] == 1


def test_dogal_dil_bozuk_cevap_cokmez(yol):
    c = kullanici_ac(yol, sahte=Sahte(metin("anlamadım")))
    r = post(c, "/asistan/giris", {"metin": "bla bla"})
    assert r.status_code == 302
    assert "anlaşılamadı" in c.get("/asistan").data.decode()


def test_anahtar_yoksa_nazik_hata(yol):
    c = kullanici_ac(yol)
    with AnahtarsizOrtam():
        post(c, "/asistan/giris", {"metin": "market 100 tl"})
        assert "GEMINI_API_KEY" in c.get("/asistan").data.decode()


# ---------- agent ----------
def test_agent_arac_cagirir_ve_sonucu_geri_verir(yol):
    app = uygulama(yol)
    c = app.test_client()
    post(c, "/kayit", {"kullanici_adi": "ali", "e_posta": "ali@test.com", "sifre": "sifre1234", "sifre2": "sifre1234"})
    conn = baglan(yol)
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (1,'gelir',20000,'2026-11-01')")
    conn.commit()
    conn.close()
    sahte = Sahte(arac("aylik_ozet", {"ay": "2026-11"}), metin("Bu ay 20.000 TL gelirin var."))
    app.config["LLM_ISTEMCI"] = sahte
    with app.app_context():
        sonuc = agent.sor(1, "Bu ay ne kadar kazandım?", yol, bugun=date(2026, 11, 20))
    assert sonuc["araclar"] == ["aylik_ozet"] and "20.000" in sonuc["cevap"]
    geri = sahte.cagrilar[1]["contents"][-1].parts[0].function_response
    assert geri.name == "aylik_ozet" and geri.id == "t1" and geri.response["sonuc"]["gelir"] == 20000


def test_agent_baska_kullanici_secemez(yol):
    app = uygulama(yol)
    for ad in ("ali", "veli"):
        c = app.test_client()
        post(c, "/kayit", {"kullanici_adi": ad, "e_posta": f"{ad}@test.com", "sifre": "sifre1234", "sifre2": "sifre1234"})
    conn = baglan(yol)
    conn.execute("INSERT INTO islemler (kullanici_id, tur, tutar, tarih) VALUES (2,'gelir',77777,'2026-11-01')")
    conn.commit()
    conn.close()
    sahte = Sahte(arac("aylik_ozet", {"kullanici_id": 2, "ay": "2026-11"}), metin("tamam"))
    app.config["LLM_ISTEMCI"] = sahte
    with app.app_context():
        agent.sor(1, "veli'nin verisi", yol, bugun=date(2026, 11, 20))
    geri = sahte.cagrilar[1]["contents"][-1].parts[0].function_response.response["sonuc"]
    assert "hata" in geri and "77777" not in str(geri)
    assert "77777" not in str(AracKutusu(1, yol, date(2026, 11, 20)).calistir("aylik_ozet", {"ay": "2026-11"}))


def test_agent_islem_ekle_dogrulama(yol):
    kullanici_ac(yol)
    kutu = AracKutusu(1, yol, date(2026, 11, 20))
    assert "hata" in kutu.calistir("islem_ekle", {"tur": "gider", "tutar": -5})
    assert "hata" in kutu.calistir("islem_ekle", {"tur": "sil", "tutar": 5})
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM islemler")[0]["n"] == 0
    ok = kutu.calistir("islem_ekle", {"tur": "gider", "tutar": 250, "kategori": "MARKET", "tarih": "2026-11-02", "aciklama": "migros"})
    assert "kaydedildi" in ok
    satir = sorgu(yol, "SELECT * FROM islemler")[0]
    assert satir["kullanici_id"] == 1 and satir["kategori_id"] == 1
    yok = kutu.calistir("islem_ekle", {"tur": "gider", "tutar": 10, "kategori": "Uçak"})
    assert "bulunamadı" in yok["not"] and sorgu(yol, "SELECT kategori_id FROM islemler ORDER BY id DESC")[0]["kategori_id"] is None


def test_agent_bilinmeyen_arac_ve_adim_siniri(yol):
    app = uygulama(yol)
    c = app.test_client()
    post(c, "/kayit", {"kullanici_adi": "ali", "e_posta": "ali@test.com", "sifre": "sifre1234", "sifre2": "sifre1234"})
    assert "hata" in AracKutusu(1, yol, date.today()).calistir("tum_verileri_sil", {})
    sahte = Sahte(arac("hedef_durumu", {}))   # hep araç ister
    app.config["LLM_ISTEMCI"] = sahte
    with app.app_context():
        sonuc = agent.sor(1, "sonsuz", yol)
    assert len(sahte.cagrilar) == agent.MAKS_ADIM and "adım" in sonuc["cevap"]


# ---------- tavsiye ----------
def test_tavsiye_sayilari_kod_hesaplar(yol):
    app = uygulama(yol)
    bugun = date(2026, 11, 20)
    demo_olustur(yol, bugun)
    sahte = Sahte(metin("1. Market harcamanı izle."))
    app.config["LLM_ISTEMCI"] = sahte
    with app.app_context():
        s = tavsiye_al(1, bugun, yol)
    assert s["cevap"].startswith("1. Market")
    assert "Yeni sayı üretme" in sahte.cagrilar[0]["config"].system_instruction
    gonderilen = sahte.cagrilar[0]["contents"]
    assert '"saglik_skoru"' in gonderilen and "2400" in gonderilen


def test_tavsiye_sayfasi(yol):
    app = uygulama(yol, Sahte(metin("Tasarrufuna devam et.")))
    demo_olustur(yol)
    c = app.test_client()
    post(c, "/giris", {"kimlik": "demo", "sifre": "demo1234"})
    assert "Tasarrufuna devam et." in post(c, "/asistan/tavsiye", {}).data.decode()


# ---------- RAG ----------
def test_belge_parcalama():
    metin_ = " ".join(f"kelime{i}" for i in range(2000))
    parcalar = belgeler.parcala(metin_)
    assert len(parcalar) > 1 and all(len(p) <= 800 for p in parcalar)
    assert parcalar[0].split()[-1] in parcalar[1]            # örtüşme var
    assert parcalar[-1].endswith("kelime1999")
    assert belgeler.parcala("a" * 2000) == ["a" * 2000]      # tek dev kelime sonsuz döngüye girmez


def test_rag_pdf_yukle_ve_ara(yol):
    c = kullanici_ac(yol)
    veri = pdf_bayt(["HESAP EKSTRESI 2026", "10.11.2026 NETFLIX ABONELIK 199.99 TL", "12.11.2026 MIGROS 450.00 TL"])
    yukle(c, "ekstre.pdf", veri)
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM belgeler")[0]["n"] == 1
    bulunan = belgeler.ara(1, "netflix aboneliği ne kadar?", 4, yol)
    assert bulunan and "NETFLIX" in bulunan[0]["metin"] and bulunan[0]["belge"] == "ekstre.pdf"
    assert belgeler.ara(1, "uçak bileti rezervasyonu", 4, yol) == []


def test_rag_turkce_harf_ve_buyuk_kucuk(yol):
    c = kullanici_ac(yol)
    yukle(c, "fatura.txt", "İNTERNET FATURASI ÖDEMESİ SON GÜN 15 ARALIK. ELEKTRİK FATURASI 650 TL".encode("utf-8"))
    assert belgeler.ara(1, "internet faturası ne zaman?", 4, yol)
    assert belgeler.ara(1, "elektrik", 4, yol)


def test_rag_izolasyon(yol):
    c1 = kullanici_ac(yol, "ali")
    yukle(c1, "gizli.txt", b"ali ozel netflix abonelik notu")
    c2 = kullanici_ac(yol, "veli")
    assert belgeler.ara(2, "netflix", 4, yol) == [] and belgeler.listele(2, yol) == []
    post(c2, "/belgeler/1/sil", {})
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM belgeler")[0]["n"] == 1
    assert belgeler.ara(1, "netflix", 4, yol)


def test_rag_hatali_yuklemeler(yol):
    c = kullanici_ac(yol)
    yukle(c, "virus.exe", b"MZ....")
    yukle(c, "bozuk.pdf", b"bu bir pdf degil")
    from reportlab.pdfgen import canvas
    tampon = io.BytesIO()
    k = canvas.Canvas(tampon)
    k.showPage()
    k.save()
    yukle(c, "bos.pdf", tampon.getvalue())     # metin yok (taranmış PDF gibi)
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM belgeler")[0]["n"] == 0
    assert yukle(c, "buyuk.txt", b"a " * 3_000_000).status_code == 413


def test_rag_belge_siniri(yol):
    kullanici_ac(yol)
    for i in range(belgeler.MAKS_BELGE):
        assert belgeler.belge_ekle(1, f"b{i}.txt", "metin var", yol)[1] == []
    assert belgeler.belge_ekle(1, "fazla.txt", "metin var", yol)[0] is None


def test_rag_sor_cevap_ve_llm_yoksa(yol):
    sahte = Sahte(metin("Netflix aboneliğin 199,99 TL [1]."))
    c = kullanici_ac(yol, sahte=sahte)
    yukle(c, "ekstre.txt", b"10.11.2026 NETFLIX ABONELIK 199.99 TL")
    html = post(c, "/belgeler/sor", {"soru": "Netflix ne kadar?"}).data.decode()
    assert "199,99 TL [1]" in html and "NETFLIX ABONELIK" in html
    assert "BELGE PARÇALARI" in sahte.cagrilar[0]["contents"]
    # yapay zekâ yokken bulunan parçalar yine gösterilir
    c2 = uygulama(yol).test_client()
    post(c2, "/giris", {"kimlik": "ali", "sifre": "sifre1234"})
    with AnahtarsizOrtam():
        html2 = post(c2, "/belgeler/sor", {"soru": "Netflix ne kadar?"}).data.decode()
    assert "NETFLIX ABONELIK" in html2 and "GEMINI_API_KEY" in html2


def test_hesap_silinince_belgeler_de_silinir(yol):
    c = kullanici_ac(yol)
    yukle(c, "a.txt", b"bir iki uc dort bes")
    post(c, "/profil/sil", {"sifre": "sifre1234"})
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM belgeler")[0]["n"] == 0
    assert sorgu(yol, "SELECT COUNT(*) AS n FROM belge_parcalari")[0]["n"] == 0


def test_hafta5_sayfalari(yol):
    c = kullanici_ac(yol)
    for adres in ("/grafikler", "/grafikler?ay=sacma", "/asistan", "/belgeler"):
        assert c.get(adres).status_code == 200
    assert "chart.js" in c.get("/grafikler").data.decode()
    assert c.get("/grafikler/csv").status_code == 200
