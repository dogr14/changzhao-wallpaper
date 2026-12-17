# 灯下回望 · 两幕循环 V0.3

[4 秒石灯转场](../05_render/preview/two_act_loop_v03/return_v03.mp4) · [8 秒道场](../05_render/preview/two_act_loop_v03/dojo_v03.mp4) · [16 秒循环](../05_render/preview/two_act_loop_v03/two_act_loop_v03.mp4) · [光影对照页](../05_render/preview/two_act_loop_v03/review.html)

![灯台经过、和纸透光与石灯回拉](../05_render/preview/two_act_loop_v03/review_sheet.png)

## 道场

从[上一版](two-act-loop-v02.md)的第 310 帧出发，先写[提示词](../03_diffusion/dojo_return_v03/prompts.md)，用内置图像生成得到[光影参考](../03_diffusion/dojo_return_v03/target.png)。取参考图与原帧的低频光色比例，按实际相机投影回人物网格。人物原有的脸、手、衣褶和校直木剑继续使用原片。窗光沿银发和前臂外侧落下，壁火的反射跟随角色边缘，暖光随烛台接近略微增强。白衣暗处保留蓝紫色环境光。

[道场工程](../04_blender/scenes/shot02_dusk_v05.blend)逐帧沿用上版退镜位置。对焦距离参考眼睛附近的网格深度，背景壁火逐层散开。烛台进入近景后焦点从眼睛转向灯芯。渲染后对焦外区域另做轻微平滑，抑制散景中的火焰颗粒。工程沿用原有的外链体积火焰，迁移时保留 04_blender/assets/shot02_fire/camp。

## 石灯接回枫林

第 466–480 帧，和纸上的花纹逐渐失焦，透光材质接入石灯起始视角的发光面。第 1–58 帧由[枫林工程](../04_blender/scenes/shot01_stone_v06.blend)的 35 mm 固定镜头从灯窗前向后、向左退开。前半段焦点在灯窗，随后移到人物。第 1、15、30、45、58 帧灯室投影宽度约为 2802、1033、375、220、189 像素。近景自然越出画框，成片保留完整 16∶9 画幅。

原红柱后方加入一小段远林遮住离轴视角的空隙。一片过近的枫叶在第 1–7 帧暂时隐藏。第 59–240 帧直接复用两幕 V0.2 的原始 PNG。保留单叶转场，第三幕继续停用。

## 验证与复现

[视频检查](../05_render/preview/two_act_loop_v03/checks.json) · [石灯投影](../05_render/preview/two_act_loop_v03/stone_check.json) · [道场相机](../05_render/preview/two_act_loop_v03/dusk_check.json)

两幕共 480 帧，1280 × 720，30 fps。480 → 1 的解码 RGB 平均绝对差为 1.58。已回读两套工程，完整核对道场相机位置。当前为视频预览，尚未输出 4K 长片或测试 Wallpaper Engine 实机占用。

从工程根目录依次运行以下制作步骤。光影参考已保存在项目内。

```powershell
& E:/blender/blender.exe -b 04_blender/scenes/shot02_wood_v04.blend --python-exit-code 1 -P scripts/survey_return_v03.py
& ./cv-retouch/.venv/Scripts/python.exe scripts/bake_dusk_v03.py
& E:/blender/blender.exe -b 04_blender/scenes/shot01_detail_v05.blend --python-exit-code 1 -P scripts/stone_v03.py -- raw 1280 32 1 58
& E:/blender/blender.exe -b 04_blender/scenes/shot02_wood_v04.blend --python-exit-code 1 -P scripts/dusk_v03.py -- raw 1280 28 241 480
& ./.venv-wallpaper/Scripts/python.exe scripts/two_act_dusk_v03.py
& E:/blender/blender.exe -b 04_blender/scenes/shot01_stone_v06.blend --python-exit-code 1 -P scripts/check_dusk_v03.py
& E:/blender/blender.exe -b 04_blender/scenes/shot02_dusk_v05.blend --python-exit-code 1 -P scripts/check_dusk_v03.py
```
