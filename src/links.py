"""Load-bearing links, service details and pedestal. All screw locations follow their mates."""

from math import atan2, cos, pi, sin, sqrt
import build123d as b
from drive import (
    BOLTS,
    DARK,
    FACE,
    GRAPH,
    METAL,
    PEARL,
    REAR,
    AMBER,
    box,
    cone,
    cyl,
    mark,
    ring,
    rounded,
    screw,
)


def loc(origin, xd, zd):
    return b.Plane(origin=origin, x_dir=xd, z_dir=zd).location


def capsule(length, r0, r1, z, shift=0):
    # Convex outline tangent to two unequal circles.
    u = (r0 - r1) / length
    v = sqrt(1 - u * u)
    a = (shift + r0 * u, r0 * v, z)
    c = (shift + length + r1 * u, r1 * v, z)
    d = (c[0], -c[1], z)
    f = (a[0], -a[1], z)
    return b.Wire(
        [
            b.Edge.make_line(a, c),
            b.Edge.make_three_point_arc(c, (shift + length + r1, 0, z), d),
            b.Edge.make_line(d, f),
            b.Edge.make_three_point_arc(f, (shift - r0, 0, z), a),
        ]
    )


def sculpt_link(L, r0, r1, h):
    return b.Solid.make_loft(
        [
            capsule(L, r0 - 0.70, r1 - 0.70, 0),
            capsule(L, r0, r1, 0.65),
            capsule(L, r0, r1, h - 1.18),
            capsule(L, r0 - 1.15, r1 - 1.15, h),
        ],
        ruled=True,
    )


def drill_face(part, where, depth, with_head=True):
    for x, y in BOLTS:
        part = part.cut(where * cyl(1.15, -0.04, depth + 0.06, x, y))
        if with_head:
            part = part.cut(where * cone(1.15, 2.10, depth - 0.94, depth + 0.02, x, y))
    return part


def face_screws(where, thick):
    return [where * screw(x, y, thick - 0.015, 6 if thick < 4 else 8, 1.92, 0.80) for x, y in BOLTS]


def upper_link(root, tip, d, length):
    # Both mating faces point towards the observer (-Y).
    face = loc(root.position, d, (0, -1, 0))
    h = 4.8

    def outline(z, inset):
        r0, r1 = 10.65 - inset, 9.9 - inset
        waist = 8.05 - inset

        def side(y):
            return [
                b.Edge.make_bezier(
                    (0, y * r0, z),
                    (length * 0.16, y * r0, z),
                    (length * 0.28, y * waist, z),
                    (length * 0.53, y * waist, z),
                ),
                b.Edge.make_bezier(
                    (length * 0.53, y * waist, z),
                    (length * 0.75, y * waist, z),
                    (length * 0.88, y * r1, z),
                    (length, y * r1, z),
                ),
            ]

        upper = side(1)
        lower = side(-1)
        return b.Wire(
            [
                *upper,
                b.Edge.make_three_point_arc((length, r1, z), (length + r1, 0, z), (length, -r1, z)),
                *[edge.reversed() for edge in reversed(lower)],
                b.Edge.make_three_point_arc((0, -r0, z), (-r0, 0, z), (0, r0, z)),
            ]
        )

    plate = b.Solid.make_loft(
        [
            outline(0, 0.55),
            outline(0.50, 0),
            outline(2.70, 0),
            outline(3.62, 0.34),
            outline(h, 1.08),
        ],
        ruled=True,
    )
    # A blind relief leaves a continuous front and a full section around both sets of fasteners.
    relief = b.Solid.make_loft(
        [
            capsule(length - 32, 3.1, 2.6, -0.05, 16),
            capsule(length - 32, 2.6, 2.1, 0.55, 16),
            capsule(length - 32, 1.95, 1.60, 1.15, 16),
        ],
        ruled=True,
    )
    plate = face * plate.cut(relief)
    screws = []
    for joint in (root, tip):
        plate = drill_face(plate, joint, h)
        screws += (
            [joint * screw(x, y, h - 0.015, 7, 1.92, 0.80) for x, y in BOLTS]
            if joint == root
            else face_screws(joint, h)
        )
    return [
        mark(plate, "Upper_arm_milled_web", PEARL),
        mark(b.Compound(screws), "Upper_arm_screws", GRAPH),
    ]


def wrist_gusset(span):
    """Full-width gusset, tangent to both inside faces of the L bracket (mm)."""
    width, radius, overlap = 7.70, 1.20, 0.40
    wall = span - 4.60
    toe = wall - 6.50
    tangent = radius * (sqrt(2) - 1)
    top_center = (toe - tangent, -radius)
    foot_center = (wall - radius, toe - wall - tangent)

    def point(x, z):
        return (x, -width / 2, z)

    def arc_point(center, angle):
        return point(center[0] + radius * cos(angle), center[1] + radius * sin(angle))

    top = [arc_point(top_center, a) for a in (pi / 2, 3 * pi / 8, pi / 4)]
    bottom = [arc_point(foot_center, a) for a in (pi / 4, pi / 8, 0)]
    back = [
        point(wall + overlap, foot_center[1]),
        point(wall + overlap, overlap),
        point(top_center[0], overlap),
        top[0],
    ]
    edges = [
        b.Edge.make_three_point_arc(*top),
        b.Edge.make_line(top[-1], bottom[0]),
        b.Edge.make_three_point_arc(*bottom),
    ]
    edges += [b.Edge.make_line(a, c) for a, c in zip([bottom[-1], *back[:-1]], back)]
    return b.Solid.extrude(b.Face(b.Wire(edges)), (0, width, 0))


def return_bracket(front, back, d, side, span, continuous_rib=False):
    # The cheek follows the joint output. Its inward return attaches to the back of the roll motor.
    v = b.Vector(*side)
    p = front.position
    side_plane = loc(p, d, side)
    h = 3.8
    cheek = side_plane * sculpt_link(span - 2.5, 9.1, 4.75, h)
    # Make the end plate in the roll motor's frame. The local y axis of this plane
    # points across the forearm in the direction of the pitch-joint flange.
    across = b.Vector(*d).cross(v)
    end_plane = loc(back.position, side, d)
    extent = (p - back.position).dot(v) + h
    foot = rounded(-8.45, extent, -8.5, 8.5, -4.6, 0, 3.8)
    # Only the upper rim is needed near the projecting cheek.
    foot = foot.cut(
        box(8.6, extent + 1, 5.15, 9, -4.7, 0.1), box(8.6, extent + 1, -9, -5.15, -4.7, 0.1)
    )
    if continuous_rib:
        ribs = [side_plane * wrist_gusset(span)]
    else:
        # Two 45 degree triangular ribs under the return, leaving the rear bolt pattern accessible.
        ribs = []
        for lateral in (-3.15, 3.15):
            pts = [
                (span - 4.58, lateral - 0.7, 0.05),
                (span - 11.15, lateral - 0.7, 0.05),
                (span - 4.58, lateral - 0.7, -6.52),
            ]
            rib = b.Solid.extrude(b.Face(b.Wire.make_polygon(pts, close=True)), (0, 1.40, 0))
            ribs.append(side_plane * rib)
    joined = cheek.fuse(end_plane * foot, *ribs)
    # Trim the end nose flush to the axial motor rear face.
    joined = joined.cut(end_plane * box(-45, 45, -32, 32, 0, 12))
    joined = drill_face(joined, front, h)
    screwset = face_screws(front, h)
    outward = back * b.Rot(X=180)
    joined = drill_face(joined, outward, 4.6)
    screwset += face_screws(outward, 4.6)
    return [
        mark(joined, "Swept_elbow_adapter", PEARL),
        mark(b.Compound(screwset), "Adapter_fasteners", GRAPH),
    ]


def saddle(previous, joint, base_turntable=False):
    # Cross-axis interface. The previous flange and the side datum of the next cartridge are parallel.
    # previous +Z points from flange to the underside of the next cartridge.
    thick = 8.4 if base_turntable else 3.2
    saddle = previous * cyl(9.25, 0, thick)
    pad = joint * rounded(-10.8, 1.8, -11.20 - thick, -11.20, -21.5, 6.2, 0.48)
    saddle = saddle.fuse(pad)
    screws = []
    # Side screws inserted from below; their heads are countersunk into the adapter.
    for x in (-7.50, -1.65):
        for z in (-18.4, 1.0):
            head = joint * loc((x, -11.20 - thick, z), (1, 0, 0), (0, -1, 0))
            saddle = saddle.cut(
                head * cyl(1.15, -thick - 0.05, 0.02), head * cone(1.15, 2.10, -0.94, 0.02)
            )
            screws.append(head * screw(0, 0, 0, 12 if base_turntable else 7, 1.90, 0.79))
    if base_turntable:
        # Secondary skirt is integral with the rotating saddle.
        disk = cyl(22.6, 0.02, 1.9).fuse(cone(22.6, 20.7, 1.9, 3.7))
        disk = disk.fuse(ring(22.6, 21.55, -2.72, 0.03))
        disk = previous * disk
        saddle = saddle.fuse(disk)
        for x in (-7.50, -1.65):
            for z in (-18.4, 1.0):
                head = joint * loc((x, -11.20 - thick, z), (1, 0, 0), (0, -1, 0))
                saddle = saddle.cut(
                    head * cyl(1.15, -thick - 0.05, 0.02), head * cone(1.15, 2.10, -0.94, 0.02)
                )
    # The saddle bolts to a printed double-D flange. Load the centre screw before installing
    # the pitch cartridge and tighten it through its opposite-side hex-key access.
    saddle = saddle.cut(previous * cyl(2.12, -0.10, thick + 0.10))
    return [
        mark(saddle, "Turntable" if base_turntable else "Wrist_cross_mount", GRAPH),
        mark(b.Compound(screws), "Cross_mount_fasteners", METAL),
    ]


def pedestal(o):
    # Structural floor attaches to the rear of J1.
    from control import BACK, PORT_Z

    top = 38.45 + (-25.7 - BACK)
    floor = cyl(33.75, 0.4, 2.0).fuse(cone(33.35, 33.75, 0, 0.4))
    for x, y in BOLTS:
        floor = floor.cut(
            cyl(1.14, -0.1, 2.1, x, y), b.Pos(x, y, 0) * b.Solid.make_cone(2.05, 1.14, 0.92)
        )
    mounts = [(29.25 * cos(a), 29.25 * sin(a)) for a in [pi / 6, 5 * pi / 6, 3 * pi / 2]]
    for x, y in mounts:
        floor = floor.cut(cyl(1.67, -0.05, 2.05, x, y))

    def xz(r, h):
        return (r, 0, h)

    def curve(*pts):
        return b.Edge.make_bezier(*[xz(*point) for point in pts])

    # Tangent changes at the low foot, long flank and neck form three turning-tool highlights.
    outline = [
        b.Edge.make_line(xz(0, 2), xz(33.55, 2)),
        curve((33.55, 2), (33.75, 2.0), (33.8, 2.45), (33.8, 2.72)),
        b.Edge.make_line(xz(33.8, 2.72), xz(33.8, 7.2)),
        curve((33.8, 7.2), (33.8, 10.65), (28.95, 11.5), (27.98, 15.8)),
        curve((27.98, 15.8), (26.75, 21.26), (24.89, 36.9), (23.90, 47.45)),
        curve((23.90, 47.45), (23.65, 50.1), (23.38, 51.63), (22.2, top)),
        b.Edge.make_line(xz(22.2, top), xz(0, top)),
        b.Edge.make_line(xz(0, top), xz(0, 2)),
    ]
    blank = b.Solid.revolve(b.Face(b.Wire(outline)), 360, b.Axis.Z)
    inside = [
        b.Edge.make_line(xz(0, 1.9), xz(32.05, 1.9)),
        b.Edge.make_line(xz(32.05, 1.9), xz(32.05, 7.1)),
        curve((32.05, 7.1), (32.04, 9.25), (27.49, 10.96), (26.42, 15.53)),
        curve((26.42, 15.53), (25.13, 21.04), (23.16, 39.08), (22.16, 47.45)),
        b.Edge.make_line(xz(22.16, 47.45), xz(20.95, top + 0.1)),
        b.Edge.make_line(xz(20.95, top + 0.1), xz(0, top + 0.1)),
        b.Edge.make_line(xz(0, top + 0.1), xz(0, 1.9)),
    ]
    cover = blank.cut(b.Solid.revolve(b.Face(b.Wire(inside)), 360, b.Axis.Z))
    plugs = []
    screws = []
    for x, y in mounts:
        boss = cyl(4.13, 2, 18, x, y).intersect(blank)[0]
        cover = cover.fuse(boss).cut(
            cyl(1.68, 1.9, 5.56, x, y), cyl(2.87, 5.55, 18.2, x, y), cyl(3.03, 8.08, 8.63, x, y)
        )
        # Removable elastomer cap over a 2 mm high M3 head. A compliant bead
        # engages the machined groove and the head has 0.30 mm top clearance.
        plug = cyl(2.81, 7.85, 9.05, x, y).fuse(
            cone(2.81, 2.98, 8.10, 8.31, x, y), cone(2.98, 2.81, 8.31, 8.60, x, y)
        )
        plugs.append(mark(plug, "Flush_foot_plug", PEARL))
    cable_z = 2 - BACK + PORT_Z
    # The flare follows the two exiting sleeves where the new curved foot is wider.
    openings = []
    for x, width, height, lift, radius in [
        (-36, 21.2, 8.3, 0.45, 2.2),
        (-30, 19.5, 7.15, 0.3, 2.0),
        (-21, 17.5, 5.5, 0, 1.6),
    ]:
        plane = loc((x, 0, cable_z + lift), (0, 1, 0), (1, 0, 0))
        openings.append(plane * b.RectangleRounded(width, height, radius).face().outer_wire())
    cover = cover.cut(b.Solid.make_loft(openings, ruled=True))
    cover = cover.fuse(ring(22.17, 20.94, top - 0.26, top + 0.6))
    for x, y in BOLTS:
        screws.append(b.Pos(x, y, 0) * b.Rot(X=180) * screw(0, 0, 0, 5, 1.90, 0.79))
    return [
        mark(floor, "Anchor_sole", GRAPH),
        mark(cover, "Pedestal_shroud", PEARL),
        mark(b.Compound(screws), "Base_fasteners", METAL),
        *plugs,
    ]


def hub_face(where, height):
    """Removable bonded medallion masks four service fasteners, with one angular index insert."""
    # An adhesive annulus contacts the link surface without filling the screw recesses.
    # A single marked face replaces the metal rim, loose dial and micro-inlay.
    # Removable 0.10 mm double-sided film leaves all four screw heads accessible.
    film = where * b.Compound(
        [
            cyl(1.0, height, height + 0.10, 6.9 * cos(a * pi / 2), 6.9 * sin(a * pi / 2))
            for a in range(4)
        ]
    )
    z = height + 0.10
    cap = cyl(8.32, z, z + 0.72).fuse(cone(8.32, 7.72, z + 0.72, z + 1.32))
    groove = rounded(-0.5, 0.5, 3.65, 6.10, z + 0.92, z + 1.4, 0.45)
    return [
        mark(film, "Stock_adhesive_dots", DARK),
        mark(where * cap.cut(groove), "FDM_hub_cap", GRAPH),
    ]


def axial_details(fixed, axis):
    # Both axial shells use the same unbroken wall. The stripe is a masked paint mark.
    return list(fixed)


def tool_nose():
    """Tool side of the removable output flange, with a recessed pilot and four clearance holes."""
    nose = cone(9.8, 8.6, FACE, FACE + 2.50).fuse(
        cyl(8.6, FACE + 2.50, FACE + 3.0), cyl(8.6, FACE + 2.99, FACE + 3.8)
    )
    nose = nose.cut(
        cyl(3.12, FACE + 2.98, FACE + 3.9),
        cyl(2.08, FACE - 0.03, FACE + 3.9),
        *(cyl(1.05, FACE - 0.01, FACE + 3.95, x, y) for x, y in BOLTS),
    )
    # Printed continuously with the journal and nut pockets in arm.py.
    return nose
