"""挑參數並凍結。這裡只看得到驗證期結束以前的比賽。"""
from itertools import product

import numpy as np

from .draw_model import fit, predict
from .elo import run_elo


def between(matches, first, last):
    return np.array([first <= m.season <= last for m in matches])


def freeze(matches, cfg):
    """回傳（凍結的參數, 每組參數的驗證成績）。"""
    split, grid = cfg["split"], cfg["grid"]
    seen = [m for m in matches if m.season <= split["val"][1]]
    result = np.array([m.result for m in seen])
    train, val = between(seen, *split["train"]), between(seen, *split["val"])

    table = []
    for k, hfa, alpha in product(grid["k"], grid["hfa"], grid["alpha"]):
        d = np.array([r.d for r in run_elo(seen, k, hfa, alpha)])
        p = predict(fit(d[train], result[train]), d[val])
        score = -np.log(p[np.arange(val.sum()), result[val]]).mean()
        table.append({"k": k, "hfa": hfa, "alpha": alpha, "val_log_loss": round(float(score), 6)})
    best = min(table, key=lambda row: row["val_log_loss"])

    # 參數定案後，用訓練期＋驗證期重新擬合一次
    d = np.array([r.d for r in run_elo(seen, best["k"], best["hfa"], best["alpha"])])
    both = train | val
    frozen = {
        "k": best["k"], "hfa": best["hfa"], "alpha": best["alpha"],
        "draw_model": fit(d[both], result[both]),
        "base_rates": [float((result[both] == i).mean()) for i in range(3)],
    }
    return frozen, table
