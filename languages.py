"""Language list shown to the user, and translation of our codes into each service's own codes."""
import unicodedata

from language_data import NAMES, SUPPORTED

# Shown first in menus; everything else follows alphabetically.
COMMON = ["en", "ar", "es", "fr", "de", "it", "pt", "ru", "tr", "pl", "nl", "uk", "ja", "ko",
          "zh-CN", "zh-TW", "vi", "th", "id", "hi", "sv", "fa"]
LANGS = [(c, NAMES[c]) for c in COMMON] + [(c, n) for c, n in NAMES.items() if c not in COMMON]


class NotSupported(ValueError):
    """The service cannot do this language pair. Not a failure of the service."""


# Other spellings of the same language, in order of preference.
_ALIASES = {
    "zh-CN": ["zh", "zh-CN", "zh-CHS", "zh-Hans", "zh-Hans_CN"],
    "zh-TW": ["zh-TW", "zh-tw", "zh-Hant", "zh-CHT", "cht", "zh-Hant_TW"],
    "en": ["en", "en-US", "en_US", "eng"], "es": ["es", "es-ES", "es_ES", "spa"],
    "fr": ["fr", "fr-FR", "fr_FR", "fra"], "pt": ["pt-BR", "pt_BR", "pt-br", "pt", "por"],
    "pt-PT": ["pt-PT", "pt_PT"], "fr-CA": ["fr-CA", "fr_CA", "fr-ca"],
    "ar": ["ar", "ar-SA", "ar_EG", "ara"], "he": ["he", "iw", "he_IL"], "jv": ["jv", "jw", "jav"],
    "no": ["no", "nb", "nb-NO", "no_NO", "nob"], "tl": ["tl", "fil", "fil-PH", "tl_PH"],
    "sr": ["sr", "sr-Cyrl", "sr-Cyrl-RS", "sr-Cyrl_RS"], "mn": ["mn", "mn-Cyrl"],
    "ku": ["kmr", "ku"], "hmn": ["hmn", "mww"], "eo": ["eo", "epo"], "ny": ["ny", "nya"],
    "lg": ["lg", "lug"], "rn": ["rn", "run"], "li": ["li", "lim"], "tg": ["tg", "tgk"],
    "yi": ["yi", "ydd"], "fa-AF": ["fa-AF", "prs"], "bs": ["bs", "bs-Latn"],
    # Apertium uses three-letter codes
    "af": ["af", "afr"], "be": ["be", "bel"], "br": ["br", "bre"], "bg": ["bg", "bul"],
    "ca": ["ca", "cat"], "cy": ["cy", "cym"], "da": ["da", "dan"], "eu": ["eu", "eus"],
    "gl": ["gl", "glg"], "hi": ["hi", "hin"], "id": ["id", "ind"], "is": ["is", "isl"],
    "it": ["it", "ita"], "kk": ["kk", "kaz"], "mk": ["mk", "mkd"], "mt": ["mt", "mlt"],
    "nl": ["nl", "nld"], "oc": ["oc", "oci"], "pl": ["pl", "pol"], "ro": ["ro", "ron"],
    "ru": ["ru", "rus"], "sl": ["sl", "slv"], "se": ["se", "sme"], "sv": ["sv", "swe"],
    "tt": ["tt", "tat"], "tr": ["tr", "tur"], "uk": ["uk", "ukr"], "ur": ["ur", "urd"],
}
# Same code, different language: Microsoft's "ku" is Sorani, not Kurmanji.
_OVERRIDES = {("bing", "ku"): "kmr", ("bing", "ckb"): "ku", ("lingvanex", "ku"): None,
              ("argos", "zh-CN"): None}  # the library sends Argos a Chinese code it rejects


def service_code(service, code):
    """Our language code -> the code `service` uses. Raises NotSupported."""
    known = SUPPORTED[service]
    if (service, code) in _OVERRIDES:
        forced = _OVERRIDES[service, code]
        if forced:
            return forced
        raise NotSupported(f"{service} does not support {NAMES[code]}")
    for c in _ALIASES.get(code, [code]):
        if c in known:
            return c
    if "-" not in code:  # locale-style services: "de" -> "de_DE" / "de-DE"
        regional = sorted(k for k in known if k.startswith((code + "_", code + "-"))
                          and len(k) == len(code) + 3)
        if regional:
            return regional[0]
    raise NotSupported(f"{service} does not support {NAMES.get(code, code)}")


def service_pair(service, src, dst):
    """(source, target) in the service's own codes. `src` may be "auto"."""
    t = service_code(service, dst)
    if src == "auto":
        return "auto", t
    s = service_code(service, src)
    known = SUPPORTED[service]
    if isinstance(known, dict) and t not in known[s]:
        raise NotSupported(f"{service} cannot translate {NAMES.get(src, src)} to {NAMES.get(dst, dst)}")
    return s, t

# Written from right to left
RTL = {"ar", "fa", "fa-AF", "bal", "dv", "he", "ckb", "ms-Arab", "bm-Nkoo", "ps", "pa-Arab", "sd", "ur", "ug", "yi"}


def rtl_layout(text, measure, width):
    """Lays out right-to-left text that may contain Latin words.

    Tk always assumes left-to-right, which swaps the parts of a mixed sentence. A direction mark
    fixes that, but only for one drawn line, so wrap here and mark every line.
    """
    out = []
    for paragraph in text.split("\n"):
        if not any(unicodedata.bidirectional(c) in ("R", "AL") for c in paragraph):
            out.append(paragraph)  # nothing right-to-left in it, such as "GG"
            continue
        line = ""
        for word in paragraph.split():
            longer = f"{line} {word}" if line else word
            if line and measure(longer) > width:
                out.append(f"\u202b{line}\u202c")
                longer = word
            line = longer
        out.append(f"\u202b{line}\u202c")
    return "\n".join(out)
