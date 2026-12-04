# Forma 中文深度版 v2（forma-cn）

**纯 Rust 无头 3D 多面体建模引擎（原生二进制约 2.5 MB），专为 AI Agent 设计 —— CLI、WASM 与 MCP 服务器。**

## 为什么用这一版（全部为本机实测，口径见下方实测表）

- **更准**：v1 已把圆柱弦高误差从上游的 0.0048 压到 **0.0012**（体积误差 0.66%→0.15%）；v2 在此之上让球/圆环按半径自适应加密——球体体积误差再从 0.40% 降到 **0.21%**，且所有小特征按同一绝对弦高标准（约 **0.0006**）给段，不再一刀切。
- **更快**：单次建模求值毫秒级 —— 五孔法兰完整布尔约 **34 ms**、独立圆柱约 **1 ms**（本机共享限流 CPU 实测）；自适应分段让法兰面数比 v1 再降 **22%**、布尔耗时降约 **29%**，精度不降（中心孔弦高与 v1 同为 0.0006）。
- **更好看**：v2 内置渲染器新增**平滑着色**（Gouraud 法线插值），曲面不再一面一色；配 `tools-cn/render-showcase.sh` 一键出 2048px 成品图（材质 + 平滑 + ISO 视图），告别素模预览。
- **中文开箱即用**：中文技能说明 [`SKILL_CN.md`](SKILL_CN.md) 仅 **9.6 KB**（比上游英文版 10.8 KB 更紧凑），含已验证配方与 v2 质感/出图推荐用法；[`examples-cn/`](examples-cn/) **4 个中文注释示例全部实跑 WT=ok**。
- **可信**：严格模式默认开启，水密失败自动回滚；精度数字全部由仓库内 `bench-cn/` 脚本实测复现，不引用宣传口径。

> **来源与许可证**：本项目基于上游开源项目 [wrong-nebula/forma](https://github.com/wrong-nebula/forma)（v0.4.2）二次开发，许可证为 **GNU 通用公共许可证 v3.0 或更高版本（GPL-3.0-or-later）**，与上游一致，见仓库根目录 [`LICENSE`](LICENSE) 原文与 [`NOTICE`](NOTICE) 归属说明。本优化版的全部改动见 [`CHANGES_CN.md`](CHANGES_CN.md)。

Forma 用单个纯 Rust 二进制替代无头 Blender 在 AI Agent 工作流中的 3D 网格建模、布尔运算与工作室预览环节：声明式管道语言（`Forma-Pipe`）、语义边/面选择器、默认严格的水密流形 CSG 布尔、事务快照，以及内置的零 GPU 工作室渲染器。

---

## 本优化版的改动（相对上游 v0.4.2）

**v2（本版）**：
1. **自适应分段**：圆柱/圆锥/球/圆环/旋转体/空心管的默认分段不再一刀切，而是按图元半径求解「弦高误差 ≤0.0006」所需段数（小孔少段省面、大特征多段更圆）。上限按实测标定：v2 时布尔常用图元（圆柱/圆锥/旋转体/空心管）上限曾被自交问题压回 64；**v3 已修复内核布尔鲁棒性（细分重试＋无自交验收），上限正式升至 96**——圆柱体积误差 0.067%、弦高误差 0.000535，齿轮/螺栓阵列/法兰三用例 96 段下全过（详见 CHANGES_CN.md v3 节）；球/圆环上限 96。显式 `segs=` 行为不变。
2. **平滑着色**：内置渲染器在网格带 `smooth(角度)` 标记时改用法线插值（Gouraud）着色（此前只有 GLB 导出带平滑法线，预览图始终平直着色）。
3. **出图包**：[`tools-cn/`](tools-cn/) 提供成品图脚本与一键渲染流程（见「出图包」节）。
4. **示例与技能更新**：新增花瓶示例（subsurf 正确用法）；杯子/法兰示例加 `smooth()`；SKILL_CN 增补 v2 推荐用法一节。

**v1**：
1. **曲面精度提升**：上述图元的默认分段数由 32 提高到 64、弧管由 16 提高到 32（v2 已改为自适应，见上）。**一处有证据的例外**：齿轮中心孔的分段保留上游的 32 —— 实测它提到 64 后，会与 64 段的减重孔切割体交互、使上游齿轮啮合配方产生非流形结果（详见 [`CHANGES_CN.md`](CHANGES_CN.md)）。
2. **中文化**：本文件（中文说明）、[`SKILL_CN.md`](SKILL_CN.md)、[`examples-cn/`](examples-cn/) 中文示例。
3. 二进制内嵌语言规范（`forma spec`）中标注的默认分段数已同步更新。

> ⚠️ 注意：npm 官方源上的 `forma-3d` 包是**上游发布**的包，仍是旧默认值（32 段）。本优化版的精度改动在本仓库源码构建的原生二进制中生效；仓库内 `wasm/forma.wasm` 已按本仓库脚本（`npm run build:wasm`）重建并通过仓库自带 `npm test` 5/5 验证，同样含新默认值 —— 但通过 `npx -y forma-3d` 拉到的仍是上游包，不是本优化版。

## 我方实测（精度与性能）

测试环境：Linux x86_64 虚拟机（共享 1.5 核 CPU、约 8 GB 内存）、Rust 1.100.1、`cargo build --release`（CARGO_BUILD_JOBS=2）。上游口径为 npm WASM 包（`npx -y forma-3d`，默认 32 段），v1/v2 均为本仓库原生构建；几何指标经交叉验证：v2 二进制显式写 `segs=32` 时，圆柱体积与面数与上游**完全一致**，证明对照只差默认分段一个变量。eval 耗时为 CLI 自报值、5 次取中位；WASM 与原生运行时不同，跨运行时耗时仅供参考。完整方法与原始数据见 [`bench-cn/`](bench-cn/)。

| 指标 | 上游（默认 32 段） | v1（默认 64 段） | v2（自适应分段） |
|---|---:|---:|---:|
| 圆柱体积 vs 解析值 π 的相对误差（r=1, h=1） | 0.655%（vol 3.121） | 0.146%（vol 3.137） | 0.146%（vol 3.137，64 段封顶） |
| 圆柱表面弦高误差（r=1） | 0.004815 | 0.001205 | 0.001205（同 v1） |
| 球体体积 vs 解析值 4π/3 的相对误差（r=1） | — | 0.40%（vol 4.172，F=2048） | **0.21%**（vol 4.180，F=4095，91 段） |
| 法兰中心孔弦高误差（r=0.5） | 0.002408 | 0.000602 | 0.000602（同 v1） |
| 法兰小孔弦高误差（r=0.25，46 段） | 0.001204 | 0.000301 | 0.000583（按 ≤0.0006 绝对标准给段） |
| 法兰体积（解析值 2.5717） | 2.576（+0.17%） | 2.573（+0.05%） | 2.573（+0.05%） |
| 法兰面数 F / 圆柱面数 F | 676 / 34 | 1320 / 66 | **1026** / 66 |
| 法兰 eval 耗时中位（原生同运行时） | —（32 段 19.7 ms） | 48.2 ms | **34.2 ms** |
| 水密性 | WT=ok | WT=ok | WT=ok |

弦高理论值 r(1−cos(π/n)) 与各档实测逐项吻合。v2 的取舍一目了然：法兰精度与 v1 完全一致，面数却少 22%、布尔快 29%——因为小孔不再被一刀切地给 64 段，而是按同一绝对误差标准给 46 段；球/圆环则真正加密（上限 96）。圆柱类没能再加密的原因是内核布尔鲁棒性（见改动说明），不是分段公式的问题。v2 原始数据见 [`bench-cn/results-v2/`](bench-cn/results-v2/)。

## 出图包（v2 新增）

默认四视图预览是「素模」风格。需要展示/交付级图片时：

1. 脚本里给零件上材质：`| mat("brushed_steel", color=(...), metallic=0.9, roughness=0.25)`；
2. 管道末尾加平滑着色：`| smooth(30)`（布尔之后加，角度内法线平滑过渡、锐边保持）；
3. 单视图高清渲染：`forma eval --strict --render out.png --size 2048 --view iso 脚本.forma`，或直接跑一键脚本 `./tools-cn/render-showcase.sh`（产出法兰/杯子两张成品图到 `tools-cn/output/`，样例脚本也在 `tools-cn/`）。

---

## 功能

- **声明式 `Forma-Pipe` 语言：** 图元与运算干净地链式组合（`box | bevel | shell | cut`），语义选择器（`vertical`、`top_rim`、`bottom_rim`、`outer_rim`、`top`、`sides`），告别脆弱的整数顶点索引。
- **快速、水密的纯 Rust 内核：** 双精度多面体网格内核（水密流形多边形/三角形），BVH 局部化布尔（多孔图案自动分批与回退），Link-Condition 共面网格简化，保环倒角，抽壳/实体化，带折痕感知的 Catmull-Clark 细分，`pipe`、`loft`、螺旋 `thread`、`sweep`、`text3d`，以及 `pattern_linear`/`pattern_radial` 阵列。
- **空间约束与查询：** 相对放置（`| on(base)`、`| align(axis, min|center|max, val)`），精确 3D `clearance(a, b)`，2D `section(part, z)` 截面回路/面积查询，欧拉亏格（`g`）诊断。
- **零 GPU 渲染与蓝图：** 内置四视图（Front / Right / Top / Iso）工作室 PNG 渲染器（SSAO-lite + 深度轮廓 + 纯 Rust Deflate 压缩），以及带尺寸标注的 1200×900 矢量 SVG 工程蓝图（`forma draw`）。
- **通用导入、减面与导出：** 纯 Rust `.glb`（glTF 2.0 Y-up）、`.obj`、`.stl` 导入（`load("item.glb")`），保拓扑 QEM 网格减面（`| decimate(0.5)`），原生导出 `.glb`（PBR + LSCM/三平面 UV）、分面 ISO 10303-21 `.step`（水密平面实体；无解析圆柱/NURBS）、`.3mf`、`.stl`、`.obj`、`.svg`、`.png` 与 `.blend`（经可选 Blender 桥）。用 `units("mm")`（或 `forma eval --unit mm`；默认米）声明模型单位，`.3mf`/`.step` 携带单位，`.glb` 缩放为米，`.stl`/`.obj` 保留模型单位。
- **可选无头服务器（`forma-server`）：** 可选启用的 HTTP/1.1 worker crate（`cargo build --release -p forma-server`），对核心 `forma` CLI、`forma-mcp` 与 npm/WASM 包零影响。

---

## 快速上手

### 方式一 —— 从本仓库构建原生二进制（带本优化版全部改动）

```bash
# 需要 Rust 工具链（rustup 安装 stable 即可）
cargo build --release
./target/release/forma eval --strict --out flange.glb --render flange.png --draw flange.svg examples-cn/flange.forma
# 或把脚本从标准输入喂入：
./target/release/forma eval --strict --out flange.glb < examples-cn/flange.forma
```

### 方式二 —— npm 零安装（上游 WASM 包，旧默认值，仅供体验上游原版）

```bash
npx -y forma-3d eval --strict --out flange.glb --render flange.png <<'EOF'
flange = box(4, 2, 0.4)
  | mat("brushed_steel", color=(0.55, 0.68, 0.85), metallic=0.9, roughness=0.25)
  | cut(cyl(0.5, 1))
  | cut(cyl(0.25, 1), at=[(-1.4,-0.5,0), (-1.4,0.5,0), (1.4,-0.5,0), (1.4,0.5,0)])
section(flange, 0.0)
EOF
```

中文示例在 [`examples-cn/`](examples-cn/)：`flange.forma`（五孔法兰）、`hex-nut.forma`（六角螺母）、`mug.forma`（带把手杯子），均已用本优化版二进制实跑验证（WT=ok）。

---

## 给 AI Agent 用

Forma 可通过 **MCP**、**CLI**、**Agent Skill** 或 **GBNF 约束解码**接入：

- **中文 Agent Skill：** [`SKILL_CN.md`](SKILL_CN.md)（英文原版：[`SKILL.md`](SKILL.md)）
- **机器可读索引：** [`llms.txt`](llms.txt)
- **Agent 接入完整指南：** [`AGENTS.md`](AGENTS.md)
- **约束解码文法：** [`grammar/forma_pipe.gbnf`](grammar/forma_pipe.gbnf)（`forma spec --gbnf`）

### MCP 服务器配置（`forma-mcp`）

把 MCP 服务器（4 个工具：`eval`、`inspect`、`tx`、`export`）加到你的 MCP 客户端配置里。本优化版请指向本地构建的二进制；指向 `npx -p forma-3d forma-3d-mcp` 的是上游版本：

```json
{
  "mcpServers": {
    "forma": {
      "command": "/path/to/forma-cn/target/release/forma-mcp",
      "args": []
    }
  }
}
```

或直接用 shell 调用 CLI：

```bash
forma spec                                       # 打印紧凑语言规范
forma eval --strict --out out.glb script.forma   # 事务式 eval + 约 100 token 的空间差异报告
forma render --out preview.png script.forma      # 四视图工作室 PNG（零 GPU）
forma draw --out blueprint.svg script.forma      # 带尺寸标注的矢量工程蓝图
```

---

## 文档

从 [**文档中心（`docs/README.md`）**](docs/README.md) 开始，或直达：

| 目标 | 指南 |
|---|---|
| 一步步做出第一个水密零件 | [教程：第一个零件](docs/tutorials/first-part.md) |
| 接入 Claude Code、Cursor、Codex 等 Agent | [如何接入 AI Agent](docs/how-to/connect-ai-agents.md) |
| 在 JS、Edge、浏览器中嵌入 WASM | [如何嵌入 WASM/JS](docs/how-to/embed-wasm-js.md) |
| 部署 HTTP 服务器 | [如何部署](docs/how-to/deploy-http-server.md) |
| 单位与已有网格处理 | [单位与网格处理](docs/how-to/units-and-mesh-processing.md) |
| CLI 参数、退出码、原生与 WASM 一致性 | [参考：CLI](docs/reference/cli.md) |
| 语言、单位与格式矩阵 | [参考：语言与格式](docs/reference/language-and-formats.md) |
| MCP 模式、JS/TS/Edge API、HTTP 端点 | [参考：API](docs/reference/apis.md) |
| 设计 rationale、6-crate 工作区、事务内核 | [为何有 Forma](docs/explanation/why-forma.md) · [架构](docs/explanation/architecture.md) |

（文档正文为上游英文原文。）

---

## 关于基准数据

上游 README 中的对比基准（与 Blender 5.3 的速度/token/通过率等）为**上游作者自测口径**，本优化版未复测、原样保留在英文 [`README.md`](README.md) 中供参考。本优化版自己的实测只有上方「我方实测」一节与 [`bench-cn/`](bench-cn/) 中的数据，口径与环境已逐项注明。

---

## 贡献与路线图

- **贡献指南：** [`CONTRIBUTING.md`](CONTRIBUTING.md) —— 构建/测试命令、crate 布局与设计评审流程（上游英文）。
- **公开路线图：** [`ROADMAP.md`](ROADMAP.md)（上游英文）。
- **本优化版改动清单：** [`CHANGES_CN.md`](CHANGES_CN.md)。

---

## 许可证

GNU 通用公共许可证 v3.0 或更高版本（`GPL-3.0-or-later`）—— 见 [`LICENSE`](LICENSE) 原文。上游归属与二次开发说明见 [`NOTICE`](NOTICE)。
