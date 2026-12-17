# Web 壁纸包 · SnowCamellia

[Wallpaper Engine 发布包](SnowCamellia_4K.zip)　[浏览器入口](SnowCamellia/index.html)　[工程工作流](../docs/workflow.md)　[发布清单](../05_render/preview/two_act_loop_v06/release.json)

## 文件

| 文件 | 说明 |
|---|---|
| `SnowCamellia/index.html` | Web 壁纸入口；4K VP9 视频、响应式画幅、暂停/继续装饰按钮、`wallpaperPropertyListener` 暂停接口 |
| `SnowCamellia/project.json` | Wallpaper Engine Web 项目声明，`type: "web"` |
| `SnowCamellia/preview.jpg` | 包内缩略图，768 × 432 左右的 16:9 画面 |
| `SnowCamellia/snow.webm` | 由 4K 成片编码的 3840 × 2160 VP9 视频，16 秒、30 fps |
| `SnowCamellia_4K.zip` | 可直接导入 Wallpaper Engine 的打包文件；含 `SnowCamellia/` 目录和上述四个文件 |
| `preview.jpg` | 工作区发布用封面，1280 × 720，含页面操作按钮 |

## 使用

在装有 Wallpaper Engine 的机器上：

1. 使用“从本地导入壁纸”或编辑器导入 `SnowCamellia_4K.zip`。
2. 选择 4K Web 工程并用目标分辨率预览。页面以 `object-fit: contain` 显示完整 16:9 画幅；非 16:9 屏幕由模糊放大层填边。
3. 单击底部中央的金色徽章可暂停或继续；Wallpaper Engine 通过 `wallpaperPropertyListener.setPaused` 暂停或继续播放。
4. 记录实际桌面分辨率、Windows 缩放、GPU/显存占用、循环观感、暂停/恢复行为。**当前工程没有 Wallpaper Engine 实机记录；本机未安装该软件。**

## 重新生成

常规打包由工作流阶段完成：

```powershell
.\wf.cmd run package_web --force
.\wf.cmd verify
```

需要单独控制编码或输出位置时：

```powershell
.\.venv-wallpaper\Scripts\python.exe scripts\package_web_v06.py
.\.venv-wallpaper\Scripts\python.exe scripts\package_web_v06.py --skip-encode
.\.venv-wallpaper\Scripts\python.exe scripts\package_web_v06.py --package-dir <目录> --zip-out <zip>
```

脚本从 `05_render/preview/two_act_loop_v06/two_act_loop_v06_4k.mp4` 以 libvpx-vp9（CRF 20、8 线程）重新编码 `snow.webm`，再用 `index.html`、`project.json`、`preview.jpg` 和视频生成 ZIP。`--skip-encode` 只重打包，不重新编码。重建会改变视频字节和 ZIP 哈希；强制重建后应重新执行 `wf verify`。当前发布包作为基线保留，工作流登记不代表其后可以无校验地覆盖。

本包不包含任何 Wallpaper Engine 运行库或许可；它只是可由 WE 导入的本地 Web 项目。第三幕不参与当前壁纸。
