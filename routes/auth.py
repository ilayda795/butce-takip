from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from security import db_yolu, giris_gerekli
from services import kullanicilar as kul

bp = Blueprint("auth", __name__)


@bp.route("/kayit", methods=["GET", "POST"])
def kayit():
    if g.kullanici:
        return redirect(url_for("ana_sayfa"))
    if request.method == "POST":
        ad = request.form.get("kullanici_adi", "").strip()
        eposta = request.form.get("e_posta", "").strip()
        sifre = request.form.get("sifre", "")
        sifre2 = request.form.get("sifre2", "")
        hatalar = kul.dogrula_kayit(ad, eposta, sifre, sifre2)
        if not hatalar:
            try:
                kid = kul.kullanici_olustur(ad, eposta, sifre, db_yolu())
            except ValueError as e:
                hatalar.append(str(e))
        if not hatalar:
            session.clear()
            session["kullanici_id"] = kid
            flash("Hesabın oluşturuldu, hoş geldin!", "basari")
            return redirect(url_for("ana_sayfa"))
        for h in hatalar:
            flash(h, "hata")
    return render_template("kayit.html", form=request.form)


@bp.route("/giris", methods=["GET", "POST"])
def giris():
    if g.kullanici:
        return redirect(url_for("ana_sayfa"))
    if request.method == "POST":
        kimlik = request.form.get("kimlik", "").strip()
        sifre = request.form.get("sifre", "")
        satir = kul.giris_kontrol(kimlik, sifre, db_yolu())
        if satir:
            session.clear()  # eski oturumu temizle (session fixation önlemi)
            session["kullanici_id"] = satir["id"]
            flash("Giriş yapıldı.", "basari")
            return redirect(url_for("ana_sayfa"))
        flash("Kullanıcı adı veya şifre hatalı.", "hata")  # hangisinin yanlış olduğunu söyleme
    return render_template("giris.html", form=request.form)


@bp.route("/cikis", methods=["POST"])
def cikis():
    session.clear()
    flash("Çıkış yapıldı.", "basari")
    return redirect(url_for("auth.giris"))


@bp.route("/profil")
@giris_gerekli
def profil():
    return render_template("profil.html")


@bp.route("/profil/guncelle", methods=["POST"])
@giris_gerekli
def profil_guncelle():
    ad = request.form.get("kullanici_adi", "").strip()
    eposta = request.form.get("e_posta", "").strip()
    hatalar = kul.profil_guncelle(g.kullanici["id"], ad, eposta, db_yolu())
    if hatalar:
        for h in hatalar:
            flash(h, "hata")
    else:
        flash("Profil güncellendi.", "basari")
    return redirect(url_for("auth.profil"))


@bp.route("/profil/sifre", methods=["POST"])
@giris_gerekli
def sifre_degistir():
    hatalar = kul.sifre_degistir(
        g.kullanici["id"],
        request.form.get("eski", ""),
        request.form.get("yeni", ""),
        request.form.get("yeni2", ""),
        db_yolu(),
    )
    if hatalar:
        for h in hatalar:
            flash(h, "hata")
    else:
        flash("Şifren değiştirildi.", "basari")
    return redirect(url_for("auth.profil"))


@bp.route("/profil/sil", methods=["POST"])
@giris_gerekli
def hesap_sil():
    if not kul.sifre_dogru_mu(g.kullanici["id"], request.form.get("sifre", ""), db_yolu()):
        flash("Şifre yanlış, hesap silinmedi.", "hata")
        return redirect(url_for("auth.profil"))
    kul.hesap_sil(g.kullanici["id"], db_yolu())
    session.clear()
    flash("Hesabın ve tüm verilerin silindi.", "basari")
    return redirect(url_for("auth.giris"))
