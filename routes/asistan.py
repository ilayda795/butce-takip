from datetime import date

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from security import db_yolu, giris_gerekli
from services import agent, dogal_dil, tavsiye
from services.islemler import kategorileri_getir
from services.llm import LLMHatasi

bp = Blueprint("asistan", __name__, url_prefix="/asistan")


def _hata_goster(e):
    if isinstance(e, LLMHatasi):
        flash(str(e), "hata")
    else:
        current_app.logger.exception("Yapay zekâ isteği başarısız")
        flash("Yapay zekâ isteği başarısız oldu. API anahtarını, model adını ve internet bağlantını kontrol et.", "hata")


@bp.route("")
@giris_gerekli
def sayfa():
    return render_template("asistan.html")


@bp.route("/giris", methods=["POST"])
@giris_gerekli
def giris():
    metin = request.form.get("metin", "").strip()[:300]
    if not metin:
        flash("Bir cümle yaz.", "hata")
        return redirect(url_for("asistan.sayfa"))
    try:
        form = dogal_dil.coz(g.kullanici["id"], metin, date.today(), db_yolu())
    except Exception as e:
        _hata_goster(e)
        return redirect(url_for("asistan.sayfa"))
    return render_template("ai_onay.html", form=form, metin=metin,
                           kategoriler=kategorileri_getir(g.kullanici["id"], db_yolu()))


@bp.route("/sor", methods=["POST"])
@giris_gerekli
def sor():
    soru = request.form.get("soru", "").strip()[:500]
    if not soru:
        flash("Bir soru yaz.", "hata")
        return redirect(url_for("asistan.sayfa"))
    try:
        sonuc = agent.sor(g.kullanici["id"], soru, db_yolu())
    except Exception as e:
        _hata_goster(e)
        return redirect(url_for("asistan.sayfa"))
    return render_template("asistan.html", soru=soru, agent_sonuc=sonuc)


@bp.route("/tavsiye", methods=["POST"])
@giris_gerekli
def tavsiye_al():
    try:
        sonuc = tavsiye.tavsiye_al(g.kullanici["id"], date.today(), db_yolu())
    except Exception as e:
        _hata_goster(e)
        return redirect(url_for("asistan.sayfa"))
    return render_template("asistan.html", tavsiye_sonuc=sonuc)
