"""Elo 評分。每場先記下賽前評分差，當天全部記完，才用賽果更新評分。"""
from collections import defaultdict, namedtuple
from itertools import groupby

START = 1500.0
SCORE = {0: 1.0, 1: 0.5, 2: 0.0}  # 主隊得分：主勝、平、客勝

# d：賽前評分差（含主場優勢）；asof：兩隊評分最後一次更新的日期
Rated = namedtuple("Rated", "d asof home_after away_after")


def start_season(ratings, updated, teams, alpha):
    """升級球隊接手上季降級球隊的平均評分，再讓所有球隊往 1500 回歸。"""
    if not ratings:
        return {t: START for t in teams}, {t: None for t in teams}
    relegated = [r for t, r in sorted(ratings.items()) if t not in teams]
    entry = sum(relegated) / len(relegated)
    last_day = max(updated.values())
    new = {t: START + (1 - alpha) * (ratings.get(t, entry) - START) for t in teams}
    return new, {t: updated.get(t, last_day) for t in teams}


def run_elo(matches, k, hfa, alpha):
    """matches 必須依球季與日期排序。回傳與 matches 同順序的 Rated。"""
    teams = defaultdict(set)
    for m in matches:
        teams[m.season].update((m.home, m.away))

    ratings, updated, season, out = {}, {}, None, []
    for (this_season, day), group in groupby(matches, key=lambda m: (m.season, m.date)):
        if this_season != season:
            ratings, updated = start_season(ratings, updated, teams[this_season], alpha)
            season = this_season
        group = list(group)

        # 第一步：只預測
        before = []
        for m in group:
            dates = [x for x in (updated[m.home], updated[m.away]) if x]
            before.append((ratings[m.home] + hfa - ratings[m.away], max(dates, default=None)))

        # 第二步：全部預測完才更新
        for m, (d, asof) in zip(group, before):
            expected = 1 / (1 + 10 ** (-d / 400))
            change = k * (SCORE[m.result] - expected)
            ratings[m.home] += change
            ratings[m.away] -= change
            updated[m.home] = updated[m.away] = day
            out.append(Rated(d, asof, ratings[m.home], ratings[m.away]))
    return out
