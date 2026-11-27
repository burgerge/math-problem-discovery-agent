"""续研四机在线调度对抗树，并用原整数核验器验证输出。"""

import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_array, hstack

HERE = Path(__file__).resolve().parent
if not (HERE / "search_four_machines.py").is_file():
    sys.path.insert(0, str(HERE.parent / "or-hard"))

from search_four_machines import (  # noqa: E402
    Node,
    certified_ratio,
    linear_problem,
    make_certificate,
    make_tree,
    offline_for,
)
from verify_four_machines import verify  # noqa: E402

BASELINE = Fraction(97014569, 55997635)
UPPER = Fraction(26, 15)
SCALE = 10**7


def restore_certificate(nodes, sizes, source):
    """从归档数据恢复每个变量和停止分组。"""
    saved = json.loads(source.read_text(encoding="utf-8"))
    restored = [None] * len(sizes)
    order = sorted(nodes, key=lambda node: len(node.jobs))
    for node, row in zip(order, saved["nodes"], strict=True):
        size = row["job"]
        assert restored[node.variable] in (None, size)
        restored[node.variable] = size
        if node.loss:
            node.packing = tuple(map(tuple, row["offline"]))
    ratio = Fraction(*saved["ratio"])
    assert certified_ratio(nodes, restored) == ratio
    # 按状态复制的树可能不再访问原模板的少数变量；保留这些位置的旧值。
    sizes[:] = [old if value is None else value for old, value in zip(sizes, restored, strict=True)]
    return ratio


def load_reference(source):
    """恢复上一轮经过认证的对抗树与整数大小。"""
    _, nodes, sizes = make_tree()
    assert restore_certificate(nodes, sizes, source) == BASELINE
    return nodes, sizes


def add_prelude(nodes, sizes, duration):
    """增加一层同长作业，四个继续分支必须分别送往不同机器。"""
    root = nodes[0]
    key = len(sizes)
    for node in nodes:
        node.jobs = (key,) * 4 + node.jobs
        node.loads = tuple((key,) + jobs for jobs in node.loads)
    for count in reversed(range(4)):
        loads = tuple((key,) if i < count else () for i in range(4))
        root = Node(key, (key,) * (count + 1), loads, tuple(range(count)), {count: root})
        nodes.insert(0, root)
    sizes.append(round(SCALE * duration))


def repack(nodes, values, scale):
    """离线分组仅依赖作业索引，按指定精度搜索整数近邻。"""
    rounded = [max(1, round(value * scale)) for value in values]
    for node in nodes:
        if node.loss:
            _, node.packing = offline_for(node, rounded)


def bottlenecks(nodes, sizes, threshold=1.7325):
    counts = Counter()
    for node in nodes:
        if node.loss:
            online = min(sum(sizes[k] for k in node.loads[i]) for i in node.loss)
            online += sizes[node.variable]
            offline = max(sum(sizes[node.jobs[i]] for i in part) for part in node.packing)
            if online < threshold * offline:
                counts[len(node.jobs)] += 1
    return dict(sorted(counts.items()))


def solve(nodes, anchor, center, incumbent, width, rng, refinement):
    count = len(anchor)
    bounds = [
        (max(0.01 * a, b * (1 - width)), b * (1 + width))
        for a, b in zip(anchor, center, strict=True)
    ]
    bounds[0] = (4, 4)
    slope, intercept, indices, boundaries, shape = linear_problem(nodes, count)
    low = float(incumbent)
    high = min(float(UPPER), low + 0.00005)
    best = None
    objective = rng.normal(size=count) / np.asarray(anchor)
    objective /= max(1, np.abs(objective).max())
    if refinement % 3 == 0:
        objective[:] = 0
    for _ in range(14):
        ratio = (low + high) / 2
        matrix = csr_array((ratio * slope + intercept, indices, boundaries), shape=shape)
        result = linprog(
            objective,
            A_ub=matrix,
            b_ub=np.zeros(shape[0]),
            bounds=bounds,
            method="highs",
        )
        if result.success:
            low, best = ratio, result.x
        else:
            high = ratio
    return best


def advance_to_target(nodes, anchor, center, target, rng, iteration):
    """允许暂时违反停止条件，用下一轮离线重分组重新检查。"""
    count = len(anchor)
    slope, intercept, indices, boundaries, shape = linear_problem(nodes, count)
    stops = [node for node in nodes if node.loss]
    owners = np.repeat(np.arange(len(stops)), [4 * len(node.loss) for node in stops])
    row_weights = np.asarray([1 / center[node.variable] for node in stops])[owners]
    coefficients = (target * slope + intercept) * np.repeat(row_weights, np.diff(boundaries))
    matrix = csr_array((coefficients, indices, boundaries), shape=shape)
    elastic = csr_array(
        (-np.ones(shape[0]), (np.arange(shape[0]), owners)),
        shape=(shape[0], len(stops)),
    )
    costs = 10 ** rng.uniform(-0.25, 0.25, len(stops))
    objective = np.concatenate((np.zeros(count), costs))
    width = [0.003, 0.007, 0.015][iteration % 3]
    bounds = [
        (max(0.01 * a, x * (1 - width)), x * (1 + width))
        for a, x in zip(anchor, center, strict=True)
    ]
    bounds[0] = (4, 4)
    result = linprog(
        objective,
        A_ub=hstack([matrix, elastic], format="csr"),
        b_ub=np.zeros(shape[0]),
        bounds=bounds + [(0, None)] * len(stops),
        method="highs",
    )
    if not result.success:
        raise RuntimeError(result.message)
    return result.x[:count], float(result.fun)


def research_target(source, output, iterations, prelude, seed, target):
    nodes, sizes = load_reference(source)
    for duration in prelude:
        if duration > 0:
            add_prelude(nodes, sizes, duration)
    anchor = np.array(sizes, dtype=float) / SCALE
    center = anchor
    best_ratio = BASELINE
    rng = np.random.default_rng(seed)
    for iteration in range(iterations):
        repack(nodes, center, [100_000, 10_000, 1_000_000][iteration % 3])
        center, gap = advance_to_target(nodes, anchor, center, target, rng, iteration)
        integer = [round(x * SCALE) for x in center]
        ratio = certified_ratio(nodes, integer)
        print(f"第 {iteration + 1} 轮距离 {gap:.9g}，整数比值 {float(ratio):.12f}", flush=True)
        if ratio > best_ratio:
            certificate = make_certificate(nodes, integer, ratio)
            stats = verify(certificate)
            best_ratio = ratio
            output.write_text(json.dumps(certificate, separators=(",", ":")), encoding="utf-8")
            print(f"确认 {ratio}，状态 {stats['checked_states']}", flush=True)
        if float(ratio) >= target:
            break
    return best_ratio


def research(source, output, iterations, prelude, seed, resume=None, earlier=0):
    nodes, sizes = load_reference(source)
    print(f"原证书低于 1.7325 的节点数按深度分组 {bottlenecks(nodes, sizes)}", flush=True)
    for duration in prelude:
        if duration > 0:
            add_prelude(nodes, sizes, duration)
    best_ratio = BASELINE
    if resume is not None:
        best_ratio = restore_certificate(nodes, sizes, resume)
        print(f"从已验证整数值 {float(best_ratio):.12f} 继续", flush=True)
    if earlier > 0:
        add_prelude(nodes, sizes, earlier)
    anchor = np.array(sizes, dtype=float) / SCALE
    best_values = anchor
    rng = np.random.default_rng(seed)
    for iteration in range(iterations):
        precision = [10_000, 100_000, 1000, 300, 30_000][iteration % 5]
        center = best_values
        if iteration % 4 == 3:
            center = best_values * (1 + rng.normal(0, 0.00012, len(anchor)))
            center[0] = 4
        repack(nodes, center, precision)
        candidate = solve(
            nodes,
            anchor,
            center,
            best_ratio,
            0.035 if iteration % 4 == 0 else 0.012,
            rng,
            iteration,
        )
        if candidate is None:
            print(f"第 {iteration + 1} 轮无改进，离线精度 {precision}", flush=True)
            continue
        candidate_sizes = [round(x * SCALE) for x in candidate]
        ratio = certified_ratio(nodes, candidate_sizes)
        if ratio <= best_ratio:
            print(f"第 {iteration + 1} 轮整数检验未达改进 {float(ratio):.12f}", flush=True)
            continue
        certificate = make_certificate(nodes, candidate_sizes, ratio)
        stats = verify(certificate)
        assert stats["ratio"] == ratio
        best_values = np.asarray(candidate_sizes, dtype=float) / SCALE
        best_ratio = ratio
        output.write_text(json.dumps(certificate, separators=(",", ":")), encoding="utf-8")
        print(
            f"第 {iteration + 1} 轮确认 {ratio} = {float(ratio):.12f}，"
            f"状态 {stats['checked_states']}，最长 {stats['maximum_jobs']}",
            flush=True,
        )
    return best_ratio


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=HERE.parent / "or-hard" / "optimized_four_machine_certificate.json",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=12)
    parser.add_argument("--prelude", type=float, action="append", default=[])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--target", type=float)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--earlier", type=float, default=0)
    args = parser.parse_args()
    if args.target is None:
        research(
            args.source,
            args.output,
            args.iterations,
            args.prelude,
            args.seed,
            args.resume,
            args.earlier,
        )
    else:
        research_target(
            args.source, args.output, args.iterations, args.prelude, args.seed, args.target
        )
