# -*- coding: utf-8 -*-
"""SA + 평가 가속 + 연산자 자동 조정 + Gurobi 기간 재최적화 하이브리드 — 2026-11-17.

ga_layout.py 의 해 표현(기계 목록 + 기간별 (칸, 구성, 공정))과 평가(구매 + 운반 LP + 헝가리안 전이),
이웃 연산(MUTS2)을 그대로 쓰고, 세 가지를 더한다.

  1) 빠른 운반비 LP   : 공정별 기계 수·생산률이 같으면 LP 구조가 같다. 구조마다 모델을 한 번만 만들고,
                        칸이 바뀌면 목적계수(거리)만 고쳐 이전 해(basis)에서 다시 푼다.
  2) 연산자 자동 조정 : ALNS 식 점수(새 최선 33 / 개선 9 / 나쁜 해 수용 13, Ropke & Pisinger 2006)로
                        100회마다 이웃 연산을 고르는 확률을 다시 정한다.
  3) Gurobi 부분 문제 : 한 기간만(또는 그 기간의 기계 k대만) 풀어주고 앞뒤 기간은 고정한 작은 MIP 로
                        그 기간의 칸·구성·공정을 정확히 다시 정한다 (기간별 fix-and-optimize).
                        시작할 때 모든 기간을 한 바퀴, SA 가 정체될 때마다 한 번, 끝날 때 다시 한 바퀴 돈다.

사용법
  속도 비교  : python scratchpad/sa_hybrid.py CELL --bench 2000
  실행       : python scratchpad/sa_hybrid.py CELL --time 300 --seed 1
  요소 끄기  : --no-fastlp  --no-alns  --no-polish        (ablation: 하나씩 끄고 비교)
  부분 문제  : --polish-tl 10 (한 번 풀 때 초)  --stall 3000 (정체 판단 반복 수)  --k 6 (영역 부분 문제 기계 수)  --region-tries 20
               --threads 0 (부분 문제 Gurobi 스레드, 0 = 자동)
결과: Result/ga/<CELL>_hybrid[-태그]_<init>_s<seed>.json 와 같은 이름 폴더 (ga_layout 과 같은 형식)
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from collections import OrderedDict, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from scratchpad import ga_layout as G  # noqa: E402  (campaign_run 도 함께 import 된다)
import gurobipy as gp  # noqa: E402
from gurobipy import GRB  # noqa: E402


# ═════════ 1) 빠른 운반비 LP ═════════
class FastProblem(G.Problem):
    """ga_layout.Problem 과 값은 같고, 기계가 2대 이상인 공정이 있을 때의 LP 만 재사용한다."""

    MAX_MODELS = 3000

    def __init__(self, inst, move_unit, fast=True):
        super().__init__(inst, move_unit)
        self.fast = fast
        self._lp = OrderedDict()            # 구조 키 -> (모델, 변수들, 변수별 양 끝 기계)
        self.n_lp_build = 0

    def _flow(self, t, nodes):
        if not self.fast or all(len(v) == 1 for v in nodes.values()):
            return super()._flow(t, nodes)
        # 같은 공정 안의 기계는 (생산률, 칸) 순으로 번호를 붙인다 -> 칸이 바뀌어도 구조 키는 그대로
        order = {l: sorted(v, key=lambda x: (x[1], x[0])) for l, v in nodes.items()}
        key = (t, tuple((l, tuple(r for _, r in order[l])) for l in sorted(order)))
        ent = self._lp.get(key)
        if ent is None:
            ent = self._build_lp(t, order)
            self._lp[key] = ent
            if len(self._lp) > self.MAX_MODELS:
                _, old = self._lp.popitem(last=False)
                old[0].dispose()
        else:
            self._lp.move_to_end(key)
        m, xs, ends = ent
        pos = {("S", 0): self.start_loc, ("E", 0): self.end_loc}
        for l, v in order.items():
            for k, (p, _) in enumerate(v):
                pos[l, k] = p
        D, c = self.D, self.c_mh
        m.setAttr("Obj", xs, [c * D[pos[u], pos[w]] for u, w in ends])
        m.optimize()
        self.n_lp += 1
        return m.ObjVal if m.Status == GRB.OPTIMAL else G.BIG

    def _build_lp(self, t, order):
        self.n_lp_build += 1
        m = gp.Model(env=self.env)

        def ends_of(op):
            if op == self.start_op:
                return [("S", 0)]
            if op == self.end_op:
                return [("E", 0)]
            return [(op, k) for k in range(len(order[op]))]

        by_arc, inn, out, xs, ends = defaultdict(list), defaultdict(list), defaultdict(list), [], []
        for a, b, _ in self.arcs[t]:
            for u in ends_of(a):
                for w in ends_of(b):
                    if u == w:                      # 같은 기계로 되돌아가는 흐름은 없다
                        continue
                    var = m.addVar()
                    xs.append(var)
                    ends.append((u, w))
                    by_arc[a, b].append(var)
                    if u[0] != "S":
                        out[u].append(var)
                    if w[0] != "E":
                        inn[w].append(var)
        for a, b, d in self.arcs[t]:
            m.addConstr(gp.quicksum(by_arc[a, b]) == d)
        for l, v in order.items():
            for k, (_, r) in enumerate(v):
                m.addConstr(gp.quicksum(inn[l, k]) == gp.quicksum(out[l, k]))
                m.addConstr(gp.quicksum(inn[l, k]) <= r)
        m.update()
        return m, xs, ends


# ═════════ 2) 연산자 자동 조정 (ALNS 식) ═════════
class OpSelector:
    SIGMA = (33.0, 9.0, 13.0)               # 새 최선 / 현재 개선 / 나쁜 해 수용

    def __init__(self, table, adaptive=True, rho=0.1, segment=100):
        self.fns = [f for f, _ in table]
        self.w = [10.0 * w for _, w in table]   # 점수와 비슷한 크기로 시작
        self.adaptive, self.rho, self.segment = adaptive, rho, segment
        self.score = [0.0] * len(self.fns)
        self.used = [0] * len(self.fns)
        self.k = 0

    def pick(self, rng):
        return rng.choices(range(len(self.fns)), self.w)[0]

    def credit(self, idxs, outcome):
        """outcome: 0 새 최선, 1 현재 개선, 2 나쁜 해 수용, None 거절(또는 변화 없음)."""
        for i in idxs:
            self.used[i] += 1
            if outcome is not None:
                self.score[i] += self.SIGMA[outcome]
        self.k += 1
        if self.adaptive and self.k % self.segment == 0:
            for i in range(len(self.fns)):
                if self.used[i]:
                    self.w[i] = (1 - self.rho) * self.w[i] + self.rho * self.score[i] / self.used[i]
            floor = 0.05 * sum(self.w) / len(self.w)    # 어떤 연산도 완전히 사라지지 않게
            self.w = [max(x, floor) for x in self.w]
            self.score = [0.0] * len(self.fns)
            self.used = [0] * len(self.fns)

    def weights(self):
        s = sum(self.w)
        return {f.__name__: round(w / s, 3) for f, w in zip(self.fns, self.w)}


# ═════════ 3) Gurobi 기간 재최적화 ═════════
def assign(c):
    """정사각 비용 행렬의 최소 비용 배정. 행 i 가 배정된 열 번호 목록을 돌려준다 (헝가리안, e-maxx)."""
    n = len(c)
    INF = float("inf")
    u, v, p, way = [0.0] * (n + 1), [0.0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], INF, 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = c[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    col = [0] * n
    for j in range(1, n + 1):
        col[p[j] - 1] = j - 1
    return col


def step_cost(pb, a, b):
    """기간 사이 한 기계의 전이비: a=(칸, 구성, 공정) -> b. 재구성비 + 이동비 (ga_layout 과 같은 정의)."""
    (pa, ja, _), (pb_, jb, _) = a, b
    return (0.0 if ja == jb else pb.recfg[ja, jb]) + (pb.move * pb.D[pa, pb_] if pa != pb_ else 0.0)


def partners(pb, ind, t, other, forward):
    """기간 t 의 기계 i 와 이어지는 다른 기간(other) 기계 번호. 타입별 최소 비용 배정 (현재 해 기준).
    forward=True 면 t -> other 방향 비용, False 면 other -> t 방향 비용."""
    res = {}
    by_type = defaultdict(list)
    for i, ty in enumerate(ind.fleet):
        by_type[ty].append(i)
    gt, go = ind.genes[t], ind.genes[other]
    for idx in by_type.values():
        mat = [[step_cost(pb, gt[i], go[k]) if forward else step_cost(pb, go[k], gt[i]) for k in idx] for i in idx]
        for r, cidx in enumerate(assign(mat)):
            res[idx[r]] = idx[cidx]
    return res


def polish(pb, ind, t, free, time_limit, env):
    """기간 t 만 다시 푸는 MIP. free: 풀어줄 기계 번호 집합(None = 전부). 나머지 기간·기계는 고정.

    변수  y[i,p,j,l] : 기계 i 가 칸 p 에서 구성 j 로 공정 l   (기계 수·타입은 그대로)
          f[a,b,p,q] : 공정 a(칸 p) -> 공정 b(칸 q) 흐름
    목적  운반비 + 앞뒤 기간과의 전이비(현재 해의 짝 기준, 실제 헝가리안 값 이상) + 첫 기간이면 구매비
    현재 해가 MIP 의 실행 가능 해이고 목적값도 실제 평가값과 같으므로, MIP 해는 현재보다 나빠지지 않는다.
    돌려주는 값: (새 기간 t 배치, 정보) 또는 (None, 정보)
    """
    T = pb.T
    ti = T.index(t)
    g = ind.genes[t]
    n = len(g)
    free = set(range(n)) if free is None else set(free)
    prev = partners(pb, ind, t, T[ti - 1], forward=False) if ti > 0 else None
    nxt = partners(pb, ind, t, T[ti + 1], forward=True) if ti < len(T) - 1 else None
    fixed_locs = {g[i][0] for i in range(n) if i not in free}
    open_locs = [p for p in pb.P if p not in fixed_locs]
    req = pb.req[t]

    m = gp.Model(env=env)
    m.Params.TimeLimit = max(0.5, time_limit)
    m.Params.MIPGap = 1e-4
    y = {}
    for i in range(n):
        opts = [(p, j, l) for p in open_locs for j, l in pb.pairs[ind.fleet[i]]] if i in free else [g[i]]
        for st in opts:
            c = pb.cost[st[1]] if ti == 0 else 0.0
            if prev is not None:
                c += step_cost(pb, ind.genes[T[ti - 1]][prev[i]], st)
            if nxt is not None:
                c += step_cost(pb, st, ind.genes[T[ti + 1]][nxt[i]])
            y[(i,) + st] = m.addVar(vtype=GRB.BINARY, obj=c, lb=0.0 if i in free else 1.0)

    cap = defaultdict(list)                              # (칸, 공정) -> 생산률 * y
    for (i, p, j, l), var in y.items():
        if l in req:
            cap[p, l].append(pb.rate[(j, l)] * var)
    cand = defaultdict(set)
    for p, l in cap:
        cand[l].add(p)

    by_arc, inn, out = defaultdict(list), defaultdict(list), defaultdict(list)
    for a, b, _ in pb.arcs[t]:
        U = [pb.start_loc] if a == pb.start_op else sorted(cand[a])
        W = [pb.end_loc] if b == pb.end_op else sorted(cand[b])
        for p in U:
            for q in W:
                if p == q:
                    continue
                var = m.addVar(obj=pb.c_mh * pb.D[p, q])
                by_arc[a, b].append(var)
                if a != pb.start_op:
                    out[p, a].append(var)
                if b != pb.end_op:
                    inn[q, b].append(var)
    for a, b, d in pb.arcs[t]:
        m.addConstr(gp.quicksum(by_arc[a, b]) == d)
    for (p, l), terms in cap.items():
        m.addConstr(gp.quicksum(inn[p, l]) == gp.quicksum(out[p, l]))
        m.addConstr(gp.quicksum(inn[p, l]) <= gp.quicksum(terms))
    by_i, by_p = defaultdict(list), defaultdict(list)
    for (i, p, j, l), var in y.items():
        by_i[i].append(var)
        by_p[p].append(var)
    for i in range(n):
        m.addConstr(gp.quicksum(by_i[i]) == 1)
    for p, vs in by_p.items():
        if len(vs) > 1:
            m.addConstr(gp.quicksum(vs) <= 1)
    m.update()
    for key, var in y.items():                           # 현재 해를 MIP start 로
        var.Start = 1.0 if key[1:] == g[key[0]] else 0.0
    info = {"vars": m.NumVars, "binary": m.NumBinVars, "cons": m.NumConstrs}
    try:
        m.optimize()
    except gp.GurobiError as e:                          # 예: 크기 제한 라이선스
        info["error"] = str(e)
        m.dispose()
        return None, info
    info.update(status=m.Status, runtime=round(m.Runtime, 2))
    if m.SolCount == 0:
        m.dispose()
        return None, info
    new = list(g)
    for (i, p, j, l), var in y.items():
        if var.X > 0.5:
            new[i] = (p, j, l)
    info["obj"] = m.ObjVal
    m.dispose()
    return new, info


def region(pb, ind, t, k, rng):
    """기간 t 에서 임의의 칸 근처 기계 k대 (영역 부분 문제), 절반은 그냥 무작위 k대."""
    n = len(ind.fleet)
    if k >= n:
        return None
    g = ind.genes[t]
    if rng.random() < 0.5:
        c = rng.choice(pb.P)
        return set(sorted(range(n), key=lambda i: pb.D[c, g[i][0]] if c != g[i][0] else 0.0)[:k])
    return set(rng.sample(range(n), k))


# ═════════ 하이브리드 본체 ═════════
def run_hybrid(pb, args, rng):
    t0 = time.time()
    left = lambda: args.time - (time.time() - t0)       # noqa: E731
    stats = defaultdict(int)
    errors = []
    env = None
    if args.polish:
        env = gp.Env(empty=True)
        env.setParam("OutputFlag", 0)
        env.setParam("Threads", args.threads)
        env.start()

    cur = G.from_solution(pb, args.network_dir) if args.init == "network" else None
    while cur is None:
        cur = G.random_ind(pb, rng)
    G.repair(pb, cur, rng)
    pb.evaluate(cur)
    best = cur.clone()
    pb.evaluate(best)
    history = [(0.0, round(best.fit, 3), "start")]
    done = set()                                         # 같은 상태로 이미 다시 푼 (기간, 주변 배치)

    def sig(ind, t):
        ti = pb.T.index(t)
        return (t,) + tuple(tuple(ind.genes[u]) for u in pb.T[max(0, ti - 1):ti + 2])

    period_ok = [True]                                   # 기간 전체 문제가 라이선스 크기 제한에 걸리면 끈다

    def try_polish(kind, t, free):
        nonlocal best
        if left() < 1.0:
            return False
        c = best.clone()
        new, info = polish(pb, c, t, free, min(args.polish_tl, left()), env)
        stats[kind + "_calls"] += 1
        stats[kind + "_sec"] = round(stats[kind + "_sec"] + info.get("runtime", 0.0), 2)
        if new is None:
            if "error" in info:
                if kind == "period":
                    period_ok[0] = False
                if len(errors) < 3:
                    errors.append(info["error"])
            return False
        c.genes[t] = new
        c.fit = None
        pb.evaluate(c)
        if c.fit < best.fit - 1e-9:
            best = c
            stats[kind + "_wins"] += 1
            history.append((round(time.time() - t0, 2), round(best.fit, 3), kind))
            return True
        return False

    def sweep(budget_end):
        """(1) 모든 기간을 차례로 다시 푼다 (기간별 fix-and-optimize). 한 바퀴 동안 개선이 없으면 멈춘다.
        (2) 이어서 영역 부분 문제(기계 k대)를 연속 region_tries 번 개선이 없을 때까지 푼다."""
        while period_ok[0] and time.time() < budget_end:
            improved = False
            for t in pb.T:
                if not period_ok[0] or time.time() >= budget_end:
                    break
                s = sig(best, t)
                if s in done:
                    continue
                if try_polish("period", t, None):
                    improved = True
                else:
                    done.add(s)
            if not improved:
                break
        miss = 0
        while time.time() < budget_end and miss < args.region_tries:
            t = rng.choice(pb.T)
            miss = 0 if try_polish("region", t, region(pb, best, t, args.k, rng)) else miss + 1

    # (a) 시작: 모든 기간 한 바퀴
    if args.polish:
        sweep(t0 + args.start_frac * args.time)
    cur = best.clone()
    pb.evaluate(cur)

    # (b) SA (+ 정체 때마다 Gurobi 부분 문제)
    sa_end = t0 + (1.0 - args.final_frac) * args.time if args.polish else t0 + args.time
    sa_start = time.time()
    temp0 = args.t0 if args.t0 else 0.003 * cur.fit
    sel = OpSelector(G.MUTS2, adaptive=args.alns)
    it = since = 0
    while time.time() < sa_end:
        frac = (time.time() - sa_start) / max(1e-9, sa_end - sa_start)
        temp = temp0 * (args.tf / temp0) ** frac
        c = cur.clone()
        used = [sel.pick(rng)]
        sel.fns[used[0]](pb, c, rng)
        while rng.random() < 0.2:
            used.append(sel.pick(rng))
            sel.fns[used[-1]](pb, c, rng)
        G.repair(pb, c, rng)
        pb.evaluate(c)
        d = c.fit - cur.fit
        outcome = None
        if d <= 0 or rng.random() < math.exp(-d / temp):
            cur = c
            outcome = 1 if d < -1e-9 else (2 if d > 1e-9 else None)
            if cur.fit < best.fit - 1e-9:
                best = cur.clone()
                pb.evaluate(best)
                history.append((round(time.time() - t0, 2), round(best.fit, 3), "sa"))
                outcome, since = 0, 0
        sel.credit(used, outcome)
        it += 1
        since += 1
        if since >= args.stall:                          # 정체
            if args.polish:
                t = rng.choice(pb.T)
                if period_ok[0] and sig(best, t) not in done:   # 기간 전체를 아직 이 상태로 안 풀었으면 기간 전체
                    if not try_polish("period", t, None):
                        done.add(sig(best, t))
                else:                                    # 이미 풀었으면 영역(기계 k대) 부분 문제
                    try_polish("region", t, region(pb, best, t, args.k, rng))
            cur = best.clone()                           # 최선 해에서 다시 출발
            pb.evaluate(cur)
            since = 0

    # (c) 마무리: 모든 기간 한 바퀴
    if args.polish:
        sweep(t0 + args.time)
    pb.evaluate(best)
    stats["sa_iterations"] = it
    return best, history, dict(stats), sel.weights(), errors


# ═════════ 속도 비교 ═════════
def bench(inst, args):
    """같은 이웃 해 묶음을 원래 평가(LP 매번 생성)와 빠른 평가로 각각 풀어 값과 시간을 비교한다."""
    rng = random.Random(args.seed)
    maker = FastProblem(inst, args.move, fast=False)
    base = G.from_solution(maker, args.network_dir)
    G.repair(maker, base, rng)
    inds, cur = [], base
    for _ in range(args.bench):                          # SA 처럼 이어지는 이웃 해 사슬
        c = cur.clone()
        G.mutate(maker, c, rng, G.MUTS2)
        G.repair(maker, c, rng)
        inds.append(c)
        if rng.random() < 0.5:
            cur = c
    out = {}
    for name, fast in [("original", False), ("fast", True)]:
        pb = FastProblem(inst, args.move, fast=fast)
        t0 = time.time()
        vals = []
        for c in inds:
            x = c.clone()
            pb.evaluate(x)
            vals.append(x.fit)
        sec = time.time() - t0
        out[name] = (vals, sec, pb.n_lp, getattr(pb, "n_lp_build", 0))
    diff = max(abs(a - b) for a, b in zip(out["original"][0], out["fast"][0]))
    for name, (_, sec, nlp, nb) in out.items():
        print("%-8s %6d 평가 %7.2f초  (%.0f 평가/초, LP %d번, LP 생성 %d번)" % (name, len(inds), sec, len(inds) / sec, nlp, nb))
    print("두 평가값 최대 차이 %.6f, 속도 %.1f배" % (diff, out["original"][1] / out["fast"][1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cell")
    ap.add_argument("--data", help="데이터 폴더 (기본: adaptive_campaign/CELL/data)")
    ap.add_argument("--init", choices=["network", "random"], default="network")
    ap.add_argument("--network-dir", dest="network_dir")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--time", type=float, default=300)
    ap.add_argument("--move", type=float, default=1.0)
    ap.add_argument("--t0", type=float, default=None, help="SA 시작 온도 (기본: 시작해 비용의 0.3%%)")
    ap.add_argument("--tf", type=float, default=0.5, help="SA 끝 온도")
    ap.add_argument("--stall", type=int, default=3000, help="이 횟수만큼 최선 해 개선이 없으면 정체로 본다")
    ap.add_argument("--polish-tl", dest="polish_tl", type=float, default=10.0, help="부분 문제 한 번의 시간 제한(초)")
    ap.add_argument("--k", type=int, default=6, help="영역 부분 문제에서 풀어줄 기계 수")
    ap.add_argument("--region-tries", dest="region_tries", type=int, default=20,
                    help="시작·마무리 때 영역 부분 문제를 연속 몇 번 실패하면 멈출지")
    ap.add_argument("--threads", type=int, default=0, help="부분 문제 Gurobi 스레드 (0 = 자동)")
    ap.add_argument("--start-frac", dest="start_frac", type=float, default=0.3, help="시작 한 바퀴에 쓸 최대 시간 비율")
    ap.add_argument("--final-frac", dest="final_frac", type=float, default=0.1, help="마무리 한 바퀴에 남겨둘 시간 비율")
    ap.add_argument("--no-fastlp", dest="fastlp", action="store_false")
    ap.add_argument("--no-alns", dest="alns", action="store_false")
    ap.add_argument("--no-polish", dest="polish", action="store_false")
    ap.add_argument("--bench", type=int, default=0, help="이웃 해 N개로 평가 속도만 비교")
    args = ap.parse_args()

    data = Path(args.data) if args.data else G.CAMPAIGN / args.cell / "data"
    sh = G.campaign_run.make_shim(data, "joint", G.OUT / "unused.log")
    inst = G.load_instance(sh)
    if not args.network_dir:
        cand = [G.CAMPAIGN / args.cell / x for x in ("off_prove_solution", "off_solution")]
        args.network_dir = str(next((c for c in cand if (c / "machine_states.csv").exists()), cand[-1]))
    if args.bench:
        bench(inst, args)
        return

    pb = FastProblem(inst, args.move, fast=args.fastlp)
    rng = random.Random(args.seed)
    t0 = time.time()
    best, history, stats, weights, errors = run_hybrid(pb, args, rng)
    tag = "".join(s for s, on in [("-nofast", not args.fastlp), ("-noalns", not args.alns), ("-nopolish", not args.polish)] if on)
    name = "%s_hybrid%s_%s_s%d" % (args.cell, tag, args.init, args.seed)
    G.OUT.mkdir(parents=True, exist_ok=True)
    G.write_solution(pb, best, G.OUT / name)
    wall = time.time() - t0
    res = {"cell": args.cell, "algo": "hybrid" + tag, "init": args.init, "seed": args.seed, "time": args.time,
           "wall": round(wall, 1), "best": round(best.fit, 3), "short": best.short, "purchase": best.parts[0],
           "mhc": round(best.parts[1], 3), "transition": round(best.parts[2], 3), "machines": len(best.fleet),
           "evaluations": pb.n_eval, "evals_per_sec": round(pb.n_eval / wall, 1), "lp_solves": pb.n_lp,
           "lp_builds": pb.n_lp_build, "stats": stats, "op_weights": weights, "errors": errors,
           "args": {k: v for k, v in vars(args).items() if k not in ("cell", "data")}, "history": history}
    (G.OUT / (name + ".json")).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("%s best %.3f (구매 %.1f, 운반 %.3f, 전이 %.3f, %d대) | 평가 %d (%.0f/초) | %s" % (
        name, best.fit, best.parts[0], best.parts[1], best.parts[2], len(best.fleet), pb.n_eval,
        pb.n_eval / wall, json.dumps(stats, ensure_ascii=False)))
    if errors:
        print("부분 문제 오류:", errors[0])


if __name__ == "__main__":
    main()
