# 第一镜 v03 · 单叶转场

[9.8 秒预览](../05_render/preview/shot01_leaves/shot01_maple_v03.mp4)　[3.8 秒转场](../05_render/preview/shot01_leaves/maple_transition.mp4)　[可编辑工程](../04_blender/scenes/shot01_maple_v03.blend)　[验收记录](../05_render/preview/shot01_leaves/checks.json)

- 第 1–240 帧沿用 v02 的摄影机、人物与石灯，重做落叶。108 片普通枫叶分批入镜，分为林间 55、人物前方 42、近镜 11。人物前方含 9 条专门经过肩、袖和手臂的路径。控制组为 08a、08b、08c。路径检查按网格在镜头内的投影包围框与眼部参考区域相交与否进行，未发现普通叶片与眼部重叠。
- 第一片主叶从右上落下，普通叶群随后退出。第 208–240 帧只保留一片动态枫叶。09 组使用固定 16 cm 的曲面叶，镜头跟焦，从人物切至叶脉。叶片距镜头约 2.4 cm 时切换，之后从下方飘出。第 240、241 帧单叶独立渲染的平均 Alpha 均超过 254.99 / 255。
- 第 241–294 帧是举手照的 1.8 秒试接，使用校直去雾_去手环.jpg 的原尺寸 RGB 和新蒙版，延用同一场景，并安排了另外 10 片叶子陆续入画。10 组为第二镜的临时人物网格。两张照片在遮挡下切换可见性。正式第二镜和循环未制作。
- 预览 960 × 540、30 fps，带运动模糊和景深，暗处及大幅虚化处仍有采样噪点。第 152 帧一个像素 Alpha 偏低，重渲后 294 帧均不透明。原尺寸人物层与 v02 保留。

## 复现

从 E:/changzhao 运行。脚本重建同名 v03 和本轮预览，如有手工修改先另存。

```powershell
pwsh -NoProfile -File scripts/shot02_test_matte.ps1
$b='E:/blender/blender.exe'
$scene='04_blender/scenes/shot01_maple_v03.blend'
& $b -b 04_blender/scenes/shot01_space_v02.blend -t 6 --python-exit-code 1 -P scripts/build_shot01_maple.py
& $b -b $scene -t 6 --python-exit-code 1 -P scripts/check_shot01_maple.py
& $b -b $scene -t 6 --python-exit-code 1 -P scripts/render_shot01_maple.py -- isolate 960 24 238 239 240 241 242 243
& $b -b $scene -t 6 --python-exit-code 1 -P scripts/render_shot01_maple.py -- clip 960 36 1 294
& $b -b $scene -t 6 --python-exit-code 1 -P scripts/render_shot01_maple.py -- clip 960 48 152 152
.\.venv-wallpaper\Scripts\python.exe scripts/encode_shot01_maple.py
```

## 内置 ImageGen 透明叶片贴图

[acer_v03.png](../04_blender/assets/shot01/acer_v03.png)

Single photographic texture asset for a 3D scene: ONE beautiful real Japanese red maple leaf, Acer palmatum, seen flat straight overhead, the entire leaf centered and isolated on true TRANSPARENT background. Square format. Broad gracefully divided seven pointed lobes, central lobe pointing straight up at twelve o'clock, widest lobes spreading out, short slim petiole pointing DOWN. Wide solid uninterrupted blade at the center where veins meet. Fine delicate serrations along the margins, subtle irregular natural asymmetry. Full shape including tips fits inside the image with 5% margin. Light shining through from behind, luminous rich crimson vermilion with tiny amber and russet variation towards edges, shades of wine red, clear fine branching veins, subtle real surface texture, a few pinhead rain beads. Even natural backlighting. Botanical macro photo for a premium movie asset. No border, no ground, no other leaves, no ghost edges or drop shadows, no glow, no text.
