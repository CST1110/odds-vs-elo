# 賠率比模型準嗎？

比較英超的博彩賠率（去抽成後的隱含機率）與 Elo 模型，看誰預測賽果比較準。本專題為學術研究，不鼓勵、也不得以任何形式投注。

結果請看 [outputs/summary.md](outputs/summary.md)。

| 項目 | 連結 |
| --- | --- |
| PRD（專題規格） | [PRD.md](PRD.md) |
| CLAUDE.md（給 AI 的專題守則） | [CLAUDE.md](CLAUDE.md) |
| Skills | [交作業前自檢 submit-check](.claude/skills/submit-check/SKILL.md)、[結果問答 explain-results](.claude/skills/explain-results/SKILL.md) |
| 分析網站 | https://cst1110.github.io/odds-vs-elo/ |

## 分析網站

https://cst1110.github.io/odds-vs-elo/

- **單場分析**：選主客隊、輸入三個賠率，看去抽成的市場機率和 Elo 模型機率；填入賽果可算 Brier 與 log loss。
- **整季比較**：上傳 football-data.co.uk 的英超 CSV，比較市場和 Elo 的準確度；示範按鈕會重算出專題測試期的數字。
- **國家隊（FIFA）**：單場分析可切換成國家隊，可勾選中立場地。資料來自 martj42/international_results（CC0，存於 `data/fifa/`），沒有賠率，所以只提供 Elo 機率，不屬於專題的市場比較。
- 網站在 `docs/`，所有計算都在瀏覽器裡。英超的評分與參數在 `docs/model.json`（`python make_site.py` 產生），國家隊的在 `docs/fifa.json`（`python make_fifa.py` 產生）。

## 重跑步驟

需要 Python 3.12；安裝套件時需要網路。在這個資料夾開啟終端機，依序執行。

Windows：

```bash
py -3.12 -m venv .venv
```

```bash
.venv\Scripts\python -m pip install -r requirements.txt
```

```bash
.venv\Scripts\python run_all.py
```

macOS／Linux 把 `py -3.12` 換成 `python3.12`，`.venv\Scripts\python` 換成 `.venv/bin/python`。

跑完約需兩分鐘，結果寫入 `outputs/`。**核對方式**：`outputs/comparison.csv` 的數字應和繳交版完全相同。圖片會因電腦字型不同而略有差異，不影響數字。

## 資料

- 來源：[football-data.co.uk](https://www.football-data.co.uk/englandm.php) 英超 1993/94–2024/25 的 CSV。每個檔案的網址、下載日與 SHA-256 記在 `data/MANIFEST.csv`。
- 原始 CSV 已放在 `data/raw/`，重跑時不需要再下載。缺少檔案時程式會自動下載；下載到的內容和 MANIFEST 不符（例如網站改了舊檔）就會停止。
- macOS 若下載時出現憑證錯誤，請先執行 Python 安裝資料夾裡的 `Install Certificates.command`。

## 手算查證

1. 用計算機填好 `verification/manual_odds.csv` 與 `verification/manual_elo.csv` 的空格。
2. 執行 `.venv\Scripts\python verification\check_manual.py`，它只會回答一致或不一致。

## 檔案

| 位置 | 內容 |
| --- | --- |
| `config.yaml` | 球季切分、參數範圍、隨機種子 |
| `src/` | 下載、讀檔、賠率換算、Elo、平局模型、評估、摘要 |
| `tests/` | 資料洩漏的自動檢查，每次執行都會先跑 |
| `verification/` | 手算表、手算教學、對答案工具、程式審查紀錄 |
| `outputs/` | 比較表、校準圖、一頁摘要；`covid/` 是緩衝期的補充分析 |
