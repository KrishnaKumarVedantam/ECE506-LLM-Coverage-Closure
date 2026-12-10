# ECE506-LLM-Coverage-Closure

ECE 506 course project, Fall 2026 (Dr. Xiaoyu Song).
Venkata Krishna Kumar Vedantam, vedantam@pdx.edu

## What this project is

An LLM-driven coverage closure agent, measured against a random-stimulus baseline on an 8-bit, 256-entry asynchronous FIFO with 36 functional-coverage bins.

The agent runs a cocotb testbench on the RTL in Verilator, reads the real coverage report, picks one uncovered bin, asks Claude Sonnet 4.6 to write a directed test for it, runs that test and merges the coverage. This project compares it with seeded random stimulus on the same simulator and coverage model, and measures what it costs.

- Final report: [docs/ECE506_Final_Report.pdf](docs/ECE506_Final_Report.pdf)
- Proposal: [docs/ECE506_Proposal_Vedantam.pdf](docs/ECE506_Proposal_Vedantam.pdf)
- Recording link : https://drive.google.com/drive/u/0/folders/1QtyuMJZJGpvJ1GF4dU2gPi9YYpFJ3BfH

## Results

The existing random testbench covers 33 of 36 bins. The three missed bins are `cx_full_empty[(1,1)]`, `cx_rrst_ren[(0,1)]` and `cx_wrst_wen[(0,1)]`.

| Stimulus | Bins covered (of 36) | Mean simulated write-clock cycles |
|---|---|---|
| Plain random, 1 to 50 times base length (40 runs) | never above 33 | 970 to 10,569 |
| Random with resets on both domains (40 runs) | never above 35 | 1,007 to 10,811 |
| Random with a reset on one domain (40 runs) | 35 in most runs, 36 in one | 1,010 to 10,842 |
| Agent, 10 trials | 36 in all 10 | 2,154 (1,311 to 3,556) |

The single random run that reached 36 had 2,760 scoreboard errors in 3,012 checks, so it does not count as a success. The agent costs $0.097 to $0.531 per trial ($0.235 on average, $2.35 for all 10) and about 128 seconds of wall time on average. Reaching a bin does not show the stimulus was correct: the agent's tests are not checked by the passive scoreboard monitor. The report covers this and the other limits.

## Starting point and what is new

This repo starts from a copy of my own earlier project, AMBU-CovAgent (github.com/KrishnaKumarVedantam/AMBU-CovAgent, arXiv 2610.21570), cut down to the async FIFO. The agent loop, prompts, RTL, coverage model and passive scoreboard come from that repo. New for ECE 506:

- `LEN_SCALE` and `RAND_RST` testbench settings, and the 120-run random baseline sweep
- run logging in the agent (`agent/runlog.py`): simulated cycles, tokens, cost and wall time
- 10 seeded agent trials with their logs
- analysis script, summary tables and the coverage-vs-cycles figure
- config fix: FIFO depth 16 to 256, to match the RTL

## How to run

Open the repo in GitHub Codespaces. The `.devcontainer` builds Verilator 5.048 and installs the pinned Python packages on first launch, which takes several minutes.

Base random testbench (no API key needed):

```bash
make SIM=verilator MODULE=tb.tb_fifo
```

One random run. `RAND_RST` is `0` for plain, `both` for resets on both domains, `1` for a reset on one domain:

```bash
COCOTB_RANDOM_SEED=1 LEN_SCALE=10 RAND_RST=0 make SIM=verilator MODULE=tb.tb_fifo
```

The full 120-run random sweep (no API key needed). It writes `results/baseline/baseline_runs.csv`. Options: `--seeds`, `--scales`, `--modes`, `--out`.

```bash
python3 scripts/run_baseline.py
```

Agent trials. Each one starts from a clean seeded base run, needs `ANTHROPIC_API_KEY` in the environment and costs API money:

```bash
scripts/run_agent_trial.sh 1
scripts/run_agent_trial.sh 2 3 4 5
```

The agent loop on its own:

```bash
rm -f LESSONS.md
python3 agent/agent.py config.yaml
```

Summary tables and the figure (add `--with-indep` to draw the one-domain-reset mode too). They are written to `results/summary/`:

```bash
python3 scripts/analyze.py
```

## Layout

```
rtl/         async FIFO RTL (SystemVerilog)
tb/          cocotb testbench, coverage model, scoreboards
agent/       coverage closure agent and run logger
framework/   shared coverage and scoreboard base classes
scripts/     baseline sweep, agent trial runner, analysis
results/     baseline/ (120 runs), agent/ (10 trials: CSVs and logs), summary/ (tables and figure)
docs/        proposal and final report
config.yaml  design settings (depth 256)
```

## Tools

Verilator 5.048, cocotb 2.0.1, cocotb-coverage 2.0, Python 3.11, Claude API (claude-sonnet-4-6, temperature 0). Python packages are pinned in `requirements.txt`.

## Credits

The async FIFO RTL, testbench and agent are my own work. cocotb, cocotb-coverage and Verilator are open-source tools. License: BSD 3-Clause (see LICENSE).
