"""独立核验四台同速机器在线调度的整数对抗证书。"""

import argparse
from fractions import Fraction
from functools import cache
import json
from pathlib import Path


def offline_bound(parts, jobs):
    if len(parts) != 4 or sorted(index for part in parts for index in part) != list(
        range(len(jobs))
    ):
        raise ValueError("离线排程未完整划分已到达作业")
    return max(sum(jobs[index] for index in part) for part in parts)


def verify(certificate):
    numerator, denominator = certificate["ratio"]
    if (
        type(numerator) is not int
        or type(denominator) is not int
        or not 0 < denominator <= numerator
    ):
        raise ValueError("竞争比须为不小于 1 的正有理数")
    nodes = certificate["nodes"]

    @cache
    def walk(node_id, jobs, loads):
        if type(node_id) is not int or not 0 <= node_id < len(nodes):
            raise ValueError("非法节点编号")
        node = nodes[node_id]
        size = node["job"]
        if type(size) is not int or size <= 0:
            raise ValueError("作业时长必须为正整数")
        jobs = jobs + (size,)
        children = node.get("continue", {})
        if not children.keys() <= {str(load) for load in loads}:
            raise ValueError("遇到当前负载中不存在的分支")
        bound = offline_bound(node["offline"], jobs) if "offline" in node else None
        leaves = 0
        deepest = len(jobs)
        tightest = None
        for load in sorted(set(loads)):
            maximum = max(max(loads), load + size)
            if bound is not None and denominator * maximum >= numerator * bound:
                leaves += 1
                ratio = Fraction(maximum, bound)
                tightest = ratio if tightest is None else min(tightest, ratio)
                continue
            if str(load) not in children:
                raise ValueError(f"第 {len(jobs)} 个作业在负载 {loads} 上存在未覆盖响应 {load}")
            child = children[str(load)]
            if type(child) is not int or not node_id < child:
                raise ValueError("子节点编号须严格递增")
            updated = list(loads)
            updated[updated.index(load)] += size
            count, upper_depth, ratio = walk(child, jobs, tuple(sorted(updated)))
            leaves += count
            deepest = max(deepest, upper_depth)
            tightest = ratio if tightest is None else min(tightest, ratio)
        return leaves, deepest, tightest

    leaves, depth, tightest = walk(0, (), (0, 0, 0, 0))
    return {
        "ratio": Fraction(numerator, denominator),
        "checked_states": walk.cache_info().currsize,
        "terminal_choices": leaves,
        "maximum_jobs": depth,
        "certificate_minimum": tightest,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    arguments = parser.parse_args()
    result = verify(json.loads(arguments.path.read_text(encoding="utf-8")))
    for key, value in result.items():
        print(f"{key}={value}")
