from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from security import db_yolu, giris_gerekli
from services import belgeler as svc
from services.llm import LLMHatasi

bp = Blueprint("belgeler", __name__, url_prefix="/belgeler")


@bp.route("")
@giris_gerekli
def liste():
    return render_template("belgeler.html", belgeler=svc.listele(g.kullanici["id"], db_yolu()))


@bp.route("/yukle", methods=["POST"])
@giris_gerekli
def yukle():
    dosya = request.files.get("dosya")
    if not dosya or not dosya.filename:
        flash("Bir dosya seç.", "hata")
        return redirect(url_for("belgeler.liste"))
    try:
        metin = svc.metin_cikar(dosya.filename, dosya.read())
    except ValueError as e:
        flash(str(e), "hata")
        return redirect(url_for("belgeler.liste"))
    belge_id, hatalar = svc.belge_ekle(g.kullanici["id"], dosya.filename, metin, db_yolu())
    for h in hatalar:
        flash(h, "hata")
    if belge_id:
        flash("Belge yüklendi ve aranabilir hale getirildi.", "basari")
    return redirect(url_for("belgeler.liste"))


@bp.route("/<int:belge_id>/sil", methods=["POST"])
@giris_gerekli
def sil(belge_id):
    svc.sil(g.kullanici["id"], belge_id, db_yolu())
    flash("Belge silindi.", "basari")
    return redirect(url_for("belgeler.liste"))


@bp.route("/sor", methods=["POST"])
@giris_gerekli
def sor():
    soru = request.form.get("soru", "").strip()[:300]
    kid = g.kullanici["id"]
    if not soru:
        flash("Bir soru yaz.", "hata")
        return redirect(url_for("belgeler.liste"))
    parcalar = svc.ara(kid, soru, 4, db_yolu())
    cevap = None
    if parcalar:
        try:
            cevap = svc.llm_cevap(soru, parcalar)
        except LLMHatasi as e:
            flash(str(e) + " Aşağıda sadece bulunan parçalar var.", "hata")
        except Exception:
            current_app.logger.exception("Belge cevabı başarısız")
            flash("Yapay zekâ isteği başarısız oldu. Aşağıda sadece bulunan parçalar var.", "hata")
    return render_template("belgeler.html", belgeler=svc.listele(kid, db_yolu()),
                           soru=soru, parcalar=parcalar, cevap=cevap)
