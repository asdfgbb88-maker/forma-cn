#!/usr/bin/env python3
# 把 v2 自带渲染图与 v3 Blender 影棚图并排拼成对比图(左=v2, 右=v3), 等高缩放。
# 用法: make_compare.py <v2.png> <v3.png> <out.png>
import sys
from PIL import Image, ImageDraw

H = 1024
a = Image.open(sys.argv[1]).convert("RGB")
b = Image.open(sys.argv[2]).convert("RGB")
a = a.resize((int(a.width * H / a.height), H))
b = b.resize((int(b.width * H / b.height), H))
canvas = Image.new("RGB", (a.width + b.width + 8, H + 44), (30, 30, 30))
canvas.paste(a, (0, 44))
canvas.paste(b, (a.width + 8, 44))
d = ImageDraw.Draw(canvas)
d.text((16, 14), "LEFT: v2 built-in renderer", fill=(255, 255, 255))
d.text((a.width + 24, 14), "RIGHT: v3 Blender studio (Cycles)", fill=(255, 255, 255))
canvas.save(sys.argv[3])
print("saved", sys.argv[3], canvas.size)
