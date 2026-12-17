# 第一镜 · 空间版 v02

[本地评审页](../05_render/preview/shot01_space/review.html)　[Blender 工程](../04_blender/scenes/shot01_space_v02.blend)　[8 秒预览](../05_render/preview/shot01_space/shot01_space_v02.mp4)

## 本次交付

- 人物来自 DSC_2469.jpg。按轮廓和臂弯负空间做矢量选区，在原尺寸边缘沿法线估算前后景色和覆盖率。人物 PNG 为直通 Alpha，透明处仍保存原背景 RGB。与 Windows WIC 解码结果逐像素比较，RGB 变化 0，保留 3144 字节 ICC。黑白底参考见 [白底](../01_analysis/shot01/white.png) 和 [黑底](../01_analysis/shot01/black.png)。细碎游丝和低反差暗部可能有损失，继续做发丝动画前要复查发根与粉绳。
- [原尺寸 RGBA](../02_processed/shot01/portrait.png)、[单通道蒙版](../02_processed/shot01/alpha.png) 均为 8256 × 5504。投射按 9792 × 5508 虚拟画布计算，左上偏移 (768,2)。原始纹理保持全幅。网格只覆盖人物附近，底部略延展最末行以免运动露缝。投射参数见 [记录](../01_analysis/shot01/portrait.json)。
- 以 A1 无人图作为 1672 × 941 背景，投射到远林与鸟居、石岸、石径、溪流和朱柱网格。溪流为局部覆层，当前共用静态水纹。近景蓝花与枫枝使用内置 image_gen 独立生成的两张 1536 × 1024 RGBA。石灯由灯座、石柱、灯腔、飞檐和顶饰建模。共 9 张单独检查用的 [1080p 分层渲染](../05_render/preview/shot01_space/layers)，关闭景深和落叶，适合查轮廓。独立渲染不包含其他物体互相遮挡的阴影。
- Blender 5.3.1 工程已打包四张贴图并重开实渲。打开后切到渲染视图，F12 渲染当前帧。投射相机固定，运动相机为 Camera | wind push。35 mm 镜头按画幅左右拓宽计算等效传感器宽 42.698 mm。近处红枫约 0.59 m，蓝花约 0.65 m，石灯中心约 0.73 m，眼睛约 1.39 m，远林约 9 m。沿用布局版的落叶和遮镜动画，并按新比例调整。距离为单张照片构建的小视差假设，不适用于环绕。
- [16 位深度](../05_render/preview/shot01_space/depth_0001.png) 为基准机位的 Blender Z 通道，关闭落叶和景深。近白远黑，深度值约为 10 − 9.55 × 灰度值 / 65535 米。深度表示当前代理几何。
- 石灯由 Lantern | amber key 聚光灯驱动，灯腔发光和檐下点光源随其能量变化。人物保留照片原有明暗，附加漫反射由网格法线、Practical response 顶点权重和高光保护控制。背景与人物的云影变化含材质亮度动画。灯光不是从原片反演出的完整材质系统。
- [第 168 帧](../05_render/preview/shot01_space/key_0168.png) 和 [关灯](../05_render/preview/shot01_space/off_0168.png) 使用相同环境、相机和采样。开灯使靠灯手腕红通道均值增加约 59 级，脸颊增加约 27 级，背光手臂不足 1 级。受光发丝的红通道均值达 253，精修时可再收高光。采样区域与数值见 [验收脚本](../scripts/check_shot01_space.py) 和 [结果](../05_render/preview/shot01_space/space_checks.json)。
- 第 1 至 85 帧，绣球、人物和森林参考顶点的水平位移分别为 −64.27、−15.33、−3.17 px，以 1920 × 1080 计算。基准重投影抽样误差低于 0.001 px，只代表几何坐标校验。240 张动态帧及 13 张静帧检查 Alpha 最小值 255。视频解码确认 30 fps、8 秒、240 帧。当前 960 × 540 的第一镜预览采用每像素 24 次采样，虚化区可能有颗粒与闪动。单镜以转场结束，尚未与其他镜头连接或做循环测试。
- 下一阶段可沿用原片和场景，重点细化发梢、粉绳、呼吸、溪水与灯光。高分辨率背景和最终播放性能另验，壁纸播放使用离线成片。

## 复现

从项目根目录使用 PowerShell 7 执行。构建脚本会重写同名工程和预览文件，手工编辑请另存。重建需要原分镜 shot01_layout_v01.blend 及其内部落叶集合，打开已打包 v02 则不需要 v01。

```powershell
pwsh -NoProfile -File scripts/shot01_matte.ps1
$blender='E:/blender/blender.exe'
$scene='04_blender/scenes/shot01_space_v02.blend'
& $blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/build_shot01_space.py
$render='scripts/render_shot01_space.py'
& $blender -b $scene -t 6 --python-exit-code 1 -P $render -- key OPTIX 1920 72 168 1 85 127 157 205 235 240
& $blender -b $scene -t 6 --python-exit-code 1 -P $render -- plate OPTIX 1280 32 1 85 205 235
& $blender -b $scene -t 6 --python-exit-code 1 -P $render -- clean OPTIX 1280 32 1
& $blender -b $scene -t 6 --python-exit-code 1 -P $render -- layers OPTIX 1920 8
& $blender -b $scene -t 6 --python-exit-code 1 -P $render -- depth OPTIX 1920 1 1
& $blender -b $scene -t 6 --python-exit-code 1 -P $render -- clip OPTIX 960 24 1 240 1
.\.venv-wallpaper\Scripts\python.exe scripts/check_shot01_space.py
.\.venv-wallpaper\Scripts\python.exe scripts/check_shot01_space.py clip
```

## 透明素材提示词

[hydra.png](../04_blender/assets/shot01/hydra.png)

An isolated photographic VFX element on a transparent background, landscape aspect 3:2. A small dense spray of blue hydrangeas from a Japanese forest floor in a dark shrine after rain at night, three natural irregular groups of indigo blue flowers at staggered heights nestled in dramatic broad serrated deep blue-green hydrangea leaves, a few arching forest ferns and several silver water droplets. Shot on location in cinematic cool silver moonlight rim lighting from upper right, very dark understory shadows, realistic subtly wet waxy surfaces. The arrangement grows from lower LEFT corner, compact, fills lower portion, isolated silhouette of leaves and flowers all around upper and right edges, cropped foliage only along bottom and left edges. No artificial glow. Crisp photographic focus throughout for 3D compositing. No vase, floor or ground, no other objects, no letters, no haze, no backdrop, no added shadows.

[maple.png](../04_blender/assets/shot01/maple.png)

One isolated natural slim Japanese maple twig entering diagonally from the UPPER RIGHT corner, extending gracefully downward towards lower left with about 10 elegant, distinct, irregular deep wine-red maple leaves, a few realistic bright rain droplets suspended from tips, dark almost black wet branch. Photographic VFX cutout with completely transparent background. Landscape aspect 3:2. Cinematic live action forest shrine just after rain at night, cool silvery moonlight from upper right on leaf edges, deep burgundy shadows and very faint amber edge light from below on a few leaves. Real natural maple leaves sharply in focus, subtle real translucent vein details. No luminous effects, no autumn scene or ground, no additional objects, no text.
