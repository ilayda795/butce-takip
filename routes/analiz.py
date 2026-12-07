from datetime import date

from flask import Blueprint, g, render_template

from security import db_yolu, giris_gerekli
from services.analiz import abonelik_tespiti, anormal_harcamalar, ay_sonu_tahmini

bp = Blueprint("analiz", __name__, url_prefix="/analiz")


@bp.route("")
@giris_gerekli
def sayfa():
    bugun = date.today()
    kid = g.kullanici["id"]
    return render_template(
        "analiz.html", yil=bugun.year, ay=bugun.month,
        tahmin=ay_sonu_tahmini(kid, bugun.year, bugun.month, bugun, db_yolu()),
        anormaller=anormal_harcamalar(kid, bugun.year, bugun.month, db_path=db_yolu()),
        abonelikler=abonelik_tespiti(kid, bugun, db_yolu()),
    )
