"""只搜索最轻、次轻机器的两步补救，输出覆盖四台机器的完整后缀。"""

from fractions import Fraction
import json
import sys

from route_windows import BASE, HERE, first_durations
from search_four_machines import pack_at_capacity, sorted_optimal_packing
from verify_four_machines import offline_bound


def single_tail(jobs, least, ratio):
    # 给末件单独留一台机器，前三台的可行划分足以构造末件时长。
    c = least * ratio.denominator // (ratio.numerator - ratio.denominator)
    if c <= 0 or sum(jobs) > 3 * c or max(jobs) > c:
        return None
    order = sorted(range(len(jobs)), key=jobs.__getitem__, reverse=True)
    packing = pack_at_capacity((c,) + tuple(jobs[i] for i in order), c)
    if packing is None:
        return None
    parts = [[order[q - 1] for q in part] for part in packing if 0 not in part]
    y = max(sum(jobs[q] for q in part) for part in parts)
    return dict(job=y, offline=parts + [[len(jobs)]])


def try_probe(jobs, loads, x, target):
    js = jobs + (x,)
    order = sorted(range(len(js)), key=js.__getitem__, reverse=True)
    immediate = None
    continuations = {}
    # 决策只看最轻、次轻两种落点，之后显式展开完整证书。
    for load in sorted(set(sorted(loads)[:2])):
        a = list(loads)
        a[a.index(load)] += x
        capacity = max(a) * target.denominator // target.numerator
        if immediate is not None and offline_bound(immediate, js) <= capacity:
            continue
        if sum(js) <= 4 * capacity:
            packed = pack_at_capacity(tuple(js[t] for t in order), capacity)
            if packed is not None:
                immediate = [[order[i] for i in part] for part in packed]
                continue
        low = min(a)
        if low not in continuations:
            continuations[low] = single_tail(js, low, target)
        if continuations[low] is None:
            return None
    root = dict(job=x)
    if immediate is not None:
        root["offline"] = immediate
    nodes = [root]
    for load in sorted(set(loads)):
        a = list(loads)
        a[a.index(load)] += x
        if (
            immediate
            and offline_bound(immediate, js) * target.numerator <= max(a) * target.denominator
        ):
            continue
        root.setdefault("continue", {})[str(load)] = len(nodes)
        nodes.append(continuations[min(a)])
    return nodes


def search(jobs, loads, target, old, samples=48):
    opt, _ = sorted_optimal_packing(tuple(sorted(jobs, reverse=True)))
    intervals = first_durations(loads, opt, target, 2)
    cand = {old}
    for low, high in intervals:
        if high is None:
            continue
        for i in range(samples + 1):
            t = low + (high - low) * i / samples
            cand.update((max(1, t.__ceil__()), max(1, t.__floor__())))
    for x in sorted(cand, key=lambda k: abs(k - old)):
        result = try_probe(jobs, loads, x, target)
        if result:
            return result
    return None


def run():
    cert = json.loads((BASE / "certificate.json").read_text())
    route = json.loads((BASE / "response-path.json").read_text())
    i, history, loads = 0, (), [0] * 4
    for load in route[:35]:
        row = cert["nodes"][i]
        history += (row["job"],)
        loads[loads.index(load)] += row["job"]
        loads.sort()
        i = row["continue"][str(load)]
    ratios = {}
    for s in sys.argv[1:] or ["1.73252", "1.73255", "1.7326"]:
        target = Fraction(s)
        probe = search(history, loads, target, cert["nodes"][i]["job"])
        if probe:
            ratios[s] = probe
        print(s, bool(probe), flush=True)
    (HERE / "two-move-results.json").write_text(
        json.dumps(dict(jobs=history, loads=loads, node=i, successes=ratios)), encoding="utf-8"
    )


if __name__ == "__main__":
    run()
