"""下載原始 CSV，並用 SHA-256 確認每次用的都是同一份資料。"""
import csv
import hashlib
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "MANIFEST.csv"
FIELDS = ["season", "file", "url", "downloaded", "rows", "sha256"]


def season_code(year):
    """2023 -> '2324'；1999 -> '9900'"""
    return f"{year % 100:02d}{(year + 1) % 100:02d}"


def raw_path(league, year):
    return RAW / f"{league}_{season_code(year)}.csv"


def read_manifest():
    if not MANIFEST.exists():
        return {}
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        return {row["file"]: row for row in csv.DictReader(f)}


def ensure_data(cfg):
    """缺檔才下載；雜湊值和 MANIFEST 不符就停止，不默默改用新資料。"""
    RAW.mkdir(parents=True, exist_ok=True)
    known = read_manifest()
    rows = []
    for year in range(cfg["split"]["warmup"][0], cfg["split"]["test"][1] + 1):
        path = raw_path(cfg["league"], year)
        url = cfg["url"].format(code=season_code(year), league=cfg["league"])
        if path.exists():
            body = path.read_bytes()
        else:
            print(f"下載 {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read()
            time.sleep(0.5)  # 不要對網站造成負擔
        digest = hashlib.sha256(body).hexdigest()
        old = known.get(path.name)
        if known and not old:
            raise SystemExit(f"停止：data/MANIFEST.csv 沒有 {path.name} 的紀錄，無法確認內容。")
        if old and old["sha256"] != digest:
            raise SystemExit(
                f"停止：{path.name} 的內容和 data/MANIFEST.csv 記錄的不同。\n"
                f"可能是網站更新了舊檔，或檔案被改過。請改用繳交時附上的 data/raw/ 原始檔。"
            )
        lines = body.splitlines()
        n = sum(1 for line in lines[1:] if line.strip(b", \r\n"))
        if b"HomeTeam" not in lines[0] or n not in (380, 462):
            raise SystemExit(f"停止：{path.name} 不是完整的一季資料（{n} 場），請稍後再試。")
        path.write_bytes(body)
        rows.append(old or {
            "season": f"{year}/{(year + 1) % 100:02d}", "file": path.name, "url": url,
            "downloaded": date.today().isoformat(), "rows": n, "sha256": digest,
        })
    if not known:
        with MANIFEST.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
