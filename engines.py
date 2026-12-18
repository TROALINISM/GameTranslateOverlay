"""
Free translation engines, ordered from most generous free usage to least.

Every engine is a function  f(texts: list[str], src: str, dst: str) -> list[str]
using ISO-639-1 style codes ("en", "es", "ar", "zh-CN", ...) and src may be "auto".
`translate_chain` tries the enabled engines in order and falls back to the next
one on any error, rate limit, or empty/unchanged result. An engine that fails is
put on a short cooldown so a rate-limited service isn't hammered.
"""
import threading
import time

import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
TIMEOUT = 8


def _ts(engine, auto_ok=True, code_map=None):
    """Wrap an engine from the `translators` package (imported lazily: it is slow to import)."""
    def run(texts, src, dst):
        import translators as ts
        if src == "auto" and not auto_ok:
            raise ValueError(f"{engine} needs a source language (set source_lang)")
        m = code_map or (lambda c: "zh" if c.lower().startswith("zh") else c)
        s = src if src == "auto" else m(src)
        one = lambda t: str(ts.translate_text(t, translator=engine, from_language=s,
                                              to_language=m(dst), timeout=TIMEOUT))
        if len(texts) == 1:
            return [one(texts[0])]
        try:
            parts = one("\n".join(texts)).split("\n")
        except Exception:
            parts = []
        if len(parts) != len(texts):
            parts = [str(ts.translate_text(t, translator=engine, from_language=s,
                                           to_language=m(dst), timeout=TIMEOUT)) for t in texts]
        return parts
    return run


# ---------- engines implemented directly ----------

def google(texts, src, dst):
    r = requests.get("https://translate.googleapis.com/translate_a/single",
                     params={"client": "gtx", "sl": src, "tl": dst, "dt": "t", "q": "\n".join(texts)},
                     headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    full = "".join(seg[0] for seg in r.json()[0] if seg[0])
    parts = full.split("\n")
    if len(parts) != len(texts):
        raise ValueError("line mismatch")
    return parts


_MM = {"en": "en-GB", "ar": "ar-SA", "es": "es-ES", "fr": "fr-FR", "de": "de-DE", "ru": "ru-RU",
       "pt": "pt-PT", "tr": "tr-TR", "ja": "ja-JP", "ko": "ko-KR", "zh-CN": "zh-CN", "zh-TW": "zh-TW",
       "it": "it-IT", "pl": "pl-PL", "nl": "nl-NL", "uk": "uk-UA", "vi": "vi-VN", "th": "th-TH",
       "id": "id-ID", "hi": "hi-IN", "sv": "sv-SE", "fa": "fa-IR"}


def mymemory(texts, src, dst):
    """MyMemory: ~5,000 chars/day anonymous. Needs an explicit source language."""
    if src == "auto":
        raise ValueError("MyMemory needs a source language")
    out = []
    for t in texts:
        r = requests.get("https://api.mymemory.translated.net/get",
                         params={"q": t, "langpair": f"{_MM.get(src, src)}|{_MM.get(dst, dst)}"},
                         headers=UA, timeout=TIMEOUT)
        r.raise_for_status()
        j = r.json()
        if j.get("responseStatus") not in (200, "200"):
            raise ValueError(j.get("responseDetails"))
        out.append(j["responseData"]["translatedText"])
    return out


_ISO3 = {"en": "eng", "es": "spa", "fr": "fra", "de": "deu", "it": "ita", "pt": "por", "ar": "ara",
         "ru": "rus", "tr": "tur", "pl": "pol", "nl": "nld", "uk": "ukr", "ca": "cat", "ro": "ron"}


def apertium(texts, src, dst):
    """Apertium: rule-based, unlimited, but only some language pairs (mostly European)."""
    if src == "auto":
        raise ValueError("Apertium needs a source language")
    out = []
    for t in texts:
        r = requests.get("https://apertium.org/apy/translate",
                         params={"q": t, "langpair": f"{_ISO3.get(src, src)}|{_ISO3.get(dst, dst)}"},
                         headers=UA, timeout=TIMEOUT)
        r.raise_for_status()
        j = r.json()
        if j.get("responseStatus") != 200:
            raise ValueError(j.get("responseDetails"))
        out.append(j["responseData"]["translatedText"].replace("*", ""))
    return out


_LOC = {"en": "en_US", "es": "es_ES", "fr": "fr_FR", "de": "de_DE", "it": "it_IT", "pt": "pt_PT",
        "ru": "ru_RU", "ar": "ar_EG", "tr": "tr_TR", "ja": "ja_JP", "ko": "ko_KR", "zh-CN": "zh-Hans_CN",
        "zh-TW": "zh-Hant_TW", "pl": "pl_PL", "nl": "nl_NL", "uk": "uk_UA", "vi": "vi_VN", "th": "th_TH",
        "id": "id_ID", "hi": "hi_IN", "sv": "sv_SE", "fa": "fa_IR"}


def _locale(code, sep):
    loc = _LOC.get(code, code)
    if sep == "-":  # iTranslate style
        loc = {"ar_EG": "ar-SA", "zh-Hans_CN": "zh-CN", "zh-Hant_TW": "zh-TW"}.get(loc, loc.replace("_", "-"))
    return loc


def _strip_html(fn):
    import html, re
    def run(texts, src, dst):
        return [html.unescape(re.sub(r"<[^>]+>", "", t)) for t in fn(texts, src, dst)]
    return run


# ---------- the ordered list ----------
# (id, display name, function)  -- most generous free usage first.
ENGINES = [
    ("google",        "Google Translate",          google),
    ("bing",          "Bing Translator",           _ts("bing")),
    ("yandex",        "Yandex Translate",          _ts("yandex")),
    ("google_alt",    "Google (alt. endpoint)",    _ts("google")),
    ("alibaba",       "Alibaba Translate",         _ts("alibaba", auto_ok=False)),
    ("sogou",         "Sogou Translate",           _ts("sogou")),
    ("youdao",        "Youdao Translate",          _ts("youdao", auto_ok=False)),
    ("caiyun",        "Caiyun Xiaoyi",             _ts("caiyun")),
    ("iciba",         "iCIBA (Kingsoft)",          _ts("iciba", auto_ok=False)),
    ("reverso",       "Reverso",                   _ts("reverso", auto_ok=False)),
    ("systran",       "SYSTRAN",                   _ts("sysTran", auto_ok=False)),
    ("languagewire",  "LanguageWire",              _ts("languageWire", auto_ok=False)),
    ("lara",          "Lara (Translated)",         _ts("lara")),
    ("xunjie",        "Xunjie",                    _ts("xunjie", auto_ok=False)),
    ("lingvanex",     "Lingvanex",                 _ts("lingvanex", auto_ok=False, code_map=lambda c: _locale(c, "_"))),
    ("itranslate",    "iTranslate",                _ts("itranslate", auto_ok=False, code_map=lambda c: _locale(c, "-"))),
    ("argos",         "Argos (open source)",       _ts("argos")),
    ("apertium",      "Apertium",                  apertium),
    ("elia",          "Elia (eu/es/fr/en only)",   _strip_html(_ts("elia", auto_ok=False))),
    ("translatecom",  "Translate.com",             _ts("translateCom")),
    ("mymemory",      "MyMemory",                  mymemory),
]
ENGINE_BY_ID = {e[0]: e for e in ENGINES}

_cooldown = {}  # id -> time it may be used again


def translate_chain(texts, src, dst, enabled=None, log=print):
    """Translate `texts`; returns (translations, engine_name). Raises if every engine fails."""
    ids = enabled or [e[0] for e in ENGINES]
    now = time.time()
    errors = []
    # Try engines not on cooldown first, then the cooled-down ones as a last resort.
    order = [i for i in ids if _cooldown.get(i, 0) <= now] + [i for i in ids if _cooldown.get(i, 0) > now]
    for eid in order:
        if eid not in ENGINE_BY_ID:
            continue
        _, name, fn = ENGINE_BY_ID[eid]
        try:
            out = fn(texts, src, dst)
            out = [(o or "").strip() for o in out]
            if len(out) != len(texts) or not any(out) or any(o in ("None", "null") for o in out):
                raise ValueError("empty result")
            _cooldown.pop(eid, None)
            return out, name
        except Exception as e:
            _cooldown[eid] = time.time() + 120
            errors.append(f"{name}: {type(e).__name__}: {str(e)[:80]}")
            log(f"[{name}] failed -> next engine ({type(e).__name__}: {str(e)[:80]})")
    raise RuntimeError("All translators failed:\n" + "\n".join(errors))
