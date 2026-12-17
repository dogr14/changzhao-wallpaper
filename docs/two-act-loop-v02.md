# 两幕循环 V0.2 · 道场退镜修复

[16 秒主循环](../05_render/preview/two_act_loop_v02/two_act_loop_v02.mp4) · [第二幕](../05_render/preview/two_act_loop_v02/dojo_v02.mp4) · [同步对照](../05_render/preview/two_act_loop_v02/retreat_compare.mp4) · [复核页](../05_render/preview/two_act_loop_v02/review.html) · [第二幕工程](../04_blender/scenes/shot02_wood_v04.blend)

## 卡顿位置

第 408 帧位于整片 13.57 秒、第二幕 5.57 秒。旧火炬场景继承下来的相机位置键仍留在 407 与 420 帧之间，相机横坐标从 46 毫米回跳到 12 毫米。随后相机加速追赶，影响了灯台出现时的运镜。旧版的时间戳均匀，原始渲染中已能测到回跳。

从保留木剑修正的第二幕 V0.3 工程移除第 408 帧的三个位置分量，让 Blender 重算前后曲线。新坐标为 48.54 毫米。原版工程保留。建场入口也会清理这组旧位置键。

## 复核

用同一组光流参数追踪两版解码图像。下表按本帧相对上一帧列出特征点位移中位数，单位为像素。

| 帧 | 旧版 | 修复版 |
|---|---:|---:|
| 407 | 0.18 | 0.49 |
| 408 | 6.54 | 0.51 |
| 409 | 0.16 | 0.52 |

[相机位置](../05_render/preview/two_act_loop_v02/camera.json) · [原版测量](../05_render/preview/two_act_loop_v02/v01.csv) · [修复后测量](../05_render/preview/two_act_loop_v02/v02.csv) · [解码记录](../05_render/preview/two_act_loop_v02/checks.json)

- 重渲 359–469 帧，共 111 帧。其余 369 帧的 PNG 与两幕 V0.1 逐文件相同。保留原有节奏、亮度曲线、单叶遮镜和和纸接回枫林的转场。
- 主循环 480 帧，第二幕 240 帧，均为 1280 × 720、30 fps。对照取两版解码后的第 379–438 帧，先原速再以四分之一速播放。两侧为完整画幅。
- 复核针对文件本身，尚未测试 Wallpaper Engine 实际播放负载。

## 从工程复现

在工程根目录执行以下命令。先保留 V0.1 的 PNG 与第二幕体积火焰素材。

```powershell
& E:/blender/blender.exe -b 04_blender/scenes/shot02_wood_v03.blend -t 6 --python-exit-code 1 -P scripts/fix_retreat_v02.py -- 359 469
& ./.venv-wallpaper/Scripts/python.exe scripts/two_act_repair_v02.py --prepare
& ./.venv-wallpaper/Scripts/python.exe scripts/two_act_repair_v02.py
& ./cv-retouch/.venv/Scripts/python.exe scripts/dojo_motion_v02.py
& ./cv-retouch/.venv/Scripts/python.exe scripts/dojo_motion_v02.py verify
& ./cv-retouch/.venv/Scripts/python.exe scripts/compare_retreat_v02.py
```
