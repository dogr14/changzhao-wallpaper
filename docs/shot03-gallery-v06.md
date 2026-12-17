# 夕照回廊 V0.6 · 让人物站进廊下

第三幕已在 [V0.7](shot03-gallery-v07.md) 恢复。此页保留旧手势和布光记录。

[分屏与播放](../05_render/preview/shot03_gallery_v06/review.html)　[6 秒动态对照](../05_render/preview/shot03_gallery_v06/compare_v05_v06.mp4)　[第三幕](../05_render/preview/shot03_gallery_v06/gallery_v06.mp4)　[三幕循环](../05_render/preview/shot03_gallery_v06/loop_v06.mp4)　[4K 静帧](../05_render/preview/shot03_gallery_v06/key/f0674.png)　[Blender 工程](../04_blender/scenes/shot03_light_v06.blend)

![左为 V0.5，右为 V0.6](../05_render/preview/shot03_gallery_v06/light_compare.png)

## 如何判断方向

先看第 550 帧，太阳接近左侧地平线。人物出现时，屋瓦、檐角和廊柱仍能提供光向参照。旧版马尾和上衣右侧比朝向太阳的发梢更亮。新版把明亮的窄边留给左侧发丝和手指，手臂、衣褶接受更宽的光，右侧压入紫蓝色廊阴并留少量朱柱反光。刘海下的眼睛避开强光。过柱前夕阳逐渐减弱，保留镜头原有的转焦和遮挡。

## GitHub 调研和选择

| 项目 | 可借鉴的部分 | 本次处理 |
| --- | --- | --- |
| [IC-Light](https://github.com/lllyasviel/IC-Light) | 以文字或背景作为前景重光照条件 | 把完整构图交给内置 ImageGen 试光，锁定太阳方向和环境色 |
| [Intrinsic Harmonization](https://github.com/compphoto/IntrinsicCompositing) | 结合背景照明，对合成前景重新计算明暗 | 只对人物材质施加光照校正，建筑继续作为原镜头的参照 |
| [Intrinsic](https://github.com/compphoto/Intrinsic) | 将反射色和明暗分开，分辨率分级处理 | 保留原图纹理，用平滑光照场控制宽范围的颜色变化 |

以上项目仅作方法参考。没有安装其模型或执行本地扩散推理。[提示词](../03_diffusion/shot03_light_v06/prompts.md)先于[内置模型试光图](../03_diffusion/shot03_light_v06/study.png)保存。试光图中的细节与原片有差异，成片沿用 V0.5 的原尺寸人物、动作和手部。

## 制作和微调

1. 用第 674 帧相机及人物网格，将人物透明度投影到画面。将试光图与原渲染粗对齐，排除轮廓外区域，在两种模糊尺度上计算线性 RGB 亮度比。对眼睛、颧骨和衣领单独限幅。
2. 依照左上方入射方向和头发、手指、衣服的原始边缘计算逆光。用原图高频明暗调节亮边，避免沿整圈轮廓均匀发光。原有脸、服装、手部的图像像素继续来自 [V0.5 人物贴图](../02_processed/shot03_hand_v05/portrait_v05.png)。
3. 将[环境明暗](../02_processed/shot03_light_v06/shade.png)与[夕阳高光](../02_processed/shot03_light_v06/sun.png)写入人物 UV。两张贴图均为 4050 × 2700，使用非颜色数据，解码后分别乘到、加到原材质上。运动时绑定同一网格，保留发尾、衣袖起伏。
4. 在人物材质中调整 `V06 | Lighting mix` 的系数。1 为本版，0 为原光照。`V06 | Sunset strength` 单独控制夕阳高光，已在入画、回眸与过柱设置关键帧。工程仅包含第三幕，完整循环由三幕预览序列合成。

## 复核

- [第 674 帧取样](../05_render/preview/shot03_gallery_v06/light_samples.json)使用 0–255 编码亮度。左侧发丝由 124.0 升到 169.0，右侧马尾由 184.5 降至 73.9，脸颊由 163.0 降至 125.6，同一块屋瓦保持 57.8。这些值只代表所选区域。
- [工程回读](../05_render/preview/shot03_gallery_v06/scene_check.json)确认三张关键贴图逐字节匹配，检查了光照关键帧。[动态对照](../05_render/preview/shot03_gallery_v06/comparison.json)覆盖第 565–744 帧。第 634–710 帧跟随脸部的取样区相邻帧平均亮度最大变化约 0.5 级。[八帧抽查](../05_render/preview/shot03_gallery_v06/motion.png)未见明显闪烁或过柱穿插。
- 第 565–745 帧重渲，编码前其余帧与 V0.5 一致。[单幕及三幕连播](../05_render/preview/shot03_gallery_v06/checks.json)均为 1280 × 720、30 fps，已解码核对 300 和 780 帧。4K 输出为单张静帧。现有镜头使用 2.5D 光照校正，换机位或改变太阳方向需重算。未实测 Wallpaper Engine 占用。

[生成光照贴图](../scripts/light_maps_v06.py) · [Blender 材质](../scripts/lighting_v06.py) · [项目回读](../scripts/audit_light_v06.py) · [对照与取样](../scripts/review_light_v06.py) · [合成导出](../scripts/export_light_v06.py)
