"""Scores every translator on short game-chat lines. Run: python tools/benchmark.py [out.json]

Quality = chrF2 (character n-gram overlap, 0-100) against the closest of several reference
translations. The sample is small, so treat gaps of a few points as a tie.
Each line is its own request, so "answered" also shows how a service copes with ~40 quick calls.
"""
import json, os, statistics, sys, time, warnings
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engines
from languages import NotSupported

HELP = ["I need help at the base", "I need help in the base", "need help at base"]
BEHIND = ["Watch out, there is an enemy behind you", "Careful, there's an enemy behind you",
          "Be careful, there is an enemy behind you"]
GG = ["Good game, see you tomorrow", "Good game, see you all tomorrow", "Good match, see you tomorrow"]
CASES = [
    ("es", "en", ["necesito ayuda en la base", "cuidado, hay un enemigo detrás de ti", "buena partida, nos vemos mañana"]),
    ("fr", "en", ["j'ai besoin d'aide à la base", "attention, il y a un ennemi derrière toi", "bonne partie, à demain"]),
    ("de", "en", ["ich brauche Hilfe in der Basis", "Vorsicht, hinter dir ist ein Gegner", "gutes Spiel, bis morgen"]),
    ("pt", "en", ["preciso de ajuda na base", "cuidado, tem um inimigo atrás de você", "bom jogo, até amanhã"]),
    ("ru", "en", ["мне нужна помощь на базе", "осторожно, сзади тебя враг", "хорошая игра, до завтра"]),
    ("tr", "en", ["üste yardıma ihtiyacım var", "dikkat et, arkanda bir düşman var", "iyi oyundu, yarın görüşürüz"]),
    ("ar", "en", ["أحتاج مساعدة في القاعدة", "احذر، هناك عدو خلفك", "لعبة جيدة، أراكم غدا"]),
    ("zh-CN", "en", ["我在基地需要帮助", "小心，你身后有敌人", "打得不错，明天见"]),
    ("ja", "en", ["基地で助けが必要です", "気をつけて、後ろに敵がいるよ", "いい試合だった、また明日"]),
    ("ko", "en", ["기지에서 도움이 필요해요", "조심해, 네 뒤에 적이 있어", "좋은 게임이었어, 내일 봐"]),
]
CASES = [(s, d, list(zip(lines, [HELP, BEHIND, GG]))) for s, d, lines in CASES]
EN = ["I need help at the base", "watch out, there is an enemy behind you", "good game, see you tomorrow"]
for dst, refs in {
    "es": [["Necesito ayuda en la base"], ["Cuidado, hay un enemigo detrás de ti", "Ten cuidado, hay un enemigo detrás de ti"],
           ["Buena partida, nos vemos mañana", "Buen juego, nos vemos mañana", "Buen partido, hasta mañana"]],
    "fr": [["J'ai besoin d'aide à la base"], ["Attention, il y a un ennemi derrière toi", "Attention, il y a un ennemi derrière vous", "Fais attention, il y a un ennemi derrière toi"],
           ["Bonne partie, à demain", "Bon match, à demain", "Bien joué, à demain"]],
    "de": [["Ich brauche Hilfe in der Basis", "Ich brauche Hilfe an der Basis"], ["Vorsicht, hinter dir ist ein Feind", "Pass auf, hinter dir ist ein Gegner", "Achtung, da ist ein Feind hinter dir"],
           ["Gutes Spiel, bis morgen", "Gutes Spiel, wir sehen uns morgen"]],
    "ru": [["Мне нужна помощь на базе"], ["Осторожно, позади тебя враг", "Берегись, сзади тебя враг", "Осторожно, за тобой враг", "Осторожно, позади вас враг"],
           ["Хорошая игра, до завтра", "Хорошая игра, увидимся завтра"]],
}.items():
    CASES.append(("en", dst, list(zip(EN, refs))))


def chrf(hyp, ref, n=6, beta=2):
    h, r = ("".join(c for c in x.lower() if c.isalnum()) for x in (hyp, ref))
    ps, rs = [], []
    for k in range(1, n + 1):
        a, b = (Counter(x[i:i + k] for i in range(len(x) - k + 1)) for x in (h, r))
        if a and b:
            m = sum((a & b).values())
            ps.append(m / sum(a.values())); rs.append(m / sum(b.values()))
    if not ps or not sum(ps):
        return 0.0
    p, q = statistics.mean(ps), statistics.mean(rs)
    return 100 * (1 + beta**2) * p * q / (beta**2 * p + q)


def run(engine):
    eid, name, fn = engine[:3]
    rows, unsupported = [], []
    for src, dst, items in CASES:
        for text, refs in items:
            t0 = time.time()
            try:
                out = fn([text], src, dst)[0].strip()
                rows.append(dict(pair=f"{src}>{dst}", src=text, out=out, sec=time.time() - t0,
                                 score=max(chrf(out, r) for r in refs)))
            except NotSupported:
                unsupported.append(f"{src}>{dst}")
                break
            except Exception as e:
                rows.append(dict(pair=f"{src}>{dst}", src=text, err=f"{type(e).__name__}: {e}"[:120]))
    good = [r for r in rows if "out" in r]
    return dict(id=eid, name=name, rows=rows, unsupported=unsupported, asked=len(rows), answered=len(good),
                quality=round(statistics.mean(r["score"] for r in good), 1) if good else 0,
                median_sec=round(statistics.median(r["sec"] for r in good), 2) if good else None)


if __name__ == "__main__":
    import translators  # noqa: F401  (slow import, keep it out of the timings)
    with ThreadPoolExecutor(5) as ex:
        res = list(ex.map(run, engines.ENGINES))
    for r in sorted(res, key=lambda r: -r["quality"]):
        print(f"{r['name']:<26} quality {r['quality']:>5}  answered {r['answered']}/{r['asked']}  "
              f"median {r['median_sec']}s  unsupported {len(r['unsupported'])}/14")
    if len(sys.argv) > 1:
        json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
