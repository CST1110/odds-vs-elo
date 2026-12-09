# 賠率比模型準嗎？（odds-vs-elo）

個人學期專題：比較英超博彩賠率（去抽成後的隱含機率）與 Elo 模型，誰預測賽果比較準。規格在 `PRD.md`，結果在 `outputs/summary.md`。

網站另有**國家隊（FIFA）延伸**（`make_fifa.py`、`data/fifa/`、`docs/fifa.json`）：沒有賠率，只提供 Elo 機率，不屬於正式研究（見 PRD 最後一節）。

## 一律遵守

- **學術研究，不投注。** 不提供下注建議、不寫下注策略、不算報酬率。被問到就說明本研究只比較機率準不準。
- **測試期只跑一次。** 參數已凍結在 `outputs/frozen_params.json`（K = 8、主場優勢 = 100、季間回歸 = 0.0）。不要為了讓測試期結果更好而改參數、改程式或改切分；`run_all.py` 挑出不同參數時會自己停止，不要繞過。
- **不改原始資料。** `data/raw/` 的 CSV 要和 `data/MANIFEST.csv` 的 SHA-256 一致；不要編輯、覆寫或刪除。
- **不手改結果。** `outputs/` 只由 `run_all.py` 產生。
- **設定集中在 `config.yaml`。** 球季、參數範圍、隨機種子都不寫死在程式裡。國家隊延伸例外：它的切分與參數範圍寫在 `make_fifa.py` 開頭。
- **英超和國家隊分開講。** 國家隊的數字不能拿來回答「賠率比模型準嗎」；國家隊參數同樣已凍結（K = 60、主場優勢 = 100），不要為了測試期改。
- **不改國家隊原始資料。** `data/fifa/results.csv` 要和 `docs/fifa.json` 的 `source` 裡記的 SHA-256 一致。
- 文件與回覆用繁體中文。
- commit、push 由使用者決定；沒有被要求就不做。

## 指令

Windows（macOS／Linux 見 `README.md`）：

```bash
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run_all.py            # 全部流程，約兩分鐘
.venv\Scripts\python run_all.py --skip-test  # 開發用：只跑到緩衝期，不碰測試期
.venv\Scripts\python -m pytest -q tests     # 資料洩漏檢查
.venv\Scripts\python verification\check_manual.py  # 手算對答案
.venv\Scripts\python make_site.py   # 網站：英超模型檔 docs/model.json
.venv\Scripts\python make_fifa.py   # 網站：國家隊模型檔 docs/fifa.json（數秒）
```

重跑後 `outputs/comparison.csv` 應和 git 裡的版本完全相同；PNG 圖會因字型略有差異，不影響數字。

## 球季切分（`config.yaml`）

| 階段 | 球季 | 用途 |
| --- | --- | --- |
| warmup | 1993/94–2004/05 | 只讓 Elo 評分收斂 |
| train | 2005/06–2015/16 | 擬合平局模型 |
| val | 2016/17–2018/19 | 挑 K、主場優勢、季間回歸 |
| buffer | 2019/20–2021/22 | 含 COVID 空場；只更新評分，結果放 `outputs/covid/` 當補充分析 |
| test | 2022/23–2024/25 | 參數凍結後才評估，共 1140 場 |

## 檔案

| 位置 | 內容 |
| --- | --- |
| `run_all.py` | 唯一進入點：檢查資料 → 洩漏檢查 → 挑參數並凍結 → 緩衝期 → 測試期 |
| `src/` | `download` 下載與雜湊、`load` 讀檔、`market` 去抽成、`elo`、`draw_model` 平局模型、`tune` 調參、`evaluate` 評分與校準、`summary` 寫摘要 |
| `tests/test_leakage.py` | 確認預測只用到開賽前的資訊 |
| `verification/` | 手算表與教學、`check_manual.py`、獨立程式審查 `code_review.md` |
| `outputs/` | 比較表、差距與信賴區間、抽成、校準圖、調參結果、凍結參數、一頁摘要 |
| `docs/` | 分析網站（GitHub Pages：https://cst1110.github.io/odds-vs-elo/），純 HTML／JS，計算邏輯要和 `src/` 一致 |
| `make_fifa.py` | 網站的國家隊延伸：調參並產生 `docs/fifa.json`；不屬於英超專題的正式分析 |
| `data/fifa/` | 國家隊賽果（martj42/international_results，CC0） |
| `make_site.py` | 產生 `docs/model.json`（各季末 Elo 評分＋凍結參數）；改了 `src/` 的模型就要重跑 |

## Skills

- `submit-check`：交作業前自檢（`.claude/skills/submit-check/`）
- `explain-results`：依結果檔回答問題、準備口試問答（`.claude/skills/explain-results/`）
