"""Export each assembled component in its documented bed orientation. Length unit mm."""

import csv, json, math, sys, tempfile, shutil
from pathlib import Path
import build123d as b
from arm import bodies, frames, FACE, BACK
from links import loc
from drive import cyl, box, rounded
from print_fits import hex_prism, POCKET_AF

ROOT = Path(__file__).resolve().parents[1]


def coupon():
    body = rounded(0, 55, 0, 28, 0, 4.35, 1.4)
    # Chamfered corner identifies the first hole, with 7.90 mm marked by the single dot.
    for i, d in enumerate([7.90, 8.0, 8.10, 8.20]):
        x = 7 + 11 * i
        body = body.cut(cyl(d / 2, 1.35, 4.5, x, 7), cyl(3.46, -0.1, 1.40, x, 7))
    for i, d in enumerate([9.90, 10.0, 10.10, 10.20]):
        x = 7 + 11 * i
        body = body.cut(cyl(d / 2, 1.35, 4.5, x, 21), cyl(4.0, -0.1, 1.40, x, 21))
    corner = b.Face(
        b.Wire.make_polygon([(-1, -1, -0.1), (4.4, -1, -0.1), (-1, 4.4, -0.1)], close=True)
    )
    body = body.cut(b.Solid.extrude(corner, (0, 0, 4.6)))
    return body.cut(hex_prism(POCKET_AF, 1.25, 4.5, 49.2, 7), cyl(1.13, -0.1, 1.3, 49.2, 7))


def write_step(shape, dest):
    from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
    from OCP.IFSelect import IFSelect_RetDone

    with tempfile.TemporaryDirectory(prefix="micro6_part_") as tmp:
        file = Path(tmp) / dest.name
        writer = STEPControl_Writer()
        assert writer.Transfer(shape.solids()[0].wrapped, STEPControl_AsIs) == IFSelect_RetDone
        assert writer.Write(str(file)) == IFSelect_RetDone
        shutil.copy2(file, dest)


def save():
    groups, pins, fs = bodies()
    _, up, fore, tool = frames()
    get = lambda group, label: next(x for x in group.children if x.label == label)
    tray = []

    def add(code, title, axes, qty, shape, material, support, note):
        solids = shape.solids()
        assert len(solids) == 1 and solids[0].is_valid, (code, len(solids))
        bb = shape.bounding_box()
        shape = b.Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * shape
        dest = ROOT / "hardware" / "打印件_STEP" / f"{code}.step"
        write_step(shape, dest)
        tray.append(
            dict(
                code=code,
                title=title,
                axes=axes,
                qty=qty,
                material=material,
                file=dest.name,
                support=support,
                note=note,
                size=[round(x, 2) for x in bb.size],
            )
        )

    add(
        "T00",
        "轴承与螺母试配片",
        "校准",
        1,
        coupon(),
        "PETG",
        "无",
        "从切角端数，近排7.90/8.00/8.10/8.20；远排9.90/10.00/10.10/10.20 mm",
    )
    for code, title, axes, qty, i in [
        ("P01", "双口通用壳", "J1/J4", 2, 0),
        ("P02", "肩壳", "J2", 1, 1),
        ("P03", "肘壳", "J3", 1, 2),
        ("P04", "腕俯仰壳", "J5", 1, 4),
        ("P05", "单口末端壳", "J6", 1, 5),
    ]:
        add(
            code,
            title,
            axes,
            qty,
            b.Rot(X=180) * fs[i].inverse() * get(groups[i], "Structural_housing"),
            "PETG",
            "齿轮开口内及悬空孔顶，打印后从两端清理",
            "齿轮开口朝床；后侧板仓朝上",
        )
    add(
        "P06",
        "前轴承盖",
        "J1–J6",
        6,
        fs[0].inverse() * get(groups[0], "Gear_cover"),
        "PETG",
        "按预览局部",
        "齿轮侧大平面朝床",
    )
    add(
        "P07",
        "控制板承力后盖",
        "J1–J6",
        6,
        fs[0].inverse() * get(groups[0], "Load_bearing_service_lid"),
        "PETG",
        "无",
        "外侧大面朝床，板柱朝上",
    )
    add("P08", "底盘", "底座", 1, get(groups[0], "Anchor_sole"), "PETG", "无", "安装底面朝床")
    add(
        "P09",
        "底座罩",
        "底座",
        1,
        get(groups[0], "Pedestal_shroud"),
        "PETG",
        "后出线口顶部，清理后穿线",
        "大端朝床",
    )
    for code, title, group, idx, qty in [
        ("P10", "底座转台", 1, 0, 1),
        ("P11", "腕部十字座", 4, 3, 1),
    ]:
        item = get(groups[group], "Turntable" if group == 1 else "Wrist_cross_mount")
        # Place the flat transverse-cartridge mounting surface down, output hub facing upwards.
        add(
            code,
            title,
            "J1→J2" if group == 1 else "J4→J5",
            qty,
            b.Rot(X=180) * fs[idx].inverse() * item,
            "PETG",
            "转台盘下方及鞍座悬空边" if group == 1 else "按预览局部",
            "横向电机的安装面朝床",
        )
    f2 = fs[1] * b.Pos(Z=FACE)
    add(
        "P12",
        "收腰上臂",
        "J2→J3",
        1,
        loc(f2.position, up, (0, -1, 0)).inverse() * get(groups[2], "Upper_arm_milled_web"),
        "PETG",
        "背面窄槽可桥接，按预览决定",
        "贴法兰面朝床，螺钉沉孔朝上",
    )
    for code, title, ig, i, d, side in [
        ("P13", "肘回转支架", 3, 2, fore, (0, 1, 0)),
        ("P14", "腕回转支架", 5, 4, tool, (0, -1, 0)),
    ]:
        front = fs[i] * b.Pos(Z=FACE)
        add(
            code,
            title,
            "J3→J4" if i == 2 else "J5→J6",
            1,
            b.Rot(X=180)
            * loc(front.position, d, side).inverse()
            * get(groups[ig], "Swept_elbow_adapter"),
            "PETG",
            "弯折脚、沉孔边局部；从开口侧清理",
            "外侧大平面朝床，折脚朝上",
        )
    add(
        "P15",
        "一体关节装饰盖",
        "外侧关节面",
        4,
        fs[1].inverse() * get(groups[2], "FDM_hub_cap"),
        "PETG",
        "无",
        "平面朝床，指针槽朝上",
    )
    add(
        "F01",
        "护线圈",
        "D1–D5各2/D6仅1",
        11,
        b.Rot(Y=-90) * fs[0].inverse() * get(groups[0], "TPU_bus_eyelet"),
        "TPU 95A",
        "无",
        "大法兰朝床；穿线再焊",
    )
    add(
        "F02", "底座软塞", "底座", 3, get(groups[0], "Flush_foot_plug"), "TPU 95A", "无", "平底朝床"
    )
    for code, idx, owner, tag, title, axes, qty in [
        ("G01", 0, groups[1], "Printed_16T_spindle", "16 齿输出轮轴", "J1/J4/J5/J6", 4),
        ("G02", 1, groups[2], "Printed_18T_spindle", "18 齿输出轮轴", "J2/J3", 2),
        ("G03", 0, pins[0], "Printed_8T_pinion", "8 齿输入轮 · m1", "配 G01", 4),
        ("G04", 1, pins[1], "Printed_6T_pinion", "6 齿输入轮 · m1", "配 G02", 2),
        ("G05", 0, groups[1], "Printed_output_hub", "双扁驱动法兰", "J1–J5", 5),
        ("G06", 5, groups[6], "Printed_tool_hub", "工具端双扁法兰", "J6", 1),
        ("P16", 0, groups[0], "Printed_sensor_cradle", "开槽式电位器托架", "J1–J6", 6),
    ]:
        item = fs[idx].inverse() * get(owner, tag)
        flat = b.Rot(X=180) * item if code != "P16" else item
        note = (
            "齿面朝床，轴或轮毂朝上"
            if code in ("G01", "G02", "G03", "G04")
            else "端面朝床，嵌螺母的槽朝上"
            if code in ("G05", "G06")
            else "平底朝床，传感器定位面朝上"
        )
        add(code, title, axes, qty, flat, "PETG", "清理孔口及凹槽", note)
    (ROOT / "checks" / "parts.json").write_text(json.dumps(tray, indent=2, ensure_ascii=False))
    print(len(tray), sum(x["qty"] for x in tray if x["code"] != "T00"), flush=True)


if __name__ == "__main__":
    save()
