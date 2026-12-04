#!/usr/bin/env bash
# forma-cn v3 出图线: Forma 模型 -> Blender 影棚渲染成品图
# 用法: tools-cn/render-pro.sh <输入.forma|.glb> <输出.png> [分辨率=1024] [采样=64] [方位角=35] [俯仰角=24]
# 依赖: v2 构建产物 forma 二进制(可用 FORMA_BIN 覆盖)、Blender(可用 BLENDER_BIN 覆盖,
#       默认 tools-cn/blender-dl/ 下解压的官方包)。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TC="$ROOT/tools-cn"
FORMA_BIN="${FORMA_BIN:-$HOME/workspace/research-trio/forma-cn-v2/target/release/forma}"
BLENDER_BIN="${BLENDER_BIN:-$(ls "$TC"/blender-dl/blender-*/blender 2>/dev/null | head -1)}"
[ -n "$BLENDER_BIN" ] && [ -x "$BLENDER_BIN" ] || { echo "找不到 Blender, 先看 tools-cn/RENDER_PRO_CN.md 的安装节" >&2; exit 1; }

IN="$1"; OUT="$2"; RES="${3:-1024}"; SAMPLES="${4:-64}"; AZ="${5:-35}"; EL="${6:-24}"
mkdir -p "$(dirname "$OUT")" "$TC/models" "$TC/logs"
GLB="$IN"
if [[ "$IN" == *.forma ]]; then
  GLB="$TC/models/$(basename "${IN%.forma}").glb"
  "$FORMA_BIN" eval --strict --out "$GLB" "$IN"
fi
LOG="$TC/logs/$(basename "${OUT%.png}").blender.log"
echo "[render-pro] blender=$BLENDER_BIN res=$RES samples=$SAMPLES -> $OUT (日志 $LOG)"
"$BLENDER_BIN" -b --factory-startup -noaudio \
  --python "$TC/studio_render.py" -- "$GLB" "$OUT" "$RES" "$SAMPLES" "$AZ" "$EL" \
  > "$LOG" 2>&1
grep -q "RENDER_DONE" "$LOG" || { echo "渲染失败, 看日志: $LOG" >&2; tail -20 "$LOG" >&2; exit 1; }
echo "[render-pro] 完成: $OUT"
