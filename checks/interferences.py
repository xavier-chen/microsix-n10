# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Check the public assembly with controller mounting proxies, including routed cables."""

from pathlib import Path
import json, re, subprocess, sys
import build123d as b

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from wired import wired_home, wired_reach, wired_inspect
from classify_contact import classify

out = {}
for state, fn in [("Display", wired_home), ("Reach", wired_reach), ("Inspect", wired_inspect)]:
    d = fn()
    cmd = subprocess.run(
        ["cad", "model", "interference", d.id, "--json"], capture_output=True, text=True
    )
    m = json.loads(cmd.stdout)["measurements"]
    counts = {}
    bad = []
    for pair in m["overlaps"]:
        key = classify(*pair["between"])
        counts[key] = counts.get(key, 0) + 1
        if key == "collision":
            bad.append(pair)
    out[state] = dict(counts=counts, collisions=bad, unmeasured=m["unmeasured"])
    print(state, counts, "unmeasured", len(m["unmeasured"]), flush=True)
(HERE / "assembly_clearance.json").write_text(json.dumps(out, indent=2))
