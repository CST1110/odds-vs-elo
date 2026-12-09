"""網站的國家隊（FIFA）延伸：python make_fifa.py

不屬於英超專題的正式分析（沒有賠率可比），只是讓網站也能算國家隊的 Elo 機率。
資料：data/fifa/results.csv，來自 github.com/martj42/international_results（CC0）。
做法比照英超：2010–2017 挑參數、1990–2017 擬合平局模型、2018 之後當測試期，只跑一次。
"""
import csv
import hashlib
import json
from datetime import date
from itertools import product
from pathlib import Path

import numpy as np

from src.draw_model import fit, predict

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "fifa" / "results.csv"
GRID = {"k": [20, 30, 40, 50, 60, 80, 100], "hfa": [50, 100, 150]}
TRAIN, VAL, TEST = (1990, 2009), (2010, 2017), (2018, 9999)


def load():
    out = []
    with DATA.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["home_score"] in ("", "NA"):
                continue  # 還沒比的場次
            h, a = int(r["home_score"]), int(r["away_score"])
            out.append((date.fromisoformat(r["date"]), r["home_team"], r["away_team"],
                        0 if h > a else 1 if h == a else 2, r["neutral"] == "TRUE", r["tournament"] == "Friendly"))
    return sorted(out, key=lambda m: m[0])  # sorted 是穩定排序，同一天保持原檔順序


def run(matches, k, hfa):
    """依日期逐場：先記賽前評分差 d，再更新。友誼賽的 K 減半，中立場地沒有主場優勢。"""
    ratings, ds = {}, []
    for day, home, away, res, neutral, friendly in matches:
        rh, ra = ratings.get(home, 1500.0), ratings.get(away, 1500.0)
        d = rh + (0 if neutral else hfa) - ra
        ds.append(d)
        change = (k / 2 if friendly else k) * ((1, 0.5, 0)[res] - 1 / (1 + 10 ** (-d / 400)))
        ratings[home], ratings[away] = rh + change, ra - change
    return np.array(ds), ratings


def mask(matches, first, last):
    return np.array([first <= m[0].year <= last for m in matches])


def main():
    matches = load()
    result = np.array([m[3] for m in matches])
    train, val, test = (mask(matches, *p) for p in (TRAIN, VAL, TEST))

    def ll(p, sel):
        return float(-np.log(p[np.arange(sel.sum()), result[sel]]).mean())

    scores = []
    for k, hfa in product(GRID["k"], GRID["hfa"]):
        d, _ = run(matches, k, hfa)
        scores.append((ll(predict(fit(d[train], result[train]), d[val]), val), k, hfa))
    _, k, hfa = min(scores)

    d, ratings = run(matches, k, hfa)
    seen = train | val
    coef = fit(d[seen], result[seen])
    base = [float((result[seen] == i).mean()) for i in range(3)]
    p = predict(coef, d[test])
    assert np.allclose(p.sum(axis=1), 1)
    y = np.eye(3)[result[test]]
    elo_ll, base_ll = ll(p, test), ll(np.tile(base, (test.sum(), 1)), test)
    assert elo_ll < base_ll, "Elo 在測試期不比歷史比例準，參數可能有問題"

    active = {t for m in matches if m[0] >= date(2022, 1, 1) for t in m[1:3]}
    out = {
        "source": "github.com/martj42/international_results（CC0），sha256 " + hashlib.sha256(DATA.read_bytes()).hexdigest(),
        "k": k, "hfa": hfa, "draw_model": list(coef), "last_day": matches[-1][0].isoformat(),
        "test": {"from": f"{TEST[0]}-01-01", "matches": int(test.sum()),
                 "elo_log_loss": round(elo_ll, 4), "base_log_loss": round(base_ll, 4),
                 "uniform_log_loss": round(float(np.log(3)), 4),
                 "elo_brier": round(float(((p - y) ** 2).sum(axis=1).mean()), 4),
                 "elo_hit_rate": round(float((p.argmax(axis=1) == result[test]).mean()), 4)},
        "ratings": {t: round(r, 3) for t, r in sorted(ratings.items()) if t in active},
    }
    (ROOT / "docs" / "fifa.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"K = {k}、主場優勢 = {hfa}；測試期 {out['test']['matches']} 場 log loss：Elo {elo_ll:.4f}、歷史比例 {base_ll:.4f}")


if __name__ == "__main__":
    main()
