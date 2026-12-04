"""比較市場、Elo 與簡單基準：Brier、log loss、命中率、bootstrap 與校準圖。"""
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .draw_model import predict
from .elo import run_elo
from .market import implied

NAMES = {
    "pre": "市場（Pinnacle 賽前）", "close": "市場（Pinnacle 收盤，參考）", "avg": "市場平均（賽前）",
    "elo": "Elo 模型", "b1": "B1 均勻 1/3", "b2": "B2 歷史比例", "b3": "B3 主隊必勝",
}
COLORS = {"pre": "#2a78d6", "elo": "#eb6834"}
INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#e1e0d9", "#fcfcfb"
plt.rcParams.update({
    "font.sans-serif": ["Microsoft JhengHei", "PingFang TC", "Heiti TC", "Noto Sans CJK TC",
                        "Noto Sans TC", "Arial Unicode MS", "DejaVu Sans"],
    "axes.unicode_minus": False, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#c3c2b7",
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
})


def season_text(period):
    return f"{period[0]}/{(period[0] + 1) % 100:02d}–{period[1]}/{(period[1] + 1) % 100:02d}"


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def markdown_table(rows, headers):
    lines = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    for row in rows:
        lines.append("| " + " | ".join("—" if v == "" else str(v) for v in row.values()) + " |")
    return "\n".join(lines) + "\n"


def brier(p, result):
    """三個結果的平方誤差加總，範圍 0–2。"""
    return ((p - np.eye(3)[result]) ** 2).sum(axis=1)


def log_loss(p, result):
    return -np.log(p[np.arange(len(result)), result])


def bootstrap(diff, reps, seed):
    """以比賽為單位重抽，回傳平均差距的 95% 信賴區間。"""
    picks = np.random.default_rng(seed).integers(0, len(diff), (reps, len(diff)))
    return np.percentile(diff[picks].mean(axis=1), [2.5, 97.5])


def calibration(p, hit, bins):
    """依預測機率排序，切成場數相等的區間。"""
    out = []
    for idx in np.array_split(np.argsort(p, kind="stable"), bins):
        n, rate = len(idx), hit[idx].mean()
        z = 1.96  # Wilson 95% 區間
        mid = (rate + z * z / (2 * n)) / (1 + z * z / n)
        half = z * np.sqrt(rate * (1 - rate) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        out.append({"n": n, "predicted": p[idx].mean(), "observed": rate,
                    "low": mid - half, "high": mid + half})
    return out


def plot_calibration(path, tables, title):
    """tables: {預測者代號: {結果: 區間列表}}"""
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.8), sharey=True, layout="constrained")
    for i, (ax, outcome) in enumerate(zip(axes, ["主勝", "平", "客勝"])):
        ax.plot([0, 1], [0, 1], color="#898781", lw=1, zorder=1)
        for key, table in tables.items():
            rows = table[i]
            x, y = [r["predicted"] for r in rows], [r["observed"] for r in rows]
            ax.vlines(x, [r["low"] for r in rows], [r["high"] for r in rows],
                      color=COLORS[key], lw=1, alpha=0.45, zorder=2)
            ax.plot(x, y, "o", ms=8, mec=SURFACE, mew=1.5, color=COLORS[key],
                    label=NAMES[key], zorder=3)
        ax.set(title=outcome, xlim=(0, 1), ylim=(0, 1), xlabel="預測機率", aspect="equal")
        ax.grid(color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("實際發生率")
    if len(tables) > 1:
        axes[0].legend(frameon=False, loc="upper left", fontsize=9)
    sizes = [r["n"] for table in tables.values() for rows in table.values() for r in rows]
    n = str(min(sizes)) if min(sizes) == max(sizes) else f"{min(sizes)}–{max(sizes)}"
    fig.suptitle(f"{title}\n每點 {n} 場，直線為 95% 區間；越貼近斜線，校準越好", fontsize=12)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def evaluate(matches, period, frozen, cfg, out):
    """評估 period 內的比賽，結果寫進 out 資料夾。"""
    out.mkdir(parents=True, exist_ok=True)
    rated = run_elo(matches, frozen["k"], frozen["hfa"], frozen["alpha"])
    pool = [(m, r) for m, r in zip(matches, rated) if period[0] <= m.season <= period[1]]
    # 只依「賠率是否缺值」剔除，所有預測者都用同一組比賽
    used = [(m, r) for m, r in pool if all(m.odds.values())]
    if any(r.asof and r.asof >= m.date for m, r in pool):
        raise SystemExit("停止：有比賽用到了當天或之後才更新的評分。")
    result = np.array([m.result for m, _ in used])
    n = len(used)

    probs, margins = {}, []
    for key in ("pre", "close", "avg"):
        probs[key], over = implied([m.odds[key] for m, _ in used])
        margins.append({"market": NAMES[key], "mean_overround": round(float(over.mean()), 4),
                        "min": round(float(over.min()), 4), "max": round(float(over.max()), 4),
                        "not_positive": int((over <= 0).sum())})
    probs["elo"] = predict(frozen["draw_model"], [r.d for _, r in used])
    probs["b1"] = np.full((n, 3), 1 / 3)
    probs["b2"] = np.tile(frozen["base_rates"], (n, 1))

    table = []
    for key, p in probs.items():
        hit = "" if key == "b1" else round(float((p.argmax(axis=1) == result).mean()), 4)
        table.append({"predictor": NAMES[key], "matches": n,
                      "brier": round(float(brier(p, result).mean()), 4),
                      "log_loss": round(float(log_loss(p, result).mean()), 4), "hit_rate": hit})
    table.append({"predictor": NAMES["b3"], "matches": n, "brier": "", "log_loss": "",
                  "hit_rate": round(float((result == 0).mean()), 4)})

    gaps = []
    for name, metric in (("log_loss", log_loss), ("brier", brier)):
        diff = metric(probs["elo"], result) - metric(probs["pre"], result)
        low, high = bootstrap(diff, cfg["bootstrap"]["reps"], cfg["bootstrap"]["seed"])
        gaps.append({"metric": name, "elo_minus_market": float(diff.mean()),
                     "ci_low": float(low), "ci_high": float(high)})

    bins = cfg["calibration_bins"]
    cal = {key: {i: calibration(probs[key][:, i], result == i, bins) for i in range(3)}
           for key in ("pre", "elo")}
    write_csv(out / "calibration.csv", [
        {"predictor": NAMES[key], "outcome": "主勝 平 客勝".split()[i], "bin": b + 1,
         **{c: round(float(v), 4) for c, v in row.items()}}
        for key in cal for i in cal[key] for b, row in enumerate(cal[key][i])])
    when = f"英超 {season_text(period)}"
    plot_calibration(out / "calibration_market.png", {"pre": cal["pre"]}, f"市場（Pinnacle 賽前）校準圖，{when}")
    plot_calibration(out / "calibration_elo.png", {"elo": cal["elo"]}, f"Elo 模型校準圖，{when}")
    plot_calibration(out / "calibration_compare.png", cal, f"市場與 Elo 校準比較，{when}")

    write_csv(out / "comparison.csv", table)
    (out / "comparison.md").write_text(
        markdown_table(table, ["預測者", "場數", "Brier", "log loss", "命中率"]), encoding="utf-8", newline="\n")
    write_csv(out / "difference.csv", [
        {k: v if k == "metric" else round(v, 5) for k, v in g.items()} for g in gaps])
    write_csv(out / "overround.csv", margins)
    return {"table": table, "gaps": gaps, "margins": margins, "dropped": len(pool) - n}
