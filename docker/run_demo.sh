#!/bin/bash
# Headless reduced replication of the pytamp MCTS benchmarks.
# Runs examples/doosan/mcts/benchmark<N>_test.py for each (benchmark, algo, seed)
# with the same arguments as scripts/run_benchmark<N>.sh, at most $JOBS at a time,
# then docker/analyze.py compares the algorithms (notebook logic) and prints RESULT.
set -u
BENCHES=${BENCHES:-"1"}
ALGOS=${ALGOS:-"bai_perturb uct bai_ucb random"}
SEEDS=${SEEDS:-"1 2"}
BUDGETS=${BUDGETS:-100}
JOBS=${JOBS:-3}
OUT=${OUT:-/out}
export MPLBACKEND=Agg
mkdir -p "$OUT/logs"
cd /pytamp

args_for() {  # benchmark-specific args from scripts/run_benchmark<N>.sh
  case $1 in
    1) echo "--max_depth 16 --box_number 6" ;;
    2) echo "--max_depth 16" ;;
    3) echo "--max_depth 14" ;;
    4) echo "--max_depth 14 --disk_number 3" ;;
  esac
}
# BENCH1_INIT=paper (default): restore the paper's Benchmark-1 start scene (see
# docker/patch_bench1_paper_init.py; HEAD's scene needs 18 actions > max_depth 16).
# BENCH1_INIT=head keeps the upstream HEAD scene unchanged.
BENCH1_INIT=${BENCH1_INIT:-paper}
if [ "$BENCH1_INIT" = paper ]; then python3 /pytamp/docker/patch_bench1_paper_init.py; fi
echo "[demo] bench1_init=$BENCH1_INIT"
jobs_file=$(mktemp)
for b in $BENCHES; do for a in $ALGOS; do for s in $SEEDS; do
  echo "python3 -m examples.doosan.mcts.benchmark${b}_test --budgets $BUDGETS $(args_for $b) --algo $a --debug_mode false --seed $s > $OUT/logs/b${b}_${a}_s${s}.log 2>&1; echo \"[demo] done bench=$b algo=$a seed=$s rc=\$?\"" >> "$jobs_file"
done; done; done
echo "[demo] $(wc -l < "$jobs_file") runs, $JOBS in parallel; benches=[$BENCHES] algos=[$ALGOS] seeds=[$SEEDS] budgets=$BUDGETS"
echo "[demo] start $(date -u +%FT%TZ)"
T0=$(date +%s)
xargs -P "$JOBS" -I{} -d '\n' bash -c '{}' < "$jobs_file"
echo "[demo] runs finished in $(( $(date +%s) - T0 )) s"
for b in $BENCHES; do
  mkdir -p "$OUT/benchmark${b}_result"
  # benchmark2-4_test.py save to "<repo>/resultsbenchmark<N>/..." (missing "/" upstream): collect both
  cp results/benchmark${b}/benchmark${b}_result/*.npy resultsbenchmark${b}/benchmark${b}_result/*.npy "$OUT/benchmark${b}_result/" 2>/dev/null
done
# The upstream notebooks hard-code seeds 1..5, budget 100 and all four algorithms:
# execute them unchanged when the run matches (executed copies saved in $OUT).
if [ "$SEEDS" = "1 2 3 4 5" ] && [ "$BUDGETS" = 100 ] && [ "$ALGOS" = "bai_perturb uct bai_ucb random" ]; then
  for b in $BENCHES; do
    cp results/benchmark${b}/benchmark${b}_result_level_2.ipynb "$OUT/"
    (cd "$OUT" && jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=1200 \
        --output benchmark${b}_result_level_2.executed.ipynb benchmark${b}_result_level_2.ipynb \
        > logs/nb_b${b}.log 2>&1 && echo "[demo] executed upstream notebook for benchmark $b" \
        || echo "[demo] upstream notebook for benchmark $b failed (see logs/nb_b${b}.log)")
  done
fi
python3 /pytamp/docker/analyze.py --out "$OUT" --benches $BENCHES --algos $ALGOS --seeds $SEEDS --budgets "$BUDGETS"
