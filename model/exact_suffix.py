"""用精确有理数投影判定至多三步的连续松弛对抗。"""

import argparse
from collections import Counter
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

from fluid_game import failing_responses
from search_four_machines import sorted_optimal_packing
from verify_four_machines import verify


def add(x, y):
    return (x[0] + y[0], x[1] + y[1], x[2] + y[2])


def scale(k, x):
    return (k * x[0], k * x[1], k * x[2])


def difference(x, a, y, b):
    return add(scale(a, x), scale(-b, y))


def project(inequalities):
    """消去第二个作业变量，返回第一个作业变量的闭区间。"""
    fixed = [(a, c) for a, b, c in inequalities if b == 0]
    lower = [(a, b, c) for a, b, c in inequalities if b > 0]
    upper = [(a, b, c) for a, b, c in inequalities if b < 0]
    low, high = Fraction(0), None
    pairs = (
        (a2 * b1 - a1 * b2, c2 * b1 - c1 * b2)
        for (a1, b1, c1), (a2, b2, c2) in product(lower, upper)
    )
    for a, c in (*fixed, *pairs):
        if a == 0:
            if c < 0:
                return None
        elif a > 0:
            low = max(low, Fraction(-c, a))
        else:
            candidate = Fraction(-c, a)
            high = candidate if high is None else min(high, candidate)
        if high is not None and low > high:
            return None
    return low, high


def merge(intervals):
    """将相交的闭区间合并，None 表示端点为正无穷。"""
    merged = []
    for low, high in sorted((item for item in intervals if item is not None), key=lambda x: x[0]):
        if merged:
            prev_low, prev_high = merged[-1]
            if prev_high is None:
                break
            if low <= prev_high:
                merged[-1] = (prev_low, None if high is None else max(prev_high, high))
                continue
        merged.append((low, high))
    return merged


def intersection(left, right):
    result = []
    for (low1, high1), (low2, high2) in product(left, right):
        low = max(low1, low2)
        high = high2 if high1 is None else high1 if high2 is None else min(high1, high2)
        if high is None or low <= high:
            result.append((low, high))
    return merge(result)


def append_job(loads, i, job):
    return loads[:i] + (add(loads[i], job),) + loads[i + 1 :]


def immediate(online, total, jobs, num, den):
    return [difference(online, 4 * den, total, num)] + [
        difference(online, den, job, num) for job in jobs
    ]


def one_more(loads, total, jobs, num, den):
    return [difference(load, 3 * den, total, num - den) for load in loads] + [
        difference(load, den, job, num - den) for load, job in product(loads, jobs)
    ]


def can_stop(loads, largest, ratio):
    return max(loads) >= ratio * max(Fraction(sum(loads), 4), largest)


def first_durations(loads, largest, ratio, horizon):
    """返回连续松弛允许的首作业区间，允许后缀作业长度为零。"""
    if not 1 < ratio < 4 or horizon not in (1, 2, 3):
        raise ValueError("仅支持 1 与 4 之间的目标和一至三步深度")
    if can_stop(loads, largest, ratio):
        raise ValueError("当前状态已达到松弛目标，无需继续发送作业")
    num, den = ratio.numerator, ratio.denominator
    first, second = (1, 0, 0), (0, 1, 0)
    state = tuple((0, 0, load) for load in loads)
    total1, old = (1, 0, sum(loads)), (0, 0, largest)
    feasible = [(Fraction(0), None)]
    for i, load in enumerate(state):
        if load in state[:i]:
            continue
        updated = append_job(state, i, first)
        immediate_first = immediate(updated[i], total1, (old, first), num, den)
        outcomes = [project(immediate_first)]
        if horizon >= 2:
            outcomes.append(project(one_more(updated, total1, (old, first), num, den)))
        if horizon == 3:
            total2, jobs2 = add(total1, second), (old, first, second)
            choices = []
            for j, updated_load in enumerate(updated):
                if updated_load in updated[:j]:
                    continue
                next_state = append_job(updated, j, second)
                choices.append(
                    (
                        immediate(next_state[j], total2, jobs2, num, den),
                        one_more(next_state, total2, jobs2, num, den),
                    )
                )
            outcomes.extend(
                project([second] + [row for group in conjunction for row in group])
                for conjunction in product(*choices)
            )
        feasible = intersection(feasible, merge(outcomes))
        if not feasible:
            break
    return feasible


def classify(source, ratio, output, anchor_optimum=False):
    certificate = json.loads(source.read_text(encoding="utf-8"))
    verify(certificate)
    missed = failing_responses(certificate, ratio)
    results = []
    for jobs, loads in missed:
        largest = max(jobs)
        if anchor_optimum:
            largest, _ = sorted_optimal_packing(tuple(sorted(jobs, reverse=True)))
        depth = 0
        if not can_stop(loads, largest, ratio):
            depth = next(
                (k for k in (1, 2, 3) if first_durations(loads, largest, ratio, k)),
                None,
            )
        results.append(
            {
                "jobs": jobs,
                "loads": loads,
                "offline_floor": largest,
                "relaxed_depth": depth,
            }
        )
    print(f"按前缀长度统计缺失响应：{dict(Counter(len(jobs) for jobs, _ in missed))}")
    counts = Counter(row["relaxed_depth"] for row in results)
    print(f"按最少松弛步数统计：{dict(counts)}")
    output.write_text(json.dumps(results, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("ratio", type=Fraction)
    parser.add_argument("--anchor-optimum", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    classify(args.source, args.ratio, args.output, args.anchor_optimum)
