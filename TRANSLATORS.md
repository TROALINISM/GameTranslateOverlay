# Translators, best to worst

Tried from top to bottom. Services that do not support your language pair are skipped, and those
marked "no" under Auto-detect are skipped when **Chat language** is *Auto-detect*. You can switch any
of them on or off in the tray menu (**Translators**).

| # | Translator | Tier | Score | Usage | Quality | Languages | Auto-detect | Tags |
|---|---|---|---|---|---|---|---|---|
| 1 | Google Translate | **S** | 96 | 100 | 91 | 249 | yes | `all-languages` `auto-detect` |
| 2 | Bing Translator | **S** | 96 | 100 | 91 | 159 | yes | `many-languages` `auto-detect` |
| 3 | Lingvanex | **S** | 96 | 100 | 92 | 109 | no | `many-languages` `fast` |
| 4 | Google (alt. endpoint) | **S** | 96 | 100 | 92 | 249 | yes | `all-languages` `auto-detect` `backup-for-google` |
| 5 | Lara (Translated) | **A** | 93 | 95 | 91 | 159 | yes | `many-languages` `auto-detect` `fast` |
| 6 | SYSTRAN | **A** | 92 | 98 | 87 | 68 | no | `fast` |
| 7 | Alibaba Translate | **A** | 91 | 98 | 84 | 172 | no | `many-languages` |
| 8 | Reverso | **A** | 90 | 93 | 88 | 41 | no | `slow` |
| 9 | Xunjie | **B** | 89 | 86 | 92 | 64 | no | `best-quality-tie` `rate-limited` |
| 10 | Sogou Translate | **B** | 88 | 93 | 82 | 20 | yes | `auto-detect` `few-languages` |
| 11 | Youdao Translate | **B** | 86 | 93 | 80 | 104 | no | `many-languages` `no-turkish` |
| 12 | iCIBA (Kingsoft) | **B** | 86 | 100 | 73 | 143 | no | `many-languages` `loose-wording` |
| 13 | Yandex Translate | **B** | 85 | 79 | 91 | 34 | yes | `auto-detect` `fast` `european-languages` |
| 14 | Caiyun Xiaoyi | **C** | 78 | 69 | 87 | 19 | yes | `auto-detect` `few-languages` `rate-limited` |
| 15 | Translate.com | **C** | 65 | 40 | 90 | 35 | yes | `auto-detect` `fast` `strict-limit` |
| 16 | MyMemory | **C** | 60 | 30 | 90 | not published | no | `daily-cap` |
| 17 | Elia | **D** | 58 | 29 | 88 | 6 | no | `few-languages` |
| 18 | iTranslate | **D** | 58 | 24 | 92 | 93 | no | `best-quality-tie` `strict-limit` |
| 19 | LanguageWire | **D** | 53 | 21 | 85 | 8 | no | `few-languages` |
| 20 | Argos (open source) | **D** | 49 | 24 | 74 | 49 | yes | `auto-detect` `strict-limit` |
| 21 | Apertium | **D** | 40 | 14 | 67 | 37 | no | `few-pairs` `literal-wording` |

**How this was scored** (2026-12-19, `tools/benchmark.py`): every service got the same 42 short
game-chat lines, one request each, in 14 language pairs.

- **Usage:** share of the 42 requests it answered. Unsupported languages count as unanswered. MyMemory
  and Translate.com are lowered by hand: the first has a reported cap of 5,000 characters a day, the
  second stopped after 40 requests and stayed blocked.
- **Quality:** similarity to reference translations, 0 to 100. The sample is small, so a gap of a few
  points is a tie.
- **Score:** the average of both. Near-ties at the top are ordered by number of languages.

Most of these services publish no limit for free use, so nobody can promise how much they allow. Even
Google has temporarily blocked heavy use.

If no translator you have switched on can auto-detect, the app tells you, switches *Auto-detect* off and
sets **Chat language** to the language you send replies in.

These are free public web services used without accounts. They may change or limit usage at any time, which is why the app falls back automatically.

[Back to the front page](README.md) · [Instructions](INSTRUCTIONS.md)
