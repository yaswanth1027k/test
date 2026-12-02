"""Read only the released PNG and visible question. No generator, renderer or solver imports."""
import re
from PIL import Image

# Pixel grammar v1. The reference implementation reads tile interiors at five points.
SWATCHES = {(244,240,231):"open", (52,69,81):"rack", (242,205,133):"narrow",
            (9,110,100):"S", (40,85,160):"A", (113,69,124):"B"}
def decode(path):
    with Image.open(path) as source:
        im = source.convert("RGB")
    width,height = im.size
    if width != height or (width-24)%44 or width < 68:
        raise ValueError("Unexpected floor plan dimensions")
    n = (width-24)//44
    rows = []
    for r in range(n):
        row = []
        for c in range(n):
            samples = [im.getpixel((12+c*44+dx,12+r*44+dy)) for dx,dy in
                       ((4,4),(37,4),(4,37),(37,37),(21,5))]
            if len(set(samples)) != 1 or samples[0] not in SWATCHES:
                raise ValueError(f"Unknown or inconsistent cell at row {r}, column {c}")
            row.append(SWATCHES[samples[0]])
        rows.append(row)
    for marker in ("S","A","B"):
        if sum(row.count(marker) for row in rows) != 1:
            raise ValueError(f"Expected one {marker} marker")
    return rows

def inspect(path, prompt):
    rows = decode(path)
    if "a loaded cart" in prompt:
        blocks = {"rack","narrow"}
    elif "a person on foot" in prompt:
        blocks = {"rack"}
    else:
        raise ValueError("Unknown movement rule")
    # Repeated simultaneous distance relaxation is independent of the generator's queue traversal.
    n = len(rows)
    inf = n*n+1
    levels = [[0 if cell == "S" else inf for cell in row] for row in rows]
    while True:
        previous = [row[:] for row in levels]
        for r in range(n):
            for c in range(n):
                if rows[r][c] in blocks:
                    continue
                incoming = [previous[y][x]+1 for y,x in ((r-1,c),(r+1,c),(r,c-1),(r,c+1))
                            if 0 <= y < n and 0 <= x < n]
                levels[r][c] = min([previous[r][c]]+incoming)
        if previous == levels:
            break
    docks = {cell:levels[r][c] for r,row in enumerate(rows) for c,cell in enumerate(row) if cell in ("A","B")}
    reachable = sorted((d,tag) for tag,d in docks.items() if d < inf)
    if prompt.startswith("How many"):
        result = str(len(reachable))
    elif prompt.startswith("Which dock"):
        if not reachable:
            result = "NONE"
        elif len(reachable) == 2 and reachable[0][0] == reachable[1][0]:
            result = "TIE"
        else:
            result = reachable[0][1]
    else:
        target = re.search(r"to dock ([AB])|reach dock ([AB])",prompt)
        if not target:
            raise ValueError("Missing dock in question")
        dist = docks[target[1] or target[2]]
        if prompt.startswith("Can "):
            result = "YES" if dist < inf else "NO"
        elif prompt.startswith("What is the fewest"):
            result = str(dist) if dist < inf else "X"
        else:
            raise ValueError("Unknown question")
    return result, {k:(v if v < inf else None) for k,v in docks.items()}
