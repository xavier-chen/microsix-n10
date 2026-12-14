# MicroSix N10

**English** · [简体中文](README.zh-CN.md)

**Six-axis desktop robot arm** · Ø67.6 mm base · 12 V N10 gearmotors · Four-wire CAN · 0.4 mm FDM nozzle

**[▶ Watch the 30-second film][film]** · 1080p · English narration and optional English subtitles · [Download MP4](https://github.com/xavier-chen/microsix-n10/raw/refs/heads/main/preview/MicroSix-N10-EN.mp4?download=1)

[![Watch the MicroSix N10 six-axis desktop arm in motion](preview/MicroSix-N10-Poster.png)][film]

[film]: https://cdn.jsdelivr.net/gh/xavier-chen/microsix-n10@a6d410a414f0b7261b85dd17c0e9221b031cf1fb/preview/MicroSix-N10-EN.mp4

[Download printable STEP files](hardware/MicroSix-N10-Print-Parts.zip?raw=1) · [Assembly manual](docs/全打印版安装手册.pdf) · [Bill of materials](hardware/器件与打印件清单.csv) · [Wiring guide](docs/四线总线接线图.pdf) · [Developer guide](docs/development.md)

MicroSix N10 fits a motor, a controller and a position sensor into each joint. A hollow-shaft potentiometer reads the output shaft directly. One four-core cable carries power and CAN between joints. The flexible spans run outside the housings, leaving the motor and feedback leads inside each joint.

**Prototype status.** The STEP files have passed solid and print-geometry checks. Physical fit, cable behavior, payload and repeatability still need bench testing. Start with the T00 fit coupon and one shoulder joint before printing a full set.

> **Controller scope.** ServoCAN20 R19 is a closed-source module. The public assembly uses six blank mounting plates to represent the controllers. The wiring guide covers external connections only. Board schematics, PCB layout, detailed board CAD and firmware are excluded.

## Build files

The manual, wiring guide, parts lists and developer notes are in Simplified Chinese. Part IDs, signal names and dimensions match the drawings and STEP filenames.

| Task | Files | What to look for |
| --- | --- | --- |
| Check the assembly | [Assembly STEP](hardware/Micro_Six_All_Printed.step?raw=1) · [All 26 STEP files](hardware/Micro_Six_All_Printed_STEP.zip?raw=1) | Standard hardware, controller placeholders and the harness in the home pose. Dimensions in mm. |
| Calibrate the fit | [T00 coupon](hardware/打印件_STEP/T00.step?raw=1) | Test both bearing sizes and an M2 hex nut. See manual p. 3. |
| Print and source parts | [Individual parts](hardware/打印件_STEP/) · [BOM](hardware/器件与打印件清单.csv) · [Print checks](hardware/逐件打印核查.csv) | Match each ID to its quantity and material. Individual models use the recommended print orientation. |
| Assemble and commission | [11-page manual](docs/全打印版安装手册.pdf) | Joint assembly pp. 4–5, arm assembly pp. 6–7, wiring and setup pp. 8–9, fasteners and acceptance checks pp. 10–11. |
| Trace each wire | [Bus diagram](docs/四线总线接线图.pdf) · [Point-to-point wiring](docs/逐点接线表.csv) | Match each conductor to the node, connector and pin number. |

The arm uses **67 printed parts across 24 designs**. Print 53 pieces in PETG and 14 in TPU 95A. T00 is an extra test piece. The print-only ZIP contains 25 STEP models without slicer settings or machine instructions. Source the motors, controllers, potentiometers, bearings, fasteners and wire separately.

## Start with the shoulder

![Exploded view of J2, from the rear cover and controller placeholder through the motor, housing, bearings and helical gears to the output flange](preview/Exploded.png)

1. **Test the fits.** Try the MR84ZZ and MR106ZZ bearings and an M2 nut in T00. Repeat when changing material, orientation or printer.
2. **Build J2.** Verify that the 12 V motor has 9 mm mounting-hole spacing and a 3 mm D-shaft with 10 mm protrusion. Fit the G04 pinion, G02 output gear, P16 sensor cradle and G05 flange. Check rotation in both directions and confirm the feedback polarity.
3. **Test the second gear pair.** Fit G03 and G01 to J1. Once both gear pairs work, print the remaining parts. P13 and P14 look similar. Use [P14 with the continuous rib](preview/P14_连续加强筋.png) at the wrist.
4. **Assemble from base to tip.** For P10 and P11, insert the S05 center screw into each G05 flange before tightening the four surrounding screws. Set the cable lengths one span at a time. Leave the trim covers off until the unloaded travel checks are complete.

## Geometry and joint limits

![MicroSix N10 reaches out, rolls its wrist and returns home. The panel tracks each joint angle relative to its home position.](preview/microsix-n10.gif)

*CAD motion study. The panel shows the six joint angles in degrees. Each tick marks the joint’s zero position. [View the still image](preview/Assembly.png).*

In the home pose, the arm measures approximately **205.4 × 78.5 × 174.3 mm** including the incoming cable stub. The shoulder and elbow axes are **56 mm** apart. Angles are relative to home. Ratios cover the printed gears only. Set working limits on the physical arm after checking sensor travel and cable slack.

| Joint | Motion | Design range | Pinion → output | Reduction |
| --- | --- | ---: | --- | ---: |
| J1 | Base yaw | −80° to +80° | G03 → G01 | 2:1 |
| J2 | Shoulder pitch | −26° to +53° | G04 → G02 | 3:1 |
| J3 | Elbow pitch | −48° to +30° | G04 → G02 | 3:1 |
| J4 | Forearm roll | −80° to +80° | G03 → G01 | 2:1 |
| J5 | Wrist pitch | −43° to +55° | G03 → G01 | 2:1 |
| J6 | Tool roll | −80° to +80° | G03 → G01 | 2:1 |

## Four-wire bus

```text
Host ───── D1 ────── D2 ────── D3 ────── D4 ────── D5 ────── D6
120 Ω      Base      Shoulder  Elbow     Forearm   Wrist     Tool · 120 Ω
```

At D1–D5, run each conductor through the housing and tap it with a short lead to the matching pin. The trunk ends at D6 on the fixed side of the tool joint. Fit one 120 Ω terminator at the host and one at D6. **J1–J6** identify mechanical joints in the assembly. **J6 and J7** in the table below are controller connector IDs.

| Connector | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 |
| --- | --- | --- | --- | --- | --- |
| J6 · Bus | VIN (12 V) | GND | CANL | CANH | — |
| J7 · Local | MOTOR_B | MOTOR_A | 3V3 | FB (wiper) | GND |

| Span | D1 → D2 | D2 → D3 | D3 → D4 | D4 → D5 | D5 → D6 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Free length | 156 mm | 115 mm | 126 mm | 165 mm | 155 mm |

Measure between the outer faces of the grommets. **717 mm covers the five moving spans only.** Add the ten internal tails and the host lead before cutting. Check the base opening, shoulder housing and wrist brackets for pinching or tension before securing the jackets.

## Verification

| Check | Result |
| --- | --- |
| [STEP readback](checks/STEP_parts.json) | Each of the 25 files contains one valid solid. |
| [FDM geometry](checks/STEP_DFM.json) | Zero errors at a 0.4 mm nozzle and 0.16 mm layer height. Review [process warnings](hardware/逐件打印核查.csv) on 14 designs. |
| [Three poses](checks/assembly_clearance.json) · [J1–J5 endpoints](checks/endpoint_clearance.json) · [J6 endpoints](checks/tool_limits.json) | No unexpected interference at the three poses or twelve individual travel endpoints with controller placeholders. Designed solder contacts are classified separately. |
| [Gear mesh](checks/gear_cycle.json) | No planar tooth-profile overlap at 361 sampled positions per gear pair. |

The checks cover discrete positions. The animation interpolates the cable paths while preserving their endpoints and free lengths. Confirm component clearance with the actual controller, then check cable movement across the intended multi-axis paths on the first build.

[Parametric CAD](src/) · [Reference parts](inputs/) · [Rebuild the models, checks and animation](docs/development.md)
