"""
Free translation engines, ordered from best to worst by free usage and translation quality
(see INFO and tools/benchmark.py).

Every engine is a function  f(texts: list[str], src: str, dst: str) -> list[str]
using ISO-639-1 style codes ("en", "es", "ar", "zh-CN", ...) and src may be "auto".
`translate_chain` tries the enabled engines in order and falls back to the next
one on any error, rate limit, or empty/unchanged result. An engine that fails is
put on a short cooldown so a rate-limited service isn't hammered.
"""
import threading
import time

import requests

from languages import NotSupported, service_pair

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
TIMEOUT = 8


def _ts(engine, auto_ok=True):
    """Wrap an engine from the `translators` package (imported lazily: it is slow to import)."""
    def run(texts, src, dst):
        import translators as ts
        if src == "auto" and not auto_ok:
            raise NotSupported(f"{engine} needs a source language (set source_lang)")
        s, d = service_pair(engine, src, dst)
        one = lambda t: str(ts.translate_text(t, translator=engine, from_language=s,
                                              to_language=d, timeout=TIMEOUT))
        if len(texts) == 1:
            return [one(texts[0])]
        try:
            parts = one("\n".join(texts)).split("\n")
        except Exception:
            parts = []
        if len(parts) != len(texts):
            parts = [one(t) for t in texts]
        return parts
    run.service, run.auto_ok = engine, auto_ok
    return run


# ---------- engines implemented directly ----------

def google(texts, src, dst):
    src, dst = service_pair("google", src, dst)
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
        raise NotSupported("MyMemory needs a source language")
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


def apertium(texts, src, dst):
    """Apertium: rule-based, unlimited, but only some language pairs (mostly European)."""
    if src == "auto":
        raise NotSupported("Apertium needs a source language")
    src, dst = service_pair("apertium", src, dst)
    out = []
    for t in texts:
        r = requests.get("https://apertium.org/apy/translate",
                         params={"q": t, "langpair": f"{src}|{dst}"},
                         headers=UA, timeout=TIMEOUT)
        r.raise_for_status()
        j = r.json()
        if j.get("responseStatus") != 200:
            raise ValueError(j.get("responseDetails"))
        out.append(j["responseData"]["translatedText"].replace("*", ""))
    return out


# what supports() needs to know; None = the service publishes no language list
google.service, google.auto_ok = "google", True
mymemory.service, mymemory.auto_ok = None, False
apertium.service, apertium.auto_ok = "apertium", False


def _strip_html(fn):
    import html, re
    def run(texts, src, dst):
        return [html.unescape(re.sub(r"<[^>]+>", "", t)) for t in fn(texts, src, dst)]
    run.service, run.auto_ok = fn.service, fn.auto_ok
    return run


# ---------- the ordered list ----------
# (id, display name, function), best first. Keep the order in step with INFO.
ENGINES = [
    ("google",       "Google Translate",        google),
    ("bing",         "Bing Translator",         _ts("bing")),
    ("lingvanex",    "Lingvanex",               _ts("lingvanex", auto_ok=False)),
    ("google_alt",   "Google (alt. endpoint)",  _ts("google")),
    ("lara",         "Lara (Translated)",       _ts("lara")),
    ("systran",      "SYSTRAN",                 _ts("sysTran", auto_ok=False)),
    ("alibaba",      "Alibaba Translate",       _ts("alibaba", auto_ok=False)),
    ("reverso",      "Reverso",                 _ts("reverso", auto_ok=False)),
    ("xunjie",       "Xunjie",                  _ts("xunjie", auto_ok=False)),
    ("sogou",        "Sogou Translate",         _ts("sogou")),
    ("youdao",       "Youdao Translate",        _ts("youdao", auto_ok=False)),
    ("iciba",        "iCIBA (Kingsoft)",        _ts("iciba", auto_ok=False)),
    ("yandex",       "Yandex Translate",        _ts("yandex")),
    ("caiyun",       "Caiyun Xiaoyi",           _ts("caiyun")),
    ("translatecom", "Translate.com",           _ts("translateCom")),
    ("mymemory",     "MyMemory",                mymemory),
    ("elia",         "Elia",                    _strip_html(_ts("elia", auto_ok=False))),
    ("itranslate",   "iTranslate",              _ts("itranslate", auto_ok=False)),
    ("languagewire", "LanguageWire",            _ts("languageWire", auto_ok=False)),
    ("argos",        "Argos (open source)",     _ts("argos")),
    ("apertium",     "Apertium",                apertium),
]


def _info(tier, usage, quality, tags):
    return {"tier": tier, "score": round((usage + quality) / 2), "usage": usage, "quality": quality, "tags": tags}


# Benchmark of 2026-12-19 (tools/benchmark.py, 42 game-chat lines, 14 language pairs).
# usage:   % of all 42 rapid requests answered; unsupported languages count as unanswered.
#          Two are lowered by hand: MyMemory (30, reported cap of 5,000 characters a day) and
#          Translate.com (40, stopped after 40 requests and still refused some minutes later).
# quality: similarity to reference translations, 0-100. A few points apart is a tie.
# score:   average of the two. Near-ties at the top are ordered by number of languages.
INFO = {
    "google":       _info("S", 100, 91, ["all-languages", "auto-detect"]),
    "bing":         _info("S", 100, 91, ["many-languages", "auto-detect"]),
    "lingvanex":    _info("S", 100, 92, ["many-languages", "fast"]),
    "google_alt":   _info("S", 100, 92, ["all-languages", "auto-detect", "backup-for-google"]),
    "lara":         _info("A", 95, 91, ["many-languages", "auto-detect", "fast"]),
    "systran":      _info("A", 98, 87, ["fast"]),
    "alibaba":      _info("A", 98, 84, ["many-languages"]),
    "reverso":      _info("A", 93, 88, ["slow"]),
    "xunjie":       _info("B", 86, 92, ["best-quality-tie", "rate-limited"]),
    "sogou":        _info("B", 93, 82, ["auto-detect", "few-languages"]),
    "youdao":       _info("B", 93, 80, ["many-languages", "no-turkish"]),
    "iciba":        _info("B", 100, 73, ["many-languages", "loose-wording"]),
    "yandex":       _info("B", 79, 91, ["auto-detect", "fast", "european-languages"]),
    "caiyun":       _info("C", 69, 87, ["auto-detect", "few-languages", "rate-limited"]),
    "translatecom": _info("C", 40, 90, ["auto-detect", "fast", "strict-limit"]),
    "mymemory":     _info("C", 30, 90, ["daily-cap"]),
    "elia":         _info("D", 29, 88, ["few-languages"]),
    "itranslate":   _info("D", 24, 92, ["best-quality-tie", "strict-limit"]),
    "languagewire": _info("D", 21, 85, ["few-languages"]),
    "argos":        _info("D", 24, 74, ["auto-detect", "strict-limit"]),
    "apertium":     _info("D", 14, 67, ["few-pairs", "literal-wording"]),
}
ENGINE_BY_ID = {e[0]: e for e in ENGINES}

def supports(eid, src, dst):
    """Can this translator do this pair at all? `src` may be "auto". No network use."""
    fn = ENGINE_BY_ID[eid][2]
    if src == "auto" and not fn.auto_ok:
        return False
    try:
        if fn.service:
            service_pair(fn.service, src, dst)
        return True
    except NotSupported:
        return False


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
        except NotSupported as e:
            errors.append(f"{name}: {e}")
        except Exception as e:
            _cooldown[eid] = time.time() + 120
            errors.append(f"{name}: {type(e).__name__}: {str(e)[:80]}")
            log(f"[{name}] failed -> next engine ({type(e).__name__}: {str(e)[:80]})")
    raise RuntimeError("All translators failed:\n" + "\n".join(errors))
