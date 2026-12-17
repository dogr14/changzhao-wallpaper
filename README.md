# 从漫展场照到 Wallpaper Engine 动态壁纸

用真实 Cosplay 摄影作品制作可无缝循环的桌面壁纸。以 **Blender Python API（bpy）** 为核心，结合计算机视觉、局部扩散重绘和三维动画，尽量保留原片中的五官、神态、妆容与服装质感。

> **当前版本 · 两幕循环 V0.6**　[1080p 完整循环](05_render/preview/two_act_loop_v06/two_act_loop_v06.mp4)　[720p 轻量循环](05_render/preview/two_act_loop_v06/two_act_loop_v06_720p.mp4)　[4K 成片](05_render/preview/two_act_loop_v06/two_act_loop_v06_4k.mp4)　[Web 壁纸包](06_wallpaper/SnowCamellia_4K.zip)　[同帧对照与播放器](05_render/preview/two_act_loop_v06/review.html)　[制作和验证](docs/two-act-loop-v06.md)。枫林与道场共 480 帧，30 fps，16 秒。保留指定银发人物，重做光影、景深和两处转场的衔接。
>
> [枫林](05_render/preview/two_act_loop_v06/maples_v06.mp4)　[枫叶遮镜](05_render/preview/two_act_loop_v06/leaf_v06.mp4)　[道场](05_render/preview/two_act_loop_v06/dojo_v06.mp4)　[烛光回石灯](05_render/preview/two_act_loop_v06/return_v06.mp4)
>
> **工程化工作流**　[说明与命令](docs/workflow.md)　[下一步改进方案](NEXT_STEPS.md)　[协作分工](COLLABORATION.md)　[V0.6 发布定义](workflow/releases/v06.yaml)　[发布清单](05_render/preview/two_act_loop_v06/release.json)　[工作流状态](logs/workflow/v06/state.json)。统一入口 `wf.cmd`；阶段依赖、指纹跳过和校验规则见流程文档。
>
> **历史版本 · 两幕循环 V0.5**　[第二幕](05_render/preview/two_act_loop_v05/dojo_v05.mp4)　[16 秒循环](05_render/preview/two_act_loop_v05/two_act_loop_v05.mp4)　[发丝对照](05_render/preview/two_act_loop_v05/review.html)　[制作记录](docs/two-act-loop-v05.md)。第二幕整个角色采用用户指定的清晰银发版本。
>
> **历史版本 · 两幕循环 V0.4**　[原片面部适配](05_render/preview/two_act_loop_v04/dojo_original_face.png)　[面部对照](05_render/preview/two_act_loop_v04/review.html)　[第二幕](05_render/preview/two_act_loop_v04/dojo_v04.mp4)　[16 秒循环](05_render/preview/two_act_loop_v04/two_act_loop_v04.mp4)　[制作记录](docs/two-act-loop-v04.md)。静帧用原片面部合成，动画保留原片并适配光照。
>
> **历史版本 · 两幕循环 V0.3**　[石灯回拉 4 秒](05_render/preview/two_act_loop_v03/return_v03.mp4)　[16 秒循环](05_render/preview/two_act_loop_v03/two_act_loop_v03.mp4)　[道场 8 秒](05_render/preview/two_act_loop_v03/dojo_v03.mp4)　[光影对照](05_render/preview/two_act_loop_v03/review.html)　[制作记录](docs/two-act-loop-v03.md)。第一幕单叶遮镜进入道场，第二幕透过烛光接入石灯，退镜对焦枫林人物。第三幕已停用。
>
> **工程**　[道场](04_blender/scenes/shot02_moon_v08.blend)　[枫林石灯](04_blender/scenes/shot01_maples_v08.blend)　[提示词](03_diffusion/dojo_return_v03/prompts.md)　[早期退镜修复](docs/two-act-loop-v02.md)。溪水与木桥已弃用。Wallpaper Engine 实机播放待验证。
>
> **静态修图**　静态 CV 修图 v0.3 支持自动选区、高低频磨皮、区域液化、风格预设、推理缓存与原尺寸导出。常用流程见[场照精修指南](docs/studio.md)，可调用 [`$changzhao-retouch`](cv-retouch/skills/changzhao-retouch/SKILL.md)。细节见[部位修图](docs/parts.md)和[基础命令](docs/retouch.md)。

<details>
<summary>历史版本 · 第三幕与三幕循环（已停用）</summary>

> **三幕循环 V0.9 · 反握**　[原图修复](05_render/preview/shot03_gallery_v09/original_edit.png)　[分屏与半速对照](05_render/preview/shot03_gallery_v09/review.html)　[26 秒循环](05_render/preview/shot03_gallery_v09/loop_v09.mp4)　[制作记录](docs/shot03-gallery-v09.md)。第三幕恢复完整柄头，拇指朝镜头压在握姿下缘。
>
> **三幕循环 V0.8 · 掌下收指**　[同帧与半速对照](05_render/preview/shot03_gallery_v08/review.html)　[26 秒循环](05_render/preview/shot03_gallery_v08/loop_v08.mp4)　[4K 静帧](05_render/preview/shot03_gallery_v08/key/f0674.png)　[参考与工程](docs/shot03-gallery-v08.md)。第三幕保留掌根撑柄，藏起垂指和拇指。
>
> **三幕循环 V0.7 · 掌心撑柄**　[26 秒循环](05_render/preview/shot03_gallery_v07/loop_v07.mp4)　[分屏与半速对照](05_render/preview/shot03_gallery_v07/review.html)　[第三幕](05_render/preview/shot03_gallery_v07/gallery_v07.mp4)　[工程与复核](docs/shot03-gallery-v07.md)。当时为枫林、道场、回廊三幕循环，过柱回到第一幕。
>
> **夕照回廊 V0.6 · 人物光影（第三幕历史）**　[同帧分屏与动态对照](05_render/preview/shot03_gallery_v06/review.html)　[第三幕](05_render/preview/shot03_gallery_v06/gallery_v06.mp4)　[三幕循环](05_render/preview/shot03_gallery_v06/loop_v06.mp4)　[4K 静帧](05_render/preview/shot03_gallery_v06/key/f0674.png)　[提示词](03_diffusion/shot03_light_v06/prompts.md)　[工程与调研](docs/shot03-gallery-v06.md)。左侧夕阳、廊下冷色阴影及朱柱反光已绑定到原人物材质。视频为 720p 预览。
>
> **夕照回廊 V0.5 · 远手比例与透视**　[双手比例和掌腕特写](05_render/preview/shot03_gallery_v05/review.html)　[同帧对比](05_render/preview/shot03_gallery_v05/proportion_compare.png)　[三幕循环](05_render/preview/shot03_gallery_v05/loop_v05.mp4)　[4K 静帧](05_render/preview/shot03_gallery_v05/key/f0674.png)　[提示词](03_diffusion/shot03_hand_v05/prompts.md)　[工程与记录](docs/shot03-gallery-v05.md)。重新调整掌背、指节、手腕和前臂的体积，沿用原来的运镜。视频为 720p 预览。
>
> **夕照回廊 V0.4 · 远手修复**　[前后对照与播放器](05_render/preview/shot03_gallery_v04/review.html)　[半速对照](05_render/preview/shot03_gallery_v04/hand_half_speed.mp4)　[三幕循环 26 秒](05_render/preview/shot03_gallery_v04/loop_v04.mp4)　[4K 静帧](05_render/preview/shot03_gallery_v04/key/f0674.png)　[Blender 工程](04_blender/scenes/shot03_grip_v04.blend)　[复盘与分层素材](docs/shot03-gallery-v04.md)。仅重建第三幕失焦的手和腕部过渡。视频为 720p 预览。
>
> **夕照回廊 V0.3**　[交互模型与三幕试看](05_render/preview/shot03_gallery_v03/review.html)　[独立模型](04_blender/scenes/katana_study_v03.blend)　[GLB](04_blender/assets/katana_v03/ayaka_katana_v03.glb)　[26 秒连播](05_render/preview/shot03_gallery_v03/loop_v03.mp4)　[工程与记录](docs/shot03-gallery-v03.md)。前两幕使用原片木剑，道场已校正画面中的弯折。第三幕按新截图重建武士刀与双穗。
>
> **三幕精修 · 朱廊夕照 V0.2**　[同帧对照与播放器](05_render/preview/shot03_gallery_v02/review.html)　[左 A 右 B · 9 秒](05_render/preview/shot03_gallery_v02/compare_A_B_v02.mp4)　[B 直接建模 · 26 秒](05_render/preview/shot03_gallery_v02/loop_B_v02.mp4)　[A 扩散贴图 · 26 秒](05_render/preview/shot03_gallery_v02/loop_A_v02.mp4)　[4K 静帧](05_render/preview/shot03_gallery_v02/B/key/f0674.png)　[复盘与工程](docs/shot03-gallery-v02.md)。两版共用人物光照、回廊材质和运镜。视频为 720p 预览，建议先看道场第 310 帧和回廊第 674 帧。
>
> **第三幕 · 夕照回廊 V0.1**　[三幕循环 26 秒](05_render/preview/shot03_gallery/wallpaper_01_02_03_v01.mp4)　[第三幕 10 秒](05_render/preview/shot03_gallery/shot03_gallery_v01.mp4)　[分段与半速复核](05_render/preview/shot03_gallery/review.html)　[4K 静帧](05_render/preview/shot03_gallery/key/f0674.png)　[制作和复现](docs/shot03-gallery.md)。原片人物与 3D 侧廊已合成，过柱回到枫林。视频是 720p 预览。
>
> **第三幕 · 夕照回廊 R2**　[构图对比与透视线](05_render/preview/shot03_study_r2/review.html)　[主构图](03_diffusion/shot03_tenshukaku_r2/C_gallery.png)　[4 秒过柱试镜](05_render/preview/shot03_study_r2/return_to_forest.mp4)　[方案与工程](docs/shot03-tenshukaku.md)　[提示词](03_diffusion/shot03_tenshukaku_r2/prompts.md)。近檐、廊柱和栏杆已做独立透视简模。本条保留 R2 分镜和试镜记录。

</details>

## 0. 工程化工作流

当前版本从源场景到交付物的阶段定义在 [workflow/releases/v06.yaml](workflow/releases/v06.yaml)，统一入口为 `wf.cmd`：

```powershell
.\wf.cmd doctor
.\wf.cmd status
.\wf.cmd run all --dry-run
.\wf.cmd verify
```

阶段图、状态语义、日志、发布清单、环境约定和新增版本的方法见 [制作工作流 V1](docs/workflow.md)，后续优先级见 [下一步改进方案](NEXT_STEPS.md)，人机分工见 [协作分工](COLLABORATION.md)。当前 V0.6 的已有成片已登记为 adopted 基线；第三幕不在当前工作流中。

## 1. 从哪里开始

1. 准备一张最高质量的原片，优先选用 RAW 或未经压缩转发的照片。若有同一造型的其他机位，可一并提供，用于核对遮挡处的结构和纹理。
2. 记录角色与作品名、目标屏幕比例、桌面图标位置、希望保留和修改的细节。准备参考图时，注明喜欢的是配色、光线还是运动方式。
3. 将原片和下方的[总控提示词](#master-prompt)交给具备本地文件及 Python 执行能力的 ChatGPT 或 Codex 会话。先完成环境检查和原片分析。
4. 用同一构图对比三种静帧方案，选定方向后制作一个短片段，验证发丝边缘、镜头视差与遮挡补全。通过后再扩展到完整循环。

### 候选艺术方向

| 方向 | 保留与调整 | 优先验证 |
| --- | --- | --- |
| 写实摄影增强 | 保留场馆环境和原有光线，修饰干扰物，加入轻微发丝、衣料运动 | 肤色、表情和发丝是否自然 |
| 电影场景重构 | 保留主体，重新组织前中后景、明暗关系和景深 | 地面接触、投影方向和透视是否一致 |
| 角色世界观沉浸 | 结合角色设定设计环境、气候和局部特效 | 背景是否衬托人物，特效是否遮挡面部 |

## 2. 制作路线

默认采用 **2.5D 摄影投射 + 局部三维建模**。用贴合人物轮廓的简化网格承载原片纹理，把头发、丝带、饰品等需要独立运动的部分拆出来建模。背景分层后，镜头可以在有限范围内移动。

单张照片无法确定背面结构、真实距离和被遮挡的纹理。先在镜头运动的两个极端位置检查露底范围，再决定补图、补几何还是缩小镜头行程。若有多角度素材且需要明显环绕，再评估完整三维重建。

```mermaid
flowchart TD
    A[原片与参考图] --> B[视觉分析和静帧定调]
    B --> C[人像精修与色彩管理]
    C --> D[分层与精细抠图]
    C --> E[深度估计与相机匹配]
    D --> F[按需补全背景和纹理]
    D --> G[Blender 场景构建]
    E --> G
    F --> G
    G --> H[局部建模与动画]
    H --> I[渲染和合成]
    I --> J{视觉与循环验收}
    J -->|需要调整| G
    J -->|通过| K[Wallpaper Engine 实机测试]
```

### 工具分工

| 环节 | 候选工具 | 产物 |
| --- | --- | --- |
| 规划、编程和验收 | ChatGPT / Codex | 视觉分析、脚本、参数和迭代记录 |
| 图像处理 | Python、OpenCV、NumPy、Pillow | 工作副本、色彩参考、差异图 |
| 分割和抠图 | SAM、BiRefNet、ViTMatte | 人物及附件蒙版、含透明通道的分层图 |
| 空间和姿态分析 | Depth Anything、MediaPipe、DWPose | 相对深度图、面部和人体关键点 |
| 局部纹理补全 | ComfyUI、局部重绘模型、ControlNet | 干净背景、延展纹理、工作流和随机种子 |
| 三维构建 | Blender、bpy、bmesh、Geometry Nodes | 相机、网格、曲线、节点组和动画 |
| 渲染与编码 | Eevee、Cycles、Compositor、FFmpeg | 预览、序列帧、循环视频 |
| 部署 | Wallpaper Engine | 视频壁纸或独立的交互工程 |

这些工具可按需选用。先检查本机环境，再确定兼容版本。用户提到的 ChatGPT 6.3 Astra 的具体调用方式、工具权限和 API 可用性待核实。

建议使用独立 Python 环境运行 CV 和扩散任务，由 Blender 自带的 Python 运行建模脚本。两侧通过图像、蒙版和 JSON 文件交换数据。记录尺寸、裁切偏移、色彩空间、深度方向和相机参数，确保各层对齐。

## 3. 场景与运动设计

```text
Blender Scene
├── CAMERA
│   ├── Original_Camera       固定基准视角，供原片投射和比对
│   └── Animated_Camera_Rig   控制最终渲染镜头
├── CHARACTER
│   ├── Face_Projection
│   ├── Body_Proxy_Mesh
│   ├── Hair_Front / Hair_Back / Hair_Strands
│   └── Costume / Accessories
├── ENVIRONMENT
│   └── Foreground / Midground / Background / Sky
├── LIGHTING
│   └── Key_Light / Rim_Light / Volumetric_Light
└── EFFECTS
    └── Particles / Atmospheric_Fog / Special_Effects
```

| 部位 | 实现方式 | 检查重点 |
| --- | --- | --- |
| 面部、眼睛 | 保留原始投射纹理，按素材条件尝试眼神光变化或眨眼形态键 | 缺少可信闭眼纹理时省略眨眼 |
| 头发 | 前后分层，关键发束使用曲线和骨骼，发根固定 | 发梢有延迟，额头和耳侧无露底 |
| 肩胸与衣料 | 代理网格、骨骼、形态键，必要时烘焙布料模拟 | 呼吸轻微，领口、肩带与饰品保持接触 |
| 丝带与饰品 | 共享风场，按材质与重量设置惯性和相位差 | 不穿模，不同步机械摆动 |
| 光照与空气 | 局部轮廓光、体积雾、少量粒子 | 避免重复照亮原片已有的高光和阴影 |
| 镜头与背景 | 分层景深、小幅推进或横移 | 检查轮廓拉伸、画面边缘和图标可读性 |

## 4. 阶段与验收

| 版本 | 工作 | 通过条件 |
| --- | --- | --- |
| V0.1 | 环境检查、原片分析、三种方向预览 | 明确画幅、主体位置、动态范围和可用工具 |
| V0.2 | 静帧精修、调色、按需扩图 | 原片对照下五官和妆容一致，肤色可信 |
| V0.3 | 分层、深度估计、背景补全 | 将主体隐藏后背景连续，在黑白底检查发丝无明显色边 |
| V0.4 | 匹配相机、搭建代理网格 | 基准视角与原片对齐，极端视角无空洞 |
| V0.5 | 材质、光照与合成 | 人物与环境光向一致，暗部有细节 |
| V0.6 | 人物局部动画 | 短片预览无面部漂移、纹理滑动或穿模 |
| V0.7 | 环境、光效和镜头动画 | 动态有主次，特效不抢主体 |
| V0.8 | 完整循环预览 | 连播三个周期，接缝无跳动、闪烁或停顿 |
| V0.9 | Wallpaper Engine 导入和实机测试 | 目标屏幕裁切正确，记录帧率、GPU 和显存占用 |
| V1.0 | 最终渲染、整理工程 | 重新打开工程无缺失贴图，最终壁纸可播放 |

### 初始输出规格

| 参数 | 暂定值 |
| --- | --- |
| 画幅 | 3840 × 2160，16:9，按目标屏幕和原片调整 |
| 帧率 | 30 FPS，视硬件表现评估 60 FPS |
| 周期 | 20 秒，30 FPS 下共 600 帧 |
| 预览 | 先渲染低分辨率短片，再检查完整循环及高分辨率关键帧 |
| 交付 | 首版为循环视频，交互版按需另行制作 |

以第 1 帧为起点时，将第 601 帧设置为下一周期的起点，导出第 1 至 600 帧。检查第 600 → 1 帧的运动是否和相邻帧一样连续。物理模拟和粒子需要单独验证循环，必要时预滚、烘焙并混合周期边界。

视频版会将人物、光效和镜头运动一起渲染。若需要鼠标视差或音频响应，应保留独立的背景、人物、前景和效果层，在 Scene 或 Web 工程中实现交互并单独测试。

## 5. 可复制的提示词

<a id="master-prompt"></a>

### 5.1 总控提示词

```text
你负责将用户提供的漫展 Cosplay 原片制作成 Wallpaper Engine 动态壁纸。
同时承担摄影后期、计算机视觉、Blender 技术美术、Python 开发和视觉验收工作。
以 Blender Python API 为核心，按需调用 CV 工具和扩散模型。

项目输入
- 原片与参考图：[文件路径或本次上传的附件]
- 角色与作品：[可选]
- 目标屏幕和图标区域：[未提供时先按 16:9 构图预览]
- 必须保留的细节：[默认保留身份、五官、神态、妆容、服装与饰品]
- 希望调整的部分：[可选]
- 交互需求：[默认先做无缝视频]

工作原则
1. 原片只读，所有处理写入工作副本。保存可回退版本和参数。
2. 优先保留原始摄影质感。控制磨皮、重绘、辉光和运动幅度。
3. 将实测信息、视觉推断和待验证假设分开记录。
4. 有执行能力时直接编写、运行和修复脚本，查看实际输出。
5. 缺少工具或权限时说明受影响环节，继续可独立完成的工作。
6. 每阶段记录输入、产物路径、参数、验收结果、遗留问题和下一步。

阶段 0　环境检查
检查系统、CPU、GPU、显存、内存、磁盘空间、Blender 路径与版本、
Python 环境、计算后端、ComfyUI、可用模型、FFmpeg 和 Wallpaper Engine。
确认当前会话能否读写文件、启动 Blender、执行 Python 和查看渲染结果。

阶段 1　视觉分析
分析人物姿态、五官、发丝、服装、饰品、透视、光向、色彩、景深、
遮挡和桌面图标区域。标出应保护、可运动、需补全的区域。
比较写实增强、电影重构和角色世界观三种方向，说明难度与风险。
首次评审交付原图分析、构图预览、推荐方向和短片测试计划。

阶段 2　预处理
保留色彩配置，建立统一工作画布。提取人物、发丝、服装与饰品蒙版，
估计相对深度和关键点，输出可独立检查的 RGBA 图层及合成对照图。

阶段 3　局部生成
根据预期镜头范围生成缺失背景和纹理。使用局部蒙版保护原有细节。
记录模型、工作流、正负提示词、种子、采样和重绘参数。

阶段 4　三维构建
匹配原始视角，建立分层场景、代理网格、UV 和投射材质。
为需要独立运动的发束、衣料和饰品创建局部几何。
渲染基准视角和运动范围的极端视角，修复露底、拉伸及重复光照。

阶段 5　动画
根据实际素材选取呼吸、发丝、布料、饰品、光影、粒子和镜头运动。
使用统一风向、合理的惯性和相位差，检查循环的位置和速度连续性。

阶段 6　渲染合成
依次输出测试静帧、低分辨率短片、完整预览和最终序列帧。
检查穿模、透明边缘、闪烁、纹理滑动和循环接缝。发现问题后重新验证。

阶段 7　部署
编码并导入视频壁纸。需要交互时，使用分层素材另建 Scene 或 Web 工程。
记录目标机器的播放性能和裁切效果。

阶段 8　验收交付
将成品与原片并排检查，确认人物一致性、光影、运动及桌面可读性。
交付可编辑工程、脚本、分层素材、生成参数、成片和复现说明。
将尚未执行的检查明确标记为待验证。
```

### 5.2 Blender 建模与动画子提示词

```text
你负责 Blender 场景构建。先查询实际 Blender 版本，匹配可用 API 和节点接口。

- 按相机、人物、环境、灯光和特效组织 Collection。
- 使用模块化 bpy 脚本，将可调参数集中到配置文件。
- 仅更新脚本管理的对象，重复执行时避免重复生成，保留用户已有资产。
- 优先使用可编辑的修改器和节点组，分阶段另存 blend 文件。
- 保持投射相机固定，使用另一台相机测试镜头运动。
- 用原片叠加对照基准视角，检查眼角、下颌、肩线和服装轮廓。
- 区分颜色贴图和数据贴图，检查 Alpha 边缘以及原片光照与新增灯光的叠加。
- 为发根、布料固定点和饰品连接点设置约束，使用连续的周期运动。
- 为物理模拟保存缓存，单独验证跨周期的形状和速度变化。
- 建立预览和最终渲染配置。每完成一个主要步骤，输出实际渲染图并检查。
- 汇报生成文件路径、可调参数、已发现的问题和修复结果。
```

### 5.3 扩散模型局部重绘模板

先根据照片填写方括号中的内容。仅在对应蒙版内生成，保留原片作为对照。负面提示词按模型支持情况使用。

**背景补全**

```text
Photorealistic clean background plate of [environment].
Continue [specific surfaces and architectural lines] behind the subject.
Match the original perspective, camera height, depth of field,
[light direction], [color temperature] and photographic grain.
Preserve existing shadows and natural surface variations.
```

**背景补全负面提示词**

```text
additional people, duplicate subject, human silhouette, floating objects,
warped perspective, inconsistent shadows, repeating patterns,
oversaturation, visible seams, text, watermark
```

**人像局部精修**

```text
Retouch only [specific area] to correct [specific issue].
Preserve facial identity, proportions, expression, makeup, eye shape,
hairstyle, costume, natural pores and the original lighting.
Match the surrounding skin tone and photographic texture.
```

**服装纹理延展**

```text
Extend [fabric or accessory] into the masked area.
Continue the original weave, embroidery, seams and fold direction.
Match [material], local color, surface roughness and light direction.
Preserve the original costume design and pattern scale.
```

## 6. 建议工程目录

```text
CosplayWallpaper/
├── README.md
├── AGENTS.md                    长期制作约束
├── config.yaml                  画幅、相机、动画和渲染参数
├── requirements.txt             外部 Python 环境依赖
├── 00_original/                 raw、reference
├── 01_analysis/                 depth、segmentation、landmarks、reports
├── 02_processed/                portrait、masks、layers、color
├── 03_diffusion/                workflows、prompts、inpaint、textures
├── 04_blender/                  scenes、assets、materials、animations、cache
├── 05_render/                   preview、frames、final
├── 06_wallpaper_engine/         video、scene、web
├── scripts/
│   ├── inspect_environment.py
│   ├── analyze_image.py
│   ├── segmentation.py
│   ├── depth_estimation.py
│   ├── color_grading.py
│   ├── diffusion_pipeline.py
│   ├── build_scene.py
│   ├── build_character.py
│   ├── build_materials.py
│   ├── build_animation.py
│   ├── render.py
│   ├── validate.py
│   └── pipeline.py
└── logs/
```

以上是早期通用目录模板。当前工程实际使用 `06_wallpaper/`（Wallpaper Engine Web 项目）、`workflow/`（阶段引擎与发布定义）、`logs/workflow/`（运行状态、日志）和 `tests/`；当前目录与文件约定以 [制作工作流 V1](docs/workflow.md) 为准。

## 7. 最终交付清单

- [ ] 可编辑的 Blender 工程、关联资产与必要的模拟缓存
- [ ] Python 自动化脚本、环境版本、配置文件与复现步骤
- [ ] 摄影工作副本、分层贴图、蒙版、深度图和材质贴图
- [ ] 使用过的扩散工作流、提示词、种子与生成参数
- [ ] 预览、最终序列帧和无缝循环视频
- [ ] Wallpaper Engine 壁纸工程及实机测试记录
- [ ] 如选择交互版，附交互设置、分层资源和性能记录
