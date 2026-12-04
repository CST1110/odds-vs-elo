"""用 outputs/ 的數字產生一頁情報摘要。摘要裡沒有任何手打的數字。"""
from .download import read_manifest
from .evaluate import markdown_table, season_text


def verdict(gap):
    """只看未四捨五入的區間有沒有跨過 0。"""
    if gap["ci_low"] > 0:
        return "市場比 Elo 模型準"
    if gap["ci_high"] < 0:
        return "Elo 模型比市場準"
    return "未見明顯差距"


def gap_text(name, gap):
    return (f"- **{name}**：{verdict(gap)}。Elo 減市場 = {gap['elo_minus_market']:+.5f}，"
            f"95% 信賴區間 {gap['ci_low']:+.5f} 到 {gap['ci_high']:+.5f}。")


def headline(gaps):
    first, second = (verdict(g) for g in gaps)
    return f"**{first}。**" if first == second else "**兩個指標的結論不一致，不能說誰比較準。**"


def write_summary(path, res, frozen, cfg):
    period = season_text(cfg["split"]["test"])
    n = res["table"][0]["matches"]
    over = res["margins"][0]["mean_overround"]
    loss = 100 * (1 - 1 / (1 + over))
    downloaded = max(row["downloaded"] for row in read_manifest().values())
    table = markdown_table(res["table"], ["預測者", "場數", "Brier", "log loss", "命中率"]).strip()
    path.write_text(f"""# 情報摘要：賠率比模型準嗎？

英超 {period}，共 {n} 場（因缺賠率剔除 {res["dropped"]} 場）。

{headline(res["gaps"])}

{gap_text("log loss", res["gaps"][0])}
{gap_text("Brier", res["gaps"][1])}

{table}

Brier 與 log loss 越低越準。收盤賠率含較晚的消息，只作參考，不和模型比輸贏。

![校準圖](calibration_compare.png)

## 為什麼不能拿去投注

- **賠率含抽成。** 這 {n} 場的 Pinnacle 賽前賠率平均抽成 {over:.2%}。假設去抽成後的市場機率正確，每下注 100 元平均會虧約 {loss:.1f} 元。
- **準確不等於獲利。** 本研究只比較機率準不準，沒有檢驗任何下注方法，也沒有計算報酬率。
- **樣本有限。** 只有一個聯盟、{cfg["split"]["test"][1] - cfg["split"]["test"][0] + 1} 季，過去的結果不保證未來。
- **課程規定**：本題為學術研究，不得以任何形式投注。

## 限制

- Elo 只看過去賽果，不知道傷兵、輪替與轉會；輸給市場不代表歷史戰績沒有資訊。
- 測試期只有 {n} 場，太小的差距可能分不出來。
- 只研究英超，結論不能外推到其他聯盟。
- 去抽成用等比例法，沒有修正「熱門–冷門偏誤」。
- 賽前賠率在週五或週二下午蒐集，不是開賽前一刻；收盤賠率的蒐集時間，資料說明沒有寫。
- 資料網站不保證內容正確。

## 資料與參數

- 資料來源：[football-data.co.uk](https://www.football-data.co.uk/englandm.php)，{downloaded} 下載。
- 凍結參數：K = {frozen["k"]}、主場優勢 = {frozen["hfa"]}、季間回歸 = {frozen["alpha"]}，只用 {season_text(cfg["split"]["val"])} 挑選。
- 數字出處：`comparison.csv`（比較表）、`difference.csv`（差距與區間）、`overround.csv`（抽成）、`calibration.csv`（校準圖）、`frozen_params.json`（參數）。
""", encoding="utf-8", newline="\n")
