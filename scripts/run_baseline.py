#!/usr/bin/env python3
"""Random-stimulus baseline sweep (no LLM).

Runs the FIFO testbench for every combination of mode x length x seed and
records one CSV row per run: coverage, simulated time, scoreboard result,
and which bins were missed.

Modes:
  plain  random traffic only (what the testbench always did)
  both   random traffic + random resets, w_rst_n and r_rst_n pulsed together
  indep  random traffic + random resets, each domain reset on its own
         (coverage only: the scoreboard is expected to fail in this mode)

Usage (from the repo root):
  python3 scripts/run_baseline.py
  python3 scripts/run_baseline.py --seeds 3 --scales 1,5 --modes plain,both
"""
import argparse, csv, os, re, subprocess, sys, time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
COV_YML = ROOT / "coverage_reports" / "coverage.yml"
MODE_ENV = {"plain": None, "both": "both", "indep": "1"}
FIELDS = ["mode", "scale", "seed", "status", "covered", "total", "sim_ns",
          "wall_s", "sb_checks", "sb_errors", "missing"]

RE_RESULT = re.compile(r"test_fifo_coverage\s+(PASS|FAIL)\s+([\d.]+)")
RE_SB_OK = re.compile(r"SCOREBOARD PASS:\s+(\d+)\s+checks")
RE_SB_BAD = re.compile(r"SCOREBOARD FAIL:\s+(\d+)\s+errors in\s+(\d+)\s+checks")


def parse_log(log):
    m = RE_RESULT.search(log)
    status, sim_ns = (m.group(1), float(m.group(2))) if m else ("NORESULT", -1.0)
    sb_checks = sb_errors = -1
    m = RE_SB_OK.search(log)
    if m:
        sb_checks, sb_errors = int(m.group(1)), 0
    else:
        m = RE_SB_BAD.search(log)
        if m:
            sb_errors, sb_checks = int(m.group(1)), int(m.group(2))
    return status, sim_ns, sb_checks, sb_errors


def parse_coverage(path):
    """Return (covered, total, [missing bins]) from coverage.yml, or None."""
    if not path.exists():
        return None
    d = yaml.safe_load(open(path))
    top = d["top"]
    missing = []
    for k, v in d.items():
        if isinstance(v, dict) and "bins:_hits" in v:
            for b, c in v["bins:_hits"].items():
                if c == 0:
                    missing.append(f"{k}[{b}]")
    return int(top["coverage"]), int(top["size"]), sorted(missing)


def one_run(mode, scale, seed):
    env = dict(os.environ, COCOTB_RANDOM_SEED=str(seed), LEN_SCALE=str(scale))
    env.pop("RAND_RST", None)
    if MODE_ENV[mode] is not None:
        env["RAND_RST"] = MODE_ENV[mode]
    if COV_YML.exists():
        COV_YML.unlink()          # never read a stale file from an earlier run
    t0 = time.time()
    p = subprocess.run(["make", "SIM=verilator", "MODULE=tb.tb_fifo"],
                       cwd=ROOT, env=env, capture_output=True, text=True)
    wall = time.time() - t0
    status, sim_ns, sb_checks, sb_errors = parse_log(p.stdout + p.stderr)
    cov = parse_coverage(COV_YML)
    covered, total, missing = cov if cov else (-1, -1, ["NO_COVERAGE_FILE"])
    return {"mode": mode, "scale": scale, "seed": seed, "status": status,
            "covered": covered, "total": total, "sim_ns": sim_ns,
            "wall_s": round(wall, 2), "sb_checks": sb_checks,
            "sb_errors": sb_errors, "missing": ";".join(missing)}


def summarize(rows):
    print("\nmode   scale  runs  covered min/mean/max   sb-fail runs  mean sim_ns")
    keys = sorted({(r["mode"], r["scale"]) for r in rows},
                  key=lambda k: (list(MODE_ENV).index(k[0]), k[1]))
    for mode, scale in keys:
        g = [r for r in rows if r["mode"] == mode and r["scale"] == scale]
        cv = [r["covered"] for r in g]
        bad = sum(1 for r in g if r["sb_errors"] != 0)
        print(f"{mode:<6} {scale:>5} {len(g):>5}  "
              f"{min(cv):>3}/{sum(cv)/len(cv):>5.1f}/{max(cv):>3}"
              f"          {bad:>7}      {sum(r['sim_ns'] for r in g)/len(g):>10.0f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10, help="seeds 1..N")
    ap.add_argument("--scales", default="1,5,10,50")
    ap.add_argument("--modes", default="plain,both,indep")
    ap.add_argument("--out", default=str(ROOT / "results" / "baseline" / "baseline_runs.csv"))
    a = ap.parse_args()
    scales = [int(x) for x in a.scales.split(",")]
    modes = a.modes.split(",")
    for m in modes:
        if m not in MODE_ENV:
            sys.exit(f"unknown mode {m}")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows, total = [], len(modes) * len(scales) * a.seeds
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        n = 0
        for mode in modes:
            for scale in scales:
                for seed in range(1, a.seeds + 1):
                    n += 1
                    r = one_run(mode, scale, seed)
                    rows.append(r)
                    w.writerow(r); f.flush()
                    print(f"[{n}/{total}] {mode} x{scale} seed {seed}: "
                          f"{r['covered']}/{r['total']} {r['status']} sb_err={r['sb_errors']}")
    summarize(rows)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
