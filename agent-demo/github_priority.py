"""读取 GitHub 仓库、固定版本的文本成果及其中的一跳引用。"""

from collections import deque
import json
from pathlib import PurePosixPath
import re
from urllib.parse import quote, urlencode

from wowii_catalog import capture, plain

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
SEARCH = API + "/search/repositories"
TOP_REPOSITORIES = 4
MAX_REFERENCES = 2
TEXT_BUDGETS = {".lean": 3, ".tex": 1, ".md": 2, ".txt": 1, ".rst": 1}
NAME = r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]+"
REFERENCE = re.compile(
    r"(?:https://github\.com/|\x60)(?P<repo>" + NAME + r")"
    r"(?:/(?:blob|commit|tree)/(?P<sha>[a-f0-9]{7,40})(?=[/?#\s)]|$))?"
)
SHA = re.compile(r"[a-f0-9]{40}")
CITED_COMMIT = re.compile(r"\bcommit\s+\x60?([a-f0-9]{7,40})(?![a-f0-9])", re.I)
LOOKUP_ERRORS = (OSError, ValueError, KeyError, TypeError)
GIST_SEARCH = "https://gist.github.com/search"
GIST_HOST = "https://gist.github.com"
GIST_RAW = "https://gist.githubusercontent.com"
GIST_LINK = re.compile(r'href="(/[-\w.]+/[0-9a-f]{32})(?=["/#?])')


def repository_query(card, identity):
    if card["id"].startswith("wowii:"):
        label = card["id"].split(":", 1)[1]
        query = f'"WOWII" "{label}"'
    elif card["id"].startswith("mo:"):
        label = card["id"].split(":", 1)[1]
        query = f'"{identity}" OR "mo-{label}" OR "MathOverflow {label}"'
    else:
        query = f'"{identity}"'
    return (
        SEARCH
        + "?"
        + urlencode(
            {"q": query + " in:name,description,readme is:public", "per_page": TOP_REPOSITORIES}
        )
    )


def matcher(card, identity):
    if card["id"].startswith("wowii:"):
        label = re.escape(card["id"].split(":", 1)[1])
        return re.compile(
            r"(?<![a-z0-9])(?:wow[ ._-]*ii|wow[ ._-]*2|graffiti(?:\.pc)?|(?:graph)?conjecture)"
            r"[ /#._-]*(?:conjecture[ /#._-]*)?" + label + r"(?![a-z0-9])",
            re.I,
        )
    terms = {identity, card.get("native_id") or ""}
    if card["id"].startswith("mo:"):
        terms.add("MathOverflow " + card["id"].split(":", 1)[1])
    expression = "|".join(
        r"[\s._-]*".join(map(re.escape, re.findall(r"\w+", term)))
        for term in sorted(terms)
        if re.search(r"\w", term)
    )
    return re.compile(r"(?<!\w)(?:" + (expression or r"(?!)") + r")(?!\w)", re.I)


def mathoverflow_commits(directory, card, index):
    """查直接提交的原题结果，并保存优先命中的补丁正文。"""
    number = card["id"].split(":", 1)[1]
    query = f'"mo-{number}" OR "MO {number}" OR "MathOverflow {number}" is:public'
    url = API + "/search/commits?" + urlencode({"q": query, "per_page": 8})
    result = {"platform": "github_commits", "url": url}
    try:
        raw, meta = capture(directory, f"coverage-{index}-github-commits.json", url)
        data = json.loads(raw)
        exact = matcher(card, "")
        hits = []
        incomplete = data["incomplete_results"]
        for entry in data["items"]:
            sha = entry["sha"]
            if entry["repository"].get("private"):
                continue
            repo = entry["repository"]["full_name"]
            message = entry["commit"]["message"]
            if not SHA.fullmatch(sha) or not re.fullmatch(NAME, repo):
                continue
            if not exact.search(f"{repo}\n{message}"):
                continue
            hit = {
                "title": message.splitlines()[0][:220],
                "url": f"https://github.com/{repo}/commit/{sha}",
                "summary": message[:1400],
                "artifact": "commit_metadata",
            }
            if len(hits) < 2:
                try:
                    raw, detail = capture(
                        directory,
                        f"coverage-{index}-github-commit-{sha}.json",
                        f"{API}/repos/{repo}/commits/{sha}",
                    )
                    patches = [
                        entry["patch"][:1500]
                        for entry in json.loads(raw)["files"]
                        if entry.get("patch")
                        and PurePosixPath(entry["filename"]).suffix.lower() in TEXT_BUDGETS
                    ]
                    if patches:
                        hit["summary"] += "\n" + "\n".join(patches)[:3700]
                        hit["artifact"] = "source"
                    hit["snapshot"] = detail
                except LOOKUP_ERRORS as error:
                    incomplete = True
                    hit["detail_error"] = str(error)
            hits.append(hit)
    except LOOKUP_ERRORS as error:
        return {**result, "status": "failed", "error": str(error)}
    return {
        **result,
        **meta,
        "status": "partial_response" if incomplete else "completed",
        "reported_hits": data["total_count"],
        "hits": hits,
    }


def mathoverflow_gists(directory, card, index):
    """读取 GitHub Gist 独立索引，核对检索页首批条目的固定版本源码。"""
    number = card["id"].split(":", 1)[1]
    url = GIST_SEARCH + "?" + urlencode({"q": number})
    result = {"platform": "github_gists", "url": url}
    try:
        raw, meta = capture(directory, f"coverage-{index}-gist-search.html", url)
        html = raw.decode("utf-8")
        if f"Search · {number} · GitHub" not in html:
            raise ValueError("GitHub Gist 未返回该题号的检索页")
        paths = list(dict.fromkeys(GIST_LINK.findall(html)))
        snippets = html.split('<div class="gist-snippet">')[1:]
        if paths and not snippets:
            raise ValueError("GitHub Gist 检索页结构无法识别")
        exact = matcher(card, " ".join(card.get("title", "").split()[:10]))
        question_url = re.compile(rf"mathoverflow\.net/questions/{re.escape(number)}(?!\d)")
        candidates = {}
        for snippet in snippets:
            path = GIST_LINK.search(snippet)
            if path and (exact.search(plain(snippet)) or question_url.search(snippet)):
                candidates.setdefault(path[1], plain(snippet))
        hits = []
        incomplete = False
        for path, preview in list(candidates.items())[:3]:
            gist_id = path.rsplit("/", 1)[1]
            try:
                raw, snapshot = capture(
                    directory, f"coverage-{index}-gist-{gist_id}.html", GIST_HOST + path
                )
                raw_anchor = re.compile(rf'href="({re.escape(path)}/raw/[a-f0-9]{{40}}/[^"?#]+)"')
                files = sorted(
                    {
                        file
                        for file in raw_anchor.findall(raw.decode("utf-8"))
                        if PurePosixPath(file).suffix.lower() in TEXT_BUDGETS
                    },
                    key=lambda file: (not file.endswith(".md"), file),
                )
                if not files:
                    raise ValueError("相关 Gist 没有可访问的固定版本数学源码")
                hit_url = GIST_HOST + path + "/" + files[0].split("/raw/", 1)[1].split("/", 1)[0]
                excerpts = []
                for position, file in enumerate(files[:2], 1):
                    content, _ = capture(
                        directory,
                        f"coverage-{index}-gist-{gist_id}-{position}.txt",
                        GIST_RAW + file,
                    )
                    excerpts.append(content.decode("utf-8")[:3600])
                hits.append(
                    {
                        "title": f"MathOverflow {number} Gist",
                        "url": hit_url,
                        "summary": preview[:1200] + "\n" + "\n".join(excerpts),
                        "artifact": "source",
                        "snapshot": snapshot,
                    }
                )
            except LOOKUP_ERRORS as error:
                incomplete = True
                result.setdefault("detail_errors", []).append(str(error))
    except LOOKUP_ERRORS as error:
        return {**result, "status": "failed", "error": str(error)}
    return {
        **result,
        **meta,
        "status": "partial_response" if incomplete else "completed",
        "reported_hits": len(paths),
        "inspected_hits": min(len(candidates), 3),
        "hits": hits,
    }


def excerpts(source, matches, exact_path):
    lines = source.splitlines()
    found = [i for i, value in enumerate(lines) if matches.search(value)]
    # 优先保留定理和引用附近的内容，原始文件另存供核对。
    found.sort(key=lambda j: not bool(re.search(r"theorem|proof|commit|定理|证明", lines[j], re.I)))
    indices = set(range(min(len(lines), 8))) if exact_path else set()
    for i in found[:10]:
        indices.update(range(max(0, i - 1), min(len(lines), i + 3)))
    return "\n".join(f"{i + 1}: {lines[i][:450]}" for i in sorted(indices))[:3200]


def fetch_repository(repository, ref, files_prefix, matches, save):
    prefix = f"{API}/repos/{repository}"
    revision = save(f"{files_prefix}-revision.json", f"{prefix}/commits/{quote(ref, safe='')}")
    commit = revision["sha"]
    tree = revision["commit"]["tree"]["sha"]
    if not SHA.fullmatch(commit) or not SHA.fullmatch(tree):
        raise ValueError("GitHub 提交或树的哈希格式不符")
    index = save(f"{files_prefix}-tree.json", f"{prefix}/git/trees/{tree}?recursive=1")
    paths = [
        item["path"]
        for item in index["tree"]
        if item["type"] == "blob" and item.get("mode") != "120000" and item.get("size", 0) < 300_000
    ]
    root = next((p for p in paths if re.fullmatch(r"readme(?:\.[a-z]+)?", p, re.I)), None)
    exact = [p for p in paths if matches.search(p)]
    exact.sort(
        key=lambda p: (
            not bool(matches.search(PurePosixPath(p).stem)),
            PurePosixPath(p).stem.lower() != "readme",
            p.count("/"),
            p,
        )
    )
    text_paths = [
        p
        for suffix, count in TEXT_BUDGETS.items()
        for p in [path for path in exact if PurePosixPath(path).suffix.lower() == suffix][:count]
    ]
    paths_to_read = list(dict.fromkeys(([root] if root else []) + text_paths))
    hits, references = [], []
    base = f"https://github.com/{repository}/blob/{commit}"
    for number, path in enumerate(paths_to_read, 1):
        path_segment = quote(path, safe="/")
        source = save(
            f"{files_prefix}-file-{number}.txt",
            f"{RAW}/{repository}/{commit}/{path_segment}",
            as_text=True,
        )
        if source is None:
            continue
        excerpt = excerpts(source, matches, path in exact)
        if not excerpt:
            continue
        hits.append(
            {
                "title": f"{repository}/{path}",
                "url": f"{base}/{path_segment}",
                "summary": excerpt,
                "repository": repository,
                "commit": commit,
                "commit_date": revision["commit"]["committer"]["date"],
                "artifact": "source",
            }
        )
        for line in source.splitlines():
            cited = CITED_COMMIT.search(line)
            if not (matches.search(line) or (path in exact and cited)):
                continue
            for ref_match in REFERENCE.finditer(line):
                explicit_link = ref_match[0].startswith("https:")
                repo = ref_match["repo"].removesuffix(".git")
                if not explicit_link and (
                    line[ref_match.end() : ref_match.end() + 1] != "`"
                    or PurePosixPath(repo).suffix.lower() in TEXT_BUDGETS
                ):
                    continue
                ref = ref_match["sha"] or (cited[1] if cited else None)
                if repo.casefold() != repository.casefold() and (ref or explicit_link):
                    references.append((repo, ref or "HEAD"))
    for path in [p for p in exact if p.lower().endswith(".pdf")][:2]:
        hits.append(
            {
                "title": f"{repository}/{path}",
                "url": f"{base}/{quote(path, safe='/')}",
                "summary": "文件名匹配题号的 PDF 入口，未提取正文。",
                "repository": repository,
                "commit": commit,
                "artifact": "pdf_link",
            }
        )
    references.sort(key=lambda link: link[1] == "HEAD")
    return hits, references, bool(index["truncated"])


def repository_lookup(directory, card, identity, index):
    url = repository_query(card, identity)
    report = {"platform": "github_repositories", "url": url, "hits": [], "snapshots": []}
    prefix = f"coverage-{index}-github-repo"
    errors = []

    def save(filename, source_url, *, as_text=False):
        try:
            raw, meta = capture(directory, filename, source_url)
            report["snapshots"].append(meta)
            return raw.decode("utf-8") if as_text else json.loads(raw)
        except LOOKUP_ERRORS as error:
            errors.append({"url": source_url, "error": str(error)})
            if not as_text:
                raise
            return None

    try:
        search = save(f"{prefix}-search.json", url)
        report["reported_hits"] = search["total_count"]
        report["search_limit"] = TOP_REPOSITORIES
        truncated = search["incomplete_results"]
        queue = deque(
            (row["full_name"], row["default_branch"], 0)
            for row in search["items"][:TOP_REPOSITORIES]
            if not row.get("private")
        )
    except LOOKUP_ERRORS as error:
        return {**report, "status": "failed", "errors": errors or [{"error": str(error)}]}

    seen = set()
    followed = 0
    matches = matcher(card, identity)
    while queue:
        repository, ref, depth = queue.popleft()
        key = repository.casefold()
        if key in seen or not re.fullmatch(NAME, repository) or repository.endswith(("/.", "/..")):
            continue
        seen.add(key)
        try:
            hits, links, partial = fetch_repository(
                repository, ref, f"{prefix}-{len(seen)}", matches, save
            )
        except LOOKUP_ERRORS as error:
            errors.append({"repository": repository, "error": str(error)})
            continue
        report["hits"].extend(hits)
        truncated |= partial
        if depth == 0:
            for next_repo, next_ref in dict.fromkeys(links):
                if followed == MAX_REFERENCES:
                    break
                if next_repo.casefold() not in seen and all(
                    next_repo.casefold() != rr.casefold() for rr, _, _ in queue
                ):
                    queue.append((next_repo, next_ref, 1))
                    followed += 1
    report["repositories_read"] = len(seen)
    report["status"] = "partial_response" if truncated or errors else "completed"
    if errors:
        report["errors"] = errors
    return report
