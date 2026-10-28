# -*- coding: utf-8 -*-
"""작업 대기열을 동시에 최대 2개씩 실행한다 (2026-10-16). 바깥에서 이미 돌고 있는 PID 도 한 자리로 센다.

사용법: python scratchpad/low16_queue.py [EXTERNAL_PID]
로그: Result/adaptive_campaign/low16_queue.log, 각 작업 출력은 low16_queue_<n>.out
"""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "Result" / "adaptive_campaign"
PY = sys.executable
EXT = int(sys.argv[1]) if len(sys.argv) > 1 else None
SLOTS = 2
JOBS = [
    ["scratchpad/low16_seed.py", "3", "2", "1e9", "1e9", "8"],        # 3부품 비공유 seed 2 (시간 상한 없음)
    ["scratchpad/low16_seed.py", "4", "2", "1e9", "1e9", "8"],        # 4부품 비공유 seed 2
    ["scratchpad/low16_prove.py", "L16_p4_T4", "joint", "1e9", "8"],  # 4부품 seed 1 joint 증명
]


def alive(pid):
    if not pid:
        return False
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(h)
    return code.value == 259


def log(msg):
    with open(OUT / "low16_queue.log", "a", encoding="utf-8") as fh:
        fh.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))


def main():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    env = dict(os.environ, PYTHONUTF8="1")
    jobs = list(enumerate(JOBS, 1))
    running = []
    log("queue 시작, 작업 %d개, 바깥 PID %s" % (len(jobs), EXT))
    while jobs or running:
        for n, p in list(running):
            if p.poll() is not None:
                log("작업 %d 끝 (exit %s)" % (n, p.returncode))
                running.remove((n, p))
        while jobs and len(running) + (1 if alive(EXT) else 0) < SLOTS:
            n, args = jobs.pop(0)
            fh = open(OUT / ("low16_queue_%d.out" % n), "a", encoding="utf-8")
            p = subprocess.Popen([PY] + args, cwd=REPO, stdout=fh, stderr=subprocess.STDOUT, env=env)
            running.append((n, p))
            log("작업 %d 시작 PID %d: %s" % (n, p.pid, " ".join(args)))
        time.sleep(20)
    log("queue 끝")


if __name__ == "__main__":
    main()
