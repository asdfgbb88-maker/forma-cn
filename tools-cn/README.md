# tools-cn：v2 出图包

把 Forma 模型从「四视图素模预览」变成可展示/交付的成品图，全程用 Forma 自带渲染器，
不引入外部渲染器。

## 流程

1. **建模脚本里上材质**：零件末尾加 `| mat("名字", color=(r,g,b), metallic=, roughness=)`
   （样例：`flange-showcase.forma` 拉丝钢、`mug-showcase.forma` 陶土）。
2. **加平滑着色**：管道最末尾加 `| smooth(30~40)`（必须在所有布尔之后；v2 渲染器会
   用法线插值着色，曲面呈连续渐变，锐边保持平直）。
3. **单视图高清渲染**：
   ```bash
   ./tools-cn/render-showcase.sh                 # 出法兰+杯子两张 2048px ISO 成品图
   ./tools-cn/render-showcase.sh 脚本.forma 输出.png 2048 iso   # 任意脚本
   ```
   等价命令：`forma eval --strict --render 输出.png --size 2048 --view iso 脚本.forma`
   （`--view` 可选 quad/front/back/right/left/top/iso；`--size` 128–2048）。

## 产出（output/）

- `flange-final.png`、`mug-final.png`：2048px 成品图。
- `flange-before-after.png`、`mug-before-after.png`：与 v1 素模四视图 ISO 象限的并排对比。
- `mug-smooth-compare.png`：平滑着色开/关对比（质感包 2 的证据图）。
- `mug-subsurf-compare.png`、`vase-subsurf-compare.png`：subsurf 适用范围实测对比
  （杯子变差、花瓶变好，结论见 CHANGES_CN.md 第十节）。

## 注意

- 渲染器是正交投影的工作室风（键光+填充光+SSAO-lite），不是照片级 PBR；
  需要照片级效果时，导出 GLB（已带平滑法线与材质）去 Blender 等外部渲染器。
- `smooth()` 不改变几何，只改着色法线；尺寸/精度以 eval 输出的 vol/bbox 为准。
