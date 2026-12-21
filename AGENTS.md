# AGENTS.md

本仓库用于管理自制 3D 打印参数化模型（基于 Python **`build123d`** + **`uv`** 环境管理，原生导出高精度 **STEP**，可选导出 STL / 3MF 与多角度预览 PNG，内置 **`yacv-server`** 浏览器 3D 交互预览）。AI Agent 在本仓库中新建或修改模型时，请遵循以下规范。

## 1. 环境与偏好配置

- **Python 环境管理（`uv`）**：所有依赖由根目录 `pyproject.toml` 与 `uv.lock` 统一管理。
  - 初始化/同步环境：`uv sync`
  - 运行脚本统一通过 `uv run ...`（如 `uv run render`、`uv run preview`）。
- **本机偏好文件**（被 `.gitignore` 忽略）：
  - **`LOCAL.md`**（模板 `LOCAL.md.example`）：记录用户的本机打印偏好、已校准耗材（如 PETG）、公差经验与设计习惯。建模前应优先阅读此文件。

## 2. 目录结构规范

```text
3DModels/
├── AGENTS.md                 # Agent 工作规范（本文件）
├── pyproject.toml            # uv 项目与依赖定义（build123d / yacv-server / pyvista / trimesh）
├── uv.lock                   # 锁定依赖版本
├── LOCAL.md                  # 本机打印与设计偏好（gitignored）
├── LOCAL.md.example          # LOCAL.md 模板
├── scripts/
│   ├── cad_common.py         # 模型自动发现、导出（STEP/STL/3MF）与离屏渲染公共库
│   ├── render.py             # 统一导出与预览图渲染脚本（uv run render）
│   ├── render.ps1            # Windows PowerShell 包装脚本（转发至 uv run render）
│   ├── preview.py            # 基于 yacv-server 的浏览器交互预览工具（uv run preview）
│   └── verify_equivalence.py # 网格几何一致性比对工具（uv run verify-eq）
└── <model_name>/
    ├── <model_name>.py       # 主 build123d 参数化源码（暴露 PARAMS 与 build(part=..., **overrides)）
    ├── render.json           # 【必备】该模型的导出部件、默认格式与预览图配置
    ├── README.md             # （可选）尺寸说明、装配与切片建议
    ├── ref/                  # （可选）参考图纸/照片（受 git 跟踪）
    ├── step/                 # 生成的 STEP（gitignored，默认导出）
    ├── stl/                  # 生成的 STL（gitignored，按需导出）
    ├── 3mf/                  # 生成的 3MF（gitignored，按需导出）
    └── preview/              # 生成的预览 PNG（gitignored）
```

## 3. 模型源码与渲染配置规范

### 源码约定 (`<model_name>/<model_name>.py`)
- 顶部集中定义 `PARAMS: dict[str, Any]`，附清晰注释（单位 `mm`）。
- 暴露统一入口函数 `build(part: str = "default", **overrides: Any) -> Part | Compound`：
  - 支持打印件名称与 `assembly` / `section` 等装配/剖面预览视图；
  - 装配视图中可给子零件设置 `.color = Color(...)` 与 `.label = "..."`，`render` 和 `preview` 均自动保留颜色与层级名。
- 关键尺寸与壁厚约束使用 `assert(...)` 做编译期自检。

### 渲染配置 (`<model_name>/render.json`)

```json
{
  "backend": "build123d",
  "entry": "my_model.py",
  "formats": ["step"],
  "parts": [
    {
      "name": "body",
      "defines": { "part": "body" }
    },
    {
      "name": "lid",
      "defines": { "part": "lid" }
    }
  ],
  "previews": [
    {
      "output": "preview/iso.png",
      "defines": { "part": "assembly" },
      "camera": "130,-95,115,10,8,17",
      "imgsize": "900,700"
    }
  ]
}
```

- `backend`：固定 `"build123d"`。
- `entry`：主 Python 建模脚本文件名。
- `formats`（可选，默认 `["step"]`）：默认导出格式列表，可选 `"step"` / `"stl"` / `"3mf"` 任意组合；命令行可通过 `--formats` 随时覆盖。
- `parts`（数组）：需要导出的打印件列表，每项包含 `name`（输出文件主名）与可选 `defines`（传递给 `build()` 的参数字典）。
- `previews`（数组）：需要离屏渲染的多角度 PNG 预览图列表，支持 `camera`（`"eye_x,eye_y,eye_z,center_x,center_y,center_z"`）、`projection`（`"ortho"` 或默认透视）、`imgsize`、`defines`。

## 4. Git 跟踪与提交规范

- **不提交**所有 3D 导出产物与专有 CAD 文件（`*.step`、`*.stp`、`*.stl`、`*.3mf`、`*.obj`、`*.SLDPRT`）以及生成的预览图（`*.png`、`*.jpg`），全部产物通过 `render.json` + `uv run render` 一键复现。
- **保留跟踪**参考图片/图纸：放入 `<model_name>/ref/` 目录的参考图不会被 `.gitignore` 忽略。
- **不提交**本机配置文件 `.env`、`LOCAL.md` 与 `.venv/`。
- **自动提交（重要）**：每次完成较大的建模/修改并渲染验证通过后，都应**自动执行 `git commit`**，记录清晰的提交说明，以便随时追溯与回滚。

## 5. 建模与交付验证规范

1. **面向打印（DFM）**：
   - 默认以推荐打印姿态建模（底面平贴 `Z = 0`），优先免支撑或极少支撑。
   - 受力件层纹沿主受力路径连续走向；利用 `build123d` 原生 `fillet` / `chamfer` 消除应力集中与首层象脚。
2. **渲染与 B-Rep 几何验证**：
   - 每次新建或修改 `.py` 后，运行 `uv run render <model_name>` 验证导出与预览无报错。
   - 确认输出日志中 `valid=True`、`solids` 数量正确、`Z_min` 符合贴床预期。
   - **务必查看生成的预览 PNG**（含关键装配/剖面图），确认无几何穿插、布尔误切、悬空或方向错误后再交付。
3. **多件装配深度复查**：
   - 使用 B-Rep 精确布尔交集（`part_a & part_b`）核查装配干涉体积与电子件/接口探针净空。
   - 确认最薄外壁/卡扣暗槽余量 `>= 1.2 mm`，并对非默认参数开关组合做回归测试。
   - 若用户明确表示某部件正在打印，后续迭代严禁改动该部件及与其配合的基准接口尺寸。

## 6. 常用命令

### 导出与离屏渲染预览图
```powershell
uv run render <model_name>                         # 默认按 render.json 导出 STEP + 预览 PNG
uv run render --all                                # 渲染仓库内所有模型
uv run render <model_name> --formats step          # 仅导出 STEP
uv run render <model_name> --formats step,stl      # 同时导出 STEP + STL
uv run render <model_name> --formats step,3mf      # 同时导出 STEP + 3MF
uv run render <model_name> --formats step,stl,3mf  # 三格式全出
uv run render <model_name> --export-only           # 仅导出 CAD/网格文件，不渲染预览图
uv run render <model_name> --preview-only          # 仅渲染预览 PNG

# Windows PowerShell 快捷包装（参数透传给 uv run render）
.\scripts\render.ps1 <model_name>
.\scripts\render.ps1 -All
.\scripts\render.ps1 <model_name> -Formats "step,stl"
```

### 交互式浏览器 3D 预览（`yacv-server`）
无需安装 VS Code，自动根据目录 `render.json` 发现全部模型：
```powershell
uv run preview                                     # 交互式编号选择模型与部件
uv run preview --list                              # 列出所有自动发现的模型与可用部件
uv run preview <model_name>                        # 预览默认装配体/主部件并自动打开浏览器
uv run preview <model_name> --part <part_name>     # 预览指定部件或剖面
uv run preview <model_name> --all-parts            # 将所有打印件推入浏览器对象树（可逐个显隐）
uv run preview <model_name> -D wall_th=4.5         # 临时覆盖参数预览
uv run preview <model_name> --watch                # 监听 .py 文件保存，自动热刷新浏览器
```
