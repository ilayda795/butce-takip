import csv
import io

from flask import Blueprint, Response, g, render_template

from routes.islemler import _ay_oku
from security import db_yolu, giris_gerekli
from services.grafik import aylik_seri, kategori_dagilimi
from services.islemler import islemleri_listele

bp = Blueprint("grafikler", __name__, url_prefix="/grafikler")


@bp.route("")
@giris_gerekli
def sayfa():
    yil, ay = _ay_oku()
    kid = g.kullanici["id"]
    return render_template(
        "grafikler.html", yil=yil, ay=ay, ay_str=f"{yil:04d}-{ay:02d}",
        pasta=kategori_dagilimi(kid, yil, ay, db_yolu()),
        seri=aylik_seri(kid, yil, ay, 6, db_yolu()),
    )


def _guvenli(hucre):
    """Excel'de formül olarak çalışmasın diye = + - @ ile başlayan hücrelerin başına ' koyar (CSV injection önlemi)."""
    metin = "" if hucre is None else str(hucre)
    return "'" + metin if metin[:1] in ("=", "+", "-", "@", "\t", "\r") else metin


@bp.route("/csv")
@giris_gerekli
def csv_indir():
    yil, ay = _ay_oku()
    satirlar = islemleri_listele(g.kullanici["id"], yil, ay, db_yolu())
    tampon = io.StringIO()
    yazici = csv.writer(tampon, delimiter=";")   # Türkçe Excel noktalı virgül bekler
    yazici.writerow(["Tarih", "Tür", "Kategori", "Açıklama", "Tutar"])
    for s in satirlar:
        yazici.writerow([s["tarih"], s["tur"], _guvenli(s["kategori"]), _guvenli(s["aciklama"]),
                         f"{s['tutar']:.2f}".replace(".", ",")])
    veri = "\ufeff" + tampon.getvalue()   # BOM: Excel Türkçe karakterleri doğru okusun
    return Response(veri, mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename=islemler_{yil}-{ay:02d}.csv"})
