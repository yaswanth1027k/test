"""Build, re-audit and release a blind public task set with a separate judge key."""
import hashlib
import json
from pathlib import Path
import random
import tempfile
from .layout import make_triplet, question, RULES
from .render import render
from .verify import inspect, decode

LEGEND = ("S is the start; A and B are docks. Cream squares are open aisles. Dark hatched "
          "squares are racks. Gold squares with two bars are narrow aisles. " + RULES)

def save_json(path, data):
    path.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n",encoding="utf-8")

def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build(dest, seed, groups):
    dest = Path(dest)
    if groups < 1:
        raise ValueError("Provide at least one group")
    if dest.exists():
        raise ValueError(f"Destination exists: {dest}. Choose a new folder.")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp)/"release"
        (out/"images").mkdir(parents=True)
        public, key = [], []
        for i in range(groups):
            family,mode,target,variants = make_triplet(seed,i)
            prompt = question(family,mode,target)
            for role,board,expected,edit in variants:
                tid = hashlib.sha256(f"{seed}/{i}/{role}/aisleproof-1".encode()).hexdigest()[:16]
                filename = f"images/{tid}.png"
                path = out/filename
                render(board).save(path)
                visual,dist = inspect(path,prompt)
                if visual != expected:
                    raise ValueError(f"Independent verifiers disagree on task {tid}")
                public.append(dict(id=tid,image=filename,question=prompt,rules=LEGEND))
                key.append(dict(id=tid,group=i,role=role,family=family,mode=mode,
                                answer=expected,distances=dist,edit=edit,sha256=sha(path),grid=len(board)))
        random.Random(f"{seed}/shuffle").shuffle(public)
        save_json(out/"tasks.json",public)
        save_json(out/"key.json",key)
        save_json(out/"release.json",dict(version=1,seed=seed,groups=groups))
        evidence = audit(out)
        save_json(out/"audit.json",evidence)
        out.rename(dest)
    return evidence

def audit(root):
    tasks = load_json(root/"tasks.json")
    keys = load_json(root/"key.json")
    release = load_json(root/"release.json")
    public = {t["id"]:t for t in tasks}
    if len(public) != len(tasks) or len({k["id"] for k in keys}) != len(keys) or set(public) != {k["id"] for k in keys}:
        raise ValueError("Duplicate or mismatched identifiers")
    groups = {}
    for k in keys:
        t = public[k["id"]]
        if set(t) != {"id","image","question","rules"} or t["rules"] != LEGEND:
            raise ValueError("Unexpected public task fields or legend")
        path = root/t["image"]
        actual,dist = inspect(path,t["question"])
        if actual != k["answer"] or dist != k["distances"] or sha(path) != k["sha256"]:
            raise ValueError(f"Image integrity or oracle disagreement on {k['id']}")
        group = groups.setdefault(k["group"],{})
        if k["role"] in group:
            raise ValueError("Duplicate variant")
        group[k["role"]] = (k,t,decode(path))
    if len(groups) != release["groups"]:
        raise ValueError("Group count mismatch")
    for group in groups.values():
        if set(group) != {"base","changed","control"}:
            raise ValueError("Incomplete variant group")
        base,task,grid = group["base"]
        for name in ("changed","control"):
            k,t,variant = group[name]
            diffs = [[r,c] for r,row in enumerate(grid) for c,x in enumerate(row) if x != variant[r][c]]
            if t["question"] != task["question"] or diffs != [k["edit"]]:
                raise ValueError("Task wording or single-cell intervention failed")
            if (k["answer"] != base["answer"]) != (name == "changed"):
                raise ValueError("Unexpected intervention effect")
    return dict(tasks=len(tasks),png_oracle_agreements=len(tasks),groups=len(groups),
                verified_answer_changes=len(groups),verified_irrelevant_edits=len(groups),
                unique_pngs=len({k["sha256"] for k in keys}))
