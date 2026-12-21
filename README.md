# 3DModels

自制 3D 打印参数化 CAD 模型仓库，基于 Python [**`build123d`**](https://github.com/gumyr/build123d) + [**`uv`**](https://docs.astral.sh/uv/) 环境管理，原生导出高精度 **STEP**（可选导出 STL / 3MF 与多角度预览 PNG），内置 **`yacv-server`** 浏览器 3D 交互预览。

所有模型均以参数化源码 + `render.json` 形式管理，导出的 CAD/网格文件与预览图均可一键复现（仓库本身不提交二进制 3D 产物与生成预览图，仅保留源码与 `ref/` 参考图）。

---

## 模型列表

| 目录 | 说明 | 关键特性 | 文档 / 源码 |
| :--- | :--- | :--- | :--- |
| [`huawei_eink_pogo/`](huawei_eink_pogo/) | 华为 3.7" 彩显墨水屏磁吸 Pogo Pin 摆件 + 迷你底座（V2） | 超薄 `7.0 mm` 免螺丝耳朵卡槽、内置 4× `D6×2` 冰箱贴磁铁位、无前挡板超迷你 `50×38 mm` 磁吸座（防断长臂 PETG 卡扣 + 易插拔 Type-C） | [README](huawei_eink_pogo/README.md) |
| [`huawei_eink/`](huawei_eink/) | 华为 3.7" 彩显墨水屏桌面摆件 + Apple iPod 风格底座（V1 排针版） | 超薄 `6.4 mm` 6 卡扣免胶外壳、不对称 2×4pin 防反插、内置 `ESP32-C3 Mini Pro`、参数化工牌孔/亚克力槽 | [README](huawei_eink/README.md) |
| [`bose_raiser/`](bose_raiser/) | Bose 音箱 30 mm 加高增高架（竹绿/透明 PETG 玉质版） | `8°` 仰角、侧翼悬浮桥拱四点落脚、顶面 5 道圆角胶囊槽、45° 切底 `R2.0` 大圆角、全件免支撑 | [README](bose_raiser/README.md) |
| [`sony_xm4_desk_hanger/`](sony_xm4_desk_hanger/) | Sony WH-1000XM4 桌边夹持耳机挂架 | 适配 `29.3 mm` 桌面厚度、PETG 弹性预紧夹持、R85 弧形头梁托、100% 免支撑侧放打印 | [源码](sony_xm4_desk_hanger/sony_xm4_desk_hanger.py) |
| [`usb_a_dc_switch/`](usb_a_dc_switch/) | USB-A 公→母 5V 船型开关直通外壳（无 PCB） | 紧凑横置 KCD11 开关（`37 × 17.8 × 20.5 mm`）、暗缝底盖、PETG 免支撑卡扣 | [README](usb_a_dc_switch/README.md) |
| [`screen_fan_mount/`](screen_fan_mount/) | 80mm 风扇 → 纱窗 → 75mm 弯管/烟管夹座 | 室内外磁吸/咬合夹座、支持一体 90° 扁口弯管或 75 烟管插嘴、圆板/方板多变体 | [README](screen_fan_mount/README.md) |
| [`fingerprint_module_case/`](fingerprint_module_case/) | 指纹传感器模块磁吸外壳（1:1 STEP 重构） | 严格 1:1 复原原版内腔/螺丝柱/USB-C 开口与托台，底部加厚集成 4× `D6×2` 磁铁粘接槽，配套 L 形免支撑压配销钉 | [README](fingerprint_module_case/README.md) |

---

## 环境配置

1. 安装 [**`uv`**](https://docs.astral.sh/uv/getting-started/installation/)（自动管理 Python 3.11/3.12 与全部 CAD 依赖）。
2. 同步依赖环境：
   ```bash
   uv sync
   ```
3. （可选）复制本机打印偏好模板（已被 `.gitignore` 忽略，不提交）：
   ```bash
   cp LOCAL.md.example LOCAL.md
   ```

---

## 一键导出 CAD 与预览图

每个模型目录下均有 `render.json` 声明导出部件与预览视角，脚本会自动校验 B-Rep 实体有效性（`valid=True`、实体数、体积与贴床 `Z_min`）。

```bash
uv run render <model_name>                         # 默认按 render.json 导出 STEP + 预览 PNG
uv run render --all                                # 渲染仓库内所有模型
uv run render <model_name> --formats step,stl      # 同时导出 STEP + STL
uv run render <model_name> --formats step,stl,3mf  # 三格式全出
uv run render <model_name> --export-only           # 仅导出 CAD/网格文件
uv run render <model_name> --preview-only          # 仅渲染预览 PNG
```

Windows PowerShell 亦可使用快捷包装脚本：

```powershell
.\scripts\render.ps1 <model_name>
.\scripts\render.ps1 <model_name> -Formats "step,3mf"
.\scripts\render.ps1 -All
```

---

## 浏览器 3D 交互预览（`yacv-server`）

无需安装任何桌面 CAD / IDE 插件，自动发现仓库内所有模型并在浏览器中实时旋转、剖切、逐件显隐：

```bash
uv run preview                                     # 交互式编号选择模型与部件
uv run preview --list                              # 列出所有模型与可用部件
uv run preview <model_name>                        # 预览默认装配体并自动打开浏览器
uv run preview <model_name> --part <part_name>     # 预览指定部件或剖面
uv run preview <model_name> -D wall_th=4.5         # 临时覆盖参数实时预览
uv run preview <model_name> --watch                # 监听 .py 文件保存，自动热刷新
```

---

## 仓库目录规范

```text
3DModels/
├── README.md                 # 仓库总览（本文件）
├── AGENTS.md                 # AI Agent 建模、DFM 复查与 B-Rep 校验规范
├── pyproject.toml            # uv 项目与依赖定义（build123d / yacv-server / pyvista / trimesh）
├── uv.lock                   # 锁定依赖版本
├── LOCAL.md.example          # 本机耗材与公差偏好模板
├── scripts/
│   ├── cad_common.py         # 模型自动发现、STEP/STL/3MF 导出与离屏渲染公共库
│   ├── render.py             # 统一导出与预览图渲染脚本（uv run render）
│   ├── render.ps1            # Windows PowerShell 包装脚本
│   ├── preview.py            # 基于 yacv-server 的浏览器交互预览工具（uv run preview）
│   └── verify_equivalence.py # 网格几何一致性比对工具（uv run verify-eq）
└── <model_name>/
    ├── <model_name>.py       # 参数化 build123d 源码（暴露 PARAMS 与 build()）
    ├── render.json           # 导出部件、默认格式与预览图配置
    ├── README.md             # （可选）装配、接线与切片说明
    ├── ref/                  # （可选）实物照片/参考图纸（受 git 跟踪）
    ├── step/                 # 导出的高精度 STEP（gitignored，默认导出）
    ├── stl/                  # 导出的 STL（gitignored，按需导出）
    ├── 3mf/                  # 导出的 3MF（gitignored，按需导出）
    └── preview/              # 生成的预览 PNG（gitignored）
```
