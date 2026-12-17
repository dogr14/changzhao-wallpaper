# 朱廊夕照 V0.2 · 人物、建筑和三幕节奏

[同帧对照与播放器](../05_render/preview/shot03_gallery_v02/review.html)　[左 A 右 B · 9 秒](../05_render/preview/shot03_gallery_v02/compare_A_B_v02.mp4)　[B 版连播 · 26 秒](../05_render/preview/shot03_gallery_v02/loop_B_v02.mp4)　[A 版连播 · 26 秒](../05_render/preview/shot03_gallery_v02/loop_A_v02.mp4)　[B 版第三幕 · 10 秒](../05_render/preview/shot03_gallery_v02/gallery_B_v02.mp4)

![夕照回廊 B 版第 674 帧](../05_render/preview/shot03_gallery_v02/B/clip/f0674.png)

## 怎么选

建议用 **B 版** 作动态壁纸。道场里，紫色织带有明暗两面，金色只在局部亮起，视线更容易落回眼睛。A 版能清楚读到菱花，适合更强调图案的画面。播放器默认 B，两版均保留。可在右侧选第 310 帧，用左右方向键切换原版、A、B。第 674 帧能看到原来向一侧歪斜的深色部分已经校直，远侧手部保留原片的虚焦。

| 比较项 | A · 扩散贴图后建模 | B · 直接建模 |
| --- | --- | --- |
| 织带外观 | 靛紫丝织纹与金底菱花贴到三维表面，亮度驱动细小凹凸 | 交叠带面、浅紫细边和花心分别受光 |
| 道场同帧 | [A · 310](../05_render/preview/shot03_gallery_v02/A/clip/f0310.png) | [B · 310](../05_render/preview/shot03_gallery_v02/B/clip/f0310.png) |
| 回廊原生渲染 | [A · 3840 × 2160](../05_render/preview/shot03_gallery_v02/A/key/f0674.png) | [B · 3840 × 2160](../05_render/preview/shot03_gallery_v02/B/key/f0674.png) |
| 回廊道具与装饰 | 57 个对象，2,848 个网格面 | 160 个对象，16,640 个网格面 |
| 26 秒预览 | 19.40 MB，平均 5.97 Mbit/s | 19.33 MB，平均 5.95 Mbit/s |

网格面计数来自第 11、12 集合，未将曲线转网格。B 在 Blender 里更复杂。循环文件由播放器直接解码，两版使用相同的视频规格。尚未实测 Wallpaper Engine 的 CPU、GPU 或显存占用。

## 构图和光照

- **人物与道具**　从三张原片的手势分别定位可见外形。第一幕保留斜向构图，第二幕让原片手指压在前方，第三幕在远手下方独立遮去旧轮廓，再接入竖向造型和随风摆动的粉色绳结。第一、二幕的前景枫叶、花瓣与近灯继续遮挡道具。没有重绘人脸或覆盖原片。
- **光照融合**　枫林与道场在旧底片上分别提起暗部，新物件用灯笼暖光和偏冷的反射光。回廊沿用 8256 × 5504 的透明人物，在原有起伏网格上混入 9.5% 漫反射，保留五官与服装纹理。斜向暖光沿发丝和白袖移动，远侧前臂补暖，背光面留蓝紫色。
- **建筑**　近处的立柱、横栏、檐梁和木地板分别调整木纹方向与比例，漆层的凹凸和粗糙度跟随纹理。金属包角增加磨损、细边、铆钉和五瓣花。远处天守阁仍使用 V0.1 的 1961 × 802 全景与有深度的曲面，单张 4K 渲染不会恢复全景中没有的细节。
- **风格**　参考[《原神》开发团队介绍的稻妻景观与光影](https://blog.playstation.com/2021/07/09/genshin-impact-version-2-0-all-about-inazuma/)。本轮用原创菱花、靛紫织纹与朱漆统一三幕，没有提取游戏资产。[两张生成图与实际提示词](../03_diffusion/shot03_gallery_v02/prompts.md)可复用。

### 黑位检查

取全幅 PNG 的 8 位灰度，小于 18 的像素占比如下。该指标用来检查近黑区面积，包含背景与道具。回廊的相机节奏也有调整，运动中的同帧位置会略有差别。

| 原始帧号 | V0.1 连播底片 | B 版 | 画面观察 |
| --- | ---: | ---: | --- |
| 117 | 40.25% | 26.16% | 树干和白衣暗面分开，保留夜色 |
| 310 | 24.07% | 15.83% | 墙面和地板反射更易辨认，道场尽头仍暗 |
| 674 | 5.46% | 2.90% | 发尾、远手和衣裙边缘能从背景中分离 |
| 745 | 68.64% | 54.18% | 遮满镜头时仍有暗红漆面 |

## 节奏与复核

连播每秒 30 帧，枫林 8 秒，道场 8 秒，回廊 10 秒。前两幕保留原相机和底片，合成后做局部缓入缓出调速。第 45–185 帧最大提前 8 帧，第 272–410 帧最大提前 10 帧，窗口两端回到原来的速度。相邻帧之间采用线性混合，快速落叶在慢放时可能略软。双屏短片使用原渲染节奏，分别选取第 78–167、281–370、620–709 帧，每边完整保留 1280 × 720 画面。

| 帧号 | 画面检查 |
| --- | --- |
| 240 → 241 | 近镜枫叶遮挡时切入道场。 |
| 480 → 481 | 道场末帧的和纸直接接到第三幕，再透出日轮。 |
| 501–636 | 镜头从日轮向右下扫，经过近檐和栏杆。约第 614 帧转焦到人，比原方案早 9 帧。横转比原来早 13 帧结束。 |
| 637–711 | 降速留给人物回眸和移动的夕照。 |
| 742–749 | 共用的朱柱遮罩连续 8 帧遮满，745 → 746 换景。 |
| 780 → 1 | 回到各自版本的枫林开场，保持造型一致。 |

[序列与解码检查](../05_render/preview/shot03_gallery_v02/checks.json)覆盖两版各 780 帧。全部为 1280 × 720、无透明露边。两版分别检查 580–736 帧，前景花瓣中心均未进入眼睛保护区。按 8 位 RGB 计算，A、B 的 480 → 481 帧解码平均绝对差分别为 0.188 和 0.193，780 → 1 分别为 1.679 和 1.676。四个视频均已完整解码核对时长和帧数。实际循环是否停顿还取决于播放器。

## 工程与复现

[六个工程的打包检查](../05_render/preview/shot03_gallery_v02/scenes.json)已通过。前两幕打开后只看到新增层和遮挡物，合成需要下表的原底片。第三幕包含人物、建筑、相机和首尾交接帧。V0.1 和原始照片均保留，未动弃用的溪水方案。

| 幕 | Blender A | Blender B | 底片或场景 |
| --- | --- | --- | --- |
| 枫林 | [A 透明层](../04_blender/scenes/shot01_sakura_A_v02.blend) | [B 透明层](../04_blender/scenes/shot01_sakura_B_v02.blend) | [原始底片](../05_render/preview/shot01_detail/clip/) |
| 道场 | [A 透明层](../04_blender/scenes/shot02_sakura_A_v02.blend) | [B 透明层](../04_blender/scenes/shot02_sakura_B_v02.blend) | [道场](../05_render/preview/shot02_fire/clip/) 与 [近灯](../05_render/preview/shot02_lantern/clip/) |
| 回廊 | [A 完整场景](../04_blender/scenes/shot03_sakura_A_v02.blend) | [B 完整场景](../04_blender/scenes/shot03_sakura_B_v02.blend) | [V0.1 基础工程](../04_blender/scenes/shot03_gallery_v01.blend) |

本机使用 Blender 5.3.1、Cycles、OptiX、RTX 2060 和项目内的 Python 环境。在项目根目录运行下面第一条命令会从旧工程和底片重建 V0.2，覆盖该版本的渲染与编码。后两条只复核现有工程和图像，更新检查记录。

```powershell
& ./scripts/rebuild_gallery_v02.ps1 -Variant Both
& E:/blender/blender.exe -b --factory-startup -t 4 --python-exit-code 1 -P scripts/audit_gallery_v02.py
& ./.venv-wallpaper/Scripts/python.exe scripts/check_gallery_v02.py all --check
```

[批处理入口](../scripts/rebuild_gallery_v02.ps1)　[场景生成](../scripts/gallery_v02.py)　[前两幕调色合成](../scripts/grade_gallery_v02.ps1)　[编码和验帧](../scripts/check_gallery_v02.py)　[工程检查](../scripts/audit_gallery_v02.py)　[上一版复盘](shot03-gallery.md)
