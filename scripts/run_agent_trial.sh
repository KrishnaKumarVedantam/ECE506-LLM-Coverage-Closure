#!/bin/bash
# One or more agent trials, each from a clean, seeded base run.
# Usage (repo root):  scripts/run_agent_trial.sh 1        # one trial, seed 1
#                     scripts/run_agent_trial.sh 2 3 4 5  # several in a row
# Needs ANTHROPIC_API_KEY in the environment. Costs API money on every trial.
set -u
cd "$(dirname "$0")/.."
: "${ANTHROPIC_API_KEY:?set ANTHROPIC_API_KEY first}"
mkdir -p results/agent

for S in "$@"; do
  echo "=== trial seed $S ==="
  # clean slate: generated coverage files, agent memory, last directed test
  rm -f coverage_reports/*.yml coverage_reports/*.png LESSONS.md tb/test_directed.py

  # base run: plain random testbench, default length, this seed
  COCOTB_RANDOM_SEED=$S make SIM=verilator MODULE=tb.tb_fifo > results/agent/base_seed$S.log 2>&1
  BASE_NS=$(grep 'test_fifo_coverage   PASS' results/agent/base_seed$S.log | awk '{print $4}')
  BASE_COV=$(sed -n 3,4p coverage_reports/coverage.yml | tr -d '\n ')
  if [ -z "$BASE_NS" ]; then echo "base run failed, see results/agent/base_seed$S.log"; exit 1; fi
  echo "base: $BASE_COV, ${BASE_NS} ns"

  # agent run: seed and base simulated time go into the run record
  echo "agent running (a few minutes)..."
  COVAGENT_RUN_ID=seed$S COVAGENT_BASE_SIM_NS=$BASE_NS COCOTB_RANDOM_SEED=$S \
    python3 agent/agent.py config.yaml > results/agent/trial_seed$S.log 2>&1
  echo "agent exit code: $?"
  grep -E "Base coverage|Merged coverage|Iterations used|Data failures|Verified bins|runlog:|ERROR|Traceback" \
    results/agent/trial_seed$S.log
done
