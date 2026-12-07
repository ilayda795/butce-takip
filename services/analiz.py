"""Analizler: ay sonu tahmini, anormal harcama, abonelik tespiti. Hepsi basit istatistik, makine öğrenmesi yok."""
import calendar
import statistics
from collections import defaultdict
from datetime import date

from database import baglan
from services.dogrulama import sadelestir
from services.hesaplar import aylik_ozet, ay_araligi


def ay_sonu_tahmini(kullanici_id, yil, ay, bugun=None, db_path=None):
    """Tahmini gider = şimdiye kadarki gider / geçen gün x ayın gün sayısı."""
    bugun = bugun or date.today()
    ozet = aylik_ozet(kullanici_id, yil, ay, db_path)
    gun_sayisi = calendar.monthrange(yil, ay)[1]
    gecen = bugun.day if (bugun.year, bugun.month) == (yil, ay) else gun_sayisi
    tahmini_gider = ozet["gider"] / gecen * gun_sayisi if gecen else 0
    return {
        "gider": ozet["gider"], "gelir": ozet["gelir"], "gecen_gun": gecen, "gun_sayisi": gun_sayisi,
        "tahmini_gider": tahmini_gider, "tahmini_kalan": ozet["gelir"] - tahmini_gider,
    }


def anormal_harcamalar(kullanici_id, yil, ay, min_gecmis=5, katsayi=2, db_path=None):
    """Bu ayki giderlerden, aynı kategorinin geçmiş harcamalarına göre alışılmadık yüksek olanları bulur.
    Eşik = ortalama + 2 standart sapma (ve ortalamanın en az 1,5 katı).
    Geçmiş = bu aydan önceki tüm giderler; kategoride en az 5 kayıt gerekir."""
    ay_basi, ay_sonu = ay_araligi(yil, ay)
    conn = baglan(db_path)
    gecmis = conn.execute(
        "SELECT kategori_id, tutar FROM islemler WHERE kullanici_id = ? AND tur = 'gider' AND tarih < ?",
        (kullanici_id, ay_basi),
    ).fetchall()
    bu_ay = conn.execute(
        """SELECT i.id, i.tarih, i.tutar, i.kategori_id, i.aciklama, k.ad AS kategori
           FROM islemler i LEFT JOIN kategoriler k ON k.id = i.kategori_id
           WHERE i.kullanici_id = ? AND i.tur = 'gider' AND i.tarih >= ? AND i.tarih < ?
           ORDER BY i.tarih""",
        (kullanici_id, ay_basi, ay_sonu),
    ).fetchall()
    conn.close()

    gruplar = defaultdict(list)
    for s in gecmis:
        gruplar[s["kategori_id"]].append(s["tutar"])
    esikler = {}
    for kat, tutarlar in gruplar.items():
        if len(tutarlar) >= min_gecmis:
            ort = statistics.mean(tutarlar)
            sd = statistics.pstdev(tutarlar)
            esikler[kat] = (ort, max(ort + katsayi * sd, ort * 1.5))

    sonuc = []
    for s in bu_ay:
        if s["kategori_id"] in esikler and s["tutar"] > esikler[s["kategori_id"]][1]:
            ort, esik = esikler[s["kategori_id"]]
            sonuc.append({"id": s["id"], "tarih": s["tarih"], "tutar": s["tutar"],
                          "kategori": s["kategori"] or "Kategorisiz", "aciklama": s["aciklama"] or "",
                          "ortalama": ort, "esik": esik})
    return sonuc


def abonelik_tespiti(kullanici_id, bugun=None, db_path=None):
    """Aynı açıklamayla, ayda tek kez, benzer tutarla (±%10) üst üste en az 3 ay tekrar eden giderleri bulur.
    Ayda birden çok kez giren harcamalar (market gibi) abonelik sayılmaz."""
    bugun = bugun or date.today()
    bu_ay_indeksi = bugun.year * 12 + bugun.month - 1
    conn = baglan(db_path)
    satirlar = conn.execute(
        """SELECT aciklama, tutar, tarih FROM islemler
           WHERE kullanici_id = ? AND tur = 'gider' AND aciklama IS NOT NULL AND trim(aciklama) != ''
           ORDER BY tarih""",
        (kullanici_id,),
    ).fetchall()
    conn.close()

    gruplar = defaultdict(lambda: defaultdict(list))   # ad -> ay_indeksi -> [(tutar, tarih, orijinal)]
    for s in satirlar:
        y, a = int(s["tarih"][:4]), int(s["tarih"][5:7])
        gruplar[sadelestir(s["aciklama"])][y * 12 + a - 1].append((s["tutar"], s["tarih"], s["aciklama"]))

    sonuc = []
    for ad, tum_aylar in gruplar.items():
        aylar = {i: v for i, v in tum_aylar.items() if len(v) == 1}   # ayda tek kayıt
        if not aylar:
            continue
        sirali = sorted(aylar)
        seri = [sirali[0]]
        en_iyi = []
        for onceki, simdiki in zip(sirali, sirali[1:]):
            if simdiki == onceki + 1:
                seri.append(simdiki)
            else:
                en_iyi = max(en_iyi, seri, key=len)
                seri = [simdiki]
        en_iyi = max(en_iyi, seri, key=len)
        if len(en_iyi) < 3 or en_iyi[-1] < bu_ay_indeksi - 1:
            continue
        tutarlar = [aylar[i][0][0] for i in en_iyi]
        medyan = statistics.median(tutarlar)
        if all(abs(t - medyan) <= medyan * 0.10 for t in tutarlar):
            son = max(k[1] for i in en_iyi for k in aylar[i])
            sonuc.append({"ad": aylar[en_iyi[0]][0][2], "aylik_tutar": medyan,
                          "ay_sayisi": len(en_iyi), "son_tarih": son})
    return sorted(sonuc, key=lambda x: -x["aylik_tutar"])


def harcama_analizi(kullanici_id, bugun=None, db_path=None):
    """Üç analizi tek pakette verir (agent ve tavsiye için)."""
    bugun = bugun or date.today()
    return {
        "ay_sonu_tahmini": ay_sonu_tahmini(kullanici_id, bugun.year, bugun.month, bugun, db_path),
        "anormal_harcamalar": anormal_harcamalar(kullanici_id, bugun.year, bugun.month, db_path=db_path),
        "abonelikler": abonelik_tespiti(kullanici_id, bugun, db_path),
    }
