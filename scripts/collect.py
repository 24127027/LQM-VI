"""Collect official Wikibooks and DialogSum snapshots."""

import argparse
from collections import Counter
import os
from pathlib import Path
import random
import re
import time
from urllib.parse import quote

from bs4 import BeautifulSoup
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from pipeline import (
    DEFAULT_DATA, DEFAULT_REPORTS, document_id, file_hash, read_json, write_json, write_jsonl,
)

from reporting import percentages

WIKI = "https://en.wikibooks.org"
WIKI_LICENSE = {"id": "CC-BY-SA-4.0", "url": "https://creativecommons.org/licenses/by-sa/4.0/",
                "source_terms": WIKI + "/wiki/Wikibooks:Copyrights"}
DIALOG_REPO = "https://github.com/cylnlp/dialogsum"
DIALOG_REVISION = "848cc8c05e0a04def79326539de827f1b28786a0"
DIALOG_LICENSE = {"id": "CC-BY-NC-SA-4.0", "url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
                  "source_terms": DIALOG_REPO + "/blob/" + DIALOG_REVISION + "/README.md"}
BOOKS = {
    "home_repair": ("Do-It-Yourself", "Carpentry", "Woodworking"),
    "cycling": ("Bicycles",),
    "gardening": ("Horticulture",),
    "photography": ("Digital Photography",),
    "crafts": ("Sewing", "Crochet", "Knitting"),
    "outdoors": ("Outdoor Survival", "Camping", "Backpacking"),
    "games": ("Chess",),
    "household": ("Household Cyclopedia",),
}
NON_CONTENT = re.compile(
    r"\b(?:contributors|printable version|print version|bibliography|glossary|index|sandbox|"
    r"table of contents|references|external links|further reading|ingredients|nutrition|"
    r"serving suggestions)\b", re.I,
)
WIKI_CHROME = (
    ".navbox,.infobox,.metadata,.noprint,.mw-editsection,.toc,.thumb,.gallery,"
    "sup.reference,table,figure,script,style,nav,.hatnote,.sistersitebox,.mw-references-wrap,"
    ".ambox,.warningbox .mbox-image,.mw-empty-elt"
)


def session(user_agent):
    client = requests.Session()
    client.headers["User-Agent"] = user_agent
    retry = Retry(total=5, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504))
    client.mount("https://", HTTPAdapter(max_retries=retry))
    return client


def wiki_query(client, cache, **params):
    from pipeline import digest

    path = cache / (digest(params) + ".json")
    if path.exists():
        return read_json(path)
    for attempt in range(4):
        response = client.get(WIKI + "/w/api.php", params={
            "format": "json", "formatversion": 2, "maxlag": 5, **params,
        }, timeout=50)
        response.raise_for_status()
        result = response.json()
        code = result.get("error", {}).get("code")
        if code != "maxlag":
            break
        if attempt < 3:
            time.sleep(max(5 * (attempt + 1), int(response.headers.get("Retry-After", "0"))))
    if code and code not in {"missingtitle", "invalidtitle"}:
        raise RuntimeError(result["error"])
    write_json(path, result)
    time.sleep(0.75)
    return result


def wiki_list(client, cache, module, **params):
    continuation = {}
    while True:
        result = wiki_query(client, cache, action="query", list=module, **params, **continuation)
        yield from result["query"][module]
        continuation = result.get("continue")
        if not continuation:
            return


def discover_books(client, cache, books, limit, seed):
    for book in books:
        pages = list(wiki_list(client, cache, "allpages", apprefix=book + "/", aplimit="max",
                               apfilterredir="nonredirects"))
        pages = [page["title"] for page in pages if not NON_CONTENT.search(page["title"])]
        random.Random(seed).shuffle(pages)
        yield book
        yield from pages[:limit]


def discover_recipes(client, cache, limit, seed):
    if not limit:
        return []
    pages = list(wiki_list(client, cache, "categorymembers", cmtitle="Category:Recipes",
                           cmtype="page", cmnamespace=102, cmlimit="max"))
    titles = [page["title"] for page in pages if not NON_CONTENT.search(page["title"])]
    random.Random(seed).shuffle(titles)
    return titles[:limit]


def extract_wiki_blocks(html, recipe):
    soup = BeautifulSoup(html, "html.parser")
    for element in soup.select(WIKI_CHROME):
        element.decompose()
    main = soup.select_one(".mw-parser-output") or soup
    blocks = []
    headings = {}
    for element in main.find_all(["h2", "h3", "h4", "h5", "h6", "p", "li"]):
        if element.name.startswith("h"):
            level = int(element.name[1])
            headings = {key: name for key, name in headings.items() if key < level}
            headings[level] = element.get_text(" ", strip=True)
            continue
        if element.find_parent("li") or element.find_parent("dl"):
            continue
        if any(NON_CONTENT.search(title) for title in headings.values()):
            continue
        if recipe and not any(
            re.search(r"\b(procedure|method|directions|preparation|instructions|steps|cooking)\b", title, re.I)
            for title in headings.values()
        ):
            continue
        if element.name == "li":
            # Take the current item only, excluding nested steps.
            text = "".join(
                child.get_text() if hasattr(child, "get_text") else str(child)
                for child in element.children if getattr(child, "name", None) not in {"ol", "ul"}
            ).strip()
        else:
            text = element.get_text().strip()
        if text:
            blocks.append({"section": list(headings.values()), "text": text, "element": element.name})
    return blocks


def collect_wiki(args, raw, client):
    cache = raw / "wiki_api"
    counts = Counter()
    topics = Counter()
    if args.wiki_topics and not set(args.wiki_topics) <= {*BOOKS, "cooking"}:
        raise ValueError("Unknown Wiki topics: " + ", ".join(args.wiki_topics))
    groups = args.wiki_topics or [*BOOKS, "cooking"]
    from pipeline import interleave

    sources = []
    for topic in groups:
        if topic == "cooking":
            titles = discover_recipes(client, cache, args.wiki_recipe_limit, args.seed)
        else:
            titles = list(discover_books(client, cache, BOOKS[topic], args.wiki_per_book, args.seed))
        sources.append([(topic, title) for title in titles])
    discovered = list(interleave(sources))
    if args.document_limit:
        discovered = discovered[:args.document_limit]
    unique = set()
    documents = []
    print(f"Wikibooks: {len(discovered)} pages scheduled", flush=True)
    for index, (subtopic, title) in enumerate(discovered, start=1):
        if index % 50 == 0:
            print(f"Wikibooks: {index - 1}/{len(discovered)} fetched", flush=True)
        result = wiki_query(client, cache, action="parse", page=title, redirects=1,
                            prop="text|revid|wikitext", disableeditsection=1, disabletoc=1)
        if "error" in result:
            counts[result["error"]["code"]] += 1
            continue
        page = result["parse"]
        page_id = page["pageid"]
        if page_id in unique:
            counts["repeated_page"] += 1
            continue
        unique.add(page_id)
        revision = page["revid"]
        if not revision:
            counts["missing_revision"] += 1
            continue
        blocks = extract_wiki_blocks(page["text"], subtopic == "cooking")
        if not blocks:
            counts["no_usable_blocks"] += 1
            continue
        topics[subtopic] += 1
        documents.append({
            "document_id": document_id("instructions", {"page_id": page_id}),
            "domain": "instructions", "subtopic": subtopic,
            "original_text": page["wikitext"], "blocks": blocks,
            "provenance": {
                "source": "Wikibooks", "title": page["title"], "page_id": page_id, "revision": revision,
                "url": WIKI + "/wiki/" + quote(page["title"].replace(" ", "_")),
                "revision_url": f"{WIKI}/w/index.php?oldid={revision}",
                "license": WIKI_LICENSE,
            },
        })
    return documents, {"discovered": len(discovered), "collected": len(documents),
                       "filtered": percentages(counts, len(discovered)), "subtopics": percentages(topics)}


def collect_dialogue(args, raw, client):
    from pipeline import read_jsonl

    documents = []
    stats = {}
    seen = set()
    for split in ("test", "dev", "train"):
        if split not in args.dialogue_splits:
            continue
        relative = f"DialogSum_Data/dialogsum.{split}.jsonl"
        url = f"https://raw.githubusercontent.com/cylnlp/dialogsum/{DIALOG_REVISION}/{relative}"
        local = raw / relative
        if not local.exists():
            local.parent.mkdir(parents=True, exist_ok=True)
            response = client.get(url, timeout=90)
            response.raise_for_status()
            local.write_bytes(response.content)
        file_hash_local = file_hash(local)
        count = 0
        for row in read_jsonl(local):
            if args.document_limit and count == args.document_limit:
                break
            original_id = row["fname"]
            if original_id in seen:
                raise ValueError(f"Duplicate DialogSum ID: {original_id}")
            seen.add(original_id)
            names = ("summary1", "summary2", "summary3") if split == "test" else ("summary",)
            summaries = [
                {"field": name, "context_en": row[name], "subtopic": row.get("topic" + name.removeprefix("summary"))}
                for name in names if isinstance(row.get(name), str)
            ]
            documents.append({
                "document_id": document_id("dialogue", {"original_split": split, "original_id": original_id}),
                "domain": "dialogue",
                "original_text": row["dialogue"], "summaries": summaries,
                "provenance": {
                    "source": "DialogSum", "original_id": original_id, "original_split": split,
                    "revision": DIALOG_REVISION, "url": f"{DIALOG_REPO}/blob/{DIALOG_REVISION}/{relative}",
                    "sha256": file_hash_local, "license": DIALOG_LICENSE,
                },
            })
            count += 1
        stats[split] = {"collected": count, "sha256": file_hash_local, "url": url}
    return documents, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--domain", choices=["both", "instructions", "dialogue"], default="both")
    parser.add_argument("--wiki-topics", nargs="+")
    parser.add_argument("--wiki-per-book", type=int, default=140)
    parser.add_argument("--wiki-recipe-limit", type=int, default=60)
    parser.add_argument("--dialogue-splits", nargs="+", choices=["test", "dev", "train"], default=["test", "dev"])
    parser.add_argument("--document-limit", type=int, help="Maximum pages for Wikibooks or documents per DialogSum split")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.document_limit is not None and args.document_limit < 1:
        parser.error("--document-limit must be positive")
    if args.wiki_per_book < 0 or args.wiki_recipe_limit < 0:
        parser.error("Wiki limits must be nonnegative")
    if len(set(args.dialogue_splits)) != len(args.dialogue_splits):
        parser.error("Choose each DialogSum split once")

    client = session(os.getenv("LQM_WIKI_USER_AGENT", "LQM-VI/1.0 (English–Vietnamese dataset research)".replace("–", "-")))
    raw = args.data_dir / "raw"
    config = {
        "seed": args.seed, "document_limit": args.document_limit, "wiki_topics": args.wiki_topics,
        "wiki_per_book": args.wiki_per_book, "wiki_recipe_limit": args.wiki_recipe_limit,
        "dialogue_splits": args.dialogue_splits,
    }
    for domain, collect in (("dialogue", collect_dialogue), ("instructions", collect_wiki)):
        if args.domain not in ("both", domain):
            continue
        rows, stats = collect(args, raw, client)
        path = raw / f"{domain}.jsonl"
        write_jsonl(path, rows)
        report = {"collection_config": config, "documents": len(rows), "sha256": file_hash(path),
                  "details": stats}
        write_json(raw / f"{domain}_collection.json", report)
        write_json(args.reports_dir / f"collection_{domain}.json", report)
        print(f"{domain}: {len(rows)} documents -> {path}", flush=True)


if __name__ == "__main__":
    main()
