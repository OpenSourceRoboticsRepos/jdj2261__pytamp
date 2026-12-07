#!/usr/bin/env python3
"""Restore the paper's Benchmark 1 initial scene inside the container.

At HEAD (and since commit 982b11a, Sept 2022), pytamp/benchmark/benchmark1.py starts
with D on C, E on B and F on A. Solving that needs 18 pick/place actions
(D, E and F each moved twice, A, B and C once), but run_benchmark1.sh uses
--max_depth 16, so the goal state cannot be reached and level-1/level-2 never succeed.
The paper figure (img/Benchmark1_Init.png) and the commented-out block in
benchmark1.py show A, B, C, D on the table with E on D and F on E (stack at x=0.8).
That needs exactly 16 actions. This script switches the copy of benchmark1.py in
the image to that layout. The upstream git tree is not touched.
"""
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "/pytamp/pytamp/benchmark/benchmark1.py"
src = open(path).read()
if "OSRR paper init" in src:
    print("[patch] benchmark1 already patched")
    sys.exit(0)

repl = {
    '("D_box", ("on", "C_box"))': '("D_box", ("on", "table"))',
    '("E_box", ("on", "B_box"))': '("E_box", ("on", "D_box"))',
    '("F_box", ("on", "A_box"))': '("F_box", ("on", "E_box"))',
}
for a, b in repl.items():
    assert src.count(a) == 1, a
    src = src.replace(a, b)

anchor = "        self.box_poses.extend("
assert src.count(anchor) == 1
poses = (
    "        # OSRR paper init: D/E/F stacked at x=0.8 (commented-out poses above)\n"
    "        D_box_pose = Transform(pos=np.array([0.8, 0, table_height + abs(self.box_mesh.bounds[0][2]) + 0.073]))\n"
    "        E_box_pose = Transform(pos=np.array([0.8, 0, table_height + abs(self.box_mesh.bounds[0][2]) + 0.073 + box_height]))\n"
    "        F_box_pose = Transform(pos=np.array([0.8, 0, table_height + abs(self.box_mesh.bounds[0][2]) + 0.073 + box_height * 2]))\n"
)
src = src.replace(anchor, poses + anchor)
open(path, "w").write(src)
print("[patch] benchmark1: paper initial scene (A,B,C,D on table; E on D; F on E)")
