from datetime import date
from flask import Flask, render_template
import config
from routes import auth, islemler, hedefler, taksitler


def uygulama_olustur():
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY

    for modul in (auth, islemler, hedefler, taksitler):
        app.register_blueprint(modul.bp)

    @app.route("/")
    def ana_sayfa():
        return render_template("index.html", bugun=date.today())

    return app


if __name__ == "__main__":
    uygulama_olustur().run(debug=True)
