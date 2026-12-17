# 第二幕 · 雪椿道场 V0.1

[第二幕 8 秒](../05_render/preview/shot02_dojo/shot02_dojo_v01.mp4)　[两幕连播 16 秒](../05_render/preview/shot02_dojo/shot01_02_v01.mp4)　[Blender 工程](../04_blender/scenes/shot02_dojo_v01.blend)　[无人物道场检查图](../05_render/preview/shot02_dojo/hall/f0303.png)

![退镜中段，格窗月光回升](../05_render/preview/shot02_dojo/key/f0402.png)

## 分镜

本版采用 [R3 神里屋敷](shot02-dojo.md) 的双排壁炬、白椿墙画、白鹭与蓝色家纹帷幕，加入少量紫色环境光。保留第一幕的右上冷光方向，向退镜末段过渡为暖色。两幕分别保留可编辑工程。第一幕 V0.5 只用 1–240 帧，旧溪水桥段未进入合片。

| 连播帧 | 第二幕内时间 | 画面 |
|---|---:|---|
| 241–258 | 0–0.57 秒 | 从原工程单独导入已绑定动画的主叶。叶片下落离场，[第 252 帧](../05_render/preview/shot02_dojo/key/f0252.png) 回焦至眼睛 |
| 259–354 | 0.60–3.77 秒 | 35 mm 后退，花瓣穿行，帷幕底缘轻摆。对比 [306 帧](../05_render/preview/shot02_dojo/key/f0306.png) 与 [354 帧](../05_render/preview/shot02_dojo/key/f0354.png) 的云影 |
| 355–417 | 3.80–5.87 秒 | 月光回升，近壁炬和远壁炬拉开视差，少量火星由下升起 |
| 418–474 | 5.90–7.77 秒 | [镜前火焰](../05_render/preview/shot02_dojo/key/f0445.png) 由右下先入，焦点逐步从人脸移到近火。三个火焰曲面合成一个火源，内部暖色遮罩从下往上闭合 |
| 475–480 | 7.80–7.97 秒 | [火焰满屏](../05_render/preview/shot02_dojo/clip/f0478.png)，预留 6 帧切换空间。第三幕可用同一组火焰向外退开，当前未插入第三张照片 |

## 修改入口

- **摄影与人物**　01 组的 `Lens | retreat` 沿 Z 后退 0.255 m，镜头略升，锁定下沿。02 组用 [原尺寸人物](../02_processed/shot02_test/portrait.png) 和 9792 × 5508 虚拟画布。保留原片 8256 × 5504 和指缝蒙版，按脸、臂、肩部起伏建立连续网格。形态键控制呼吸、袖口和发绳。上边界在退镜时会看到原片外的区域，利用最顶端窄条沿轮廓延展，仅适用于当前机位，继续加大后退或侧移前应重新检查。
- **道场**　03 组把 [无人底图](../03_diffusion/shot02_dojo_assets/hall.png) 分别投射到左右墙、地板、梁顶和暗部。梁饰与墙画细节在纹理里，04 组蓝色帷幕另有曲面和固定上沿的形态键。投射参考相机保持锁定。建筑的长宽深度为单视图匹配值，适合小幅退镜。
- **火光**　05–07 组控制 14 盏独立壁炬、铜边火盆和花形亮纹。每盏点光源与发光材质相连。地面用带凹凸的反射材质。火舌使用[火焰纹理](../03_diffusion/shot02_dojo_assets/fire.png)、曲面和流动噪声，避免运行流体模拟。08 组含 22 片花瓣与 49 粒火星。09 组是衔接主叶，10 组是近火与遮挡层。两张素材的[生成提示词](../03_diffusion/shot02_dojo_assets/prompts.md)已保存。
- **输出**　打包工程打开后停在第 300 帧，时间轴为 241–480。默认 1920 × 1080。预览为 1280 × 720、30 fps 无声 H.264。常规段每像素 32 采样，418 帧起增加到 56 次，另有 1080p 关键帧。播放用 MP4。虚焦火星和火舌边缘仍有采样颗粒，尚未测试 Wallpaper Engine 实机占用、第三幕及循环。

## 复核记录

- [工程数据](../05_render/preview/shot02_dojo/scene.json) 与 [相机检查](../05_render/preview/shot02_dojo/projection.json)　重开验证 4 张贴图均已打包。逐帧检查 240 帧，抽取的眼、手、嘴锚点无额外形变，近景花瓣中心未进入双眼检查区。按 1080p 投影，从第 258 帧到第 445 帧，左近灯水平右移 33.37 px，左远灯水平左移 0.36 px。
- [遮挡与视频记录](../05_render/preview/shot02_dojo/checks.json)　第 240→241 帧的全帧平均灰度差为 0.0412 级。第二幕独立主叶第 241 帧平均 Alpha 为 254.99999 / 255。完整第二幕 240 帧全部不透明。最后 6 帧单独渲染近火，640 × 360 检测图逐帧最小 Alpha 为 255。两段视频逐帧完整解码，分别为 240 和 480 帧。

## 复现

在项目根目录 PowerShell 7 下运行。重建会更新同名文件，手工修改的版本请先另存。构建依赖第一幕 V0.5 工程中的主叶，连播编码读取第一幕已有的 1–240 帧无损 PNG。

```powershell
$b = 'E:/blender/blender.exe'
$s = '04_blender/scenes/shot02_dojo_v01.blend'
$r = 'scripts/render_shot02_dojo.py'
& $b -b --factory-startup -t 6 --python-exit-code 1 -P scripts/build_shot02_dojo.py
& $b -b $s -t 6 --python-exit-code 1 -P scripts/check_shot02_dojo.py
& $b -b $s -t 6 --python-exit-code 1 -P $r -- isolate 1280 48 241
& $b -b $s -t 6 --python-exit-code 1 -P $r -- fire 640 12 475 476 477 478 479 480
& $b -b $s -t 6 --python-exit-code 1 -P $r -- hall 1920 48 303
& $b -b $s -t 6 --python-exit-code 1 -P $r -- key 1920 64 306 402 445 354 252
& $b -b $s -t 6 --python-exit-code 1 -P $r -- clip 1280 32 241 417
& $b -b $s -t 6 --python-exit-code 1 -P $r -- clip 1280 56 418 480
& ./.venv-wallpaper/Scripts/python.exe scripts/encode_shot02_dojo.py
```
