# 制作工作流 V1

[全局配置](../workflow.yaml)　[V0.6 发布定义](../workflow/releases/v06.yaml)　[V0.6 制作记录](two-act-loop-v06.md)　[发布清单](../05_render/preview/two_act_loop_v06/release.json)　[工作流状态](../logs/workflow/v06/state.json)　[Agent 约定](../AGENTS.md)

## 定位与边界

本工作流把当前从“已批准的源场景”到“可发布壁纸”的步骤收拢成一条可查询、可续跑、可校验的制作链：

- 入口是根目录的 [`wf.cmd`](../wf.cmd)；阶段、依赖、输入和输出定义在 [workflow.yaml](../workflow.yaml) 与 [workflow/releases/v06.yaml](../workflow/releases/v06.yaml)。
- 工作流从 V0.6 的两份源工程（`shot01_stone_v06.blend`、`shot02_silver_v07.blend`）开始；人物抠图、材质生成、静态修图等上游工作仍由其原有脚本和 [cv-retouch](../cv-retouch) 负责，不在本图内重建。
- 自动化的终点是 1080p/720p/4K 成片、Web 壁纸包和发布校验。[Wallpaper Engine 的实机导入、循环与资源占用](../06_wallpaper/README.md)是人工验收门，本机没有安装该软件，工程内也没有实测记录。
- 第三幕已退出当前循环；其工程和预览继续作为历史保留，不进入 V0.6 阶段。

## 常用命令

在工程根目录运行。`wf.cmd` 会自动切换到根目录并使用 `.venv-wallpaper` 的 Python。

```powershell
.\wf.cmd doctor
.\wf.cmd status
.\wf.cmd status --json
.\wf.cmd run all --dry-run
.\wf.cmd run compose_1080 --force
.\wf.cmd run all
.\wf.cmd verify
.\wf.cmd adopt stage_a stage_b
.\.venv-wallpaper\Scripts\python.exe -m unittest discover -s tests -v
```

| 命令 | 作用 |
|---|---|
| `doctor` | 检查两个 Python 环境、Blender 版本、FFmpeg 编码器、NVIDIA 设备、剩余空间、入口输入和文档路径。 |
| `status` | 读取当前运行状态并检查每一阶段的输出是否齐全；不会执行任何渲染。 |
| `run <阶段…>` | 先补齐依赖，再执行所选阶段。可加 `--dry-run` 只看计划，或加 `--quiet` 不在终端回显子进程输出（日志仍写入）。 |
| `run all` | 按依赖顺序执行全部阶段，包括最后的 `verify_release`。 |
| `verify` | 只强制执行 `verify_release`，生成 [release.json](../05_render/preview/two_act_loop_v06/release.json)。依赖阶段按正常是否过期规则决定是否运行。 |
| `adopt <阶段…>` | 不执行命令，只把已有且齐全的输出登记为“已采用”。仅用于接管工作流建立前的既有产物；它不是质量校验。 |
| `releases` | 列出 `workflow/releases` 下的版本，`*` 标记全局配置中的当前版本。 |

`--force` 只强制**明确点名**的阶段；依赖若未过期则跳过。`run all --force` 才会强制重跑全部阶段。阶段命令可重复执行，但重跑会改写该版本输出并产生新的文件时间；确认无需回到旧版本时再使用。

## V0.6 阶段图

```mermaid
flowchart LR
  A[render_1080_forest] --> B[render_1080_dojo]
  A --> C[check_scenes]
  B --> C
  C --> D[compose_1080]
  D --> E[deliver_1080]
  C --> F[render_4k]
  F --> G[deliver_4k]
  E --> H[verify_release]
  G --> H
  I[package_web] --> H
  G --> I
```

| 阶段 | 主要脚本 | 主要输出 |
|---|---|---|
| `render_1080_forest` | [finish_scene_v06.py](../scripts/finish_scene_v06.py) | 枫林原始帧 1–240、`shot01_maples_v08.blend` |
| `render_1080_dojo` | 同上 | 道场原始帧 241–480、`shot02_moon_v08.blend` |
| `check_scenes` | [check_finish_v06.py](../scripts/check_finish_v06.py) | `forest.npz/json`、`hall.npz/json`，相机/投影/贴图检查 |
| `compose_1080` | [grade_loop_v06.py](../scripts/grade_loop_v06.py) | 480 张合成帧、`pass_1.json`、`pass_241.json` |
| `deliver_1080` | [deliver_loop_v06.py](../scripts/deliver_loop_v06.py) | 1080p、720p 循环，4 个分段，`checks.json` |
| `render_4k` | [render_uhd_v06.py](../scripts/render_uhd_v06.py) | 480 张 3840 × 2160 原始帧 |
| `deliver_4k` | [deliver_uhd_v06.py](../scripts/deliver_uhd_v06.py) | 480 张 4K 合成帧、`two_act_loop_v06_4k.mp4`、`uhd/checks.json` |
| `package_web` | [package_web_v06.py](../scripts/package_web_v06.py) | `SnowCamellia/snow.webm`、`SnowCamellia_4K.zip` |
| `verify_release` | [verify_release_v06.py](../scripts/verify_release_v06.py) | 最终校验通过后写 `release.json` |

阶段输入包括脚本、源工程、派生素材和前述阶段输出。`render_4k` 复用 1080p 的最终场景，所以它排在 `check_scenes` 之后；`verify_release` 要求 1080p、4K 和 Web 包均已完成。完整输入/输出清单以 [V0.6 发布定义](../workflow/releases/v06.yaml) 为准。

## 状态、指纹和日志

`wf run all` 结束后当前 V0.6 已登记为基线：前八个阶段为 `adopted`，`verify_release` 为 `ok`。工作流没有重跑这些渲染，只对已有产物做了完整输出检查、内容登记和最终校验。

每个阶段的状态记录在 `logs/workflow/v06/state.json`：

- `ok` / `adopted`：输出齐全，输入指纹与完成时一致，可直接跳过。
- `pending`：没有完成记录，输出也不齐。
- `unregistered`：输出齐全但尚未登记；需要 `adopt` 或实际执行。
- `stale` / `input missing`：登记过，但输入文件或其时间/大小已变化。
- `failed` / `running`：最近一次执行失败或尚未结束。

指纹由阶段命令、输入路径及输入文件的 **大小和修改时间** 组成，不读取数百张帧的完整内容，因此 `status` 很快。内容级完整性由 `verify_release` 计算最终产物的 SHA-256 并写入发布清单。环境依赖版本变化不会自动让阶段过期，升级 Python/Blender/FFmpeg 后应显式重跑或更新状态。

每次 `run` 或 `verify` 的日志写在 `logs/workflow/v06/runs/<日期-时间>/`。执行前会先写入 `running` 状态；失败会保留退出码和错误说明。`adopt` 不执行命令，只登记阶段，不会创建运行日志。

## 最终校验与发布清单

`verify_release` 检查以下内容并通过才写 [release.json](../05_render/preview/two_act_loop_v06/release.json)：

- 1080p 与 720p 均为 480 帧、16 秒、30 fps，接缝帧差低于 3.0，无连续重复帧。
- 4K 为 3840 × 2160、480 帧、无重复帧，接缝帧差低于 3.0。
- 1080p raw/clip、4K raw/clip 均为 480 帧。
- WebM 为 3840 × 2160、VP9、480 帧、16 秒；`index.html` 包含视频、预览和 Wallpaper Engine 暂停接口；ZIP 与磁盘文件一致。
- 生成 1080p、720p、4K、WebM、ZIP 和 Web 项目的 SHA-256、尺寸与视频元数据。

当前 V0.6 已通过校验，清单为 [release.json](../05_render/preview/two_act_loop_v06/release.json)；具体校验时间记录在清单内。当前 [tests/test_workflow.py](../tests/test_workflow.py) 的 9 项测试通过。

## 环境

| 组件 | 位置 / 版本 | 用途 |
|---|---|---|
| Blender | `E:/blender/blender.exe`，5.3.1，内置 Python 3.13 | Blender 场景、Cycles/OptiX 渲染、`bpy`/`bmesh`/`mathutils` |
| wallpaper Python | `.venv-wallpaper/Scripts/python.exe`，imageio-ffmpeg、Pillow、PyYAML | 工作流引擎、FFmpeg 封装、Web 打包和校验 |
| CV Python | `cv-retouch/.venv/Scripts/python.exe`，NumPy、OpenCV、ONNX Runtime DirectML 等 | 1080p 与 4K 的逐帧合成、投影检查、最终校验前的图像处理 |
| GPU | NVIDIA GeForce RTX 2060 6 GiB，OptiX | Cycles 渲染 |
| 素材 | `04_blender/assets/shot02_fire/camp` 等 | 体积火焰外部依赖；移动工程时必须保留 |

环境定义的权威来源是 [workflow.yaml](../workflow.yaml)。`config.yaml` 仍是最早校准用参数，不参与当前 V0.6 工作流。工作流没有改动 `sucai` 原片和已经发布的历史版本输出。

## 新增一个版本

1. 新建 `workflow/releases/vNN.yaml`，从 [V0.6 定义](../workflow/releases/v06.yaml) 复制后修改 `id`、`title`、`output_root`、`vars`、阶段脚本、输入/输出和文档。
2. 将新脚本按版本命名，例如 `scripts/finish_scene_v07.py`、`06_wallpaper/...`；输出放入新的 `05_render/preview/two_act_loop_vNN/`，Web 工程放入新的 `06_wallpaper/...`，不覆盖旧版本。
3. 在 `workflow.yaml` 把 `project.active_release` 改为 `vNN`；先用 `wf.cmd doctor` 和 `wf.cmd run all --dry-run` 核对计划。
4. 运行 `wf.cmd run all`，再运行 `wf.cmd verify`；检查状态、日志、`release.json` 和人工验收项。
5. 更新新版的 `docs/two-act-loop-vNN.md`、README 顶部当前版本行和 `logs/state.md`。历史版本只保留链接和记录，不重写。

新增或更换输入文件时，要把它们写入阶段 `inputs` 或 `prerequisites`，否则指纹无法感知变化。只改文档不会触发渲染阶段，但可能需要重新运行 `verify` 更新发布清单。跨版本复制脚本后，先确认脚本内的版本后缀和输出目录都已更新。

## 人工验收与后续工程化

- 后续改进的优先级、ComfyUI 混合方案、Git/LFS 和交付验证清单见 [下一步改进方案](../NEXT_STEPS.md)。
- **Wallpaper Engine**：本机未安装，工作流不自动导入和录制性能。Web 包的体积、帧数、VP9 编码和 ZIP 一致性已自动校验；桌面图标可读性、实际循环观感、GPU/显存占用仍需在有该软件的环境补测。当前发布清单的 `notes` 已记录这一点。
- **浏览器交互**：`index.html` 的暂停按钮和 `wallpaperPropertyListener` 由文件结构检查覆盖，但浏览器内的逐项交互尚未作为工作流测试阶段固化。
- **版本控制**：目前没有 Git 仓库。`.blend`、PNG 序列和视频总量很大；若要纳入版本控制，建议代码/配置/文档用 Git，素材与成片放 Git LFS 或独立归档，并同步 `release.json` 中的哈希。
- **上游流程**：静态修图、人物分割、指定角色替换等上游阶段仍由各自脚本和文档管理。若要让它们也进入统一工作流，应按同样方式为它们补发布定义和输入/输出。
