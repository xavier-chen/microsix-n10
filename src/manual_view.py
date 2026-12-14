"""Service illustration, one transverse stage, with its real parts exploded along the output axis."""

import build123d as b
from cad import model
from arm import bodies


@model
def cartridge_service():
    g, ps, fs = bodies()
    j = 1
    f = fs[j]
    out = []

    def add(group, names, travel):
        for shape in group.children:
            if shape.label in names:
                item = b.Rot(Y=90) * b.Pos(Z=travel) * f.inverse() * shape
                out.append(item)

    add(g[j], ["Load_bearing_service_lid"], -65)
    add(g[j], ["D2_Controller_placeholder"], -48)
    add(g[j], ["N10_12V_mechanical_reference"], -38)
    add(ps[j], ["output_d_shaft"], -38)
    add(g[j], ["Printed_sensor_cradle", "TOPVR_absolute_sensor", "Feedback_plated_lands"], -40)
    add(g[j + 1], ["d_bore_rotor"], -40)
    add(g[j], ["Structural_housing"], 0)
    add(g[j], ["Rear_MR84ZZ"], 13)
    add(g[j + 1], ["Printed_18T_spindle"], 24)
    add(ps[j], ["Printed_6T_pinion"], 24)
    add(g[j], ["Front_MR106ZZ"], 33)
    add(g[j], ["Gear_cover"], 46)
    add(g[j + 1], ["Printed_output_hub", "Spindle_retainer"], 59)
    return b.Compound(children=out, label="Cartridge_service")


if __name__ == "__main__":
    cartridge_service()
