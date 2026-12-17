# 夕照回廊 V0.3 · 原片木剑与第三幕武士刀

[拖动查看模型、切换参考图和播放三幕](../05_render/preview/shot03_gallery_v03/review.html)　[26 秒连播](../05_render/preview/shot03_gallery_v03/loop_v03.mp4)　[10 秒回廊](../05_render/preview/shot03_gallery_v03/gallery_v03.mp4)

## 模型和贴图

- [独立 Blender 工程](../04_blender/scenes/katana_study_v03.blend)保留分组、UV、材质、布光与相机。独立渲染见[正面](../05_render/preview/shot03_gallery_v03/studio/f0001.png)和[斜侧面](../05_render/preview/shot03_gallery_v03/oblique/f0001.png)。
- [GLB 模型](../04_blender/assets/katana_v03/ayaka_katana_v03.glb)是静态展示版，含 20 个网格、8 种材质和内嵌贴图。已在空场景重新导入。使用标准 PBR 材质，实际高光随查看器变化。交互页调整了双穗在倾斜展示时的朝向。
- 造型依据为[最后上传的游戏截图](../03_diffusion/ayaka_katana_v03/reference.jpg)。本轮仅用 GPT 内置 ImageGen 生成[透明底外观图](../03_diffusion/ayaka_katana_v03/silk.png)，[提示词](../03_diffusion/ayaka_katana_v03/prompts.md)已保存。未调用本地生成模型。原始生成图的弯度偏大，在 Blender 里按截图重画了弧线，并保留单侧银白反光、深色背面、浅紫织带、金色薄椭圆、珠饰和双穗。单张截图没有提供背面，背面延续正面配色与纹样，细节属于美术推定。

## 三个镜头

| 幕 | 检查帧 | 处理 |
| --- | --- | --- |
| 枫林 | [117](../05_render/preview/shot03_gallery_v03/clip/f0117.png) | 撤去 V0.2 叠加层，使用原木剑底片，保留暗部调整。 |
| 道场 | [310](../05_render/preview/shot03_gallery_v03/clip/f0310.png) | [完整工程](../04_blender/scenes/shot02_wood_v03.blend)中用人物形态键 `V03 \| Straighten photo silhouette` 校正视觉弯折，沿用摄影木纹、缠带和手指。设为零可对比原投影。灯火体积仍引用原项目的 [VDB 素材](../04_blender/assets/shot02_fire/camp/)。 |
| 回廊 | [674 · 4K](../05_render/preview/shot03_gallery_v03/key/f0674.png) | [完整工程](../04_blender/scenes/shot03_katana_v03.blend)中第 15、16 集合为新造型，手掌前方保持原片遮挡，双穗分别摆动。沿用回眸构图，画面下缘自然截出刀身，完整轮廓见独立渲染。 |

[工程回读](../05_render/preview/shot03_gallery_v03/scenes.json)已检查打包图片和帧区间。三幕共 780 帧，全部无透明露边。两条 MP4 均已完整解码，1280 × 720、30 fps，连播约 19.1 MB。480 → 481 帧和 780 → 1 帧的解码 RGB 平均绝对差分别为 0.185 与 1.660，详见[检查记录](../05_render/preview/shot03_gallery_v03/checks.json)。Wallpaper Engine 占用未在实机上测量。

[造型与回廊脚本](../scripts/katana_gallery_v03.py)　[木剑投影](../scripts/dojo_photo_v03.py)　[前两幕调色](../scripts/grade_katana_v03.ps1)　[GLB 导出](../scripts/export_katana_v03.py)　[编码验帧](../scripts/check_katana_v03.py)　[上一版](shot03-gallery-v02.md)
