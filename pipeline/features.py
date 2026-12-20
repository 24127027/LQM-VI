"""Source-only preprocessing, lexical frequency and linguistic metadata."""
import collections
import re
import unicodedata
from .sources import sha

WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*|\d+(?:[.,]\d+)*", re.UNICODE)
TURN = re.compile(r"(?m)^\s*(#Person\d+#)\s*:\s*")
SPACE = re.compile(r"\s+")
CONTENT_POS = {"NOUN", "VERB", "ADJ", "ADV", "INTJ"}
PHENOMENA = {"negation", "condition", "modal", "passive", "comparative", "question", "number", "ellipsis"}

def normalize(text):
    return SPACE.sub(" ", unicodedata.normalize("NFC", text)).strip()

def canonical(text):
    return " ".join(t.lower().replace("’", "'") for t in WORD.findall(text))

def word_count(text):
    return len(WORD.findall(text))

def percentile(values, p):
    if not values:
        return None
    vals = sorted(values)
    idx = (len(vals) - 1) * p
    lower = int(idx)
    upper = min(lower + 1, len(vals) - 1)
    return round(vals[lower] + (vals[upper] - vals[lower]) * (idx - lower), 4)

def bin_number(value, limits):
    if value is None:
        return None
    return sum(value > limit for limit in limits)

def extract_turns(dialogue):
    matches = list(TURN.finditer(dialogue))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(dialogue)
        text = normalize(dialogue[match.end():end])
        if text:
            yield i, match.group(1), text

def cheap_reject(text, cfg):
    if not cfg["length_limits"][0] <= word_count(text) <= cfg["length_limits"][1]:
        return "word_count"
    if not any(ch.isalpha() for ch in text):
        return "no_letters"
    if re.search(r"https?://|www\.|\{\{|\}\}|\[\d+\]|<[^>]+>|#Person\d+#|\ufffd|\S+@\S+\.\S+", text):
        return "markup_or_url_or_email"
    return None

class Analyzer:
    def __init__(self):
        import spacy
        from wordfreq import zipf_frequency
        from langdetect import detect, DetectorFactory, LangDetectException
        DetectorFactory.seed = 42
        self.nlp = spacy.load("en_core_web_sm")
        self.zipf_frequency = zipf_frequency
        self.detect = detect
        self.language_error = LangDetectException

    def english(self, text):
        try:
            return self.detect(text) == "en"
        except self.language_error:
            return False

    def analyze(self, text, cfg):
        doc = self.nlp(text)
        tokens = [t for t in doc if t.is_alpha and t.ent_type_ not in {"PERSON","GPE","ORG","LOC","FAC"} and t.pos_ != "PROPN"]
        content = [t for t in tokens if t.pos_ in CONTENT_POS]
        frequency_tokens = content or tokens
        frequencies = [self.zipf_frequency((t.lemma_ or t.text).lower(), "en") for t in frequency_tokens]
        p20 = percentile(frequencies, 0.2)
        depth = max((sum(1 for _ in t.ancestors) for t in doc), default=0)
        clauses = sum(t.dep_ in {"advcl", "ccomp", "xcomp", "relcl", "acl"} for t in doc)
        lower = {t.lower_ for t in doc}
        phenomena = []
        if any(t.dep_ == "neg" for t in doc) or lower & {"not", "never", "no"}:
            phenomena.append("negation")
        if lower & {"if", "unless", "provided"}:
            phenomena.append("condition")
        if any(t.tag_ == "MD" for t in doc):
            phenomena.append("modal")
        if any(t.dep_ in {"nsubjpass","auxpass","agent"} for t in doc):
            phenomena.append("passive")
        if any(t.tag_ in {"JJR","JJS","RBR","RBS"} for t in doc):
            phenomena.append("comparative")
        if text.endswith("?"):
            phenomena.append("question")
        if any(t.like_num for t in doc):
            phenomena.append("number")
        sentence_type = ("question" if text.endswith("?") else "exclamation" if text.endswith("!")
                         else "imperative" if any(t.dep_=="ROOT" and t.tag_=="VB" and not any(c.dep_=="nsubj" for c in t.children) for t in doc)
                         else "declarative_or_other")
        return {"word_count": word_count(text), "zipf_p20": p20,
                "zipf_median": percentile(frequencies, 0.5),
                "rare_word_ratio": round(sum(x < cfg["rare_zipf_threshold"] for x in frequencies) / len(frequencies), 4) if frequencies else None,
                "frequency_token_count": len(frequencies),
                "frequency_basis": "content_lemmas" if content else "nonproper_alpha_fallback",
                "length_bin": bin_number(word_count(text), cfg["length_bins"]),
                # 0 = common, 2 = rare, consistently across both domains.
                "rarity_bin": 2 - bin_number(p20, cfg["zipf_bins"]) if p20 is not None else None,
                "dependency_depth": depth, "subordinate_clause_count": clauses,
                "syntactic_complexity": "complex" if clauses else "compound" if any(t.dep_=="conj" and t.pos_=="VERB" for t in doc) else "simple_or_fragment",
                "sentence_type": sentence_type,
                "entity_types": sorted({e.label_ for e in doc.ents}),
                "number_count": sum(t.like_num for t in doc),
                "grammar": sorted(phenomena)}

def candidate_units(document, analyzer):
    if document["domain"] == "dialogue":
        for index, speaker, text in extract_turns(document["dialogue"]):
            yield str(index), text, speaker
    else:
        for block_index, block in enumerate(document["blocks"]):
            for sentence_index, sentence in enumerate(analyzer.nlp(block).sents):
                yield f"{block_index}:{sentence_index}", normalize(sentence.text), None

def prepare(documents, cfg, analyzer):
    result = []
    rejects = collections.Counter()
    # Keep all exact duplicate variants for provenance only if no earlier eligible candidate.
    seen = set()
    seen_documents = set()
    for doc in documents:
        context = doc.get("context")
        if doc["domain"] == "dialogue" and (not context or not 3 <= word_count(context) <= cfg["max_context_words"]):
            rejects["context_length"] += 1
            continue
        source_doc = doc.get("dialogue") or " ".join(doc.get("blocks", []))
        doc_key = (doc["domain"], canonical(source_doc))
        if doc_key in seen_documents:
            rejects["duplicate_document"] += 1
            continue
        seen_documents.add(doc_key)
        if not analyzer.english(source_doc[:3000]) or (context and not analyzer.english(context)):
            rejects["document_language"] += 1
            continue
        for unit, text, speaker in candidate_units(doc, analyzer):
            reason = cheap_reject(text, cfg)
            if reason is None and word_count(text) >= 12 and not analyzer.english(text):
                reason = "sentence_language"
            if reason:
                rejects[reason] += 1
                continue
            key = canonical(text)
            # Identical utterances in different situations are possible. Let final
            # deduplication choose one eligible context; never discarding all variants
            # based only on the first occurrence.
            duplicate_key = (doc["document_id"],key) if context else ("instructions",key)
            if duplicate_key in seen:
                rejects["exact_duplicate"] += 1
                continue
            features = analyzer.analyze(text, cfg)
            if features["rarity_bin"] is None:
                rejects["frequency_unknown"] += 1
                continue
            # Do not rewrite or generate context; only retain existing source summary.
            if context and len(key.split()) >= 3 and (" " + key + " ") in (" " + canonical(context) + " "):
                rejects["verbatim_context_overlap"] += 1
                continue
            seen.add(duplicate_key)
            sid = sha(f"{doc['document_id']}:{doc['revision']}:{unit}:{text}")[:24]
            meta = {k:v for k,v in doc.items() if k not in ("blocks","dialogue","context","domain")}
            result.append({"sample_id":sid, "domain":doc["domain"], "source_en":text,
                           "context_en":context, "context_type":doc.get("context_type"),
                           "speaker":speaker, "unit_id":unit, "document_id":doc["document_id"],
                           "provenance":meta, "features":features, "reference_vi":None})
    return result, dict(rejects)

def near_duplicate(a, b):
    # Normalized word trigram similarity, with exact matching for short utterances.
    x, y = canonical(a).split(), canonical(b).split()
    if x == y:
        return True
    if min(len(x),len(y)) < 5 or min(len(x),len(y))/max(len(x),len(y)) < .75:
        return False
    def grams(words):
        return set(tuple(words[i:i+3]) for i in range(len(words)-2))
    gx, gy = grams(x), grams(y)
    return len(gx & gy)/len(gx | gy) >= .8
