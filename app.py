from datetime import date

from flask import Flask, g, render_template, session

import config
from database import veritabani_olustur
from routes import admin, auth, hedefler, islemler, taksitler
from security import csrf_kontrol, csrf_token
from services.kullanicilar import kullanici_getir


def uygulama_olustur(db_path=None):
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY
    app.config["DB_PATH"] = db_path or config.DB_PATH
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    veritabani_olustur(app.config["DB_PATH"])

    for modul in (auth, admin, islemler, hedefler, taksitler):
        app.register_blueprint(modul.bp)

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def istek_basi():
        csrf_token()   # oturumda token olsun
        csrf_kontrol()  # POST ise doğrula
        g.kullanici = None
        kid = session.get("kullanici_id")
        if kid:
            g.kullanici = kullanici_getir(kid, app.config["DB_PATH"])
            if g.kullanici is None:  # kullanıcı silinmişse oturumu kapat
                session.pop("kullanici_id", None)

    @app.route("/")
    def ana_sayfa():
        return render_template("index.html", bugun=date.today())

    @app.errorhandler(400)
    def hata_400(e):
        return render_template("hata.html", kod=400, mesaj="Geçersiz istek (form süresi dolmuş olabilir, sayfayı yenile)."), 400

    @app.errorhandler(403)
    def hata_403(e):
        return render_template("hata.html", kod=403, mesaj="Bu sayfaya erişim iznin yok."), 403

    @app.errorhandler(404)
    def hata_404(e):
        return render_template("hata.html", kod=404, mesaj="Sayfa bulunamadı."), 404

    return app


if __name__ == "__main__":
    uygulama_olustur().run(debug=True)
