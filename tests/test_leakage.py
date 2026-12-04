"""PRD「資料洩漏防護」的自動檢查。全部用自造資料，不需要下載。"""
import random
from datetime import date, timedelta
from itertools import permutations

import numpy as np
import pytest

from src.draw_model import predict
from src.elo import run_elo
from src.load import Match
from src.market import implied
from src.tune import freeze

COEF = (0.006, -0.5, 0.8)  # 固定的平局模型係數


def league(seasons=6, seed=1):
    """每季 6 隊，一天 3 場，每季換掉一隊（升降級）。"""
    rng, out = random.Random(seed), []
    for s in range(seasons):
        teams = [f"T{i}" for i in range(s, s + 6)]
        games = list(permutations(teams, 2))
        rng.shuffle(games)
        day = date(2000 + s, 8, 1)
        while games:
            busy, today = set(), []
            for g in games:
                if not busy & set(g):
                    busy |= set(g)
                    today.append(g)
            for home, away in today:
                games.remove((home, away))
                out.append(Match(2000 + s, day, home, away, rng.choice([0, 0, 1, 2]), {}))
            day += timedelta(days=7)
    return out


def predictions(matches):
    return predict(COEF, [r.d for r in run_elo(matches, 20, 60, 0.1)])


def test_perturbation():
    """改掉第 N 場的賽果，第 1 到 N 場的預測不變，之後的才會變。"""
    matches = league()
    base = predictions(matches)
    for n in (0, 7, 40, 100):
        changed = list(matches)
        changed[n] = changed[n]._replace(result=(changed[n].result + 1) % 3)
        new = predictions(changed)
        assert np.array_equal(base[: n + 1], new[: n + 1])
        assert not np.array_equal(base[n + 1 :], new[n + 1 :])


def test_rating_is_older_than_match():
    matches = league()
    for m, r in zip(matches, run_elo(matches, 20, 60, 0.1)):
        assert r.asof is None or r.asof < m.date


def test_toy_elo_by_hand():
    """K=20、主場優勢 60。期望值是用計算機另外算的，不是程式輸出。"""
    toy = [Match(2000, date(2000, 8, 1), "A", "B", 0, {}),
           Match(2000, date(2000, 8, 8), "C", "A", 1, {}),
           Match(2000, date(2000, 8, 15), "B", "C", 2, {})]
    r = run_elo(toy, 20, 60, 0)
    got = [(x.d, x.home_after, x.away_after) for x in r]
    assert np.allclose(got, TOY, rtol=0, atol=6e-5)


TOY = [(60.0, 1508.2900, 1491.7100), (51.7100, 1498.5226, 1509.7675), (53.1874, 1480.1910, 1510.0416)]


def test_draw_model_takes_only_rating_gap():
    with pytest.raises(ValueError):
        predict(COEF, [[10.0, 2.5], [20.0, 1.8]])
    assert np.allclose(predict(COEF, [-300.0, 0.0, 300.0]).sum(axis=1), 1)


def test_frozen_parameters_ignore_later_results():
    """驗證期之後的賽果全部改掉，凍結的參數必須一模一樣。"""
    cfg = {"split": {"train": [2001, 2002], "val": [2003, 2003]},
           "grid": {"k": [10, 20], "hfa": [60], "alpha": [0.0, 0.2]}}
    matches = league()
    scrambled = [m._replace(result=2) if m.season > 2003 else m for m in matches]
    assert freeze(matches, cfg) == freeze(scrambled, cfg)


def test_implied_probabilities():
    p, over = implied([(2.0, 4.0, 4.0), (1.9, 3.8, 3.8)])
    assert np.allclose(p, [[0.5, 0.25, 0.25]] * 2, rtol=0, atol=1e-9)
    assert np.allclose(over, [0, 1 / 0.95 - 1], rtol=0, atol=1e-9)
