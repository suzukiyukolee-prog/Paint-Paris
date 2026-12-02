"""
랜드마크를 Blender 파이썬으로 직접 짓는 공용 도구 (bpy 모듈만 있으면 Blender 창 없이 실행).

- 단위 m, Z 가 위. 내보낼 때 glTF 규칙(Y 위)으로 바뀜.
- 색은 팔레트 텍스처 한 장(세로 그라데이션)으로 칠함 → 메시 하나에 재질 하나라 로블록스에서 그대로 보임.
- 벽 기준 좌표: wf(p0, p1) 로 만든 틀에서 u = 벽을 따라, v = 위, w = 벽 안쪽(-w 가 바깥으로 튀어나옴).
  p0 → p1 로 걸을 때 바깥은 왼쪽.
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

# 팔레트: 이름 → (위쪽 색, 아래쪽 색). 높이에 따라 부드럽게 섞임
PALETTE = {
    "stone": ("#F6DDA6", "#DDB673"),
    "trim": ("#FFF0CC", "#EBCB8E"),
    "roof": ("#4B5088", "#30345F"),
    "glass": ("#3CC0CF", "#1E8FA8"),
    "pink": ("#F4507F", "#D62A62"),
    "gold": ("#FFCE45", "#F2A51C"),
    "dark": ("#4A3F5C", "#2E2740"),
    "shade": ("#D4AD6C", "#B98F52"),
}
COLS = list(PALETTE)
GRAD_TOP = 40.0  # 이 높이(m)에서 위쪽 색


def _hex(h):
    h = h.lstrip("#")
    return [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]


def _lin(c):  # sRGB → 선형 (Blender 이미지 픽셀은 선형이 아닌 sRGB 그대로 저장되므로 쓰지 않음)
    return c


class Part:
    """메시 한 덩어리. 로블록스 메시 한도(삼각형 약 2만) 때문에 건물을 몇 개로 나눠 담는다."""

    def __init__(self, name):
        self.name = name
        self.verts = []
        self.faces = []  # (인덱스 튜플, 색 번호)

    def face(self, pts, col, flip=False):
        base = len(self.verts)
        pts = list(pts)
        if flip:
            pts.reverse()
        self.verts.extend(Vector(p) for p in pts)
        self.faces.append((tuple(range(base, base + len(pts))), COLS.index(col)))

    def tris(self):
        return sum(len(f[0]) - 2 for f in self.faces)


def wf(p0, p1, z=0.0):
    """벽 틀: p0(x, y) 에서 p1 쪽으로 u, 위로 v, 안쪽으로 w."""
    u = Vector((p1[0] - p0[0], p1[1] - p0[1], 0)).normalized()
    v = Vector((0, 0, 1))
    w = u.cross(v)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2] = u[i], v[i], w[i]
    m.translation = Vector((p0[0], p0[1], z))
    return m


_n = [0]


def _eps():
    """조각마다 조금씩 다른 아주 작은 값. 서로 다른 조각의 면이 정확히 겹쳐 깜빡이는 것(z-fighting)을 막는다."""
    _n[0] += 1
    return 0.003 + (_n[0] * 37 % 23) * 0.0011


def _area(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) / 2


def extrude(part, M, poly, w0, w1, col, cap_col=None):
    """볼록 다각형(u, v)을 w0~w1 두께로 밀어낸 기둥."""
    poly = list(poly)
    if _area(poly) < 0:
        poly.reverse()
    e = _eps()
    cu = sum(p[0] for p in poly) / len(poly)
    cv = sum(p[1] for p in poly) / len(poly)
    poly = [(u + e * (1 if u > cu else -1), v + e * (1 if v > cv else -1)) for u, v in poly]
    w0, w1 = w0 - e, w1 + e
    f = [M @ Vector((u, v, w0)) for u, v in poly]
    b = [M @ Vector((u, v, w1)) for u, v in poly]
    part.face(reversed(f), cap_col or col)
    part.face(b, col)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        part.face([f[i], f[j], b[j], b[i]], col)


def lbox(part, M, u0, u1, v0, v1, w0, w1, col):
    extrude(part, M, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], w0, w1, col)


I4 = wf((0, 0), (1, 0))  # u = +X, v = +Z, w = -Y


def box(part, x0, x1, y0, y1, z0, z1, col):
    lbox(part, I4, x0, x1, z0, z1, -y1, -y0, col)


def strip(part, M, A, B, w0, w1, col, closed=False):
    """두 곡선 A, B 사이를 띠로 메워 두께를 준 것 (아치 테두리, 원형 테, 버팀 아치)."""
    n = len(A)
    e = _eps()
    w0, w1 = w0 - e, w1 + e
    segs = n if closed else n - 1
    for i in range(segs):
        j = (i + 1) % n
        poly = [A[i], A[j], B[j], B[i]]
        flip = _area(poly) < 0
        P0 = [M @ Vector((u, v, w0)) for u, v in poly]
        P1 = [M @ Vector((u, v, w1)) for u, v in poly]
        part.face(reversed(P0), col, flip)
        part.face(P1, col, flip)
        part.face([P0[0], P0[1], P1[1], P1[0]], col, flip)
        part.face([P0[2], P0[3], P1[3], P1[2]], col, flip)
        if not closed and i == segs - 1:
            part.face([P0[1], P0[2], P1[2], P1[1]], col, flip)
        if not closed and i == 0:
            part.face([P0[3], P0[0], P1[0], P1[3]], col, flip)


def arch(W, v0, hs, R=None, n=6, uc=0.0, jamb=True):
    """첨두 아치 윤곽. W 폭, v0 바닥, hs 아치가 시작하는 높이. R = W 면 정삼각 아치, R = W/2 면 반원."""
    R = R or W
    h = W / 2
    a0 = math.acos((R - h) / R)  # 꼭짓점까지의 각
    pts = []
    if jamb:
        pts.append((uc - h, v0))
    for i in range(n + 1):
        a = a0 * i / n
        pts.append((uc - h + R - R * math.cos(a), hs + R * math.sin(a)))
    for i in range(n - 1, -1, -1):
        a = a0 * i / n
        pts.append((uc + h - R + R * math.cos(a), hs + R * math.sin(a)))
    if jamb:
        pts.append((uc + h, v0))
    return pts


def arch_top(W, hs, R=None):
    R = R or W
    return hs + math.sqrt(R * R - (R - W / 2) ** 2)


def circle(uc, vc, r, n=12, a0=0.0):
    return [(uc + r * math.cos(a0 + 2 * math.pi * i / n), vc + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def ring(part, M, uc, vc, r0, r1, w0, w1, col, n=12):
    strip(part, M, circle(uc, vc, r0, n), circle(uc, vc, r1, n), w0, w1, col, closed=True)


def window(part, M, uc, v0, W, hs, R=None, fw=0.3, glass="glass", frame="trim", tracery=True, n=5, sill=True):
    """첨두창: 유리판 + 돌 테두리 + 가운데 창살과 동그란 장식."""
    R = R or W
    extrude(part, M, arch(W, v0, hs, R, n, uc), -0.05, 0.3, glass)
    strip(part, M, arch(W, v0, hs, R, n, uc), arch(W + 2 * fw, v0, hs, R + fw, n, uc), -0.3, 0.15, frame)
    if sill:
        lbox(part, M, uc - W / 2 - fw - 0.15, uc + W / 2 + fw + 0.15, v0 - 0.35, v0, -0.45, 0.15, frame)
    if tracery:
        top = arch_top(W, hs, R)
        r = W * 0.2
        vc = hs + (top - hs) * 0.3
        lbox(part, M, uc - 0.1, uc + 0.1, v0, vc - r, -0.18, 0.1, frame)
        ring(part, M, uc, vc, r * 0.55, r, -0.18, 0.1, frame, 8)


def pyramid(part, cx, cy, z0, half, h, col, n=4, a0=math.pi / 4):
    r = half / math.cos(math.pi / n)
    base = [Vector((cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n), z0)) for i in range(n)]
    apex = Vector((cx, cy, z0 + h))
    for i in range(n):
        part.face([base[i], base[(i + 1) % n], apex], col)
    part.face(reversed(base), col)


def prism(part, cx, cy, z0, z1, r0, col, n=8, r1=None, a0=None):
    """n각 기둥(위아래 반지름을 다르게 줄 수 있음)."""
    r1 = r0 if r1 is None else r1
    a0 = math.pi / n if a0 is None else a0
    lo = [Vector((cx + r0 * math.cos(a0 + 2 * math.pi * i / n), cy + r0 * math.sin(a0 + 2 * math.pi * i / n), z0)) for i in range(n)]
    hi = [Vector((cx + r1 * math.cos(a0 + 2 * math.pi * i / n), cy + r1 * math.sin(a0 + 2 * math.pi * i / n), z1)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        part.face([lo[i], lo[j], hi[j], hi[i]], col)
    part.face(hi, col)
    part.face(reversed(lo), col)


def pinnacle(part, cx, cy, z0, s, shaft, spire, col="trim", ball=True):
    """작은 첨탑: 네모 기둥 + 모자 + 뾰족 지붕 + 꼭대기 구슬."""
    box(part, cx - s / 2, cx + s / 2, cy - s / 2, cy + s / 2, z0, z0 + shaft, col)
    c = s * 0.68
    box(part, cx - c, cx + c, cy - c, cy + c, z0 + shaft, z0 + shaft + s * 0.3, col)
    pyramid(part, cx, cy, z0 + shaft + s * 0.3, s * 0.52, spire, col)
    if ball:
        zb = z0 + shaft + s * 0.3 + spire * 0.86
        prism(part, cx, cy, zb, zb + s * 0.5, s * 0.34, col, 6)


def cross(part, cx, cy, z0, h, col="gold", along="y"):
    """꼭대기 십자가 (along = 가로대가 놓이는 축)."""
    t = h * 0.14
    box(part, cx - t * 1.6, cx + t * 1.6, cy - t * 1.6, cy + t * 1.6, z0, z0 + h * 0.16, col)
    box(part, cx - t, cx + t, cy - t, cy + t, z0, z0 + h, col)
    arm = h * 0.33
    if along == "y":
        box(part, cx - t, cx + t, cy - arm, cy + arm, z0 + h * 0.6, z0 + h * 0.6 + 2 * t, col)
    else:
        box(part, cx - arm, cx + arm, cy - t, cy + t, z0 + h * 0.6, z0 + h * 0.6 + 2 * t, col)


# ---------------------------------------------------------------- Blender 로 넘기기
def _palette_image(path):
    w, h = 8 * len(COLS), 64
    img = bpy.data.images.new("Palette", w, h, alpha=False)
    px = [0.0] * (w * h * 4)
    for ci, name in enumerate(COLS):
        top, bot = (_hex(c) for c in PALETTE[name])
        for y in range(h):
            t = y / (h - 1)
            c = [bot[k] + (top[k] - bot[k]) * t for k in range(3)]
            for x in range(ci * 8, ci * 8 + 8):
                i = (y * w + x) * 4
                px[i : i + 4] = [*c, 1.0]
    img.pixels = px
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build(parts, root_name, tex_path):
    """Part 목록 → Blender 오브젝트들(빈 부모 아래). 돌려주는 값: 부모 오브젝트."""
    img = _palette_image(tex_path)
    mat = bpy.data.materials.new("Palette")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        if not p.faces:
            continue
        me = bpy.data.meshes.new(p.name)
        me.from_pydata([tuple(v) for v in p.verts], [], [f[0] for f in p.faces])
        uv = me.uv_layers.new(name="UVMap")
        for poly, (_, ci) in zip(me.polygons, p.faces):
            for li in poly.loop_indices:
                z = me.vertices[me.loops[li].vertex_index].co.z
                uv.data[li].uv = ((ci + 0.5) / len(COLS), min(0.97, max(0.03, z / GRAD_TOP)))
        me.materials.append(mat)
        me.update()
        ob = bpy.data.objects.new(p.name, me)
        ob.parent = root
        bpy.context.scene.collection.objects.link(ob)
    return root


def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, use_selection=True)


def render(path, cam_pos, target, lens=40, res=(1500, 1000), samples=40):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sc.world = world
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = lens
    cam.data.clip_end = 2000
    cam.location = cam_pos
    d = Vector(target) - Vector(cam_pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 2.6
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (Vector(target) - (Vector(cam_pos) + Vector((40, -30, 60)))).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for ob in (cam, sun):
        bpy.data.objects.remove(ob)
