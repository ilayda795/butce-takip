from datetime import date

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from security import db_yolu, giris_gerekli
from services import kategoriler as svc
from services.hesaplar import kategori_harcamalari

bp = Blueprint("kategoriler", __name__, url_prefix="/kategoriler")


@bp.route("")
@giris_gerekli
def liste():
    bugun = date.today()
    return render_template(
        "kategoriler.html",
        kategoriler=kategori_harcamalari(g.kullanici["id"], bugun.year, bugun.month, db_yolu()),
        yil=bugun.year, ay=bugun.month,
    )


def _sonuc(hatalar, basari_mesaji):
    if hatalar:
        for h in hatalar:
            flash(h, "hata")
    else:
        flash(basari_mesaji, "basari")
    return redirect(url_for("kategoriler.liste"))


@bp.route("/ekle", methods=["POST"])
@giris_gerekli
def ekle():
    hatalar = svc.ekle(g.kullanici["id"], request.form.get("ad", ""), request.form.get("limit", ""), db_yolu())
    return _sonuc(hatalar, "Kategori eklendi.")


@bp.route("/<int:kategori_id>/limit", methods=["POST"])
@giris_gerekli
def limit(kategori_id):
    hatalar = svc.limit_guncelle(g.kullanici["id"], kategori_id, request.form.get("limit", ""), db_yolu())
    return _sonuc(hatalar, "Limit güncellendi.")


@bp.route("/<int:kategori_id>/sil", methods=["POST"])
@giris_gerekli
def sil(kategori_id):
    svc.sil(g.kullanici["id"], kategori_id, db_yolu())
    return _sonuc([], "Kategori silindi. İşlemlerin korundu.")
