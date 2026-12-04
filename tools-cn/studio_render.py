# -*- coding: utf-8 -*-
"""
Forma 出图线 v3：Blender 无头影棚渲染
用法: blender -b --factory-startup -noaudio --python studio_render.py -- \
        <model.glb> <out.png> [res=1024] [samples=64] [azimuth=35] [elevation=24]

布景: 三点布光(主光带软阴影 / 补光 / 轮廓光) + 大面积柔光板反射 +
      地面承接阴影 + 浅色影棚背景。引擎 Cycles CPU + OpenImageDenoise。
材质直接沿用 GLB 内嵌的 PBR(Principled) 参数(Forma mat() 导出)。
"""
import bpy
import sys
import math
import os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
glb_path = os.path.abspath(argv[0])
out_path = os.path.abspath(argv[1])
RES = int(argv[2]) if len(argv) > 2 else 1024
SAMPLES = int(argv[3]) if len(argv) > 3 else 64
AZIMUTH = float(argv[4]) if len(argv) > 4 else 35.0
ELEVATION = float(argv[5]) if len(argv) > 5 else 24.0

# ---------- 清空场景 ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- 导入 GLB ----------
bpy.ops.import_scene.gltf(filepath=glb_path)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise RuntimeError("GLB 里没有网格对象")

# 合并世界包围盒
min_c = Vector((1e9, 1e9, 1e9))
max_c = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for v in o.bound_box:
        w = o.matrix_world @ Vector(v)
        min_c = Vector(map(min, min_c, w))
        max_c = Vector(map(max, max_c, w))
center = (min_c + max_c) / 2.0
size = max_c - min_c
diag = size.length
radius = diag / 2.0

# 把模型抬到地面(z=0)、水平居中
shift = Vector((-center.x, -center.y, -min_c.z))
for o in meshes:
    o.location += shift
center = center + shift  # 新中心(高度为 size.z/2)
target = Vector((0.0, 0.0, size.z * 0.45))

# ---------- 颜色校正 ----------
# Forma 的 mat() 颜色按 sRGB 习惯给值, 而 glTF/Blender 把 baseColorFactor
# 当线性空间值: 不校正的话颜色会被提亮冲淡(陶土色变粉白)。逐材质做
# sRGB->linear 转换, 让 Blender 里看到的颜色与 Forma 自带渲染一致。
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            bc = n.inputs["Base Color"]
            if len(bc.links) == 0:
                r, g, b, a = bc.default_value
                bc.default_value = (srgb_to_linear(r), srgb_to_linear(g),
                                    srgb_to_linear(b), a)

# ---------- 世界/环境: 浅色影棚 + 环境强度 ----------
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.92, 0.93, 0.95, 1.0)  # 近白微蓝灰
bg.inputs[1].default_value = 0.25                     # 环境光强度(过高会洗白金属、冲淡漫反射色)

# ---------- 地面: 承接阴影的大平面 ----------
bpy.ops.mesh.primitive_plane_add(size=diag * 30, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
gmat = bpy.data.materials.new("GroundMat")
gmat.use_nodes = True
bsdf = gmat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.88, 0.89, 0.91, 1.0)
bsdf.inputs["Roughness"].default_value = 0.95
ground.data.materials.append(gmat)

def add_area_light(name, energy, size_, loc, look_at=(0, 0, 0)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.shape = 'DISK'
    ld.size = size_
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    d = Vector(look_at) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

D = diag * 2.2  # 灯距随模型尺度
H = size.z + diag * 1.2
# 主光(带软阴影, 右上前方)
add_area_light("KeyLight", 560, diag * 1.6, (D * 0.8, -D * 0.7, H), target)
# 补光(左前方, 弱)
add_area_light("FillLight", 140, diag * 1.4, (-D * 0.9, -D * 0.5, H * 0.5), target)
# 轮廓光(正后上方, 强, 勾边+金属反射条)
add_area_light("RimLight", 720, diag * 1.2, (0, D * 0.95, H * 1.15), target)
# 顶部柔光板(给金属顶面一条反射高光)
add_area_light("TopSoftbox", 200, diag * 1.8, (0, 0, H * 1.9), target)

# ---------- 相机 ----------
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
az = math.radians(AZIMUTH)
el = math.radians(ELEVATION)
dist = radius / math.sin(math.radians(22)) * 1.12  # 50mm 镜头留边距
cam.location = Vector((
    dist * math.cos(el) * math.sin(az),
    -dist * math.cos(el) * math.cos(az),
    size.z * 0.45 + dist * math.sin(el),
))
d = target - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

# ---------- 渲染设置: Cycles CPU + 降噪 ----------
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'NONE'  # 纯 CPU
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
# 限制线程, 避免与同机其他任务抢满(内存/CPU 紧)
scene.render.threads_mode = 'FIXED'
scene.render.threads = 2
scene.render.resolution_x = RES
scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = out_path
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = -0.35
scene.render.film_transparent = False

bpy.ops.render.render(write_still=True)
print("RENDER_DONE", out_path, os.path.getsize(out_path))
