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
