"""Offline tests use only synthetic fixtures, never published dataset rows."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from pipeline.features import extract_turns, near_duplicate, cheap_reject, percentile, bin_number, prepare
from pipeline.judge import validated, accepted
from pipeline.selection import select, verify

CFG=json.loads(Path("pipeline/config.json").read_text())
def fixture(i, domain, cell=(0,0)):
    text = "A" + str(i) + " unique turn" if domain=="dialogue" else "Do task "+str(i)+" carefully"
    ctx="A person makes a request at work." if domain=="dialogue" else None
    d=f"{domain}:{i}"
    return {"sample_id":d,"document_id":d,"domain":domain,"source_en":text,
            "context_en":ctx,"speaker":"#Person1#" if ctx else None,"unit_id":"0",
            "reference_vi":None,"provenance":{"dataset":domain,"topic":str(i%3)},
            "features":{"word_count":3,"length_bin":cell[0],"rarity_bin":cell[1],
                        "sentence_type":"declarative","syntactic_complexity":"simple","zipf_p20":4.0}}
def verdict(r, d=None):
    return {"valid_source":True,"context_sufficient":True,"context_consistent":True,
            "context_relevant":True,"context_self_contained":True,"target_paraphrase_leakage":False,
            "uncertain":False,"context_dependency":"medium" if r["context_en"] else "none",
            "register":"neutral","relationship":"coworkers","phenomena":["sequence"],
            "reason":"fixture","context_evidence":r["context_en"] or ""}
class PipelineTests(unittest.TestCase):
    def test_parse_turns(self):
        self.assertEqual(list(extract_turns("#Person1#: Hi.\n#Person2#: Hello there!\nI am glad.")),
                         [(0,"#Person1#","Hi."),(1,"#Person2#","Hello there! I am glad.")])
    def test_features(self):
        self.assertEqual(percentile([1,2,3],.5),2)
        self.assertEqual(bin_number(10,[10,25]),0)
        self.assertEqual(bin_number(11,[10,25]),1)
        self.assertIsNotNone(cheap_reject("Visit https://example.com",CFG))
        self.assertTrue(near_duplicate("Hello, there!","hello there"))
        self.assertFalse(near_duplicate("Hello there!", "See you tomorrow."))
    def test_judge(self):
        r=fixture(1,"dialogue")
        v=validated(verdict(r))
        self.assertTrue(accepted(r,v))
        v["target_paraphrase_leakage"]=True
        self.assertFalse(accepted(r,v))
        v["target_paraphrase_leakage"]=False
        v["context_evidence"]="Invented evidence"
        self.assertFalse(accepted(r,v))
        v["valid_source"]="true"
        with self.assertRaises(ValueError):
            validated(v)
    def test_selection_deterministic(self):
        cfg=deepcopy(CFG)
        cfg.update(main_quota=[[1,1,1],[1,1,1],[1,1,1]],main_per_domain=9,development_per_domain=2,reserve_per_domain=2)
        candidates=[fixture(i+100*a+30*b,d,(a,b)) for d in cfg["domains"] for a in range(3) for b in range(3) for i in range(4)]
        docs=[{"document_id":r["document_id"]} for r in candidates]
        rows,decisions,report=select(candidates,docs,cfg,verdict)
        self.assertEqual(report["status"],"ready")
        self.assertEqual(report["quota_adjustments"],[])
        verify(rows,cfg)
        other,_,_=select(list(reversed(candidates)),docs,cfg,verdict)
        self.assertEqual([r["sample_id"] for r in rows],[r["sample_id"] for r in other])
        self.assertEqual(len(rows),26)
        self.assertEqual(len({r["document_id"] for r in rows}),26)
    def test_quota_fallback_and_shortage(self):
        cfg=deepcopy(CFG)
        cfg.update(main_quota=[[0,2,0],[0,0,0],[0,0,0]],main_per_domain=2,development_per_domain=0,reserve_per_domain=0)
        candidates=[fixture(i+10,d) for d in cfg["domains"] for i in range(2)]
        docs=[{"document_id":r["document_id"]} for r in candidates]
        rows,_,report=select(candidates,docs,cfg,verdict)
        self.assertEqual(report["status"],"ready")
        self.assertEqual(len(report["quota_adjustments"]),4)
        verify(rows,cfg)
        _,_,report=select(candidates[:1],docs,cfg,verdict)
        self.assertEqual(report["status"],"incomplete")
        self.assertTrue(report["shortages"])
    def test_full_document_isolation(self):
        cfg=deepcopy(CFG)
        cfg.update(main_quota=[[1,0,0],[0,0,0],[0,0,0]],main_per_domain=1,development_per_domain=1,reserve_per_domain=0)
        candidates=[fixture(i,d) for d in cfg["domains"] for i in range(2)]
        for d in cfg["domains"]:
            for r in candidates:
                if r["domain"]==d:
                    r["document_id"]=d
        docs=[{"document_id":d} for d in cfg["domains"]]
        _,_,report=select(candidates,docs,cfg,verdict)
        self.assertEqual(report["status"],"incomplete")
        self.assertEqual(len(report["shortages"]),2)
if __name__=="__main__":
    unittest.main()
