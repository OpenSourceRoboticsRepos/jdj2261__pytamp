#!/usr/bin/env python3
"""Compare MCTS selection policies on the pytamp benchmarks.

Same aggregation as results/benchmark<N>/benchmark<N>_result_level_2.ipynb and
results/plot_result_level_2.py: per algorithm, load level_1_values / level_2_values
of every seed, set -inf level-2 values to 0, average over seeds, and report the
mean max reward after the last iteration (curves plotted vs. iteration).
Also reports the level-2 success rate (fraction of seeds whose search found a
motion-feasible plan, i.e. final level-2 value > 0).
"""
import argparse
import glob
import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

LABEL = {"bai_perturb": "PBAI (ours)", "uct": "UCT", "bai_ucb": "BAI-UCB", "random": "Random", "greedy": "Greedy"}
STYLE = {"bai_perturb": (">", "m"), "uct": ("v", "c"), "bai_ucb": ("o", "g"), "random": ("^", "r"), "greedy": ("s", "b")}
# Values printed in the committed benchmark1_result_level_2.ipynb (5 seeds, budget 100),
# "Level 1 optimization" final mean max reward.
REF_B1_LEVEL1 = {"bai_perturb": 14.545, "uct": 12.994, "bai_ucb": 12.828, "random": 11.426}

p = argparse.ArgumentParser()
p.add_argument("--out", default="/out")
p.add_argument("--benches", nargs="+", type=int, default=[1])
p.add_argument("--algos", nargs="+", default=["bai_perturb", "uct", "bai_ucb", "random"])
p.add_argument("--seeds", nargs="+", type=int, default=[1, 2])
p.add_argument("--budgets", type=int, default=100)
a = p.parse_args()

ok = True
lines = []
for b in a.benches:
    d = os.path.join(a.out, f"benchmark{b}_result")
    curves = {}
    for algo in a.algos:
        l1, l2 = [], []
        for s in a.seeds:
            fs = sorted(glob.glob(os.path.join(d, f"benchmark{b}_test_algo({algo})_budget({a.budgets})_seed({s})_*.npy")))
            if not fs:
                print(f"[analyze] MISSING bench={b} algo={algo} seed={s}")
                ok = False
                continue
            with open(fs[-1], "rb") as f:
                z = np.load(f, allow_pickle=True)
                # shape (n_c, iters): benchmark1 uses 1 exploration constant c,
                # benchmarks 2-4 sweep 10 values of c (10**linspace(-2, 2, 10))
                l1.append(np.asarray(z["level_1_values"], dtype=float))
                l2.append(np.asarray(z["level_2_values"], dtype=float))
        if not l1:
            continue
        l1, l2 = np.asarray(l1), np.asarray(l2)  # (seeds, n_c, iters)
        l2[np.isinf(l2)] = 0.0
        # as in the notebooks: pick the c whose seed-mean final value is maximal (per level)
        c1 = int(np.argmax(np.nanmean(np.where(np.isinf(l1), np.nan, l1)[:, :, -1], axis=0)))
        c2 = int(np.argmax(l2[:, :, -1].mean(axis=0)))
        l1, l2 = l1[:, c1, :], l2[:, c2, :]
        l1f = l1.copy()
        l1f[np.isinf(l1f)] = np.nan
        succ = float(np.mean(l2[:, -1] > 0))
        curves[algo] = (l1, l2)
        line = (f"bench={b} algo={algo:12s} seeds={len(l1)} iters={l1.shape[1]} best_c_idx=({c1},{c2}) "
                f"level1_final_mean={np.nanmean(l1f[:, -1]):7.3f} level2_final_mean={l2[:, -1].mean():7.3f} "
                f"(std {l2[:, -1].std():.3f}) level2_success={succ*100:5.1f}%")
        if b == 1 and algo in REF_B1_LEVEL1:
            line += f"  [notebook ref level1={REF_B1_LEVEL1[algo]}]"
        print("[analyze] " + line)
        lines.append(line)
    if not curves:
        ok = False
        continue
    for lvl in (1, 2):
        plt.figure(figsize=(8, 6))
        for algo, (l1, l2) in curves.items():
            v = l1 if lvl == 1 else l2
            v = np.where(np.isinf(v), np.nan, v)
            m = np.nanmean(v, axis=0)
            sd = np.nanstd(v, axis=0)
            x = np.arange(len(m))
            mk, c = STYLE.get(algo, ("", "k"))
            plt.fill_between(x, m - 0.1 * sd, m + 0.1 * sd, alpha=0.13, color=c)
            plt.plot(x, m, label=LABEL.get(algo, algo), marker=mk, ms=9, c=c, markevery=15)
        plt.title(f"Benchmark {b} - level {lvl} (mean of {len(a.seeds)} seeds)")
        plt.xlabel("Number of iterations")
        plt.ylabel("Max reward")
        plt.legend()
        fn = os.path.join(a.out, f"benchmark{b}_level{lvl}.png")
        plt.savefig(fn, dpi=80, bbox_inches="tight")
        plt.close()
        print(f"[analyze] wrote {fn}")
    # sanity: level-1 values must be finite after the first iterations
    for algo, (l1, _) in curves.items():
        if not np.isfinite(l1[:, -1]).all():
            print(f"[analyze] non-finite level-1 value at last iteration: bench={b} algo={algo}")
            ok = False

with open(os.path.join(a.out, "summary.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
print(f"[demo] RESULT: {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
