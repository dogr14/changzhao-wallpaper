# 雪椿 · 枫林与月下道场 V0.6

[同帧对照与播放器](../05_render/preview/two_act_loop_v06/review.html)　[1080p 完整循环](../05_render/preview/two_act_loop_v06/two_act_loop_v06.mp4)　[720p 轻量循环](../05_render/preview/two_act_loop_v06/two_act_loop_v06_720p.mp4)　[4K 成片](../05_render/preview/two_act_loop_v06/two_act_loop_v06_4k.mp4)　[Web 壁纸包](../06_wallpaper/SnowCamellia_4K.zip)

两幕各 8 秒，无声，16∶9，固定 30 fps。两版同构图、同帧序，均为 H.264、BT.709、YUV 4∶2∶0。日常桌面可直接使用视频，无需同时运行 Blender、分割模型或扩散模型。未做 Wallpaper Engine 实机占用测试。

## 画面与运镜

| 片段 | 处理 | 检查点 |
| --- | --- | --- |
| [枫林](../05_render/preview/two_act_loop_v06/maples_v06.mp4) | 稳定灯火强度，压低白衣与头发的高光，给银发边缘补冷光。增加有空间位置的林间斜光、微尘。 | [灯下](../05_render/preview/two_act_loop_v06/clip/f0089.png) 与 [暗部](../05_render/preview/two_act_loop_v06/clip/f0130.png) |
| [枫叶遮镜](../05_render/preview/two_act_loop_v06/leaf_v06.mp4) | 换焦时保留叶脉。近景落叶经过衣袖时继续虚化。叶片遮满镜头后进入道场。 | [第 222 帧](../05_render/preview/two_act_loop_v06/clip/f0222.png)，片段中点为 240 → 241 |
| [道场](../05_render/preview/two_act_loop_v06/dojo_v06.mp4) | 右侧月光与左侧火光分别影响手臂、衣褶和发丝。调整地板镜面反射、空气光与光圈，减轻远排壁火的颗粒。 | [第 310 帧](../05_render/preview/two_act_loop_v06/clip/f0310.png) 与 [第 408 帧](../05_render/preview/two_act_loop_v06/clip/f0408.png) |
| [烛光回石灯](../05_render/preview/two_act_loop_v06/return_v06.mp4) | 焦点从人物交给烛芯。将本版石灯首帧打包入和纸材质，再从灯窗退回枫林。 | [第 451 帧](../05_render/preview/two_act_loop_v06/clip/f0451.png)，片段中点为 480 → 1 |

渲染为 1920 × 1080，沿用原始分层素材。第二幕仍用[指定银发版本](../02_processed/dojo_cast_v05/source.png)的整个人物，来源为 1672 × 941。未重新生成脸、发型、服装或木剑。停用的第三幕和溪水木桥方案均未参与制作。V0.5 保留在原目录。

## 制作记录

1. [场景与材质](../scripts/finish_scene_v06.py) 从 V0.5 的两份工程分别生成 [枫林](../04_blender/scenes/shot01_maples_v08.blend) 和 [道场](../04_blender/scenes/shot02_moon_v08.blend)。使用 Cycles 自适应采样，枫林上限 20，道场上限 18。一次曝光的运动模糊快门为 0.45 帧。体积火焰仍依赖工程里的外部 VDB 文件，搬移时请保留素材目录结构。
2. [工程检查](../scripts/check_finish_v06.py) 逐帧读取变形后的人物网格、贴图坐标和镜头投影。复核两幕相机位置与对焦距离、道场人物和石灯首帧的打包内容。
3. [分区合成](../scripts/grade_loop_v06.py) 按人物透明度和实际投影区分发丝、五官与焦外区域。亮度曲线、冷暖光晕和降噪均在当前帧完成。未混合前后帧。无损 PNG 帧保存在同目录 raw 和 clip 子目录。
4. [输出与复核](../scripts/deliver_loop_v06.py) 用全部 480 张合成帧按原次序编码，取消旧版可变速度与相邻帧混合。两幕和两组转场在关键帧处拆分，无额外压缩。复核两档完整视频与四个片段的帧数、时间戳及片段顺序。

## 验证

[检查记录](../05_render/preview/two_act_loop_v06/checks.json)　[成片抽帧](../05_render/preview/two_act_loop_v06/overview.png)

| 版本 | 大小 | 平均码率 | 实际帧数 | 相邻帧时间 | 连续重复帧 |
| --- | --- | --- | --- | --- | --- |
| 1080p | 15.32 MB | 7.66 Mbps | 480 | 33.33 ms | 0 |
| 720p | 5.46 MB | 2.73 Mbps | 480 | 33.33 ms | 0 |

在 1080p 解码结果中，按 8 位 RGB 通道计算全画面平均绝对帧差。第 407、408、409 帧各自与前帧的差值为 2.40、2.37、2.39。第 408 帧附近无相机方向反转。枫叶遮镜的 240 → 241 为 0.72。

回环首轮输出中，和纸背光比石灯略亮。只对第 471–480 帧做渐进色彩补偿，使 480 → 1 的帧差由 4.20 降至 1.17。相邻 479 → 480 为 1.52，1 → 2 为 1.24。此项只衡量视频画面连续性，播放器重新起播的耗时另计。

## 4K 母版与 Web 壁纸包

- [4K 成片](../05_render/preview/two_act_loop_v06/two_act_loop_v06_4k.mp4)为 3840 × 2160、30 fps、480 帧、16 秒的无声 H.264，约 58.1 MB；[解码与帧差检查](../05_render/preview/two_act_loop_v06/uhd/checks.json)记录无重复帧，480 → 1 帧差 1.25。4K 原始序列仍由 `render_uhd_v06.py` 分段渲染，再由 `deliver_uhd_v06.py` 按同一投影合成。
- [Web 壁纸包](../06_wallpaper/SnowCamellia_4K.zip)是 `type: "web"` 的 Wallpaper Engine 本地项目：`index.html` 播放 `snow.webm`（VP9、3840 × 2160、480 帧、16 秒），画幅自适应，底部徽章可暂停/继续，并实现 `wallpaperPropertyListener` 暂停接口。打包入口见 [06_wallpaper/README.md](../06_wallpaper/README.md)。
- [package_web_v06.py](../scripts/package_web_v06.py)负责从 4K 成片重新生成 VP9 视频和 ZIP；[verify_release_v06.py](../scripts/verify_release_v06.py)校验全部交付物并生成 [发布清单](../05_render/preview/two_act_loop_v06/release.json)。当前 1080p、720p、4K、WebM 和 ZIP 的尺寸、帧数与 SHA-256 已登记。
- Wallpaper Engine 的导入、桌面显示、连续循环与资源占用仍未有本工程内的实机记录；[06_wallpaper/README.md](../06_wallpaper/README.md) 列有人工验收步骤。

## 重现流程

在工程根目录按下列顺序执行。环境为本机 Blender 5.3.1、OptiX、已有两个 Python 环境。道场打包灯光时需要本版枫林的第一帧。重跑会更新 V0.6 的相应输出，请保留手动修改的工程副本。

```powershell
& E:/blender/blender.exe -b 04_blender/scenes/shot01_stone_v06.blend -t 6 --python-exit-code 1 -P scripts/finish_scene_v06.py -- raw 1920 20 1 240
& E:/blender/blender.exe -b 04_blender/scenes/shot02_silver_v07.blend -t 6 --python-exit-code 1 -P scripts/finish_scene_v06.py -- raw 1920 18 241 480
& E:/blender/blender.exe -b 04_blender/scenes/shot01_maples_v08.blend -t 3 --python-exit-code 1 -P scripts/check_finish_v06.py
& E:/blender/blender.exe -b 04_blender/scenes/shot02_moon_v08.blend -t 3 --python-exit-code 1 -P scripts/check_finish_v06.py
& ./cv-retouch/.venv/Scripts/python.exe -B scripts/grade_loop_v06.py 1 480
& ./cv-retouch/.venv/Scripts/python.exe -B scripts/deliver_loop_v06.py
```

以上步骤已由 [制作工作流 V1](workflow.md) 定义成阶段。日常执行优先使用 `wf.cmd`：`run all` 按依赖顺序执行，`verify` 生成发布清单，已有基线可通过 [工作流状态](../logs/workflow/v06/state.json) 查询。
