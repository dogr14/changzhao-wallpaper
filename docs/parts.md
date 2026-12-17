# 场照修图 v0.2 · 按部位选区、液化与调色

用户说出部位和调整目标，Agent 运行 `parts` 生成选区，核对叠图后写一份小型参数文件。选区只计算一次，之后可反复试色、微调轮廓和重放。支持单人 JPEG、RGB PNG 和带透明度的 RGBA PNG。环境安装及基础命令见[修图指南](retouch.md)，开发目标见[原始提示词](../prompts/parts_v02.md)。

## 直接交给 Agent

> $changzhao-retouch 处理 DSC_2709.png。选中脸、人物右手食指和腰部，给我看三处选区。脸稍微提亮，保护眼妆和嘴唇。食指沿自身方向收窄 4%，腰部只调衣料颜色，避开手臂和宝石。先给对比图。

侧别按人物自身左右。若用户说“画面右侧”，在叠图里核对位置。人数较多时，用下方的框选方案指定目标。

## 跑通一次

在 `E:\changzhao\cv-retouch` 运行。每次选择新的输出目录。程序成功返回单行 JSON，失败时读取 error 并停止当前步骤。

```powershell
$py = '.\.venv\Scripts\python.exe'
$src = '导出_PNG\DSC_2709.png'
$id = 'parts-' + (Get-Date -Format yyyyMMdd-HHmmss)
$a = "01_analysis/$id"
$b = "02_processed/$id"
& $py scripts/retouch.py parts --input $src --select face right_index waist --out $a
if ($LASTEXITCODE) { throw 'parts failed' }
```

| 输入标识 | 对应目标 | 定位方式 |
| --- | --- | --- |
| face | 面部 | 下颌、鼻部关键点和局部 SAM |
| waist | 可见腰腹及腰部衣料 | 肩髋确定腰带范围，人体分割与前臂位置约束遮挡 |
| left_thumb、right_thumb | 拇指 | 各指四个关节引导局部 SAM |
| left_index、right_index | 食指 | 同上 |
| left_middle、right_middle | 中指 | 同上 |
| left_ring、right_ring | 无名指 | 同上 |
| left_little、right_little | 小指 | 同上 |
| 自定名称，如 cuff | 袖口、饰品等 | --plan 指定 box 和可选提示点 |

先看 `overlay.jpg`，再查看 `detail_部位名.jpg`。逐项核对手指末端、相邻手指、眼妆、腰饰与袖口。每张 `mask_部位名.png` 对齐缩略图。实际配方 `v00.json` 内嵌每个局部裁片的 256×256 位图、原图坐标和轴向，绑定输入哈希。Agent 只需读取小文件 `edits.json` 及必要的 `report.json` 字段。报告中的 confidence 是关键点响应值，iou_scores 是模型预测值，均需配合叠图判断。

把下列示例保存到分析目录下的 `trial.json`。坐标仅适用于 DSC_2709，实际选区和参数见本机 [三部位示例](../cv-retouch/01_analysis/parts-demo/demo-edits.json)。处理新照片时重新定位。

```json
{
  "face": {
    "color": {"ev": 0.14, "warmth": -5},
    "opacity": 0.7, "feather": 0.008,
    "protect": [
      [[0.546,0.303],[0.663,0.297],[0.670,0.341],[0.540,0.341]],
      [[0.566,0.381],[0.631,0.383],[0.630,0.407],[0.566,0.405]]
    ]
  },
  "right_index": {
    "width": -4,
    "moves": [{"start":[0.609,0.487],"end":[0.609,0.488],"radius":0.015}],
    "color": {"ev": 0.12, "saturation": -6}
  },
  "waist": {
    "color": {"saturation": 10}, "feather": 0.012,
    "protect": [[[0.495,0.636],[0.596,0.637],[0.59,0.755],[0.523,0.758],[0.504,0.728]]]
  }
}
```

```powershell
& $py scripts/retouch.py preview --input $src --recipe "$a/v00.json" --edits "$a/trial.json" --debug --crop 2810,3910,890,440 --out "$b/test01"
if ($LASTEXITCODE) { throw 'preview failed' }
# 通过对照检查后，直接重放预览保存的完整配方
& $py scripts/retouch.py export --input $src --recipe "$b/test01/recipe.json" --out "$b/final01"
```

`--edits` 整体替换配方的 edits 字段。每次提供本轮全部要生效的部位。留空对象或省略某部位即可关闭该处效果。预览输出 `before_after.jpg` 左原右改，`debug.png` 显示参考网格和有效选区。`--crop` 可选，参数依次为方向校正后原图的 x、y、宽、高，单位像素。导出目录中的 retouched.png 为全尺寸成片。配方独立保存，从原片重新渲染时可直接传给 preview 或 export。

## 参数

| 每个部位的字段 | 范围与行为 |
| --- | --- |
| enabled | 默认 true。false 关闭该部位所有操作 |
| width、length | −12 到 +12，单位为百分比，默认 0。负数收窄或缩短，正数放宽或拉长。按选区包围盒中心缩放。过渡带和锁定处的实际位移会减小 |
| angle | 覆盖自动宽度轴，单位度，−180 到 180。0 为水平向右，正值顺时针。长度轴与其垂直。横向手指通常接近 ±90 |
| moves | 液化推移列表。每笔 start、end 为整张图的归一化坐标，radius 为短边比例，最大位移为半径的 15%。在局部缩放后依次推移 |
| color | 可只写目标字段。ev 为 −3 至 3。warmth、tint、contrast、highlights、shadows、saturation 为 −100 至 100 |
| opacity | 0 到 1，默认 1。只控制局部调色混合量 |
| feather | 0 到 0.1，默认 0.002。按短边比例对调色边缘向内羽化。细指建议小于指宽的一半 |
| protect | 多边形列表，在当前部位同时固定几何与颜色。多个部位共同锁定时用配方的 warp.protect |
| exclude | 多边形列表，仅从当前部位的颜色处理剔除。几何仍随轮廓移动 |

坐标基于 EXIF 校正后的整图。source.jpg 上的点按 [x/(宽−1), y/(高−1)] 转换。每个多边形至少三个不同顶点，末尾省略重复起点。单个部位的 protect 对其他部位独立。形变使用轮廓外的有限过渡带，紧贴手指的首饰或背景直线需要单独保护。出现折叠、出界或邻近区域拉扯，先减小位移或缩放，再调整保护范围。

## 修正选区

在原 plan.json 基础上编辑需要重选的部位，另存为 refined.json。下例同时使用自动脸部、精确食指框和腰部约束区。执行 `& $py scripts/retouch.py parts --input $src --plan "$a/refined.json" --out "$a/refined"`。可组合 --select，重名项目以 plan 为准。

```json
{
  "face": {},
  "right_index": {
    "box":[0.525,0.480,0.665,0.525],
    "points":[[0.606,0.499]], "negative":[[0.625,0.538]], "angle":79
  },
  "waist": {
    "include":[[[0.45,0.66],[0.654,0.66],[0.54,0.764],[0.45,0.761]]]
  }
}
```

- box 为左、上、右、下，硬限制最终范围。指定框时由 Agent 给出定位与角度，默认角度 0。未提供框时由 RTMPose 估计。自定义名称仅用字母、数字、汉字、下划线或连字符。
- method 默认腰部为 torso，其余为 sam。torso 使用人体类别和腰带范围。面向特定衣料可设 method 为 sam，提供紧框和正点。points、negative、candidate 只供 sam 使用，点要落在局部裁片内。candidate 可选 0、1、2。
- include 与预测蒙版取交集，exclude 从选区扣除。此处的 exclude 影响选区本身，edits 中的 exclude 只影响颜色。若需真正固定轮廓周围的像素，使用 protect。
- 如果手指相叠、人物转身、躯干被遮挡，优先缩小到可见区域。用局部叠图决定是否可用。整张照片的腰部位置由肩髋比例估计，遮挡处的真实轮廓无法从单图恢复。
- `broad finger mask` 表示选区主轴的短长标准差比超过 0.4，`finger mask disagrees` 表示正负点与蒙版冲突。弯指也可能触发提醒。DSC_2692 中的相叠手指需要用 include 限定单指边界。从 detail 图取点时，先换算到局部 0–1 坐标 (u,v)，再按 report.json 的 regions 对应部位 crop=[左,上,右,下] 映射为 [左+u×(右−左), 上+v×(下−上)]。写入 --plan 后复核。手指间的共享边界可在 edits.protect 里锁定。

## 维护与验证

- [定位和分割](../cv-retouch/scripts/parts_gpu.py) 使用 RTMPose-s WholeBody 133 的 RGB 256×192 FP32 版本。下载 rtmpose-s-256x192-fp32.onnx 后在 models 下命名为 pose.onnx，保留 LICENSE-RTMPose.txt。SHA-256 见 POSE_SHA。[权重和来源](https://huggingface.co/RabbitDaisuke/RTMPose-Wholebody-onnx)
- 手指等紧框从原尺寸裁片取样，SAM 输入为 1024×1024。脸、腰和单指的语义粒度不同。腰部属于基于姿态和人体解析的估计区。模型推理只用 GPU，DirectML 禁止回退，默认 RTX 2060。report.json 的 segmentation.pose、human_parsing、regions 下的 inference 记录实际执行提供程序。命令行 --gpu 可按设备名称切换。
- [部位编辑](../cv-retouch/scripts/part_edits.py) 在 CPU 上计算裁片坐标、保护权重和区域调色。[主流程](../cv-retouch/scripts/retouch_core.py) 按 parts 的生成顺序组合缩放与推移，随后施加全局 moves，逆向求采样坐标并一次采样。区域颜色随像素同步移动，重叠区按 parts 顺序叠加。之后执行原有磨皮、全局调色。全局调色仍作用于锁定区。
- 旧版配方使用原字段。部位配方仍为 version 1，额外包含 parts 与 edits。调整已有选区无需模型推理。保留原片及最终 recipe.json 即可重放。修改接口后执行 `& .\.venv\Scripts\python.exe -m unittest discover -s tests -v`，再检查现场 GPU 报告和局部叠图。
- DSC_2709 上三部位定位和分割用时约 9 秒，进程峰值约 879 MiB。5504×8256 RGBA 完整示例导出约 11.4 秒，进程峰值约 560 MiB。这些是本机工作集数据，显存单独计量。导出后以 890×440 食指区域复算，解码像素一致。
