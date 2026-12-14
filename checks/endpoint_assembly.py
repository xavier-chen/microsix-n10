# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Exact OCCT interference at ten retained, individual travel limits, with the fitted cable at each.
Run with cad run checks/endpoint_assembly.py. All models are temporary check configurations."""

from pathlib import Path
import sys, subprocess, json

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent / "src"))
from cad import model
from wired import build_wired
from classify_contact import classify


@model
def J1_minus_80():
    return build_wired("J1_-80")


@model
def J1_plus_80():
    return build_wired("J1_80")


@model
def J2_minus_26():
    return build_wired("J2_-26")


@model
def J2_plus_53():
    return build_wired("J2_53")


@model
def J3_minus_48():
    return build_wired("J3_-48")


@model
def J3_plus_30():
    return build_wired("J3_30")


@model
def J4_minus_80():
    return build_wired("J4_-80")


@model
def J4_plus_80():
    return build_wired("J4_80")


@model
def J5_minus_43():
    return build_wired("J5_-43")


@model
def J5_plus_55():
    return build_wired("J5_55")


if __name__ == "__main__":
    out = {}
    for state, make in [
        ("J1_-80", J1_minus_80),
        ("J1_80", J1_plus_80),
        ("J2_-26", J2_minus_26),
        ("J2_53", J2_plus_53),
        ("J3_-48", J3_minus_48),
        ("J3_30", J3_plus_30),
        ("J4_-80", J4_minus_80),
        ("J4_80", J4_plus_80),
        ("J5_-43", J5_minus_43),
        ("J5_55", J5_plus_55),
    ]:
        doc = make()
        proc = subprocess.run(
            ["cad", "model", "interference", doc.id, "--json"], capture_output=True, text=True
        )
        if not proc.stdout:
            raise RuntimeError(proc.stderr)
        out_json = proc.stdout
        m = json.loads(out_json)["measurements"]
        bad = [entry for entry in m["overlaps"] if classify(*entry["between"]) == "collision"]
        out[state] = dict(unexpected=bad, unmeasured=m["unmeasured"])
        print(state, len(bad), len(m["unmeasured"]), flush=True)
        (P / "endpoint_clearance.json").write_text(json.dumps(out, indent=2))
