# 夕照回廊 V0.5 · 远手比例和透视

[本地对照页](../05_render/preview/shot03_gallery_v05/review.html)　[半速看手部](../05_render/preview/shot03_gallery_v05/hand_half_speed.mp4)　[第三幕 10 秒](../05_render/preview/shot03_gallery_v05/gallery_v05.mp4)　[三幕循环 26 秒](../05_render/preview/shot03_gallery_v05/loop_v05.mp4)　[4K 静帧](../05_render/preview/shot03_gallery_v05/key/f0674.png)　[Blender 工程](../04_blender/scenes/shot03_grip_v05.blend)

V0.4 沿用失焦手腕的旧边界，四根手指显得细长，腕部过窄。本次将掌心位置、前景肘部和镜头作为固定参照，重新设计手背至前臂的体积。脸旁的近手可用于对比远近关系。

![左为 V0.4，右为 V0.5，同一时刻的两手关系](../05_render/preview/shot03_gallery_v05/proportion_compare.png)

## 提示词如何改变画面

- [先写提示词](../03_diffusion/shot03_hand_v05/prompts.md)，给 GPT 内置 ImageGen 同时提供旧版局部和完整镜头。要求从斜侧面看见短一些的指段、前后错开的指节、向后收的小指，以及手背连续的大块受光。原片失焦，具体手势依照画面补绘。
- 对[生成素材](../03_diffusion/shot03_hand_v05/repair.png)做 SAM 2.1 分割，精修轮廓并清理边缘混入的红色。保留[独立透明手部](../02_processed/shot03_hand_v05/isolated_skin.png)、[灰度蒙版](../02_processed/shot03_hand_v05/isolated_skin_alpha.png)和[回贴图层与坐标](../02_processed/shot03_hand_v05/layers.json)。
- 用 OpenCV 将手掌、腕部和前臂分别配准。手腕允许拓宽，前臂渐变到原肘部，修正重绘素材偏亮的红光。用第 674 帧相机逆投影至 [8256 × 5504 人物贴图](../02_processed/shot03_hand_v05/portrait_v05.png)，其他镜头位置沿用现有人物网格和灯光。未调用本地扩散模型。
- 画面仍采用 2.5D 人物。手指的纵深通过透视缩短、轮廓、遮挡和阴影表现。若以后大幅绕到人物侧后方，须另行制作不可见部分。

## 比例检查

[第 674 帧局部对照](../05_render/preview/shot03_gallery_v05/hand_compare.png)与[截面测量记录](../02_processed/shot03_hand_v05/proportions.json)使用相同的 4K 相机。下表为手部蒙版在选定截面上的投影宽度。掌部取靠近指节的纵向截面，手腕和前臂沿各自走向的垂线测量。数字只描述该帧的画面变化。

| 取样位置 | V0.4 | V0.5 | 增幅 |
| --- | ---: | ---: | ---: |
| 掌部 | 119.5 px | 162.9 px | 36.3% |
| 手腕 | 63.2 px | 88.1 px | 39.4% |
| 前臂 | 76.6 px | 99.0 px | 29.2% |

预览页可在双手比例和掌腕特写之间切换。推荐先看双手同框，再用半速对照检查第 592 帧入镜、第 674 帧回眸和第 732 帧过柱前的遮挡。

## 工程

[贴图配准](../scripts/register_hand_v05.py)　[Blender 相机和场景](../scripts/shot03_grip_v05.py)　[图层导出](../scripts/grip_layers_v05.py)　[比例测量](../scripts/measure_hand_v05.py)　[合成和运动检查](../scripts/verify_grip_v05.py)　[视频导出](../scripts/encode_grip_v05.py)　[半速复核](../scripts/grip_review_v05.py)　[工程回读](../scripts/audit_grip_v05.py)

[打包检查](../05_render/preview/shot03_gallery_v05/scene_check.json)验证工程内人物贴图与文件哈希一致，三个贴图节点共用同一张图。保留[原版工程和历史记录](shot03-gallery-v04.md)。[新贴图和原片的核对记录](../02_processed/shot03_hand_v05/registration.json)包含改动范围、原片校验值和肤色补偿系数。

## 输出复核

- [逐帧检查](../02_processed/shot03_hand_v05/composite_checks.json)覆盖第 555–745 帧。编码前第 571–736 帧有局部变化，跟踪范围外最大差值为 0。其余帧沿用 V0.4。压缩视频可能有细微编码差异。
- [十二帧抽查](../05_render/preview/shot03_gallery_v05/motion_contact.png)中未发现明显的轮廓跳变或穿插。监测点在第 635–711 帧的相邻帧相对位移最大约 0.013 像素，按 720p 计算。过柱时保留原有遮挡与转焦。
- [三幕循环和单幕](../05_render/preview/shot03_gallery_v05/checks.json)均为 1280 × 720、30 fps 的 H.264 视频，分别 780 帧和 300 帧。[半速对照](../05_render/preview/shot03_gallery_v05/review_checks.json)为 1280 × 640、340 帧。已测试三个定位按钮和两种静帧对比视图。4K 输出为第 674 帧静帧。未实测 Wallpaper Engine 资源占用。
