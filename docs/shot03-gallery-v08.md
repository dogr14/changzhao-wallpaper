# 夕照回廊 V0.8 · 掌下收指

[分屏与播放](../05_render/preview/shot03_gallery_v08/review.html) · [三幕循环](../05_render/preview/shot03_gallery_v08/loop_v08.mp4) · [半速对比](../05_render/preview/shot03_gallery_v08/hand_half_speed.mp4) · [4K 静帧](../05_render/preview/shot03_gallery_v08/key/f0674.png) · [Blender](../04_blender/scenes/shot03_rest_v08.blend)

![左侧 V0.7，右侧 V0.8](../05_render/preview/shot03_gallery_v08/compare.png)

原片只能辨认承重点和手背外形。上一版手指两侧垂下，指尖与柄侧之间出现明显空洞，拇指和吊坠相切。本版固定柄头，掌根向下压，拇指和指尖收至背面，近侧保留两处重叠的指节。

## 参考和方案

先写[提示词初稿与两轮执行词](../03_diffusion/shot03_hand_v08/prompts.md)。检索了[掌心搭在木杖上的近照](https://www.pexels.com/photo/elderly-hands-resting-on-wooden-cane-32097878/)，外部图片仅作题材检索，最终以[用户给的原片](../03_diffusion/shot03_hand_v07/pose.png)为准。

- [HandRefiner](https://github.com/wenquanlu/HandRefiner) 专门修复生成图中的手，使用手部网格和局部重绘。原照的关节失焦，拟合可靠性有限。
- [HOLD](https://github.com/zc-alexfan/hold) 从单目视频联合重建手和物体，适合具有真实多视角信息的素材。这里是单张照片驱动的运镜。
- 两个项目均未安装或运行。本轮用 GPT 内置 ImageGen 生成[收指初稿](../03_diffusion/shot03_hand_v08/compact.png)和[指节细化稿](../03_diffusion/shot03_hand_v08/repair.png)。取第二版皮肤做 SAM 分割、CV 透视校正和回贴。保留原尺寸人物贴图和 3D 道具，更新手部的夕阳高光。

## 复核

[柄顶投影](../02_processed/shot03_hand_v08/audit.json)覆盖第 565–745 帧，每帧取左、中、右三点，人物蒙版均完全覆盖且位于柄头前方。该检查适用于当前镜头。手指是依据原图重建的 2.5D 轮廓，不具备独立关节。[十二帧抽查](../05_render/preview/shot03_gallery_v08/contact_sheet.png) · [视频检查](../05_render/preview/shot03_gallery_v08/checks.json)。视频为 720p、30 fps。

[手部配准](../scripts/rest_hand_v08.py) · [场景](../scripts/rest_scene_v08.py) · [局部合成](../scripts/assemble_rest_v08.py) · [工程回读](../scripts/check_rest_v08.py) · [接触验证](../scripts/inspect_rest_v08.py) · [导出](../scripts/export_rest_v08.py)
