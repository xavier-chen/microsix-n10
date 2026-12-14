# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Space for the long central screw to withdraw until the torque flats enter the gear."""

from pathlib import Path
import json, sys
import build123d as b

p = Path(__file__).resolve().parent
sys.path.insert(0, str(p.parent / "src"))
from arm import bodies

gs, _, fs = bodies()
result = {}
for j in (0, 3):
    f = fs[j]
    g = gs[j + 1]

    def item(n):
        return f.inverse() * next(s for s in g.children if s.label == n)

    center = item("Spindle_retainer")
    obstacles = [
        item(n)
        for n in (
            "Printed_output_hub",
            "Structural_housing",
            "Turntable" if j == 0 else "Wrist_cross_mount",
            "Printed_sensor_cradle",
            "N10_12V_mechanical_reference",
        )
    ]
    overlaps = []
    for i in range(12):
        dz = i * 0.5
        screw = b.Pos(Z=dz) * center
        for k, ob in enumerate(obstacles):
            if ob.distance_to(screw) > 0.0001:
                continue
            vol = sum(s.volume for obj in (screw.intersect(ob) or []) for s in obj.solids())
            if vol > 0.001:
                overlaps.append([dz, k, vol])
    result[str(j + 1)] = dict(retraction_mm=5.5, step_mm=0.5, overlaps=overlaps)
(p / "hub_access.json").write_text(json.dumps(result, indent=2))
print(result)
