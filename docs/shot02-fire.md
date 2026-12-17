# 第二幕 · 雪椿道场 V0.2 火焰重做

**先看 [8 秒同步对照，左 V0.1 右 V0.2](../05_render/preview/shot02_fire/left_v01_right_v02.mp4)**。在第 2 秒对比两侧火盆，在 6.8 秒看近火从右下进入，最后 0.2 秒检查转场是否遮严。

[第二幕单独播放](../05_render/preview/shot02_fire/shot02_fire_v02.mp4) · [前两幕 16 秒](../05_render/preview/shot02_fire/shot01_02_v02.mp4) · [新版 Blender](../04_blender/scenes/shot02_fire_v02.blend) · [中英文提示词与出图](../03_diffusion/shot02_fire_v02/prompts.md) · [V0.1 记录](shot02-production.md)

![445 帧，右下近火进入，眼神仍清楚](../05_render/preview/shot02_fire/key/f0445.png)

## 为什么换掉原来的火焰

旧版多盏灯反复使用一张火焰图，贴镜时又叠加了相似的轮廓。火心大面积泛黄，内侧缺少能透出道场的缝隙。新版保留人物原图、道场、运镜和开场单叶，替换 06 和 10 两组火焰，重做照明起伏、近景对焦和遮挡。

### 两套公开模拟的实测

[JangaFX 官方下载页](https://jangafx.com/software/embergen/download/free-vdb-animations) 提供 CC0 体积动画。[资产记录](../04_blender/assets/shot02_fire/SOURCES.md) 保存了两个原始包的链接、哈希和许可。将两套素材放在相同背景和相机下，分别归一化亮度，比较源序列 [第 48 帧](../05_render/preview/shot02_fire/grid/f0288.png) 和 [第 67 帧](../05_render/preview/shot02_fire/grid/f0307.png)。

![左为 Small Camp Fire，右为 Simple Fire](../05_render/preview/shot02_fire/grid/f0307.png)

左侧 **Small Camp Fire** 有连续火根、窄火舌和可见的空隙，采用这套 200 帧模拟。右侧 **Simple Fire** 在这个视角下根部平直，上部成团翻滚，不适合浅壁盆。另生成[黑底壁火](../03_diffusion/shot02_fire_v02/wall.png)和[贴镜火](../03_diffusion/shot02_fire_v02/near.png)作为明暗和形态参考。两张图保留原始像素，均未贴到动画平面上。

### Blender 里的调整

| 阶段 | 动作与调整入口 |
|---|---|
| [壁炬 306 帧](../05_render/preview/shot02_fire/key/f0306.png) | 06 组的 14 盏灯共用一个 VDB 目录。每盏改起始帧、旋转、横向尺寸与高度，根部下沉到盆口内。读 flames 控制发光与吸收，弱化低强度外缘，保留少量浅金亮点。 |
| 反光与明暗 | 用 200 帧火焰等值面的顶点数估算变化，经过五帧平滑后调制对应点光源，保留云影整体变暗。07 组控制落在木墙、人物和地板上的暖光。这是近似照明，亮度不代表物理测温。 |
| [近火 445 帧](../05_render/preview/shot02_fire/key/f0445.png) | 10 组只用一团三维火。相机局部路径让火源从右下靠近，伴随 35 mm 退镜，先掠过袖口。用三次插值减弱体素方格，在已有火焰内部叠加向上移动的三维细节。 |
| [转焦 455 帧](../05_render/preview/shot02_fire/key/f0455.png) | 眼睛让位于近火。459 帧焦距平面到相机约 0.364 米。末段对焦距离降至约 0.213 米。 |
| [过场 478 帧](../05_render/preview/shot02_fire/clip/f0478.png) | 455–475 帧逐步闭合位于火焰后方的深铜色遮挡层，前面的体积火焰继续运动。475–480 帧预留 6 帧切镜窗口。未接第三张照片。 |

### 复核与限制

- [工程检查](../05_render/preview/shot02_fire/projection.json)覆盖 240 帧。验证 3,600 个体积帧引用和 200 个源文件的 flames 通道。8256 × 5504 原尺寸人物、道场与主叶已打包。**VDB 在外部**，移动工程须一并保留 [camp 目录](../04_blender/assets/shot02_fire/camp/) 的相对路径。
- [近灯高光抽查](../05_render/preview/shot02_fire/torch_comparison.json)覆盖 270–404 帧。在左右近灯固定窗口中，红通道 ≥250 且绿通道 ≥238 的平均像素由每盏每帧 532.64 降至 32.93。这个数只衡量接近饱和的亮黄区域，火舌的动态仍以同步视频为准。
- [透明度与解码记录](../05_render/preview/shot02_fire/checks.json)显示 240 张完整画面均不透明。另在 640 × 360 下单独渲染近火与遮挡层，末 6 帧的最小 Alpha 均为 255。三段视频均通过完整解码检查。连播只取第一幕 1–240 帧和第二幕 241–480 帧。
- 第二幕和连播为 1280 × 720、30 fps、无声 H.264，同步对照为 2560 × 720。单帧检查图为 1920 × 1080。壁纸播放只需要 MP4。体积缓存增加制作成本，不参与视频播放。远处虚焦亮点仍有少量颗粒，贴镜火比生成的参考图更柔。尚未测试 Wallpaper Engine 实机占用和首尾循环。

## 重建和输出

本机 Blender 5.3.1，Cycles OptiX。构建脚本从 V0.1 读取，写入 V0.2。若已手改 V0.2，请先另存。源文件和解压目录见[资产记录](../04_blender/assets/shot02_fire/SOURCES.md)。编码与对照还会读取第一幕和旧版第二幕的已有 PNG。

```powershell
$b = 'E:/blender/blender.exe'
$s = '04_blender/scenes/shot02_fire_v02.blend'
$r = 'scripts/render_shot02_fire.py'
$p = './.venv-wallpaper/Scripts/python.exe'
& $b -b --factory-startup -t 6 --python-exit-code 1 -P scripts/probe_dojo_fire.py
& $b -b --factory-startup -t 6 --python-exit-code 1 -P scripts/measure_dojo_fire.py
& $b -b --factory-startup -t 6 --python-exit-code 1 -P scripts/build_shot02_fire.py
& $b -b $s -t 6 --python-exit-code 1 -P scripts/check_shot02_fire.py
& $b -b $s -t 6 --python-exit-code 1 -P $r -- clip 1280 24 241 407
& $b -b $s -t 6 --python-exit-code 1 -P $r -- clip 1280 20 408 480
& $b -b $s -t 6 --python-exit-code 1 -P $r -- fire 640 6 475 476 477 478 479 480
& $b -b $s -t 6 --python-exit-code 1 -P $r -- key 1920 40 306 445 455
& $p scripts/audit_dojo_fire.py
& $p scripts/encode_shot02_fire.py
```

