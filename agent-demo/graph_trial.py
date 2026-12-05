"""在小阶连通图中找反例，并用独立的精确实现复核证书。"""

import argparse
from functools import reduce
from hashlib import sha256
from itertools import combinations, permutations
import json
from operator import or_
from pathlib import Path

import networkx as nx

from wowii_catalog import DEGREE_TWO_TREE_RULE, TREE_RULE, TREE_RULES, parse_rule

RADIUS_LOWER_BOUND = "radius_periphery"


def minimum_total_dominating_set(graph):
    n = graph.number_of_nodes()
    masks = [sum(1 << v for v in graph[u]) for u in range(n)]
    universe = (1 << n) - 1
    return next(
        vertices
        for size in range(2, n + 1)
        for vertices in combinations(range(n), size)
        if reduce(or_, (masks[v] for v in vertices)) == universe
    )


def search_values(graph, rule):
    n = len(graph)
    domination = len(minimum_total_dominating_set(graph))
    if rule == RADIUS_LOWER_BOUND:
        eccentricities = nx.eccentricity(graph)
        diameter = max(eccentricities.values())
        periphery = [vertex for vertex, ecc in eccentricities.items() if ecc == diameter]
        eccentricity_b = max(nx.multi_source_dijkstra_path_length(graph, periphery).values())
        return domination, (min(eccentricities.values()) + eccentricity_b + 1) // 2
    if rule == "minimum_transmission":
        distance_sum = min(sum(row.values()) for _, row in nx.all_pairs_shortest_path_length(graph))
        return domination, (distance_sum + 5) // 3

    degrees = sorted(degree for _, degree in graph.degree())
    capacity = graph.number_of_edges()
    if rule in TREE_RULES:
        degrees = [n - 1 - value for value in reversed(degrees)]
        capacity = n * (n - 1) // 2 - capacity
    annihilation = 0
    while annihilation < n and sum(degrees[: annihilation + 1]) <= capacity:
        annihilation += 1
    if rule == TREE_RULE:
        leaves = {v for v, degree in graph.degree() if degree == 1}
        leaf_neighborhood = leaves | {u for v in leaves for u in graph[v]}
        return domination, annihilation - 1 + nx.number_connected_components(
            graph.subgraph(leaf_neighborhood)
        )
    if rule == DEGREE_TWO_TREE_RULE:
        degree_two = [v for v, degree in graph.degree() if degree == 2]
        components = nx.number_connected_components(graph.subgraph(degree_two))
        return domination, annihilation + (components + 1) // 2
    if rule == "annihilation_c4":
        masks = [sum(1 << v for v in graph[u]) for u in range(n)]
        c4_free = all((left & right).bit_count() < 2 for left, right in combinations(masks, 2))
        return domination, annihilation + int(c4_free)
    if rule == "annihilation_degree_two":
        return domination, annihilation + degrees.count(2)
    raise ValueError("未知图论规则")


def reference_values(graph, rule):
    n = len(graph)
    adjacent = [[graph.has_edge(i, j) for j in range(n)] for i in range(n)]
    domination = min(
        mask.bit_count()
        for mask in range(1, 1 << n)
        if all(any(row[j] and (mask >> j) & 1 for j in range(n)) for row in adjacent)
    )
    if rule in {"minimum_transmission", RADIUS_LOWER_BOUND}:
        distance = [
            [0 if i == j else 1 if adjacent[i][j] else n for j in range(n)] for i in range(n)
        ]
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    distance[i][j] = min(distance[i][j], distance[i][k] + distance[k][j])
        if rule == RADIUS_LOWER_BOUND:
            eccentricities = [max(row) for row in distance]
            diameter = max(eccentricities)
            indices = [j for j, ecc in enumerate(eccentricities) if ecc == diameter]
            eccentricity_b = max(min(row[j] for j in indices) for row in distance)
            quotient, remainder = divmod(min(eccentricities) + eccentricity_b, 2)
            return domination, quotient + (remainder != 0)
        smallest_sum = min(sum(row) for row in distance)
        quotient, remainder = divmod(smallest_sum, 3)
        return domination, 1 + quotient + (remainder != 0)

    grades = [sum(row) for row in adjacent]
    if rule in TREE_RULES:
        grades = [n - 1 - degree for degree in grades]
    capacity = sum(grades) // 2
    annihilation = max(
        len(subset)
        for size in range(n + 1)
        for subset in combinations(grades, size)
        if sum(subset) <= capacity
    )
    if rule == TREE_RULE:
        leaves = [v for v in range(n) if sum(adjacent[v]) == 1]
        vertices = {v for v in range(n) if v in leaves or any(adjacent[v][u] for u in leaves)}
        edges = sum(adjacent[u][v] for u, v in combinations(vertices, 2))
        # 诱导子图仍为森林，连通分量数等于顶点数减边数。
        return domination, annihilation - 1 + len(vertices) - edges
    if rule == DEGREE_TWO_TREE_RULE:
        vertices = [v for v in range(n) if sum(adjacent[v]) == 2]
        edges = sum(adjacent[u][v] for u, v in combinations(vertices, 2))
        return domination, annihilation + (len(vertices) - edges + 1) // 2
    if rule == "annihilation_c4":
        has_c4 = any(
            adjacent[a][b] and adjacent[b][c] and adjacent[c][d] and adjacent[d][a]
            for a, b, c, d in permutations(range(n), 4)
        )
        return domination, annihilation + (not has_c4)
    if rule == "annihilation_degree_two":
        return domination, annihilation + sum(grade == 2 for grade in grades)
    raise ValueError("未知图论规则")


def trial_graphs(rule, max_order):
    tree_only = rule in TREE_RULES
    limit = 12 if tree_only else 7
    if type(max_order) is not int or not 3 <= max_order <= limit:
        raise ValueError(f"搜索上限应为 3 至 {limit} 阶")
    min_order = 2 if rule == RADIUS_LOWER_BOUND else 3
    graphs = nx.graph_atlas_g()
    if tree_only:
        graphs = (
            graph for order in range(3, max_order + 1) for graph in nx.nonisomorphic_trees(order)
        )
    for index, graph in enumerate(graphs):
        n = len(graph)
        if not min_order <= n <= max_order or not nx.is_connected(graph):
            continue
        if rule == DEGREE_TWO_TREE_RULE and all(degree != 2 for _, degree in graph.degree()):
            continue
        yield (f"tree-{index}" if tree_only else graph.name), graph


def atlas_sweep(rule, max_order, evaluate):
    coverage = {}
    tightest = None
    lower_bound = rule == RADIUS_LOWER_BOUND
    min_order = 2 if lower_bound else 3
    for name, graph in trial_graphs(rule, max_order):
        n = len(graph)
        lhs, rhs = evaluate(graph, rule)
        gap = lhs - rhs if lower_bound else rhs - lhs
        row = coverage.setdefault(str(n), {"checked": 0, "minimum_slack": gap})
        row["checked"] += 1
        row["minimum_slack"] = min(row["minimum_slack"], gap)
        if tightest is None or gap < tightest["slack"]:
            tightest = {
                "atlas_graph": name,
                "order": n,
                "edges": sorted([min(u, v), max(u, v)] for u, v in graph.edges()),
                "total_domination": lhs,
                "bound": rhs,
                "slack": gap,
            }
    if set(coverage) != {str(n) for n in range(min_order, max_order + 1)}:
        raise ValueError("图谱缺少请求的阶数")
    return {
        "status": "counterexample" if tightest["slack"] < 0 else "no_counterexample_in_scope",
        "coverage": coverage,
        "checked": sum(row["checked"] for row in coverage.values()),
        "tightest": tightest,
    }


def solve(case, max_order, catalogue_hash):
    return {
        "schema_version": 1,
        "problem_id": case["id"],
        "rule": case["rule"],
        "catalogue_sha256": catalogue_hash,
        "max_order": max_order,
        "result": atlas_sweep(case["rule"], max_order, search_values),
    }


def verify_certificate(certificate, catalogue_raw):
    if certificate["schema_version"] != 1:
        raise ValueError("无法读取此版本的证书")
    if certificate["catalogue_sha256"] != sha256(catalogue_raw).hexdigest():
        raise ValueError("题库快照与证书的哈希不一致")
    records = json.loads(catalogue_raw)["conjecture"]
    matches = [entry for entry in records if str(entry["id"]) == certificate["problem_id"]]
    if (
        len(matches) != 1
        or not certificate["rule"]
        or parse_rule(matches[0]) != certificate["rule"]
    ):
        raise ValueError("证书中的不等式与题库原式不符")
    expected = atlas_sweep(certificate["rule"], certificate["max_order"], reference_values)
    if expected != certificate["result"]:
        raise ValueError("独立复算与证书不一致")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="带有证书和题库快照的运行目录")
    args = parser.parse_args()
    certificate = json.loads((args.run_dir / "graph-certificate.json").read_bytes())
    report = verify_certificate(
        certificate, (args.run_dir / "sources/conjectures.json").read_bytes()
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
