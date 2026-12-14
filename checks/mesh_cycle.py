# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Check conjugate tooth envelopes on the actual OCCT end profiles, for one full mesh period."""

import json, sys, math
from pathlib import Path
import build123d as b, numpy as np
from shapely import Polygon
from shapely import affinity

p = Path(__file__).resolve().parent
sys.path.insert(0, str(p.parent / "src"))
from drive import gear, GEAR_Z, FACE_WIDTH, PA, HELIX, tooth_system, CENTER


def section(s):
    face = min(s.faces().filter_by(b.GeomType.PLANE), key=lambda f: f.center().Z)
    # Wire's curve parameter follows the connected outline and is in normalized arc length.
    wire = face.outer_wire()
    pts = wire.positions(np.linspace(0, 1, 8193))
    return Polygon([(v.X, v.Y) for v in pts])


def common(a, b):
    return sum(abs(s.volume) for obj in (a.intersect(b) or []) for s in obj.solids())


results = []
for n, N in [(8, 16), (6, 18)]:
    ap = gear(n, 0, 1)
    ag = gear(N, math.pi / N, 1)
    wp, wg = section(ap), section(ag)
    assert wp.is_valid and wg.is_valid
    min_gap = 1e9
    peak = 0
    for deg in np.linspace(0, 360 / n, 361):
        pin = affinity.translate(affinity.rotate(wp, deg, origin=(0, 0)), -CENTER, 0)
        whe = affinity.rotate(wg, -deg * n / N, origin=(0, 0))
        gap = pin.distance(whe)
        min_gap = min(min_gap, gap)
        if gap < 1e-8:
            peak = max(peak, pin.intersection(whe).area)
    planting = common(b.Pos(X=-CENTER) * b.Rot(Z=180 / n) * ap, ag)
    assert planting > 1.0, planting
    exact = [
        common(b.Pos(X=-CENTER) * b.Rot(Z=t) * ap, b.Rot(Z=-t * n / N) * ag)
        for t in (0, 90 / n, 180 / n, 270 / n)
    ]
    assert max(exact) < 0.0001 and peak < 0.0001, (exact, peak)
    rb = [i / 2 * math.cos(PA) for i in (n, N)]
    aw = math.acos(sum(rb) / CENTER)
    radii = [i / 2 + tooth_system(i)[0] for i in (n, N)]
    eps_a = (
        sum(math.sqrt(rt**2 - base**2) for rt, base in zip(radii, rb)) - CENTER * math.sin(aw)
    ) / (math.pi * math.cos(PA))
    eps_b = FACE_WIDTH * math.tan(HELIX) / math.pi
    tips = []
    for i, rt, rbase in zip((n, N), radii, rb):
        aa = math.acos(rbase / rt)
        half = (
            (math.pi / 2 + 2 * tooth_system(i)[2] * math.tan(PA)) / i
            - 0.030 / (i / 2)
            + math.tan(PA)
            - PA
            - math.tan(aa)
            + aa
        )
        tips.append(round(2 * rt * math.sin(half), 3))
    results.append(
        dict(
            teeth=[n, N],
            tip_chord_mm=tips,
            center_mm=CENTER,
            helix_deg=24,
            face_width_mm=FACE_WIDTH,
            transverse_contact=round(eps_a, 4),
            overlap_contact=round(eps_b, 4),
            total_contact=round(eps_a + eps_b, 4),
            profile_samples=361,
            minimum_unloaded_profile_gap_mm=round(min_gap, 5),
            max_planar_overlap_mm2=peak,
            four_exact_overlaps_mm3=exact,
            intentionally_misindexed_overlap_mm3=planting,
        )
    )
    print(results[-1], flush=True)
(p / "gear_cycle.json").write_text(json.dumps(results, indent=2))
