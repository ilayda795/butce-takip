from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from security import db_yolu, giris_gerekli
from services import taksitler as svc

bp = Blueprint("taksitler", __name__, url_prefix="/taksitler")


def _sonuc(hatalar, mesaj):
    if hatalar:
        for h in hatalar:
            flash(h, "hata")
    else:
        flash(mesaj, "basari")
    return redirect(url_for("taksitler.liste"))


@bp.route("")
@giris_gerekli
def liste():
    return render_template("taksitler.html", taksitler=svc.listele(g.kullanici["id"], db_yolu()))


@bp.route("/ekle", methods=["POST"])
@giris_gerekli
def ekle():
    f = request.form
    hatalar = svc.ekle(g.kullanici["id"], f.get("ad", ""), f.get("toplam", ""), f.get("sayi", ""),
                       f.get("gun", ""), f.get("baslangic", ""), db_yolu())
    return _sonuc(hatalar, "Taksit eklendi.")


@bp.route("/<int:taksit_id>/ode", methods=["POST"])
@giris_gerekli
def ode(taksit_id):
    return _sonuc(
        svc.ode(g.kullanici["id"], taksit_id, db_yolu()),
        "Taksit ödendi olarak işaretlendi ve gider olarak kaydedildi.",
    )


@bp.route("/<int:taksit_id>/sil", methods=["POST"])
@giris_gerekli
def sil(taksit_id):
    svc.sil(g.kullanici["id"], taksit_id, db_yolu())
    return _sonuc([], "Taksit silindi.")
