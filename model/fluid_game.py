"""用连续离线下界检验固定前缀后的有限步对抗空间。"""

import argparse
from collections import Counter
from fractions import Fraction
from functools import cache
import json
from pathlib import Path

from last_job import capacity_witness
from verify_four_machines import offline_bound


def failing_responses(certificate, ratio):
    """保留原作业时长与分支，重选离线划分后找出未覆盖的响应。"""
    missed = set()
    nodes = certificate["nodes"]

    @cache
    def walk(node_id, jobs, loads):
        node = nodes[node_id]
        size = node["job"]
        jobs += (size,)
        parts = node.get("offline")
        upper = offline_bound(parts, jobs) if parts is not None else None
        children = node.get("continue", {})
        for load in sorted(set(loads)):
            changed = list(loads)
            changed[changed.index(load)] += size
            changed = tuple(sorted(changed))
            capacity = int(changed[-1] / ratio)
            if upper is not None and upper <= capacity:
                continue
            if capacity_witness(jobs, capacity) is not None:
                continue
            if str(load) in children:
                walk(children[str(load)], jobs, changed)
            else:
                missed.add((jobs, changed))

    walk(0, (), (0, 0, 0, 0))
    return sorted(missed, key=lambda item: (len(item[0]), item))


def relaxed_win(loads, offline_floor, ratio, horizon, timeout_ms):
    """每个线上响应有自己的后续作业，终止条件同时约束三个离线下界。"""
    import z3

    solver = z3.SolverFor("QF_LRA")
    solver.set(timeout=timeout_ms)
    den = ratio.denominator
    num = ratio.numerator

    def wins(state, total, largest_candidates, path, left):
        if left == 0:
            return z3.BoolVal(False)
        new_job = z3.Real("p" + path)
        total += new_job
        candidates = largest_candidates + (new_job,)
        branches = []
        for index, load in enumerate(state):
            if load in state[:index]:
                continue
            updated = list(state)
            updated[index] += new_job
            parts = [
                z3.And(
                    4 * den * machine >= num * total,
                    *(den * machine >= num * job for job in candidates),
                )
                for machine in updated
            ]
            can_stop = z3.Or(*parts)
            future = wins(tuple(updated), total, candidates, path + str(index), left - 1)
            branches.append(z3.Or(can_stop, future))
        return z3.And(new_job > 0, *branches)

    initial = tuple(z3.RealVal(load) for load in loads)
    solver.add(wins(initial, sum(initial), (offline_floor,), "", horizon))
    status = solver.check()
    if status == z3.sat and horizon:
        duration = solver.model()[z3.Real("p")]
        return str(status), Fraction(duration.numerator_as_long(), duration.denominator_as_long())
    return str(status), None


def probe(source, ratio, horizons, indices, timeout_ms, output):
    rows = json.loads(source.read_text(encoding="utf-8"))
    selected = range(len(rows)) if indices is None else indices
    results = []
    for index in selected:
        row = rows[index]
        for horizon in horizons:
            status, first = relaxed_win(
                tuple(row["loads"]), row["offline_floor"], ratio, horizon, timeout_ms
            )
            results.append((index, horizon, status, str(first) if first is not None else None))
    for horizon in horizons:
        counts = Counter(row[2] for row in results if row[1] == horizon)
        print(f"深度 {horizon}：{dict(counts)}")
    output.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="由 exact_suffix.py 生成的状态统计")
    parser.add_argument("ratio", type=Fraction)
    parser.add_argument("--horizons", type=int, nargs="+", required=True)
    parser.add_argument("--indices", type=int, nargs="+")
    parser.add_argument("--timeout-ms", type=int, default=1500)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    probe(
        args.source,
        args.ratio,
        args.horizons,
        args.indices,
        args.timeout_ms,
        args.output,
    )
