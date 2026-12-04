# bench-cn：精度对比方法与口径

目的：实测「默认分段 32 → 64」对几何精度、面数与耗时的真实影响，不用估算值。

## 脚本

- `cyl.forma`：独立圆柱 r=1、h=1，不写 segs（吃语言默认值）。
- `flange.forma`：法兰（板 4×2×0.4，中心孔 r=0.5，四小孔 r=0.25），切孔不写 segs。
- `cyl-explicit32.forma`：显式 `segs=32` 的圆柱，用于交叉验证。
- `run_bench.py`：对指定命令前缀各跑两份脚本 5 次，解析 CLI 自报的 eval 耗时
  （中位）、面数 F、体积 vol、水密 WT，并调用 `measure.py` 测圆度。
- `measure.py`：纯 Python 解析 GLB 顶点（注意 glTF 为 Y-up，径向面取 XZ 平面），
  输出圆环顶点数、顶点最大径向偏差、弦中点最大径向偏差（弦高，即多边形逼近的
  真实表面误差；顶点本身恒在理论圆上，故顶点偏差只反映 float32 导出精度）。

## 对照口径

- 改前：`npx -y forma-3d`（上游发布的 npm WASM 包，默认 32 段）。
- 改后：本仓库原生构建 `target/release/forma`（默认 64 段）。
- 交叉验证：改后二进制显式 `segs=32` 时，圆柱 vol=3.121、F=34，法兰 vol=2.576、
  F=676，与改前 WASM **逐项一致** —— 证明对照中只有默认分段一个变量，
  几何指标可直接对比。耗时跨运行时（WASM vs 原生）不可直接比，报告中另附
  原生同运行时 32 vs 64 的法兰耗时中位（19.7 ms vs 48.2 ms）。

## 结果

见 `results/result-before-wasm.json`、`results/result-after-native.json`，
汇总表在 `../README_CN.md` 的「我方实测」一节。弦高实测与理论
r(1−cos(π/n)) 逐项吻合（n=32: 0.004815；n=64: 0.001205，r=1）。

## v2 补充（自适应分段）

v2 起默认分段改为按半径自适应（弦高目标 0.0006，上限见 CHANGES_CN.md 第八节），
结果在 `results-v2/`（`result-v2-native.json` 与 cyl/flange 的 GLB），测量方法同上
（`measure.py` 直接复用）。要点：法兰 F=1026、eval 中位 34.2 ms、中心孔弦高
0.000602（与 v1 相同），小孔 r=0.25 为 46 段、弦高 0.000583。
