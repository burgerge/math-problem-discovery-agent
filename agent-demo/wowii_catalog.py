"""从 WOWII 官网选出可精确求值的题，并保存查新证据。"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html import unescape
import json
import os
import re
import subprocess
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

_github_token = None
_public_repositories = set()

CATALOG_BASE = "https://www.uhd.edu/academics/sciences/mathematics-statistics/wowii/files/"
BLAIR_ROOT = (
    "https://raw.githubusercontent.com/derekblair/math-proofs/"
    "af6904cc3fa537b5c4dcea9561b24b69177c6ee1/research/lean-verified-2026-11-25/"
)
PALOMAR = "https://data.palomar-registry.org/api/v1/results"
CROSSREF = "https://api.crossref.org/works"
VILLAGE = "https://gitlab.com/ai-village-agents/village/graffiti-verification"
VILLAGE_RAW = VILLAGE + "/-/raw/main/README.md"
PREFIX = "if g is a simple connected graph such that n(g)> 2, then γt(g) ≤ "
TREE_RULE = "complement_annihilation_leaf_components"
DEGREE_TWO_TREE_RULE = "complement_annihilation_degree_two_components"
TREE_RULES = {TREE_RULE, DEGREE_TWO_TREE_RULE}
PORTFOLIO_RULES = {"radius_periphery", *TREE_RULES}
RULES = {
    "annihilation_c4": (
        "annihilation(g)+ χc4(g)",
        {73, 89, 94},
        "总支配数 ≤ 湮灭数 + 无四环指示量",
        "annihilation number C4-free total domination",
    ),
    "annihilation_degree_two": (
        "annihilation(g)+ |s|, where s is the set of vertices of degree two",
        {89, 94},
        "总支配数 ≤ 湮灭数 + 度为二的顶点数",
        "annihilation number degree two total domination",
    ),
    "minimum_transmission": (
        "ceil[1 + tdistmin(v)/3]",
        {79, 94},
        "总支配数 ≤ 向上取整(1 + 最小顶点距离和 / 3)",
        "minimum total distance transmission total domination",
    ),
    "radius_periphery": (
        "if g is a simple connected graph, then γt(g) ≥ 0.5*[radius(g) + ecc(b)]",
        {13, 21, 52, 55, 94},
        "总支配数 ≥ 向上取整((图的半径 + 周边顶点集的偏心率) / 2)",
        "total domination radius periphery eccentricity",
    ),
    TREE_RULE: (
        "if t is a tree on n > 2 vertices, then γt ≤ a(complement(t)) -1 + number of "
        "components of <n(l) ∪ l >, where l is the set of leaves of t",
        {31, 89, 94, 117},
        "总支配数 ≤ 补图的湮灭数 − 1 + 叶与其邻居诱导子图的连通分量数",
        "total domination tree complement annihilation number leaf support components",
    ),
    DEGREE_TWO_TREE_RULE: (
        "if t is a tree on n > 2 vertices with degree 2 vertices, then γt ≤ a(complement(t))+ "
        "⌈half of number of components of <d2>⌉, where d2={v| deg(v) = 2}",
        {31, 89, 94, 117},
        "总支配数 ≤ 补图的湮灭数 + 向上取整(度为二顶点诱导子图的分量数 / 2)",
        "total domination tree complement annihilation number degree two components",
    ),
}
REVIEW_LANGUAGE = re.compile(
    r"\b(?:sent|submitted|provides?|published)\b.{0,90}\b(?:proof|counterexample|refutation)\b",
    re.IGNORECASE,
)


def plain(html):
    return " ".join(unescape(re.sub(r"<[^>]*>", "", html)).split())


def parse_rule(entry):
    raw = entry["statement"].replace(
        '<span style="text-decoration: overline">T</span>', "complement(T)"
    )
    # 未审核的排版可能承载补图、上下标等数学语义，先检查再转写。
    if re.search(r"<(?!/?(?:p|i|em|sub)\s*>)", raw, re.I):
        return None
    statement = plain(raw).casefold().removesuffix(".")
    for key, (rhs, definitions, _, _) in RULES.items():
        expected = rhs if key in PORTFOLIO_RULES else PREFIX + rhs
        if statement == expected and definitions <= set(entry.get("definitions", [])):
            return key
    return None


def use_github_login():
    global _github_token
    environment = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
    try:
        output = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            env=environment,
            text=True,
            capture_output=True,
            check=True,
            timeout=12,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError("读取已登录的 GitHub 凭据失败") from error
    fields = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
    if not fields.get("password"):
        raise ValueError("Git 凭据管理器没有返回 GitHub 凭据")
    _github_token = fields["password"]


def github_logged_in():
    return bool(_github_token)


def public_request(url):
    request = Request(url, headers={"User-Agent": "WOWII-Research-Agent-Demo/1.0"})
    parts = urlsplit(url)
    if _github_token and parts.scheme == "https" and parts.netloc == "api.github.com":
        if parts.path.startswith("/search/"):
            query = parse_qs(parts.query).get("q", [""])[0]
            if not query.endswith(" is:public"):
                raise ValueError("认证 GitHub 查询缺少公开可见性限制")
        elif parts.path.startswith("/repos/"):
            owner, name, *_ = parts.path[7:].split("/")
            repository = f"{owner}/{name}"
            if repository not in _public_repositories:
                meta = Request(f"https://api.github.com/repos/{repository}")
                meta.add_unredirected_header("Authorization", f"Bearer {_github_token}")
                with urlopen(meta, timeout=15) as response:
                    value = json.loads(response.read(100_000))
                if value.get("visibility") != "public" or value.get("private") is not False:
                    raise PermissionError("引用仓库未确认公开")
                _public_repositories.add(repository)
        else:
            raise ValueError("不支持的认证 GitHub API 入口")
        request.add_unredirected_header("Authorization", f"Bearer {_github_token}")
        request.add_header("Accept", "application/vnd.github+json")
    return request


def capture(directory, filename, url, *, max_bytes=2_000_000):
    request = public_request(url)
    with urlopen(request, timeout=15) as response:
        raw = response.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"响应超过 {max_bytes} 字节：{url}")
    (directory / filename).write_bytes(raw)
    return raw, {"url": url, "file": filename, "sha256": sha256(raw).hexdigest()}


def blair_claims(index):
    pattern = r"^\| Graffiti\.pc #(\d+[a-z]?), (proof|counterexample) \| \[[^\]]+\]\(([^)]+)\)"
    claims = {
        problem_id: {"claim": claim, "source": BLAIR_ROOT + target}
        for problem_id, claim, target in re.findall(pattern, index, re.M)
    }
    if not claims:
        raise ValueError("未能解析 Blair 固定版本的 Graffiti 结果索引")
    return claims


def village_claims(readme):
    # 仅把带有题号和证明或反例措辞的章节标题用作阻断证据。
    pattern = (
        r"^#{2,4}\s+(?=[^\n]*\b(?:WOW\s*(?:II|2)|Written on the Wall II)\b)"
        r"(?=[^\n]*\b(?:false|disprov\w*|refut\w*|prov\w*|counterexamples?)\b)"
        r"[^\n]*?(?:Conjecture\s*#?|WOW\s*(?:II|2)\s*#?)\s*(\d+[a-z]?)\b[^\n]*"
    )
    return {
        match[1].lower(): {"source": VILLAGE, "heading": match[0]}
        for match in re.finditer(pattern, readme, flags=re.I | re.M)
    }


def screen(catalog, comments, prior, village=None, *, include_portfolio_rules=False):
    commentary = {str(item["id"]): item["comment"] for item in comments["comments"]}
    counts = Counter()
    eligible = []
    exclusions = []
    for entry in catalog["conjecture"]:
        if 94 not in entry.get("definitions", []):
            continue
        problem_id = str(entry["id"])
        annotated = entry.get("comment", []) + commentary.get(problem_id, [])
        rule = parse_rule(entry)
        if rule in PORTFOLIO_RULES and not include_portfolio_rules:
            rule = None
        if village and problem_id in village:
            status = "village_result"
        elif problem_id in prior:
            status = "blair_result"
        elif entry["status"] != "open" or entry.get("counterexample-urls"):
            status = "official_closed"
        elif entry.get("substatus") or any(REVIEW_LANGUAGE.search(plain(s)) for s in annotated):
            status = "official_review"
        elif rule is None:
            status = "unsupported_statement"
        else:
            status = "searchable"
            eligible.append({"id": problem_id, "rule": rule, "formula": RULES[rule][2]})
        counts[status] += 1
        if status == "blair_result" or (rule and status != "searchable"):
            exclusions.append(
                {
                    "id": problem_id,
                    "status": status,
                    "blair": prior.get(problem_id),
                    "village": (village or {}).get(problem_id),
                }
            )
    return {"counts": dict(counts), "exclusions": exclusions, "eligible": eligible}


def literature(directory, case):
    problem_id, rule = case["id"], case["rule"]
    registry_query = "Graffiti " + problem_id
    terms = f"Graffiti conjecture {problem_id} {RULES[rule][3]}"
    registry, registry_source = capture(
        directory, f"palomar-{problem_id}.json", PALOMAR + "?" + urlencode({"q": registry_query})
    )
    papers, papers_source = capture(
        directory,
        f"crossref-{problem_id}.json",
        CROSSREF
        + "?"
        + urlencode({"query.bibliographic": terms, "rows": 4, "select": "title,URL"}),
    )
    registry = json.loads(registry)
    articles = [
        {"title": plain(item["title"][0]), "url": item["URL"]}
        for item in json.loads(papers)["message"]["items"]
        if item.get("title") and item.get("URL")
    ]
    # 按题号的登记命中和标题明确提及同题的论文都保留给进一步复查。
    exact_title = re.compile(
        r"\b(?:graffiti(?:\.pc)?|wow\s*ii)\s*(?:(?:conjecture|problem)\s*)?#?\s*"
        + re.escape(problem_id)
        + r"\b",
        re.IGNORECASE,
    )
    hits = [str(entry["id"]) for entry in registry["entries"]]
    return {
        **case,
        "status": (
            "external_review"
            if hits or any(exact_title.search(article["title"]) for article in articles)
            else "eligible_for_experiment"
        ),
        "palomar": {"query": registry_query, "hits": hits, **registry_source},
        "crossref": {"query": terms, "papers": articles, **papers_source},
    }


def observe_public(directory, *, include_literature=True, include_village=False):
    requests = {
        "conjectures.json": CATALOG_BASE + "conjectures.json",
        "comments.json": CATALOG_BASE + "comments.json",
        "definitions.json": CATALOG_BASE + "definitions.json",
        "blair-index.md": BLAIR_ROOT + "README.md",
    }
    with ThreadPoolExecutor(max_workers=5) as executor:
        outputs = {
            name: executor.submit(capture, directory, name, url) for name, url in requests.items()
        }
        if include_village:
            filename = "village-index.md"
            outputs[filename] = executor.submit(
                capture, directory, filename, VILLAGE_RAW, max_bytes=12_000_000
            )
        loaded = {name: future.result() for name, future in outputs.items()}
    catalogue = json.loads(loaded["conjectures.json"][0])
    comments = json.loads(loaded["comments.json"][0])
    definitions = json.loads(loaded["definitions.json"][0])["definition"]
    available_defs = {item["id"] for item in definitions}
    scope = [
        rule for key, rule in RULES.items() if not include_literature or key not in PORTFOLIO_RULES
    ]
    if any(not rule[1] <= available_defs for rule in scope):
        raise ValueError("官网定义索引缺少求解器需要的定义")
    village = None
    if include_village:
        village = village_claims(loaded["village-index.md"][0].decode("utf-8"))
        if not village:
            raise ValueError("未能解析 AI Village 的 WOWII 结果标题")
    screening = screen(
        catalogue,
        comments,
        blair_claims(loaded["blair-index.md"][0].decode("utf-8")),
        village,
        include_portfolio_rules=not include_literature,
    )
    checked = screening["eligible"]
    if include_literature:
        with ThreadPoolExecutor(max_workers=3) as executor:
            checked = list(executor.map(lambda case: literature(directory, case), checked))
    return {
        "catalogue_entries": len(catalogue["conjecture"]),
        "sources": [meta for _, meta in loaded.values()],
        "counts": screening["counts"],
        "exclusions": screening["exclusions"],
        "checked": checked,
    }
