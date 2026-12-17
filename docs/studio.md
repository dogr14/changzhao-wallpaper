# v0.3 场照精修与低 Token 调用

在 cv-retouch 目录运行。已安装环境复用 .venv，首次安装参照[基础指南](retouch.md)。典型任务只需看一行结果和两张图。

## 一次完成

```powershell
$py = '.\.venv\Scripts\python.exe'
$src = '导出_PNG/DSC_2692.png'
$out = '02_processed/' + (Get-Date -Format yyyyMMdd-HHmmss)
& $py scripts/studio.py --input $src --select face right_hand left_hand --out $out
```

默认 full 直接交付。只分析时加 `--stage analyze`。只看对照时用 `--stage preview`，按原尺寸运算，省去成片编码。每次使用新目录。程序先写临时目录，成功后一次发布。多图按张串行处理。

| 文件 | 用法 |
| --- | --- |
| analysis.jpg | 新选区时生成。查看原图、叠图、各部位放大图。核对两手、头发、首饰、衣袖和背景 |
| review.png | 左原右改。每个部位同时看整体和右侧 1:1 原尺寸裁片。查看时放大到 100% |
| retouched.png | 原图尺寸，输入有透明度时保留 RGBA，形变处 Alpha 随轮廓移动 |
| portrait.jpg | 同尺寸浅底成片，质量 97，4:4:4。RGB 输入直接导出 |
| recipe.json、mask_*.png、landmarks.json | 一起保存，配方按 SHA-256 校验原片和各个依赖文件。关键点只在自动定位脸部时产生 |
| report.json、plan.json | 按需读取。报告含设备、缓存、区域、裁片坐标、剪切比例、耗时、峰值工作集。plan 只用于更改选区 |

## 参数与重放

Agent 根据意图写一个小文件，如 trial.json。未提及的部位沿用默认效果。只调整颜色时使用 `{"plan":{},"frequency":{}}`，可再加 color 字段。默认只选脸，自动整手为 left_hand 和 right_hand，左右按人物自身区分。腰部、手指与局部指定框用[部位指南](parts.md)。

```json
{
  "preset": "clear",
  "strength": 1,
  "frequency": {
    "face": {"low": 0.40, "high": 0.12},
    "left_hand": {"low": 0.25, "high": 0.06},
    "right_hand": {"low": 0.25, "high": 0.06}
  },
  "edits": {
    "face": {"width": -2},
    "right_hand": {"color": {"ev": 0.14, "saturation": -12}},
    "left_hand": {"color": {"ev": 0.22, "saturation": -10}}
  }
}
```

```powershell
& $py scripts/studio.py --input $src --recipe "$out/recipe.json" --settings trial.json --stage preview --out "$out-test"
# 验收后直接使用试调结果的配方
& $py scripts/studio.py --input $src --recipe "$out-test/recipe.json" --out "$out-final"
```

- preset 可选 clear 清透、warm 暖调、neutral 原色。--preset 优先于文件。strength 取 0–1，仅控制曲线混合。新任务默认 clear。neutral 新任务默认关闭磨皮。重放已有配方时，关闭磨皮请传 frequency 空对象。
- frequency 按部位设置。low 为低频均匀强度，high 为高频削弱量，范围 0–1。默认脸与手参数沿用 DSC_2692 的场照做法。自动定位脸部时用关键点避开眉、眼、鼻孔和唇，手动脸框用 edits.face.exclude 自行限定。按用户要求设置强度，审片不依据皮肤纹理指标回调。
- edits 和 frequency 分别整体覆盖同名配置，未写的字段沿用已保存配置。color、warp 按内部字段更新。全局 color、warp.moves、warp.protect 沿用[基础配方](retouch.md)。默认不开启形变。局部和全局液化合成一次逆映射，studio 使用双三次插值。局部高低频在形变前应用，随后执行原有局部及全局处理，最后应用预设。
- --select 和 plan 合并，重名时以 plan 为准。手指交叠、手部带入大腿等情况，用小文件 `{"plan":{"left_hand":{"box":[0.568,0.673,0.676,0.768],"points":[[0.63,0.729],[0.597,0.749]],"negative":[[0.608,0.707],[0.657,0.777]]}}}`，配合原来的 --select 重新定位。这组坐标仅适用于 DSC_2692。--recipe 复用已定选区，和重新定位互斥。
- 老版 v00.json、shape.json 或 recipe.json 可作为 studio 的基础配置。旧版输入默认沿用其磨皮设置，新增清透曲线。精确复现旧版应使用原命令。studio 的新配方由 studio.py 读取。旧版临时脚本里写死的局部坐标、提亮和锐化效果须单独核对。
- 全局曝光、预设、局部颜色与高低频参数分别生效。先看原尺寸裁片再调参。输出尺寸、空画面、配方与蒙版完整性自动检查。缩略图上任一通道黑白剪切比例增加超过一个百分点会提示，按实际风格判断是否调低参数。

## 缓存与调用成本

studio 默认 --cache masks。缓存目录 cache/原片哈希，按输入、模型版本信息、脚本、运行库、设备、裁片和提示变化分别复用 RTMPose、人体标签、SAM 候选。--cache features 另存 SAM 编码特征，适合多次微调同一裁片上的点，约 15 MiB/裁片。--cache off 跳过缓存读写。删除缓存只会使后续新定位重新推理，已保存配方依赖结果目录中的蒙版。缓存含照片分析数据，随项目本地保存。

单行结果中的 hits 是复用项数，runs 是本轮实际模型阶段数。一次 SAM 候选命中可节省编码和解码两个阶段。--recipe 重放直接读已保存的选区，hits 和 runs 都为 0。命中时报告中的设备记录指生成该项的设备。新推理仅用 GPU，默认 RTX 2060。读取、调色、形变、预览和保存使用 CPU。--gpu 可指定其他硬件 GPU。

实测 DSC_2692 的三部位同参数分析从 11.8 秒降至 3.9 秒。单独重选左手时其余三项复用。新审片两图共 200.4 万像素，上一轮 12 张约 702.4 万像素。像素量用于比较输入规模，实际 Token 需以服务计量为准。

## 继续开发

入口为 [studio.py](../cv-retouch/scripts/studio.py)，算法见 [portrait.py](../cv-retouch/scripts/portrait.py)，缓存见 [inference_cache.py](../cv-retouch/scripts/inference_cache.py)。推理复用 parts_gpu.py、sam_gpu.py、segment_gpu.py。环境若有变化先执行 `& $py -m pip check`。运行 `& $py -m unittest discover -s tests -v`，再实测新图、缓存命中与重放。比对解码像素，ICC 时间戳可能导致二进制文件哈希不同。Skill 修改后按[维护说明](retouch.md)同步。
