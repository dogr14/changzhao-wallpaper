# 夕照回廊 V0.1 · 第三幕与首尾循环

[本地播放器](../05_render/preview/shot03_gallery/review.html) · [第三幕 10 秒](../05_render/preview/shot03_gallery/shot03_gallery_v01.mp4) · [三幕连播 26 秒](../05_render/preview/shot03_gallery/wallpaper_01_02_03_v01.mp4) · [两处转场 7 秒](../05_render/preview/shot03_gallery/cut_review.mp4)

[4K 回眸静帧](../05_render/preview/shot03_gallery/key/f0674.png) · [打包的第三幕 Blender 工程](../04_blender/scenes/shot03_gallery_v01.blend) · [验证结果](../05_render/preview/shot03_gallery/checks.json) · [镜头与图像清单](../05_render/preview/shot03_gallery/projection.json)

![第三幕 674 帧](../05_render/preview/shot03_gallery/clip/f0674.png)

## 看哪一段

三幕共 780 帧，每秒 30 帧。第一幕 1–240 帧，第二幕 241–480 帧，第三幕 481–780 帧。连播沿用前两幕确认过的 PNG 序列，未改动其工程，弃用的溪水木桥没有加入。

| 帧号 | 动作与检查点 |
| --- | --- |
| 481–516 | 第二幕和纸纹理取自最后一帧。花心附近先透出光，再显出 [日轮与海面](../05_render/preview/shot03_gallery/clip/f0515.png)。 |
| 517–589 | 镜头从约 75.6 mm 拉开到 32 mm，向右转约 58°，机位缓慢降低。[金色屋檐](../05_render/preview/shot03_gallery/clip/f0576.png)与栏杆分层通过画面。 |
| 590–632 | 沿廊向右，近栏移动快于主楼，焦点从檐角转到约 1.7 米处的原片人物。 |
| 633–711 | 在回眸处减速。674 帧眼睛在画宽约 68%、画高约 28% 的位置。发尾、粉色绳尾与袖口各有独立局部运动，保持面部表情和手势。 |
| 712–780 | 相机向右掠过固定漆柱。745 和 746 帧之间换景，左侧暖光收起，冷光接入。[柱后露出第一幕](../05_render/preview/shot03_gallery/clip/f0759.png)，再接开场的原始动画。 |

单独播放第三幕时，结尾停在第一幕开头。检查首尾请使用三幕连播。7 秒复核片将 445–546 帧和 709–780 帧、1–36 帧排在一起，第 3.4 秒是两段之间的直接切换。

## 人物与场景

- [第三张原片](../sucai/dc379e6714ee0eca6f26b0842b522b07.jpg)先校验 SHA-256，再用 Windows 图像组件按原尺寸解码。[透明人物](../02_processed/shot03_gallery/portrait.png)和[独立蒙版](../02_processed/shot03_gallery/alpha.png)均为 8256 × 5504。轮廓沿全幅坐标定义，分别处理耳后背景、手臂内侧负空间、焦外边缘和高亮碎发。回读 PNG 后 RGB 与原片解码结果逐像素一致，ICC 保留。见[提取记录](../01_analysis/shot03_gallery/portrait.json)。
- 原片投射到起伏网格，局部形变由三个形态键控制。夕阳的边缘暖光和明暗变化由材质计算，人物没有生成替脸。远手、衣袖高光与发梢的虚实仍受原片焦点和曝光影响。蒙版仍可独立修订。
- [全景](../03_diffusion/shot03_gallery_v01/panorama.png)根据 [R2](shot03-tenshukaku.md) 的空廊和日落重新生成。外景使用 1961 × 802 的连续纹理与有深度的曲面，天守阁没有逐瓦建模。太阳和天守阁共用同一张外景，横移时由场景深度产生视差。[提示词](../03_diffusion/shot03_gallery_v01/prompts.md)记录了输入和构图要求。
- 栏杆、金属包角、柱列、木地板、檐下横梁及过镜漆柱使用三维几何，沿用近廊简模约 14.49° 的轴向关系。33 片樱花按深度分别滑移、旋转、飘落。599–735 帧检查前景花瓣中心与眼睛投影的距离，没有落入设定保护区。
- 工程打包了人像、全景、朱漆、第二幕末帧与第一幕首帧。前两幕完整场景仍各自独立。工程保存为 3840 × 2160 配置，本轮单独从工程渲染 674 帧的 UHD 检查图。外景纹理和过渡用的首尾帧受源尺寸限制。

## 验证与后续

首轮在拉开镜头时出现短暂露边，已调整变焦和垂直移轴。过柱后 31 帧的景深采样曾越出承接平面，上下加宽采样区后重渲了尾段。最终 780 张 1280 × 720 RGBA 帧均为全幅不透明。640 × 360 单柱遮罩在 742–749 帧内连续全遮挡。连播解码后，480→481 与 780→1 的逐通道平均绝对差分别为 0.196 和 1.599（8 位）。这些数值用于定位跳变，播放器循环延时仍由实际运行环境决定。

视频采用无声 H.264、BT.709、30 fps。三幕文件约 18.3 MB，平均 5.62 Mbit/s。预渲染可避免桌面端持续运行 Blender。未在 Wallpaper Engine 中测试资源占用。下一轮如制作高分辨率成片，先补近檐和日轮云层的高分辨率纹理，复核失焦手部与发尾，再让三幕使用同规格源帧。当前没有把 720p 视频放大成 4K 成片。

## 复现

Blender 5.3.1，Cycles，RTX 2060，OptiX。以下命令在项目根目录执行，会更新第三幕对应输出。若只复查某帧，可单独运行第四行。

```powershell
& ./scripts/shot03_matte.ps1
& E:/blender/blender.exe -b --factory-startup -t 6 --python-exit-code 1 -P scripts/build_shot03_gallery.py -- mask 640 20 739 752
& E:/blender/blender.exe -b --factory-startup -t 6 --python-exit-code 1 -P scripts/build_shot03_gallery.py -- clip 1280 36 481 780
& E:/blender/blender.exe -b 04_blender/scenes/shot03_gallery_v01.blend -t 6 --python-exit-code 1 -P scripts/render_shot03_gallery.py -- key 3840 48 674 674
& ./.venv-wallpaper/Scripts/python.exe scripts/check_shot03_gallery.py
```

[提取脚本](../scripts/shot03_matte.ps1) · [建模脚本](../scripts/build_shot03_gallery.py) · [打包工程渲染](../scripts/render_shot03_gallery.py) · [逐帧检查与编码](../scripts/check_shot03_gallery.py)
