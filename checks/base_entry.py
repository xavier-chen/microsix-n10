# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Measure actual D1-D2 sleeve to complete pedestal shroud in the same world frame."""

import json, sys
from pathlib import Path

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent / "src"))
from links import pedestal
from wired import cable_from_poles

data = json.loads((P.parent / "src" / "bus_routes.json").read_text())
shroud = next(s for s in pedestal(None) if s.label == "Pedestal_shroud")
out = {}
for pose, spans in data["poses"].items():
    sleeve = cable_from_poles(spans[0]["points"], data["diameter"] / 2)
    out[pose] = round(shroud.distance_to(sleeve), 4)
(P / "base_entry_clearance_mm.json").write_text(json.dumps(out, indent=2))
assert min(out.values()) > 0, out
print(min(out.items(), key=lambda pair: pair[1]))
