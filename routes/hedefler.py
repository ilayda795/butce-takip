from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from security import db_yolu, giris_gerekli
from services import hedefler as svc

bp = Blueprint("hedefler", __name__, url_prefix="/hedefler")


def _sonuc(hatalar, basari_mesaji):
    if hatalar:
        for h in hatalar:
            flash(h, "hata")
    else:
        flash(basari_mesaji, "basari")
    return redirect(url_for("hedefler.liste"))


@bp.route("")
@giris_gerekli
def liste():
    return render_template("hedefler.html", hedefler=svc.listele(g.kullanici["id"], db_yolu()))


@bp.route("/ekle", methods=["POST"])
@giris_gerekli
def ekle():
    f = request.form
    hatalar = svc.ekle(g.kullanici["id"], f.get("ad", ""), f.get("hedef_tutar", ""), f.get("bitis_tarihi", "").strip(), db_yolu())
    return _sonuc(hatalar, "Hedef eklendi.")


@bp.route("/<int:hedef_id>/para", methods=["POST"])
@giris_gerekli
def para(hedef_id):
    hatalar = svc.para_ekle(g.kullanici["id"], hedef_id, request.form.get("tutar", ""), db_yolu())
    return _sonuc(hatalar, "Birikim eklendi.")


@bp.route("/<int:hedef_id>/sil", methods=["POST"])
@giris_gerekli
def sil(hedef_id):
    svc.sil(g.kullanici["id"], hedef_id, db_yolu())
    return _sonuc([], "Hedef silindi.")
