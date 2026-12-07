from datetime import date

from flask import Flask, g, render_template, session

import config
from database import veritabani_olustur
from routes import admin, analiz, asistan, auth, belgeler, grafikler, hedefler, islemler, kategoriler, odemeler, taksitler
from security import csrf_kontrol, csrf_token, db_yolu
from services import hedefler as hedef_servisi
from services.analiz import ay_sonu_tahmini
from services.hatirlatma import yaklasan_odemeler
from services.hesaplar import ay_karsilastirma, limit_kontrol, saglik_skoru
from services.kullanicilar import kullanici_getir

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def tl(deger):
    """1234.5 -> 1.234,50 ₺"""
    if deger is None:
        return "-"
    metin = f"{deger:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return metin + " ₺"


def uygulama_olustur(db_path=None):
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY
    app.config["DB_PATH"] = db_path or config.DB_PATH
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      MAX_CONTENT_LENGTH=5 * 1024 * 1024)   # yüklenen dosya en fazla 5 MB
    veritabani_olustur(app.config["DB_PATH"])

    for modul in (auth, admin, islemler, kategoriler, hedefler, odemeler, taksitler, analiz, grafikler, belgeler, asistan):
        app.register_blueprint(modul.bp)

    app.jinja_env.globals["csrf_token"] = csrf_token
    app.jinja_env.globals["AYLAR"] = AYLAR
    app.jinja_env.filters["tl"] = tl

    @app.before_request
    def istek_basi():
        csrf_token()
        csrf_kontrol()
        g.kullanici = None
        kid = session.get("kullanici_id")
        if kid:
            g.kullanici = kullanici_getir(kid, app.config["DB_PATH"])
            if g.kullanici is None:
                session.pop("kullanici_id", None)

    @app.route("/")
    def ana_sayfa():
        if not g.kullanici:
            return render_template("index.html")
        bugun = date.today()
        kid = g.kullanici["id"]
        karsilastirma = ay_karsilastirma(kid, bugun.year, bugun.month, db_yolu())
        return render_template(
            "index.html",
            yil=bugun.year, ay=bugun.month,
            k=karsilastirma,
            skor=saglik_skoru(karsilastirma["bu"]["gelir"], karsilastirma["bu"]["gider"]),
            uyarilar=limit_kontrol(kid, bugun.year, bugun.month, db_yolu()),
            hedefler=hedef_servisi.listele(kid, db_yolu())[:3],
            yaklasan=yaklasan_odemeler(kid, 7, bugun, db_yolu()),
            tahmin=ay_sonu_tahmini(kid, bugun.year, bugun.month, bugun, db_yolu()),
        )

    @app.errorhandler(400)
    def hata_400(e):
        return render_template("hata.html", kod=400, mesaj="Geçersiz istek (form süresi dolmuş olabilir, sayfayı yenile)."), 400

    @app.errorhandler(403)
    def hata_403(e):
        return render_template("hata.html", kod=403, mesaj="Bu sayfaya erişim iznin yok."), 403

    @app.errorhandler(413)
    def hata_413(e):
        return render_template("hata.html", kod=413, mesaj="Dosya çok büyük (en fazla 5 MB)."), 413

    @app.errorhandler(404)
    def hata_404(e):
        return render_template("hata.html", kod=404, mesaj="Sayfa bulunamadı."), 404

    return app


if __name__ == "__main__":
    uygulama_olustur().run(debug=True)
