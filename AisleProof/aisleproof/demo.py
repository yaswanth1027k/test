"""Create a self-contained interactive exhibit from any validated release."""
import base64
import json
from pathlib import Path
from .dataset import audit,load_json
from .verify import decode

def export_demo(root,out):
    audit(root)
    keys=load_json(root/"key.json")
    tasks={r["id"]:r for r in load_json(root/"tasks.json")}
    groups={}
    symbols={"open":".","narrow":"~","rack":"#","S":"S","A":"A","B":"B"}
    for k in keys:
        task=tasks[k["id"]]
        path=root/task["image"]
        g=groups.setdefault(k["group"],dict(family=k["family"],mode=k["mode"],question=task["question"],plans={}))
        g["plans"][k["role"]]=dict(answer=k["answer"],edit=k["edit"],
            board=["".join(symbols[v] for v in row) for row in decode(path)],
            img="data:image/png;base64,"+base64.b64encode(path.read_bytes()).decode("ascii"))
    template=Path(__file__).with_name("demo-template.html").read_text(encoding="utf-8")
    out.write_text(template.replace("__RELEASE_DATA__",json.dumps(list(groups.values()),separators=(",",":"))),encoding="utf-8")
