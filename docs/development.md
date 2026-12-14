# MicroSix N10 开发指南

[English](../README.md) · [中文首页](../README.zh-CN.md) · [装配手册](全打印版安装手册.pdf) · [打印件清单](../hardware/器件与打印件清单.csv)

只需加工或装配时，直接使用 [hardware](../hardware/) 和 [docs](./) 中的成品资料。以下步骤适用于改动参数、刷新核查数据或重做首页动图。请在仓库根目录运行命令，导出和核查会覆盖对应产物。

## ServoCAN20 的使用范围

ServoCAN20 R19 是独立的闭源模块。公开源码用六块带安装孔的空白占位片表示 D1–D6，仅供安装定位。不要把真实板卡的 CAD、原理图、固件或生产文件加入仓库。发布前核对总装、压缩包与所有插图的内容。实物装配时另行核对元件、螺钉和线束的间隙。

## 文件索引

| 位置 | 内容 |
| --- | --- |
| [src/arm.py](../src/arm.py) | 关节坐标系、角度范围、七个刚体组、六组输入轮及展示动作 |
| [src/drive.py](../src/drive.py) · [src/links.py](../src/links.py) | 关节壳体、齿轮、法兰、底座、连杆和支架 |
| [src/control.py](../src/control.py) · [src/print_fits.py](../src/print_fits.py) | R19 板仓、本轴引线、线束入口和嵌件配合 |
| [src/wired.py](../src/wired.py) · [src/bus_routes.json](../src/bus_routes.json) | 带线装配、各姿态的五段 B 样条控制点和目标净长 |
| `inputs/` | 电机和电位器参考模型 |
| [checks](../checks/) | 核查脚本与对应 JSON 记录 |
| [preview](../preview/) · [tools/animation](../tools/animation/) | 手册插图、首页 GIF 和重建动画的脚本 |

参考电机模型用于核对外形。采购按 BOM 中的 **12 V** 规格，另核对轴伸、前端螺纹、减速比和电流。仓库范围为机械设计、接线和装配资料，控制器固件与上位机需另备。

## 生成模型

本次使用 `cad 0.11.23`、`build123d 0.13.0` 与 Python 3。`cad run` 会为脚本准备 Python 依赖。重做动画还需 Blender 的 `bpy` 模块和 FFmpeg，本次使用 `bpy 5.2.3`。

```sh
cad --version
cad run src/arm.py
cad run src/wired.py
```

`arm.py` 输出带关节的运动装配。`wired.py` 依次输出 `wired_home`、`wired_reach`、`wired_inspect` 三个带线静态模型。将下方 `HOME_ID` 换成此次运行显示的 `wired_home` 模型 ID。

```sh
cad model export HOME_ID hardware/Micro_Six_All_Printed.step
cad run src/print_pack.py
python3 src/bom.py
```

尺寸单位为 mm。修改臂长、出线口或关节坐标系后，应重新拟合 `bus_routes.json` 的控制点。旧控制点只对应原有尺寸。同步更新物料表、接线表与手册中的线长。

## 核查与打包

```sh
cad run checks/readback.py
python3 checks/dfm.py
cad run checks/mesh_cycle.py
cad run checks/insertion.py
cad run checks/hub_access.py
cad run checks/base_entry.py
cad run checks/interferences.py
cad run checks/endpoint_assembly.py
cad run checks/tool_limits.py
python3 checks/release.py
```

- `readback.py` 回读每个独立 STEP，刷新零件缩略图，并检查横向关节的工具通道。`dfm.py` 调用几何规则检查，参数为 0.4 mm 喷嘴和 0.16 mm 层高。
- `mesh_cycle.py` 检查齿形。`insertion.py` 按五种壳体检查装入路径，`hub_access.py` 检查预装法兰的轴向退让量。
- `base_entry.py` 测量 D1–D2 线段与底座罩的距离。后三个装配脚本分别检查三个预设姿态、J1–J5 的独立端点和 J6 的两个端点。检查 [接触分类](../checks/classify_contact.py) 以及各结果中的 `collisions`、`unexpected`、`unmeasured` 字段。脚本生成报告后仍需核对这些字段。
- `release.py` 使用最新回读和工艺报告核对零件、BOM、数量及 ZIP，重新生成逐件核查表、独立打印件包和含占位片总装的完整包。它不自动重建总装。
- `python3 src/manual.py` 生成供本机预览的 `preview/manual_source.html` 和 `preview/wiring_source.html`。手册正文、插图和 PDF 需要同步复核。用浏览器按 A4、100% 比例、关闭页眉页脚并启用背景图形导出 PDF。

## 重建首页动图

先运行 `cad run src/arm.py`，将下面的 `ARM_ID` 换成 `micro_six_can` 的模型 ID。临时文件保存在 Git 忽略的 `build/` 目录。脚本默认使用 macOS 的 Avenir Next 和 Menlo 字体，也可使用 DejaVu Sans、DejaVu Sans Mono。

```sh
cad run tools/animation/motion.py
cad model export ARM_ID build/arm.glb --tolerance 0.045 --angle 8
cad run tools/animation/render.py
```

先看 `build/draft/` 的五帧，确认取景、关节位置和线束入口。确认后运行以下命令。`FINAL=1` 是 macOS / Linux 终端的写法。

```sh
FINAL=1 cad run tools/animation/render.py
cad run tools/animation/compose.py
python3 tools/animation/encode.py
```

生成的 [microsix-n10.gif](../preview/microsix-n10.gif) 包含 103 帧，按每帧 80 ms 循环播放。每帧角度同时驱动刚体和侧栏读数。五段线束的端点跟随相邻壳体，按折线净长修正样条中段。该算法用于视觉展示，未求解线材刚度、摩擦或接触力。
