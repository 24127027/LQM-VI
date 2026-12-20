"""python -m pipeline run --root data/run01"""
import argparse
import hashlib
import json
import platform
import shutil
from datetime import datetime, timezone
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path

from .sources import collect, read_jsonl, write_jsonl, write_json
from .features import Analyzer, prepare
from .judge import Judge, PROMPT_VERSION, SYSTEM
from .selection import select, verify, distributions

def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase",choices=["collect","prepare","build","run","verify"])
    parser.add_argument("--root",type=Path,default=Path("data/run01"))
    parser.add_argument("--config",type=Path,default=Path(__file__).with_name("config.json"))
    parser.add_argument("--max-judge-calls",type=int)
    args=parser.parse_args()
    root=args.root
    root.mkdir(parents=True,exist_ok=True)
    frozen=root/"final"/"manifest.json"
    cfg=json.loads(args.config.read_text(encoding="utf-8"))
    if args.max_judge_calls is not None:
        if args.max_judge_calls<1:
            parser.error("--max-judge-calls must be positive")
        cfg["max_judge_calls"]=args.max_judge_calls
    if args.phase=="verify":
        manifest=json.loads(frozen.read_text(encoding="utf-8"))
        for file, expected in manifest["sha256"].items():
            if checksum(root/file)!=expected:
                raise ValueError(f"Checksum mismatch: {file}")
        rows=[]
        for split in ("natural","development","reserve"):
            rows.extend(read_jsonl(root/"final"/f"{split}.jsonl"))
        verify(rows,manifest["config"])
        print("Verified frozen dataset, counts, uniqueness, and checksums.")
        return
    if frozen.exists():
        parser.error("Dataset is frozen; use a new --root to rebuild and never overwrite a frozen dataset")
    if args.phase in {"collect","run"}:
        collect(cfg,root)
    if args.phase in {"prepare","run"}:
        docs=read_jsonl(root/"raw"/"documents.jsonl")
        rows,rejects=prepare(docs,cfg,Analyzer())
        write_jsonl(root/"intermediate"/"candidates.jsonl",rows)
        write_json(root/"intermediate"/"prepare.json",{"raw_documents":len(docs),"candidate_count":len(rows),"rejections":rejects,
                   "raw_sha256":checksum(root/"raw"/"documents.jsonl"),"config":cfg,"distributions":distributions(rows)})
        print(f"Prepared {len(rows)} candidates")
    if args.phase not in {"build","run"}:
        return
    docs=read_jsonl(root/"raw"/"documents.jsonl")
    prep=json.loads((root/"intermediate"/"prepare.json").read_text(encoding="utf-8"))
    if prep["raw_sha256"]!=checksum(root/"raw"/"documents.jsonl"):
        raise RuntimeError("Source snapshot changed: rerun prepare")
    # Budget is allowed to change on resume; all other settings must be stable.
    if {k:v for k,v in prep["config"].items() if k!="max_judge_calls"}!={k:v for k,v in cfg.items() if k!="max_judge_calls"}:
        raise RuntimeError("Preparation configuration changed: rerun prepare")
    candidates=read_jsonl(root/"intermediate"/"candidates.jsonl")
    judge=Judge(root/"cache"/"judge",cfg["max_judge_calls"])
    progress_file=root/"intermediate"/"judge_decisions.jsonl"
    try:
        rows,decisions,report=select(candidates,docs,cfg,judge,progress=lambda d:write_jsonl(progress_file,d))
    except Exception as exc:
        write_json(root/"report.json",{"status":"interrupted","error_type":type(exc).__name__,"judge_calls":judge.calls,"cache_hits":judge.cache_hits})
        raise
    report["preparation"]=prep
    report["judge_calls"]=judge.calls
    report["judge_cache_hits"]=judge.cache_hits
    report["judge_model"]=judge.model
    write_jsonl(progress_file,decisions)
    write_json(root/"report.json",report)
    if report["status"]!="ready":
        raise RuntimeError(f"Insufficient eligible sources; see {root/'report.json'}. No final dataset published.")
    verify(rows,cfg)
    stage=root/"final.tmp"
    if stage.exists():
        shutil.rmtree(stage)
    for split in ("natural","development","reserve"):
        write_jsonl(stage/f"{split}.jsonl",[r for r in rows if r["split"]==split])
    files=["raw/documents.jsonl","intermediate/candidates.jsonl","intermediate/prepare.json","intermediate/judge_decisions.jsonl","report.json"]
    hashes={path:checksum(root/path) for path in files}
    for split in ("natural","development","reserve"):
        hashes[f"final/{split}.jsonl"]=checksum(stage/f"{split}.jsonl")
    packages={}
    for name in ("spacy","en_core_web_sm","wordfreq","beautifulsoup4","langdetect"):
        try: packages[name]=version(name)
        except PackageNotFoundError: packages[name]=None
    write_json(stage/"manifest.json",{"created_utc":datetime.now(timezone.utc).isoformat(),
        "config":cfg,"judge_model":judge.model,"judge_prompt_version":PROMPT_VERSION,
        "judge_prompt_sha256":hashlib.sha256(SYSTEM.encode()).hexdigest(),
        "python":platform.python_version(),"packages":packages,"sha256":hashes,
        "reference_status":"not_provided","context_mode":"human-written retrospective summary, not preceding-only context",
        "scope":"source-only; no translation, human evaluation or metric scoring"})
    stage.rename(root/"final")
    print(f"Frozen {len(rows)} source samples in {root/'final'}")

if __name__=="__main__":
    main()
