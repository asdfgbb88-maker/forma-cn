# 改动清单（forma-cn 相对上游 wrong-nebula/forma v0.4.2）

本文件按 GPL-3.0 的要求记录本二次开发版本（下称「本版」）相对上游的全部改动。
上游：https://github.com/wrong-nebula/forma （v0.4.2）。许可证不变：GPL-3.0-or-later，
根目录 `LICENSE` 原文未做任何修改。上游归属见 `NOTICE`。

## 一、源码改动：曲面图元默认分段数提升

目的：圆/弧以多边形逼近，默认 32 段时弦高误差约为半径的 0.48%（r=1 时 0.004815）；
提到 64 段后降为约 0.12%（实测 0.001205），体积误差同步下降。用户显式传 `segs=` 时
行为不变，只改默认值。改动共 16 处：

### crates/forma-lang/src/pipeline.rs（Forma-Pipe 主语言路径，8 处）
| 行 | 图元 | 旧默认 | 新默认 |
|---|---|---:|---:|
| 1197 | nurbs（NURBS 路径分段） | 32 | 64 |
| 1286 | cyl（圆柱） | 32 | 64 |
| 1308 | cone（圆台/圆锥） | 32 | 64 |
| 1325 | sphere（球，经向；纬向随之为 segs/2=32） | 32 | 64 |
| 1335 | torus（圆环，大环；小环随之为 segs/2=32） | 32 | 64 |
| 1347 | revolve（旋转体） | 32 | 64 |
| 1362 | arc_tube（弧管，弧向分段） | 16 | 32 |
| 1409 | pipe（空心圆管） | 32 | 64 |

### crates/forma-lang/src/compact.rs（紧凑语言路径，5 处）
| 行 | 图元 | 旧默认 | 新默认 |
|---|---|---:|---:|
| 91 | cyl | 32 | 64 |
| 113 | cone | 32 | 64 |
| 133 | sphere | 32 | 64 |
| 150 | torus | (32, 16) | (64, 32) |
| 181 | arc（弧管） | 16 | 32 |

### crates/forma-lang/src/lib.rs（二进制内嵌语言规范文本，3 处）
| 行 | 内容 | 旧 | 新 |
|---|---|---:|---:|
| 76 | spec 中 cyl 签名标注 | segs=32 | segs=64 |
| 77 | spec 中 revolve 签名标注 | segs=32 | segs=64 |
| 99 | 扩展 spec 中 nurbs 标注 | segs=32 | segs=64 |

（`forma spec` 输出已实测显示 segs=64。）

## 二、试改后退回的改动（如实记录）

- `crates/forma-core/src/primitives.rs` 第 1059 行齿轮中心孔分段 `bore_segs`：
  曾由 32 改为 64。实测发现：当齿轮坯中心孔为 64 段、且减重孔切割圆柱同为 64 段
  （本版新默认）时，两者交互使上游 SKILL.md 的齿轮啮合配方（wheel 件）产生非流形
  结果（NM=1, B=2，strict 回滚），仓库自带 `npm test` 冒烟随之失败。二分定位确认：
  切割体单独用 32/48 段时通过、≥64 段失败；中心孔退回 32 后（切割体仍为 64 段）
  配方通过。故 `bore_segs` **保留上游值 32**，该文件与上游逐字节一致。
  代价：齿轮中心孔的圆度不提升（其弦高误差仍为孔半径的约 0.48%）。

## 三、明确未改的默认值（保持上游，附原因）

以下默认值不属于「32→64 / 16→32」的映射范围，本版未动，仍与上游一致：
- bezier 路径分段默认 24（pipeline.rs:1188）
- loft 放样分段默认 24（pipeline.rs:1447）
- thread 螺纹每圈分段默认 28（pipeline.rs:1456）
- tube 折线管环段默认 12（pipeline.rs:1375、compact.rs:200）
- arc_tube 截面环段写死 12（pipeline.rs:1364、compact.rs:186）
- sphere/torus 纵向段数公式 `(segs/2).max(12)`（随经向默认值自动变为 32，未改公式）

另：上游 `SKILL.md`（英文）正文仍标注 `segs=32` 且其杯子配方显式写 `segs=32`，
该文件为上游文档、本版未改；中文口径以 `SKILL_CN.md` 为准。

## 四、构建产物

- `wasm/forma.wasm`：已按仓库自带脚本 `npm run build:wasm`
  （`cargo build --profile wasm-release --target wasm32-unknown-unknown -p forma-wasm`）
  从本版源码重建，含新默认值；本机未装 `wasm-opt`，脚本按其自身逻辑跳过 -Oz 压缩步。
  重建后 md5 `f9c6d087abb7a508dcedc58840864880`（上游出厂为
  `de31ddc5ce8fabc7f56326b741908c4f`），体积 893,491 字节。
  验证：本地 `node bin/forma.mjs` 跑法兰脚本得 F=1320、vol=2.573（与原生构建一致）；
  仓库自带 `npm test` 冒烟 5/5 全部通过。

## 五、新增文件（均为本版新增，不修改上游任何文件）

- `README_CN.md`：中文说明（含我方实测数据与口径）。
- `SKILL_CN.md`：中文技能说明，8,183 字节（上游 SKILL.md 为 10,762 字节）。
- `CHANGES_CN.md`：本文件。
- `NOTICE`：上游归属与许可证说明。
- `examples-cn/flange.forma`、`examples-cn/hex-nut.forma`、`examples-cn/mug.forma`：
  带中文注释的示例，均已用本版原生二进制实跑（结果见下）。
- `bench-cn/`：精度对比脚本（`cyl.forma`、`flange.forma`、`cyl-explicit32.forma`、
  `measure.py`、`run_bench.py`、方法说明 `README.md`）与结果
  （`results/result-before-wasm.json`、`results/result-after-native.json` 及导出 GLB）。

## 六、已知副作用与验证结果摘要

- **micro-sliver 警告**：本版默认下，上游杯子配方（见 examples-cn/mug.forma）产生
  1 个 micro-sliver 面警告；齿轮啮合配方 wheel 件产生 8 个。均为警告而非失败：
  结果仍 `WT=ok`、strict 通过。成因是高分段曲面与近切相交面的固有产物；
  上游 32 段默认下这两条配方无此警告。
- **测试**：`cargo test --release -p forma-core -p forma-lang --no-fail-fast`：
  共 88 个测试，其中 86 个功能测试全部通过。仅 2 个墙钟时限型性能测试
  （`overlap_check_is_near_linear_on_thousands_of_shells` 限 1.0s、
  `strict_eval_path_on_slivers_is_fast_and_ok` 限 2.0s）在本机（共享限流 CPU）
  超限失败；**未改动的上游原版在本机跑同一测试同样失败**（1.22s / 2.33s，
  与本版 1.20s / 2.32s 相当），属环境问题、与本版改动无关。
- **示例实跑**（本版原生二进制）：flange WT=ok（g=5，截面 6 回路）；
  hex-nut WT=ok（g=1）；mug WT=ok（g=1，含上述 1 个 sliver 警告）。

## 七、未改动声明

除上述文件外，仓库其余文件（含 `LICENSE`、`README.md`、`SKILL.md`、全部文档与
测试）与上游 v0.4.2 逐字节一致（以目录 diff 核对，差异仅上述清单）。

---

# v2 改动（forma-cn v2，相对 v1）

## 八、自适应分段（质感包 1）

`crates/forma-lang/src/pipeline.rs` 新增 `adaptive_segs(radius, lo, hi)` 与常数
`ADAPTIVE_SAGITTA = 0.0006`：不写 `segs=` 时，按「整圆弦高误差 ≤0.0006（模型单位）」
由半径反解段数 `n = ceil(π / acos(1 − 0.0006/r))`；显式 `segs=`（关键字或位置参数）
行为不变。`compact.rs` 同步。内嵌 spec 文本（lib.rs）默认值标注改为 `segs=auto`。

各图元上限（cap）与实测标定过程（重要，如实记录）：
- 初版上限：圆柱/圆锥/旋转体/空心管 96、球/圆环 96。实测 SKILL 齿轮啮合配方
  （减重孔切割柱 r=2.5）在 96 段下自交回滚（v1 的 64 段通过）→ 上限降到 80。
- 80 时齿轮配方通过，但仓库自带测试 `test_list_comprehensions_in_at_and_extrude2d`
  （坯 cyl(18)＋中心孔 cyl(5)＋6×螺栓孔 cyl(1.8) 环列）自交失败。二分实测：
  三方任一单独 80 均通过、多方同时 72/80 失败、混合段数通过——属内核布尔在
  特定段数组合下的鲁棒性悬崖，无简单规律可绕。
- **最终上限：圆柱/圆锥/旋转体/空心管 64（=v1 默认）**，全测试套件与齿轮配方均通过；
  球/圆环（极少作布尔切割体）保留 96，实测球 r=1 得 91 段、体积误差 0.40%→0.21%。
- 净效果（原生实测，`bench-cn/results-v2/`）：法兰 F 1320→1026（−22%）、eval 中位
  48.2→34.2 ms（−29%）、中心孔弦高与 v1 同为 0.000602；小孔 r=0.25 由 64 段降为
  46 段（弦高 0.000583，满足 ≤0.0006 的统一绝对标准；v1 该孔为 0.000301，是超标准给段）。

## 九、内置渲染平滑着色（质感包 2）

`crates/forma-core/src/render.rs`：新增 `Framebuffer::raster_tri_shaded`（Gouraud
重心插值着色，与深度共用同一组半空间权重）；`render_views_to_png` 在网格带
`smooth_angle_deg` 标记时，用 `compute_corner_normals()` 的角法线逐顶点着色并插值，
否则走原平直着色路径（行为不变）。此前平滑法线只影响 GLB 导出，内置预览始终平直着色。
注意：布尔运算不保留 `smooth_angle_deg`，`smooth()` 必须放在所有布尔之后（已写入
SKILL_CN 与示例注释）。实测：杯子示例加 `smooth(35)` 后四视图渐变连续
（对比图 `tools-cn/output/mug-smooth-compare.png`；ISO 象限唯一色数 571→707）。

## 十、subsurf 适用范围实测（质感包 3）

- 杯子（抽壳＋并集的硬表面件）：`subsurf(1)` 后杯口起波浪、底缘变形（WT 仍 ok 但
  视觉变差）；`subsurf(1, crease=true)` 直接自交回滚。**结论：禁用**。
- 花瓶（revolve 单体）：`subsurf(1)` 后轮廓转折明显圆润、WT=ok，体积 0.624→0.601
  （约 −3.7% 收缩）。**结论：单体有机形体推荐**，已新增 `examples-cn/vase.forma`
  并写入 SKILL_CN 第 4.5 节。

## 十一、出图包（新增 tools-cn/）

- `tools-cn/flange-showcase.forma`、`tools-cn/mug-showcase.forma`：带 `mat()` 材质与
  `smooth()` 的出图样例脚本。
- `tools-cn/render-showcase.sh`：一键以 `--size 2048 --view iso` 渲染成品图；
  产出 `tools-cn/output/flange-final.png`、`mug-final.png` 及与 v1 素模四视图的
  并排对比 `flange-before-after.png`、`mug-before-after.png`。全程使用 Forma 自带
  渲染器（材质/角度/分辨率参数），未引入外部渲染器。

## 十二、其他 v2 变更

- `wasm/forma.wasm` 按仓库脚本从 v2 最终源码重建（md5 `521cf97c39ce0a7255190fb4cec59194`，
  895,780 字节），`node bin/forma.mjs` 跑法兰与原生逐项一致
  （F=1026、vol=2.573）；`npm test` 5/5 通过。
- `examples-cn/`：flange/mug 加 `smooth()` 与注释更新；新增 vase；4 例全部实跑 WT=ok。
- `SKILL_CN.md`：默认值口径改自适应；新增第 4.5 节「v2 质感与出图推荐用法」；
  体积 9,588 字节（上游 SKILL.md 10,762 字节）。
- `README_CN.md`：开头重写为优势第一屏（数字全部来自 v1/v2 实测）；实测表加 v2 列；
  新增「出图包」节。
- 测试：`cargo test --release -p forma-core -p forma-lang` 全套 88 个测试在一轮全量
  跑中全部通过；另一轮中时限型测试 `strict_eval_path_on_slivers_is_fast_and_ok`
  在整机负载下超限失败 1 次（隔离复跑 3/3 通过，1.26–1.38s＜2.0s 上限）——与 v1 报告
  记录的上游原版同机同类抖动一致，属本机限流环境问题。
- `LICENSE`、`NOTICE` 未改动；版本号以文档与本节标题标为 v2（crate 版本号仍随上游 0.4.2）。

## v3 精度线：布尔鲁棒性攻坚（96 段解锁）

- 根因：布尔装配逐三角形独立收集切割平面，相邻三角形对共享长边的切割集不一致；
  切割圆柱 rim 弧与长边近平行贴近时，薄带被两套三角剖分重叠覆盖。螺栓阵列表现为
  sliver 重叠，齿轮案表现为两侧 rim 折线相差约 8e-5 并穿越——拓扑干净但几何自交，
  只看边计数的旧验收不可见。
- 修复（仅 crates/forma-core/src/boolean.rs）：①梯队仍不干净时对工件 A 做均匀
  1→4 中点细分（几何精确）后递归重跑完整梯队，最多 2 轮，工具 B 不动；②新增
  assess_boolean_result()，结果须边干净且无自交才通过；③性能护栏（工件 ≤12k 面、
  bad ≤结果面数 10%、第二轮须严格改善），防细分在真坏几何上空烧（最慢链 2.29s）。
- 上限提升：pipeline.rs 与 compact.rs 中自适应分段上限由 64 升至 96。
- 实测（圆柱 r=1）：体积误差 64 段 0.1621% → 96 段 0.0666%；弦高误差
  0.001205 → 0.000535。齿轮、螺栓阵列、法兰三用例及齿轮序贯变体在 96 段下
  strict 全过、无自交；4 个中文示例全过；cargo test 功能断言全过（3 条墙钟断言
  在满载全量跑时抖动失败，原版 v2 同机同时刻以相同方式失败，属环境计时问题）；
  npm test 5/5（WASM 已按 v3 重建）。复现脚本见 repro/。
