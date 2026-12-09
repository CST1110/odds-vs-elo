---
name: submit-check
description: 交作業前自檢。當使用者說「交作業」「要交作業了」「自檢」「檢查一下」「繳交前確認」「可以交了嗎」「重跑看看數字對不對」時使用。依序確認原始資料（英超與國家隊）沒被改、洩漏檢查通過、重跑後數字和網站模型檔都和繳交版相同、沒有金鑰或個資進版控，最後列出繳交清單請使用者確認；任何一步異常立即停止並回報。
---

# 交作業前自檢（submit-check）

依照下列步驟**依序**執行。**任何一步異常就立刻停下來回報，不要繼續下一步、不要自行修正。**

- 失敗時回報：「❌ 第 N 步失敗：<發生什麼> ／ 證據：<指令輸出或檔名> ／ 建議：<使用者可以怎麼處理>」
- 通過時回報：「✅ 第 N 步通過：<依據>」

**禁止事項**：不改 `data/raw/`、不手改 `outputs/`、不改 `config.yaml` 或 `outputs/frozen_params.json`、不 commit／push、不執行任何會改動 git 狀態的指令。

## 第 0 步：前置確認

- 目前在專案根目錄：有 `run_all.py`、`config.yaml`、`data/MANIFEST.csv`。
- 是 git 儲存庫：`git rev-parse --is-inside-work-tree`。
- 有可用的 Python 環境：`.venv\Scripts\python`（macOS／Linux 為 `.venv/bin/python`）存在，且 `-c "import scipy, yaml, matplotlib, pytest"` 成功。
- 任一項不成立 → 停止回報。沒有 `.venv` 時，把 `README.md` 的建立步驟告訴使用者，**不要自己裝**。

以下用 `PY` 代表上面那個 Python。

## 第 1 步：原始資料和 MANIFEST 一致

- `git status --porcelain -- data/raw data/MANIFEST.csv`：有任何 M／D／R → 停止，列出檔名。
- 逐檔計算 `data/raw/` 的 SHA-256，和 `data/MANIFEST.csv` 的 `sha256` 欄比對：

  ```bash
  PY -c "import csv,hashlib,pathlib;bad=[r['file'] for r in csv.DictReader(open('data/MANIFEST.csv',encoding='utf-8')) if hashlib.sha256(pathlib.Path('data/raw',r['file']).read_bytes()).hexdigest()!=r['sha256']];print('不一致：',bad) if bad else print('32 檔全部一致')"
  ```

- 有不一致、或檔案數不是 MANIFEST 的列數 → 停止，列出檔名。
- 國家隊資料：`data/fifa/results.csv` 的 SHA-256 要和 `docs/fifa.json` 的 `source` 欄位裡記的相同；`git status --porcelain -- data/fifa` 要是空的。不同 → 停止回報。

## 第 2 步：資料洩漏檢查

- 執行 `PY -m pytest -q tests`。
- 結束碼不是 0，或輸出有 `failed`／`error` → 停止，貼出最後約 20 行。

## 第 3 步：重跑全部流程，數字要和繳交版相同

- 執行 `PY run_all.py`（約兩分鐘）。結束碼不是 0、或輸出有 `Traceback`／`停止：` → 停止，貼出最後約 20 行。
- **看到「這次挑出的參數和 outputs/frozen_params.json 不同」→ 立刻停止**，這代表程式或設定被改過；不要刪掉 `frozen_params.json` 重跑。
- 跑完執行 `git status --porcelain -- outputs`：
  - 所有 `.csv`、`.md`、`.json` 都不能有變動。有變動 → 停止，用 `git diff -- <檔名>` 列出哪些數字不同。
  - `.png` 有變動可以接受（字型差異），列為 ⚠️ 讓使用者知道即可。
- 從 `outputs/summary.md` 摘出結論句和 Elo 減市場的差距，一起回報。
- 再執行 `PY make_site.py` 和 `PY make_fifa.py`，然後 `git status --porcelain -- docs`：`model.json`、`fifa.json` 有變動 → 停止，列出 `git diff --stat`（網站的數字和程式不一致）。

## 第 4 步：沒有金鑰或個資進版控

檢查範圍：`git ls-files` 加上 `git diff --cached --name-only`，以及未追蹤的檔案（`git status --porcelain`）。

- **檔名**：`.env`、`.env.*`（`.env.example` 除外）、`*.pem`、`*.key`、`id_rsa*`、`credentials*.json`、`secrets*`、`.claude/settings.local.json`。
- **內容**：`git grep -nIE "(api[_-]?key|secret|token|password|passwd)\s*[:=]|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN .*PRIVATE KEY-----"`。
- **個資**：`git grep -nIE "\b[A-Z][12][0-9]{8}\b|\b09[0-9]{8}\b|[A-Za-z0-9._%+-]+@(gmail|yahoo|hotmail|outlook)\.[a-z.]+" -- . ":!data/raw"`（`\b` 避免雜湊值和小數誤判；原始賽果不含個資，不必掃）。學號與姓名出現在簡報講稿是正常的，列出來讓使用者確認即可。
- 命中任何一項 → **立刻停止**，列出檔名與行號，**不要在回報中印出金鑰本身的值**；建議使用者用 `git restore --staged <檔案>` 移出暫存區。

## 第 5 步：繳交清單

- 用表格列出：檔名｜狀態（新增／修改／未追蹤）｜是否在版控中。範圍是 `git status --porcelain` 的所有項目。
- 對照必備清單，標出**缺少**的項目：`PRD.md`、`README.md`、`CLAUDE.md`、`run_all.py`、`config.yaml`、`requirements.txt`、`src/`、`tests/`、`data/MANIFEST.csv`、`data/raw/`（32 檔）、`outputs/summary.md`、`outputs/comparison.csv`、`verification/code_review.md`、`.claude/skills/`、`docs/`（分析網站，含 `fifa.json`）、`make_site.py`、`make_fifa.py`、`data/fifa/results.csv`。
- 最後問：「以上清單正確嗎？確認後再由你自己 commit／繳交。」
- **不要自動 commit、push 或上傳。**

## 結束

全部通過時輸出總結：

| 步驟 | 結果 |
| --- | --- |
| 1 原始資料 | ✅／❌ |
| 2 洩漏檢查 | ✅／❌ |
| 3 重跑數字（含網站模型檔） | ✅／⚠️（只有圖片不同）／❌ |
| 4 金鑰與個資 | ✅／❌ |
| 5 繳交清單 | 缺少項目，沒有就寫「無」 |
