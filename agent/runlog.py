"""
agent/runlog.py
ECE 506 addition: per-run logging for the coverage closure agent.

Records, for each agent run:
  - simulated time of every simulation the agent starts (parsed from the
    cocotb summary table), counting failed iterations too
  - wall time
  - API tokens (input, output, cache read, cache write) and the dollar cost
  - merged coverage after each iteration

Nothing here changes what the agent does. If logging fails it only prints a note.
"""
import csv
import os
import re
import time

# USD per million tokens. Input and output are the list prices for Sonnet 4.6.
# Cache rates use the usual multipliers (read 0.1x, 5-minute write 1.25x).
# Check these against the current Anthropic price list before quoting costs.
PRICE_PER_M = {"input": 3.00, "output": 15.00, "cache_read": 0.30, "cache_write": 3.75}

WCLK_PERIOD_NS = 10  # write clock period in tb_fifo.py; used to convert ns to wclk cycles

# Last row of the cocotb summary, for example:
# ** TESTS=1 PASS=1 FAIL=0 SKIP=0                  3000.00          0.07      42857.14  **
_TOTAL_ROW = re.compile(
    r"^\s*\*\*\s+TESTS=\d+\s+PASS=\d+\s+FAIL=\d+\s+SKIP=\d+\s+"
    r"([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+\*\*", re.M)


def parse_sim_time_ns(text):
    """Total simulated time in ns from a cocotb run's output. 0.0 if not found."""
    if not text:
        return 0.0
    m = _TOTAL_ROW.search(text)
    return float(m.group(1)) if m else 0.0


class RunLog:
    def __init__(self, out_dir, run_id=None, base_sim_ns=None):
        self.out_dir = out_dir
        os.makedirs(out_dir, exist_ok=True)
        self.run_id = run_id or os.environ.get("COVAGENT_RUN_ID") or time.strftime("run_%Y%m%d_%H%M%S")
        # simulated time of the base random run this agent run builds on
        if base_sim_ns is None:
            try:
                base_sim_ns = float(os.environ.get("COVAGENT_BASE_SIM_NS", "0"))
            except ValueError:
                base_sim_ns = 0.0
        self.base_sim_ns = base_sim_ns
        self.t_start = time.time()
        self.tok = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
        self.api_calls = 0
        self.directed_sim_ns = 0.0
        self.directed_sims = 0
        self.directed_fail = 0
        self.scoreboard_sim_ns = 0.0
        self.iters = []  # (iteration, cumulative_sim_ns, merged_pct)

    def add_usage(self, usage):
        """usage = resp.usage from the Anthropic API."""
        try:
            self.api_calls += 1
            self.tok["input"] += int(getattr(usage, "input_tokens", 0) or 0)
            self.tok["output"] += int(getattr(usage, "output_tokens", 0) or 0)
            self.tok["cache_read"] += int(getattr(usage, "cache_read_input_tokens", 0) or 0)
            self.tok["cache_write"] += int(getattr(usage, "cache_creation_input_tokens", 0) or 0)
        except Exception as e:
            print(f"  runlog: could not read token usage ({e})")

    def add_sim(self, kind, ok, sim_text):
        """kind = 'directed' or 'scoreboard'. Failed sims count too."""
        ns = parse_sim_time_ns(sim_text)
        if kind == "directed":
            self.directed_sim_ns += ns
            self.directed_sims += 1
            if not ok:
                self.directed_fail += 1
        else:
            self.scoreboard_sim_ns += ns

    def cost_usd(self):
        return sum(self.tok[k] * PRICE_PER_M[k] for k in self.tok) / 1e6

    def mark_iteration(self, iteration, merged_pct):
        self.iters.append((iteration, self.base_sim_ns + self.directed_sim_ns, merged_pct))

    def finish(self, final_pct, iterations_used, base_pct):
        total_ns = self.base_sim_ns + self.directed_sim_ns
        row = {
            "run_id": self.run_id,
            "base_pct": round(base_pct, 2),
            "final_pct": round(final_pct, 2),
            "iterations": iterations_used,
            "api_calls": self.api_calls,
            "directed_sims": self.directed_sims,
            "directed_sims_failed": self.directed_fail,
            "base_sim_ns": self.base_sim_ns,
            "directed_sim_ns": self.directed_sim_ns,
            "total_sim_ns": total_ns,
            "total_wclk_cycles": round(total_ns / WCLK_PERIOD_NS),
            "scoreboard_sim_ns": self.scoreboard_sim_ns,
            "wall_s": round(time.time() - self.t_start, 1),
            "tokens_in": self.tok["input"],
            "tokens_out": self.tok["output"],
            "tokens_cache_read": self.tok["cache_read"],
            "tokens_cache_write": self.tok["cache_write"],
            "cost_usd": round(self.cost_usd(), 4),
        }
        _append(os.path.join(self.out_dir, "agent_runs.csv"), row)
        for it, cum_ns, pct in self.iters:
            _append(os.path.join(self.out_dir, "agent_iters.csv"), {
                "run_id": self.run_id, "iteration": it,
                "cum_sim_ns": cum_ns, "cum_wclk_cycles": round(cum_ns / WCLK_PERIOD_NS),
                "merged_pct": round(pct, 2)})
        print(f"  runlog: wrote {self.run_id} to {self.out_dir}/agent_runs.csv "
              f"(cost ${row['cost_usd']:.3f}, {row['total_wclk_cycles']} wclk cycles)")


def _append(path, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)
