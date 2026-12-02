## Random-stimulus baseline

| mode | length_x | runs | bins_min | bins_mean | bins_max | runs_at_36 | mean_wclk_cycles | runs_scoreboard_fail | bins_missed_in_every_run |
|---|---|---|---|---|---|---|---|---|---|
| plain | 1 | 10 | 33 | 33 | 33 | 0 | 970 | 0 | cx_full_empty[(1, 1)], cx_rrst_ren[(0, 1)], cx_wrst_wen[(0, 1)] |
| plain | 5 | 10 | 32 | 32.9 | 33 | 0 | 1571 | 2 | cx_full_empty[(1, 1)], cx_rrst_ren[(0, 1)], cx_wrst_wen[(0, 1)] |
| plain | 10 | 10 | 33 | 33 | 33 | 0 | 2569 | 10 | cx_full_empty[(1, 1)], cx_rrst_ren[(0, 1)], cx_wrst_wen[(0, 1)] |
| plain | 50 | 10 | 33 | 33 | 33 | 0 | 10569 | 10 | cx_full_empty[(1, 1)], cx_rrst_ren[(0, 1)], cx_wrst_wen[(0, 1)] |
| both | 1 | 10 | 34 | 34.9 | 35 | 0 | 1007 | 0 | cx_full_empty[(1, 1)] |
| both | 5 | 10 | 35 | 35 | 35 | 0 | 1811 | 0 | cx_full_empty[(1, 1)] |
| both | 10 | 10 | 35 | 35 | 35 | 0 | 2801 | 0 | cx_full_empty[(1, 1)] |
| both | 50 | 10 | 35 | 35 | 35 | 0 | 10811 | 0 | cx_full_empty[(1, 1)] |
| indep | 1 | 10 | 34 | 34.8 | 35 | 0 | 1010 | 10 | cx_full_empty[(1, 1)] |
| indep | 5 | 10 | 35 | 35 | 35 | 0 | 1803 | 10 | cx_full_empty[(1, 1)] |
| indep | 10 | 10 | 35 | 35 | 35 | 0 | 2818 | 10 | cx_full_empty[(1, 1)] |
| indep | 50 | 10 | 35 | 35.1 | 36 | 1 | 10842 | 10 | none |

## Agent trials

| trials | trials_at_100pct | iterations_min | iterations_mean | iterations_max | wclk_cycles_min | wclk_cycles_mean | wclk_cycles_median | wclk_cycles_max | cost_usd_total | cost_usd_mean | cost_usd_min | cost_usd_max | wall_s_mean | failed_directed_sims | directed_sims |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 10 | 3 | 4.5 | 8 | 1311 | 2154 | 1920 | 3556 | 2.35 | 0.235 | 0.097 | 0.531 | 128.5 | 26 | 36 |

Cycles are write-clock cycles (10 ns). Agent cycles = base run + every directed test the agent started, failed ones included; the agent's own scoreboard test is not counted.
