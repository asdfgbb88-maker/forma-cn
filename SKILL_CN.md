---
name: forma-cn
description: 用 Forma（纯 Rust 无头 3D 建模引擎）在毫秒级创建、修改、检查、渲染并导出水密 3D 多面体模型。凡涉及 3D 网格/CAD 生成、机械零件、齿轮、壳体、螺纹、放样、管道、布尔运算，导出 .glb/.step/.3mf/.stl/.obj/.blend、四视图 .png 或 .svg 蓝图时使用。本中文版基于 wrong-nebula/forma（GPL-3.0-or-later）二次开发，v2 起默认分段改为按半径自适应（弦高误差目标 0.0006），并新增内置渲染平滑着色。
---

# Forma — 无头 3D 建模技能

Forma 把声明式管道语言 `Forma-Pipe` 求值为严格水密的多面体实体，单次 eval 约 1–50 ms，零 GPU。本版（v2）默认分段按图元半径自适应：小特征少段省面、大特征按弦高误差目标 0.0006 给段（布尔常用图元上限 64、球/圆环上限 96，上限为实测标定的布尔鲁棒性边界）；仍可 `segs=` 显式调节。

## 1. 接口（二选一）

**MCP（迭代建模首选）**：`forma-mcp` 原生二进制，或零安装 `npx -y -p forma-3d forma-3d-mcp`（上游 WASM 版，旧默认值）。4 个工具：
- `eval`：事务式执行 Forma-Pipe（`strict: true` 遇非流形自动回滚），返回约 100 token 的空间差异（`WT`、`NM`、`g`、`vol`、`bbox`、`size`、tags）；标量跨调用保留（随 `tx` 回滚）。
- `inspect`：只读查看场景不变量与包围盒；`topic` 可取 `deform|curves|uv|remesh|scene`。
- `tx`：状态控制：`checkpoint`、`rollback`、`undo`、`reset`。
- `export`：导出 `.glb`、`.step`、`.3mf`、`.stl`、`.obj`、`.svg`、`.png`（四视图）或 `.blend`（经 Blender 桥）；`scene: true` 把全部命名件一起导出/渲染。

**CLI（单次管道）**：
```bash
forma spec                 # 紧凑语言规范（约 485 token）
forma spec --gbnf          # GBNF 文法（约束解码用）
forma eval --strict --scene --out scene.glb --render preview.png --draw blueprint.svg < script.forma
```

## 2. 省 token 工作流

1. **整件批量写进 1–2 次 eval**：共享参数用标量（MCP 下跨调用保留），复用用宏 `def name(p1, p2=default) = expr` 与推导式 `[expr for i in range(n)]`；临时切割体加 `_` 前缀（`_tmp = ...`），不进场景导出。
2. **先定坐标与单位**：Z-up；数字默认米，毫米/英寸件开头写 `units("mm")`（或 `--unit mm`），使 `.3mf`/`.step` 尺寸正确（`.glb` 缩放为米，`.stl`/`.obj` 保留模型单位）。图元默认居中于原点，用 `at=` 或 `z0=` 放置（同给时 `z0=` 优先）。
3. **跳过例行检查点**：`strict: true`（默认）已在出错或水密失败（`WT!=ok`、`NM>0`）时自动回滚；仅在冒险的探索性修改前 `tx(action="checkpoint", tag="...")`。
4. **看差异报告验证，最后预览一次**：在 eval 输出里核 `WT=ok NM=0`、`bbox`/`size`、`vol`、亏格 `g` 与几何查询（`clearance(a, b)`、`section(part, z)`）；结尾才 `export({path:"preview.png", scene:true})` 一次。
5. **清理与导出**：`del("name")` 删件，再导出所需格式。

## 3. Forma-Pipe 语言要点

- 语法：`name = expr | op | op`（`|` 可跨行）；注释用 `#`。
- 宏：`def name(p1, p2=default) = expr`；推导式：`[expr for i in range(n)]`（`range` 支持 1–3 个参数，含 step）。
- 数学：`+ - * / sqrt sin cos tan asin acos atan atan2 abs pi`。
- 通用参数：`at=(x,y,z)` 或 `at=[(x,y,z), ...]`（批量）、`z0=Z`、`rot=(rx,ry,rz)`。

### 图元（括号内为本版默认值；segs=auto 表示按半径自适应）

| 图元 | 说明 |
|---|---|
| `box(sx, sy, sz, at=, z0=)` | 轴对齐盒 |
| `cyl(r, h, segs=auto, axis=x\|y\|z, at=, z0=)` | 圆柱（axis 不加引号，默认 z；`segs=6` 得六棱柱） |
| `cone(r0, r1, h, segs=auto)` | 圆台/圆锥 |
| `sphere(r, segs=auto)` | UV 球（纬向 = segs/2） |
| `torus(R, r, segs=auto)` | 圆环（大半径 R、小半径 r；小环 = segs/2） |
| `pipe(ro, ri, h, segs=auto)` | 空心圆管 |
| `gear(teeth, module=1.0, h=1.0, pressure_angle=20, bore=0)` | 渐开线直齿轮（0 号齿在 +X；啮合中心距 `m*(z1+z2)/2`，z2 偶数时齿轮 2 转 `180/z2` 度、奇数时 0 度） |
| `extrude2d([(x,y), ...], z0, z1, holes=)` | 闭合 2D 多边形拉伸，可带内孔 |
| `revolve([(r,z), ...], segs=64)` | 绕 Z 车削（自动在 r=0 闭合） |
| `loft([(z, [(x,y), ...]), ...], segs=24)` | 多截面平滑放样（segs 8..128） |
| `thread(r0, r1, pitch, turns, segs=28)` | 水密螺旋螺纹（segs 为每圈段数） |
| `arc_tube(center=(x,y,z), rx=, rz=, start=-90, end=90, r=0.08, segs=32)` | 弧形扫掠（把手类） |
| `tube([(x,y,z), ...], r=0.08, segs=12)` | 折线管道扫掠（segs 为环段数） |
| `text3d("TEXT", height=0.3, depth=0.08)` | 水密 3D 矢量文字 |
| `load("path.glb\|obj\|stl")` | 导入已有网格 |

### 运算与选择器

- **布尔**：`add(b, at=)`、`cut(b, at=)`、`intersect(b)`；`at=[...]` 走快速批量 CSG。
- **特征**：`bevel(edges, w, segs=1)`（选择器 `vertical`、`top_rim`、`bottom_rim`、`outer_rim`、`sharp`、`all`，勿猜整数边号）；`shell(t, open_top=true)` 抽壳；`subsurf(levels=1, crease=false)` 细分（`crease=true` 保锐边）；`extrude(faces, d)`、`inset(faces, amt, depth=0)`（面选择器 `top`、`bottom`、`sides`、`all`）；`mirror(x|y|z)`；`pattern_linear(n, step=)` / `array(n, step=)`；`pattern_radial(n, r=, axis=z)` / `radial(n, r=, axis=z)`；`decimate(ratio=0.5, faces=)` 减面保水密。
- **变换与相对放置**：`move(x, y, z)`、`rot(rx, ry, rz)`（度）、`scale(sx, sy, sz)`；`on(base)` 贴合基件顶面、`align(x|y|z, min|center|max, val)`、`align_z0(z)`。
- **材质/状态/查询**：`mat("name", color=(r,g,b), metallic=0.1, roughness=0.5)`、`color(r,g,b)`；`del("name")`；`section(part, z)` 截面回路数与面积；`clearance(a, b)` 两件最小距离。

## 4. 已验证配方

齿轮啮合（参数化装配）：
```forma
units("mm")
m = 2.0
z1 = 12
z2 = 24
h = 8.0
cd = m * (z1 + z2) / 2
def ring(n, r, z=0) = [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n)]
_hole = cyl(2.5, h + 4)
pinion = gear(z1, module=m, h=h, bore=3, z0=0)
  | mat("steel", color=(0.62, 0.68, 0.76), metallic=0.9, roughness=0.25)
wheel = gear(z2, module=m, h=h, bore=4, z0=0)
  | cut(_hole, at=ring(6, 13, h / 2))
  | rot(0, 0, 180 / z2)
  | move(cd, 0, 0)
  | mat("brass", color=(0.82, 0.66, 0.28), metallic=0.88, roughness=0.28)
```
之后一次导出两齿轮：`export({path:"gears.png", scene:true})` 与 `.glb` 同理。

五孔法兰：
```forma
flange = box(4, 2, 0.4)
  | mat("brushed_steel", color=(0.55, 0.68, 0.85), metallic=0.9, roughness=0.25)
  | cut(cyl(0.5, 1.0))
  | cut(cyl(0.25, 1.0), at=[(-1.4,-0.5,0), (-1.4,0.5,0), (1.4,-0.5,0), (1.4,0.5,0)])
section(flange, 0.0)
```

倒角抽壳壳体：
```forma
enclosure = box(3.0, 2.0, 1.0, z0=0)
  | bevel(vertical, 0.2, segs=3)
  | shell(0.15, open_top=true)
  | mat("anodized_teal", color=(0.18, 0.56, 0.60), metallic=0.7, roughness=0.35)
```

螺纹六角螺栓：
```forma
_head = cyl(0.7, 0.4, segs=6, z0=0)
_shank = thread(0.32, 0.42, 0.16, 6) | align_z0(0.38)
bolt = _head | add(_shank)
  | mat("titanium", color=(0.74, 0.78, 0.84), metallic=0.92, roughness=0.22)
```

杯子（抽壳 + 弧把手）：
```forma
_body = cyl(0.5, 1.0, z0=0) | shell(0.08, open_top=true)
_handle = arc_tube(center=(0.48, 0, 0.5), rx=0.26, rz=0.28, start=-85, end=85, r=0.065)
mug = _body | add(_handle)
  | mat("terracotta", color=(0.72, 0.36, 0.24), metallic=0.0, roughness=0.72)
  | smooth(35)
```
（本版自适应分段下此配方有 1 个 micro-sliver 警告，仍 WT=ok。）

## 4.5 v2 质感与出图推荐用法（实测结论）

- **平滑着色 `smooth(角度)`**：放在管道**末尾**（布尔不保留平滑标记）。角度 30–40 时曲面（孔壁、球、旋转体）在内置预览与 GLB 导出中平滑过渡、锐边保持平直。v2 内置渲染器已支持平滑法线插值着色，不再是一面一色的棱面感。硬表面件（六角螺母、齿轮）不要加 smooth 或用小角度。
- **细分 `subsurf(1)` 只用于单体有机形体**：旋转/放样单体（如花瓶）轮廓转折明显变圆润（见 `examples-cn/vase.forma`）；但**禁止**用于布尔拼装的硬表面件——实测杯子加 subsurf 后杯口起波浪、加 `crease=true` 直接自交回滚。subsurf 另有约 3–4% 体积收缩，精密件慎用。
- **出成品图**：脚本里给零件 `mat()` 上材质、末尾 `smooth()`，再用 `forma eval --strict --render out.png --size 2048 --view iso 脚本.forma`（或仓库 `tools-cn/render-showcase.sh`）出单视图高清成品图，比默认四视图素模预览更适合展示/交付。
- **分段不用管**：默认已自适应；只有要棱柱感（如六角头 `segs=6`）或刻意降面时才显式写 `segs=`。

## 5. 排错与最佳实践

- **穿透切削**：切割体务必比目标更高/更厚（如 0.4 厚板用 1.0 高圆柱切），避免共面掠切歧义。
- **并集重叠**：`add()` 拼接两实体时让它们略微重叠（约 0.02），不要零厚度贴面。
- **倒角顺序**：抽壳壳体先 `bevel(vertical, w)` 再 `shell(t)`。
- **多孔批量切**：坐标表（或推导式）传给 `cut(cyl(r, h), at=...)` 一次切完，比多次 `cut()` 更快、拓扑更干净。
- **保持场景整洁**：中间件加 `_` 前缀，或 `del("name")` 删除。
- **严格验证**：绝不交付未过 `--strict`（`WT=ok NM=0`）的网格；失败自动回滚，有效修改要撤销用 `tx(action="undo")`。
