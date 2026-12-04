#!/usr/bin/env bash
# forma-cn v2 出图包：一键把 .forma 脚本渲染成「成品图」
# 用法: tools-cn/render-showcase.sh [脚本.forma] [输出.png] [尺寸] [视图]
# 默认: 法兰+杯子两张样例, 2048px, iso 视图。依赖本仓库构建产物 target/release/forma。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FORMA="$ROOT/target/release/forma"
OUT="$ROOT/tools-cn/output"
mkdir -p "$OUT"
render_one () { # $1 script $2 out $3 size $4 view
  "$FORMA" eval --strict --render "$2" --size "$3" --view "$4" "$1"
  echo "-> $2 ($3 px, view=$4)"
}
if [ $# -ge 2 ]; then
  render_one "$1" "$2" "${3:-2048}" "${4:-iso}"
else
  render_one "$ROOT/tools-cn/flange-showcase.forma" "$OUT/flange-final.png" 2048 iso
  render_one "$ROOT/tools-cn/mug-showcase.forma"    "$OUT/mug-final.png"    2048 iso
fi
