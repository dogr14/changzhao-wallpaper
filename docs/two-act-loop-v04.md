# 雪椿道场 · 原片面部适配 V0.4

[原脸合成静帧](../05_render/preview/two_act_loop_v04/dojo_original_face.png) · [对照页](../05_render/preview/two_act_loop_v04/review.html) · [第二幕](../05_render/preview/two_act_loop_v04/dojo_v04.mp4) · [两幕循环](../05_render/preview/two_act_loop_v04/two_act_loop_v04.mp4)

## 静帧

[提示词和约束](../03_diffusion/dojo_face_v04/prompts.md)用于指导分割与合成。本轮没有让扩散模型生成面部。SAM 分别从原片「校直去雾_去手环.jpg」与 V0.3 光影参考图提取可见面区。按原始像素截取原片中从 (3400,1860) 开始的 1600 × 1860 区域。保留[原片透明面层](../02_processed/dojo_face_v04/source_face.png)及[目标图选区](../02_processed/dojo_face_v04/sam_target/overlay.jpg)。按统一比例和位移配准，交集边界避开遮挡。平滑光色适配后给暗部增加少量环境反光。脸缘渐变，眼鼻唇主体来自原片。

静帧保持 1672 × 941。差异仅在横向 805–927、纵向 423–587 的脸部区域，共 14162 个像素。详见[合成记录](../02_processed/dojo_face_v04/transfer.json)与[原片、参考、适配对照](../05_render/preview/two_act_loop_v04/source_comparison.png)。

## 动画

原动画直接使用 8256 × 5504 人物贴图。通过分割蒙版限定脸部光色，保留原人物几何与材质细节。V0.3 的扩散参考图与 Blender 画面在头发、手指和背景上有差异。动画里仅替换面部受光，烛台拉焦时淡出，保持原有虚化。第 242–453 帧局部重渲，以平滑光照差值合回原帧，保持原有颗粒。其余 PNG 逐文件与 V0.3 对照。石灯回拉、木剑、运镜和 16 秒时长保留。动态预览为 720p，30 fps，尚未测试 Wallpaper Engine 实机占用。

[场景](../04_blender/scenes/shot02_face_v06.blend) · [相机和景深检查](../05_render/preview/two_act_loop_v04/dusk_check.json) · [成片检查](../05_render/preview/two_act_loop_v04/checks.json)

## 复现

保留两份 SAM 选区和 V0.3 的渲染文件，按以下顺序复现。

```powershell
& ./cv-retouch/.venv/Scripts/python.exe scripts/dojo_face_transfer_v04.py
& E:/blender/blender.exe -b 04_blender/scenes/shot02_dusk_v05.blend --python-exit-code 1 -P scripts/dojo_face_uv_v04.py -- batch
& ./cv-retouch/.venv/Scripts/python.exe scripts/assemble_dojo_face_v04.py
& ./.venv-wallpaper/Scripts/python.exe scripts/export_dojo_face_v04.py
& E:/blender/blender.exe -b 04_blender/scenes/shot02_face_v06.blend --python-exit-code 1 -P scripts/check_dojo_face_v04.py
```
