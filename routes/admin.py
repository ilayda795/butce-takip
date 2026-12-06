from flask import Blueprint, flash, g, redirect, render_template, url_for

from security import admin_gerekli, db_yolu
from services import kullanicilar as kul

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/kullanicilar")
@admin_gerekli
def kullanici_listesi():
    return render_template("admin_kullanicilar.html", kullanicilar=kul.tum_kullanicilar(db_yolu()))


@bp.route("/kullanicilar/<int:kullanici_id>/sil", methods=["POST"])
@admin_gerekli
def kullanici_sil(kullanici_id):
    if kullanici_id == g.kullanici["id"]:
        flash("Kendi hesabını burdan silemezsin. Profil sayfasını kullan.", "hata")
    else:
        kul.hesap_sil(kullanici_id, db_yolu())
        flash("Kullanıcı silindi.", "basari")
    return redirect(url_for("admin.kullanici_listesi"))
