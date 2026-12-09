"""手算對答案：先填好 manual_odds.csv 與 manual_elo.csv 的空格，再執行
    python verification/check_manual.py
只會說一致或不一致，不會顯示答案。
"""
import csv
import io
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import yaml

from src.elo import run_elo
from src.load import RESULTS, Match, load_matches
from src.market import implied


def read(name):
    body = (HERE / name).read_bytes()
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = body.decode("cp950")  # Excel 另存的 CSV
    return list(csv.DictReader(io.StringIO(text)))


def compare(label, row, columns, answers, tolerance):
    cells = [(row[c] or "").strip() for c in columns]
    if not all(cells):
        print(f"  {label}：還沒填完")
        return
    values = [float(c.rstrip("%")) / (100 if c.endswith("%") else 1) for c in cells]
    wrong = [c for c, v, a in zip(columns, values, answers) if abs(v - a) > tolerance]
    print(f"  {label}：" + ("一致" if not wrong else "不一致 -> " + "、".join(wrong)))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cfg = yaml.safe_load((HERE.parent / "config.yaml").read_text(encoding="utf-8"))

    print("查證 1：隱含機率與去抽成（填到小數點後 4 位）")
    odds = {(m.home, m.away): m.odds["pre"] for m in load_matches(cfg, 2023) if m.season == 2023}
    for row in read("manual_odds.csv"):
        label, real = f"{row['主隊']} vs {row['客隊']}", odds.get((row["主隊"], row["客隊"]))
        if real is None:
            print(f"  {label}：2023/24 季找不到這場比賽，請核對隊名")
            continue
        if tuple(float(row[c]) for c in ("PSH", "PSD", "PSA")) != real:
            print(f"  {label}：表上的賠率和原始 CSV 不同，請先核對")
            continue
        p, over = implied([real])
        compare(label, row, ["抽成率", "p主勝", "p平", "p客勝"], [over[0], *p[0]], 0.00006)

    print("查證 2：Elo 更新（初始 1500、K = 20、主場優勢 = 60，填到小數點後 2 位）")
    toy = read("manual_elo.csv")
    matches = [Match(2000, date(2000, 8, 1) + timedelta(days=7 * i), r["主隊"], r["客隊"],
                     RESULTS[r["賽果"]], {}) for i, r in enumerate(toy)]
    for row, r in zip(toy, run_elo(matches, 20, 60, 0)):
        compare(f"第 {row['場次']} 場", row, ["賽前評分差d", "主隊賽後評分", "客隊賽後評分"],
                [r.d, r.home_after, r.away_after], 0.02)


if __name__ == "__main__":
    main()
