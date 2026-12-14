"""Shared ZGA12-N10 joint. Motor mounting face z=0, output axis at x=y=0. mm."""

from math import acos, cos, pi, radians, sin, sqrt, tan, degrees
from pathlib import Path
import build123d as b

PEARL = "#D8D9D5"
GRAPH = "#465058"
DARK = "#2D353A"
AMBER = "#EC8043"
METAL = "#ABAFAC"
BRASS = "#BC9251"
CENTER = 12.04
REAR = -25.7
FACE = 15.15
COVER = [(-15.2, -7.30), (-15.2, 7.30), (7.78, -7.12), (7.78, 7.12)]
BOLTS = [(6 * cos(pi / 4 + i * pi / 2), 6 * sin(pi / 4 + i * pi / 2)) for i in range(4)]


def mark(s, name, color):
    s.label, s.color = name, color
    return s


def cyl(r, a, end, x=0, y=0):
    return b.Solid.make_cylinder(r, end - a, b.Plane(origin=(x, y, a)))


def cone(r0, r1, a, end, x=0, y=0):
    return b.Solid.make_cone(r0, r1, end - a, b.Plane(origin=(x, y, a)))


def box(x0, x1, y0, y1, z0, z1):
    return b.Solid.make_box(x1 - x0, y1 - y0, z1 - z0, b.Plane(origin=(x0, y0, z0)))


def roundface(x0, x1, y0, y1, z, r):
    return (b.Pos((x0 + x1) / 2, (y0 + y1) / 2, z) * b.RectangleRounded(x1 - x0, y1 - y0, r)).face()


def rounded(x0, x1, y0, y1, z0, z1, r):
    return b.Solid.extrude(roundface(x0, x1, y0, y1, z0, r), (0, 0, z1 - z0))


def section(z, inset=0):
    xmin, xmax = -20 + inset, 10.85 - inset
    y = 10.4 - inset
    face = b.Face(
        b.Wire.make_polygon([(xmin, -y, z), (xmax, -y, z), (xmax, y, z), (xmin, y, z)], close=True)
    )
    face = face.fillet_2d(
        5.8 - inset * 0.35, [v for v in face.vertices() if abs(v.X - xmin) < 0.001]
    )
    return face.fillet_2d(
        3.35 - inset * 0.35, [v for v in face.vertices() if abs(v.X - xmax) < 0.001]
    ).outer_wire()


def skin(stations):
    return b.Solid.make_loft([section(z, i) for z, i in stations], ruled=True)


def bore_y(r, y0, y1, x, z):
    return b.Solid.make_cylinder(r, y1 - y0, b.Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def ring(ro, ri, z0, z1):
    return cyl(ro, z0, z1).cut(cyl(ri, z0 - 0.1, z1 + 0.1))


def screw(x, y, top, depth, head=1.68, shank=0.88):
    # Flush countersunk screw, with a real internal hex recess.
    s = cyl(shank, top - depth, top - 0.6, x, y).fuse(
        cone(shank, head, top - 0.83, top - 0.04, x, y)
    )
    hexagon = b.Pos(x, y, top - 0.48) * b.RegularPolygon(head * 0.46, 6)
    return s.cut(b.Solid.extrude(hexagon.face(), (0, 0, 1)))


def dshaft(r, flat, z0, z1):
    return cyl(r, z0, z1).cut(box(-r - 0.5, flat, -r - 1, r + 1, z0 - 0.1, z1 + 0.1))


GEAR_Z = 4.84
FACE_WIDTH = 3.26
HELIX = radians(24)
PA = radians(20)


def tooth_system(n):
    lift = n in (6, 18)
    pinion = n in (6, 8)
    add_pin, add_wheel, shift = (0.65, 0.375, 0.175) if lift else (0.475, 0.475, 0.0)
    return (add_pin, add_wheel + 0.18, shift) if pinion else (add_wheel, add_pin + 0.18, -shift)


def gear(n, phase, mod):
    rp = mod * n / 2
    pa = PA
    rb = rp * cos(pa)
    pinion = n in (6, 8)
    add, ded, shift = tooth_system(n)
    rt = rp + mod * add
    rr = rp - mod * ded
    inv = lambda a: tan(a) - a

    def half(r):
        return (pi / 2 + 2 * shift * tan(pa)) / n - 0.030 / rp + inv(pa) - inv(acos(min(1, rb / r)))

    def pt(r, a):
        return (r * cos(a), r * sin(a), GEAR_Z)

    edges = []
    for k in range(n):
        a = phase + 2 * pi * k / n
        radii = [max(rr, rb) + (rt - max(rr, rb)) * j / 5 for j in range(6)]
        for side in (-1, 1):
            pts = [pt(r, a + side * half(r)) for r in radii]
            if side == -1:
                if rr < rb:
                    edges.append(b.Edge.make_line(pt(rr, a - half(rr)), pts[0]))
                edges.append(b.Edge.make_spline(pts))
                edges.append(b.Edge.make_three_point_arc(pts[-1], pt(rt, a), pt(rt, a + half(rt))))
            else:
                edges.append(b.Edge.make_spline(list(reversed(pts))))
                if rr < rb:
                    edges.append(b.Edge.make_line(pts[0], pt(rr, a + half(rr))))
        hi = a + 2 * pi / n - half(rr)
        edges.append(
            b.Edge.make_three_point_arc(
                pt(rr, a + half(rr)), pt(rr, (a + half(rr) + hi) / 2), pt(rr, hi)
            )
        )
    face = b.Face(b.Wire(edges))
    twist = degrees(FACE_WIDTH * tan(HELIX) / rp) * (1 if pinion else -1)
    return b.Solid.extrude_linear_with_rotation(face, (0, 0, GEAR_Z), (0, 0, FACE_WIDTH), twist)


def bearing(a):
    # MR84ZZ, 4 x 8 x 3. Separate boundary between the two races.
    return b.Compound(
        children=[
            mark(ring(2.76, 2, a, a + 3), "Inner_race", METAL),
            mark(ring(4, 3.28, a, a + 3), "Outer_race", METAL),
            mark(ring(3.28, 2.79, a + 0.10, a + 0.26), "Rear_shield", GRAPH),
            mark(ring(3.28, 2.79, a + 2.74, a + 2.90), "Front_shield", GRAPH),
        ]
    )


def front_bearing():
    a = 8.40
    return b.Compound(
        children=[
            mark(ring(3.78, 3, a, a + 3), "Inner_race", METAL),
            mark(ring(5, 4.38, a, a + 3), "Outer_race", METAL),
            mark(ring(4.38, 3.83, a + 0.12, a + 0.26), "Rear_shield", GRAPH),
            mark(ring(4.38, 3.83, a + 2.74, a + 2.88), "Front_shield", GRAPH),
        ]
    )


def joint_parts(lift=False):
    from print_fits import BEARING_D

    mod, nt, npin = (1.0, 18, 6) if lift else (1.0, 16, 8)
    wheel_radius = mod * (nt / 2 + tooth_system(nt)[0])
    inputs = Path(__file__).resolve().parents[1] / "inputs"
    motor = b.import_step(inputs / "zga12_n10_10d.step")
    pot = b.import_step(inputs / "topvr_hollow_potentiometer.step")
    # Motor retains reference exterior and gearbox frame; internal reduction is a purchased unit.
    motor_parts = [g for g in motor.children if g.label in ("motor_body", "open_gearbox_frame")]
    shaft_group = next(g for g in motor.children if g.label == "output_shaft_and_bushing")
    motor_shaft = next(p for p in shaft_group.children if p.label == "output_d_shaft")
    motor_parts.extend(p for p in shaft_group.children if p.label != "output_d_shaft")
    motor = b.Pos(-CENTER, 0, 0) * b.Compound(children=motor_parts)
    motor.label = "N10_12V_mechanical_reference"
    wiper = b.Pos(0, 0, -5.10) * next(p for p in pot.children if p.label == "d_bore_rotor")
    pot = b.Pos(0, 0, -5.10) * b.Compound(
        children=[p for p in pot.children if p.label != "d_bore_rotor"]
    )
    pot.label = "TOPVR_absolute_sensor"
    core = skin([(-24.2, 0), (4.6, 0), (8.55, 0)])
    if lift:
        core = core.fuse(cyl(11.10, 3.20, 8.55))
    rear_pocket = rounded(-18.65, 9.55, -8.95, 8.95, -24.3, 0, 5.0)
    core = core.cut(rear_pocket)
    # Rear collar and motor sleeve are a single print. Keep the motor insertion path open.
    # With the carrier fastened, the fixed sensor cover is captured between its feet and these stops.
    for x, y in ((-3.9, 3.25), (3.60, -3.65)):
        core = core.fuse(cyl(1.12, -2.78, 0.04, x, y))
    pcb_mount = [(3.46, -7.05), (3.46, 7.05)]
    for x, y in pcb_mount:
        core = core.fuse(cyl(1.55, -5.10, 0.03, x, y))
        core = core.cut(cyl(0.63, -5.15, -2.1, x, y))
    core = core.cut(
        cyl(2.27, -0.1, 4.65, -CENTER),
        cyl(BEARING_D / 2, 1.30, 5.3),
        cyl(3.52, -0.01, 1.31),
        cyl(max(wheel_radius + 0.40, 10.04 if lift else 8.69), 4.62, 8.7),
        cyl(mod * (npin / 2 + tooth_system(npin)[0]) + 0.40, 4.62, 8.7, -CENTER),
        cyl(2.64, 2.18, 4.7, -CENTER),
    )
    for y in [-4.5, 4.5]:
        core = core.cut(cyl(0.89, -0.1, 2.30, -CENTER, y), cyl(1.48, 1.68, 4.80, -CENTER, y))
    core = core.cut(rounded(-13.54, -10.54, -5.99, 5.99, 1.68, 4.70, 1.49))
    # Open the two motor screw heads to a driver through the front of the gear chamber.
    core = core.cut(rounded(-13.82, -2.50, -6.08, 6.08, 4.60, 8.72, 1.58))
    # Side datum for a perpendicular joint and its four M2 pilot holes.
    pad = rounded(-11.05, 2.0, -11.20, -9.80, -21.5, 6.2, 0.45)
    core = core.fuse(pad)
    # The tapped material is carried by two rails inside the body.
    core = core.fuse(box(-10.2, 1.25, -9.0, -7.22, -20.8, 4.65))
    for x in (-7.50, -1.65):
        for z in (-18.4, 1.0):
            core = core.cut(bore_y(0.82, -11.3, -7.18, x, z))
    for x, y in COVER:
        core = core.cut(cyl(0.66, 4.9, 8.61, x, y), cyl(0.66, -24.3, -20.6, x, y))
    core = core.cut(bore_y(1.7, 7.8, 11.2, 1.0, -17.0))
    # A larger front journal carries the printable double-D hub, with an axial stop for the pinion.
    front_seat = 5.05
    lid = skin([(8.55, 0.34), (10.40, 0.52), (11.80, 1.02)]).fuse(
        cyl(4.88, 11.59, 12.32), cyl(2.95, 8.34, 8.58, -CENTER)
    )
    lid = lid.cut(
        cyl(front_seat, 8.32, 11.40), cyl(3.91, 11.39, 12.48), cyl(1.90, 8.30, 10.40, -CENTER)
    )
    lid = lid.cut(cone(5.23, front_seat, 8.55, 8.78))
    core = core.cut(cone(BEARING_D / 2, 4.27, 4.39, 4.64))
    cap = skin([(REAR, 0.82), (-25.25, 0.77), (-24.20, 0.75)])
    for x, y in BOLTS:
        cap = cap.fuse(cyl(1.82, -24.21, -20.75, x, y)).cut(cyl(0.82, REAR - 0.05, -20.7, x, y))
    for x, y in COVER:
        lid = lid.cut(cyl(0.86, 8.5, 11.9, x, y), cone(0.86, 1.5, 11.15, 11.81, x, y))
        cap = cap.cut(
            cyl(0.86, REAR - 0.1, -24.1, x, y),
            b.Pos(x, y, REAR) * b.Solid.make_cone(1.51, 0.85, 0.66),
        )
    # Solder the sensor leads before seating it. The three open windows admit the insulated tails.
    pcb = rounded(-6.77, 8.90, -8.69, 8.69, -6.38, -5.10, 0.88)
    pcb = pcb.cut(
        cyl(2.76, -6.48, -5),
        *(cyl(0.62, -6.48, -5, 5.5, y) for y in (-4.25, 4.25)),
        *(cyl(0.80, -6.48, -5, x, y) for x, y in pcb_mount),
    )
    pcb = pcb.intersect(rounded(-18.42, 9.30, -8.70, 8.70, -6.47, -5.0, 4.90))[0]
    pcb = pcb.cut(cyl(2.45, -6.5, -5.0, 8.65, 9.20), box(-8, 1.48, -9, -6.96, -6.48, -5.0))
    for py in (-2.50, 0, 2.50):
        pcb = pcb.cut(box(6.87, 9.1, py - 0.70, py + 0.70, -6.51, -5.0))
    pin = gear(npin, 0, mod).fuse(cyl(2.48, 2.36, GEAR_Z + 0.015))
    hole = cyl(1.56, 2.2, 8.3).cut(box(1.01, 2.0, -2, 2, 2.15, 8.35))
    pin = b.Pos(-CENTER, 0, 0) * pin.cut(hole)

    def double_d(rad, half_flat, start, end):
        return cyl(rad, start, end).intersect(
            box(-half_flat, half_flat, -rad - 0.1, rad + 0.1, start - 0.05, end + 0.05)
        )[0]

    # Print the gear face on the bed with its rear journal pointing up.
    driven = gear(nt, pi / nt, mod).fuse(
        cyl(1.97, -2.0, 5.17), dshaft(1.94, -0.98, -6.33, -1.98), cyl(2.68, 4.30, 5.17)
    )
    driven = driven.cut(
        double_d(2.92, 2.30, 6.12, 8.22), cyl(0.82, 0.75, 6.22), ring(5.36, 3.74, 7.76, 8.17)
    )
    # The hub enters from the front through a 6 mm bearing. Its flats carry torque.
    flange = cyl(9.25, 12.54, 14.75).fuse(
        cone(9.25, 8.92, 14.75, FACE),
        cyl(3.66, 11.40, 12.56),
        cyl(2.967, 8.20, 11.42),
        double_d(2.77, 2.15, 6.28, 8.23),
    )
    flange = flange.cut(cyl(1.07, 6.2, FACE + 0.1), cone(1.07, 1.96, 14.18, 15.18))
    from print_fits import hex_prism

    for x, y in BOLTS:
        flange = flange.cut(cyl(1.11, 12.50, 15.25, x, y), hex_prism(4.22, 12.50, 14.20, x, y))
    fix = []
    for x, y in COVER:
        fix.append(screw(x, y, 11.78, 4.0, 1.42, 0.65))
    for x, y in pcb_mount:
        fix.append(cyl(0.59, -6.39, -2.38, x, y).fuse(cyl(1.04, -6.86, -6.38, x, y)))
    for y in [-4.5, 4.5]:
        fix.append(cyl(1.33, 1.68, 2.27, -CENTER, y).fuse(cyl(0.73, -1.32, 1.7, -CENTER, y)))
    for x, y in [(-9.8, 7.94), (-12.15, -7.94)]:
        core = core.cut(cyl(0.775, 6.18, 8.56, x, y))
        lid = lid.cut(cyl(0.80, 8.53, 10.46, x, y))
        fix.append(cyl(0.75, 6.25, 10.25, x, y))
    stat = [
        mark(core, "Structural_housing", PEARL),
        mark(lid, "Gear_cover", GRAPH),
        mark(cap, "Rear_service_plate", GRAPH),
        motor,
        pot,
        mark(pcb, "Printed_sensor_cradle", GRAPH),
        mark(bearing(1.30), "Rear_MR84ZZ", METAL),
        mark(front_bearing(), "Front_MR106ZZ", METAL),
        mark(b.Compound(fix), "Case_and_board_fasteners", METAL),
    ]
    rotor = [
        mark(driven, f"Printed_{nt}T_spindle", GRAPH),
        mark(flange, "Printed_output_hub", GRAPH),
        mark(screw(0, 0, FACE - 0.035, 14, 1.85, 0.78), "Spindle_retainer", METAL),
    ]
    from print_fits import nut_at

    return (
        stat,
        rotor + [wiper] + [nut_at(x, y, 12.60) for x, y in BOLTS],
        [mark(pin, f"Printed_{npin}T_pinion", PEARL), b.Pos(-CENTER, 0, 0) * motor_shaft],
    )
