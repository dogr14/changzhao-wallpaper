---
name: changzhao-retouch
description: 用本地 GPU 分割和命令行修场照、人像 JPEG 或透明 PNG。适用于清透精修、高低频磨皮、脸和手指等分区调色液化、SAM 选区、成片对照、配方复用及继续开发这套工具。
---

# 场照修图

在含 scripts/studio.py 的项目根运行，通常为当前工作区的 cv-retouch 或 E:\changzhao\cv-retouch。模型推理只允许 GPU。保留原片，按用户指定范围处理。

## 常用命令

```powershell
$py = '.\.venv\Scripts\python.exe'
$src = '导出_PNG/DSC_2692.png'
$out = '02_processed/' + (Get-Date -Format yyyyMMdd-HHmmss)
& $py scripts/studio.py --input $src --out $out --select face right_hand left_hand
```

替换输入和目标部位。默认只选 face。上例输出清透版全尺寸 PNG、浅底 JPG、审片图及配方。只看选区加 --stage analyze，只看效果加 --stage preview。仅全图调色用 --settings 指向 {"plan":{}} 文件。纯分割任务按下方基础命令操作。

- 优先读单行结果、analysis.jpg 和 review.png。后者左原右改，每部位有全貌和 1:1 裁片。检查侧别、五官、手指粘连、饰品与遮挡。仅对异常区域追加检查。按用户要求交付成片和对照。
- 沿用场照质感，默认 face 低频 0.40、高频削弱 0.12。改色和形状用小 JSON，例如 `{"edits":{"face":{"width":-2},"right_hand":{"color":{"ev":0.1}}}}`。用 --settings 传文件。重调时将 --select 换成 --recipe 上轮结果/recipe.json，使用新输出目录。保留同目录的蒙版和关键点文件。重新定位才使用 plan。避免把整份配方、模型或日志读入对话。
- 只读相关文档。预设、覆盖规则、缓存和开发见 ../docs/studio.md。手指、腰部、局部推移、修正选区见 ../docs/parts.md。仅分割或基础调色用 scripts/retouch.py 的 parts、sam、segment 或 inspect，参数与安装见 ../docs/retouch.md。旧命令的配方交给原命令重放可保持旧版处理方式。
- 修改算法后运行 `& $py -m unittest discover -s tests -v` 并验证受影响的实际命令。
