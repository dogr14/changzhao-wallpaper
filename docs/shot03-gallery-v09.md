# 夕照回廊 V0.9 · 拇指在前下方的反握

[原图修复](../05_render/preview/shot03_gallery_v09/original_edit.png) · [修复前后](../05_render/preview/shot03_gallery_v09/original_compare.png) · [动画复核页](../05_render/preview/shot03_gallery_v09/review.html) · [Blender 工程](../04_blender/scenes/shot03_rest_v09.blend)

## 握姿与光线

回到金色柄头外露的构图。远手沿刀柄侧面包住紫色柄绳。小指在柄头侧，拇指在刀镡侧，从镜头前方压过食指下缘。左侧指节接夕阳，掌根与刀柄接触处压暗。脸旁的手沿用原版。

## 原图与工程

- 上传的无标记图片为 1672 × 941。以局部图和[提示词](../03_diffusion/shot03_hand_v09/prompts.md)调用 GPT 图像生成，得到[手部素材](../03_diffusion/shot03_hand_v09/repair.png)。本地只做分割、配准、合成和渲染。原尺寸 PNG 的差异限定在横坐标 694 至 808、纵坐标 596 至 699。新露出的指间柄绳由局部生成素材补齐。
- 动画从 V0.6 工程恢复完整柄头、吊坠和双穗。将分割后的指掌投回 8256 × 5504 人物贴图，指尖间露出原有三维刀柄。调整局部日光和阴影。人物采用原工程 2.5D 结构，动态版与上传的静帧在头发、面部和光影上仍有差异。
- 第 565–745 帧按相机位置局部重渲，合成到 V0.6 预览。第 738 帧起手部被前景遮挡，保留原帧。第 1–564 和 746–780 帧的 PNG 与 V0.6 按文件逐一比对。对照页展示的两侧均为 Blender 输出。
- 第 674 帧为 [3840 × 2160 单帧](../05_render/preview/shot03_gallery_v09/key/f0674.png)。第三幕和三幕循环为 1280 × 720，30 fps。未输出 4K 长片，未做 Wallpaper Engine 实机测试。

## 检查记录

[拇指遮挡](../02_processed/shot03_hand_v09/audit.json)覆盖 181 帧。沿拇指的斜向位置在刀柄上每帧抽取三个投影点，核对人物贴图不透明度和相机方向的前后顺序。抽样不能覆盖每处轮廓，另留[过程截图](../05_render/preview/shot03_gallery_v09/contact_sheet.png)和[半速对照](../05_render/preview/shot03_gallery_v09/hand_half_speed.mp4)。[整片检查](../05_render/preview/shot03_gallery_v09/checks.json)记录解码帧数、时长和循环接点。
