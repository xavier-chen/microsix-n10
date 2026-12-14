"""FDM fits, nominal dimensions in mm. The nut bore is a smooth thread envelope."""

from math import sqrt
import build123d as b
from drive import cyl, box, mark, METAL, bore_y

BEARING_D = 8.10
NUT_AF = 4.0
POCKET_AF = 4.24


def hex_prism(af, z0, z1, x=0, y=0):
    profile = b.Pos(x, y, z0) * b.RegularPolygon(af / sqrt(3), 6)
    return b.Solid.extrude(profile.face(), (0, 0, z1 - z0))


def nut_at(x, y, z):
    return mark(
        hex_prism(NUT_AF, z, z + 1.6, x, y).cut(cyl(1.01, z - 0.1, z + 1.7, x, y)),
        "M2_captive_nut",
        METAL,
    )


def side_capture(core):
    inserts = []
    for x in (-7.50, -1.65):
        for z in (-18.4, 1.0):
            # Open through to the inner side after the minimum 4 mm melt-relief depth.
            core = core.cut(bore_y(1.60, -11.25, -7.05, x, z))
            # Installed nominal envelope excludes knurls displaced into the polymer.
            shank = bore_y(1.595, -11.18, -8.18, x, z).cut(bore_y(1.02, -11.20, -8.15, x, z))
            inserts.append(mark(shank, "M2x3_side_heat_insert", "#BF9552"))
    return core, inserts
