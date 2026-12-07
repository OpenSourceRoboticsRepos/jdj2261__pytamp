# pytamp (ICRA 2023, "Perturbation-Based Best Arm Identification for Efficient
# Task Planning with Monte-Carlo Tree Search") - headless, CPU-only replication.
#
# Build:
#   docker build --progress=plain -t osrr/jdj2261__pytamp:demo .
# Default demo (reduced MCTS benchmark: 4 algorithms x few seeds on Benchmark 1,
# then the level-2 comparison analysis, prints "[demo] RESULT: PASS|FAIL"):
#   docker run --rm --cpus=3 --name osrr_pytamp -v $PWD/out:/out osrr/jdj2261__pytamp:demo
# Knobs (env): BENCHES="1" ALGOS="bai_perturb uct bai_ucb random" SEEDS="1 2"
#              BUDGETS=100 JOBS=3 (parallel runs; keep <= cpus)
#              BENCH1_INIT=paper|head (benchmark-1 start scene; default paper, see
#              docker/patch_bench1_paper_init.py - HEAD's scene is unsolvable at max_depth 16)
# Benchmark 1 as in the paper notebook (5 seeds; ~19 min on 3 cores), also executes
# results/benchmark1/benchmark1_result_level_2.ipynb:
#   docker run --rm --cpus=3 -e SEEDS="1 2 3 4 5" -v $PWD/out:/out osrr/jdj2261__pytamp:demo
# Paper-scale run (5 seeds x 4 algos x 4 benchmarks, budget 100; benchmarks 2-4 sweep
# 10 values of c each, i.e. 1000 iterations/run) - days on 3 cores:
#   docker run --rm --cpus=3 -e BENCHES="1 2 3 4" -e SEEDS="1 2 3 4 5" -v $PWD/out:/out osrr/jdj2261__pytamp:demo
# pykin 1.6.0 uses "from collections import Iterable" (removed in Python 3.10) -> Python 3.8
FROM python:3.8-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive MPLBACKEND=Agg PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
        graphviz graphviz-dev build-essential pkg-config libgl1 libglib2.0-0 time \
    && rm -rf /var/lib/apt/lists/*

# Versions contemporary with the paper (pykin 1.6.0 is the last pykin release, Jan 2023).
# numpy<1.24: benchmark4_test.py np.savez()s ragged per-step lists (error in numpy>=1.24).
RUN pip install --no-cache-dir \
        numpy==1.23.5 matplotlib==3.7.5 scipy==1.10.1 networkx==3.1 \
        "trimesh[easy]==3.23.5" python-fcl==0.7.0.5 pygraphviz==1.11 \
        opencv-python-headless==4.8.1.78 natsort==8.4.0 tqdm pyyaml \
        pykin==1.6.0 nbconvert==7.16.4 nbclient==0.10.0 ipykernel==6.29.5

WORKDIR /pytamp
COPY . /pytamp
# opencv-python (GUI build) is in install_requires; the headless wheel already satisfies cv2
RUN pip install --no-cache-dir --no-deps -e . && chmod +x docker/*.sh

CMD ["/pytamp/docker/run_demo.sh"]
