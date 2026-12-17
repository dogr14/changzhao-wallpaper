# Blender 开工记录 · 2026-12-15

## 本机复跑

从 E:\changzhao 执行。使用独立的 Python 3.12 虚拟环境，依赖锁定在 requirements-wallpaper.txt。迁移时用 Python 3.12 创建 .venv-wallpaper 并安装该文件中的依赖，修改 config.yaml 的 blender 路径。

```powershell
.\.venv-wallpaper\Scripts\python.exe scripts\inspect_environment.py
.\.venv-wallpaper\Scripts\python.exe scripts\probe.py
```

环境探测使用本机 NVIDIA 工具。Blender 5.3.1 内置 Python 3.13.13。RTX 2060 6 GiB 可被 OptiX 枚举。测试用 Cycles CPU 单采样和最近邻贴图，便于检查像素对齐。正式渲染前另测 GPU 显存与速度。FFmpeg 由 imageio-ffmpeg 提供。Wallpaper Engine 尚未实测。

## 校准工程

打开 04_blender/scenes/calibration.generated.blend，按小键盘 0 进入相机视图，切到渲染预览。第 1 帧为基准，第 151、451 帧为横移极值。投射基准相机不动，运动相机用水平偏移锁定中层。镜头 50 mm、传感器宽 36 mm，背景放大 10%。深度和镜头为合成测试值。脚本会重建该文件和各 probe 目录中的测试产物，手工改动请另存。

01_analysis/probe/manifest.json 仅描述生成的校准图层，原片哈希为空。检查 PNG 尺寸、RGBA、哈希、深度顺序、坐标及颜色约定。05_render/preview/probe/checks.json 记录基准误差、三层横坐标、四帧透明度下限及接缝附近位移。半透明合成在线性空间计算。标记采样点针对当前 960×540 测试图设置。改动图形或分辨率后需检查取样位置。

## 下一阶段

1. 指定主片后，记录文件哈希、色彩配置、原图到画布的变换与桌面留白。同构图比较写实、电影、世界观三张小样。
2. 按路线 A 输出人物、背景和前景。黑白底检查发丝，回贴对照眼角、下颌和肩线。按两个极值的实际暴露区域补背景。
3. 如需局部立体运动，按路线 B 做躯干代理和一束发丝或丝带。固定根部，逐段延迟，先出 960×540、30 fps 的 3 秒短片。检查接触点、纹理滑动和穿插。
4. 完整周期 20 秒。只输出 1–600 帧，601 用于核对。连播三轮后测 4K 极值帧，再编码和实机验收。
