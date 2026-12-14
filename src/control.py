"""Joint wiring and mounting footprint for an externally sourced controller."""

import build123d as b
from drive import (
    GRAPH,
    PEARL,
    DARK,
    METAL,
    AMBER,
    COVER,
    BOLTS,
    box,
    cyl,
    cone,
    rounded,
    roundface,
    mark,
    ring,
    screw,
)
from links import loc

BACK = -40.0
MOUNT_Z = -32.25
PORT_X = -21.40
PORT_Z = -34.45
PORT_Y = 5.6
BUS = [
    ("VIN", "#CA583D", 0.49),
    ("GND", "#323941", 0.49),
    ("CANL", "#467CAD", 0.35),
    ("CANH", "#61B293", 0.35),
]
LOCAL = [
    ("MOTOR_B", "#B27B40", 0.35),
    ("MOTOR_A", "#777D9D", 0.35),
    ("3V3", "#D68948", 0.28),
    ("FB", "#E2B84D", 0.28),
    ("AGND", "#6F7979", 0.28),
]
MOUNT = [(-12.8, 7.8), (2.8, 7.8), (-12.8, -7.8), (2.8, -7.8)]
LID = [(-16.72, 10.06), (8.65, 9.2), (-17.25, -10.6), (9.1, -11.18)]


def ax_cyl(r, x0, x1, y, z):
    return b.Solid.make_cylinder(r, x1 - x0, b.Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))


def lead(pts, r):
    pts = [b.Vector(*p) for p in pts]
    edges = []
    start = pts[0]
    for i in range(1, len(pts) - 1):
        prev, here, nxt = pts[i - 1 : i + 2]
        a, bv = prev - here, nxt - here
        if a.cross(bv).length < 1.0e-6:
            continue
        d = min(a.length * 0.33, bv.length * 0.33, 1.65)
        x, y = here + a.normalized() * d, here + bv.normalized() * d
        # Quadratic tangent transitions keep the leads off sharp routing corners.
        edges.append(b.Edge.make_line(start, x))
        edges.append(b.Edge.make_bezier(x, here, y))
        start = y
    edges.append(b.Edge.make_line(start, pts[-1]))
    path = b.Wire(edges)
    section = b.Face(b.Wire.make_circle(r, b.Plane(origin=pts[0], z_dir=edges[0].tangent_at(0))))
    return b.Solid.sweep(section, path)


def controller_proxy():
    """One blank mounting plate. No tracks, components or electronics geometry."""
    z = MOUNT_Z
    plate = rounded(-14.5, 4.5, -9.5, 9.5, z, z + 1.10, 1.15)
    for x, y in MOUNT:
        plate = plate.cut(cyl(0.85, z - 0.1, z + 1.2, x, y))
    return mark(plate, "Controller_placeholder", "#476963")


def conical_head(x, y, z, shank, head, depth):
    body = cyl(shank, z - depth, z - 0.48, x, y).fuse(cone(shank, head, z - 0.55, z, x, y))
    return body.cut(b.Pos(x, y, z - 0.25) * b.extrude(b.RegularPolygon(head * 0.46, 6), amount=0.4))


def service_bay(is_last=False, load_nuts=False):
    from print_fits import hex_prism, POCKET_AF, nut_at

    def bay_skin(stations):
        wires = [
            roundface(-20.35 + i, 11.65 - i, -14.5 + i, 12.42 - i, z, r).outer_wire()
            for z, i, r in stations
        ]
        return b.Solid.make_loft(wires, ruled=True)

    outer = bay_skin([(-38.60, 0.14, 3.7), (-38.10, 0, 3.9), (-27.05, 0, 3.9), (-25.67, 0.22, 3.7)])
    inside = rounded(-18.82, 10.05, -12.90, 10.82, -38.65, -25.63, 2.35)
    wall = outer.cut(inside)
    rim = bay_skin([(-25.7, 0.22, 3.7), (-25.34, 0.25, 3.64), (-24.2, 0.30, 3.52)])
    rim = rim.cut(rounded(-18.86, 9.67, -9.24, 9.24, -25.73, -24.15, 3.1))
    wall = wall.fuse(rim)
    cap = bay_skin([(BACK, 0.5, 3.57), (-39.56, 0.14, 3.7), (-38.60, 0.14, 3.7)])
    nuts = []
    for x, y in BOLTS:
        cap = cap.fuse(cyl(3.47, -38.70, -36.74, x, y)).cut(
            cyl(1.12, BACK - 0.05, -36.65, x, y), hex_prism(POCKET_AF, -38.75, -36.65, x, y)
        )
        if load_nuts:
            nuts.append(nut_at(x, y, -38.75))
    fast = []
    for x, y in LID:
        wall = wall.fuse(cyl(2.12, -38.60, -25.66, x, y))
        wall = wall.cut(cyl(0.80, -38.65, -33.65, x, y))
        cap = cap.fuse(cyl(2.89, BACK, -38.60, x, y)) if (x, y) == LID[0] else cap
        cap = cap.cut(
            cyl(1.13, BACK - 0.1, -38.55, x, y), cone(2.05, 1.13, BACK, BACK + 0.92, x, y)
        )
        fast.append(b.Pos(x, y, BACK) * b.Rot(X=180) * screw(0, 0, 0, 6, 1.90, 0.79))
    for x, y in MOUNT:
        z = MOUNT_Z
        cap = cap.fuse(cyl(1.43, -38.62, z - 0.05, x, y)).cut(cyl(0.56, z - 3.3, z, x, y))
        # Pan-head screws sit above the generic mounting plate.
        fast.append(cyl(0.52, z - 2.35, z + 1.12, x, y).fuse(cyl(1.02, z + 1.115, z + 1.56, x, y)))
    ports = [PORT_Y] if is_last else [PORT_Y, -PORT_Y]
    fittings = []
    for y in ports:
        wall = wall.cut(ax_cyl(2.55, -20.58, -18.65, y, PORT_Z))
        body = ax_cyl(2.49, -20.42, -18.71, y, PORT_Z).fuse(
            ax_cyl(3.10, PORT_X, -20.35, y, PORT_Z), ax_cyl(2.95, -18.74, -18.03, y, PORT_Z)
        )
        body = body.cut(box(-18.75, -17.95, y + 2.45, y + 3.2, PORT_Z - 3.25, PORT_Z + 3.25))
        fittings.append(
            mark(body.cut(ax_cyl(1.51, PORT_X - 0.05, -17.98, y, PORT_Z)), "TPU_bus_eyelet", DARK)
        )
        collar = ax_cyl(1.495, PORT_X, -19.55, y, PORT_Z).cut(
            ax_cyl(1.30, PORT_X - 0.05, -18.60, y, PORT_Z)
        )
        fittings.append(mark(collar, "Jacket_inside_gland", GRAPH))
    return [
        mark(wall, "Controller_bay", PEARL),
        mark(cap, "Load_bearing_service_lid", "#929998"),
        mark(b.Compound(fast), "Controller_mount_screws", METAL),
        *nuts,
        *fittings,
    ]


def local_leads():
    result = []
    board_z = MOUNT_Z
    for i, (name, color, r) in enumerate(LOCAL):
        x = -1.3 - 1.9 * i
        lane = -10.25 if i < 2 else -10.95 - 0.80 * (i - 2)
        level = (-27.5, -28.6, -31.0, -29.2, -27.4)[i]
        pts = [
            (x, -8.30, board_z - 0.04),
            (x, -8.30, board_z - 0.95),
            (x, lane, -33.45),
            (x, lane, level),
        ]
        if i <= 1:
            sign = -1 if i == 0 else 1
            mx = -12.04 + sign * 1.05
            pts += [
                (x, -6.4 + 1.4 * i, level),
                (mx, -6.4 + 1.4 * i, level),
                (mx, sign * 3.48, -24.0),
                (-12.04, sign * 3.48, -22.43),
            ]
        else:
            sy = (i - 3) * 2.5
            rail = 5.15 + 0.72 * (i - 2)
            pts += [
                (rail, lane, level),
                (rail, sy, level),
                (rail, sy, -23.5),
                (7.63, sy, -21.0),
                (7.63, sy, -5.10),
            ]
        result.append(mark(lead(pts, r), "J7_" + str(i + 1) + "_" + name, color))
    return result


def bus_taps(is_last=False):
    result = []
    # The four cores lie in a 2-by-2 array inside the jacket. Copper joints are staggered.
    for i, (name, color, r) in enumerate(BUS):
        dy, dz = core_offset(i)
        bx = -15.4
        py = 2.30 - 2 * i
        pz = PORT_Z + dz
        layer = -37.3 + 1.12 * i
        station = (bx, py, layer)
        start = (PORT_X, PORT_Y + dy, pz)
        stop = (PORT_X, -PORT_Y + dy, pz)
        pad = (-12.25, py, MOUNT_Z - 0.04)
        incoming = [
            start,
            (-17.75, PORT_Y + dy, pz),
            (-16.52, PORT_Y + dy, layer),
            (bx, PORT_Y + dy, layer),
            station,
        ]
        branch = [station, (pad[0] - 0.55, py, layer), (pad[0], py, MOUNT_Z - 0.94), pad]
        if is_last:
            result.append(
                mark(lead(incoming + branch[1:], r), "J6_" + str(i + 1) + "_" + name, color)
            )
        else:
            pts = incoming + [
                (bx, -PORT_Y + dy, layer),
                (-16.52, -PORT_Y + dy, layer),
                (-17.75, -PORT_Y + dy, pz),
                stop,
            ]
            through = lead(pts, r)
            tap = lead(branch, min(r, 0.34))
            result.append(mark(through.fuse(tap), "Trunk_tap_J6_" + str(i + 1) + "_" + name, color))
    return result


def core_offset(i):
    # Differential pair adjacent. Geometry represents its reserved envelope in the bending zone.
    return [(-0.52, -0.54), (0.52, -0.54), (-0.42, 0.51), (0.42, 0.51)][i]
