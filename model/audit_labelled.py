"""按四台有编号的机器重放全部路径，并独立检查整数证书。"""

from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys


def audit(cert):
    num, den = cert["ratio"]
    if type(num) is not int or type(den) is not int or not 0 < den <= num:
        raise ValueError("竞比格式错误")
    nodes = cert["nodes"]
    incoming = {0: Counter({(0, 0, 0, 0): 1})}
    histories = {0: ()}
    finish = Counter()
    minimum = None
    states = largest = reachable = 0
    for idx, node in enumerate(nodes):
        if idx not in incoming:
            continue
        reachable += 1
        waiting = incoming.pop(idx)
        states += len(waiting)
        job = node["job"]
        if type(job) is not int or job <= 0:
            raise ValueError("作业时长必须是正整数")
        largest = max(largest, job)
        jobs = histories.pop(idx) + (job,)
        bound = None
        if "offline" in node:
            parts = node["offline"]
            seen = [pos for group in parts for pos in group]
            if len(parts) != 4 or Counter(seen) != Counter(range(len(jobs))):
                raise ValueError("离线排程未完整划分前缀")
            bound = max(sum(jobs[pos] for pos in group) for group in parts)
        for loads, paths in waiting.items():
            for machine in range(4):
                updated = list(loads)
                updated[machine] += job
                cost = max(updated)
                if bound is not None and den * cost >= num * bound:
                    finish[len(jobs)] += paths
                    ratio = Fraction(cost, bound)
                    minimum = ratio if minimum is None else min(minimum, ratio)
                    continue
                child = node.get("continue", {}).get(str(loads[machine]))
                if type(child) is not int or not idx < child < len(nodes):
                    raise ValueError(f"节点 {idx} 的机器 {machine} 响应未获覆盖")
                if histories.setdefault(child, jobs) != jobs:
                    raise ValueError("合并节点的已到达作业时长不一致")
                if child not in incoming:
                    incoming[child] = Counter()
                incoming[child][tuple(updated)] += paths
    if incoming or not finish:
        raise ValueError("仍有待检查状态")
    return dict(
        claimed=str(Fraction(num, den)),
        minimum=str(minimum),
        reachable_nodes=reachable,
        labelled_states=states,
        maximum_jobs=max(finish),
        maximum_job=largest,
        terminal_paths=dict(sorted(finish.items())),
    )


if __name__ == "__main__":
    record = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(audit(record), indent=2))
