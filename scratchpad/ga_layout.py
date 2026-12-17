# -*- coding: utf-8 -*-
"""메타휴리스틱(GA, memetic GA, SA)으로 Adaptive Layout(z joint 와 같은 문제)을 푼다 — 2026-10-31.

염색체: 기계 목록(fleet)과, 기간마다 각 기계의 (칸, 구성, 공정).
나머지는 계산으로 정해진다.
  - 구매비     : 첫 기간 구성의 cost 합
  - 전이비     : 기간 사이 기계 타입별 최소 비용 배정(헝가리안). 비용 = 재구성비 + 이동비
                 z 모델의 전이 변수가 푸는 transportation 과 같다.
  - 운반비     : 기간마다 흐름 LP (공정마다 기계가 1대면 바로 계산)
생산능력이 모자라면 부족 1단위당 BIG 벌점.

사용법
  평가값 검증 : python scratchpad/ga_layout.py CELL --check SOLUTION_DIR
  실행        : python scratchpad/ga_layout.py CELL --algo memetic --init network --seed 1 --time 300
  다른 데이터 : --data DIR --network-dir DIR
결과: Result/ga/<CELL>_<init>_s<seed>.json, best 해는 같은 이름의 폴더(CSV)
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
_argv = sys.argv
sys.argv = ["campaign_run.py", "unused.json", "600"]        # campaign_run 은 import 시 argv 를 읽는다
from scratchpad import campaign_run  # noqa: E402
sys.argv = _argv
import gurobipy as gp  # noqa: E402
from gurobipy import GRB  # noqa: E402
from Src.data import load_instance  # noqa: E402

BIG = 1e5
OUT = REPO / "Result" / "ga"
CAMPAIGN = REPO / "Result" / "adaptive_campaign"


def hungarian(c):
    """n x n 최소 비용 배정의 합 (e-maxx). c: 행렬(list of list)."""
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
    return -v[0]


class Problem:
    def __init__(self, inst, move_unit):
        self.inst, self.move = inst, float(move_unit)
        self.P = list(inst.install_locations)
        self.T = list(inst.periods)
        self.c_mh = float(inst.parameters["material_handling_cost"])
        self.D, self.cost, self.mtype = inst.distance, inst.cost, inst.machine
        self.rate, self.recfg = inst.production_rate, inst.reconfiguration_cost
        self.start_op, self.end_op = inst.start_operation, inst.end_operation
        self.start_loc, self.end_loc = inst.start_location, inst.end_location
        self.pairs = defaultdict(list)                       # 기계 타입 -> [(구성, 공정)]
        for j, l in inst.feasible_pairs:
            self.pairs[inst.machine[j]].append((j, l))
        self.types = sorted(self.pairs)
        self.types_for_op = defaultdict(list)
        for ty in self.types:
            for l in {l for _, l in self.pairs[ty]}:
                self.types_for_op[l].append(ty)
        self.arcs, self.req = {}, {}
        for t in self.T:
            self.arcs[t] = [(a, b, inst.arc_demand[(t, a, b)]) for a, b in inst.route_arcs
                            if inst.arc_demand.get((t, a, b), 0.0) > 0]
            r = defaultdict(float)
            for _, b, d in self.arcs[t]:
                if b != self.end_op:
                    r[b] += d
            self.req[t] = dict(r)
        self.routes = [(part, rs[0][1:-1]) for part, rs in inst.part_routes.items()]
        self.part_demand = inst.part_demand
        self.env = gp.Env(empty=True)
        self.env.setParam("OutputFlag", 0)
        self.env.setParam("Threads", 1)
        self.env.start()
        self._mhc, self._trans = {}, {}
        self.n_eval = self.n_lp = 0

    # ── 운반비 ──
    def mhc(self, t, genes):
        nodes = defaultdict(list)
        req = self.req[t]
        for p, j, l in genes:
            if l in req:
                nodes[l].append((p, self.rate[(j, l)]))
        short = sum(max(0.0, q - sum(r for _, r in nodes.get(l, []))) for l, q in req.items())
        if short > 1e-9:
            return BIG * short, short
        key = (t, tuple(sorted((l, p, r) for l, v in nodes.items() for p, r in v)))
        val = self._mhc.get(key)
        if val is None:
            val = self._flow(t, nodes)
            self._mhc[key] = val
        return val, 0.0

    def _ends(self, op, nodes, loc):
        return [loc] if op in (self.start_op, self.end_op) else [p for p, _ in nodes[op]]

    def _flow(self, t, nodes):
        if all(len(v) == 1 for v in nodes.values()):
            total = 0.0
            for a, b, d in self.arcs[t]:
                pa = self.start_loc if a == self.start_op else nodes[a][0][0]
                pb = self.end_loc if b == self.end_op else nodes[b][0][0]
                total += self.c_mh * self.D[pa, pb] * d
            return total
        self.n_lp += 1
        m = gp.Model(env=self.env)
        by_arc, inn, out = defaultdict(list), defaultdict(list), defaultdict(list)
        for a, b, d in self.arcs[t]:
            for p in self._ends(a, nodes, self.start_loc):
                for q in self._ends(b, nodes, self.end_loc):
                    if p == q:
                        continue
                    var = m.addVar(obj=self.c_mh * self.D[p, q])
                    by_arc[a, b].append(var)
                    if a != self.start_op:
                        out[p, a].append(var)
                    if b != self.end_op:
                        inn[q, b].append(var)
        for a, b, d in self.arcs[t]:
            m.addConstr(gp.quicksum(by_arc[a, b]) == d)
        for l, v in nodes.items():
            for p, r in v:
                m.addConstr(gp.quicksum(inn[p, l]) == gp.quicksum(out[p, l]))
                m.addConstr(gp.quicksum(inn[p, l]) <= r)
        m.optimize()
        val = m.ObjVal if m.Status == GRB.OPTIMAL else BIG
        m.dispose()
        return val

    # ── 전이비 (재구성 + 이동) ──
    def trans_cost(self, ty, a, b):
        key = (ty, a, b)
        val = self._trans.get(key)
        if val is None:
            mat = [[(0.0 if jp == jn else self.recfg[jp, jn]) + (self.move * self.D[k, p] if k != p else 0.0)
                    for p, jn in b] for k, jp in a]
            val = mat[0][0] if len(a) == 1 else hungarian(mat)
            self._trans[key] = val
        return val

    def transition(self, fleet, g0, g1):
        by_type = defaultdict(lambda: ([], []))
        for ty, (k, jp, _), (p, jn, _) in zip(fleet, g0, g1):
            by_type[ty][0].append((k, jp))
            by_type[ty][1].append((p, jn))
        return sum(self.trans_cost(ty, tuple(sorted(a)), tuple(sorted(b))) for ty, (a, b) in by_type.items())

    def evaluate(self, ind):
        self.n_eval += 1
        T = self.T
        purchase = sum(self.cost[j] for _, j, _ in ind.genes[T[0]])
        mhc, short = 0.0, 0.0
        for t in T:
            c, s = self.mhc(t, ind.genes[t])
            mhc += c
            short += s
        trans = sum(self.transition(ind.fleet, ind.genes[T[i - 1]], ind.genes[T[i]]) for i in range(1, len(T)))
        ind.fit, ind.short, ind.parts = purchase + mhc + trans, short, (purchase, mhc, trans)
        return ind.fit


class Ind:
    __slots__ = ("fleet", "genes", "fit", "short", "parts")

    def __init__(self, fleet, genes):
        self.fleet, self.genes = fleet, genes
        self.fit, self.short, self.parts = None, None, None

    def clone(self):
        return Ind(list(self.fleet), {t: list(g) for t, g in self.genes.items()})


def from_solution(pb, folder):
    """저장된 해(machine_states.csv)를 염색체로."""
    rows = defaultdict(list)
    for r in csv.DictReader(open(Path(folder) / "machine_states.csv", encoding="utf-8-sig")):
        rows[int(r["period"])].append((pb.mtype[r["configuration"]], int(r["location"]), r["configuration"], int(r["operation"])))
    genes = {}
    fleet = None
    for t in pb.T:
        v = sorted(rows[t])
        f = [x[0] for x in v]
        assert fleet is None or fleet == f, "기간마다 기계 타입 구성이 다르다"
        fleet = f
        genes[t] = [(p, j, l) for _, p, j, l in v]
    return Ind(fleet, genes)


def free_slots(pb, g):
    used = {p for p, _, _ in g}
    return [p for p in pb.P if p not in used]


def block(pb, rng):
    """연속한 기간 묶음. 한 기간만 바꾸면 앞뒤로 이동비가 생기므로 뒤쪽 기간까지 같이 바꾸는 경우가 많다."""
    T = pb.T
    a = rng.randrange(len(T))
    b = len(T) - 1 if rng.random() < 0.6 else rng.randrange(a, len(T))
    return T[a:b + 1]


def add_machine(pb, ind, ty, pair, rng, focus=None):
    """모든 기간에 빈 칸이 있어야 기계를 늘릴 수 있다 (구매는 첫 기간에만, 폐기 없음)."""
    slots = {}
    for t in pb.T:
        fr = free_slots(pb, ind.genes[t])
        if not fr:
            return False
        slots[t] = rng.choice(fr)
    i = next((k for k, x in enumerate(ind.fleet) if x > ty), len(ind.fleet))       # fleet 은 타입 순 정렬 유지
    ind.fleet.insert(i, ty)
    for t in pb.T:
        ind.genes[t].insert(i, (slots[t], pair[0], pair[1]))
    return True


def repair(pb, ind, rng):
    """생산능력이 모자란 공정에 남는 기계를 돌리고, 없으면 기계를 추가한다."""
    for t in pb.T:
        g = ind.genes[t]
        for _ in range(40):
            cap = defaultdict(float)
            for p, j, l in g:
                cap[l] += pb.rate[(j, l)]
            lacking = [l for l, q in pb.req[t].items() if cap[l] < q - 1e-9]
            if not lacking:
                break
            l = rng.choice(lacking)
            # 남는 기계: 수요 없는 공정을 맡았거나, 빠져도 그 공정 능력이 충분한 기계
            cands = []
            for i, (p, j, lm) in enumerate(g):
                if lm == l or l not in {x for _, x in pb.pairs[ind.fleet[i]]}:
                    continue
                if lm not in pb.req[t] or cap[lm] - pb.rate[(j, lm)] >= pb.req[t][lm] - 1e-9:
                    cands.append(i)
            if cands:
                i = rng.choice(cands)
                ty = ind.fleet[i]
                opts = [(jj, ll) for jj, ll in pb.pairs[ty] if ll == l]
                cur = g[i][1]
                keep = [o for o in opts if o[0] == cur]             # 구성을 유지할 수 있으면 재구성비가 없다
                pair = keep[0] if keep else max(opts, key=lambda o: pb.rate[o])
                g[i] = (g[i][0], pair[0], pair[1])
            else:
                ty = rng.choice(pb.types_for_op[l])
                opts = [o for o in pb.pairs[ty] if o[1] == l]
                pair = max(opts, key=lambda o: pb.rate[o] / pb.cost[o[0]])
                if not add_machine(pb, ind, ty, pair, rng):
                    break
                g = ind.genes[t]


def random_ind(pb, rng):
    """기간마다 수요를 채우도록 기계를 쌓아 올린 무작위 해."""
    ind = Ind([], {t: [] for t in pb.T})
    assigned = {t: {} for t in pb.T}
    for t in pb.T:
        ops = list(pb.req[t].items())
        rng.shuffle(ops)
        for l, q in ops:
            need = q
            for _ in range(30):
                if need <= 1e-9:
                    break
                free = [i for i in range(len(ind.fleet)) if i not in assigned[t]
                        and l in {x for _, x in pb.pairs[ind.fleet[i]]}]
                if free:
                    i = rng.choice(free)
                else:
                    ind.fleet.append(rng.choice(pb.types_for_op[l]))
                    i = len(ind.fleet) - 1
                opts = [o for o in pb.pairs[ind.fleet[i]] if o[1] == l]
                pair = max(rng.sample(opts, min(2, len(opts))), key=lambda o: pb.rate[o])
                assigned[t][i] = pair
                need -= pb.rate[pair]
    n = len(ind.fleet)
    if n > len(pb.P):
        return None
    order = sorted(range(n), key=lambda i: ind.fleet[i])
    ind.fleet = [ind.fleet[i] for i in order]
    last = None
    for t in pb.T:
        slots = rng.sample(pb.P, n)
        if last is not None and rng.random() < 0.8:
            slots = last
        last = slots
        for pos, i in enumerate(order):
            pair = assigned[t].get(i)
            if pair is None:                       # 이 기간에 할 일이 없는 기계: 다른 기간 구성 유지
                others = [assigned[u][i] for u in pb.T if i in assigned[u]]
                pair = rng.choice(others) if others else rng.choice(pb.pairs[ind.fleet[pos]])
            ind.genes[t].append((slots[pos], pair[0], pair[1]))
    return ind


# ── 변이 ──
def m_swap(pb, ind, rng):
    n = len(ind.fleet)
    if n < 2:
        return
    a, b = rng.sample(range(n), 2)
    for t in block(pb, rng):
        g = ind.genes[t]
        g[a], g[b] = (g[b][0], g[a][1], g[a][2]), (g[a][0], g[b][1], g[b][2])


def m_move(pb, ind, rng):
    a = rng.randrange(len(ind.fleet))
    for t in block(pb, rng):
        fr = free_slots(pb, ind.genes[t])
        if not fr:
            continue
        g = ind.genes[t]
        prev = g[a][0]
        if rng.random() < 0.6:                     # 가까운 빈 칸 위주로
            fr.sort(key=lambda q: pb.D[prev, q])
            q = fr[min(len(fr) - 1, int(rng.random() * 3))]
        else:
            q = rng.choice(fr)
        g[a] = (q, g[a][1], g[a][2])


def m_cfg(pb, ind, rng):
    a = rng.randrange(len(ind.fleet))
    opts = pb.pairs[ind.fleet[a]]
    pair = rng.choice(opts)
    for t in block(pb, rng):
        g = ind.genes[t]
        g[a] = (g[a][0], pair[0], pair[1])


def m_copy(pb, ind, rng):
    """한 기간 배치를 옆 기간과 같게 만들어 불필요한 이동·재구성을 없앤다."""
    if len(pb.T) < 2:
        return
    i = rng.randrange(1, len(pb.T))
    a, b = (pb.T[i - 1], pb.T[i]) if rng.random() < 0.5 else (pb.T[i], pb.T[i - 1])
    ind.genes[b] = list(ind.genes[a])


def m_drop(pb, ind, rng):
    if len(ind.fleet) <= 1:
        return
    a = rng.randrange(len(ind.fleet))
    ind.fleet.pop(a)
    for t in pb.T:
        ind.genes[t].pop(a)


def m_add(pb, ind, rng):
    ty = rng.choice(pb.types)
    add_machine(pb, ind, ty, rng.choice(pb.pairs[ty]), rng)


def m_route(pb, ind, rng):
    """제품 하나의 공정 기계들을 입구에서 출구까지 경로를 따라 함께 다시 놓는다.
    한 번에 여러 대를 옮기므로, 기계 한 대씩 옮기면 중간에 비용이 올라가는 변화를 넘을 수 있다."""
    blk = block(pb, rng)
    weights = [sum(pb.part_demand.get((part, t), 0.0) for t in blk) + 1e-6 for part, _ in pb.routes]
    _, route = rng.choices(pb.routes, weights)[0]
    plan = {}                                            # (공정 순번, 기계 순번) -> 칸. 묶음 기간에 같은 자리를 쓴다
    for t in blk:
        g = ind.genes[t]
        movers = [(k, n, i) for k, op in enumerate(route)
                  for n, i in enumerate([i for i, x in enumerate(g) if x[2] == op])]
        if not movers:
            continue
        free = set(free_slots(pb, g)) | {g[i][0] for _, _, i in movers}
        cur = pb.start_loc
        for k, n, i in movers:
            q = plan.get((k, n))
            if q is None or q not in free:
                left = len(route) - k
                cand = sorted(free, key=lambda z: pb.D[cur, z] + pb.D[z, pb.end_loc] / max(1, left))
                q = cand[min(len(cand) - 1, int(rng.random() ** 2 * 3))]
                plan[k, n] = q
            g[i] = (q, g[i][1], g[i][2])
            free.discard(q)
            cur = q


MUTS = [(m_move, 0.38), (m_swap, 0.28), (m_cfg, 0.16), (m_copy, 0.08), (m_drop, 0.06), (m_add, 0.04)]
MUTS2 = [(m_move, 0.30), (m_swap, 0.20), (m_route, 0.20), (m_cfg, 0.14), (m_copy, 0.08), (m_drop, 0.05), (m_add, 0.03)]


def mutate(pb, ind, rng, table=MUTS):
    fn = rng.choices([m for m, _ in table], [w for _, w in table])[0]
    fn(pb, ind, rng)


def polish(pb, ind, rng, budget):
    """지역 탐색: 기간 묶음별 이동·교환을 무작위 순서로 시도해 좋아지면 바로 받아들인다."""
    T = pb.T
    n = len(ind.fleet)
    blocks = [T[i:] for i in range(len(T))] + [[t] for t in T[:-1]]
    moves = [("m", blk, a, None) for blk in blocks for a in range(n)]
    moves += [("s", blk, a, b) for blk in blocks for a in range(n) for b in range(a + 1, n)]
    rng.shuffle(moves)
    pb.evaluate(ind)
    tried = 0
    for kind, blk, a, b in moves:
        if tried >= budget:
            break
        saved = {t: list(ind.genes[t]) for t in blk}
        if kind == "s":
            tried += 1
            for t in blk:
                g = ind.genes[t]
                g[a], g[b] = (g[b][0], g[a][1], g[a][2]), (g[a][0], g[b][1], g[b][2])
        else:
            fr = set(pb.P)
            for t in blk:
                fr -= {x[0] for x in ind.genes[t]}
            if not fr:
                continue
            tried += 1
            q = rng.choice(sorted(fr))
            for t in blk:
                g = ind.genes[t]
                g[a] = (q, g[a][1], g[a][2])
        old = ind.fit
        pb.evaluate(ind)
        if ind.fit >= old - 1e-9:
            ind.genes.update(saved)
            pb.evaluate(ind)


def crossover(pb, a, b, rng):
    """기간 단위 교차: 칸 충돌이 생기지 않고, 부모의 기간별 배치가 통째로 이어진다."""
    c = a.clone()
    for t in pb.T:
        if rng.random() < 0.5:
            c.genes[t] = list(b.genes[t])
    return c


def tournament(pop, rng, k=3):
    return min(rng.sample(pop, k), key=lambda x: x.fit)


def write_solution(pb, ind, folder):
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "machine_states.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["period", "location", "machine", "configuration", "operation", "flow"])
        for t in pb.T:
            for ty, (p, j, l) in zip(ind.fleet, ind.genes[t]):
                w.writerow([t, p, ty, j, l, 0.0])
    with open(folder / "purchased_machines.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["location", "machine", "configuration", "initial_operation", "purchase_cost"])
        for ty, (p, j, l) in zip(ind.fleet, ind.genes[pb.T[0]]):
            w.writerow([p, ty, j, l, pb.cost[j]])


def run_ga(pb, args, rng):
    t0 = time.time()
    pop = []
    memetic = args.algo == "memetic"
    table = MUTS2 if memetic else MUTS
    if args.init == "network":
        base = from_solution(pb, args.network_dir)
        pb.evaluate(base)
        pop.append(base)
        while len(pop) < args.pop // 2:                  # 절반은 Network 해 주변
            c = base.clone()
            for _ in range(rng.randint(1, 4)):
                mutate(pb, c, rng, table)
            repair(pb, c, rng)
            pb.evaluate(c)
            pop.append(c)
    while len(pop) < args.pop:
        c = random_ind(pb, rng)
        if c is None:
            if not pop:
                continue
            c = pop[0].clone()
            mutate(pb, c, rng, table)
        repair(pb, c, rng)
        pb.evaluate(c)
        pop.append(c)
    best = min(pop, key=lambda x: x.fit).clone()
    pb.evaluate(best)
    history = [(round(time.time() - t0, 2), round(best.fit, 3))]
    gen = 0
    while time.time() - t0 < args.time:
        gen += 1
        pop.sort(key=lambda x: x.fit)
        new = [x.clone() for x in pop[:args.elite]]
        for x in new:
            x.fit, x.short, x.parts = None, None, None
            pb.evaluate(x)
        while len(new) < args.pop:
            a = tournament(pop, rng)
            mates = [x for x in pop if x.fleet == a.fleet and x is not a]
            if mates and rng.random() < args.pc:
                c = crossover(pb, a, tournament(mates, rng, min(3, len(mates))), rng)
            else:
                c = a.clone()
            mutate(pb, c, rng, table)
            while rng.random() < 0.3:
                mutate(pb, c, rng, table)
            repair(pb, c, rng)
            pb.evaluate(c)
            new.append(c)
        if gen % 20 == 0:                               # 다양성 유지
            for k in range(1, max(2, args.pop // 20)):
                c = random_ind(pb, rng)
                if c is not None:
                    repair(pb, c, rng)
                    pb.evaluate(c)
                    new[-k] = c
        cur = min(new, key=lambda x: x.fit)
        if memetic:                                     # 지역 탐색: 최선 해와 무작위 자손 하나
            polish(pb, cur, rng, args.local)
            polish(pb, rng.choice(new[args.elite:]), rng, args.local // 2)
            cur = min(new, key=lambda x: x.fit)
        else:                                           # 언덕 오르기: 최선 해 주변을 조금 더 탐색
            for _ in range(args.local):
                c = cur.clone()
                mutate(pb, c, rng)
                repair(pb, c, rng)
                pb.evaluate(c)
                if c.fit < cur.fit - 1e-9:
                    new[new.index(cur)] = c
                    cur = c
        pop = new
        if cur.fit < best.fit - 1e-9:
            best = cur.clone()
            pb.evaluate(best)
            history.append((round(time.time() - t0, 2), round(best.fit, 3)))
    return best, history, gen


def run_sa(pb, args, rng):
    """담금질 기법: 나쁜 해도 온도에 따라 받아들이고, 온도는 시간에 따라 기하급수로 낮춘다."""
    t0 = time.time()
    cur = from_solution(pb, args.network_dir) if args.init == "network" else None
    while cur is None:
        cur = random_ind(pb, rng)
    repair(pb, cur, rng)
    pb.evaluate(cur)
    best = cur.clone()
    pb.evaluate(best)
    temp0 = args.t0 if args.t0 else 0.003 * best.fit
    history = [(round(time.time() - t0, 2), round(best.fit, 3))]
    it = since = 0
    while True:
        el = time.time() - t0
        if el >= args.time:
            break
        temp = temp0 * (args.tf / temp0) ** (el / args.time)
        c = cur.clone()
        mutate(pb, c, rng, MUTS2)
        while rng.random() < 0.2:
            mutate(pb, c, rng, MUTS2)
        repair(pb, c, rng)
        pb.evaluate(c)
        d = c.fit - cur.fit
        if d <= 0 or rng.random() < math.exp(-d / temp):
            cur = c
        it += 1
        since += 1
        if cur.fit < best.fit - 1e-9:
            best = cur.clone()
            pb.evaluate(best)
            history.append((round(time.time() - t0, 2), round(best.fit, 3)))
            since = 0
        elif since >= args.restart:                     # 오래 개선이 없으면 최선 해로 돌아간다
            cur = best.clone()
            pb.evaluate(cur)
            since = 0
    return best, history, it


# ── 휴리스틱: Urban(1993)식 쌍교환 최급강하법 ──
def windows(pb):
    """연속한 기간 묶음 전부. 묶음째 옮기면 뒤(또는 앞) 기간 운반비까지 함께 보게 된다 (Urban 의 예측 창)."""
    T = pb.T
    return [tuple(T[i:j]) for i in range(len(T)) for j in range(i + 1, len(T) + 1)]


def neighbors(pb, ind):
    """두 기계 위치 교환과 빈 칸으로 이동. 기계 구성·공정은 그대로 두고 위치만 바꾼다."""
    n = len(ind.fleet)
    for blk in windows(pb):
        for a in range(n):
            for b in range(a + 1, n):
                yield ("s", blk, a, b)
        free = set(pb.P)
        for t in blk:
            free -= {x[0] for x in ind.genes[t]}
        for a in range(n):
            for q in sorted(free):
                yield ("m", blk, a, q)


def apply_move(ind, mv):
    kind, blk, a, x = mv
    saved = {t: list(ind.genes[t]) for t in blk}
    for t in blk:
        g = ind.genes[t]
        if kind == "s":
            g[a], g[x] = (g[x][0], g[a][1], g[a][2]), (g[a][0], g[x][1], g[x][2])
        else:
            g[a] = (x, g[a][1], g[a][2])
    return saved


def run_pex(pb, args, rng):
    """매 단계 모든 교환·이동을 평가해 가장 좋아지는 것 하나를 적용하고, 좋아지는 것이 없으면 멈춘다."""
    t0 = time.time()
    cur = from_solution(pb, args.network_dir) if args.init == "network" else None
    while cur is None:                                   # 무작위 시작: SA와 같은 seed면 같은 시작해
        cur = random_ind(pb, rng)
    if args.init != "network":
        repair(pb, cur, rng)
    pb.evaluate(cur)
    history = [(round(time.time() - t0, 2), round(cur.fit, 3))]
    steps = 0
    while time.time() - t0 < args.time:
        base, best_mv, best_fit = cur.fit, None, cur.fit
        for mv in neighbors(pb, cur):
            saved = apply_move(cur, mv)
            pb.evaluate(cur)
            if cur.fit < best_fit - 1e-9:
                best_mv, best_fit = mv, cur.fit
            cur.genes.update(saved)
        if best_mv is None:                              # 국소 최적: 더 좋아지는 이동이 없다
            break
        apply_move(cur, best_mv)
        pb.evaluate(cur)
        steps += 1
        history.append((round(time.time() - t0, 2), round(cur.fit, 3)))
    pb.evaluate(cur)
    return cur, history, steps


# ── SA 개선판 (Baykasoğlu & Gindy 2001, McKendall 외 2006 아이디어) ──
def m_win_swap(pb, ind, rng):
    """앞뒤 기간을 함께 바꾸는 교환 (look-ahead / look-back): 임의의 연속 기간 묶음."""
    n = len(ind.fleet)
    if n < 2:
        return
    a, b = rng.sample(range(n), 2)
    apply_move(ind, ("s", rng.choice(windows(pb)), a, b))


def m_win_move(pb, ind, rng):
    blk = rng.choice(windows(pb))
    free = set(pb.P)
    for t in blk:
        free -= {x[0] for x in ind.genes[t]}
    if free:
        apply_move(ind, ("m", blk, rng.randrange(len(ind.fleet)), rng.choice(sorted(free))))


MUTS3 = [(m_win_swap, 0.30), (m_win_move, 0.30), (m_route, 0.20), (m_cfg, 0.12), (m_copy, 0.05), (m_drop, 0.02), (m_add, 0.01)]


def neighbor(pb, ind, rng):
    c = ind.clone()
    mutate(pb, c, rng, MUTS3)
    while rng.random() < 0.2:
        mutate(pb, c, rng, MUTS3)
    repair(pb, c, rng)
    pb.evaluate(c)
    return c


def run_sa2(pb, args, rng):
    """시작 온도를 수용률로 정하고(나빠지는 이동의 약 80%를 받아들이게), 정체되면 다시 데운다."""
    t0 = time.time()
    cur = from_solution(pb, args.network_dir)
    repair(pb, cur, rng)
    pb.evaluate(cur)
    best = cur.clone()
    pb.evaluate(best)
    ups = [d for d in (neighbor(pb, cur, rng).fit - cur.fit for _ in range(200)) if 0 < d < 1e4]
    temp0 = args.t0 if args.t0 else (sum(ups) / len(ups)) / -math.log(0.8) if ups else 0.003 * cur.fit
    tf = max(args.tf, temp0 / 1000)
    history = [(round(time.time() - t0, 2), round(best.fit, 3))]
    it = since = 0
    heat, heat_t, tau = 0.0, 0.0, 0.03 * args.time
    while True:
        el = time.time() - t0
        if el >= args.time:
            break
        base = temp0 * (tf / temp0) ** (el / args.time)
        temp = max(base, heat * math.exp(-(el - heat_t) / tau))
        c = neighbor(pb, cur, rng)
        d = c.fit - cur.fit
        if d <= 0 or rng.random() < math.exp(-d / temp):
            cur = c
        it += 1
        since += 1
        if cur.fit < best.fit - 1e-9:
            best = cur.clone()
            pb.evaluate(best)
            history.append((round(el, 2), round(best.fit, 3)))
            since = 0
        elif since >= args.restart:                       # 정체: 최선 해로 돌아가 다시 데운다
            cur = best.clone()
            pb.evaluate(cur)
            heat, heat_t = 10 * base, el
            since = 0
    return best, history, it


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cell")
    ap.add_argument("--check", help="저장된 해를 평가만 한다")
    ap.add_argument("--algo", choices=["ga", "memetic", "sa", "sa2", "pex"], default="ga")
    ap.add_argument("--data", help="데이터 폴더 (기본: adaptive_campaign/CELL/data)")
    ap.add_argument("--t0", type=float, default=None, help="SA 시작 온도 (기본: 시작해 비용의 0.3%%)")
    ap.add_argument("--tf", type=float, default=0.5, help="SA 끝 온도")
    ap.add_argument("--restart", type=int, default=3000, help="SA: 이 횟수만큼 개선이 없으면 최선 해로 복귀")
    ap.add_argument("--init", choices=["network", "random"], default="network")
    ap.add_argument("--network-dir", dest="network_dir")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--time", type=float, default=300)
    ap.add_argument("--pop", type=int, default=60)
    ap.add_argument("--elite", type=int, default=4)
    ap.add_argument("--pc", type=float, default=0.5)
    ap.add_argument("--local", type=int, default=30, help="세대마다 지역 탐색 시도 횟수")
    ap.add_argument("--move", type=float, default=1.0)
    args = ap.parse_args()

    data = Path(args.data) if args.data else CAMPAIGN / args.cell / "data"
    sh = campaign_run.make_shim(data, "joint", OUT / "unused.log")
    pb = Problem(load_instance(sh), args.move)

    if args.check:
        ind = from_solution(pb, args.check)
        pb.evaluate(ind)
        print("평가값 %.3f = 구매 %.1f + 운반 %.3f + 전이 %.3f, 부족 %.3f, 기계 %d대" % ((ind.fit,) + ind.parts + (ind.short, len(ind.fleet))))
        return

    if args.init == "network" and not args.network_dir:
        args.network_dir = str(CAMPAIGN / args.cell / "off_solution")
    rng = random.Random(args.seed)
    t0 = time.time()
    runner = {"sa": run_sa, "sa2": run_sa2, "pex": run_pex}.get(args.algo, run_ga)
    best, history, gen = runner(pb, args, rng)
    OUT.mkdir(parents=True, exist_ok=True)
    name = "%s_%s_%s_s%d" % (args.cell, args.algo, args.init, args.seed)
    write_solution(pb, best, OUT / name)
    res = {"cell": args.cell, "algo": args.algo, "init": args.init, "seed": args.seed, "time": args.time, "wall": round(time.time() - t0, 1),
           "best": round(best.fit, 3), "short": best.short, "purchase": best.parts[0], "mhc": round(best.parts[1], 3),
           "transition": round(best.parts[2], 3), "machines": len(best.fleet), "generations": gen,
           "evaluations": pb.n_eval, "lp_solves": pb.n_lp, "history": history}
    (OUT / (name + ".json")).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("%s best %.3f (구매 %.1f, 운반 %.3f, 전이 %.3f, %d대) 세대 %d, 평가 %d, LP %d, 첫 %s 끝 %s" % (
        name, best.fit, best.parts[0], best.parts[1], best.parts[2], len(best.fleet), gen, pb.n_eval, pb.n_lp, history[0], history[-1]))


if __name__ == "__main__":
    main()
