"""Strict scoring with full denominators and two paired interventions."""
from collections import Counter, defaultdict
from .dataset import load_json
from .verify import decode

def normalized(value):
    return str(value).strip().upper() if isinstance(value,(str,int)) and not isinstance(value,bool) else ""

def score(keys, predictions):
    refs = {k["id"]:k for k in keys}
    pred = {}
    for row in predictions:
        tid = row["id"]
        if tid in pred or tid not in refs:
            raise ValueError(f"Duplicate or unknown prediction: {tid}")
        pred[tid] = normalized(row.get("answer"))
    by_family = defaultdict(list)
    by_mode = defaultdict(list)
    grouped = defaultdict(dict)
    for k in keys:
        reply = pred.get(k["id"],"")
        correct = bool(reply) and reply == k["answer"]
        by_family[k["family"]].append(correct)
        by_mode[k["mode"]].append(correct)
        grouped[k["group"]][k["role"]] = correct
    def fraction(values):
        return {"correct":sum(values),"total":len(values)}
    groups = [g for g in grouped.values() if set(g) == {"base","changed","control"}]
    return {
        "answered":sum(bool(v) for v in pred.values()), "missing_or_empty":len(keys)-sum(bool(v) for v in pred.values()),
        "overall":fraction([v for values in by_family.values() for v in values]),
        "by_family":{k:fraction(v) for k,v in sorted(by_family.items())},
        "by_mode":{k:fraction(v) for k,v in sorted(by_mode.items())},
        "base_and_changed_correct":fraction([g["base"] and g["changed"] for g in groups]),
        "base_and_control_correct":fraction([g["base"] and g["control"] for g in groups]),
        "all_three_correct":fraction([all(g.values()) for g in groups])
    }

def baselines(root):
    public = load_json(root/"tasks.json")
    result = {"fixed_text":[],"manhattan":[]}
    for t in public:
        prompt = t["question"]
        grid = decode(root/t["image"])
        points = {v:(r,c) for r,row in enumerate(grid) for c,v in enumerate(row) if v in ("S","A","B")}
        r,c = points["S"]
        dist = {k:abs(y-r)+abs(x-c) for k,(y,x) in points.items() if k in "AB"}
        if prompt.startswith("Which dock"):
            fixed = "A"
            man = "TIE" if dist["A"] == dist["B"] else min(dist,key=dist.get)
        elif prompt.startswith("Can "):
            fixed = man = "YES"
        elif prompt.startswith("How many"):
            fixed = man = "2"
        else:
            target = "A" if "to dock A?" in prompt else "B"
            fixed,man = "4",str(dist[target])
        for name,val in (("fixed_text",fixed),("manhattan",man)):
            result[name].append({"id":t["id"],"answer":val})
    return result
