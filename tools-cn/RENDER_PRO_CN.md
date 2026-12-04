# Forma 出图线 v3：Blender 影棚渲染（RENDER_PRO）

v2 的自带渲染器没有阴影、反射和环境光，成品图是「工程图感」。
v3 外挂 **Blender 4.2.9 LTS 无头渲染（Cycles CPU）**：Forma 只负责建模并导出 GLB，
Blender 自动布影棚景——三点布光＋顶部柔光板＋地面承接阴影＋环境反射——
出可直接当视频封面/素材的产品图。

## 一键用法

```bash
# 输入可以是 .forma 脚本(自动先导出 GLB)或现成的 .glb
tools-cn/render-pro.sh <输入.forma|.glb> <输出.png> [分辨率=1024] [采样=64] [方位角=35] [俯仰角=24]

# 本仓库样例(法兰 + 杯子)
tools-cn/render-pro.sh tools-cn/flange-showcase.forma tools-cn/output-pro/flange-pro.png
tools-cn/render-pro.sh tools-cn/mug-showcase.forma    tools-cn/output-pro/mug-pro.png
```

- 产物：`tools-cn/output-pro/`；GLB 中间件在 `tools-cn/models/`；每次渲染的
  Blender 完整日志在 `tools-cn/logs/<图名>.blender.log`（含 `RENDER_DONE` 行才算成功）。
- 换角度：方位角 35 是右前方斜视；正面图方位角 0、侧面 90；俯仰角 24 是微俯视。

## 布景构成（studio_render.py）

| 元素 | 参数 | 作用 |
|---|---|---|
| 主光 Key | 面积光 560W，右上前方 | 主照明＋柔和投影 |
| 补光 Fill | 面积光 140W，左前方 | 提亮暗部、压对比 |
| 轮廓光 Rim | 面积光 720W，正后上方 | 勾边、给金属拉反射条 |
| 顶部柔光板 | 面积光 200W，正上方 | 顶面高光带 |
| 世界环境 | 近白微蓝灰，强度 0.25 | 环境反射来源 |
| 地面 | 浅灰粗糙平面 | 承接真实阴影 |
| 相机 | 50mm，按模型包围盒自动取景 | 任意尺寸模型免调 |
| 色彩 | AgX + Medium High Contrast，曝光 −0.35 | 防高光溢出 |
| 降噪 | OpenImageDenoise + 自适应采样 | 64 采样即干净 |

灯光能量与距离都按模型包围盒对角线缩放，大小模型用同一套参数。

## 关键坑：颜色必须做 sRGB→linear 校正

Forma 的 `mat()` 颜色按 sRGB 习惯给值（如陶土色 `0.72, 0.36, 0.24`），
而 glTF/Blender 把 `baseColorFactor` 当**线性空间**值。不校正时颜色被整体
提亮冲淡（陶土变粉白、钢蓝变浅白），光靠压曝光治不好。
`studio_render.py` 在导入后逐材质把 Base Color 做 sRGB→linear 转换，
渲染结果即与 Forma 自带渲染的色感一致。此校正只对导入的模型材质做，
布景自建材质（地面/灯光）不受影响。

## 本机性能与限制（实测，2026-12-04）

- 机器：共享 CPU（约 1.5 核）、内存 7.9GB。脚本固定 2 线程渲染。
- 1024×1024 / 64 采样：法兰、杯子各约 **4 分 40 秒**；512×512 / 32 采样约 45 秒
  （调角度、试颜色时先用小图）。
- 内存：Blender 场景峰值约 90MB，全程系统可用内存最低 872MB，未触发低内存风险。
  渲染前可用内存 <300MB 时先等其他任务结束或降到 512 分辨率。
- Eevee 引擎需要 GPU/OpenGL，本机无头环境不可用，故选 Cycles CPU；
  有 GPU 的机器把 `studio_render.py` 里引擎与设备改回 Eevee/GPU 可快一个量级。
- 金属材质（metallic 高）主要靠环境与灯板反射，本布景的反射条来自
  Rim/Top 两块面积光；想要更强的镜面感可加大 Rim 能量或给世界换 HDRI
  （本版未引入外部 HDRI 文件，保持零外部素材依赖）。

## Blender 安装（本机已装好）

官方站 `download.blender.org` 在本机网络被拦（403），改走镜像：

```bash
cd tools-cn/blender-dl
curl -sSL -o blender.tar.xz \
  https://mirrors.ocf.berkeley.edu/blender/release/Blender4.2/blender-4.2.9-linux-x64.tar.xz
tar -xf blender.tar.xz   # 约 340MB, 解压后约 1GB
```

`render-pro.sh` 默认在 `tools-cn/blender-dl/blender-*/blender` 找可执行文件，
也可用环境变量 `BLENDER_BIN` / `FORMA_BIN` 覆盖路径。
