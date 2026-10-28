# -*- coding: utf-8 -*-
"""low16 셀을 저장된 최선해로 warm start 해서 최적까지 푼다 — 2026-10-15.

  - 데이터: Result/adaptive_campaign/<CELL>/data (low16_run.py 가 만든 것 그대로)
  - 시작해: <CELL>/<mode>_solution 의 구매(x)·상태(s)만 (흐름 반올림 문제 회피)
  - MIPFocus 2 (최적성 증명 위주), MIPGap 0, 시간제한 TIME (기본 무제한)
  - 결과: low16_results.json 의 row["<mode>_prove"], 이득 구간은 모든 실행 중 최선 해·최고 하한으로 다시 계산
사용법: python scratchpad/low16_prove.py CELL [MODES=off,joint] [TIME=1e9]
"""
from __future__ import annotations

import ctypes
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
CELL = sys.argv[1]
MODES = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else ["off", "joint"]
TIME = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9
THREADS = int(sys.argv[4]) if len(sys.argv) > 4 else None     # 동시에 2개 돌릴 때 8

sys.argv = ["campaign_run.py", "unused.json", "600"]   # campaign_run 은 import 시 argv 를 읽는다
from scratchpad import campaign_run  # noqa: E402
from scratchpad import milp_adaptive_flat as engine_z  # noqa: E402
sys.argv = ["low16_run.py"]                            # low16_run 도 import 시 argv(HOURS) 를 읽는다
from scratchpad.low16_run import MOVE, OUT, RESULTS, log  # noqa: E402  (warm start 패치도 함께 적용됨)
from Src.data import load_instance  # noqa: E402
from Src.output import save_solution  # noqa: E402

if CELL.startswith("P1X_"):                             # 1부품 탐색 셀은 p1_explore.py 결과 파일에 있다
    RESULTS = OUT / "p1_explore.json"


def save(sid, row):
    allr = json.loads(RESULTS.read_text(encoding="utf-8"))
    allr[sid] = row
    RESULTS.write_text(json.dumps(allr, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def best(row, mode, key, fn):
    vals = [row[k][key] for k in (mode, mode + "_prove") if isinstance(row.get(k), dict) and row[k].get(key) is not None]
    return fn(vals) if vals else None


def main():
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    except Exception:
        pass
    cell = OUT / CELL
    data_dir = cell / "data"
    for mode in MODES:
        warm = cell / ("%s_solution" % mode)
        tag = "%s_prove" % mode
        sh = campaign_run.make_shim(data_dir, mode, cell / ("gurobi_%s.log" % tag))
        sh.MOVE_COST_FLAT = MOVE
        sh.ALLOW_RECONFIGURATION = True
        sh.TIME_LIMIT = TIME
        sh.MIP_GAP = 0.0
        sh.MIP_FOCUS = 2
        sh.COMPUTE_LP_RELAXATION_BOUND = False
        sh.USE_WARM_START = warm.exists()
        sh.WARM_START_DIR = warm if warm.exists() else None
        (cell / ("%s_inc" % tag)).mkdir(parents=True, exist_ok=True)
        sh.GUROBI_PARAMS["SolFiles"] = str(cell / ("%s_inc" % tag) / "inc")
        if THREADS:
            sh.GUROBI_PARAMS["Threads"] = THREADS
        log("%s %s 시작: warm=%s, 시간제한 %.0f초, MIPFocus 2" % (CELL, tag, warm.name if warm.exists() else None, TIME))
        t0 = time.time()
        sol = engine_z.solve_milp(load_instance(sh), sh)
        wall = time.time() - t0
        s, cb = sol.summary, sol.cost_breakdown or {}
        rel = getattr(sol, "relocations", []) or []
        rec = {"status": s.get("status_name"), "obj": s.get("objective"), "bound": s.get("best_bound"),
               "gap": s.get("mip_gap"), "runtime": round(float(s.get("runtime_seconds", 0)), 1), "wall": round(wall, 1),
               "nodes": s.get("node_count"), "purchase": cb.get("purchase_cost"), "reconfig": cb.get("reconfiguration_cost"),
               "mhc": cb.get("material_handling_cost"), "move": cb.get("relocation_cost"),
               "machines": len(sol.purchased_machines or []), "relocations": len(rel),
               "move_distance": round(sum(float(r.get("distance", 0)) for r in rel), 1)}
        if sol.purchased_machines:
            sd = cell / ("%s_solution" % tag)
            sd.mkdir(exist_ok=True)
            save_solution(sol, sd)
        allr = json.loads(RESULTS.read_text(encoding="utf-8"))
        row = allr[CELL]
        row[tag] = rec
        off_ub, off_lb = best(row, "off", "obj", min), best(row, "off", "bound", max)
        j_ub, j_lb = best(row, "joint", "obj", min), best(row, "joint", "bound", max)
        if None not in (off_ub, off_lb, j_ub, j_lb):
            lo, hi = max(0.0, off_lb - j_ub), off_ub - j_lb
            row["gain_interval_best"] = [round(lo, 1), round(hi, 1)]
            row["gain_pct_interval_best"] = [round(100 * lo / off_ub, 3), round(100 * hi / off_ub, 3)]
            row["gain_point_best"] = round(off_ub - j_ub, 1)
        save(CELL, row)
        log("%s %s: %s obj=%s bound=%s gap=%s (%.0f초) 이득 구간 %s" % (CELL, tag, rec["status"], rec["obj"], rec["bound"],
                                                               rec["gap"], wall, row.get("gain_interval_best")))


if __name__ == "__main__":
    main()
