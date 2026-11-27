"""允许原固定前缀的指定作业随已有机器响应变化。"""

import argparse
from collections import defaultdict
from functools import cache
import json
from pathlib import Path

import numpy as np

from refine_four_machine import (
    SCALE,
    add_prelude,
    advance_to_target,
    load_reference,
    repack,
    restore_certificate,
    solve,
)
from search_four_machines import Node, certified_ratio, make_certificate
from verify_four_machines import verify


def adaptive_tree(nodes, sizes, depths):
    """复制响应树并在指定层解除同长约束，保留全部响应和离线划分。"""
    originals = {id(node): node for node in nodes}
    output, values = [], list(sizes)

    @cache
    def visit(key, history, loads):
        original = originals[key]
        variable = original.variable
        if len(original.jobs) in depths:
            values.append(sizes[variable])
            variable = len(values) - 1
        jobs = history + (variable,)
        node = Node(variable, jobs, loads, original.loss, packing=original.packing)
        output.append(node)
        for i, assigned in enumerate(loads):
            if i in original.loss:
                continue
            representative = next(
                k for k in original.children if original.loads[k] == original.loads[i]
            )
            if representative != i and loads[representative] == assigned:
                continue
            old_updated = list(original.loads)
            old_updated[representative] += (original.variable,)
            new_updated = list(loads)
            new_updated[i], new_updated[representative] = (
                new_updated[representative],
                new_updated[i],
            )
            new_updated[representative] += (variable,)
            child = original.children[representative]
            groups = defaultdict(list)
            for old_load, new_load in zip(old_updated, new_updated, strict=True):
                groups[old_load].append(new_load)
            for group in groups.values():
                group.sort(reverse=True)
            aligned = tuple(groups[child_load].pop() for child_load in child.loads)
            node.children[i] = visit(id(child), jobs, aligned)
        return node

    visit(id(nodes[0]), (), nodes[0].loads)
    return output, values


def experiment(baseline, source, depths, output, iterations, seed):
    nodes, sizes = load_reference(baseline)
    add_prelude(nodes, sizes, 0.45)
    add_prelude(nodes, sizes, 0.07)
    incumbent = restore_certificate(nodes, sizes, source)
    nodes, sizes = adaptive_tree(nodes, sizes, depths)
    print(f"分支层 {depths}，节点 {len(nodes)}，变量 {len(sizes)}", flush=True)
    assert certified_ratio(nodes, sizes) == incumbent
    verify(make_certificate(nodes, sizes, incumbent))
    anchor = np.array(sizes, dtype=float) / SCALE
    center, rng = anchor, np.random.default_rng(seed)
    for iteration in range(iterations):
        if iteration:
            repack(nodes, center, (10_000, 100_000, 1_000_000)[iteration % 3])
        candidate = solve(nodes, anchor, center, incumbent, 0.01, rng, iteration)
        if candidate is None and iteration:
            center, objective = advance_to_target(nodes, anchor, center, 1.7325, rng, iteration)
            print(f"第 {iteration + 1} 轮松弛目标代价 {objective:.9g}", flush=True)
            continue
        if candidate is None:
            print("冻结离线划分时没有改进", flush=True)
            continue
        rounded = [round(x * SCALE) for x in candidate]
        exact = certified_ratio(nodes, rounded)
        print(f"第 {iteration + 1} 轮整数比 {exact} = {float(exact):.13f}", flush=True)
        if exact > incumbent:
            certificate = make_certificate(nodes, rounded, exact)
            stats = verify(certificate)
            print(f"独立验证通过 {stats}", flush=True)
            saved = json.dumps(certificate, separators=(",", ":"))
            output.write_text(saved, encoding="utf-8")
            incumbent, center = exact, candidate
    return incumbent


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--depths", type=int, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    experiment(args.baseline, args.source, args.depths, args.output, args.iterations, args.seed)
