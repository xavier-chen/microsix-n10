"""Micro Six, six physical revolute axes with six coupled input pinions. Units mm."""

import copy
from math import cos, sin, radians
import build123d as b
from cad import model
from cad.build123d import configuration_sequence, gear_pair, mechanism_state
from drive import (
    bore_y,
    cyl,
    box,
    BOLTS,
    CENTER,
    DARK,
    FACE,
    GRAPH,
    METAL,
    PEARL,
    AMBER,
    joint_parts,
    mark,
    ring,
)
from print_fits import side_capture
from control import BACK, controller_proxy, service_bay, local_leads, bus_taps
from links import (
    axial_details,
    hub_face,
    tool_nose,
    loc,
    pedestal,
    return_bracket,
    saddle,
    upper_link,
)

UPPER = model.param("upper_arm", 56.0, min=52, max=72, unit="mm")
ELBOW_RETURN = 26.0
WRIST_RETURN = 26.0
NAMES = ["J1_base", "J2_shoulder", "J3_elbow", "J4_forearm", "J5_wrist", "J6_tool"]
LIMITS = [(-80, 80), (-26, 53), (-48, 30), (-80, 80), (-43, 55), (-80, 80)]
POSES = {
    "Display": (0, 0, 0, 0, 0, 0),
    "Reach": (16, -26, -35, -20, 26, 28),
    "Inspect": (-27, -18, -16, 36, 25, -38),
}


def vec(theta):
    return b.Vector(cos(radians(theta)), 0, sin(radians(theta)))


def frames():
    y = b.Vector(0, 1, 0)
    dz = b.Vector(0, 0, 1)
    dx = b.Vector(1, 0, 0)
    up, fore, tool = vec(108), vec(8), vec(-44)
    origin1 = b.Vector(0, 0, 2 - BACK)
    f1 = loc(origin1, dx, dz)
    # The four side-mount holes are centred over the roll flange.
    shoulder = origin1 + dz * (FACE + 8.4 + 11.20) + dx * 4.55 - y * 7.30
    f2 = loc(shoulder, dx, -y)
    ef = shoulder + up * UPPER - y * FACE
    elbow = ef - y * BACK
    f3 = loc(elbow, up, y)
    # Locate the forearm and tool spindles on the central plane of the two pitch housings.
    ecenter = b.Vector(elbow.X, 0, elbow.Z)
    back4 = ecenter + fore * ELBOW_RETURN
    f4 = loc(back4 - fore * BACK, y, fore)
    pitch_x = y.cross(fore).normalized()
    wrist = f4.position + fore * (FACE + 3.2 + 11.20) + pitch_x * 4.55 - y * 7.30
    f5 = loc(wrist, pitch_x, -y)
    wc = b.Vector(wrist.X, 0, wrist.Z)
    back6 = wc + tool * WRIST_RETURN
    f6 = loc(back6 - tool * BACK, y, tool)
    return [f1, f2, f3, f4, f5, f6], up, fore, tool


def occurrence(frame, parts):
    return [frame * copy.copy(p) for p in parts]


def bodies():
    board = controller_proxy()
    regular = joint_parts()
    lift = joint_parts(lift=True)
    fs, up, fore, tool = frames()
    y = b.Vector(0, 1, 0)
    groups = [[] for _ in range(7)]
    pins = []
    for i, f in enumerate(fs):
        fixed, output, pin = lift if i in (1, 2) else regular
        fixed_parts = list(fixed)
        bay = service_bay(i == 5, load_nuts=i in (0, 2, 3, 5))
        casing = fixed[0].fuse(bay[0])
        if i in (1, 4):
            core, nuts = side_capture(
                casing.cut(
                    bore_y(1.05, -11.35, 11.0, -4.55, -7.30),
                    bore_y(2.12, -11.35, -8.15, -4.55, -7.30),
                )
            )
            fixed_parts[0] = mark(core, "Structural_housing", PEARL)
            fixed_parts.extend(nuts)
        else:
            # Only shoulder and wrist pitch use the perpendicular side mounting pad.
            fixed_parts[0] = mark(
                casing.cut(
                    box(-24, 15, -14, -10.40, -24.19, 8.55).cut(cyl(11.10, 3.2, 8.56))
                    if i == 2
                    else box(-24, 15, -14, -10.40, -24.19, 8.55)
                ),
                "Structural_housing",
                PEARL,
            )
        if i in (3, 5):
            fixed_parts = axial_details(fixed_parts, i)
        fixed_parts = [p for p in fixed_parts if p.label != "Rear_service_plate"]
        last = i == 5
        pcb = copy.copy(board)
        pcb.label = f"D{i + 1}_Controller_placeholder"
        fixed_parts += [pcb, *bay[1:], *local_leads(), *bus_taps(last)]
        groups[i] += occurrence(f, fixed_parts)
        moving_parts = list(output)
        if i == 5:
            moving_parts[1] = mark(output[1].fuse(tool_nose()), "Printed_tool_hub", GRAPH)
        groups[i + 1] += occurrence(f, moving_parts)
        pins.append(b.Compound(children=occurrence(f, pin), label="Input_train_" + str(i + 1)))
    f1, f2, f3, f4, f5, f6 = fs
    groups[0] += pedestal(f1)
    for group_index, first, next_joint in ((1, f1, f2), (4, f4, f5)):
        plate, bolts = saddle(first * b.Pos(Z=FACE), next_joint, group_index == 1)
        # The printed saddle seats on a separate four-hole printed hub.
        # Install the four axial screws first; the transverse cartridge then closes the face.
        from drive import cone, screw

        face = first * b.Pos(Z=FACE)
        thick = 8.4 if group_index == 1 else 3.2
        hardware = []
        seat = thick - (0.65 if group_index == 1 else 0)
        for hx, hy in BOLTS:
            plate = plate.cut(
                face * cyl(1.15, -3.1, thick + 0.05, hx, hy),
                face * cyl(2.10, seat, thick + 0.05, hx, hy),
                face * cone(1.15, 2.10, seat - 0.94, seat + 0.01, hx, hy),
            )
            length = 10 if group_index == 1 else 6
            hardware.append(face * screw(hx, hy, seat - 0.03, length, 1.96, 0.80))
        groups[group_index] += [
            mark(plate, "Turntable" if group_index == 1 else "Wrist_cross_mount", GRAPH),
            bolts,
            mark(b.Compound(hardware), "Hub_to_saddle_M2", METAL),
        ]
    groups[2] += upper_link(f2 * b.Pos(Z=FACE), f3 * b.Pos(Z=BACK) * b.Rot(X=180), up, UPPER)
    groups[3] += return_bracket(f3 * b.Pos(Z=FACE), f4 * b.Pos(Z=BACK), fore, y, ELBOW_RETURN)
    groups[5] += return_bracket(
        f5 * b.Pos(Z=FACE), f6 * b.Pos(Z=BACK), tool, -y, WRIST_RETURN, continuous_rib=True
    )
    for idx, face, h in [
        (2, f2 * b.Pos(Z=FACE), 4.8),
        (2, f3 * b.Pos(Z=BACK) * b.Rot(X=180), 4.8),
        (3, f3 * b.Pos(Z=FACE), 3.8),
        (5, f5 * b.Pos(Z=FACE), 3.8),
    ]:
        groups[idx] += hub_face(face, h)
    names = [
        "Pedestal",
        "Shoulder_turret",
        "Upper_arm",
        "Elbow_and_forearm",
        "Rolling_wrist",
        "Wrist_and_tool_drive",
        "Tool_flange",
    ]
    bodies = [b.Compound(children=p, label=name) for p, name in zip(groups, names)]
    return bodies, pins, fs


@model
def micro_six_can():
    bodies_, pins, fs = bodies()
    for i, (name, f) in enumerate(zip(NAMES, fs)):
        lo, hi = LIMITS[i]
        ratio = 3.0 if i in (1, 2) else 2
        for label, offset, child, limits in [
            ("output_" + str(i + 1), 0, bodies_[i + 1], (lo, hi)),
            ("pinion_" + str(i + 1), -CENTER, pins[i], (-ratio * hi, -ratio * lo)),
        ]:
            site = f * b.Pos(X=offset)
            hinge = b.RevoluteJoint(
                label,
                bodies_[i],
                axis=b.Axis(site.position, site.z_axis.direction),
                angular_range=limits,
            )
            b.RigidJoint(label, child, hinge.location)
            hinge.connect_to(child.joints[label], angle=0)
    arm = b.Compound(children=[*bodies_, *pins], label="Micro_Six_CAN12")
    for i, name in enumerate(NAMES, 1):
        gear_pair(
            arm, name, **{"output_" + str(i): 1, "pinion_" + str(i): (-3.0 if i in (2, 3) else -2)}
        )
    for name, pose in POSES.items():
        mechanism_state(arm, name, **dict(zip(NAMES, pose)))
    return configuration_sequence(
        arm, "Articulation", [(0, "Display"), (2.7, "Reach"), (5.6, "Inspect"), (8.2, "Display")]
    )


if __name__ == "__main__":
    micro_six_can()
