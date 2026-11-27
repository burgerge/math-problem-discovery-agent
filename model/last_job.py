"""精确判断某个四机在线分配状态能否由一个末尾作业收尾。"""

from collections import defaultdict
from fractions import Fraction
from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if not (HERE / "search_four_machines.py").is_file():
    sys.path.insert(0, str(HERE.parent / "or-hard"))

from search_four_machines import pack_at_capacity  # noqa: E402
from verify_four_machines import offline_bound, verify  # noqa: E402


def companion_subsets(jobs, limit):
    """枚举体积合格的子集，只跳过相同作业时长导致的等价副本。"""
    groups = defaultdict(list)
    for i, job in enumerate(jobs):
        if job <= limit:
            groups[job].append(i)
    types = sorted(groups.items(), reverse=True)

    def extend(index, remaining, size, ids):
        if index == len(types):
            yield size, ids
            return
        job, positions = types[index]
        for count in range(1 + min(len(positions), remaining // job)):
            added = count * job
            yield from extend(index + 1, remaining - added, size + added, ids + positions[:count])

    yield from extend(0, limit, 0, [])


def last_job(jobs, least, ratio):
    """检查由新增作业产生的负载能否对所有机器选择达到给定比值。"""
    if not 1 < ratio < 4:
        raise ValueError("目标比值须严格介于 1 和 4")
    num, den = ratio.numerator, ratio.denominator
    total = sum(jobs)
    limit = (3 * den * least - (num - den) * total) // (4 * den - num)
    if limit < 0:
        return None
    for companion, selected in companion_subsets(jobs, min(limit, least - 1)):
        kept = sorted(set(range(len(jobs))) - set(selected), key=jobs.__getitem__, reverse=True)
        bound = (least - companion) * den // (num - den)
        if bound <= companion:
            continue
        sizes = (bound,) + tuple(jobs[i] for i in kept)
        witness = pack_at_capacity(sizes, bound)
        if witness is None:
            continue
        parts = [tuple(kept[j - 1] for j in part) for part in witness if 0 not in part]
        heaviest = max(sum(jobs[i] for i in part) for part in parts)
        assert heaviest > companion
        item = heaviest - companion
        return item, [tuple(selected) + (len(jobs),)] + parts
    return None


@cache
def capacity_witness(jobs, capacity):
    order = sorted(range(len(jobs)), key=jobs.__getitem__, reverse=True)
    witness = pack_at_capacity(tuple(jobs[i] for i in order), capacity)
    if witness is None:
        return None
    return [tuple(order[j] for j in part) for part in witness]


def repair(certificate, ratio):
    """使用更紧的离线排程或单个末尾作业补齐无法即时终止的分支。"""
    num, den = ratio.numerator, ratio.denominator
    original = certificate["nodes"]
    replacements = []
    depths = []
    missed = []
    methods = defaultdict(int)

    @cache
    def visit(node_id, jobs, loads):
        number = len(replacements)
        old = original[node_id]
        size = old["job"]
        jobs += (size,)
        old_children = old.get("continue", {})
        record = {"job": size}
        replacements.append(record)
        depths.append(len(jobs))
        if "offline" in old:
            record["offline"] = old["offline"]
        new_children = {}
        for load in sorted(set(loads)):
            changed = list(loads)
            changed[changed.index(load)] += size
            changed.sort()
            current = changed[-1]
            capacity = (den * current) // num
            if "offline" in record and offline_bound(record["offline"], jobs) <= capacity:
                continue
            immediate = capacity_witness(jobs, capacity)
            if immediate is not None:
                record["offline"] = immediate
                methods["即时改善"] += 1
                continue
            if str(load) in old_children:
                new_children[str(load)] = visit(old_children[str(load)], jobs, tuple(changed))
                continue
            extension = last_job(jobs, changed[0], ratio)
            if extension is None:
                missed.append((len(jobs), sum(jobs), tuple(changed)))
                continue
            job, packing = extension
            new_children[str(load)] = len(replacements)
            replacements.append({"job": job, "offline": packing})
            depths.append(len(jobs) + 1)
            methods["单作业延长"] += 1
        if new_children:
            record["continue"] = new_children
        return number

    visit(0, (), (0, 0, 0, 0))
    if missed:
        return None, missed, dict(methods)
    order = sorted(range(len(replacements)), key=depths.__getitem__)
    numbers = {old: new for new, old in enumerate(order)}
    ordered = []
    for i in order:
        node = replacements[i]
        if "continue" in node:
            node["continue"] = {load: numbers[j] for load, j in node["continue"].items()}
        ordered.append(node)
    repaired = {"ratio": [num, den], "nodes": ordered}
    verify(repaired)
    return repaired, missed, dict(methods)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("ratio", type=Fraction)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = json.loads(args.source.read_text(encoding="utf-8"))
    certificate, failed, methods = repair(source, args.ratio)
    print(f"紧离线与单作业方法 {methods}")
    if certificate is None:
        depths = defaultdict(int)
        insufficient_average = 0
        impossible_two = 0
        for depth, total, loads in failed:
            depths[depth] += 1
            if 3 * loads[0] < (args.ratio - 1) * total:
                insufficient_average += 1
                impossible_two += 4 * (args.ratio - 1) * total > (args.ratio + 8) * loads[1]
        print(
            f"仍失败 {dict(sorted(depths.items()))}，其中总时长必要条件排除 {insufficient_average}"
        )
        print(f"其中次小负载必要条件排除两作业延长 {impossible_two}")
    else:
        args.output.write_text(json.dumps(certificate, separators=(",", ":")), encoding="utf-8")
        print(verify(certificate))
