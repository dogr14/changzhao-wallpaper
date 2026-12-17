# 雪椿道场 · 清晰银发 V0.5

[第二幕](../05_render/preview/two_act_loop_v05/dojo_v05.mp4) · [两幕循环](../05_render/preview/two_act_loop_v05/two_act_loop_v05.mp4) · [同帧对照](../05_render/preview/two_act_loop_v05/review.html) · [工程](../04_blender/scenes/shot02_silver_v07.blend)

采用[指定图片](../02_processed/dojo_cast_v05/source.png)的完整人物，包含已还原的脸、发丝、发绳、服装、手和木剑。通过分割、轮廓校正和暖色发丝透明度提取制成[透明层](../02_processed/dojo_cast_v05/cast.png)。按第 310 帧投影回原动画网格，微调刘海深度。为退镜时出画的木柄上端补了延伸区。原相机、焦点变化、壁火和烛台继续使用。没有重绘人脸。

第 241–474 帧重新渲染人物所在区域。第一幕 240 帧 PNG 与 V0.4 一致。已回读工程确认新贴图打包且旧版人物贴图已清除，逐帧复核了相机、焦距平面和光圈。当前为 720p 30 fps 预览。工程沿用外链体积火焰，请保留原素材目录。

制作顺序为 cast_matte_v05.py、dojo_cast_v05.py（从 shot02_face_v06.blend 运行，参数 batch）、assemble_silver_v05.py、two_act_silver_v05.py，最后在新工程运行 check_silver_v05.py。
