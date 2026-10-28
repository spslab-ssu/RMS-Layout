# -*- coding: utf-8 -*-
"""16칸 1부품 인스턴스 탐색 (2026-10-16): 어떤 단독 생산 설정에서 재배치 이득이 생기는가.

low16_run.py 와 같은 조건 (16칸 4x4, 4기간, 이동비 1칸당 1, 재구성 50/25, 운반 단가 4, 총수요 185)
후보 (결과를 보기 전에 정한 목록 — 전부 보고):
  - solo_A/C/D : 제품 하나만 단독 생산 (요인실험 low 공정 순서 + 그 제품의 수명주기, 총 185로 환산)
  - B_s2, B_s3 : 기존 1부품(B 단독)의 기간별 수요에 ±20% 균등 난수 변동(seed 2, 3), 총 185로 재조정
결과: Result/adaptive_campaign/p1_explore.json (low16_results.json 과 별도)
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.argv = ["campaign_run.py", "unused.json", "600"]
from scratchpad import campaign_run  # noqa: E402,F401
sys.argv = ["low16_run.py"]
from scratchpad.low16_run import DEMAND, SEQ, GRID16, MOVE, OUT, campaign_gen, solve  # noqa: E402

RES = OUT / "p1_explore.json"
TOTAL = 185.0


def scaled(v):
    k = TOTAL / sum(v)
    return [int(round(x * k)) for x in v]


def noisy(v, seed):
    rng = random.Random(seed)
    w = [x * rng.uniform(0.8, 1.2) for x in v]
    return scaled(w)


CANDS = [("solo_A", "A", scaled(DEMAND["A"])), ("solo_C", "C", scaled(DEMAND["C"])), ("solo_D", "D", scaled(DEMAND["D"])),
         ("B_s2", "B", noisy(DEMAND["B"], 2)), ("B_s3", "B", noisy(DEMAND["B"], 3))]


def main():
    allr = json.loads(RES.read_text(encoding="utf-8")) if RES.exists() else {}
    for name, part, dem in CANDS:
        sid = "P1X_%s" % name
        if sid in allr and "joint" in allr[sid]:
            continue
        spec = {"id": sid, "base": "multi_part", "engine": "z", "grid": GRID16,
                "params": {"add_module_cost": 50, "remove_module_cost": 25, "period_count": 4, "material_handling_cost": 4.0},
                "move_cost_flat": MOVE, "demands": [{"part": part, "periods": dem, "seq": SEQ[part]}]}
        d = campaign_gen.generate(spec)
        row = {"id": sid, "part": part, "demand": dem, "seq": SEQ[part]}
        t0 = time.time()
        off, off_dir, _ = solve(d, "off", 300)
        joint, _, _ = solve(d, "joint", 600, off_dir)
        row.update(off=off, joint=joint)
        if off["obj"] is not None and joint["obj"] is not None:
            row["gain"] = round(off["obj"] - joint["obj"], 1)
            row["gain_pct"] = round(100 * row["gain"] / off["obj"], 3)
            row["gain_interval"] = [round(max(0, (off["bound"] or 0) - joint["obj"]), 1), round(off["obj"] - (joint["bound"] or 0), 1)]
        allr[sid] = row
        RES.write_text(json.dumps(allr, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        print("%s %s %s | off %s %s | joint %s %s | gain %s (%s%%) %s | %.0fs" % (
            sid, part, dem, off["status"], off["obj"], joint["status"], joint["obj"], row.get("gain"), row.get("gain_pct"),
            row.get("gain_interval"), time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
