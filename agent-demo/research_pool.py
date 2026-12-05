"""从公开题库构建按领域和关注度分层的候选池。"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import re
from urllib.parse import quote, urlencode

import yaml

from mathoverflow_catalog import mathoverflow_views, sample_mathoverflow
from wowii_catalog import (
    CATALOG_BASE,
    DEGREE_TWO_TREE_RULE,
    RULES,
    TREE_RULE,
    capture,
    observe_public,
)

LEFT_TO_SOLVE = "https://lefttosolve.com"
ERDOS_REGISTRY = "https://raw.githubusercontent.com/teorth/erdosproblems/main/data/problems.yaml"
DOMAINS = {
    "graph-theory": {"source": "Written on the Wall II"},
    "combinatorics": {"field": "Combinatorics"},
    "number-theory": {"field": "Number Theory"},
    "algebra-geometry": {"field": "Algebraic Geometry"},
    "analysis": {"field": "Functional Analysis"},
    "probability": {"field": "Probability"},
    "computer-science": {"field": "Computer Science"},
    "optimization": {"source": "Optimization Constants"},
}
ATTENTIONS = ("high", "active", "long-tail", "unmeasured")
VIEWS = ("famous", "active", "easiest")
PAGE_SIZE = 4
LOCAL_RESULTS = {
    "mo:488560": "mo-488560/verification.json",
}
PRIOR_DERIVATIONS = {"wowii:344": "https://math1um.github.io/Research/r08.pdf#page=3"}
PRIOR_PUBLICATIONS = {
    "mo:357765": "https://lefttosolve.com/p/oeis-a007097",
    "wowii:310": (
        "https://github.com/vjdad4m/maths/commit/034e1c57c6ae999934779dabe55c821cd78230a7"
    ),
    "wowii:343": (
        "https://github.com/levzzz5154/open-problems-lean/blob/"
        "5fac952e5ea3aebe76ece3fc5f32999e99a34d87/Graffiti343.lean"
    ),
}
EXACT_SCOPES = {
    "radius_periphery": (
        "有限简单连通图，至少两个顶点。B 是最大偏心率顶点的集合，"
        "ecc(B) 是顶点到 B 的最短距离的最大值。"
    ),
    TREE_RULE: "有至少三个顶点的有限树，叶是度为一的顶点。",
    DEGREE_TWO_TREE_RULE: "有至少三个顶点、且有度为二顶点的有限树。",
}
WOWII_ALIAS = re.compile(r"WrittenOnTheWallII\.GraphConjecture(\d+[a-z]?)\.conjecture\1")
ERDOS_ROOT = re.compile(r"Erdos(\d+)\.erdos_\1$", re.IGNORECASE)
MO_ALIAS = re.compile(r"mo-(\d+)")


def attention(card):
    fame, live, prize = card.get("fame"), card.get("liveAgents"), card.get("prize")
    landmark = card.get("source") in {"Millennium Prize", "Hilbert's Problems"}
    has_prize = bool(prize) and str(prize).casefold() not in {"0", "$0", "no", "none"}
    if landmark or has_prize or (fame or 0) >= 80 or (live or 0) >= 2:
        tier = "high"
    elif (fame or 0) >= 45 or live:
        tier = "active"
    elif fame is None and live is None:
        tier = "unmeasured"
    else:
        tier = "long-tail"
    return {"tier": tier, "fame": fame, "live_agents": live, "prize": prize, "landmark": landmark}


def normalize_left(card, domain):
    native_id = card["id"]
    alias = WOWII_ALIAS.fullmatch(native_id)
    erdos = ERDOS_ROOT.fullmatch(native_id)
    mathoverflow = MO_ALIAS.fullmatch(native_id)
    identifier = f"lts:{native_id}"
    if alias:
        identifier = f"wowii:{alias[1]}"
    elif mathoverflow:
        identifier = f"mo:{mathoverflow[1]}"
    return {
        "id": identifier,
        "native_id": native_id,
        "erdos_number": erdos[1] if erdos else None,
        "title": card["title"],
        "statement": card.get("statement") or card.get("excerpt") or "",
        "formal_statement": card.get("lean") or "",
        "source": "left-to-solve",
        "source_collection": card.get("source"),
        "url": f"{LEFT_TO_SOLVE}/p/{quote(native_id, safe='')}",
        "original_url": card.get("ref"),
        "domains": ["graph-theory" if alias else domain],
        "source_fields": card.get("fields", []),
        "attention": attention(card),
        "difficulty": card.get("difficulty"),
        "source_status": card.get("kind"),
        "platform_solved": bool(card.get("solved") or card.get("solution")),
        "platform_reduction": bool(card.get("steps")),
    }


def merge_cards(cards):
    merged = {}
    for card in cards:
        previous = merged.get(card["id"])
        if previous is None:
            card["source_urls"] = card.get("source_urls", [card["url"]])
            merged[card["id"]] = card
            continue
        if card["source"] == "mathoverflow" and (
            previous["source"] != "mathoverflow"
            or card["mathoverflow"]["revision_time"] > previous["mathoverflow"]["revision_time"]
        ):
            merged[card["id"]] = card
            previous, card = card, previous
        previous["domains"] = sorted(set(previous["domains"] + card["domains"]))
        previous["source_urls"] = sorted(
            set(
                previous.get("source_urls", [previous["url"]])
                + card.get("source_urls", [card["url"]])
            )
        )
        if previous["source"] == "wowii" and card["source"] == "left-to-solve":
            previous["native_id"] = card["native_id"]
            previous["attention"] = card["attention"]
        previous["platform_solved"] |= card["platform_solved"]
        previous["platform_reduction"] |= card["platform_reduction"]
    return list(merged.values())


def sample_left(directory, domain, sampling, offset=0):
    args = {
        **DOMAINS[domain],
        "kind": "open",
        "sort": sampling,
        "limit": PAGE_SIZE,
        "full": 1,
        "offset": offset,
    }
    url = f"{LEFT_TO_SOLVE}/api/problems?{urlencode(args)}"
    page = {"provider": "left-to-solve", "domain": domain, "sample": sampling, "offset": offset}
    try:
        raw, meta = capture(directory, f"left-{domain}-{sampling}-{offset}.json", url)
        response = json.loads(raw)
        items = response["items"]
        total = int(response["total"])
    except (OSError, ValueError, TypeError, KeyError) as error:
        return [], {**page, "url": url, "error": str(error)}
    cards = [
        normalize_left(item, domain)
        for item in items
        if item["kind"] == "open" and not re.search(r"\.R\d+\.H\d+", item["id"])
    ]
    return cards, {
        **meta,
        **page,
        "reported_total": total,
        "returned": len(items),
    }


def collect_portfolio(directory, field=None, *, source=None, topical=False):
    requested = [field] if field else list(DOMAINS)
    with ThreadPoolExecutor(max_workers=5) as pool:
        catalogue = (
            pool.submit(observe_public, directory, include_literature=False, include_village=True)
            if source is None and "graph-theory" in requested
            else None
        )
        erdos = (
            pool.submit(capture, directory, "erdos-problems.yaml", ERDOS_REGISTRY)
            if source is None
            else None
        )
        feeds = [
            pool.submit(sample_left, directory, domain, sampling)
            for domain in requested
            for sampling in VIEWS
            if source is None
        ]
        feeds.extend(
            pool.submit(sample_mathoverflow, directory, domain, view)
            for domain in requested
            for view in mathoverflow_views(domain, topical=topical)
        )
        wowii = catalogue.result() if catalogue else None
        erdos_data, erdos_source = erdos.result() if erdos else (b"[]", None)
        pages = [feed.result() for feed in feeds]

    cards = []
    if wowii:
        for case in wowii["checked"]:
            problem_id = case["id"]
            cards.append(
                {
                    **case,
                    "id": f"wowii:{problem_id}",
                    "problem_id": problem_id,
                    "title": f"WOWII {problem_id} · {case['formula']}",
                    "statement": EXACT_SCOPES.get(case["rule"], "有至少三个顶点的有限简单连通图。")
                    + case["formula"]
                    + "。",
                    "formal_statement": "",
                    "source": "wowii",
                    "native_id": None,
                    "erdos_number": None,
                    "url": CATALOG_BASE + "conjectures.json",
                    "original_url": None,
                    "domains": ["graph-theory"],
                    "attention": attention({}),
                    "source_status": "open",
                    "platform_solved": False,
                    "platform_reduction": False,
                    "difficulty": None,
                    "topic_search": RULES[case["rule"]][3],
                }
            )
    observation = {
        "catalogue_sources": [erdos_source] if erdos_source else [],
        "wowii": wowii,
        "candidates": cards,
    }
    add_pages(observation, pages, erdos_data)
    return observation


def add_pages(observation, pages, erdos_data):
    registry = {str(x["number"]): x for x in yaml.safe_load(erdos_data)}
    pool = merge_cards(observation["candidates"] + [card for page, _ in pages for card in page])
    wowii = observation["wowii"]
    known_wowii = {f"wowii:{x['id']}": x["status"] for x in wowii["exclusions"]} if wowii else {}
    for entry in pool:
        local = LOCAL_RESULTS.get(entry["id"])
        erdos_row = registry.get(entry["erdos_number"], {})
        informal = erdos_row.get("informal_status", {}).get("state")
        formal = erdos_row.get("formal_status", {}).get("state")
        entry["catalogue_decision"] = "candidate"
        if entry["id"] in PRIOR_PUBLICATIONS:
            entry["catalogue_decision"] = "published_proof_exists"
            entry["prior_evidence"] = PRIOR_PUBLICATIONS[entry["id"]]
        elif local:
            entry["catalogue_decision"] = "local_result_exists"
            entry["local_evidence"] = local
        elif entry["id"] in PRIOR_DERIVATIONS:
            entry["catalogue_decision"] = "derived_from_prior"
            entry["prior_evidence"] = PRIOR_DERIVATIONS[entry["id"]]
        elif entry["id"] in known_wowii:
            entry["catalogue_decision"] = known_wowii[entry["id"]]
        elif informal in {"proved", "disproved", "solved"}:
            entry["catalogue_decision"] = "solved_in_erdos_registry"
        elif entry["platform_solved"]:
            entry["catalogue_decision"] = "platform_result_exists"
        elif entry["platform_reduction"] or (informal == "open" and formal == "Lean"):
            entry["catalogue_decision"] = "existing_work_needs_review"
        elif entry.get("status") == "external_review":
            entry["catalogue_decision"] = "existing_work_needs_review"
        if erdos_row:
            entry["erdos_status"] = {
                "informal": informal,
                "formal": formal,
                "source": ERDOS_REGISTRY,
            }
    strata = Counter(f"{domain}/{x['attention']['tier']}" for x in pool for domain in x["domains"])
    observation["catalogue_sources"].extend(meta for _, meta in pages)
    observation["strata"] = dict(sorted(strata.items()))
    observation["candidates"] = pool


def next_pages(directory, observation):
    latest = {
        (page.get("provider", "left-to-solve"), page["domain"], page["sample"]): page
        for page in observation["catalogue_sources"]
        if "domain" in page
    }
    with ThreadPoolExecutor(max_workers=5) as pool:
        requests = []
        for (provider, domain, view), page in latest.items():
            if provider == "mathoverflow" and page.get("has_more"):
                requests.append(
                    pool.submit(sample_mathoverflow, directory, domain, view, page["page"] + 1)
                )
            elif (
                provider == "left-to-solve"
                and page.get("returned")
                and page["offset"] + PAGE_SIZE < page["reported_total"]
            ):
                requests.append(
                    pool.submit(sample_left, directory, domain, view, page["offset"] + PAGE_SIZE)
                )
        if not requests:
            return False
        pages = [request.result() for request in requests]
    erdos = directory / "erdos-problems.yaml"
    add_pages(observation, pages, erdos.read_bytes() if erdos.is_file() else b"[]")
    return True


def shortlist(pool, field=None, tier=None, limit=4, visits=None, *, rank=None):
    candidates = [
        card
        for card in pool
        if card["catalogue_decision"] == "candidate"
        and (field is None or field in card["domains"])
        and (tier is None or tier == card["attention"]["tier"])
    ]
    rank = rank or {}
    candidates.sort(
        key=lambda x: (
            x["source"] != "wowii",
            rank.get(x["id"], len(rank)),
            x["difficulty"] or 0,
            -x.get("mathoverflow", {}).get("revision_time", 0),
            x["id"],
        )
    )
    remaining = Counter(visits)
    selected = []
    used_domains = set()
    used_tiers = set()
    while candidates and len(selected) < limit:

        def score(card):
            domain, attention_tier = stratum(card, field, remaining)
            return (
                # 每批预留一个可走精确核验的候选，其余按历史覆盖轮换。
                not card.get("rule") if not selected else False,
                remaining[domain, attention_tier],
                domain in used_domains,
                attention_tier in used_tiers,
            )

        card = min(candidates, key=score)
        domain, attention_tier = stratum(card, field, remaining)
        remaining[domain, attention_tier] += 1
        used_domains.add(domain)
        used_tiers.add(attention_tier)
        selected.append(card)
        candidates.remove(card)
    return selected


def stratum(card, field, visits):
    tier = card["attention"]["tier"]
    domain = field or min(card["domains"], key=lambda value: (visits[value, tier], value))
    return domain, tier
