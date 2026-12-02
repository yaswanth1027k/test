"""Send only an image, legend and question to the chosen vision API. Save success per request."""
import base64
import json
import os
from pathlib import Path
import time
from urllib import request, error, parse
from .dataset import load_json

def packet(provider,model,image,question):
    data = base64.b64encode(image).decode("ascii")
    if provider == "openai":
        return ("https://api.openai.com/v1/chat/completions",{"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"]},
                {"model":model,"messages":[{"role":"user","content":[{"type":"text","text":question},
                 {"type":"image_url","image_url":{"url":"data:image/png;base64,"+data}}]}]})
    if provider == "gemini":
        url = "https://generativelanguage.googleapis.com/v1beta/models/"+parse.quote(model,safe="")+":generateContent"
        return (url,{"x-goog-api-key":os.environ["GEMINI_API_KEY"]},
                {"contents":[{"parts":[{"text":question},{"inline_data":{"mime_type":"image/png","data":data}}]}]})
    raise ValueError("Unknown provider")

def get_answer(provider,model,image,question):
    url,headers,payload = packet(provider,model,image,question)
    req = request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json",**headers})
    for attempt in range(3):
        try:
            with request.urlopen(req,timeout=120) as r:
                data = json.load(r)
            break
        except error.HTTPError as exc:
            if exc.code not in (429,500,502,503,504) or attempt == 2:
                raise RuntimeError(f"{provider} returned HTTP {exc.code}") from None
            time.sleep(2**attempt)
    if provider == "openai":
        return data["choices"][0]["message"].get("content") or "", data.get("model",model)
    parts = data.get("candidates",[{}])[0].get("content",{}).get("parts",[])
    return "".join(p.get("text","") for p in parts if not p.get("thought")), data.get("modelVersion",model)

def read_predictions(path):
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return load_json(path)

def run_provider(root,out,provider,model,limit):
    if limit < 1 or out.suffix != ".jsonl":
        raise ValueError("Use a positive request limit and a .jsonl output.")
    tasks = load_json(root/"tasks.json")
    out.parent.mkdir(parents=True,exist_ok=True)
    existing = read_predictions(out) if out.exists() else []
    ids = {t["id"] for t in tasks}
    if any(r.get("provider") != provider or r.get("model") != model or r["id"] not in ids for r in existing):
        raise ValueError("Output belongs to another model, provider or dataset")
    seen = {r["id"] for r in existing}
    if len(seen) != len(existing):
        raise ValueError("Duplicate predictions in output")
    todo = [t for t in tasks if t["id"] not in seen][:limit]
    with out.open("a",encoding="utf-8") as handle:
        for t in todo:
            prompt = t["rules"]+"\n"+t["question"]+"\nReply with only the answer token."
            result,actual = get_answer(provider,model,(root/t["image"]).read_bytes(),prompt)
            row = dict(id=t["id"],answer=result,provider=provider,model=model,reported_model=actual)
            handle.write(json.dumps(row)+"\n")
            handle.flush()
    return {"new_responses":len(todo),"saved_total":len(seen)+len(todo)}
