# 夕照回廊 V0.4 · 远手修复

[打开本地对照页](../05_render/preview/shot03_gallery_v04/review.html) · [半速对照](../05_render/preview/shot03_gallery_v04/hand_half_speed.mp4) · [第三幕](../05_render/preview/shot03_gallery_v04/gallery_v04.mp4) · [三幕循环](../05_render/preview/shot03_gallery_v04/loop_v04.mp4) · [4K 原帧](../05_render/preview/shot03_gallery_v04/key/f0674.png) · [Blender 工程](../04_blender/scenes/shot03_grip_v04.blend)

第三幕远离镜头的手原本失焦，指缝和指节几乎不可辨。本次根据原来的轮廓与接触位置补绘这只手，保留一定的景深虚化。指节细节是重建结果。脸旁的手、表情、服装、运镜和前两幕沿用 V0.3。

![第 674 帧的两个 800 × 640 原比例局部，左为修复前，右为修复后](../05_render/preview/shot03_gallery_v04/hand_compare.png)

## 检查画面

在本地对照页选择半速对照，左侧为旧版，右侧为新版。两侧跟踪同一区域，第 571–740 帧每帧显示两次，共 11.33 秒。用三个定位按钮在任一版本中检查相同的镜头位置。

| 帧 | 检查位置 |
| --- | --- |
| 592 | 手进入画面时，观察指尖边缘和皮肤亮度 |
| 674 | 回眸停留时，放大比较指缝、腕部过渡和垂绳遮挡 |
| 732 | 过柱前，观察手与背景的相对运动及遮挡 |

[十二帧抽查](../05_render/preview/shot03_gallery_v04/motion_contact.png)中未见明显滑移、跳边或穿插。第三幕和三幕循环均为 1280 × 720、30 fps 的 H.264 预览，分别长 10 秒和 26 秒。4K 输出为第 674 帧静帧。尚未实测 Wallpaper Engine 占用。

## 素材和回贴

1. 在原 4K 帧取出 800 × 640 工作区，用 SAM 2.1 Hiera Tiny 标出[原来的手和腕部](../02_processed/shot03_hand_v04/sam_before/overlay.jpg)。用 GPT 内置 ImageGen 重绘该区域，保留[生成素材与提示词](../03_diffusion/shot03_hand_v04/prompts.md)。未调用本地扩散模型。
2. 对[重绘素材再次分割](../02_processed/shot03_hand_v04/sam_repair/overlay.jpg)，细修指尖轮廓和边缘色，保存[透明手部层](../02_processed/shot03_hand_v04/isolated_skin.png)与[灰度蒙版](../02_processed/shot03_hand_v04/isolated_skin_alpha.png)。仅提取皮肤区域。用 OpenCV 沿原腕部上下边缘校正位置、匹配肤色并羽化衔接。
3. 用第 674 帧的相机与人物网格把修复区域反投影到 [8256 × 5504 人物贴图](../02_processed/shot03_hand_v04/portrait_v04.png)，调整原先切入小指的透明边界。全镜头共用一张贴图，沿用原有网格变形、灯光和场景遮挡。修复随人物运动，不需要逐帧生成或实时运行分割模型。
4. [贴图空间手部层](../02_processed/shot03_hand_v04/registered_skin.png)含场景光照补偿，[两套图层坐标](../02_processed/shot03_hand_v04/layers.json)分别对应重绘素材和完整人物贴图。请在 Blender 中判断最终肤色。更换原片或手势后需重新分割和配准。

## 核验记录

- [贴图配准](../02_processed/shot03_hand_v04/registration.json)保留原尺寸和 ICC 配置，改变 246,835 个像素，限定区域外像素保持一致。
- [合成与运动检查](../02_processed/shot03_hand_v04/composite_checks.json)覆盖第 555–745 帧的局部重渲染。编码前实际变化出现在第 572–736 帧，跟踪范围外最大通道差为 0。其余 589 帧直接沿用 V0.3。压缩视频不作逐像素相同承诺。
- 第 575–737 帧间手背与道具跟踪点的相对位移每帧最大约 0.28 像素，停留段第 635–711 帧约 0.013 像素，均按 720p 计算。该指标用于发现突跳，仍需结合指尖与遮挡画面判断。
- [工程回读](../05_render/preview/shot03_gallery_v04/scene_check.json)已核对打包的人物贴图哈希。工程打开停在第 674 帧。[连播与单幕视频](../05_render/preview/shot03_gallery_v04/checks.json)和[半速对照](../05_render/preview/shot03_gallery_v04/review_checks.json)分别解码核对 780、300 和 340 帧。

## 制作文件

沿用 [V0.3](shot03-gallery-v03.md) 工程与渲染序列。保留[相机投影与场景更新](../scripts/shot03_grip_v04.py)、[轮廓与色彩配准](../scripts/register_hand_v04.py)、[透明图层导出](../scripts/grip_layers_v04.py)、[序列合成与差异检查](../scripts/verify_grip_v04.py)、[编码](../scripts/encode_grip_v04.py)、[半速复核](../scripts/grip_review_v04.py)和[工程回读](../scripts/audit_grip_v04.py)文件。
