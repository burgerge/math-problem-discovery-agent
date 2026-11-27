"""固定作业时长与后继，计算对抗者在每次响应后选择停止或继续的值。"""

from fractions import Fraction
from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if not (HERE / "search_four_machines.py").is_file():
    sys.path.insert(0, str(HERE.parent / "or-four-publication" / "repo"))
from search_four_machines import sorted_optimal_packing  # noqa: E402
from verify_four_machines import verify  # noqa: E402


def optimize_stops(certificate, responses=None):
    nodes = certificate["nodes"]
    records = [node.copy() for node in nodes]
    states = {}
    moves = {}

    @cache
    def value(i, history, loads):
        if states.setdefault(i, (history, loads)) != (history, loads):
            raise ValueError("同一节点收到不同的历史或负载")
        node = nodes[i]
        job = node["job"]
        jobs = history + (job,)
        order = sorted(range(len(jobs)), key=jobs.__getitem__, reverse=True)
        optimum, parts = sorted_optimal_packing(tuple(jobs[j] for j in order))
        records[i]["offline"] = [[order[j] for j in part] for part in parts]
        choices = []
        for load in sorted(set(loads)):
            cost = max(loads[-1], load + job)
            stop = Fraction(cost, optimum)
            child = node.get("continue", {}).get(str(load))
            if child is not None:
                if not i < child < len(nodes):
                    raise ValueError("非法后继节点")
                after = list(loads)
                after[after.index(load)] += job
                stop = max(stop, value(child, jobs, tuple(sorted(after))))
            choices.append((stop, load))
        amount, moves[i] = min(choices)
        return amount

    result = value(0, (), (0, 0, 0, 0))
    output = {"ratio": [result.numerator, result.denominator], "nodes": records}
    verify(output)
    if responses is not None:
        i = 0
        while i is not None:
            responses.append(moves[i])
            i = nodes[i].get("continue", {}).get(str(moves[i]))
    return output


if __name__ == "__main__":
    source, destination, *route_file = map(Path, sys.argv[1:])
    route = []
    certificate = optimize_stops(json.loads(source.read_text(encoding="utf-8")), route)
    destination.write_text(json.dumps(certificate, separators=(",", ":")), encoding="utf-8")
    bound = Fraction(*certificate["ratio"])
    print(bound, float(bound), verify(certificate))
    if route_file:
        route_file[0].write_text(json.dumps(route), encoding="utf-8")
