# /// script
# dependencies = ["cad[build123d]"]
# ///
from pathlib import Path
import subprocess, sys, json

p = Path(__file__).resolve().parent
sys.path.insert(0, str(p.parent / "src"))
from cad import model
from wired import build_wired
from classify_contact import classify


@model
def tool_negative():
    return build_wired("J6_-80")


@model
def tool_positive():
    return build_wired("J6_80")


if __name__ == "__main__":
    record = {}
    for name, fn in [("J6_-80", tool_negative), ("J6_80", tool_positive)]:
        obj = fn()
        res = subprocess.run(
            ["cad", "model", "interference", obj.id, "--json"], text=True, capture_output=True
        )
        m = json.loads(res.stdout)["measurements"]
        record[name] = dict(
            unexpected=[c for c in m["overlaps"] if classify(*c["between"]) == "collision"],
            unmeasured=m["unmeasured"],
        )
    (p / "tool_limits.json").write_text(json.dumps(record, indent=2))
    print(record)
