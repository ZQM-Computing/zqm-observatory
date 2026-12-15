import collections, json, os, sys, time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "src"))
from permit_intel.classify import classify_document
from permit_intel.rai import extract_rai_items

TEXT = os.environ.get("CORPUS_TEXT", str(BASE / "corpus_text"))
FIX = str(BASE / "data" / "fixtures_live")
seq_ids = {}
for seq in ("92", "97", "104"):
    rows = json.load(open(os.path.join(FIX, f"prmtdocs_15570_{seq}.json")))
    if isinstance(rows, dict):
        rows = rows.get("rows") or rows.get("documents") or []
    ids = set()
    for r in rows:
        rid = r.get("regDocId") or r.get("reg_doc_id") or r.get("id")
        if rid is not None:
            ids.add(str(rid))
    seq_ids[seq] = ids
    print("seq", seq, "index ids", len(ids))

t0 = time.time()
cls_counts = collections.Counter()
seq_cls = {s: collections.Counter() for s in seq_ids}
rai_docs = []
fee_docs = 0
empty = 0
total_items = 0
disc = collections.Counter()
items_per_doc = []
seq_items = collections.Counter()
files = sorted(os.listdir(TEXT))
_lo=int(sys.argv[1]) if len(sys.argv)>1 else 0
_hi=int(sys.argv[2]) if len(sys.argv)>2 else len(files)
files=files[_lo:_hi]
print("chunk",_lo,_hi,len(files),flush=True)
for _i, fn in enumerate(files):
    if _i % 100 == 0: print("at", _i, fn, round(time.time()-t0,1), flush=True)
    if not fn.endswith(".txt"):
        continue
    doc_id = fn[:-4]
    try:
        with open(os.path.join(TEXT, fn), encoding="utf-8",
                  errors="replace") as fh:
            text = fh.read(100_000)  # bounded: corpus texts to 45 MB
    except OSError:
        continue
    if len(text.split()) < 8:
        empty += 1
    cls, conf, _ = classify_document("", text)
    cls_counts[cls] += 1
    for s, ids in seq_ids.items():
        if doc_id in ids:
            seq_cls[s][cls] += 1
    if cls == "fee_receipt":
        fee_docs += 1
    if cls == "rai_letter":
        items = extract_rai_items(doc_id, "SJRWMD-15570-corpus", text) if len(text) < 60000 else []
        rai_docs.append({"doc": doc_id, "items": len(items),
                         "confidence": conf})
        total_items += len(items)
        items_per_doc.append(len(items))
        for it in items:
            disc[it.get("discipline") or "unknown"] += 1
        for s, ids in seq_ids.items():
            if doc_id in ids:
                seq_items[s] += len(items)

summary = {
    "files_scanned": len(files),
    "negligible_text": empty,
    "classification_distribution": dict(cls_counts),
    "rai_letters": len(rai_docs),
    "rai_items_total": total_items,
    "rai_items_per_letter_max": max(items_per_doc) if items_per_doc else 0,
    "rai_letters_with_zero_items": sum(1 for d in rai_docs if d["items"] == 0),
    "disciplines": dict(disc),
    "fee_receipt_docs": fee_docs,
    "seq_classification": {s: dict(c) for s, c in seq_cls.items()},
    "seq_rai_items": dict(seq_items),
    "elapsed_s": round(time.time() - t0, 1),
    "caveat": "heuristic extraction; confidence is judgment; corpus "
              "absence = none in the December 2026 public portal corpus",
}
out = str(BASE / f"corpus-scan-{_lo}-{_hi}.json")
json.dump(summary, open(out, "w"), indent=1)
print(json.dumps(summary, indent=1))
