"""Deterministic group-disjoint selection. Only two axes are hard quota targets."""
from collections import Counter, defaultdict
from .features import near_duplicate
from .judge import accepted
from .sources import sha

CELLS = [(i,j) for i in range(3) for j in range(3)]

def cell(row):
    f = row["features"]
    return f["length_bin"], f["rarity_bin"]

def distributions(rows):
    result = {}
    for domain in sorted({r["domain"] for r in rows}):
        part = [r for r in rows if r["domain"] == domain]
        counters = defaultdict(Counter)
        for r in part:
            f, j = r["features"], r.get("judge", {})
            for key in ("length_bin","rarity_bin","sentence_type","syntactic_complexity","frequency_basis","subordinate_clause_count","dependency_depth","number_count"):
                counters[key][str(f.get(key))] += 1
            counters["length_x_rarity"][f"{cell(r)[0]}:{cell(r)[1]}"] += 1
            n = f["word_count"]
            counters["word_count_band"]["1-5" if n<=5 else "6-15" if n<=15 else "16-30" if n<=30 else "31-50" if n<=50 else "51-80"] += 1
            for key in ("entity_types","grammar"):
                for value in f.get(key) or ["none"]:
                    counters[key][value] += 1
            for key in ("register","relationship","context_dependency"):
                counters[key][str(j.get(key,"not_judged"))] += 1
            for value in j.get("phenomena", []) or ["none"]:
                counters["phenomena"][value] += 1
            counters["topic"][str(r["provenance"].get("topic","unknown"))] += 1
            counters["dataset"][r["provenance"]["dataset"]] += 1
            counters["upstream_split"][str(r["provenance"].get("upstream_split","n/a"))] += 1
            if r.get("context_en"):
                from .features import word_count
                length = word_count(r["context_en"])
                counters["context_words_band"]["1-30" if length<=30 else "31-60" if length<=60 else "61-100" if length<=100 else "101-160"] += 1
            p20 = f.get("zipf_p20")
            if p20 is not None:
                counters["zipf_p20_band"][str(int(p20))] += 1
            rare = f.get("rare_word_ratio")
            if rare is not None:
                counters["rare_word_ratio_band"]["0" if rare==0 else "0-25%" if rare<=.25 else "25-50%" if rare<=.5 else "50-100%"] += 1
        result[domain] = {"count":len(part), "unique_documents":len({r["document_id"] for r in part}),
                          **{k:dict(sorted(v.items())) for k,v in sorted(counters.items())}}
    return result

def select(candidates, documents, cfg, judge, progress=None):
    if sum(map(sum,cfg["main_quota"])) != cfg["main_per_domain"]:
        raise ValueError("main_quota sum does not equal main_per_domain")
    docs = {d["document_id"]:d for d in documents}
    selected, decisions = [], []
    used_docs, tried = set(), set()
    rejects = Counter()
    adjustments = []
    diversity = defaultdict(Counter)
    attempts_by_doc = Counter()
    attempted = []
    # Seeded stable ranking independent of input order.
    ranking = lambda r: sha(str(cfg["seed"])+":"+r["sample_id"])
    pool = defaultdict(list)
    for r in candidates:
        pool[(r["domain"],cell(r))].append(r)
    for rows in pool.values():
        rows.sort(key=ranking)
    def available(r):
        return (r["sample_id"] not in tried and r["document_id"] not in used_docs
                and (r["domain"] != "dialogue" or attempts_by_doc[r["document_id"]] < cfg["max_turns_per_dialogue"]))
    def choose(domain, c, split):
        rows = pool[(domain,c)]
        # Soft diversity preference on automatically observable features.
        def priority(r):
            f = r["features"]
            return (diversity[domain][("topic", r["provenance"].get("topic"))] +
                    diversity[domain][("type",f["sentence_type"])] +
                    diversity[domain][("syntax",f["syntactic_complexity"])], ranking(r))
        for r in sorted((x for x in rows if available(x)), key=priority):
            if not available(r):
                continue
            tried.add(r["sample_id"])
            if any(near_duplicate(r["source_en"], s["source_en"]) for s in selected):
                rejects["near_duplicate"] += 1
                continue
            attempts_by_doc[r["document_id"]] += 1
            decision = judge(r, docs[r["document_id"]])
            ok = accepted(r, decision)
            record = {"sample_id":r["sample_id"], "domain":domain, "document_id":r["document_id"], "accepted":ok, "judge":decision}
            decisions.append(record)
            attempted.append({**r,"judge":decision})
            if progress:
                progress(decisions)
            if not ok:
                rejects["judge_rejected"] += 1
                continue
            final = {**r,"split":split,"judge":decision}
            selected.append(final)
            used_docs.add(r["document_id"])
            f = r["features"]
            for k,v in (("topic",r["provenance"].get("topic")),("type",f["sentence_type"]),("syntax",f["syntactic_complexity"])):
                diversity[domain][(k,v)] += 1
            if len(selected)%10 == 0:
                print(f"Accepted {len(selected)} sources ({len(decisions)} judge decisions)", flush=True)
            return final
        return None

    for domain in cfg["domains"]:
        # Fill scarce strata first, so abundant cells do not consume their documents.
        order = sorted(CELLS,key=lambda c: (len({r["document_id"] for r in pool[(domain,c)]}),c))
        missing = []
        for c in order:
            target = cfg["main_quota"][c[0]][c[1]]
            for _ in range(target):
                if choose(domain,c,"natural") is None:
                    missing.append(c)
        for origin in missing:
            alternatives = sorted(CELLS,key=lambda c:(abs(c[0]-origin[0])+abs(c[1]-origin[1]),c))
            for c in alternatives:
                if choose(domain,c,"natural"):
                    adjustments.append({"domain":domain,"requested_cell":origin,"actual_cell":c})
                    break

    for split, count in (("development",cfg["development_per_domain"]),("reserve",cfg["reserve_per_domain"])):
        for domain in cfg["domains"]:
            allocated = Counter()
            for _ in range(count):
                for c in sorted(CELLS,key=lambda c:(allocated[c],c)):
                    if choose(domain,c,split):
                        allocated[c]+=1
                        break
                else:
                    break

    actual=Counter((r["domain"],r["split"]) for r in selected)
    expected={(domain,split):cfg[key] for domain in cfg["domains"] for split,key in
              (("natural","main_per_domain"),("development","development_per_domain"),("reserve","reserve_per_domain"))}
    shortages=[{"domain":d,"split":s,"expected":n,"actual":actual[(d,s)]}
               for (d,s),n in expected.items() if actual[(d,s)] != n]
    report={"status":"incomplete" if shortages else "ready", "shortages":shortages,
            "quota_adjustments":adjustments, "selection_rejections":dict(rejects),
            "judge_decisions":len(decisions), "candidate_distributions":distributions(candidates),
            "judged_distributions":distributions(attempted),
            "selected_distributions":{s:distributions([r for r in selected if r["split"]==s]) for s in ("natural","development","reserve")}}
    return selected, decisions, report

def verify(rows, cfg):
    ids=[r["sample_id"] for r in rows]
    groups=[r["document_id"] for r in rows]
    if len(set(ids))!=len(ids) or len(set(groups))!=len(groups):
        raise ValueError("Duplicate sample or document across splits")
    for i,r in enumerate(rows):
        if not accepted(r,r["judge"]):
            raise ValueError("Rejected source in final dataset")
        if r["domain"]=="dialogue" and not r["context_en"]:
            raise ValueError("Dialogue without context")
        if r["domain"]=="instructions" and r["context_en"] is not None:
            raise ValueError("Instruction context must be null")
        if r["reference_vi"] is not None:
            raise ValueError("Source pipeline must not invent references")
        if any(near_duplicate(r["source_en"],s["source_en"]) for s in rows[:i]):
            raise ValueError("Near duplicates in final dataset")
    actual=Counter((r["domain"],r["split"]) for r in rows)
    for domain in cfg["domains"]:
        for split,key in (("natural","main_per_domain"),("development","development_per_domain"),("reserve","reserve_per_domain")):
            if actual[(domain,split)]!=cfg[key]:
                raise ValueError(f"Incorrect count: {domain} {split}")
