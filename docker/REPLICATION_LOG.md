---
venue: ICRA
year: 2023
repo: jdj2261__pytamp
url: https://github.com/jdj2261/pytamp
commit: fc6e5f6
paper: Perturbation-Based Best Arm Identification for Efficient Task Planning with Monte-Carlo Tree Search
languages: Python, Jupyter Notebook
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, docker/run_demo.sh, docker/analyze.py, docker/patch_bench1_paper_init.py
base_image: python:3.8-slim-bookworm
gpu_required: "no"
data: bundled (meshes/URDFs ship with pykin; benchmark scenes are procedural)
demo: "headless MCTS task planning on the paper's benchmarks with 4 child-selection policies (bai_perturb = PBAI, uct, bai_ucb, random) x N seeds via examples/doosan/mcts/benchmark<N>_test.py, then the upstream benchmark1_result_level_2.ipynb (nbconvert --execute) and docker/analyze.py: final max reward (level 1 = task plan, level 2 = motion-feasible plan) per algorithm, plots, [demo] RESULT line"
run_command: "docker build --progress=plain -t osrr/jdj2261__pytamp:demo . && docker run --rm --cpus=3 --name osrr_pytamp -e SEEDS=\"1 2 3 4 5\" -v $PWD/out:/out osrr/jdj2261__pytamp:demo"
result: partial
result_detail: "Benchmark 1 at paper settings (5 seeds x 4 algos, budget 100, paper start scene), upstream notebook executed: final mean level-1 max reward PBAI 5.03 / UCT 10.34 / BAI-UCB 7.87 / Random 6.13 (notebook ref 14.55 / 12.99 / 12.83 / 11.43), level-2 success 1/5, 2/5, 1/5, 1/5, so the paper's PBAI advantage is not reproduced; reduced bench 4 (2 seeds, 10 iters x 10 c): PBAI and Random reach level-2 reward 12.4 in 2/2 seeds, UCT and BAI-UCB in 1/2; reduced bench 2: no level-2 success in 10 iters; bench 3 smoke only (~30 s/iteration)"
fixes: "pykin (not in setup.py) pinned to 1.6.0, which needs Python <3.10 (from collections import Iterable), so Python 3.8; numpy 1.23.5 (benchmark4_test.py np.savez of ragged lists fails on numpy>=1.24); opencv-python-headless instead of opencv-python; benchmark2-4_test.py write to '<repo>/resultsbenchmark<N>/' (missing '/'), so results are collected from both paths; HEAD's Benchmark-1 start scene needs 18 actions > --max_depth 16 (unsolvable), so the paper scene from img/Benchmark1_Init.png and the commented-out code is restored at container runtime (BENCH1_INIT=paper, default)"
image_size: 1.58 GB
build_minutes: 3
work_minutes: 85
date: "2026-12-07"
---

## Summary

pytamp is a pure-Python TAMP library. The ICRA 2023 contribution is a new child-selection rule for MCTS over pick/place task plans: perturbation-based best-arm identification (PBAI, `--algo bai_perturb`). It is compared with UCT, BAI-UCB and random selection on 4 benchmarks with a Doosan arm, plotting max reward against the number of iterations. Level 1 is the symbolic plan. Level 2 adds motion feasibility: when a level-1 plan reaches the goal, IK, Cartesian and RRT* planning are attempted.

A CPU-only, headless Docker image (Python 3.8, pykin 1.6.0) builds in about 3 minutes and runs the upstream benchmark scripts unchanged. It executes the upstream `benchmark1_result_level_2.ipynb` notebook without changes.

Benchmark 1 was run at the paper's settings (5 seeds x 4 algorithms, budget 100) in 17 min on 3 cores. It completed and the notebook executed, but the numbers do not reproduce the paper's ranking:
- Only 1-2 of 5 seeds per algorithm find a goal plan in 100 iterations.
- UCT has the highest mean reward; PBAI has the lowest.
- The upstream notebook's stored outputs show PBAI > UCT > BAI-UCB > Random, with every algorithm succeeding.

Benchmarks 2-4 sweep 10 exploration constants per run. That is 1000 iterations per run, and benchmark 3 takes about 30 s per iteration on this host. So only a reduced run was done for 2 and 4 (2 seeds, 10 iterations per c), and a smoke test for 3. In the small benchmark-4 run, PBAI reached the motion-feasible goal in 2/2 seeds, against 1/2 for UCT and BAI-UCB. Result: **partial**.

## Repository

- `pytamp/search/mcts.py`: the `MCTS` class (level-wise optimisation; `values_for_level_1/2` record the max reward per iteration). `pytamp/utils/sampler.py`: the selection rules (`find_idx_from_bai_perturb`, ...).
- `pytamp/benchmark/benchmark{1..4}.py`: the scenes.
  - Benchmark 1: stack boxes A-F in order on a red tray.
  - Benchmark 2: bottles on shelves.
  - Benchmark 3: a serving/pouring table.
  - Benchmark 4: Tower of Hanoi with 3 disks.
- `pytamp/action`: pick and place. `pytamp/planners`: RRT*, Cartesian.
- Kinematics, meshes and collision checking come from **pykin** (PyPI). pykin is not listed in `setup.py`.
- `scripts/run_benchmark<N>.sh`: loops of `python3 -m examples.doosan.mcts.benchmark<N>_test --budgets 100 --max_depth {16|14} --algo <a> --seed <s>`, 5 at a time.
- `results/benchmark<N>/benchmark<N>_result_level_2.ipynb` and `results/plot_result_level_2.py`: load the `.npy` files of seeds 1..5 (or 1..10), average them, pick the best c, and plot. Committed outputs are only text for benchmark 1: final level-1 mean 14.55 (Perturb), 12.99 (UCT), 12.83 (BAI-UCB), 11.43 (Random). The other notebooks hold only figures.
- Run cost:
  - Benchmark 1 uses one c value (100 iterations per run).
  - Benchmarks 2-4 loop over `c_list = 10**linspace(-2,2,10)`, i.e. 10 x budget iterations per run.
- The clone is shallow (HEAD fc6e5f6, 2025-01). The full history shows that the result notebooks date from commit 982b11a (2022-09-25). Algorithm code changes since Jan 2023 (af22a39) are formatting only.

## Steps

1. **First image**, on python:3.10-slim: `ImportError: cannot import name 'Iterable' from 'collections'` inside pykin 1.6.0 (the last release, Jan 2023). Switched to **python:3.8-slim-bookworm**.
2. **Pins.** numpy 1.23.5, matplotlib 3.7.5, scipy 1.10.1, networkx 3.1, trimesh[easy] 3.23.5, python-fcl 0.7.0.5, pygraphviz 1.11 (with apt graphviz-dev), opencv-python-headless 4.8.1.78, natsort 8.4.0, pykin 1.6.0, nbconvert 7.16.4, ipykernel 6.29.5. Then `pip install --no-deps -e .`.
3. **Smoke test** (all 4 benchmarks, budget 3, PBAI and UCT, 1 seed):
   - Benchmark 1 takes about 2.5 s per iteration.
   - Benchmark 4 with PBAI crashed in `np.savez`: `ValueError: setting an array element with a sequence ... inhomogeneous shape`. These are ragged per-step lists, which numpy >= 1.24 rejects. Fixed by pinning numpy 1.23.5.
   - Benchmark 2-4 results are written to `/pytamp/resultsbenchmark<N>/...` because of an upstream missing `/`. `run_demo.sh` collects from both paths.
   - Benchmark 3 is slow: about 25 iterations in 12 min, because every level-1 success triggers RRT* planning. A full run (1000 iterations) would take many hours.
4. **`docker/run_demo.sh`.** It builds the job list (benchmark x algorithm x seed) with the same arguments as `scripts/run_benchmark<N>.sh` and runs them with `xargs -P $JOBS` (3). It copies the `.npy` files to `/out`. If seeds are 1..5, budget is 100 and all 4 algorithms are selected, it executes the upstream notebook unchanged with `jupyter nbconvert --execute`. Then it runs `docker/analyze.py`, which uses the notebook's aggregation: inf -> 0 for level 2, mean over seeds, best c by final mean. It also reports the level-2 success rate, writes plots and `summary.txt`, and prints `[demo] RESULT: PASS|FAIL`. PASS means every run produced its result file and the level-1 values are finite.
5. **Run A: benchmark 1 at HEAD**, 5 seeds x 4 algorithms, budget 100. Took 1130 s (load 8.8 to 11.3). The notebook executed. The level-1 final mean was negative for every algorithm (-8 to -11), and no seed ever reached the goal.
   - Analysis: HEAD's start scene (since 982b11a) has D on C, E on B and F on A. Reaching the goal (A..F stacked on the tray) needs D, E and F moved twice and A, B, C once, which is 18 pick/place actions. `--max_depth 16` counts one level per action, so the goal is unreachable.
   - The paper's figure `img/Benchmark1_Init.png` shows A, B, C, D on the table with an E-F stack on D. That layout is the commented-out block in `benchmark1.py` and needs exactly 16 actions.
   - Added `docker/patch_bench1_paper_init.py`. At container start (default `BENCH1_INIT=paper`) it rewrites the image's copy of `benchmark1.py` to that scene. `BENCH1_INIT=head` keeps HEAD's scene.
6. **Run B: benchmarks 2 and 4, reduced**: 2 seeds x 4 algorithms, `BUDGETS=10`, i.e. 10 c values x 10 iterations = 100 iterations per run. Took 1025 s (load 2.97 at the end). PASS.
7. **Run C: benchmark 1 with the paper scene**, 5 seeds x 4 algorithms, budget 100. Took 1018 s (load 2.7 before, 6.2 after). The upstream notebook executed. PASS.

The containers were always run with `--cpus=3` and the pool limited to 3 workers. CPU only, because the GPU was not needed. Peak memory was about 4 GB.

## Result

Run C (benchmark 1, paper settings, upstream notebook executed; the notebook prints the same level-1 numbers):

```
[patch] benchmark1: paper initial scene (A,B,C,D on table; E on D; F on E)
[demo] 20 runs, 3 in parallel; benches=[1] algos=[bai_perturb uct bai_ucb random] seeds=[1 2 3 4 5] budgets=100
[demo] runs finished in 1014 s
[demo] executed upstream notebook for benchmark 1
[analyze] bench=1 algo=bai_perturb  seeds=5 iters=100 level1_final_mean=  5.025 level2_final_mean=  3.367 (std 6.734) level2_success= 20.0%  [notebook ref level1=14.545]
[analyze] bench=1 algo=uct          seeds=5 iters=100 level1_final_mean= 10.340 level2_final_mean=  6.734 (std 8.247) level2_success= 40.0%  [notebook ref level1=12.994]
[analyze] bench=1 algo=bai_ucb      seeds=5 iters=100 level1_final_mean=  7.871 level2_final_mean=  3.368 (std 6.737) level2_success= 20.0%  [notebook ref level1=12.828]
[analyze] bench=1 algo=random       seeds=5 iters=100 level1_final_mean=  6.126 level2_final_mean=  3.364 (std 6.727) level2_success= 20.0%  [notebook ref level1=11.426]
[demo] RESULT: PASS
```

The committed notebook's level-2 plot shows final rewards of about 13.5 for Perturb, 10 for UCT, 10 for BAI-UCB and 6.7 for Random.

Run B (reduced: 2 seeds, 10 iterations per c, best c per algorithm):

```
[analyze] bench=2 algo=bai_perturb  level1_final_mean= -0.317 level2_final_mean=  0.000 level2_success=  0.0%
[analyze] bench=2 algo=uct          level1_final_mean=  1.233 level2_final_mean=  0.000 level2_success=  0.0%
[analyze] bench=2 algo=bai_ucb      level1_final_mean= -0.881 level2_final_mean=  0.000 level2_success=  0.0%
[analyze] bench=2 algo=random       level1_final_mean=  2.850 level2_final_mean=  0.000 level2_success=  0.0%
[analyze] bench=4 algo=bai_perturb  level1_final_mean= 12.000 level2_final_mean= 12.421 (std 0.026) level2_success=100.0%
[analyze] bench=4 algo=uct          level1_final_mean=  4.795 level2_final_mean=  6.233 (std 6.233) level2_success= 50.0%
[analyze] bench=4 algo=bai_ucb      level1_final_mean=  4.795 level2_final_mean=  6.228 (std 6.228) level2_success= 50.0%
[analyze] bench=4 algo=random       level1_final_mean= 12.000 level2_final_mean= 12.424 (std 0.028) level2_success=100.0%
[demo] RESULT: PASS
```

Comparison with the paper and notebooks:
- **Benchmark 1:** the pipeline reproduces the experiment format (max-reward-vs-iteration curves per algorithm), but not the ranking or the levels. With 5 seeds, success is 1-2 seeds per algorithm in 100 iterations, so the means are dominated by which seeds succeed.
- **Benchmark 4:** PBAI reached the goal fastest (within 3 iterations of the best c) and Random also got there. This roughly matches the committed figure, where Perturb and Random are the only ones above 0 (on a different reward scale, about 0.14, so the reward definition changed after those figures).
- **Benchmark 2:** 10 iterations per c is too few. The committed figure only shows level-2 successes after about 40-60 trials.

Outputs (scratch): `/data/ecervera/replication_scratch/jdj2261__pytamp/runC/` (executed notebook, plots, logs), `.../runB/`, `.../runA/` (HEAD scene).

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/jdj2261__pytamp.git
cd jdj2261__pytamp
docker build --progress=plain -t osrr/jdj2261__pytamp:demo .
# Benchmark 1 at paper settings (~17 min on 3 cores), executes the upstream notebook:
docker run --rm --cpus=3 --name osrr_pytamp -e SEEDS="1 2 3 4 5" -v $PWD/out:/out osrr/jdj2261__pytamp:demo
# Reduced benchmarks 2 and 4 (~17 min):
docker run --rm --cpus=3 --name osrr_pytamp -e BENCHES="2 4" -e SEEDS="1 2" -e BUDGETS=10 -v $PWD/out24:/out osrr/jdj2261__pytamp:demo
# Benchmark 1 with the unmodified HEAD start scene (goal unreachable at max_depth 16):
docker run --rm --cpus=3 --name osrr_pytamp -e BENCH1_INIT=head -e SEEDS="1 2 3 4 5" -v $PWD/outhead:/out osrr/jdj2261__pytamp:demo
```

Results are written to `out/`: `summary.txt`, `benchmark<N>_level{1,2}.png`, `benchmark<N>_result/*.npy`, `benchmark1_result_level_2.executed.ipynb`, and `logs/`.

## Limitations / notes

- **Benchmark 1 numbers do not match the paper's.** The likely causes are:
  - The released code differs from what produced the figures: the start scene was changed at the same commit that added the notebooks, and the reward scale for benchmark 4 differs.
  - Seed-to-seed variance is high with only 5 seeds. All four policies fail in most seeds within 100 iterations.
  - Collision and sampling behaviour may differ with today's trimesh/fcl versions. Exact versions from 2022 are unknown, and there is no requirements file.
- **Upstream bug:** HEAD's benchmark-1 scene is unsolvable at the scripted `--max_depth 16`. The fix is a runtime patch inside the container only; tracked files are untouched.
- **Scale:** benchmarks 2-4 were not run at paper scale (5-10 seeds x 1000 iterations per run). Benchmark 3 at about 30 s per iteration would take days on 3 cores. Only a budget-3 smoke test was run for it, and it was stopped after about 12 min with no result file.
- The upstream notebooks for benchmarks 2-4 hard-code 10 seeds and budget 100, so they were not executed; `docker/analyze.py` applies the same aggregation instead.
- Host load average during runs was 3-11, from other jobs.
