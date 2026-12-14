# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Test rear insertion of the rigid motor and sensor subassembly against the real combined housings."""

from pathlib import Path
import sys, json
import build123d as b

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent / "src"))
from arm import bodies

gs, pins, fs = bodies()
out = {}
for i in (0, 1, 2, 4, 5):
    f = fs[i]
    group = gs[i]
    part = lambda n: f.inverse() * next(item for item in group.children if item.label == n)
    core = part("Structural_housing")
    motor = part("N10_12V_mechanical_reference")
    shaft = f.inverse() * next(x for x in pins[i].children if x.label == "output_d_shaft")
    sensor = b.Compound(children=[part("Printed_sensor_cradle"), part("TOPVR_absolute_sensor")])
    out[str(i + 1)] = {}
    for label, obj, obstacles in [
        ("motor", b.Compound(children=[motor, shaft]), [core]),
        ("sensor", sensor, [core, motor]),
    ]:
        collisions = []
        for mm in list(range(46, 0, -2)) + [1, 0.5, 0]:
            moving = b.Pos(Z=-mm) * obj
            for k, ob in enumerate(obstacles):
                if ob.distance_to(moving) > 1e-5:
                    continue
                # Boolean on touching nested motor compounds can include unrelated shells.
                # Resolve a possible contact on each constituent pair of solids.
                for ms in moving.solids():
                    for os in ob.solids():
                        if os.distance_to(ms) > 1e-5:
                            continue
                        hits = os.intersect(ms)
                        vol = sum(abs(ss.volume) for hit in (hits or []) for ss in hit.solids())
                        if vol > 0.002:
                            collisions.append([mm, k, round(vol, 4)])
        out[str(i + 1)][label] = collisions
        print(i + 1, label, collisions[:3], flush=True)
    (P / "insertion.json").write_text(json.dumps(out, indent=2))
