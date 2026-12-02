"""Extract original release PNGs from the interactive demo and verify every byte."""
from pathlib import Path
import base64
import hashlib
import json

def restore(root):
    sample = root / "sample"
    images = sample / "images"
    images.mkdir(exist_ok=True)
    demo = (root / "Demo.html").read_text(encoding="utf-8")
    raw = demo.split("const cases=", 1)[1]
    cases, _ = json.JSONDecoder().raw_decode(raw)
    keys = json.loads((sample / "key.json").read_text(encoding="utf-8"))
    added = 0
    for task in keys:
        data_url = cases[task["group"]]["plans"][task["role"]]["img"]
        header, payload = data_url.split(",", 1)
        if header != "data:image/png;base64":
            raise ValueError("Unsupported embedded image format")
        png = base64.b64decode(payload, validate=True)
        path = images / (task["id"] + ".png")
        if hashlib.sha256(png).hexdigest() != task["sha256"]:
            raise ValueError(f"Embedded image failed its hash check: {path.name}")
        if path.exists():
            if path.read_bytes() != png:
                raise ValueError(f"Existing image differs from release: {path.name}")
        else:
            path.write_bytes(png)
            added += 1
    print(f"Verified {len(keys)} release images. Extracted {added} PNGs.")

if __name__ == "__main__":
    restore(Path(__file__).resolve().parent)
