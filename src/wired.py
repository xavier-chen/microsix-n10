"""Cable-inclusive neutral STEP. The moving arm and its service-length data are separate."""

from pathlib import Path
import json
import build123d as b
from cad import model
from cad.build123d import posed
import numpy as np
from scipy.interpolate import BSpline
from arm import micro_six_can
from drive import mark
from control import PORT_Y, PORT_Z


def cable_from_poles(pts, r):
    n = len(pts)
    breaks = np.linspace(0, 1, n - 2)
    spline = BSpline(np.r_[[0.0] * 3, breaks, [1.0] * 3], np.asarray(pts), 3)
    # Loft circular sections in parallel-transport frames. A ruled loft avoids a pipe
    # singularity on the straight strain-relief portion of these S-shaped splines.
    sections = []
    last = None
    for t in np.linspace(0, 1, 81):
        v = spline(t, 1)
        v = v / np.linalg.norm(v)
        if last is None:
            last = np.eye(3)[np.argmin(np.abs(v))]
        x = last - v * np.dot(last, v)
        x = x / np.linalg.norm(x)
        plane = b.Plane(origin=tuple(spline(t)), x_dir=tuple(x), z_dir=tuple(v))
        sections.append(b.Wire.make_circle(r, plane))
        last = x
    return b.Solid.make_loft(sections, ruled=True)


def build_wired(state):
    doc = micro_six_can()
    if state in ("Display", "Reach", "Inspect"):
        mechanical = doc.shape if state == "Display" else posed(doc, state)
    else:
        from arm import NAMES

        joint, value = state.split("_")
        mechanical = posed(doc, {NAMES[int(joint[1:]) - 1]: float(value)})
    data = json.loads((Path(__file__).resolve().parent / "bus_routes.json").read_text())
    route_pose = "Display" if state.startswith("J6_") else state
    spans = [
        mark(cable_from_poles(s["points"], data["diameter"] / 2), f"CAN4_D{i}_D{i + 1}", "#858B88")
        for i, s in enumerate(data["poses"][route_pose], 1)
    ]
    feed = b.Solid.make_cylinder(
        1.50, 33.6, b.Plane(origin=(-55, PORT_Y, 42 + PORT_Z), z_dir=(1, 0, 0))
    )
    spans.insert(0, mark(feed, "Host_12V_CAN4_entry", "#858B88"))
    for group in mechanical.children:
        group.joints.clear()
    return b.Compound(
        children=[*mechanical.children, b.Compound(children=spans, label="Four_core_CAN_trunk")],
        label="Micro_Six_CAN_Wired",
    )


@model
def wired_home():
    return build_wired("Display")


@model
def wired_reach():
    return build_wired("Reach")


@model
def wired_inspect():
    return build_wired("Inspect")


if __name__ == "__main__":
    wired_home()
    wired_reach()
    wired_inspect()
