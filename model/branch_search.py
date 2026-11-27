"""改变前段出题，并通过离线排程和整数对抗树认证四机下界。"""

import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

HERE = Path(__file__).resolve().parent
REPO = HERE / "inputs"
if not REPO.is_dir():
    REPO = HERE.parent / "or-four-publication" / "repo"
if not (HERE / "adaptive_prefix.py").exists():
    sys.path[:0] = [str(REPO), str(HERE.parent / "or-four-alternatives")]
from adaptive_prefix import adaptive_tree  # noqa: E402
from refine_four_machine import add_prelude, load_reference, restore_certificate  # noqa: E402
from search_four_machines import certified_ratio, make_certificate, pack_at_capacity  # noqa: E402
from verify_four_machines import verify  # noqa: E402


def merge_prefix(nodes, sizes, count):
    """把开头两层合成四个等长作业，删去的时长并入保留的一层。"""
    for _ in range(count):
        first = nodes[0].variable
        second = nodes[4].variable
        if next(n.jobs for n in nodes if len(n.jobs) == 8) != (first,) * 4 + (second,) * 4:
            raise ValueError("仅相邻的两层等长前缀可以合并")
        sizes[second] += sizes[first]
        nodes = nodes[4:]
        for n in nodes:
            n.jobs = n.jobs[4:]
            n.loads = tuple(tuple(v for v in load if v != first) for load in n.loads)
            n.packing = tuple(tuple(i - 4 for i in group if i >= 4) for group in n.packing)
    return nodes, sizes


def tree(repo, depths, fresh, splits, seed_before=None, seed_split=None, merge=0):
    nodes, values = load_reference(repo / "baseline.json")
    for p in (0.45, 0.07):
        add_prelude(nodes, values, p)
    incumbent = restore_certificate(nodes, values, repo / "optimized_four_machine_certificate.json")
    if seed_split:
        incumbent = restore_certificate(nodes, values, seed_split)
    for split in splits:
        if not 0 < split <= 0.25:
            raise ValueError("切分比例应在 (0,1/4] 内")
        # 把首层四件各切出相同小件，先用四次分配迫使每机接收一份。
        first = nodes[0].variable
        size = round(values[first] * split)
        values[first] -= size
        add_prelude(nodes, values, size / 10**7)
        values[-1] = size
        for node in nodes[:8]:
            if node.loss:
                node.packing = tuple(tuple(range(m, len(node.jobs), 4)) for m in range(4))
        for node in nodes[8:]:
            if node.packing:
                node.packing = tuple(
                    tuple(i + 4 for i in part) + tuple(i for i in part if i < 4)
                    for part in node.packing
                )
    if seed_before:
        incumbent = restore_certificate(nodes, values, seed_before)
    if depths:
        nodes, values = adaptive_tree(nodes, values, depths)
    if fresh:
        # 不同早期响应到达原来同一后段节点时，也允许安排不同的后续时长。
        nodes, values = adaptive_tree(
            nodes, values, range(fresh, max(len(n.jobs) for n in nodes) + 1)
        )
    if certified_ratio(nodes, values) != incumbent:
        raise ValueError("初始树丢失原下界")
    if merge:
        nodes, values = merge_prefix(nodes, values, merge)
        used = sorted({n.variable for n in nodes})
        new = {key: i for i, key in enumerate(used)}
        for n in nodes:
            n.variable = new[n.variable]
            n.jobs = tuple(new[k] for k in n.jobs)
            n.loads = tuple(tuple(new[k] for k in group) for group in n.loads)
        values = [values[k] for k in used]
    return nodes, values


def stop_cost(node, sizes):
    return sizes[node.variable] + min(sum(sizes[j] for j in node.loads[m]) for m in node.loss)


def bundle_cost(node, sizes):
    return max(sum(sizes[node.jobs[i]] for i in group) for group in node.packing)


def pack_better(nodes, sizes, target, probes):
    """仅对紧停止节点更换分组，始终保留原分组作为可选证书。"""
    memo = {}
    changed = 0
    for node in nodes:
        if not node.loss:
            continue
        bound = bundle_cost(node, sizes)
        online = stop_cost(node, sizes)
        limit = online * target.denominator // target.numerator
        if limit >= bound:
            continue
        order = sorted(range(len(node.jobs)), key=lambda i: -sizes[node.jobs[i]])
        desc = tuple(sizes[node.jobs[i]] for i in order)
        floor = max(desc[0], (sum(desc) + 3) // 4)
        if floor >= bound:
            continue
        left = max(floor, limit)
        right = bound
        witness = None
        for _ in range(probes):
            cap = (
                left
                if witness is None and right == bound and left == max(floor, limit)
                else (left + right) // 2
            )
            if cap >= right:
                break
            key = desc, cap
            if key not in memo:
                memo[key] = pack_at_capacity(desc, cap)
            packed = memo[key]
            if packed:
                witness = packed
                right = max(sum(desc[i] for i in group) for group in packed)
                if right <= max(floor, limit):
                    break
            else:
                left = cap + 1
        if witness is not None:
            node.packing = tuple(tuple(order[i] for i in group) for group in witness)
            changed += 1
    return changed


def improve(nodes, sizes, ratio, width, fixed, fluid=0, first=0, quarters=0, radii=None):
    """围绕精确整数中心放大局部坐标，优化所有停止条件中的最小余量。"""
    data, rr, cc, rhs = [], [], [], []
    r = float(ratio)
    radii = radii if radii is not None else np.ones(len(sizes))
    largest_width = width * max(radii)
    for node in nodes:
        if not node.loss:
            continue
        for m in node.loss:
            online = Counter((*node.loads[m], node.variable))
            a = sum(sizes[j] * n for j, n in online.items())
            movable = fluid if len(node.jobs) > fluid else 0
            if quarters and movable:
                packs = []
                for group in node.packing:
                    blend = Counter()
                    for i in group:
                        blend[node.jobs[i]] += quarters if first <= i < movable else 4
                    packs.append((blend, 4))
            else:
                packs = [
                    (Counter(node.jobs[i] for i in group if not first <= i < movable), 1)
                    for group in node.packing
                ]
            if movable:
                packs.append((Counter(node.jobs), 4))
            for offline, divisor in packs:
                b = sum(sizes[j] * n for j, n in offline.items())
                av = a * divisor
                if not b or av * (1 - largest_width) > (r + width) * b * (1 + largest_width):
                    continue
                idx = len(rhs)
                rhs.append(
                    (av * ratio.denominator - b * ratio.numerator) / (ratio.denominator * b * width)
                )
                for j in online.keys() | offline.keys():
                    coef = (r * offline[j] - divisor * online[j]) * sizes[j] * radii[j] / b
                    if coef:
                        data.append(coef)
                        rr.append(idx)
                        cc.append(j)
                data.append(1.0)
                rr.append(idx)
                cc.append(len(sizes))
    bounds = [(-1, 1)] * len(sizes) + [(-1, 1)]
    bounds[fixed] = (0, 0)
    matrix = coo_matrix((data, (rr, cc)), shape=(len(rhs), len(bounds))).tocsr()
    objective = np.zeros(len(bounds))
    objective[-1] = -1
    result = linprog(objective, A_ub=matrix, b_ub=rhs, bounds=bounds, method="highs")
    if not result.success:
        return None, None
    candidate = [
        round(s * (1 + width * x * rad))
        for s, x, rad in zip(sizes, result.x[:-1], radii, strict=True)
    ]
    return candidate, result.x[-1] * width


def run(args):
    nodes, ints = tree(
        args.repo,
        args.depths,
        args.fresh,
        args.split,
        args.seed_before,
        args.seed_split,
        args.merge,
    )
    if args.resume:
        restore_certificate(nodes, ints, args.resume)
    sizes = (
        ints if args.resume or args.seed_before or args.seed_split else [s * 10000 for s in ints]
    )
    ratio = certified_ratio(nodes, sizes)
    best = ratio
    if args.early_weights:
        distinct = []
        for depth in range(4, 4 * len(args.early_weights) + 1, 4):
            history = next(n.jobs for n in nodes if len(n.jobs) == depth)
            group = set(history[-4:])
            if len(group) != 1:
                raise ValueError("改写段必须由等长四件层组成")
            distinct.append(group.pop())
        total = sum(sizes[k] for k in distinct)
        weight = sum(args.early_weights)
        allocations = [round(total * w / weight) for w in args.early_weights]
        allocations[-1] += total - sum(allocations)
        for k, v in zip(distinct, allocations, strict=True):
            sizes[k] = v
    print("树", len(nodes), "变量", len(sizes), "初始", ratio, flush=True)
    fixed = (
        next(n.variable for n in nodes if len(n.jobs) == args.anchor_at) if args.anchor_at else 0
    )
    radii = np.ones(len(sizes))
    for n in nodes:
        if len(n.jobs) <= args.early_radius_until:
            radii[n.variable] = args.early_radius
    for i in range(args.iterations):
        width = args.width[i % len(args.width)]
        goal = best + Fraction(str(args.target_delta))
        changed = pack_better(nodes, sizes, goal, args.probes)
        current = certified_ratio(nodes, sizes)
        proposal, delta = improve(nodes, sizes, current, width, fixed, radii=radii)
        if proposal is None:
            print("未找到线性规划可行解", i, flush=True)
            continue
        updated = certified_ratio(nodes, proposal)
        if updated >= current:
            sizes = proposal
        else:
            updated = current
        if args.fluid:
            base_packs = [n.packing for n in nodes]
            reference = sizes
            guided, _ = improve(
                nodes,
                sizes,
                updated,
                width,
                fixed,
                args.fluid[i % len(args.fluid)],
                args.fluid_start,
                args.quarters,
                radii,
            )
            if guided is not None:
                best_packs = base_packs
                for weight in (1.0, 0.25, 0.0625):
                    trial = [
                        x + round((y - x) * weight) for x, y in zip(reference, guided, strict=True)
                    ]
                    for n, pack in zip(nodes, base_packs, strict=True):
                        n.packing = pack
                    pack_better(nodes, trial, goal, args.probes)
                    test, _ = improve(
                        nodes, trial, certified_ratio(nodes, trial), width, fixed, radii=radii
                    )
                    if test is not None:
                        score = certified_ratio(nodes, test)
                        if score > updated:
                            sizes, updated = test, score
                            best_packs = [n.packing for n in nodes]
                for n, pack in zip(nodes, best_packs, strict=True):
                    n.packing = pack
        print(i, "分组变更", changed, "线性增量", delta, "整数下界", float(updated), flush=True)
        if updated > best:
            cert = make_certificate(nodes, sizes, updated)
            stats = verify(cert)
            args.output.write_text(json.dumps(cert, separators=(",", ":")), encoding="utf-8")
            best = updated
            print("独立验证", best, stats, flush=True)
    return best


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--depths", nargs="*", type=int, default=[])
    parser.add_argument("--fresh", type=int, default=0)
    parser.add_argument("--split", type=float, nargs="*", default=[])
    parser.add_argument("--early-weights", type=float, nargs="+")
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--seed-before", type=Path)
    parser.add_argument("--seed-split", type=Path)
    parser.add_argument("--merge", type=int, default=0)
    parser.add_argument("--fluid", type=int, nargs="+")
    parser.add_argument("--fluid-start", type=int, default=0)
    parser.add_argument("--quarters", type=int, choices=range(4), default=0)
    parser.add_argument("--anchor-at", type=int, default=0)
    parser.add_argument("--early-radius-until", type=int, default=0)
    parser.add_argument("--early-radius", type=float, default=1)
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--width", type=float, nargs="+", default=[0.0001, 0.001, 0.00001])
    parser.add_argument("--probes", type=int, default=4)
    parser.add_argument("--target-delta", type=float, default=0.000002)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args())
