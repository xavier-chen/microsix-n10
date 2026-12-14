"""Produce the printable STEP inventory, reconcile the BOM, and check the ZIP."""

from pathlib import Path
import csv, json, zipfile

root = Path(__file__).resolve().parents[1]
r = root / "hardware"


def data(name):
    return json.loads((root / "checks" / (name + ".json")).read_text())


parts = data("parts")
checks = data("STEP_DFM")
readback = data("STEP_parts")
translations = {
    "printing.overhang_angle": "悬垂角",
    "printing.bridge_length": "桥接跨度",
    "printing.gap": "窄槽或间隙",
    "printing.knife_edge": "薄刃状过渡",
    "printing.emboss_height": "浅凸台高度",
}
with (r / "逐件打印核查.csv").open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "STEP",
            "名称",
            "实装数（试片另计）",
            "材料",
            "建议摆放",
            "外形尺寸 X × Y × Z / mm",
            "回读有效实体数",
            "0.4 mm 喷嘴 / 0.16 mm 层高几何检查",
            "错误数",
            "工艺提示（处数）",
            "首件检查",
        ]
    )
    for a in parts:
        k = a["code"]
        v = checks[k]
        rd = readback[k]
        assert rd["valid"] and rd["solids"] == 1
        assert v["status"] == "ok" and not v["errors"], (k, v)
        warn = "、".join(f"{translations.get(h, h)} ×{n}" for h, n in v["warnings"].items())
        hints = (
            "齿面、端面毛边、双向转动"
            if k.startswith("G0") and k < "G05"
            else "轴颈、螺母槽、中心孔及双扁键"
            if k in ("G05", "G06")
            else "焊脚与托架槽的位置、壳内止挡及装入路径"
            if k == "P16"
            else a["support"]
        )
        w.writerow(
            [
                a["file"],
                a["title"],
                0 if k == "T00" else a["qty"],
                a["material"],
                a["note"],
                " × ".join(f"{x:.2f}" for x in rd["size_mm"]),
                rd["solids"],
                "通过",
                len(v["errors"]),
                warn or "—",
                hints,
            ]
        )
assert len(parts) == len(checks) == len(readback) == 25
assert sum(a["qty"] for a in parts if a["code"] != "T00") == 67
with (r / "器件与打印件清单.csv").open(encoding="utf-8-sig") as f:
    bom = list(csv.DictReader(f))
by_id = {a["编号"]: a for a in bom}
assert sum(int(x["实装或净用量"]) for x in bom if x["类别"] == "打印件") == 67
assert all(by_id[a["code"]]["对应 STEP"] == f"打印件_STEP/{a['file']}" for a in parts)
for j, n in [
    ("H01", 6),
    ("H05", 6),
    ("H03", 40),
    ("S04", 36),
    ("S05", 6),
    ("S08", 8),
    ("S09", 12),
    ("C08", 16),
]:
    assert int(by_id[j]["实装或净用量"]) == n

# Only the public assembly with six controller placeholders may be packaged.
# Only numbered
# mechanical parts and the fit coupon belong in the print-only archive.
codes = {"T00", "F01", "F02"}
codes.update(f"P{i:02d}" for i in range(1, 17))
codes.update(f"G{i:02d}" for i in range(1, 7))
if codes != {part["code"] for part in parts}:
    raise ValueError("Review the print archive allowlist before changing the part set")
print_files = [r / "打印件_STEP" / f"{code}.step" for code in sorted(codes)]
if set(print_files) != set((r / "打印件_STEP").glob("*.step")):
    raise ValueError("Unexpected or missing STEP file in the print directory")


def write_archive(name, files, base):
    dest = r / name
    entries = {file.relative_to(base).as_posix(): file for file in files}
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for arcname, file in entries.items():
            z.write(file, arcname)
    with zipfile.ZipFile(dest) as z:
        if z.namelist() != list(entries) or z.testzip() is not None:
            raise ValueError(f"Invalid archive: {name}")


assembly = (r / "Micro_Six_All_Printed.step").read_text(errors="replace")
if not all(f"D{n}_Controller_placeholder" in assembly for n in range(1, 7)):
    raise ValueError("Expected six generic controller placeholders")
if any(tag in assembly.casefold() for tag in ("servocan20", "r19_supplied", "r12_120ohm")):
    raise ValueError("Check assembly for private electronics before packaging")
write_archive("MicroSix-N10-Print-Parts.zip", print_files, r / "打印件_STEP")
write_archive("Micro_Six_All_Printed_STEP.zip", [r / "Micro_Six_All_Printed.step", *print_files], r)
print(len(print_files), "printable STEP files,", len(bom), "BOM rows")
