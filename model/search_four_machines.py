"""四台同速机对抗树的搜索。整数证书由独立程序检查。"""

from collections import Counter
from dataclasses import dataclass, field
from fractions import Fraction
from functools import cache
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_array

PREFIX = (4,) * 4 + (19,) * 4 + (59, 59, 59, 67) + (286,) * 4 + (800, 800, 800, 918)
REFERENCE = Fraction(14350, 8283)
ENDGAME = {
    "2a": (46, 12510, 12534, 12556, (14152, 14181, 14194), (24974, 25014, 25044)),
    "2b": (46, 12529, 12550, 12575, (14170, 14196, 14210), (25007, 25045, 25079)),
    "3a": (42, 12413, 12436, 12455, (14051, 14074, 14091), (24787, 24823, 24849)),
    "3b": (42, 12427, 12450, 12469, (14064, 14089, 14103), (24814, 24851, 24877)),
    "4a": (43, 12321, 12345, 12364, (13951, 13968, 13982), (24604, 24640, 24666)),
    "4b": (35, 12323, 12344, 12358, (13955, 13974, 13985), (24615, 24648, 24667)),
    "4c": (51, 12330, 12359, 12381, (13954, 13979, 13998), (24614, 24659, 24689)),
    "4d": (40, 12339, 12362, 12379, (13971, 13990, 14005), (24642, 24677, 24701)),
}


def layer_five(previous, heavy, distinguished):
    """复用 Janke 表 3 的分支骨架。"""
    order = len(previous)
    if order == 0:
        return 4620, ""
    if previous[0] == heavy:
        return 4730, "1"
    first_on_distinguished = previous[0] == distinguished
    if order == 1:
        return (4586 if first_on_distinguished else 4578), ""
    if previous[1] == heavy:
        return (4674, "2b") if first_on_distinguished else (4666, "2a")
    if order == 2:
        return (4546 if first_on_distinguished else 4535), ""
    if previous[2] == heavy:
        return (4628, "3b") if first_on_distinguished else (4620, "3a")
    if distinguished == heavy:
        return 4452, "4a"
    if previous[2] == distinguished:
        return 4460, "4b"
    return (4468, "4d") if first_on_distinguished else (4468, "4c")


def layer_six(previous, case, light):
    if case == "1":
        return (12652, 12652, 12652, 14348, 25304)[len(previous)]
    gap, s1, s2, s3, b, f = ENDGAME[case]
    mode = min(previous.index(light), 2) if light in previous else 2
    if len(previous) == 3:
        return b[mode]
    if len(previous) == 4:
        return f[mode]
    if light in previous:
        return (s1 - gap, s2 - gap, s3)[mode]
    return (s1, s2, s3)[len(previous)]


@dataclass
class Node:
    variable: int
    jobs: tuple
    loads: tuple
    loss: tuple
    children: dict = field(default_factory=dict)
    packing: tuple = ()


def make_tree():
    values = list(dict.fromkeys(PREFIX))
    nodes = []

    @cache
    def visit(loads, sequence, case="", light=-1):
        turn = len(sequence)
        if turn < 20:
            value = PREFIX[turn]
            variable = values.index(value)
        else:

            def machine_holding(job):
                return next(i for i, part in enumerate(loads) if job in part)

            if turn < 24:
                positions = tuple(machine_holding(job) for job in sequence[20:])
                value, case = layer_five(
                    positions, machine_holding(sequence[19]), machine_holding(sequence[11])
                )
            else:
                positions = tuple(machine_holding(job) for job in sequence[24:])
                value = layer_six(positions, case, light)
            variable = len(values)
            values.append(value)

        if turn == 28:
            loss = tuple(range(4))
        else:
            loss = tuple(i for i, part in enumerate(loads) if len(part) > turn // 4)
        jobs = sequence + (variable,)
        node = Node(variable, jobs, loads, loss)
        nodes.append(node)
        seen = set()
        for machine, jobs_on_machine in enumerate(loads):
            if machine in loss:
                continue
            # 相同载荷表达式的机器已被同一个子树覆盖。
            if jobs_on_machine in seen:
                continue
            seen.add(jobs_on_machine)
            updated = list(loads)
            updated[machine] = jobs_on_machine + (variable,)
            next_light = light
            if turn == 23:
                next_light = min(
                    range(4), key=lambda i: (sum(values[k] for k in updated[i]), updated[i])
                )
            permutation = sorted(range(4), key=updated.__getitem__)
            new_loads = tuple(updated[i] for i in permutation)
            if next_light >= 0:
                next_light = permutation.index(next_light)
            node.children[machine] = visit(new_loads, jobs, case, next_light)
        return node

    root = visit(((), (), (), ()), ())
    return root, nodes, values


def pack_at_capacity(sizes, capacity):
    """深度优先寻找四箱可行划分，输入大小为降序整数。"""
    if sizes[0] > capacity or sum(sizes) > 4 * capacity:
        return None
    free = [capacity] * 4
    parts = [[] for _ in free]
    failed = set()

    def fill(index):
        if index == len(sizes):
            return True
        key = index, tuple(sorted(free))
        if key in failed:
            return False
        size = sizes[index]
        for i in sorted(range(4), key=free.__getitem__):
            room = free[i]
            if room < size:
                continue
            if i > 0 and room in free[:i]:
                continue
            free[i] -= size
            parts[i].append(index)
            if fill(index + 1):
                return True
            parts[i].pop()
            free[i] += size
            if size == room:
                break
        failed.add(key)
        return False

    return tuple(map(tuple, parts)) if fill(0) else None


@cache
def sorted_optimal_packing(sizes):
    low = max(sizes[0], (sum(sizes) + 3) // 4)
    totals = [0, 0, 0, 0]
    for size in sizes:
        machine = totals.index(min(totals))
        totals[machine] += size
    high = max(totals)
    while low < high:
        middle = (low + high) // 2
        if pack_at_capacity(sizes, middle) is not None:
            high = middle
        else:
            low = middle + 1
    packing = pack_at_capacity(sizes, low)
    assert packing is not None
    return low, packing


def offline_for(node, values):
    sequence = [values[j] for j in node.jobs]
    order = sorted(range(len(sequence)), key=sequence.__getitem__, reverse=True)
    bound, packed = sorted_optimal_packing(tuple(sequence[j] for j in order))
    return bound, tuple(tuple(order[i] for i in part) for part in packed)


def prepare(nodes, values):
    tightest = (Fraction(2), (), "")
    for node in nodes:
        if node.loss:
            optimum, node.packing = offline_for(node, values)
            loss = min(
                sum(values[j] for j in node.loads[i]) + values[node.variable] for i in node.loss
            )
            candidate = Fraction(loss, optimum)
            if candidate < tightest[0]:
                tightest = candidate, tuple(values[j] for j in node.jobs), "精确装箱"
    return tightest


def linear_problem(nodes, count):
    slope = []
    intercept = []
    indices = []
    boundaries = [0]
    for node in nodes:
        for machine in node.loss:
            online = Counter(node.loads[machine] + (node.variable,))
            for part in node.packing:
                offline = Counter(node.jobs[index] for index in part)
                keys = sorted(online.keys() | offline.keys())
                indices.extend(keys)
                slope.extend(offline[key] for key in keys)
                intercept.extend(-online[key] for key in keys)
                boundaries.append(len(slope))
    dimensions = (len(boundaries) - 1, count)
    return np.asarray(slope), np.asarray(intercept), indices, boundaries, dimensions


def optimize(nodes, values, mode, incumbent=REFERENCE):
    count = len(values)
    if mode == "tail":
        bounds = [
            (value, value) if j < 7 else (0.90 * value, 1.10 * value)
            for j, value in enumerate(values)
        ]
    else:
        bounds = [(value * 0.85, value * 1.15) for value in values]
        bounds[0] = (4, 4)
    low = float(incumbent)
    high = 26 / 15
    best = None
    slope, intercept, indices, boundaries, shape = linear_problem(nodes, count)
    for _ in range(22):
        ratio = (low + high) / 2
        matrix = csr_array((ratio * slope + intercept, indices, boundaries), shape=shape)
        result = linprog(
            np.zeros(count),
            A_ub=matrix,
            b_ub=np.zeros(matrix.shape[0]),
            bounds=bounds,
            method="highs",
        )
        if result.success:
            low = ratio
            best = result.x
        else:
            high = ratio
    return low, best


def make_certificate(nodes, values, ratio):
    ordered = sorted(nodes, key=lambda node: len(node.jobs))
    ids = {id(node): i for i, node in enumerate(ordered)}
    records = []
    for node in ordered:
        actual_loads = [sum(values[j] for j in part) for part in node.loads]
        children = {str(actual_loads[i]): ids[id(child)] for i, child in node.children.items()}
        record = {"job": values[node.variable]}
        if node.packing:
            record["offline"] = node.packing
        if children:
            record["continue"] = children
        records.append(record)
    return {"ratio": [ratio.numerator, ratio.denominator], "nodes": records}


def certified_ratio(nodes, values):
    return min(
        Fraction(
            min(sum(values[j] for j in node.loads[i]) + values[node.variable] for i in node.loss),
            max(sum(values[node.jobs[j]] for j in part) for part in node.packing),
        )
        for node in nodes
        if node.loss
    )


if __name__ == "__main__":
    _, nodes, values = make_tree()
    print(f"节点 {len(nodes)}，变量 {len(values)}", flush=True)
    print(f"原参数精确重放 {prepare(nodes, values)}", flush=True)
    best_ratio, best_values = certified_ratio(nodes, values), values
    certificate = make_certificate(nodes, best_values, best_ratio)
    target = Path(__file__).with_name("optimized_four_machine_certificate.json")
    for mode in ("tail", "all"):
        ratio, proposed = optimize(nodes, values, mode)
        if proposed is not None:
            integer_values = [round(x * 10**7) for x in proposed]
            exact = certified_ratio(nodes, integer_values)
            print(f"{mode} 线性规划 {ratio:.12f} 整数检验 {exact} {float(exact):.12f}", flush=True)
            if exact > best_ratio:
                best_ratio, best_values = exact, integer_values
                certificate = make_certificate(nodes, best_values, best_ratio)
        else:
            print(f"{mode} 未找到可行改进", flush=True)
    target.write_text(json.dumps(certificate, separators=(",", ":")), encoding="utf-8")
    for iteration in range(3):
        normalized = [round(value * 400 / best_values[0]) for value in best_values]
        print(
            f"第 {iteration + 1} 轮重新分组，归一化取整比值 {prepare(nodes, normalized)[0]}",
            flush=True,
        )
        ratio, proposed = optimize(nodes, values, "all", best_ratio)
        if proposed is None:
            break
        integer_values = [round(x * 10**7) for x in proposed]
        exact = certified_ratio(nodes, integer_values)
        print(f"重分组线性规划 {ratio:.12f} 整数检验 {exact} {float(exact):.12f}", flush=True)
        if exact <= best_ratio:
            break
        best_ratio, best_values = exact, integer_values
        certificate = make_certificate(nodes, best_values, best_ratio)
        target.write_text(json.dumps(certificate, separators=(",", ":")), encoding="utf-8")
    print(f"证书比值 {best_ratio} {float(best_ratio):.12f}", flush=True)
