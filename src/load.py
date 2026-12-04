"""讀取 CSV。只保留 PRD 白名單上的欄位，其餘在這裡就丟掉。"""
import csv
import io
from collections import namedtuple
from datetime import datetime

from .download import raw_path

# result: 0 = 主勝、1 = 平、2 = 客勝。result 只能當答案，或在賽後更新 Elo。
Match = namedtuple("Match", "season date home away result odds")

RESULTS = {"H": 0, "D": 1, "A": 2}
ODDS = {
    "pre": ("PSH", "PSD", "PSA"),       # Pinnacle 賽前
    "close": ("PSCH", "PSCD", "PSCA"),  # Pinnacle 收盤，只作參考
    "avg": ("AvgH", "AvgD", "AvgA"),    # 市場平均
}


def parse_date(text):
    return datetime.strptime(text, "%d/%m/%Y" if len(text) == 10 else "%d/%m/%y").date()


def read_odds(row, columns):
    values = [row.get(c) or "" for c in columns]
    return tuple(float(v) for v in values) if all(v.strip() for v in values) else None


def load_matches(cfg, last_season):
    """讀到 last_season 為止；之後的球季連檔案都不打開。"""
    matches = []
    for year in range(cfg["split"]["warmup"][0], last_season + 1):
        body = raw_path(cfg["league"], year).read_bytes()
        try:
            text = body.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = body.decode("latin-1")
        for row in csv.DictReader(io.StringIO(text)):
            if not row.get("HomeTeam"):
                continue  # 部分舊檔結尾有空白列
            odds = {name: read_odds(row, cols) for name, cols in ODDS.items()}
            matches.append(Match(year, parse_date(row["Date"]), row["HomeTeam"],
                                 row["AwayTeam"], RESULTS[row["FTR"]], odds))
    return sorted(matches, key=lambda m: (m.season, m.date))
