"""Generate warehouse plans and solve them on their symbolic cell graph."""
from collections import deque
import random

FAMILIES = ("reachability", "distance", "nearest", "coverage")
STEPS = ((0, 1), (0, -1), (1, 0), (-1, 0))
RULES = ("Move one square per step, horizontally or vertically. Racks block everyone. "
         "People may use narrow aisles. Carts may only use open aisles. "
         "Start and dock squares are open; you may pass through a dock.")

def question(family, mode, target):
    subject = "a person on foot" if mode == "foot" else "a loaded cart"
    parts = {
        "reachability": f"Can {subject} reach dock {target} from S? Answer YES or NO.",
        "distance": f"What is the fewest steps for {subject} from S to dock {target}? Answer with an integer, or X if unreachable.",
        "nearest": f"Which dock is closest to S for {subject}? Answer A, B, TIE, or NONE if neither is reachable.",
        "coverage": f"How many of the two docks can {subject} reach from S? Answer 0, 1, or 2.",
    }
    return parts[family]

def generate_plan(rng, size):
    board = [["#"] * size for _ in range(size)]
    board[0][0] = "."
    stack = [(0, 0)]
    while stack:
        r, c = stack[-1]
        candidates = [(r+2*dy, c+2*dx, dy, dx) for dy, dx in STEPS
                      if 0 <= r+2*dy < size and 0 <= c+2*dx < size and board[r+2*dy][c+2*dx] == "#"]
        if not candidates:
            stack.pop()
            continue
        nr, nc, dy, dx = rng.choice(candidates)
        board[nr][nc] = board[r+dy][c+dx] = "."
        stack.append((nr, nc))
    for r in range(size):
        for c in range(size):
            if board[r][c] == "#" and (r+c) % 2 and rng.random() < .18:
                board[r][c] = "."
    floor = [(r,c) for r in range(size) for c in range(size) if board[r][c] == "."]
    endpoints = rng.sample(floor, 3)
    for (r,c), tag in zip(endpoints, "SAB"):
        board[r][c] = tag
    for r,c in floor:
        if board[r][c] == "." and rng.random() < .09:
            board[r][c] = "~"
    return tuple("".join(row) for row in board)

def distances(board, mode):
    points = {tile:(r,c) for r,row in enumerate(board) for c,tile in enumerate(row) if tile in "SAB"}
    start = points["S"]
    queue = deque([start])
    d = {start:0}
    while queue:
        r,c = queue.popleft()
        for dy,dx in STEPS:
            dest = nr,nc = r+dy,c+dx
            if not (0 <= nr < len(board) and 0 <= nc < len(board[0])) or dest in d:
                continue
            if board[nr][nc] == "#" or (board[nr][nc] == "~" and mode == "cart"):
                continue
            d[dest] = d[r,c]+1
            queue.append(dest)
    return {dock:d.get(points[dock]) for dock in "AB"}

def answer(board, family, mode, target):
    d = distances(board, mode)
    if family == "distance":
        return "X" if d[target] is None else str(d[target])
    if family == "reachability":
        return "NO" if d[target] is None else "YES"
    if family == "coverage":
        return str(sum(n is not None for n in d.values()))
    a,b = (float("inf") if d[t] is None else d[t] for t in "AB")
    if a == b:
        return "NONE" if d["A"] is None else "TIE"
    return "A" if a < b else "B"

def mutations(board, mode, rng):
    candidates = []
    for r,row in enumerate(board):
        for c,old in enumerate(row):
            if old in "SAB":
                continue
            # A cart can also experience a width change; both controls alter traversability.
            if old == ".":
                new = rng.choice(("#","~")) if mode == "cart" else "#"
            else:
                new = "." if old == "#" or mode == "cart" else "#"
            candidates.append((r,c,new))
    rng.shuffle(candidates)
    for r,c,new in candidates:
        row = board[r][:c] + new + board[r][c+1:]
        yield board[:r] + (row,) + board[r+1:], [r,c]

def make_triplet(seed, index):
    rng = random.Random(f"{seed}/{index}/v1")
    family = FAMILIES[index % 4]
    # Alternate mode and board size within each family.
    mode = "cart" if (index//4 + index%4) % 2 else "foot"
    size = (7,9)[(index//8 + index%4) % 2]
    target = rng.choice("AB")
    for attempt in range(300):
        base = generate_plan(rng,size)
        old = answer(base,family,mode,target)
        for changed, where in mutations(base,mode,rng):
            new = answer(changed,family,mode,target)
            if old == new:
                continue
            if family == "distance" and (index//4) % 2 == 0 and "X" in (old,new):
                continue
            if (index//4 + index%4) % 3 == 0:
                base,changed,old,new = changed,base,new,old
            for neutral, control_where in mutations(base,mode,rng):
                if control_where != where and answer(neutral,family,mode,target) == old:
                    return family,mode,target,[
                        ("base",base,old,None),("changed",changed,new,where),
                        ("control",neutral,old,control_where)]
            break
    raise RuntimeError(f"Could not construct group {index} using seed {seed}")
