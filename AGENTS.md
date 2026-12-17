# Agent 工作约定

本文件约束在本工作区继续制作、修改或交付壁纸的 AI/工程协作者。

## 开始前读取

1. [README.md](README.md) 顶部的当前版本和交付入口。
2. [docs/workflow.md](docs/workflow.md)。
3. 当前发布定义 [workflow.yaml](workflow.yaml) 和对应的 `workflow/releases/<当前版本>.yaml`。
4. [logs/state.md](logs/state.md)、`logs/workflow/<当前版本>/state.json`、必要时 `logs/workflow/<当前版本>/runs/` 下最后一次日志。
5. 要改动的脚本和相关版本的制作记录。

## 不可破坏的约定

- **原片与历史版本只读。** 不修改 `sucai/`；不覆盖已发布的 `05_render/preview/two_act_loop_vNN/`、旧版工程或旧版 Web 包。新一版使用新的版本号、场景名和输出目录。
- **产物不手改。** 渲染帧、MP4、WebM、ZIP、`release.json`、工作流状态由脚本或 `wf` 生成。修正问题应改源工程、源素材或脚本后重新运行阶段，不能直接编辑最终产物或伪造状态。
- **人物身份优先。** 面部、五官、发型与服装以原片或用户指定版本为准；不用生成模型重画人物主体。确需局部生成时，保留输入、提示词、蒙版、模型名与参数。
- **区分证据和推断。** “输出存在”“阶段通过”“校验通过”“Wallpaper Engine 实测”是不同层级。没有日志、校验文件或实机记录时，不得写成已完成。
- **单入口运行。** 阶段执行、状态登记和校验优先通过 `wf.cmd`，不要绕过 `workflow/releases/*.yaml` 的顺序和检查单独运行一组临时命令。

## 常用操作

```powershell
.\wf.cmd doctor
.\wf.cmd status
.\wf.cmd run all --dry-run
.\wf.cmd run <stage>
.\wf.cmd verify
.\.venv-wallpaper\Scripts\python.exe -m unittest discover -s tests -v
```

- `--force` 只强制明确点名的阶段；`run all --force` 会重渲全部阶段，耗时很长，先确认确有必要。
- `adopt` 仅用于登记已经存在且经过校验的旧产物，不执行命令。不要用它掩盖缺失或未校验的输出。
- 运行前先看 `status`；如果阶段 `stale`，先确认哪个输入变了。不要把 `stale` 直接改成 `ok`。
- 修改了阶段脚本、命令、参数、输入素材或环境版本后，相应阶段需要重跑；必要时对新产物重跑 `verify` 并更新文档。

## 迭代与交接

- 新版本从复制上一版的发布定义开始：复制 `workflow/releases/v06.yaml` 为 `vNN.yaml`，更新 `id`、脚本、路径、输入输出和文档；再把 `workflow.yaml` 的 `project.active_release` 改为 `vNN`。
- 历史版本保留在原目录和原发布定义中，不删除、不重写。
- 交付前更新：
  - 对应版本的 `docs/two-act-loop-vNN.md`（或实际名称）；
  - `README.md` 顶部“当前版本”行；
  - `logs/state.md` 顶部状态；
  - 阶段定义、输入清单和 `prerequisites`；
  - 通过 `wf verify` 生成新的 `release.json`。
- 记录必须包括：输入、脚本/参数、输出路径、实际执行的校验、剩余风险。未做的检查（尤其是 Wallpaper Engine 实机）明确标为待验证。

## 环境边界

- `E:/blender/blender.exe` 内的 Python 只运行 `bpy` 场景、渲染和工程检查脚本；不要用外部 Python 虚拟环境直接导入 `bpy`。
- `.venv-wallpaper` 用于工作流、FFmpeg 封装、Pillow/PyYAML 和 Web 打包；`cv-retouch/.venv` 用于 NumPy/OpenCV/ONNX Runtime DirectML 图像处理。不要把两个环境的包混装。
- 体积火焰等外部素材是相对路径依赖；移动或复制工程时保留 `04_blender/assets/shot02_fire/camp` 等目录结构，并更新阶段输入。
- Wallpaper Engine 的导入、桌面显示、真实循环和 GPU/显存占用属于人工验收门。没有该软件或没有记录时，不把发布标记为已实机验证。

## 校验门槛

1. `wf.cmd doctor` 无失败项。
2. 目标阶段的 `run` 成功，输出清单齐全；`status` 为 `ok`。
3. `wf.cmd verify` 通过，`release.json` 写入最新交付物哈希与视频元数据。
4. `python -m unittest discover -s tests -v` 通过。
5. 版本记录、README 和 `logs/state.md` 已同步；人工验收项有明确状态。
