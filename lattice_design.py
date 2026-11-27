"""在给定竞比下反推整数作业时长，使整个构造的最大单件尽可能小。"""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix, csr_matrix, eye, hstack, vstack

HERE = Path(__file__).resolve().parent
BASE = HERE / "model"
if not BASE.is_dir():
    BASE = HERE.parent / "or-four-branch" / "release" / "four-machine-branch"
sys.path.insert(0, str(BASE))
from branch_search import REPO, tree  # noqa: E402
from refine_four_machine import restore_certificate  # noqa: E402
from search_four_machines import certified_ratio, linear_problem, make_certificate  # noqa: E402
from verify_four_machines import verify  # noqa: E402


def get_model(source):
    nodes, sizes = tree(REPO, [], 0, [])
    restore_certificate(nodes, sizes, source)
    return nodes, sizes


def inverse(nodes, sizes, target, time_limit, maximum, prefix, slack):
    n = len(sizes)
    slope, intercept, indices, pointers, shape = linear_problem(nodes, n)
    matrix = csr_matrix((float(target) * slope + intercept, indices, pointers), shape=shape)
    matrix.sum_duplicates()
    matrix.eliminate_zeros()
    # 连续变量按最近整数舍入，逐行预留所有可能的不利舍入误差。
    fixed = {nd.variable for nd in nodes if len(nd.jobs) <= prefix}
    integers = np.array([int(i in fixed) for i in range(n)])
    error = abs(matrix) @ (0.5 * (1 - integers)) * slack
    rows = matrix.shape[0]
    top = hstack([matrix, coo_matrix((rows, 1))], format="csr")
    below = hstack([eye(n), -np.ones((n, 1))], format="csr")
    cons = LinearConstraint(vstack([top, below], format="csr"), -np.inf, np.r_[-error, np.zeros(n)])
    lower = np.r_[np.ones(n), 1]
    upper = np.full(n + 1, maximum, dtype=float)
    ans = milp(
        np.r_[np.zeros(n), 1],
        integrality=np.r_[integers, 0],
        bounds=Bounds(lower, upper),
        constraints=cons,
        options={"time_limit": time_limit, "mip_rel_gap": 0.01, "presolve": True},
    )
    print(ans.message, getattr(ans, "mip_dual_bound", None), flush=True)
    if ans.x is None:
        return None
    v = [round(x) for x in ans.x[:-1]]
    ratio = certified_ratio(nodes, v)
    cert = make_certificate(nodes, v, ratio)
    stats = verify(cert)
    print("最大作业", max(v), "证书比值", ratio, float(ratio), stats, flush=True)
    return cert


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Fraction)
    p.add_argument("out", type=Path)
    p.add_argument("--seconds", type=float, default=45)
    p.add_argument("--maximum", type=int, default=10**8)
    p.add_argument("--prefix", type=int, default=28)
    p.add_argument("--slack", type=float, default=1.001)
    a = p.parse_args()
    model, values = get_model(a.source)
    result = inverse(model, values, a.target, a.seconds, a.maximum, a.prefix, a.slack)
    if result is not None:
        a.out.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
