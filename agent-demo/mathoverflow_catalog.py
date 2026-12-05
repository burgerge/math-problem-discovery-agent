"""从 MathOverflow 公开 API 读取原题、评论与回答。"""

from gzip import decompress
from html import unescape
from html.parser import HTMLParser
import json
import re
from threading import Lock
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit

from wowii_catalog import capture

API = "https://api.stackexchange.com/2.3"
MO_TAGS = {
    "graph-theory": "graph-theory",
    "combinatorics": "co.combinatorics",
    "number-theory": "nt.number-theory",
    "algebra-geometry": "ag.algebraic-geometry",
    "analysis": "fa.functional-analysis",
    "probability": "pr.probability",
    "computer-science": "computational-complexity",
    "optimization": "optimization",
}
MO_VIEWS = {"famous": "votes", "active": "activity", "recent": "creation"}
TOPICAL_TAGS = {
    "combinatorics": (
        "binomial-coefficients",
        "combinatorial-identities",
        "recurrences",
        "partition-theory",
    ),
    "number-theory": ("integer-sequences", "modular-arithmetic"),
    "algebra-geometry": ("polynomials", "abstract-algebra"),
    "analysis": ("inequalities", "functional-equations"),
}
PAGE_SIZE = 8
TOPICAL_PAGE_SIZE = 40


def mathoverflow_views(domain, topical=False):
    yield from MO_VIEWS
    if topical:
        yield from ("tag-" + tag for tag in TOPICAL_TAGS.get(domain, ()))


_lock = Lock()
_backoff_until = 0.0


class BodyText(HTMLParser):
    """保留数学符号与段落边界，丢弃页面结构。"""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag in {"br", "p", "li", "pre", "blockquote"}:
            self.parts.append("\n")
        href = dict(attrs).get("href") if tag == "a" else None
        if href and urlsplit(href).scheme in {"https", "http"}:
            self.links.append(href)
            self.parts.append(f" [{href}] ")

    def handle_data(self, data):
        self.parts.append(data)


def unpack_body(html):
    parser = BodyText()
    parser.feed(html)
    parser.close()
    value = "\n".join(" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    return value.strip(), list(dict.fromkeys(parser.links))


def api_url(path, **params):
    return f"{API}/{path}?{urlencode({'site': 'mathoverflow', 'filter': 'withbody', **params})}"


class StackExchangeBackoff(OSError):
    """站点给出了 Retry-After，当前不能继续查询 API。"""


def load_api(directory, filename, url, *, wait=True):
    global _backoff_until
    with _lock:
        for attempt in range(2):
            pause = _backoff_until - monotonic()
            if pause > 0:
                if not wait:
                    raise StackExchangeBackoff("Stack Exchange API 正在限流")
                sleep(pause)
            try:
                raw, meta = capture(directory, filename, url)
                break
            except HTTPError as error:
                if error.code != 429:
                    raise
                retry = error.headers.get("Retry-After", "") if error.headers else ""
                _backoff_until = monotonic() + (int(retry) if retry.isdecimal() else 60)
                if not wait:
                    raise StackExchangeBackoff("Stack Exchange API 正在限流") from error
                if attempt:
                    raise
        payload = json.loads(decompress(raw) if raw.startswith(b"\x1f\x8b") else raw)
        if not isinstance(payload.get("items"), list) or not isinstance(
            payload.get("has_more"), bool
        ):
            raise ValueError("MathOverflow API 返回了无效列表")
        if payload.get("backoff"):
            _backoff_until = monotonic() + int(payload["backoff"])
    return payload, meta


def attention(row):
    score, views = row["score"], row["view_count"]
    if score >= 20 or views >= 2500:
        tier = "high"
    elif score >= 5 or views >= 500:
        tier = "active"
    else:
        tier = "long-tail"
    return {"tier": tier, "score": score, "views": views}


def normalize_question(row, domain):
    if row["answer_count"] != 0 or row["is_answered"] or row.get("closed_date"):
        return None
    number = row["question_id"]
    body, links = unpack_body(row["body"])
    if not body or type(number) is not int or number <= 0:
        raise ValueError("缺少有效 MathOverflow 题号或原题正文")
    url = f"https://mathoverflow.net/questions/{number}"
    return {
        "id": f"mo:{number}",
        "native_id": f"mo-{number}",
        "erdos_number": None,
        "title": unescape(row["title"]),
        "statement": body,
        "formal_statement": "",
        "source": "mathoverflow",
        "source_collection": "MathOverflow",
        "url": url,
        "original_url": url,
        "domains": [domain],
        "source_fields": row.get("tags", []),
        "attention": attention(row),
        "difficulty": None,
        "source_status": "no_public_answers",
        "platform_solved": False,
        "platform_reduction": False,
        "mathoverflow": {
            "question_id": number,
            "revision_time": row.get("last_edit_date", row["creation_date"]),
            "content_license": row.get("content_license"),
            "reference_links": links,
        },
    }


def sample_mathoverflow(directory, domain, sampling, page_number=1):
    topical = sampling.startswith("tag-")
    url = api_url(
        "questions/no-answers",
        tagged=sampling[4:] if topical else MO_TAGS[domain],
        sort="creation" if topical else MO_VIEWS[sampling],
        order="desc",
        page=page_number,
        pagesize=TOPICAL_PAGE_SIZE if topical else PAGE_SIZE,
    )
    page = {"provider": "mathoverflow", "domain": domain, "sample": sampling, "page": page_number}
    try:
        data, meta = load_api(directory, f"mo-{domain}-{sampling}-{page_number}.json", url)
        cards = [
            card for row in data["items"] if (card := normalize_question(row, domain)) is not None
        ]
    except (OSError, ValueError, TypeError, KeyError) as error:
        return [], {**page, "url": url, "error": str(error)}
    return cards, {**meta, **page, "returned": len(data["items"]), "has_more": data["has_more"]}


def public_mathoverflow_discussion(directory, card, kind, index):
    """API 限流时从原题公开页面读取可见证据，保留折叠评论和已有回答的复查状态。"""
    number = card["mathoverflow"]["question_id"]
    raw, snapshot = capture(directory, f"coverage-{index}-{kind}-public.html", card["original_url"])
    page = raw.decode("utf-8")
    count = re.search(r'\bdata-answercount="(\d+)"', page)
    if count is None or f'data-post-id="{number}"' not in page:
        raise ValueError("MathOverflow 网页未给出可靠的题号与回答数")
    result = {
        "platform": kind,
        "fallback": "public_question_html",
        "status": "completed",
        "hits": [],
        **snapshot,
    }
    if kind == "mathoverflow_answers":
        result["reported_hits"] = int(count[1])
        if result["reported_hits"]:
            result["status"] = "partial_response"
            result["hits"].append(
                {
                    "title": "MathOverflow 原题网页有回答，需复查正文",
                    "url": card["original_url"],
                    "artifact": "source_discussion",
                }
            )
        return result
    section = re.search(
        rf'id="comments-{number}"[\s\S]*?id="comments-link-{number}"[\s\S]*?</div>',
        page,
    )
    if not section:
        raise ValueError("MathOverflow 网页未给出可定位的原题评论区")
    html = section[0]
    pattern = (
        r'<li\b[^>]*data-comment-id="(\d+)"[^>]*>[\s\S]*?'
        r'<span\b[^>]*class="comment-copy"[^>]*>([\s\S]*?)</span>'
    )
    rows = re.findall(pattern, html)
    expand = re.search(r'class="([^"]*\bjs-show-link\b[^"]*)"', html)
    if expand is None or "dno" not in expand[1].split():
        result["status"] = "partial_response"
        comments_url = f"https://mathoverflow.net/posts/{number}/comments"
        try:
            raw_comments, more = capture(
                directory, f"coverage-{index}-{kind}-expanded.html", comments_url
            )
            expanded = re.findall(pattern, raw_comments.decode("utf-8"))
            first_ids = {marker for marker, _ in rows}
            if len(expanded) > len(rows) and first_ids <= {marker for marker, _ in expanded}:
                rows = expanded
                result["status"] = "completed"
                result["expanded_comments"] = more
        except (OSError, ValueError) as error:
            result["error"] = str(error)
    for marker, text in rows:
        summary, references = unpack_body(text)
        result["hits"].append(
            {
                "title": "MathOverflow 原题网页评论",
                "url": f"{card['original_url']}#comment{marker}_{number}",
                "summary": summary[:2400],
                "references": references[:12],
                "artifact": "source_discussion",
            }
        )
    result["reported_hits"] = len(result["hits"])
    result["hits"].append(
        {
            "title": "MathOverflow 原题正文",
            "url": card["original_url"],
            "summary": card["statement"][:3600],
            "artifact": "source_question",
        }
    )
    return result


def discussion_lookup(directory, card, kind, url, index):
    meta = {"url": url}
    try:
        try:
            data, meta = load_api(directory, f"coverage-{index}-{kind}.json", url, wait=False)
        except StackExchangeBackoff:
            if kind in {"mathoverflow_answers", "mathoverflow_comments"}:
                return public_mathoverflow_discussion(directory, card, kind, index)
            raise
        hits = []
        site = parse_qs(urlsplit(url).query).get("site", ["mathoverflow"])[0]
        host = "math.stackexchange.com" if site == "math" else "mathoverflow.net"
        label = "数学 Stack Exchange 转帖" if site == "math" else "MathOverflow 原题"
        for entry in data["items"]:
            is_answer = urlsplit(url).path.endswith("/answers")
            marker = (
                f"a/{entry['answer_id']}"
                if is_answer
                else f"questions/{entry['post_id']}#comment{entry['comment_id']}_{entry['post_id']}"
            )
            body, references = unpack_body(entry["body"])
            hits.append(
                {
                    "title": label + ("回答" if is_answer else "评论"),
                    "url": f"https://{host}/{marker}",
                    "summary": body[:2400],
                    "references": references[:12],
                    "artifact": "source_discussion",
                }
            )
        if kind == "mathoverflow_comments":
            hits.append(
                {
                    "title": "MathOverflow 原题正文",
                    "url": card["original_url"],
                    "summary": card["statement"][:3600],
                    "artifact": "source_question",
                }
            )
    except (OSError, ValueError, TypeError, KeyError) as error:
        return {"platform": kind, "status": "failed", "error": str(error), **meta}
    return {
        "platform": kind,
        "status": "partial_response" if data["has_more"] else "completed",
        "reported_hits": len(data["items"]),
        "hits": hits,
        **meta,
    }


def same_title_math(directory, card, index):
    """用同名题补查未在 MathOverflow 正文标注的数学 Stack Exchange 转帖。"""
    title = card["title"]
    url = api_url("search/advanced", site="math", title=title, sort="relevance", pagesize=8)
    report = {
        "platform": "math_stackexchange_title",
        "status": "completed",
        "url": url,
        "search_limit": 8,
        "hits": [],
        "snapshots": [],
    }
    try:
        data, meta = load_api(directory, f"coverage-{index}-math-title.json", url, wait=False)
        report["snapshots"].append(meta)
        target = re.sub(r"[\W_]+", "", title.casefold())
        for entry in data["items"]:
            if re.sub(r"[\W_]+", "", unescape(entry["title"]).casefold()) != target:
                continue
            number = entry["question_id"]
            if type(number) is not int or number < 1:
                raise ValueError("数学 Stack Exchange 转帖题号无效")
            for kind in ("answers", "comments"):
                detail = discussion_lookup(
                    directory,
                    card,
                    f"math_title_{number}_{kind}",
                    api_url(
                        f"questions/{number}/{kind}",
                        site="math",
                        pagesize=50,
                        sort="votes",
                        order="desc",
                    ),
                    index,
                )
                report["hits"].extend(detail.get("hits", []))
                report["snapshots"].append(
                    {
                        key: detail[key]
                        for key in ("file", "url", "sha256", "status", "error")
                        if key in detail
                    }
                )
                if detail["status"] != "completed":
                    report["status"] = "partial_response"
    except StackExchangeBackoff as error:
        report.update(status="optional_search_deferred", error=str(error))
    except (OSError, ValueError, TypeError, KeyError) as error:
        report.update(status="failed", error=str(error))
    return report
