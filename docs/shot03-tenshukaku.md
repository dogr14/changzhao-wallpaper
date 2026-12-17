# 第三幕 R2 · 夕照回廊

[打开分镜与对比页](../05_render/preview/shot03_study_r2/review.html) · [查看空廊透视线](../05_render/preview/shot03_study_r2/review.html#perspective) · [4 秒过柱试镜](../05_render/preview/shot03_study_r2/return_to_forest.mp4) · [提示词与输入顺序](../03_diffusion/shot03_tenshukaku_r2/prompts.md)

![推荐主构图，侧廊回眸](../03_diffusion/shot03_tenshukaku_r2/C_gallery.png)

## 构图取舍

[旧稿](../03_diffusion/shot03_tenshukaku_r1/C_glance.png)在人物和天守阁之间留了一整片山谷。新版把机位移到内庭侧廊，先让下层檐角贴近镜头，再让主楼从左上方越过它。近殿的下层伸出画框，右侧柱列不断缩短。人物视线向左，阳光从左侧屋脊擦过手臂。银发右缘保留原片的偏冷高光，脸后压暗一档。

[近檐初稿](../03_diffusion/shot03_tenshukaku_r2/C_near.png)保留了旧人物落点。[初稿空景](../03_diffusion/shot03_tenshukaku_r2/P_near.png)能看到扶手后段转折。第二次生成加入了透视简模，推荐使用上方的 C_gallery 和[配套空景](../03_diffusion/shot03_tenshukaku_r2/P_gallery.png)。二者均为构图参考，人物五官、手部与发丝有生成偏差。人像保真以原照片为准。

## 分镜与动作

暂按 30 fps、第三幕 10 秒排镜。前两幕保持 480 帧，这样整条的拟定长度为 26 秒。以下只有最后一段做了回场试镜。

| 总帧号 | 画面 | 相机与光线 |
| --- | --- | --- |
| 481–516 | [和纸](../05_render/preview/shot02_lantern/clip/f0480.png) → [夕阳 A](../03_diffusion/shot03_tenshukaku_r1/A_sunset.png) | 让花蕊金点接日轮。前帧花心约在画宽 58%、画高 51%，A 的日心约在 57%、58%。正式合成先将独立太阳层上移约 7% 画高，再让纸纤维退去。 |
| 517–567 | [近檐 B](../03_diffusion/shot03_tenshukaku_r2/B_near.png) | 镜头向右转并缓慢下摇，太阳相对画面向左上退。主楼由右入画，焦点交给明亮瓦沿。 |
| 568–632 | [侧廊 C](../03_diffusion/shot03_tenshukaku_r2/C_gallery.png) | 沿廊向右滑，前栏掠过速度最快，主楼转到左侧，焦点移到人物眼睛。让金边从脸旁经过，避免打穿眼睛。 |
| 633–711 | 回眸 | 镜头减速。只给发梢、粉绳和袖口细小起伏，几片虚焦花瓣从左下掠过。曝光随入廊缓降，暗部仍保留木纹。 |
| 712–780 | [朱柱回场](../05_render/preview/shot03_study_r2/return_to_forest.mp4) | 镜头继续向右，固定柱面从右往左遮屏，暖光收掉，冷光接入。从柱后先露出林间石灯，回到第一幕首帧。 |

夕阳、近檐与人物图是三张独立的分镜参考。太阳视直径、屋脊和旗幡位置在不同生成图间有变化。正式镜头应共用一套主楼和远景，锁定日轮尺寸与光向，焦距或转向连续变化，避免用三张图交叉溶解。

## 透视怎么复核

[Blender 简模](../04_blender/scenes/shot03_perspective_r2.blend) · [简模渲染](../05_render/preview/shot03_study_r2/structure.png) · [投影坐标](../05_render/preview/shot03_study_r2/perspective.json)

按 C 构图设定 36 mm 画幅、32 mm 直线投影、机高 1.68 m、廊道轴线偏角约 14.49°。相机保持水平，垂直移轴约 −0.090，令立柱竖直、下方木廊入镜。这组数值是本次简模选定的设计值，未反推原片镜头。以 1672 × 941 左上角为原点，投影的纵向直梁交于 (1220, 320)，横梁交于约 (−4916, 320)。两组线都落在画高 34% 的视平线上。脚本由实际相机投影取交点，并检查两组方向正交。

打开预览页，点「查看空廊」和「透视线」，再点「透视简模」。青线为纵向，金线为横向。只比较直梁、栏杆和柱脚，飞檐翘角与装饰花纹不能用于求消失点。空景的近扶手和右上檐边接近简模，远端柱脚、塔楼窗格和下层檐线仍有偏差。运动中以几何体控制硬边，贴图仅补木纹、漆面、瓦当和光色。上层金饰距离画顶很近，正式建模时往上补足天空和屋脊，留出运动范围。

## 素材与原尺寸保留

- 使用[第三张原片](../sucai/dc379e6714ee0eca6f26b0842b522b07.jpg)，8256 × 5504。SHA-256 为 `407AFF9EA3BBFEDCF5816B711D3AE3C420901753CFE63575AA7588559B1EF818`。只读预览 [1800 × 1200](../01_analysis/shot03_refs/full_preview.png) 用于构图。正式提取从原始 JPG 开始，保留全高、头顶碎发、粉绳、两手与原片下缘，横向扩展环境。可用 9792 × 5508 工作画布，原片放在 (768, 2) 后以透明人物层独立平移到眼睛约在画宽 67% 的位置。只移动提取层，逐边核对蒙版，不裁原图。
- [开发团队的稻妻介绍](https://blog.playstation.com/2021/07/09/genshin-impact-version-2-0-all-about-inazuma/)提供天守阁、稻妻的植被和光色语境。楼阁的层次、紫瓦和金饰参照 [HoYoLAB 建筑视图](https://www.hoyolab.com/article/19482152)与[本地记录](../01_analysis/shot03_refs/19482152.png)。岛屿层次和傍晚色温参照 [HoYoLAB 暮色视图](https://www.hoyolab.com/article/9354788)与[本地记录](../01_analysis/shot03_refs/9354788.jpg)。
- [来源、文件大小及哈希](../01_analysis/shot03_refs/community.json)用于追溯。社区图片仅供视觉研究，未作为工程贴图，也未确认可随壁纸分发。R2 概念图保留生成器原生 1672 × 941 PNG，后续近处结构用模型和单独材质补细节。
- 制作顺序建议为原图提取、校正相机与遮挡、廊柱栏杆及近檐几何、主楼分层、天空与太阳、人物受光、过柱和首尾回放。只在离线渲染阶段计算景深与灯光，桌面端优先播放预渲染视频。尚未做实机占用测试。

## 试镜结果与范围

[回场 Blender 工程](../04_blender/scenes/shot03_post_study_r2.blend) · [校验数据](../05_render/preview/shot03_study_r2/review.json) · [第一幕首帧](../05_render/preview/shot01_detail/clip/f0001.png)

固定的三维漆柱、金属箍与花纹接受冷暖两组侧光，32 mm 相机右移并转焦。柱前后暂用 C_gallery 和第一幕首帧两张固定参考图。此测试只检查遮挡与色温，不包含人物动画和天守阁全程视差。独立的透视简模没有合并进回场场景。

640 × 360 遮罩检查中，742–749 帧全幅 Alpha 均为 255，在 745 与 746 之间换景。1280 × 720 试镜包含末段 69 帧和第一幕开头 51 帧。已解码核对 H.264 共 120 帧、30 fps、4 秒。780 帧和第一幕首帧的整图平均灰度差约 0.05 / 255。此值仅检查整体亮度，整条正式循环仍需逐帧复核。前两幕与弃用的溪水场景均未修改。

## 复现

项目根目录下运行以下 PowerShell 命令。重跑会更新第三幕 R2 的对应测试文件。Blender 5.3.1，视频编码使用项目已有 Python 环境。

```powershell
& E:/blender/blender.exe -b --factory-startup -t 6 --python-exit-code 1 -P scripts/shot03_perspective.py
& E:/blender/blender.exe -b --factory-startup -t 6 --python-exit-code 1 -P scripts/shot03_post_study.py -- mask 640 16 739 752 --near
& E:/blender/blender.exe -b --factory-startup -t 6 --python-exit-code 1 -P scripts/shot03_post_study.py -- film 1280 48 712 780 --near
& ./.venv-wallpaper/Scripts/python.exe scripts/shot03_post_review.py --near
```

