#!/usr/bin/env python3
"""Forma 精度测量：从导出的 GLB 中提取顶点，计算圆度类指标。

注意：GLB (glTF) 为 Y-up —— Forma 的 Z-up 模型导出后，竖直轴变为 Y，
圆柱/孔的轴沿 Y，径向面为 XZ 平面。本脚本按 GLB 实际坐标系测量。

用法:
  measure.py cyl    <file.glb> <r>            独立圆柱（轴 = Y，中心在原点，h=1）
  measure.py hole   <file.glb> <cx> <cz> <r>  法兰中心孔（轴 = Y，孔心在 XZ 平面 (cx,cz)）

输出指标（均为实测，单位与模型一致）:
  ring_verts        圆环带内参与统计的顶点数
  max_vertex_dev    顶点到理论圆的最大径向偏差 max| |p-c| - r |
  max_sagitta       相邻顶点弦中点到理论圆的最大径向偏差（多边形逼近的真实表面误差）
                    = max over consecutive ring vertices of (r - |midpoint - c|)
"""
import json
import math
import struct
import sys


def load_positions(path):
    data = open(path, "rb").read()
    assert data[:4] == b"glTF", "not a GLB"
    json_len = struct.unpack_from("<I", data, 12)[0]
    js = json.loads(data[20:20 + json_len])
    bin_off = 20 + json_len + 8  # skip BIN chunk header
    pos = []
    for mesh in js["meshes"]:
        for prim in mesh["primitives"]:
            acc = js["accessors"][prim["attributes"]["POSITION"]]
            bv = js["bufferViews"][acc["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = bv.get("byteStride", 12)
            for i in range(acc["count"]):
                pos.append(struct.unpack_from("<fff", data, off + i * stride))
    return pos


def ring_metrics(pos, cu, cv, r, wmin, wmax, band=0.06):
    # GLB Y-up: 径向面 = (x, z)，层坐标 = y
    ring = []
    for (x, y, z) in pos:
        if wmin - 0.01 <= y <= wmax + 0.01:  # 层坐标容差 0.01：float32 的 0.2 = 0.200000003
            d = math.hypot(x - cu, z - cv)
            if abs(d - r) <= band:
                ring.append((math.atan2(z - cv, x - cu), d, y))
    if len(ring) < 3:
        return {"ring_verts": len(ring), "max_vertex_dev": None, "max_sagitta": None}
    max_vdev = max(abs(d - r) for (_, d, _) in ring)
    # 按 y 分层，取顶点最密集的一层算弦高（同一圆环）
    layers = {}
    for (a, d, y) in ring:
        layers.setdefault(round(y, 3), []).append((a, d))
    best = max(layers.values(), key=len)
    best.sort()
    max_sag = 0.0
    m = len(best)
    for i in range(m):
        a1, d1 = best[i]
        a2, d2 = best[(i + 1) % m]
        x1, z1 = d1 * math.cos(a1), d1 * math.sin(a1)
        x2, z2 = d2 * math.cos(a2), d2 * math.sin(a2)
        mid_r = math.hypot((x1 + x2) / 2.0, (z1 + z2) / 2.0)
        max_sag = max(max_sag, abs(r - mid_r))
    return {"ring_verts": len(ring), "max_vertex_dev": max_vdev, "max_sagitta": max_sag}


def main():
    mode = sys.argv[1]
    if mode == "cyl":
        path, r = sys.argv[2], float(sys.argv[3])
        pos = load_positions(path)
        # 圆柱 h=1 沿 Y，y in [-0.5, 0.5]
        res = ring_metrics(pos, 0.0, 0.0, r, -0.5, 0.5)
    elif mode == "hole":
        path, cx, cz, r = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
        pos = load_positions(path)
        # 法兰板厚 0.4，y in [-0.2, 0.2]
        res = ring_metrics(pos, cx, cz, r, -0.2, 0.2)
    else:
        sys.exit("unknown mode")
    print(json.dumps(res))


if __name__ == "__main__":
    main()
