# /// script
# dependencies = ["cad[build123d]", "numpy", "scipy"]
# ///
"""Resolve rigid transforms and fixed-length cable paths for the README animation."""

from pathlib import Path
import sys, json, math
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from arm import POSES, LIMITS, frames
from drive import CENTER
import build123d as b

base = root / "build"
base.mkdir(exist_ok=True)
routes = json.loads((root / "src/bus_routes.json").read_text())
axes = frames()[0]
keys = ["Display", "Reach", "Inspect", "Display"]


def revolve(f, angle):
    a = np.array(list(f.z_axis.direction))
    p = np.array(list(f.position))
    R = Rotation.from_rotvec(a * np.deg2rad(angle)).as_matrix()
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = p - R @ p
    return m


def chain(angles):
    G = [np.eye(4)]
    P = []
    for i, (f, v) in enumerate(zip(axes, angles)):
        P.append(G[-1] @ revolve(f * b.Pos(X=-CENTER), (-3 if i in (1, 2) else -2) * v))
        G.append(G[-1] @ revolve(f, v))
    return np.stack(G + P)


def apply(points, M):
    return points @ M[:3, :3].T + M[:3, 3]


def pole(k, i):
    return np.asarray(routes["poses"][k][i]["points"])


def anchors(k, i):
    return np.array([pole(k, i)[0], pole(k, i)[-1]])


trans = {k: chain(POSES[k]) for k in keys}
for k in keys[1:3]:
    for i in range(5):
        actual = anchors(k, i)
        neutral = anchors("Display", i)
        ref = np.array([apply(p, trans[k][i + j]) for j, p in enumerate(neutral)])
        np.testing.assert_allclose(actual, ref, atol=1e-4)


def carry(M, k, i):
    """Transport each end with its own link, blending only between the anchors."""
    pts = pole(k, i)
    w = np.clip(np.linspace(-0.22, 1.22, len(pts)), 0, 1)[:, None]
    ends = [apply(pts, M[j] @ np.linalg.inv(trans[k][j])) for j in (i, i + 1)]
    return (1 - w) * ends[0] + w * ends[1]


def pose(a, b, t):
    f = (1 - math.cos(math.pi * t)) / 2
    angles = (1 - f) * np.asarray(POSES[a]) + f * np.asarray(POSES[b])
    M = chain(angles)
    cables = []
    for i in range(5):
        poles = (1 - f) * carry(M, a, i) + f * carry(M, b, i)
        u = np.linspace(0, 1, len(poles))[:, None]
        # Correct mid-span slack, holding the first and last tangents fixed.
        bulge = (poles - ((1 - u) * poles[0] + u * poles[-1])) * np.sin(np.pi * u) ** 2
        bulge[[1, -2]] = 0
        grid = np.linspace(0, 1, 81)

        def centerline(s):
            return BSpline(routes["knots"], poles + s * bulge, 3)(grid)

        def error(s):
            return (
                np.linalg.norm(np.diff(centerline(s), axis=0), axis=1).sum() - routes["targets"][i]
            )

        s = brentq(error, -0.6, 2.0)
        cables.append(centerline(s))
    M[:, :3, 3] *= 0.001
    return angles, M, np.stack(cables) * 0.001


schedule = [34, 36, 33]
q, m, w = [
    np.stack(x)
    for x in zip(
        *(pose(keys[j], keys[j + 1], i / n) for j, n in enumerate(schedule) for i in range(n))
    )
]
np.savez(base / "motion.npz", angle=q, matrix=m, wire=w, limits=LIMITS)
lengths = np.linalg.norm(np.diff(w, axis=2), axis=3).sum(axis=2) * 1000
assert np.max(np.abs(lengths - routes["targets"])) < 0.01
print(len(q), "frames, five spans within 0.01 mm of target polyline lengths")
