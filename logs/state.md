制作工作流 V1　根目录 wf.cmd 统一管理 workflow.yaml 与 workflow/releases/v06.yaml 的九个阶段；现有产物登记为 adopted 基线并生成 05_render/preview/two_act_loop_v06/release.json。状态、日志、阶段依赖与新增版本方法见 docs/workflow.md 和 logs/workflow/v06/state.json。下一步改进优先级见 NEXT_STEPS.md。本次未重跑渲染。

两幕循环 V0.6　当前入口为 05_render/preview/two_act_loop_v06/review.html。枫林和道场原生 1080p 渲染，保留 V0.5 银发人物，按人物投影分区降噪。石灯首帧已打包进道场，最后 10 帧校正和纸光色。保留 720p 轻量版、4K 成片和 SnowCamellia Web 壁纸包。见 docs/two-act-loop-v06.md 和 05_render/preview/two_act_loop_v06/release.json。Wallpaper Engine 实机仍未有项目内记录。

两幕循环 V0.5　历史入口为 05_render/preview/two_act_loop_v05/review.html。第二幕已换成指定图完整人物，旧人像已从新版场景清除。见 docs/two-act-loop-v05.md。

两幕循环 V0.4　历史入口为 05_render/preview/two_act_loop_v04/review.html。第二幕原片面部适配，保留 V0.3 石灯回拉与景深。见 docs/two-act-loop-v04.md。

两幕循环 V0.3　历史入口为 05_render/preview/two_act_loop_v03/review.html。道场冷暖光与景深优化，烛光接入枫林右侧石灯，再从灯窗斜向后退。见 docs/two-act-loop-v03.md。沿用退镜修复，继续停用第三幕。

两幕循环 V0.2　历史入口为 05_render/preview/two_act_loop_v02/review.html。仅保留枫林与道场。已移除旧相机第 408 帧的回跳，重渲 359–469 帧，见 docs/two-act-loop-v02.md。当时的第二幕工程为 04_blender/scenes/shot02_wood_v04.blend。

两幕循环 V0.1　历史入口为 05_render/preview/two_act_loop_v01/review.html。第三幕已弃用，后续仅制作枫林和道场，相关工程和预览只作历史保留。第二幕结尾的和纸继续向左滑出，第一幕从右侧显影；480 帧 / 16 秒 / 720p / 30 fps。已解码复核 480 帧和两处转场。第 25–480 帧与 V0.9 的前两幕逐文件一致，见 docs/two-act-loop-v01.md。

三幕循环 V0.9　历史入口为 05_render/preview/shot03_gallery_v09/review.html。回到 V0.6 刀柄位置，远手反握，拇指在前下方。无标记原图修复见同目录 original_edit.png。见 docs/shot03-gallery-v09.md。

三幕循环 V0.8　历史入口为 05_render/preview/shot03_gallery_v08/review.html。远手指尖收回掌下。见 docs/shot03-gallery-v08.md。

三幕循环 V0.7　历史入口为 05_render/preview/shot03_gallery_v07/review.html。第三幕恢复，远手撑在柄顶。见 docs/shot03-gallery-v07.md。780 帧连播已解码，4K 视频与实机测试待完成。

夕照回廊 V0.6（第三幕，旧姿势）　历史入口为 05_render/preview/shot03_gallery_v06/review.html。光照贴图与原人物已打包至 04_blender/scenes/shot03_light_v06.blend，详见 docs/shot03-gallery-v06.md。已复核 4K 静帧、动态对照、单幕和三幕循环。

夕照回廊 V0.5　历史入口为 05_render/preview/shot03_gallery_v05/review.html。调整远手比例与指节遮挡，扩宽手腕和前臂，保持肘部位置、近手和全景构图。第 571–736 帧局部更新。见 docs/shot03-gallery-v05.md 和 03_diffusion/shot03_hand_v05/prompts.md。04_blender/scenes/shot03_grip_v05.blend 已打包回读。

夕照回廊 V0.4　历史入口为 05_render/preview/shot03_gallery_v04/review.html。第三幕失焦远手已分割、局部重绘并回贴到原尺寸人物贴图。04_blender/scenes/shot03_grip_v04.blend 已打包并回读。半速对照、单幕、三幕循环均已验证。视频为 720p 预览，另有第 674 帧 4K PNG。见 docs/shot03-gallery-v04.md。

夕照回廊 V0.3　历史入口为 05_render/preview/shot03_gallery_v03/review.html。第一幕原片木剑，第二幕形态键校正，第三幕按最终截图重建。原图、内置 ImageGen 贴图与提示词在 03_diffusion/ayaka_katana_v03。独立 Blender 工程、GLB、两个场景和 780 帧连播均已验证。详见 docs/shot03-gallery-v03.md。

三幕精修 · 朱廊夕照 V0.2　见 docs/shot03-gallery-v02.md。05_render/preview/shot03_gallery_v02/review.html 可切换原版和 A、B 新版。A 扩散织纹与 B 直接建模各完成 26 秒循环，另有 9 秒并排对照与两张 4K 静帧。两版 780 帧序列均通过检查，已解码核对。04_blender/scenes 下 shot01、02_sakura 的 A、B 工程为透明合成层，shot03_sakura 为完整回廊。默认展示 B，尚未定版。视频为 720p 预览，Wallpaper Engine 资源占用未实测。

第三幕 · 夕照回廊 V0.1　见 docs/shot03-gallery.md。05_render/preview/shot03_gallery/review.html 可看 10 秒第三幕、26 秒三幕连播与 7 秒转场复核。第三张原片已按 8256 × 5504 提取，02_processed/shot03_gallery/portrait.png。04_blender/scenes/shot03_gallery_v01.blend 已打包贴图。780 帧全部通过检查，742–749 帧朱柱完全遮挡。当前为 720p 预览，另有 674 帧 4K PNG。未实测 Wallpaper Engine。

第三幕 · 夕照回廊 R2　见 docs/shot03-tenshukaku.md 和 05_render/preview/shot03_study_r2/review.html。推荐构图 03_diffusion/shot03_tenshukaku_r2/C_gallery.png，空景 P_gallery.png。04_blender/scenes 下 shot03_perspective_r2.blend 为静态透视简模，shot03_post_study_r2.blend 为过柱回第一幕试镜，742–749 帧遮满，745→746 换景。原片 dc379e6714ee0eca6f26b0842b522b07.jpg 未修改。第三幕人物提取、完整运镜、成片循环尚未制作。

第二幕 · 雪椿道场 V0.3　04_blender/scenes/shot02_lantern_v03.blend 中门灯固定，人物转焦至灯芯，475–480 帧和纸覆盖镜头。两侧 14 盏壁炬仍依赖 shot02_fire/camp。视频见 05_render/preview/shot02_lantern，下有 8 秒单幕、16 秒连播与 12 秒新旧转场对照。详见 docs/shot02-lantern.md。V0.2 保留。

第二幕 · 雪椿道场 V0.2 火焰重做　04_blender/scenes/shot02_fire_v02.blend 外链 04_blender/assets/shot02_fire/camp 下的 200 帧 CC0 VDB。14 盏壁炬与贴镜火均已替换。05_render/preview/shot02_fire 下为 8 秒单幕、16 秒连播与左旧右新对照。详见 docs/shot02-fire.md 和 03_diffusion/shot02_fire_v02/prompts.md。保留旧版与第一幕。

第二幕 · 雪椿道场 V0.1　04_blender/scenes/shot02_dojo_v01.blend 为打包版，采用神里屋敷配紫色环境光。05_render/preview/shot02_dojo 下 shot02_dojo_v01.mp4 为 8 秒独立版，shot01_02_v01.mp4 为 16 秒两幕连播。第一幕截到第 240 帧，241–480 帧为新道场，475–480 帧火焰全遮挡。未采用旧溪水木桥。详见 docs/shot02-production.md。

第二幕 · 道场概念设计 R3　当前看 03_diffusion/shot02_dojo_r3。基于 R2 纵深壁炬图，分别使用稻妻·神里之纹和稻妻·雷电之纹名片做参考，生成 A 神里屋敷与 B 天守阁两套概念。双排火炬、木墙消失点和单团近火退镜保留。两案待选，尚未进入建模。详见 docs/shot02-dojo.md。

第二幕 · 道场概念设计 R2　已选 A 冷月木墙，增加两列顺透视向深处递减的壁炬。当前预览 03_diffusion/shot02_dojo_r2/A_torch_rows.png。C 仅参考退镜末段火焰构图，后续维持 R2 的两列壁炬。仍为扩散概念图。

第二幕 · 道场概念设计 R1　2026-12-16　溪水和木桥方案已弃用，后续不再修改或接入。第一幕用 shot01_cut_v05.mp4 的 1–240 帧，单叶之后直接进室内道场。两侧连续木墙向深处隐没到黑，缓慢退镜至前景火炬遮镜转场。03_diffusion/shot02_dojo_r1 保存三张扩散概念图和提示词，详见 docs/shot02-dojo.md。A 接 C 为建议，暂未定稿或建模。

V05 · 2026-12-16　当前工程 04_blender/scenes/shot01_detail_v05.blend，使用 DSC_2469 原尺寸人物贴图。材质、发梢与粉绳、呼吸、湿石溪水、分块背景和落叶已精修。第 240→241 帧单叶遮镜接无人木桥，未加入第二张人物照。05_render/preview/shot01_detail/review.html 可慢放和对照 V04。294 帧检查与三段视频解码通过。下一场景沿用 docs/shot01-detail.md 风格参数。循环、桌面实测待做。

Blender 准备阶段 · 2026-12-15
输入为 02_processed/probe 合成图层。04_blender/scenes/calibration.generated.blend 已打包并重开。两次构建各 5 个对象，中心固定于 x=480，基准 RGB 平均绝对误差 0，四帧无露底，1 与 601 完全一致。早期半透明偏差源于参考图混合空间，已改为线性合成。详见 docs/blender.md 和 05_render/preview/probe/checks.json。下一步选主片。GPU 渲染、实际人物、完整循环视频及实机播放待验。
V04 · 2026-12-16　当前使用 04_blender/scenes/shot01_bridge_v04.blend。第 240→241 帧单叶遮镜，接 A2 临溪木桥空镜占位，不插入第二张人物照。05_render/preview/shot01_bridge 下 shot01_cut.mp4 为 8 秒独立第一镜，shot01_bridge_v04.mp4 为 9.8 秒试接。复用 v03 前 236 帧，237–294 由 v04 重新渲染，三段解码检查通过。v03 举手照试接仅留档。

第一镜单叶转场 v03 · 2026-12-16
04_blender/scenes/shot01_maple_v03.blend 由 v02 另存。05_render/preview/shot01_leaves 下已验证 294 帧、30 fps，两段视频和路径检查。普通落叶增至 108 片，单叶在 240→241 遮镜，举手照试接 1.8 秒。第二镜正式制作和循环待做，详见 docs/shot01-maple.md。

第一镜空间版 v02 · 2026-12-15
DSC_2469 原尺寸 RGBA 和蒙版见 02_processed/shot01，WIC 像素复核通过。04_blender/scenes/shot01_space_v02.blend 打包后已重开，用 RTX 2060 OptiX 实渲。05_render/preview/shot01_space/review.html 可查九层、深度、灯光与 8 秒预览，240 帧无透明洞。下一步细化发梢、灯具、叶片和水面，背景仍为预览精度。尚未做三镜衔接或实机播放。详见 docs/shot01-space.md。



