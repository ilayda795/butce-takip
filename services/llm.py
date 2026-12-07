"""Yapay zekâ servisine (Anthropic API) bağlanan ortak katman."""
import json

from flask import current_app

import config


class LLMHatasi(Exception):
    """Kullanıcıya gösterilebilecek yapay zekâ hatası."""


def istemci_getir():
    sahte = current_app.config.get("LLM_ISTEMCI")   # testlerde sahte istemci buraya konur
    if sahte is not None:
        return sahte
    if not config.ANTHROPIC_API_KEY:
        raise LLMHatasi("Yapay zekâ anahtarı yok. .env dosyasına ANTHROPIC_API_KEY=... satırını ekle ve uygulamayı yeniden başlat.")
    try:
        import anthropic
    except ImportError:
        raise LLMHatasi("'anthropic' paketi kurulu değil. Terminalde: pip install anthropic")
    return anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, timeout=45.0, max_retries=2)


def model_adi():
    return current_app.config.get("LLM_MODEL") or config.ANTHROPIC_MODEL


def metin_al(yanit):
    """Cevaptaki metin bloklarını birleştirir."""
    return "".join(b.text for b in yanit.content if getattr(b, "type", "") == "text").strip()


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
    yanit = istemci_getir().messages.create(
        model=model_adi(), max_tokens=max_tokens, system=sistem,
        messages=[{"role": "user", "content": kullanici_metni}],
    )
    return metin_al(yanit)
