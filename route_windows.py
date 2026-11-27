"""在旧树的一条临界在线响应上，计算任意实数后缀的必要条件。"""

from fractions import Fraction
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE / "model"
if not BASE.is_dir():
    BASE = HERE.parent / "or-four-branch" / "release" / "four-machine-branch"
    sys.path[:0] = [
        str(HERE.parent / "or-four-alternatives"),
        str(HERE.parent / "or-four-publication" / "repo"),
    ]
sys.path.insert(0, str(BASE))
from exact_suffix import can_stop, first_durations  # noqa: E402
from search_four_machines import sorted_optimal_packing  # noqa: E402
from verify_four_machines import offline_bound  # noqa: E402


def windows(cert, route, target):
    i, loads, jobs = 0, [0] * 4, []
    results = []
    for move in route:
        row = cert["nodes"][i]
        job = row["job"]
        jobs.append(job)
        loads[loads.index(move)] += job
        loads.sort()
        # 归档的固定树完整装箱已精确最优化，另以独立搜索重算下界。
        if len(jobs) in (27, 28, 32, 33, 34, 35, 36):
            opt, _ = sorted_optimal_packing(tuple(sorted(jobs, reverse=True)))
            assert opt == offline_bound(row["offline"], jobs)
            if not can_stop(loads, opt, target):
                outcomes = [
                    [[str(a), str(b) if b is not None else None] for a, b in spans]
                    for spans in (first_durations(loads, opt, target, n) for n in (1, 2, 3))
                ]
                results.append(dict(prefix=len(jobs), node=i, bounds=outcomes))
        i = row.get("continue", {}).get(str(move))
    return results


if __name__ == "__main__":
    target = Fraction(43313, 25000)
    data = windows(
        json.loads((BASE / "certificate.json").read_text()),
        json.loads((BASE / "response-path.json").read_text()),
        target,
    )
    (HERE / "windows.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print([(r["prefix"], [len(x) for x in r["bounds"]]) for r in data])
