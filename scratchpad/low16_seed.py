# -*- coding: utf-8 -*-
"""16칸 비공유 4기간 실험의 새 수요 인스턴스(seed) 하나를 off -> joint 로 푼다 — 2026-10-16.

조건은 low16_run.py 와 같다 (16칸 4x4, 4기간, 비공유 공정 순서, 이동비 1칸당 1, 재구성 50/25, 운반 단가 4).
수요 규칙 (결과를 보기 전에 고정):
  random.Random(seed) 로 부품 A, B, C, D, E 순서대로 기간마다 x U(0.8, 1.2) 변동을 주고,
  쓰는 부품들의 합이 185 가 되게 다시 맞춘 뒤 반올림 -> 3부품과 4부품의 A·B·C 변동이 같다. 0인 기간은 0 그대로.
  (seed 1 = 변동 없는 기존 인스턴스 L16_p{n}_T4)
사용법: python scratchpad/low16_seed.py PARTS SEED [OFF_CAP=3600] [JOINT_CAP=7200] [THREADS=8]
결과: Result/adaptive_campaign/L16_p{n}_T4_s{seed}/result.json  (동시 실행이라 셀마다 따로 저장)
"""
from __future__ import annotations

import ctypes
import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
N, SEED = int(sys.argv[1]), int(sys.argv[2])
OFF_CAP = float(sys.argv[3]) if len(sys.argv) > 3 else 3600
JOINT_CAP = float(sys.argv[4]) if len(sys.argv) > 4 else 7200
THREADS = int(sys.argv[5]) if len(sys.argv) > 5 else 8

sys.argv = ["campaign_run.py", "unused.json", "600"]
from scratchpad import campaign_run  # noqa: E402
sys.argv = ["low16_run.py"]
from scratchpad.low16_run import DEMAND, SEQ, PARTS, GRID16, MOVE, campaign_gen, log, solve  # noqa: E402

PARTS = dict(PARTS)
_orig_shim = campaign_run.make_shim


def _shim(*a, **k):                      # 동시에 2개 돌리므로 스레드를 나눠 쓴다
    s = _orig_shim(*a, **k)
    s.GUROBI_PARAMS["Threads"] = THREADS
    return s


campaign_run.make_shim = _shim


def seed_demands(n, seed):
    rng = random.Random(seed)
    raw = {p: [x * rng.uniform(0.8, 1.2) for x in DEMAND[p]] for p in ("A", "B", "C", "D", "E")}
    ps = PARTS[n]
    k = 185.0 / sum(sum(raw[p]) for p in ps)
    return {p: [int(round(x * k)) for x in raw[p]] for p in ps}


def main():
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    except Exception:
        pass
    sid = "L16_p%d_T4_s%d" % (N, SEED)
    dem = seed_demands(N, SEED)
    spec = {"id": sid, "base": "multi_part", "engine": "z", "grid": GRID16,
            "params": {"add_module_cost": 50, "remove_module_cost": 25, "period_count": 4, "material_handling_cost": 4.0},
            "move_cost_flat": MOVE,
            "demands": [{"part": p, "periods": dem[p], "seq": SEQ[p]} for p in PARTS[N]],
            "factors": {"slots": 16, "route": "low", "parts": N, "T": 4, "seed": SEED, "move_cost": MOVE}}
    d = campaign_gen.generate(spec)
    res = d.parent / "result.json"
    row = {"id": sid, "factors": spec["factors"], "demands": spec["demands"], "caps": [OFF_CAP, JOINT_CAP], "threads": THREADS}
    log("%s 시작: 수요 %s, off 상한 %.0f초, joint 상한 %.0f초, 스레드 %d" % (sid, dem, OFF_CAP, JOINT_CAP, THREADS))
    off, off_dir, w = solve(d, "off", OFF_CAP)
    row["off"] = off
    res.write_text(json.dumps(row, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    log("%s off: %s obj=%s bound=%s (%.0f초)" % (sid, off["status"], off["obj"], off["bound"], w))
    if off["status"] == "INFEASIBLE":
        return
    joint, _, w = solve(d, "joint", JOINT_CAP, off_dir)
    row["joint"] = joint
    if off["obj"] is not None and joint["obj"] is not None:
        lo = max(0.0, (off["bound"] or 0) - joint["obj"])
        hi = off["obj"] - (joint["bound"] or 0)
        row["gain_point"] = round(off["obj"] - joint["obj"], 1)
        row["gain_interval"] = [round(lo, 1), round(hi, 1)]
        row["gain_pct_interval"] = [round(100 * lo / off["obj"], 3), round(100 * hi / off["obj"], 3)]
        row["gain_pct_point"] = round(100 * row["gain_point"] / off["obj"], 3)
    res.write_text(json.dumps(row, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    log("%s joint: %s obj=%s bound=%s (%.0f초) 이득 %s 구간 %s" % (sid, joint["status"], joint["obj"], joint["bound"], w,
                                                            row.get("gain_point"), row.get("gain_interval")))


if __name__ == "__main__":
    main()
