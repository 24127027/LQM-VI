"""Download immutable source snapshots and retain provenance. No text generation."""
import hashlib
import json
import os
import time
from pathlib import Path
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

DIALOGSUM_URL = "https://raw.githubusercontent.com/cylnlp/dialogsum/{revision}/DialogSum_Data/dialogsum.{split}.jsonl"
USER_AGENT = "LQM-VI-research/1.0 (https://github.com/24127027/LQM-VI)"
 
def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def read_jsonl(path):
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]

def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    tmp.replace(path)

def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)+"\n", encoding="utf-8")
    temp.replace(path)

def request_bytes(url, *, headers=None, payload=None, attempts=4):
    for attempt in range(attempts):
        try:
            req = Request(url, data=payload, headers={"User-Agent": USER_AGENT, **(headers or {})})
            with urlopen(req, timeout=90) as response:
                return response.read()
        except HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 504) or attempt == attempts-1:
                raise
            delay = 2 ** attempt
            if e.headers.get("Retry-After", "").isdigit():
                delay = min(60, int(e.headers["Retry-After"]))
        except (URLError, TimeoutError):
            if attempt == attempts-1:
                raise
            delay = 2 ** attempt
        time.sleep(delay)

def mw(cfg, cache, **params):
    url = cfg["api"] + "?" + urlencode({"format": "json", "formatversion": "2", "maxlag": "5", **params})
    file = cache / (sha(url) + ".json")
    if file.exists():
        return json.loads(file.read_text(encoding="utf-8"))
    # Sequential requests and local cache minimize repeated load on Wikimedia.
    time.sleep(0.25)
    response = json.loads(request_bytes(url, headers={"User-Agent": os.getenv("WIKIBOOKS_USER_AGENT", USER_AGENT)}))
    if "error" in response:
        raise RuntimeError(f"MediaWiki returned {response['error']}")
    write_json(file, response)
    return response

def wikibooks(cfg, cache):
    from bs4 import BeautifulSoup
    cache.mkdir(parents=True, exist_ok=True)
    site = mw(cfg, cache, action="query", meta="siteinfo", siprop="namespaces|rightsinfo")["query"]
    namespaces = site["namespaces"]
    namespace_rows = namespaces.values() if isinstance(namespaces, dict) else namespaces
    ids = [str(n["id"]) for n in namespace_rows if n["id"] == 0 or str(n.get("name", n.get("*", ""))).lower() == "cookbook"]
    rights = site.get("rightsinfo", {})
    if not rights.get("url"):
        raise RuntimeError("Wikibooks license information missing")
    pages = {}
    search_lists = []
    for query in cfg["search_queries"]:
        result = mw(cfg, cache, action="query", list="search", srsearch=query,
                    srnamespace="|".join(ids), srlimit=cfg["pages_per_query"])
        search_lists.append((query, result["query"]["search"]))
    # Round-robin across search topics rather than taking all results from the first topic.
    for i in range(cfg["pages_per_query"]):
        for query, hits in search_lists:
            if i < len(hits):
                row = hits[i]
                pages.setdefault(row["pageid"], (row["title"], query))
    for index, (pageid, (title, topic)) in enumerate(pages.items()):
        if index >= cfg["max_pages"]:
            break
        parsed = mw(cfg, cache, action="parse", pageid=pageid, prop="text|revid")["parse"]
        revision = parsed["revid"]
        soup = BeautifulSoup(parsed["text"], "html.parser")
        for element in soup.select("table, script, style, nav, sup.reference, .mw-editsection, .navbox, .infobox, .reflist, .metadata, .hatnote, .noprint, .gallery, .toc, .mw-references-wrap"):
            element.decompose()
        # Exclude ingredient/reference sections and list-like fragments at later gates.
        blocks = []
        section = ""
        for el in soup.find_all(["h2", "h3", "h4", "p", "li"]):
            if el.name in {"h2", "h3", "h4"}:
                section = el.get_text(" ", strip=True)
                continue
            if any(w in section.lower() for w in ("ingredient", "references", "external links", "bibliography", "see also")):
                continue
            if el.find_parent(["p", "li"]):
                continue
            value = el.get_text(" ", strip=True)
            if value:
                blocks.append(value)
        if not blocks:
            continue
        oldid = f"https://en.wikibooks.org/w/index.php?oldid={revision}"
        yield {"domain": "instructions", "dataset": "wikibooks", "document_id": f"wb:{pageid}",
               "title": parsed.get("title", title), "topic": topic, "blocks": blocks,
               "revision": revision, "source_url": oldid,
               "attribution_url": f"https://en.wikibooks.org/w/index.php?title={quote(title.replace(' ', '_'))}&action=history",
               "license": rights.get("text", ""), "license_url": rights["url"],
               "license_scope": "site default; third-party rights not independently verified"}

def dialogsum(cfg, cache):
    cache.mkdir(parents=True, exist_ok=True)
    count = 0
    for split in cfg["splits"]:
        url = DIALOGSUM_URL.format(revision=cfg["revision"], split=split)
        file = cache / f"{cfg['revision']}-{split}.jsonl"
        if not file.exists():
            file.write_bytes(request_bytes(url))
        for row in read_jsonl(file):
            if count >= cfg["max_dialogues"]:
                return
            if not row.get("dialogue") or not row.get("fname"):
                raise ValueError(f"Unexpected DialogSum schema in {split}")
            context = row.get("summary") or row.get("summary1")
            if not context:
                continue
            count += 1
            yield {"domain":"dialogue", "dataset":"dialogsum", "document_id": f"ds:{row['fname']}",
                   "upstream_id": row["fname"], "upstream_split": split,
                   "dialogue": row["dialogue"], "context": context,
                   "context_field": "summary" if row.get("summary") else "summary1",
                   "topic": row.get("topic") or row.get("topic1"),
                   "revision": cfg["revision"],
                   "source_url": url,
                   "attribution_url": "https://github.com/cylnlp/dialogsum",
                   "license": "CC BY-NC-SA 4.0", "license_url":"https://creativecommons.org/licenses/by-nc-sa/4.0/",
                   "license_scope":"dataset terms; original dialogue authors retain copyright",
                   "context_type":"human_retrospective_summary"}

def collect(cfg, root):
    raw = root / "raw"
    docs = list(wikibooks(cfg["wikibooks"], root/"cache"/"wikibooks"))
    docs.extend(dialogsum(cfg["dialogsum"], root/"cache"/"dialogsum"))
    write_jsonl(raw/"documents.jsonl", docs)
    print(f"Collected {len(docs)} documents")
    return docs
