"""Yapay zekâ servisine (Google Gemini API) bağlanan ortak katman."""
import json

from flask import current_app
from google import genai
from google.genai import types

import config


class LLMHatasi(Exception):
    """Kullanıcıya gösterilebilecek yapay zekâ hatası."""


def istemci_getir():
    sahte = current_app.config.get("LLM_ISTEMCI")   # testlerde sahte istemci buraya konur
    if sahte is not None:
        return sahte
    if not config.GEMINI_API_KEY:
        raise LLMHatasi(
            "Yapay zekâ anahtarı yok. .env dosyasına GEMINI_API_KEY=... satırını ekle ve uygulamayı yeniden başlat."
        )
    uzantilar = current_app.extensions.setdefault("gemini_istemci", {})
    istemci = uzantilar.get(config.GEMINI_API_KEY)
    if istemci is not None:
        return istemci
    try:
        istemci = genai.Client(
            api_key=config.GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=45_000),
        )
        uzantilar[config.GEMINI_API_KEY] = istemci
        return istemci
    except Exception as e:
        raise LLMHatasi(f"Gemini istemcisi başlatılamadı: {e}")


def model_adi():
    return current_app.config.get("LLM_MODEL") or config.GEMINI_MODEL


def metin_al(yanit):
    """Cevaptaki metin parçalarını birleştirir."""
    metin = getattr(yanit, "text", None)
    if isinstance(metin, str) and metin.strip():
        return metin.strip()
    parcalar = []
    for aday in getattr(yanit, "candidates", None) or []:
        icerik = getattr(aday, "content", None)
        for parca in getattr(icerik, "parts", None) or []:
            t = getattr(parca, "text", None)
            if t:
                parcalar.append(t)
    return "".join(parcalar).strip()


def json_ayikla(metin):
    """Cevabın içindeki ilk { ... } bloğunu JSON olarak okur (```json çitleri olsa da çalışır)."""
    bas, son = metin.find("{"), metin.rfind("}")
    if bas == -1 or son <= bas:
        raise LLMHatasi("Yapay zekâ cevabı anlaşılamadı, cümleni daha açık yazıp tekrar dene.")
    try:
        return json.loads(metin[bas:son + 1])
    except json.JSONDecodeError:
        raise LLMHatasi("Yapay zekâ cevabı anlaşılamadı, cümleni daha açık yazıp tekrar dene.")


def tek_istek(sistem, kullanici_metni, max_tokens=600):
    istemci = istemci_getir()
    yanit = istemci.models.generate_content(
        model=model_adi(),
        contents=kullanici_metni,
        config=types.GenerateContentConfig(
            system_instruction=sistem,
            max_output_tokens=max_tokens,
        ),
    )
    metin = metin_al(yanit)
    if not metin:
        raise LLMHatasi("Yapay zekâ boş cevap döndürdü, soruyu tekrar dene.")
    return metin
