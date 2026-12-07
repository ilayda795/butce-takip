from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from security import db_yolu, giris_gerekli
from services import odemeler as svc
from services.hatirlatma import yaklasan_odemeler

bp = Blueprint("odemeler", __name__, url_prefix="/odemeler")


def _sonuc(hatalar, mesaj):
    if hatalar:
        for h in hatalar:
            flash(h, "hata")
    else:
        flash(mesaj, "basari")
    return redirect(url_for("odemeler.liste"))


@bp.route("")
@giris_gerekli
def liste():
    kid = g.kullanici["id"]
    return render_template(
        "odemeler.html",
        odemeler=svc.listele(kid, db_path=db_yolu()),
        yaklasan=yaklasan_odemeler(kid, 30, db_path=db_yolu()),
    )


@bp.route("/ekle", methods=["POST"])
@giris_gerekli
def ekle():
    f = request.form
    return _sonuc(svc.ekle(g.kullanici["id"], f.get("ad", ""), f.get("tutar", ""), f.get("gun", ""), db_yolu()), "Ödeme eklendi.")


@bp.route("/<int:odeme_id>/durum", methods=["POST"])
@giris_gerekli
def durum(odeme_id):
    degisen = svc.aktiflik_degistir(g.kullanici["id"], odeme_id, db_yolu())
    return _sonuc([] if degisen else ["Ödeme bulunamadı."], "Ödeme durumu değişti.")


@bp.route("/<int:odeme_id>/ode", methods=["POST"])
@giris_gerekli
def ode(odeme_id):
    return _sonuc(svc.gider_kaydet(g.kullanici["id"], odeme_id, db_path=db_yolu()), "Ödeme gider olarak kaydedildi.")


@bp.route("/<int:odeme_id>/sil", methods=["POST"])
@giris_gerekli
def sil(odeme_id):
    svc.sil(g.kullanici["id"], odeme_id, db_yolu())
    return _sonuc([], "Ödeme silindi.")
