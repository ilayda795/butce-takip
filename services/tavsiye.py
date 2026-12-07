"""Tavsiye: sayıları kod hesaplar, yapay zekâ sadece yorumlar."""
import json
from datetime import date

from services import hedefler
from services.analiz import harcama_analizi
from services.hatirlatma import yaklasan_odemeler
from services.hesaplar import ay_karsilastirma, limit_kontrol, saglik_skoru
from services.llm import tek_istek

SISTEM = """Sen bir bütçe danışmanısın. Sana kod tarafından hesaplanmış sayılar verilecek.
Yalnızca bu sayılara dayanarak 3-5 maddelik, kısa ve uygulanabilir Türkçe tavsiye yaz.
Yeni sayı üretme, hesaplama yapma, verilmeyen bir şeyi varsayma. Yatırım ya da hukuki tavsiye verme."""


def sayilari_topla(kullanici_id, bugun=None, db_path=None):
    bugun = bugun or date.today()
    k = ay_karsilastirma(kullanici_id, bugun.year, bugun.month, db_path)
    return {
        "bugun": bugun.isoformat(),
        "bu_ay": k["bu"], "gecen_ay": k["once"],
        "gider_degisimi_yuzde": k["gider_yuzde"],
        "saglik_skoru": saglik_skoru(k["bu"]["gelir"], k["bu"]["gider"]),
        "limit_uyarilari": limit_kontrol(kullanici_id, bugun.year, bugun.month, db_path),
        "analiz": harcama_analizi(kullanici_id, bugun, db_path),
        "yaklasan_odemeler_7_gun": yaklasan_odemeler(kullanici_id, 7, bugun, db_path),
        "hedefler": [{"ad": h["ad"], "yuzde": round(h["yuzde"]), "kalan": h["kalan"]} for h in hedefler.listele(kullanici_id, db_path)],
    }


def tavsiye_al(kullanici_id, bugun=None, db_path=None):
    sayilar = sayilari_topla(kullanici_id, bugun, db_path)
    metin = json.dumps(sayilar, ensure_ascii=False, default=str, indent=1)
    return {"cevap": tek_istek(SISTEM, metin, 700), "sayilar": sayilar, "sayilar_metni": metin}
