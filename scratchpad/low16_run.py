# -*- coding: utf-8 -*-
"""16칸 비공유(low) 기간 x 부품 수 실험 (off vs z joint) — 2026-10-14.

요인: 기간 T {2,4,6} x 부품 수 {1,3,4}  (5부품은 16칸에서 2/4/6기간 모두 INFEASIBLE 확인)
고정: 16칸(4x4, 도크 가운데 행 높이), 비공유 공정 순서(요인실험 low), 총수요 185(Saffar 0.5배),
      재구성비 50/25, 이동비 1칸당 1, 운반 단가 4 x (4/T)
수요: 4기간 값을 기간 중앙에서 직선 보간한 생산 속도 (period_split_build.py 와 같은 방식)
시간: 전체 7시간. 1부품 셀은 짧게, 나머지 6셀은 남은 시간을 균등 배분 (off 최대 20분, 남는 시간은 joint).
      셀마다 한 번에 길게 푼다 (다시 풀면 하한이 처음부터라 손해).
warm start: off 해의 구매(x)·상태(s)만 (흐름 반올림 문제 회피, exp3_z_run.py 와 같은 패치)

사용법: python scratchpad/low16_run.py [HOURS=7] [ONLY=L16_p3_T4,...]
결과: Result/adaptive_campaign/L16_*/ , low16_results.json, low16_status.txt
"""
from __future__ import annotations

import ctypes
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 7.0
ONLY = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] else None

sys.argv = ["campaign_run.py", "unused.json", "600"]   # campaign_run 은 import 시 argv 를 읽는다
from scratchpad import campaign_gen, campaign_run  # noqa: E402
from scratchpad import milp_adaptive_flat as engine_z  # noqa: E402
from Src.data import load_instance  # noqa: E402
from Src.output import save_solution  # noqa: E402
import Src.warm_start as _ws  # noqa: E402

_ws._apply_material_flows = lambda path, f: 0
_orig_states = _ws._apply_machine_states


class _NoKeys(dict):
    def __contains__(self, key):
        return False


_ws._apply_machine_states = lambda path, s, v: _orig_states(path, s, _NoKeys())

OUT = campaign_gen.OUT_ROOT
RESULTS = OUT / "low16_results.json"
STATUS = OUT / "low16_status.txt"

DEMAND = {"A": [20, 30, 15, 0], "B": [50, 60, 45, 30], "C": [0, 20, 40, 60], "D": [0, 30, 40, 10], "E": [40, 30, 15, 5]}
SEQ = {"A": "18>9>19", "B": "10>1>17", "C": "13>16>8>12", "D": "3>11>6", "E": "4>20>14>5"}
PARTS = {1: ["B"], 3: ["A", "B", "C"], 4: ["A", "B", "C", "D"]}
GRID16 = {"cols": 4, "rows": 4, "start": [-2, 1.5], "end": [5, 1.5]}
TOTAL = 185.0
MOVE = 1.0
SMALL = [(1, 4), (1, 2), (1, 6)]                                    # 1부품: off 3분, joint 7분 상한
BIG = [(3, 4), (4, 4), (3, 2), (4, 2), (3, 6), (4, 6)]
OFF_CAP = 1200.0


def resample(v4, T):
    c = [0.5, 1.5, 2.5, 3.5]
    out = []
    for k in range(T):
        x = (k + 0.5) * 4.0 / T
        if x <= c[0]:
            y = v4[0]
        elif x >= c[-1]:
            y = v4[-1]
        else:
            i = int(x - 0.5)
            w = x - c[i]
            y = v4[i] * (1 - w) + v4[i + 1] * w
        out.append(y)
    return out


def spec_for(n, T):
    ps = PARTS[n]
    k = TOTAL / sum(sum(DEMAND[p]) for p in ps)
    return {"id": "L16_p%d_T%d" % (n, T), "base": "multi_part", "engine": "z", "grid": GRID16,
            "params": {"add_module_cost": 50, "remove_module_cost": 25, "period_count": T,
                       "material_handling_cost": round(4.0 * 4 / T, 4)},
            "move_cost_flat": MOVE,
            "demands": [{"part": p, "periods": [int(round(y * k)) for y in resample(DEMAND[p], T)], "seq": SEQ[p]} for p in ps],
            "factors": {"slots": 16, "route": "low", "parts": n, "T": T, "scale": 0.5, "move_cost": MOVE}}


def log(msg):
    line = "%s %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    with open(STATUS, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def save(sid, row):
    allr = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    allr[sid] = row
    RESULTS.write_text(json.dumps(allr, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def solve(data_dir, mode, limit, warm=None):
    cell = data_dir.parent
    sh = campaign_run.make_shim(data_dir, mode, cell / ("gurobi_%s.log" % mode))
    sh.MOVE_COST_FLAT = MOVE
    sh.ALLOW_RECONFIGURATION = True
    sh.TIME_LIMIT = max(30.0, float(limit))
    sh.COMPUTE_LP_RELAXATION_BOUND = False
    (cell / ("%s_inc" % mode)).mkdir(parents=True, exist_ok=True)
    sh.GUROBI_PARAMS["SolFiles"] = str(cell / ("%s_inc" % mode) / "inc")
    if warm is not None:
        sh.USE_WARM_START = True
        sh.WARM_START_DIR = warm
    t0 = time.time()
    sol = engine_z.solve_milp(load_instance(sh), sh)
    wall = time.time() - t0
    s, cb = sol.summary, sol.cost_breakdown or {}
    rel = getattr(sol, "relocations", []) or []
    rec = {"status": s.get("status_name"), "obj": s.get("objective"), "bound": s.get("best_bound"),
           "gap": s.get("mip_gap"), "limit": round(sh.TIME_LIMIT, 1), "runtime": round(float(s.get("runtime_seconds", 0)), 1),
           "wall": round(wall, 1), "vars": s.get("num_vars"), "binary": s.get("num_binary_vars"),
           "nodes": s.get("node_count"), "purchase": cb.get("purchase_cost"), "reconfig": cb.get("reconfiguration_cost"),
           "mhc": cb.get("material_handling_cost"), "move": cb.get("relocation_cost"),
           "machines": len(sol.purchased_machines or []), "relocations": len(rel),
           "move_distance": round(sum(float(r.get("distance", 0)) for r in rel), 1)}
    sol_dir = None
    if sol.purchased_machines:
        sol_dir = cell / ("%s_solution" % mode)
        sol_dir.mkdir(exist_ok=True)
        save_solution(sol, sol_dir)
        for fp in sol_dir.glob("*.csv"):          # 빈 표(BOM만 있는 파일)는 warm start 파서를 깨뜨린다
            if fp.stat().st_size < 10:
                fp.unlink()
    return rec, sol_dir, wall


def run_cell(n, T, off_limit, total_budget):
    spec = spec_for(n, T)
    sid = spec["id"]
    data_dir = campaign_gen.generate(spec)
    row = {"id": sid, "factors": spec["factors"], "demands": spec["demands"], "budget": round(total_budget, 1)}
    log("%s 시작: off 상한 %.0f초, 셀 예산 %.0f초" % (sid, off_limit, total_budget))
    off, off_dir, w_off = solve(data_dir, "off", off_limit)
    row["off"] = off
    save(sid, row)
    log("%s off: %s obj=%s bound=%s (%.0f초)" % (sid, off["status"], off["obj"], off["bound"], w_off))
    if off["status"] == "INFEASIBLE":
        return row
    joint, _, w_j = solve(data_dir, "joint", total_budget - w_off, off_dir)
    row["joint"] = joint
    if off["obj"] is not None and joint["obj"] is not None:
        lo = max(0.0, (off["bound"] or 0) - joint["obj"])
        hi = off["obj"] - (joint["bound"] or 0)
        row["gain_point"] = round(off["obj"] - joint["obj"], 1)
        row["gain_interval"] = [round(lo, 1), round(hi, 1)]
        row["gain_pct_interval"] = [round(100 * lo / off["obj"], 3), round(100 * hi / off["obj"], 3)]
        row["gain_pct_point"] = round(100 * row["gain_point"] / off["obj"], 3)
    save(sid, row)
    log("%s joint: %s obj=%s bound=%s (%.0f초) 이득 %s 구간 %s" % (sid, joint["status"], joint["obj"], joint["bound"], w_j,
                                                            row.get("gain_point"), row.get("gain_interval")))
    return row


def main():
    # 실행 중에는 PC가 유휴 절전에 들지 않게 한다 (덮개 닫기·전원 끄기는 못 막음). 프로세스가 끝나면 원래대로.
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    except Exception:
        pass
    t_start = time.time()
    deadline = t_start + HOURS * 3600 - 300
    log("=== low16 시작, %.1f시간, 마감 %s" % (HOURS, time.strftime("%H:%M:%S", time.localtime(deadline))))
    done = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    for n, T in SMALL:
        sid = "L16_p%d_T%d" % (n, T)
        if (ONLY and sid not in ONLY) or (sid in done and "joint" in done[sid]):
            continue
        run_cell(n, T, 180, 600)
    big = [(n, T) for n, T in BIG if not (ONLY and "L16_p%d_T%d" % (n, T) not in ONLY)
           and not ("L16_p%d_T%d" % (n, T) in done and "joint" in done["L16_p%d_T%d" % (n, T)])]
    for i, (n, T) in enumerate(big):
        budget = (deadline - time.time()) / (len(big) - i)
        if budget < 120:
            log("시간 부족으로 중단 (남은 셀 %d개)" % (len(big) - i))
            break
        run_cell(n, T, min(OFF_CAP, budget / 2), budget)
    log("=== low16 끝, 경과 %.1f시간" % ((time.time() - t_start) / 3600))


if __name__ == "__main__":
    main()
