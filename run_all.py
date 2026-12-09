"""一個指令跑完全部流程：python run_all.py

加上 --skip-test 時只跑到緩衝期，不讀取測試期的比賽（開發時用）。
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

from src.download import ensure_data
from src.evaluate import evaluate, write_csv
from src.load import load_matches
from src.summary import write_summary
from src.tune import freeze

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"


def save_frozen(frozen):
    """第一次執行時凍結參數；之後一律沿用檔案裡的參數（含平局模型），挑出不同的參數就停止。"""
    path = OUT / "frozen_params.json"
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if any(old[name] != frozen[name] for name in ("k", "hfa", "alpha")):
            raise SystemExit("停止：這次挑出的參數和 outputs/frozen_params.json 不同，測試期不執行。")
        return old
    path.write_text(json.dumps(frozen, indent=2), encoding="utf-8", newline="\n")
    return frozen


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-test", action="store_true", help="只跑到緩衝期")
    args = parser.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    split = cfg["split"]

    print("1/5 檢查資料", flush=True)
    ensure_data(cfg)

    print("2/5 執行洩漏檢查", flush=True)
    if subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=ROOT).returncode:
        raise SystemExit("停止：洩漏檢查沒有通過。")

    print("3/5 挑參數並凍結（約半分鐘）", flush=True)
    frozen, tuning = freeze(load_matches(cfg, split["val"][1]), cfg)
    OUT.mkdir(exist_ok=True)
    write_csv(OUT / "tuning.csv", tuning)
    frozen = save_frozen(frozen)

    print("4/5 補充分析：緩衝期（含 COVID 空場）", flush=True)
    evaluate(load_matches(cfg, split["buffer"][1]), split["buffer"], frozen, cfg, OUT / "covid")
    if args.skip_test:
        return

    print("5/5 測試期：市場與模型比較", flush=True)
    res = evaluate(load_matches(cfg, split["test"][1]), split["test"], frozen, cfg, OUT)
    write_summary(OUT / "summary.md", res, frozen, cfg)
    for row in res["table"]:
        print(row)
    print("完成，請看 outputs/summary.md")


if __name__ == "__main__":
    main()
