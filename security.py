"""Güvenlik yardımcıları: CSRF koruması, giriş ve admin kontrolü."""
import hmac
import secrets
from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for


def db_yolu():
    return current_app.config["DB_PATH"]


def csrf_token():
    """Oturuma özel rastgele token üretir. Her formda gizli alan olarak gönderilir."""
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def csrf_kontrol():
    """Her POST isteğinde formdaki token oturumdakiyle aynı mı bakar."""
    if request.method == "POST":
        gelen = request.form.get("csrf_token", "")
        gercek = session.get("_csrf", "")
        if not gercek or not hmac.compare_digest(gelen, gercek):
            abort(400)


def giris_gerekli(f):
    @wraps(f)
    def sarmal(*args, **kwargs):
        if g.kullanici is None:
            flash("Önce giriş yapmalısın.", "hata")
            return redirect(url_for("auth.giris"))
        return f(*args, **kwargs)
    return sarmal


def admin_gerekli(f):
    @wraps(f)
    def sarmal(*args, **kwargs):
        if g.kullanici is None:
            flash("Önce giriş yapmalısın.", "hata")
            return redirect(url_for("auth.giris"))
        if g.kullanici["rol"] != "admin":
            abort(403)
        return f(*args, **kwargs)
    return sarmal
