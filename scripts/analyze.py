#!/usr/bin/env python3
"""Summary tables and the coverage-vs-cycles figure for the ECE 506 report.
Reads results/baseline/baseline_runs.csv, results/agent/agent_runs.csv,
results/agent/agent_iters.csv. Writes results/summary/.
Usage: python3 scripts/analyze.py   (add --with-indep to draw the one-domain-reset mode)
"""
import argparse, csv, statistics as st
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
BASE_CSV = ROOT / "results" / "baseline" / "baseline_runs.csv"
AGENT_CSV = ROOT / "results" / "agent" / "agent_runs.csv"
ITERS_CSV = ROOT / "results" / "agent" / "agent_iters.csv"
OUT = ROOT / "results" / "summary"

WCLK_NS = 10
TOTAL_BINS = 36
MODES = ["plain", "both", "indep"]
NAME = {"plain": "Random, plain",
        "both": "Random + resets on both domains",
        "indep": "Random + reset on one domain (coverage only)"}
COLOR = {"agent": "#257de0", "plain": "#f47230", "both": "#00b894", "indep": "#f2a600"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def short(bins):
    return ", ".join(b.replace("top.", "") for b in sorted(bins)) or "none"


def baseline_table(rows):
    out = []
    for mode in MODES:
        for scale in sorted({int(r["scale"]) for r in rows if r["mode"] == mode}):
            g = [r for r in rows if r["mode"] == mode and int(r["scale"]) == scale]
            cov = [int(r["covered"]) for r in g]
            cyc = [float(r["sim_ns"]) / WCLK_NS for r in g]
            miss = [set(x for x in r["missing"].split(";") if x) for r in g]
            never = set.intersection(*miss) if miss else set()
            out.append({
                "mode": mode, "length_x": scale, "runs": len(g),
                "bins_min": min(cov), "bins_mean": round(st.mean(cov), 2), "bins_max": max(cov),
                "runs_at_36": sum(1 for c in cov if c == TOTAL_BINS),
                "mean_wclk_cycles": round(st.mean(cyc)),
                "runs_scoreboard_fail": sum(1 for r in g if int(r["sb_errors"]) != 0),
                "bins_missed_in_every_run": short(never)})
    return out


def agent_table(rows):
    def col(k): return [float(r[k]) for r in rows]
    cyc, cost, its, wall = col("total_wclk_cycles"), col("cost_usd"), col("iterations"), col("wall_s")
    fin = [float(r["final_pct"]) for r in rows]
    return [{
        "trials": len(rows),
        "trials_at_100pct": sum(1 for p in fin if p >= 99.99),
        "iterations_min": int(min(its)), "iterations_mean": round(st.mean(its), 1), "iterations_max": int(max(its)),
        "wclk_cycles_min": round(min(cyc)), "wclk_cycles_mean": round(st.mean(cyc)),
        "wclk_cycles_median": round(st.median(cyc)), "wclk_cycles_max": round(max(cyc)),
        "cost_usd_total": round(sum(cost), 2), "cost_usd_mean": round(st.mean(cost), 3),
        "cost_usd_min": round(min(cost), 3), "cost_usd_max": round(max(cost), 3),
        "wall_s_mean": round(st.mean(wall), 1),
        "failed_directed_sims": int(sum(float(r["directed_sims_failed"]) for r in rows)),
        "directed_sims": int(sum(float(r["directed_sims"]) for r in rows))}]


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def md_table(rows):
    keys = list(rows[0].keys())
    lines = ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    for r in rows:
        lines.append("| " + " | ".join(str(r[k]) for k in keys) + " |")
    return "\n".join(lines)


def figure(brows, arows, irows, with_indep, path):
    modes = ["plain", "both"] + (["indep"] if with_indep else [])
    fig, ax = plt.subplots(figsize=(9, 5.4), dpi=200)
    ax.set_facecolor("white")
    fig.patch.set_facecolor("white")

    by_run = defaultdict(list)
    for r in irows:
        by_run[r["run_id"]].append((float(r["cum_wclk_cycles"]),
                                    round(float(r["merged_pct"]) / 100 * TOTAL_BINS)))
    for pts in by_run.values():
        pts.sort()
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=COLOR["agent"],
                lw=1.5, alpha=0.30, drawstyle="steps-post", zorder=2)
    fx = [float(r["total_wclk_cycles"]) for r in arows]
    fy = [round(float(r["final_pct"]) / 100 * TOTAL_BINS) for r in arows]
    ax.plot(fx, fy, "o", color=COLOR["agent"], ms=8, mec="white", mew=2, ls="none", zorder=5,
            label="Agent, one marker per trial (final result)")

    for mode in modes:
        scales = sorted({int(r["scale"]) for r in brows if r["mode"] == mode})
        xs, ys, lo, hi = [], [], [], []
        for s in scales:
            g = [r for r in brows if r["mode"] == mode and int(r["scale"]) == s]
            cov = [int(r["covered"]) for r in g]
            xs.append(st.mean(float(r["sim_ns"]) / WCLK_NS for r in g))
            ys.append(st.mean(cov))
            lo.append(min(cov))
            hi.append(max(cov))
        ax.errorbar(xs, ys, yerr=[[y - l for y, l in zip(ys, lo)], [h - y for y, h in zip(ys, hi)]],
                    color=COLOR[mode], lw=2, elinewidth=1.5, capsize=0, marker="o", ms=8,
                    mec="white", mew=2, ls="--" if mode == "indep" else "-", zorder=4,
                    label=NAME[mode] + ", mean of 10 seeds (bars: min to max)")
        ax.annotate(NAME[mode].replace(" (coverage only)", ""), (xs[-1], ys[-1]),
                    xytext=(10, 8 if mode != "plain" else -16), textcoords="offset points",
                    color=INK, fontsize=9, ha="right")

    ax.axhline(TOTAL_BINS, color=INK2, lw=1, ls=":", zorder=1)
    ax.text(ax.get_xlim()[1], TOTAL_BINS + 0.08, "36/36 goal", color=INK2, fontsize=9, ha="right", va="bottom")
    ax.text(max(fx) + 400, TOTAL_BINS - 0.55,
            f"Agent: {sum(1 for y in fy if y == TOTAL_BINS)} of {len(fy)} trials reach 36/36",
            color=INK, fontsize=9, ha="left")

    ax.set_ylim(31.8, 36.7)
    ax.set_yticks(range(32, 37))
    ax.set_xlim(left=0)
    ax.set_xlabel("Simulated write-clock cycles (10 ns each)", color=INK2)
    ax.set_ylabel("Bins covered (of 36)", color=INK2)
    ax.grid(axis="y", color=GRID, lw=1, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, fontsize=8.5,
              labelcolor=INK, ncol=1)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-indep", action="store_true")
    a = ap.parse_args()
    brows, arows, irows = read(BASE_CSV), read(AGENT_CSV), read(ITERS_CSV)
    OUT.mkdir(parents=True, exist_ok=True)
    bt, at = baseline_table(brows), agent_table(arows)
    write_csv(OUT / "summary_baseline.csv", bt)
    write_csv(OUT / "summary_agent.csv", at)
    notes = ("Cycles are write-clock cycles (10 ns). Agent cycles = base run + every directed test the agent "
             "started, failed ones included; the agent's own scoreboard test is not counted.")
    md = ("## Random-stimulus baseline\n\n" + md_table(bt) + "\n\n## Agent trials\n\n"
          + md_table(at) + "\n\n" + notes + "\n")
    (OUT / "summary.md").write_text(md)
    figure(brows, arows, irows, a.with_indep, OUT / "coverage_vs_cycles.png")
    print(md)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
