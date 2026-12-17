# 场照 CV 修图 v0.2

日常精修从 [v0.3 场照精修与低 Token 调用](studio.md) 开始。本页记录基础命令、环境安装与 Skill 维护。

脸、左右手的单指、腰部及其他独立物件可通过 `parts` 一次生成多个选区，再用 `--edits` 分别控制宽度、长度、液化与颜色。参阅[部位修图指南](parts.md)。

[返回项目](../README.md) · [Skill 源文件](../cv-retouch/skills/changzhao-retouch/SKILL.md) · [配方模板](../cv-retouch/config/retouch.default.json) · [自动化测试](../cv-retouch/tests/test_retouch.py)

供 Agent 本地处理单张照片。支持 Windows 中文路径。人像语义分割使用 GPU，原有的编解码、预览和 CV 处理使用 CPU。

## Meta SAM 2.1 分割万物

已安装 [Meta SAM 2.1 Hiera Tiny](https://github.com/facebookresearch/sam2) 的 [ONNX Community 导出版](https://huggingface.co/onnx-community/sam2.1-hiera-tiny-ONNX)，Apache-2.0。针对 RTX 2060 的 6 GB 显存选择 Tiny，单张图片按点或框分割一个目标。先用 inspect 定位，再运行下例选取 DSC_2692 的面部。

```powershell
& .\.venv\Scripts\python.exe scripts/retouch.py sam --input 导出_PNG/DSC_2692.png --point 0.63 0.29 --box 0.54 0.23 0.71 0.35 --out 01_analysis/sam-demo
```

坐标均为 0–1，左上为原点。--box 按左、上、右、下填写。--point 指定前景，--negative 标记排除位置，两者均可重复。至少提供一个框或正点。默认选择三个候选中预测 IoU 最高的一张，--candidate 0、1、2 可手选。检查 overlay.jpg，尤其注意相近颜色区域。mask.png 为 256×256 二值掩码，叠图按连续预测值放大，仅作预览。v00.json 自带二值选区，可在皮肤目标上调节磨皮参数。其他物体可直接使用 mask.png。全图类别标注使用下方 segment 命令。

两阶段分别在 report.json 的 segmentation.encoder 和 decoder 记录 DirectML 设备及事件数。模型推理只允许 GPU。读写、图像缩放、归一化、候选挑选、掩码整理及原有修图操作使用 CPU。输入缩放为 1024×1024。模型目录包含 vision_encoder.onnx、prompt_encoder_mask_decoder.onnx 及各自的 .onnx_data 文件。scripts/sam_gpu.py 校验四个文件的 SHA-256，并在内存中将该版本解码器的八处固定条带 ScatterND 写入改为等价的 Where 广播选择，纯点提示时跳过框嵌入。更换模型需重新验证计算图与设备分配。

## GPU 人像分割

在 cv-retouch 目录运行以下命令，输出目录选新名字。segment 包含 inspect 的输出。

```powershell
& .\.venv\Scripts\python.exe scripts/retouch.py segment --input 导出_PNG/DSC_2692.png --target both --out 01_analysis/seg-demo
```

默认 --gpu "RTX 2060" 按 DXGI 名称匹配，可指定其他硬件 GPU 的唯一名称。DirectML 运行模型及 ArgMax，禁用 CPU 节点回退与运行时重试，检查 profile 中的执行提供程序。report.json 的 segmentation 记录设备、模型哈希与 GPU 执行事件数。DirectML 可把多个节点融合成单个事件。选择错误、模型校验失败或 GPU 不可用时退出。

labels.png 为 256×256 类别索引，0 至 5 分别为背景、头发、身体皮肤、面部、服装和饰品。overlay.jpg 中依次为暗色、紫、橙、绿、蓝、粉。skin.png 为 --target face（默认）、body 或 both 选出的二值蒙版。v00.json 的 skin.semantic_mask 为按行打包的 Base64 位图，沿用预览与导出命令可复用。强度默认 0。模型选区与非空 include 取交集，再扣除 exclude。对眼妆、嘴唇、假发、饰品和透明边缘做局部复核。仅当没有 semantic_mask 时，空 include 才会跳过磨皮。

模型为 Google MediaPipe Selfie Multiclass 的 [senty-au ONNX 转换版](https://huggingface.co/senty-au/selfie_multiclass_256x256-ONNX)，© Google LLC，Apache-2.0。文件位于 cv-retouch/models/selfie.onnx，下载时从模型库取 onnx/model.onnx。scripts/segment_gpu.py 校验发布的 SHA-256。依赖见 requirements.txt。

## 让 Agent 直接操作

在此项目的 Codex 会话中使用以下请求。把文件名和目标换成实际需求。

> $changzhao-retouch 处理 导出_PNG/DSC_2692.png。略微提亮中间调，轻度平滑脸颊，保留眼妆、发丝和透明背景。不要改变体型。导出全尺寸 PNG 和对照图。

也可只要预览，指定在导出前停下。已打开的会话如果尚未发现新 Skill，可直接让 Agent 读取工作区下的 cv-retouch/skills/changzhao-retouch/SKILL.md。

## 命令行复现

从工作区进入 cv-retouch 子目录后运行。当前机器已有 .venv。迁移环境时用 Python 3.12 创建虚拟环境，再执行安装。部分机器的 py 启动器无法解析 3.12，改用解释器完整路径。

```powershell
# 仅首次安装时运行。本机的 Python 3.12 路径如下。
$base = "$env:APPDATA\uv\python\cpython-3.12.16-windows-x86_64-none\python.exe"
& $base -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

下面的示例只增加 0.15 EV。每次使用新任务名。每条命令检查返回值，失败时先修复错误。

```powershell
$py = '.\.venv\Scripts\python.exe'
$src = '导出_PNG\DSC_2692.png'
$id = 'demo-' + (Get-Date -Format yyyyMMdd-HHmmss)
$a = "01_analysis/$id"
$b = "02_processed/$id"
& $py scripts/retouch.py inspect --input $src --out $a
if ($LASTEXITCODE) { throw 'inspect failed' }
$r = Get-Content "$a/v00.json" -Raw -Encoding utf8 | ConvertFrom-Json
$r.color.ev = 0.15
$r | ConvertTo-Json -Depth 12 | Set-Content "$a/v01.json" -Encoding utf8
& $py scripts/retouch.py preview --input $src --recipe "$a/v01.json" --out "$b/test01"
if ($LASTEXITCODE) { throw 'preview failed' }
# 检查 test01/before_after.jpg 与 report.json 后再导出
& $py scripts/retouch.py export --input $src --recipe "$b/test01/recipe.json" --out "$b/final01"
```

| 命令 | 输出 | 注意事项 |
| --- | --- | --- |
| inspect | source.jpg、v00.json、report.json | 方向校正后，长边最多 1280 px |
| preview | before_after.jpg、recipe.json、report.json | 左原右改；可选 --debug 输出 debug.png，青色网格、绿色皮肤选区、红色保护区 |
| preview --crop 1200,900,512,512 | 额外生成 crop.jpg | 原图左上角 x、y、宽、高。需额外解码全图。对照为 JPEG，像素级验证使用导出 PNG |
| export | retouched.png、recipe.json、report.json | 从原片计算，原尺寸、嵌入 sRGB，保留 RGBA 透明背景 |

每次命令完成后退出。标准输出为单行 JSON，成功返回 ok、out、seconds、peak_mib、warnings。失败时返回 ok=false、error、type 和非零退出码。已有输出目录不能覆盖。若磁盘写入中断，检查不完整目录并换新目录重试。仅把成功返回并存在 report.json 的结果当作完成。

## JSON 配方

始终由 inspect 生成 v00.json。模板中空白 source 不能直接用于处理。保留 version、source.sha256、width、height，另存为 v01.json 等版本。未知字段、非有限值、原片不匹配和非法选区会被拒绝。所有开关默认关闭。

| 字段 | 合法值和作用 |
| --- | --- |
| color.ev | −3 到 3，在线性 RGB 中乘 2 的 EV 次方 |
| color.warmth、tint | −100 到 100，正值分别偏暖、偏洋红，属于相对增益 |
| color.contrast、highlights、shadows、saturation | −100 到 100，零中性。对比度以线性亮度 0.18 为支点，高光与阴影使用连续权重 |
| warp.moves | 按顺序执行的局部推移，空数组关闭。每笔包含 start、end、radius |
| warp.protect | 固定保护多边形列表，禁止推移和磨皮，全图调色仍生效 |
| skin.include、exclude | 原图上的皮肤多边形列表与扣除区域。空 include 时使用可选的 semantic_mask。选区随形变移动 |
| skin.strength、texture | 0 到 1，分别控制平滑混合与高频细节回添。优先从 0.25 和 0.6 试起 |
| skin.radius、feather | 短边比例。半径大于 0 且至多 1，羽化为 0 到 1。按处理尺寸换算后滤波半径限制 1–15 px，羽化最多 128 px |

下例仅展示局部字段格式。将对应字段写入包含 source 和 color 的完整配方。任何坐标均需根据实际照片重选。

```json
{
  "warp": {
    "moves": [{"start":[0.50,0.50],"end":[0.507,0.50],"radius":0.08}],
    "protect": [[[0.1,0.1],[0.2,0.1],[0.2,0.2],[0.1,0.2]]]
  },
  "skin": {
    "include": [[[0.40,0.40],[0.60,0.40],[0.60,0.60],[0.40,0.60]]],
    "exclude": [],
    "strength":0.25,"texture":0.6,"radius":0.003,"feather":0.002
  }
}
```

- 照片先按 EXIF 转正。左上为 (0,0)，右下为 (1,1)。在 source.jpg 上测量，像素 x 除以宽减一、y 除以高减一。半径除以短边。多边形至少三个非共线顶点，不自交、不重复首点。
- 推移的起点和终点位于该笔操作前的画面。以像素计算位移，最多为半径的 15%。遇到越界或保护区附近的折叠，减小位移、调整半径或删除该笔。紧邻复杂背景时先核对直线与边缘。
- 预览以灰底显示透明 PNG。低分辨率的滤波半径和蒙版取整与成片有差异。检查皮肤时使用原尺寸裁片。透明附近自动停用磨皮，防止隐形像素污染边缘。
- 报告中的 luma_p01_p50_p99 为 8 位亮度分位数，any_channel_black/white 为至少一个颜色通道达到 0/255 的可见像素比例。完全透明像素不统计。检查调色前后变化，不能单用该比例判断曝光质量。

## 开发与验证

[retouch.py](../cv-retouch/scripts/retouch.py) 管理 CLI、文件哈希、EXIF、ICC、统计与写入。[retouch_core.py](../cv-retouch/scripts/retouch_core.py) 管理参数校验、坐标变换、蒙版、磨皮和调色。process 可能原地修改输入，做对照时提前复制所需区域。region 只保证指定区域输出完整，不用于整图导出。

1. 输入仅支持 8 位 RGB JPEG、RGB/RGBA PNG。拒绝 RAW、16 位、调色板、灰度、动画和隐式透明色。ICC 转换到 sRGB，缺失时报告假设。导出不复制原 EXIF、XMP 和 DPI。全关等同方向与色彩标准化后的像素。
2. 推移通过逆序组合映射、一次线性插值实现。透明图先在局部预乘 Alpha。OpenCV remap 要求长宽均小于 32767。皮肤蒙版取并集后扣除排除区，再同步推移并扣除保护区。亮度 0–255 做双边滤波，叠加高频残差，Sobel 边缘降权。
3. OpenCV 限两线程，关闭 OpenCL，常见数值库限一线程。调色按 512 行、局部操作按 512 像素块带边界处理。PNG 仍需全图解码，形变保留源图与结果，磨皮需要亮度与蒙版缓冲。内存随分辨率增长。不要同时运行多张大图。
4. 新增参数时更新模板、校验、算法、测试和本文。破坏兼容时增加配方版本并提供迁移方法。当前依赖锁定于 requirements.txt。

```powershell
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**实测记录**　Windows，Python 3.12.16，5504 × 8256 RGBA PNG。峰值为单独进程 psutil peak_wset，耗时取脚本报告，包含读写与统计，未含解释器启动。没有硬件上限保证。

| 任务 | 秒 | 峰值 MiB |
| --- | ---: | ---: |
| DSC_2692 原片分析 | 2.165 | 418.0 |
| DSC_2692 全关预览 | 2.285 | 418.0 |
| DSC_2692 全关导出 | 6.793 | 559.5 |
| 同尺寸合成网格，三个模块开启，调试预览 | 0.929 | 418.1 |
| 同一网格，三个模块开启，全尺寸导出 | 18.352 | 600.1 |

实拍全关导出与原图逐通道比对一致。合成网格验证执行与资源消耗。真实妆容、肤色和局部形变仍需逐图检查。测试覆盖曝光、区域隔离、推移方向与保护、透明边缘、分块接缝、裁片一致、错误输入、EXIF、中文路径与重复导出。

### 维护 Skill

仓库副本在 [skills/changzhao-retouch/SKILL.md](../cv-retouch/skills/changzhao-retouch/SKILL.md)。用户技能目录默认为 ~/.codex/skills，设置了 CODEX_HOME 时使用其 skills 子目录。Skill 依赖项目脚本，换机器需同时迁移项目。修改后检查用户副本是否有独立修改，再同步并校验。PyYAML 仅供 Skill 校验使用。

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$HOME\.codex" }
$dest = "$homeDir\skills\changzhao-retouch"
$validate = "$homeDir\skills\.system\skill-creator\scripts\quick_validate.py"
& .\.venv\Scripts\python.exe -X utf8 $validate skills/changzhao-retouch
if ($LASTEXITCODE) { throw 'skill validation failed' }
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -LiteralPath skills/changzhao-retouch/SKILL.md -Destination $dest
& .\.venv\Scripts\python.exe -X utf8 $validate $dest
```

算法参考 [scikit-image 值域处理](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/exposure/exposure.py)、[Image Toolkit 局部推移](https://github.com/quick-open/image-toolkit/blob/main/imgtoolkit/effects_advanced.py) 和 [BeautyCamera 滤波](https://github.com/PerpetualSmile/BeautyCamera/blob/master/main.py)。本项目独立实现，无需安装这些仓库。
