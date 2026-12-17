# 夕照回廊 V0.7 · 掌心撑柄

[复核页](../05_render/preview/shot03_gallery_v07/review.html) · [三幕循环](../05_render/preview/shot03_gallery_v07/loop_v07.mp4) · [第三幕](../05_render/preview/shot03_gallery_v07/gallery_v07.mp4) · [半速对照](../05_render/preview/shot03_gallery_v07/hand_half_speed.mp4) · [4K 静帧](../05_render/preview/shot03_gallery_v07/key/f0674.png) · [工程](../04_blender/scenes/shot03_rest_v07.blend)

恢复枫林、雪椿道场、夕照回廊的 8 + 8 + 10 秒循环。沿用三幕版本的开头和过柱回林转场。[两幕剪辑](two-act-loop-v01.md)单独保留。

![旧版侧握与新版撑柄](../05_render/preview/shot03_gallery_v07/compare.png)

依据[参考图与提示词](../03_diffusion/shot03_hand_v07/prompts.md)，用 GPT 内置 ImageGen 生成局部手势。原图失焦，指尖位置是按姿态补绘的。SAM 分割后人工修轮廓，OpenCV 反投影到原尺寸人物与光照贴图。刀柄整体下移，压平原尖饰形成藏在掌下的柄帽，吊坠和双穗移至指尖下方。其余人物和光照沿用 V0.6。

[工程核验](../02_processed/shot03_hand_v07/audit.json)在第 565–745 帧检查柄头的三个投影点，543 个采样均落在不透明的掌部区域且位于人物层后方。使用现有 2.5D 视角，未模拟完整的三维手指受力。视频是 720p、30 fps 预览，4K 为第 674 帧静帧。

[配准](../scripts/rest_hand_v07.py) · [场景调整](../scripts/rest_scene_v07.py) · [投影检查](../scripts/check_rest_v07.py) · [视频导出](../scripts/export_rest_v07.py) · [解码检查](../05_render/preview/shot03_gallery_v07/checks.json)
