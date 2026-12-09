"""產生分析網站用的模型檔：python make_site.py

用凍結參數把 Elo 從 1993/94 跑到 2024/25，記下每季結束時各隊的評分，
連同平局模型係數寫進 docs/model.json。網站（docs/index.html）只讀這個檔，
不會重新挑參數。測試期已評估完畢，這裡只是把最後的評分匯出，不影響任何結果。
"""
import json
from collections import defaultdict
from pathlib import Path

import yaml

from src.elo import run_elo
from src.load import load_matches

ROOT = Path(__file__).resolve().parent


def table_bottom(matches, n=3):
    """依積分排出最後 n 名（資料只留賽果，同分依隊名）；只用來估計升級球隊的起始評分。"""
    pts = defaultdict(int)
    for m in matches:
        pts[m.home] += (3, 1, 0)[m.result]
        pts[m.away] += (0, 1, 3)[m.result]
    return sorted(pts, key=lambda t: (pts[t], t))[:n]


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    frozen = json.loads((ROOT / "outputs" / "frozen_params.json").read_text(encoding="utf-8"))
    last = cfg["split"]["test"][1]
    matches = load_matches(cfg, last)
    rated = run_elo(matches, frozen["k"], frozen["hfa"], frozen["alpha"])

    snapshots, last_day = {}, {}
    for m, r in zip(matches, rated):
        season = snapshots.setdefault(str(m.season), {})
        season[m.home], season[m.away] = round(r.home_after, 3), round(r.away_after, 3)
        last_day[str(m.season)] = m.date.isoformat()

    final = [m for m in matches if m.season == last]
    out = {
        "source": "football-data.co.uk 英超（E0）1993/94–2024/25；凍結參數見 outputs/frozen_params.json",
        "k": frozen["k"], "hfa": frozen["hfa"], "alpha": frozen["alpha"],
        "draw_model": frozen["draw_model"], "start": 1500.0,
        "snapshots": {s: dict(sorted(t.items())) for s, t in snapshots.items()},
        "last_day": last_day,
        "bottom_last_season": table_bottom(final),
    }
    path = ROOT / "docs" / "model.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"已寫入 {path.relative_to(ROOT)}：{len(snapshots)} 季的評分")


if __name__ == "__main__":
    main()
