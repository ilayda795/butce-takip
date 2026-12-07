from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from security import db_yolu, giris_gerekli
from services import islemler as svc
from services.hesaplar import aylik_ozet, onceki_ay, sonraki_ay

bp = Blueprint("islemler", __name__, url_prefix="/islemler")


def _ay_oku():
    """?ay=2026-11 parametresini okur, geçersizse bu ayı verir."""
    metin = request.args.get("ay", "").strip()
    try:
        if len(metin) != 7 or metin[4] != "-":
            raise ValueError
        yil, ay = int(metin[:4]), int(metin[5:7])
        date(yil, ay, 1)
        if not 2000 <= yil <= 2100:
            raise ValueError
    except ValueError:
        bugun = date.today()
        yil, ay = bugun.year, bugun.month
    return yil, ay


def _ay_metni(yil_ay):
    return f"{yil_ay[0]:04d}-{yil_ay[1]:02d}"


def _tutar_metni(tutar):
    return f"{tutar:.2f}".rstrip("0").rstrip(".").replace(".", ",")


@bp.route("")
@giris_gerekli
def liste():
    yil, ay = _ay_oku()
    kid = g.kullanici["id"]
    arama = request.args.get("q", "").strip()[:100]
    tur = request.args.get("tur", "").strip()
    kategori_id = request.args.get("kategori_id", "").strip()
    ay_str = _ay_metni((yil, ay))
    return render_template(
        "islemler.html",
        islemler=svc.islemleri_listele(kid, yil, ay, db_yolu(), arama=arama, tur=tur, kategori_id=kategori_id),
        ozet=aylik_ozet(kid, yil, ay, db_yolu()),
        kategoriler=svc.kategorileri_getir(kid, db_yolu()),
        yil=yil, ay=ay, ay_str=ay_str,
        arama=arama, tur=tur, kategori_id=kategori_id,
        onceki=_ay_metni(onceki_ay(yil, ay)),
        sonraki=_ay_metni(sonraki_ay(yil, ay)),
    )


@bp.route("/yeni", methods=["GET", "POST"])
@giris_gerekli
def yeni():
    kid = g.kullanici["id"]
    kategoriler = svc.kategorileri_getir(kid, db_yolu())
    if request.method == "POST":
        f = request.form
        hatalar, tutar, kategori_id = svc.dogrula(
            f.get("tur", ""), f.get("tutar", ""), f.get("tarih", ""), f.get("kategori_id", ""), kid, db_yolu())
        if not hatalar:
            svc.islem_ekle(kid, f["tur"], tutar, kategori_id, f["tarih"], f.get("aciklama", "").strip()[:200], db_yolu())
            flash("İşlem eklendi.", "basari")
            return redirect(url_for("islemler.liste", ay=f["tarih"][:7]))
        for h in hatalar:
            flash(h, "hata")
        form = f
    else:
        form = {"tur": "gider", "tarih": date.today().isoformat()}
    return render_template("islem_form.html", baslik="Yeni işlem", form=form, kategoriler=kategoriler)


@bp.route("/<int:islem_id>/duzenle", methods=["GET", "POST"])
@giris_gerekli
def duzenle(islem_id):
    kid = g.kullanici["id"]
    kayit = svc.islem_getir(kid, islem_id, db_yolu())
    if kayit is None:
        abort(404)
    kategoriler = svc.kategorileri_getir(kid, db_yolu())
    if request.method == "POST":
        f = request.form
        hatalar, tutar, kategori_id = svc.dogrula(
            f.get("tur", ""), f.get("tutar", ""), f.get("tarih", ""), f.get("kategori_id", ""), kid, db_yolu())
        if not hatalar:
            svc.islem_guncelle(kid, islem_id, f["tur"], tutar, kategori_id, f["tarih"], f.get("aciklama", "").strip()[:200], db_yolu())
            flash("İşlem güncellendi.", "basari")
            return redirect(url_for("islemler.liste", ay=f["tarih"][:7]))
        for h in hatalar:
            flash(h, "hata")
        form = f
    else:
        form = {
            "tur": kayit["tur"], "tutar": _tutar_metni(kayit["tutar"]), "tarih": kayit["tarih"],
            "kategori_id": kayit["kategori_id"] or "", "aciklama": kayit["aciklama"] or "",
        }
    return render_template("islem_form.html", baslik="İşlemi düzenle", form=form, kategoriler=kategoriler)


@bp.route("/<int:islem_id>/sil", methods=["POST"])
@giris_gerekli
def sil(islem_id):
    kid = g.kullanici["id"]
    kayit = svc.islem_getir(kid, islem_id, db_yolu())
    ay = kayit["tarih"][:7] if kayit else request.form.get("ay", "")
    svc.islem_sil(kid, islem_id, db_yolu())
    flash("İşlem silindi.", "basari")
    return redirect(url_for("islemler.liste", ay=ay) if ay else url_for("islemler.liste"))
