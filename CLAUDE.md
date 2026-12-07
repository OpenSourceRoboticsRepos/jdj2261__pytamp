# CLAUDE.md

## What this is

`pytamp` is a pure-Python robot task-and-motion-planning (TAMP) library by Daejong Jin. It is the code for the ICRA 2023 paper
"Perturbation-Based Best Arm Identification for Efficient Task Planning with Monte-Carlo Tree Search".
MCTS searches over symbolic pick/place actions (level 1). When it finds a successful action sequence, it checks motion
feasibility with IK and RRT* (level 2). The paper's contribution is the child-selection policy `bai_perturb`
(perturbation-based best-arm identification). It is compared against `uct`, `bai_ucb` and `random` on 4 benchmarks
with a Doosan arm: (1) stacking 6 boxes, (2) bottles on shelves/bins, (3) a pouring/serving table, (4) Tower of Hanoi with 3 disks.
Kinematics, meshes and collision checking come from `pykin` (PyPI, a separate package that is not listed in setup.py), plus trimesh and python-fcl.

## Build / install

- `pip install -e .` plus `pykin==1.6.0`. pykin 1.6.0 uses `from collections import Iterable`, so it needs **Python <= 3.9**.
- pygraphviz needs `graphviz graphviz-dev` (apt). It is only used to draw the tree in debug mode.

## Run

- `scripts/run_benchmark<N>.sh` calls `python3 -m examples.doosan.mcts.benchmark<N>_test --budgets 100 --max_depth {16|14} --algo <algo> --seed <s> --debug_mode false` (bench 1 adds `--box_number 6`; bench 4 adds `--disk_number 3`). Run it from the repo root.
- Each run saves `results/benchmark<N>/benchmark<N>_result/benchmark<N>_test_algo(<algo>)_budget(<B>)_seed(<s>)_<k>.npy`. The file holds per-iteration `level_1_values` and `level_2_values` (the max reward found so far), plus joint paths.
- `results/benchmark<N>/benchmark<N>_result_level_2.ipynb` and `results/plot_result_level_2.py` average those values over seeds 1..5 (or 1..10) and plot max reward vs. iteration for each algorithm.
- Cost: about 2-3 s per MCTS iteration on one core, so a budget-100 run takes minutes.

## Architecture

- `pytamp/search/mcts.py`: the `MCTS` class (`do_planning`, `_level_wise_1_optimize`, `_level_wise_2_optimize`, `_sample_child_node`).
- `pytamp/utils/sampler.py`: the selection rules (`find_idx_from_bai_perturb`, UCT, BAI-UCB, random, greedy).
- `pytamp/action/` (pick, place, stack/pour), `pytamp/scene/` (Scene, SceneManager, logical states), `pytamp/benchmark/` (Benchmark1-4 scenes).
- `pytamp/planners/`: RRT*, PRM*, Cartesian planners used at level 2.

## Docker (replication)

- `Dockerfile`: python:3.8-slim-bookworm, with pinned numpy 1.24.4, matplotlib 3.7.5, trimesh 3.23.5, python-fcl 0.7.0.5, pygraphviz 1.11, pykin 1.6.0, opencv-python-headless, and nbconvert. It is headless (`MPLBACKEND=Agg`).
- `docker/run_demo.sh` (the default CMD) runs every (benchmark, algorithm, seed) combination with the upstream arguments, `JOBS` at a time.
  - Environment knobs: `BENCHES`, `ALGOS`, `SEEDS`, `BUDGETS`, `JOBS`.
  - It copies the `.npy` results to `/out`.
  - With seeds `1 2 3 4 5`, budget 100 and all 4 algorithms, it also executes the upstream `benchmark<N>_result_level_2.ipynb` unchanged.
  - Finally it runs `docker/analyze.py`.
- `docker/patch_bench1_paper_init.py` runs at container start when `BENCH1_INIT=paper` (the default). HEAD's Benchmark-1 start scene (D on C, E on B, F on A) needs 18 actions, more than `--max_depth 16`, so the goal is unreachable. The patch restores the paper's scene (A-D on the table, E on D, F on E; see `img/Benchmark1_Init.png`) in the image copy only.
- Upstream quirks handled by the Docker setup:
  - `benchmark2-4_test.py` save to `<repo>/resultsbenchmark<N>/` because of a missing `/`.
  - `numpy>=1.24` breaks `np.savez` of ragged lists in `benchmark4_test.py`.
  - Benchmarks 2-4 sweep 10 c values, so each run is 10 x budget iterations.
- `docker/analyze.py` uses the notebook's aggregation. It prints the per-algorithm final mean level-1 and level-2 max reward and the level-2 success rate, writes `benchmark<N>_level{1,2}.png` and `summary.txt`, and prints `[demo] RESULT: PASS|FAIL`.

```
docker build --progress=plain -t osrr/jdj2261__pytamp:demo .
docker run --rm --cpus=3 --name osrr_pytamp -v $PWD/out:/out osrr/jdj2261__pytamp:demo
docker run --rm --cpus=3 --name osrr_pytamp -e BENCHES="1" -e SEEDS="1 2 3 4 5" -v $PWD/out:/out osrr/jdj2261__pytamp:demo
```
