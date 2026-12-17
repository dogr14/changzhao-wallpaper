# 雪椿道场 V0.3 · 从烛火退到和纸

当前由和纸透光接入石灯，见[两幕循环 V0.3](two-act-loop-v03.md)。本页保留早期灯具工程记录。

[第二幕 8 秒](../05_render/preview/shot02_lantern/shot02_lantern_v03.mp4) · [两幕连播 16 秒](../05_render/preview/shot02_lantern/shot01_02_v03.mp4) · [左旧右新，原速与半速](../05_render/preview/shot02_lantern/left_fire_right_lantern.mp4) · [Blender 工程](../04_blender/scenes/shot02_lantern_v03.blend)

![453 帧，焦点从人物转到烛芯](../05_render/preview/shot02_lantern/key/f0453.png)

## 选定的镜头

沿用[策划稿](shot02-transition-plan.md)推荐的半开放式高脚灯。先做了 [3.2 秒灰模对照](../05_render/preview/shot02_lantern/blocking.mp4)。左边的纸面保留了灯芯和光影，右边的暗框过早遮住烛火，因此选择左边，继续微调退镜和焦点。旧版[贴镜大火](shot02-fire.md)保留在原工程。没有制作第三幕。

| 连播帧 | 第二幕内时间 | 画面 |
|---|---|---|
| 241–358 | 0–3.93 秒 | 保留上一版开场单叶、人物与双排壁火。 |
| 359–420 | 3.93–6.00 秒 | 35 mm 镜头向右后方退，右下先出现带金边的漆木台面，之后看到[铜盘与烛身](../05_render/preview/shot02_lantern/clip/f0420.png)。 |
| 421–445 | 6.00–6.83 秒 | 从[灯具位置](../05_render/preview/shot02_lantern/key/f0432.png)读到人物与火源的距离。一片花瓣[随风掠过](../05_render/preview/shot02_lantern/clip/f0439.png)，烛焰向左倾斜回弹。[445 帧](../05_render/preview/shot02_lantern/key/f0445.png)仍可读到眼神。 |
| 446–462 | 6.83–7.40 秒 | 焦点由眼睛移至[烛芯、蜡泪与铜盘](../05_render/preview/shot02_lantern/key/f0453.png)，[灯框经过](../05_render/preview/shot02_lantern/key/f0462.png)。 |
| 463–480 | 7.40–8.00 秒 | [和纸从右向左掠过](../05_render/preview/shot02_lantern/key/f0468.png)，焦点落在[白椿和纤维](../05_render/preview/shot02_lantern/key/f0480.png)。475–480 是完整遮挡的 6 帧，留给下一幕接续。 |

## 工程与素材

- 01 组保留原投影相机。运镜相机最后移至 X 0.363 米、Z 0.255 米。近灯固定在场景中，未绑定到镜头。灯具比例以当前摄影投射机位为准。人物及原画幅保持不变。
- 10 组包含漆木高脚灯、铜饰、刻纹接蜡盘、蜡烛、蜡泪、灯芯、烛火与侧屏。烛火用三维网格的三个形态键控制倾斜、卷曲和火尖高度，局部光源随之起伏。去掉镜前大火、铜色遮挡面和 49 粒火星。08 组加一片近灯花瓣。
- [灯具概念图与纸面提示词](../03_diffusion/shot02_lantern/prompts.md)保留原图尺寸。灯具重新建模，和纸绘纹使用生成纹理，柔光通过材质渐变和关键帧模拟。和纸侧屏本身遮满镜头，最后一帧仍有运动。
- 人像 8256 × 5504、主叶、道场和和纸四张图已打包。[14 盏壁炬](../04_blender/assets/shot02_fire/SOURCES.md)继续用上一版外链模拟，移动工程请保留 [camp 目录](../04_blender/assets/shot02_fire/camp/) 的相对位置。普通播放只需 MP4。

## 检查记录

[工程复核](../05_render/preview/shot02_lantern/projection.json)逐帧核对 240 帧、3,360 个体积文件引用和 200 个源帧。人物的眼、手、嘴采样点相对基础网格的位移为零。花瓣中心未进入眼区。至第 445 帧，按 1920 像素宽投影，画内烛芯与最近眼睛的横向距离最小约 380 像素。

[合成与解码记录](../05_render/preview/shot02_lantern/checks.json)中，241–358 帧直接沿用 V0.2 原始 PNG，359–480 帧新渲。358→359 帧全图平均灰度差 0.101 级。全部成片 PNG 均不透明。单独渲染纸面时，475–480 帧在 640 × 360 下逐帧最小 Alpha 为 255。第二幕和连播均为 1280 × 720、30 fps 无声 H.264。对照版 2560 × 720，先按原速播放第 361–480 帧，再半速回放。6 张检查图为 1920 × 1080。焦外壁火与快速掠过的灯框仍有少量采样颗粒。未验证 Wallpaper Engine 实机占用或首尾循环。

## 复现

本机 Blender 5.3.1、Cycles OptiX、PowerShell。构建读取 V0.2，写入 V0.3。重建前如有手改版本请另存。编码读取第一幕 1–240 帧、V0.2 开头及同帧对照的 PNG。

```powershell
$b = 'E:/blender/blender.exe'
$s = '04_blender/scenes/shot02_lantern_v03.blend'
$r = 'scripts/lantern_render.py'
& $b -b --factory-startup -t 6 --python-exit-code 1 -P scripts/lantern_build.py -- block 512 5 385 480
& $b -b --factory-startup -t 6 --python-exit-code 1 -P scripts/lantern_build.py -- shadow 512 5 385 480
& $b -b --factory-startup -t 6 --python-exit-code 1 -P scripts/lantern_build.py -- final
& $b -b $s -t 6 --python-exit-code 1 -P scripts/lantern_check.py -- check
& $b -b $s -t 6 --python-exit-code 1 -P $r -- screen 640 12 475 476 477 478 479 480
& $b -b $s -t 6 --python-exit-code 1 -P $r -- clip 1280 24 359 405
& $b -b $s -t 6 --python-exit-code 1 -P $r -- clip 1280 40 406 480
& $b -b $s -t 6 --python-exit-code 1 -P $r -- key 1920 64 432 445 453 462 468 480
& ./.venv-wallpaper/Scripts/python.exe scripts/lantern_encode.py
```
