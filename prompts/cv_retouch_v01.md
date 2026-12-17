# 漫展场照 CV 修图 v0.1 · Agent 开发与操作提示词

> v0.1 已实现。当前调用方式和实测边界见 [修图指南](../docs/retouch.md)。下文保留开发目标，处理真实场照时可直接调用 `$changzhao-retouch`。

## 开发提示词

在当前 Windows 项目实现 scripts/retouch.py，供 Agent 通过命令行和 JSON 操作。只处理单张静态摄影。使用独立 Python 3.12、NumPy、opencv-python-headless、Pillow。禁止引入桌面界面、浏览器服务、常驻进程、GPU 推理及模型权重。照片留在本机。交付可运行代码、依赖清单、示例和实测结果。

### 调用约定

每次调用独立退出。所有路径支持中文。

```powershell
python scripts/retouch.py inspect --input "00_original/场照.jpg" --out 01_analysis/p01
python scripts/retouch.py preview --input "00_original/场照.jpg" --recipe 01_analysis/p01/v01.json --out 02_processed/p01/test01
python scripts/retouch.py export --input "00_original/场照.jpg" --recipe 01_analysis/p01/v01.json --out 02_processed/p01/final01
```

- inspect 读取 cv-retouch/config/retouch.default.json，以原片 SHA-256 和校正方向后的宽高填充 source，写出 v00.json、长边最多 1280 px 的 source.jpg 和 report.json。记录亮度分位数、黑白剪切比例、ICC 处理和尺寸。只做统计，不猜测人体位置。
- preview 读取 Agent 从 v00.json 派生的配方，输出同尺度 before_after.jpg、实际配方副本和报告。可选 --crop x,y,w,h 输出指定区域原尺寸对照，参数为校正方向后的原图像素。保留滤波与形变所需的周边像素，坐标始终相对整图。可选 --debug 输出选区叠图和变形网格。不生成整张全尺寸成片。
- export 从只读原片重算，输出全尺寸 retouched.png（内嵌 sRGB）、配方副本和报告。禁止从 JPEG 预览或上一次结果继续累加处理。
- stdout 只返回一行 JSON，包含 ok、输出路径、警告和耗时。失败返回非零退出码与具体错误字段。详细统计、环境版本、峰值内存及测量方法记入 report.json，无法测量时写 null。拒绝覆盖已有结果、哈希或尺寸不匹配、非有限值、未知字段、超范围参数和非法多边形。原片只读。

### 配方与算法

支持 8 位 RGB JPEG/PNG 和 RGBA PNG。预览在灰底上合成，导出保留透明度，形变按预乘 Alpha 插值。遇到 RAW 或更高位深需明确报错。校正 EXIF 方向，使用 ImageCms 将嵌入配置转换到 sRGB，无配置时注明假设。固定顺序为标准化、局部形变、局部磨皮、全图调色。所有效果默认关闭。配方版本即编辑历史，回退只需重放旧配方。

以校正方向后的左上角为原点，点 [x,y] 对应 [x×(宽−1),y×(高−1)]，取值 0 到 1。半径与羽化宽度按短边比例计算。protect、include、exclude 都是多边形列表，每个多边形至少三个不共线顶点。所有选区在原图上定义，皮肤及排除蒙版随形变同步重采样。protect 为固定锁定区，禁止推移和磨皮。全局调色仍作用于全图。

**局部形变**。warp.moves 按顺序记录局部推移。下面只示范语法，不是通用人体坐标。

```json
{
  "warp": {
    "moves": [{"start": [0.32, 0.52], "end": [0.324, 0.52], "radius": 0.08}],
    "protect": [[[0.2,0.4],[0.25,0.4],[0.25,0.6],[0.2,0.6]]]
  },
  "skin": {
    "include": [[[0.41,0.32],[0.46,0.32],[0.46,0.38],[0.41,0.38]]],
    "exclude": [], "strength": 0.2, "texture": 0.7, "radius": 0.003, "feather": 0.002
  }
}
```

每笔在当前画布上以终点为中心建立逆映射，圆内权重 (1−r²/R²)²，圆外为零。按实际像素距离限制位移不超过半径的 15%，超限报错并给出上限。多笔逆序合成采样坐标，局部使用 cv2.remap 对原始像素一次插值。锁定区外平滑过渡，越界或映射折叠则拒绝该配方。只调整指定部位，检查背景直线、饰品连接点和关节。

**磨皮**。范围为 include 并集扣除 exclude 与固定保护区。空选区或强度为零时跳过，绝不回退到全脸或全图。亮度通道做双边保边滤波，浮点计算差值，控制高频纹理回添。strength 与 texture 均为 0 到 1。向内羽化，强边缘降权。零权重区域直接保留输入像素，不默认美白。

**调色**。ev 范围 −3 到 3，其他色彩参数范围 −100 到 100，零为中性。线性 RGB 中曝光乘 2 的 EV 次方。warmth 与 tint 控制相对冷暖和绿洋红偏移。高光与阴影使用平滑权重。记录调色前后剪切比例。保持中性设置下的灰阶与颜色通道顺序。自然暖调和冷调可另存为纯调色配方。

### 资源控制

- 默认单进程，OpenCV 限 2 线程，关闭 OpenCL，数值库线程在导入前限制为 1。串行处理多张照片。无操作的模块直接跳过。
- JPEG 预览优先在解码阶段降采样，保持原图尺寸元数据用于坐标转换。局部磨皮和形变只分配受影响区域及必要边界的缓冲区。全图调色按 512 行分块，使用 float32 中间量，及时释放。禁止为每笔形变建立整图浮点坐标阵列。
- 仅在有必要时生成调试图与原尺寸裁片。分别实测预览和导出峰值内存、耗时，记录输入尺寸及线程设置。不要把分块大小当成总内存上限。

### 参考源码

- [scikit-image exposure.py](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/exposure/exposure.py) 参考值域与 Gamma 处理，无需安装 scikit-image。
- [Image Toolkit liquify](https://github.com/quick-open/image-toolkit/blob/main/imgtoolkit/effects_advanced.py) 参考 push 逆采样，自行实现保护与多笔合成。
- [BeautyCamera main.py](https://github.com/PerpetualSmile/BeautyCamera/blob/master/main.py) 参考双边滤波与差值处理，只借鉴算法。
- 若移植上游代码，记录提交、修改及适用许可证和署名。

### 自动验收

用合成灰阶、色卡、网格和带纹理的肤色块跑通三条命令。测试全关时逐像素等同标准化底图，未剪切灰阶增加 1 EV 后线性亮度约翻倍，网格单笔落点误差不超过 1 个原图像素。分别验证多笔形变、锁定区、空选区、局部边界、纹理参数、分块接缝及裁片与全图对应区域一致性。关闭调色时局部作用范围外像素不变。同环境重复导出解码像素一致。覆盖中文路径、EXIF 旋转、错误配方和原片只读测试。没有实拍素材时标注真人观感待验证。

## 每张照片的 Agent 操作提示词（脚本实现后使用）

只读原片，执行 inspect。读取报告和一张缩略图，按用户要求识别待调整的局部与必须保留的特征。复制 v00.json 为 v01.json，自行填写调色参数、推移点和皮肤多边形，用户无需标坐标。按实际照片定位，不复用示例坐标。无法可靠辨认的部位先查看局部原尺寸裁片，仍不确定则跳过并记录。

执行 preview。只查看前后对比和必要裁片，先检查肤色与高光，再检查毛孔、妆容、轮廓及背景直线。有问题时仅修改对应参数并另存新版本。通过后执行一次 export，核对尺寸、原片哈希、报告和最终局部效果。回复成片路径、实际改动及待确认项。避免粘贴整份日志和反复读取开发文档。
