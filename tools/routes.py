"""Generate TT6 routing from DX7 carrier and modulation graphs (one-based operators)."""
from itertools import permutations
from pathlib import Path
import re

# Edges are source -> destination. Feedback is not a feed-forward edge.
# Cross-checked with Google's Music Synthesizer for Android (fm_core.cc).
DX = [
    ("13", "65 54 43 21"), ("13", "65 54 43 21"),
    ("14", "65 54 32 21"), ("14", "65 54 32 21"),
    ("135", "65 43 21"), ("135", "65 43 21"),
    ("13", "65 53 43 21"), ("13", "65 53 43 21"), ("13", "65 53 43 21"),
    ("14", "64 54 32 21"), ("14", "64 54 32 21"),
    ("13", "63 53 43 21"), ("13", "63 53 43 21"),
    ("13", "64 54 43 21"), ("13", "64 54 43 21"),
    ("1", "65 43 51 31 21"), ("1", "65 43 51 31 21"),
    ("1", "65 54 41 31 21"), ("145", "65 64 32 21"),
    ("124", "64 54 32 31"), ("1245", "65 64 32 31"),
    ("1345", "65 64 63 21"), ("1245", "65 64 32"),
    ("12345", "65 64 63"), ("12345", "65 64"),
    ("124", "64 54 32"), ("124", "64 54 32"),
    ("136", "54 43 21"), ("1235", "65 43"),
    ("1236", "54 43"), ("12345", "65"), ("123456", ""),
]
# First operator in the DX feedback path. TT6 R1 always feeds back OP6.
FB = "62666664236266262663366666356566"
TT = [
    ("6", "12 23 34 45 56"), ("36", "12 23 45 56"),
    ("246", "12 34 56"), ("6", "13 23 34 45 56"),
    ("2346", "12 13 14 56"), ("23456", "12 13 14"),
    ("56", "13 23 35 45"), ("2456", "12 34"),
    ("6", "12 13 24 34 45 56"), ("6", "13 24 35 45 56"),
    ("123456", ""), ("23456", "12 13 14 15 16"),
    ("3456", "13 23 14 24 15 25 16 26"), ("356", "12 23 45"),
    ("36", "13 23 46 56"), ("123456", "56"),
]


def best_route(dx, feedback):
    carriers, edges = dx
    wanted = set(edges.split())
    downstream = {feedback}
    for edge in edges.split():
        if edge[0] in downstream:
            downstream.add(edge[1])
    choices = []
    for algo, (outputs, links) in enumerate(TT):
        if len(outputs) != len(carriers):
            continue
        for perm in permutations("123456"):
            lookup = dict(zip("123456", perm))
            if {lookup[o] for o in outputs} != set(carriers):
                continue
            actual = {lookup[a] + lookup[b] for a, b in links.split()}
            # Minimise edits, then missing links, then keep feedback on its branch.
            cost = (len(actual ^ wanted), len(wanted - actual),
                    perm[5] not in downstream, perm[5] != feedback,
                    sum(a != b for a, b in lookup.items()))
            choices.append((cost, algo, "".join(perm)))
    _, algo, order = min(choices)
    return algo, order, carriers


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    assert len(DX) == len(FB) == 32
    routes = [best_route(dx, fb) for dx, fb in zip(DX, FB)]
    for name in ("dx7_to_tt6.py", "public/app.js"):
        path = root / name
        js = name.endswith(".js")
        start = "const ROUTES = [" if js else "ROUTES = ["
        pad = "  " if js else "    "
        lines = [f'{pad}[{a}, "{order}", "{carriers}"],' for a, order, carriers in routes]
        table = start + "\n" + "\n".join(lines) + "\n]"
        text, count = re.subn(re.escape(start) + r".*?\n\]", table, path.read_text("utf8"), flags=re.S)
        assert count == 1
        path.write_bytes(text.encode("utf8"))
