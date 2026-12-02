"""
행인 부품 키트를 Blender 로 모델링 (치비 카툰: 큰 머리·짧은 몸·둥근 덩어리, 경찰 참고 모델과 같은 화풍)

실행 (Blender 의 파이썬 모듈 bpy 필요: pip install bpy)
    python3 tools/peds_blender/build_kit.py --out assets/peds            # 키트 내보내기 (GLB + manifest)
    python3 tools/peds_blender/build_kit.py --preview out/peds_preview.png  # 섞어 입힌 사람들 렌더

구조 (GTA 의 부품 조합과 같음)
- 몸은 로블록스 R15 와 같은 15조각(Head, UpperTorso, … RightFoot)으로 나뉜 단단한 조각.
  팔은 아래로 내린 자세(I-pose)라 로블록스 기본 걷기 애니메이션이 그대로 맞습니다.
- 모든 메시 이름은  "조각__이름__색칸"  입니다. 예) UpperTorso__Lapels__top, Head__Eyes__black
  한 메시는 한 가지 색만 쓰므로 게임에서 색칸(skin, hair, top, top2, bottom, shoes, hat, accent …)마다 색을 입혀
  같은 부품으로 수많은 차림을 만듭니다. 텍스처가 없어 가볍습니다.
- 키 1.0 기준으로 만들고 내보낼 때 EXPORT_HEIGHT 로 키웁니다. 정면은 -Y (Blender 앞 보기).
"""
import bpy
import bmesh
import json
import math
import os
import sys
from mathutils import Vector, Matrix

EXPORT_HEIGHT = 1.7  # 내보낼 때 키(미터). 게임 코드가 다시 크기를 맞추므로 정확할 필요는 없음

# ---------------------------------------------------------------- 뼈대 (키 1.0)
JOINTS = {
    # 이름: (부모 조각, 자식 조각, 위치)
    "Root": ("HumanoidRootPart", "LowerTorso", (0, 0, 0.35)),
    "Waist": ("LowerTorso", "UpperTorso", (0, 0, 0.42)),
    "Neck": ("UpperTorso", "Head", (0, 0, 0.615)),
    "LeftShoulder": ("UpperTorso", "LeftUpperArm", (-0.176, 0, 0.54)),
    "RightShoulder": ("UpperTorso", "RightUpperArm", (0.176, 0, 0.54)),
    "LeftElbow": ("LeftUpperArm", "LeftLowerArm", (-0.19, 0, 0.47)),
    "RightElbow": ("RightUpperArm", "RightLowerArm", (0.19, 0, 0.47)),
    "LeftWrist": ("LeftLowerArm", "LeftHand", (-0.19, 0, 0.385)),
    "RightWrist": ("RightLowerArm", "RightHand", (0.19, 0, 0.385)),
    "LeftHip": ("LowerTorso", "LeftUpperLeg", (-0.072, 0, 0.30)),
    "RightHip": ("LowerTorso", "RightUpperLeg", (0.072, 0, 0.30)),
    "LeftKnee": ("LeftUpperLeg", "LeftLowerLeg", (-0.072, 0, 0.185)),
    "RightKnee": ("RightUpperLeg", "RightLowerLeg", (0.072, 0, 0.185)),
    "LeftAnkle": ("LeftLowerLeg", "LeftFoot", (-0.072, 0, 0.078)),
    "RightAnkle": ("RightLowerLeg", "RightFoot", (0.072, 0, 0.078)),
}
ROOT_POS = (0, 0, 0.35)

# 머리 모양: (z, 반폭 x, 반깊이 y). 볼이 통통하고 턱이 둥근 치비 머리
HEAD_RINGS = [
    (0.622, 0.075, 0.070),
    (0.650, 0.128, 0.118),
    (0.690, 0.158, 0.143),
    (0.740, 0.171, 0.153),
    (0.795, 0.173, 0.156),
    (0.850, 0.163, 0.149),
    (0.900, 0.132, 0.123),
    (0.932, 0.085, 0.080),
]
HEAD_TOP = 0.948
HEAD_C = (0, 0.0, 0.79)


def head_radii(z):
    """높이 z 에서 머리의 (반폭, 반깊이)"""
    rings = HEAD_RINGS
    if z <= rings[0][0]:
        return rings[0][1], rings[0][2]
    for a, b in zip(rings, rings[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
    return rings[-1][1], rings[-1][2]


def face_y(x, z):
    """얼굴 표면의 y (정면 -Y). 눈·입·볼터치를 표면에 붙일 때 사용"""
    rx, ry = head_radii(z)
    k = max(0.0, 1 - (x / rx) ** 2)
    return -ry * math.sqrt(k)


# ---------------------------------------------------------------- 메시 도우미
PARTS = []  # (오브젝트, 조각, 이름, 색칸)


def _finish(obj, seg, name, slot, subsurf=1):
    for p in obj.data.polygons:
        p.use_smooth = True
    if subsurf > 0:
        m = obj.modifiers.new("ss", "SUBSURF")
        m.levels = subsurf
        m.render_levels = subsurf
    obj.name = f"{seg}__{name}__{slot}"
    obj.data.name = obj.name
    PARTS.append((obj, seg, name, slot))
    return obj


def _new_obj(bm):
    me = bpy.data.meshes.new("m")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("o", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def loft(seg, name, slot, rings, segs=12, power=2.0, subsurf=1, cap_bottom=True, cap_top=True, bulge=0.5):
    """
    세로(Z)로 쌓은 고리를 이어 만든 덩어리.
    rings: (z, rx, ry) 또는 (z, rx, ry, cx, cy) 또는 (z, rx, ry, cx, cy, power)
    power: 2 = 타원, 클수록 둥근 네모(몸통)
    끝은 작은 고리 + 가운데 점으로 덮어 서브디비전 뒤 둥근 돔이 됨. bulge = 돔 높이 비율
    """
    bm = bmesh.new()
    loops = []
    for r in rings:
        z, rx, ry = r[0], r[1], r[2]
        cx = r[3] if len(r) > 3 else 0.0
        cy = r[4] if len(r) > 4 else 0.0
        pw = r[5] if len(r) > 5 else power
        vs = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            c, s = math.cos(a), math.sin(a)
            e = 2.0 / pw
            x = math.copysign(abs(c) ** e, c) * rx
            y = math.copysign(abs(s) ** e, s) * ry
            vs.append(bm.verts.new((cx + x, cy + y, z)))
        loops.append(vs)
    for a, b in zip(loops, loops[1:]):
        for k in range(segs):
            bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))

    def cap(loop, ring, sign):
        z, rx, ry = ring[0], ring[1], ring[2]
        cx = ring[3] if len(ring) > 3 else 0.0
        cy = ring[4] if len(ring) > 4 else 0.0
        h = min(rx, ry) * bulge * sign
        inner = [bm.verts.new((cx + (v.co.x - cx) * 0.55, cy + (v.co.y - cy) * 0.55, z + h * 0.7)) for v in loop]
        center = bm.verts.new((cx, cy, z + h))
        for k in range(segs):
            a, b = loop[k], loop[(k + 1) % segs]
            ia, ib = inner[k], inner[(k + 1) % segs]
            if sign > 0:
                bm.faces.new((a, b, ib, ia))
                bm.faces.new((ia, ib, center))
            else:
                bm.faces.new((b, a, ia, ib))
                bm.faces.new((ib, ia, center))

    if cap_top:
        cap(loops[-1], rings[-1], 1)
    if cap_bottom:
        cap(loops[0], rings[0], -1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(_new_obj(bm), seg, name, slot, subsurf)


def ball(seg, name, slot, center, radii, rot=None, u=12, v=8, subsurf=0):
    """타원 덩어리. rot = (x, y, z) 도"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    mat = Matrix.Translation(center)
    if rot:
        from mathutils import Euler
        mat = mat @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(_new_obj(bm), seg, name, slot, subsurf)


def tube(seg, name, slot, points, radius, segs=8, subsurf=1):
    """점들을 따라가는 둥근 관 (입꼬리, 가방끈, 목도리 자락)"""
    pts = [Vector(p) for p in points]
    if len(pts) > 2:
        ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
        smooth = []
        for i in range(1, len(ext) - 2):
            p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
            for k in range(6):
                t = k / 6
                smooth.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        smooth.append(pts[-1])
        pts = smooth
    cu = bpy.data.curves.new("c", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (co[0], co[1], co[2], 1)
    cu.bevel_depth = radius
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    tmp = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    obj = bpy.data.objects.new("o", me)
    bpy.context.scene.collection.objects.link(obj)
    return _finish(obj, seg, name, slot, 0)


def join(seg, name, slot, objs):
    """여러 덩어리를 한 메시로 (같은 색칸)"""
    for o in objs:
        PARTS[:] = [p for p in PARTS if p[0] is not o]
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bpy.data.objects.remove(o)
    obj = _new_obj(bm)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.name = f"{seg}__{name}__{slot}"
    obj.data.name = obj.name
    PARTS.append((obj, seg, name, slot))
    return obj


def both(fn):
    """왼쪽(-x)·오른쪽(+x) 둘 다 만들기: fn(side 이름, 부호)"""
    fn("Left", -1)
    fn("Right", 1)


# ---------------------------------------------------------------- 녹여 합치기
def fuse(seg, name, slot, objs, voxel=0.0042, smooth=6, cutters=(), tris=1800):
    """
    여러 덩어리를 하나의 매끈한 표면으로 합침 (찰흙을 붙인 자국 없이 이어지게).
    복셀로 다시 떠서 겹친 곳을 한 표면으로 만들고 → 문질러 부드럽게 → 면 수를 tris 로 맞춤.
    cutters: 파낼 모양 (재킷 앞섶처럼 벌어진 곳)
    """
    for o in objs:
        PARTS[:] = [p for p in PARTS if p[0] is not o]
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bpy.data.objects.remove(o)
    obj = _new_obj(bm)
    rm = obj.modifiers.new("rm", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    rm.adaptivity = 0
    for c in cutters:
        bo = obj.modifiers.new("cut", "BOOLEAN")
        bo.operation = "DIFFERENCE"
        bo.object = c
        try:
            bo.solver = "EXACT"
        except Exception:
            pass
    if smooth > 0:
        sm = obj.modifiers.new("sm", "SMOOTH")
        sm.factor = 0.55
        sm.iterations = smooth
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    count = sum(len(pl.vertices) - 2 for pl in me.polygons)
    bpy.data.objects.remove(obj)
    out = bpy.data.objects.new("o", me)
    bpy.context.scene.collection.objects.link(out)
    if count > tris:
        d = out.modifiers.new("dec", "DECIMATE")
        d.ratio = tris / count
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        me2 = bpy.data.meshes.new_from_object(out.evaluated_get(dg))
        out.modifiers.clear()
        out.data = me2
    for c in cutters:
        if c.users_scene:
            pass
    for pl in out.data.polygons:
        pl.use_smooth = True
    out.name = f"{seg}__{name}__{slot}"
    out.data.name = out.name
    PARTS.append((out, seg, name, slot))
    return out


def raw(obj):
    """녹여 합칠 재료: 따로 내보내지 않음"""
    return obj


def wedge(points_xz, y0, y1):
    """XZ 평면의 다각형을 y0~y1 로 밀어 만든 칼 (앞섶을 파낼 때)"""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in points_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in points_xz]
    n = len(a)
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(n):
        bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _new_obj(bm)
    o.hide_render = True
    o.name = "cutter"
    return o


def capsule(seg, name, slot, pts, x=0.0, y=0.0, ball_bottom=True, ball_top=True, segs=18, subsurf=0, depth=1.0):
    """
    세로 캡슐. pts = [(z, 반지름[, x])] 아래 → 위. 양 끝은 그 점을 중심으로 한 반구.
    이웃 조각과 관절에서 같은 중심·같은 반지름의 구를 나눠 가지므로, 서 있을 때는 한 줄로 이어지고
    굽혀도 틈이나 혹이 생기지 않음.  depth = 앞뒤 두께 비율
    """
    rings = []
    A = (78, 62, 46, 30, 15)
    z0, r0 = pts[0][0], pts[0][1]
    x0 = pts[0][2] if len(pts[0]) > 2 else x
    if ball_bottom:
        for a in A:
            rr = r0 * math.cos(math.radians(a))
            rings.append((z0 - r0 * math.sin(math.radians(a)), rr, rr * depth, x0, y))
    for p in pts:
        px = p[2] if len(p) > 2 else x
        rings.append((p[0], p[1], p[1] * depth, px, y))
    z1, r1 = pts[-1][0], pts[-1][1]
    x1 = pts[-1][2] if len(pts[-1]) > 2 else x
    if ball_top:
        for a in reversed(A):
            rr = r1 * math.cos(math.radians(a))
            rings.append((z1 + r1 * math.sin(math.radians(a)), rr, rr * depth, x1, y))
    return loft(seg, name, slot, rings, segs=segs, subsurf=subsurf, bulge=0.25)


# ---------------------------------------------------------------- 몸
TORSO = [(0.392, 0.143, 0.105), (0.43, 0.145, 0.106), (0.48, 0.148, 0.107), (0.53, 0.151, 0.107), (0.565, 0.147, 0.101), (0.59, 0.128, 0.09), (0.606, 0.095, 0.072)]
HIPS = [(0.288, 0.108, 0.086), (0.305, 0.13, 0.096), (0.335, 0.138, 0.1), (0.38, 0.14, 0.102), (0.428, 0.138, 0.101)]
ARM_X = 0.19
SHOULDER = (0.176, 0.54)
ELBOW_Z, WRIST_Z = 0.47, 0.385
R_SH, R_EL, R_WR = 0.047, 0.045, 0.041
LEG_X, HIP_Z, KNEE_Z, ANKLE_Z = 0.072, 0.30, 0.185, 0.078
R_HIP, R_KNEE, R_ANK = 0.066, 0.06, 0.055


def shoulder_balls(slot, grow=0.0015):
    """몸통에 녹여 넣을 어깨 (재료). 팔 윗부분과 같은 중심·같은 굵기라 팔이 몸에서 그대로 뻗어 나옴"""
    out = []
    for s in (-1, 1):
        r = R_SH + grow
        out.append(raw(ball("UpperTorso", "sh", slot, (s * SHOULDER[0], 0, SHOULDER[1]), (r, r, r), u=20, v=14)))
        # 소매 머리: 팔 윗부분을 덮는 짧은 통. 몸통에서 팔로 넘어가는 자리가 어깨가 아니라 팔 위에서 부드럽게 끝남
        out.append(raw(capsule("UpperTorso", "sc", slot, [(0.5, r + 0.0005, s * ARM_X - s * 0.003), (SHOULDER[1], r, s * SHOULDER[0])], ball_bottom=False)))
        # 어깨에서 목 쪽으로 이어지는 비탈
        out.append(raw(ball("UpperTorso", "tr", slot, (s * 0.112, 0, 0.568), (0.085, 0.07, 0.036), rot=(0, s * 26, 0), u=16, v=10)))
    return out


def torso_rings(scale=1.0, zmin=None):
    return [(z, rx * scale, ry * scale) for z, rx, ry in TORSO if zmin is None or z >= zmin]


def build_head():
    parts = [loft("Head", "h", "skin", HEAD_RINGS, segs=24, subsurf=1, bulge=0.42)]
    for s in (-1, 1):
        parts.append(ball("Head", "e", "skin", (s * 0.17, 0.012, 0.752), (0.024, 0.03, 0.04), u=16, v=10))
    parts.append(ball("Head", "n", "skin", (0, face_y(0, 0.748) - 0.002, 0.748), (0.016, 0.016, 0.013), u=12, v=8))
    fuse("Head", "Skin", "skin", parts, voxel=0.0035, smooth=5, tris=3200)
    eyes, shines, brows, blush = [], [], [], []
    for s in (-1, 1):
        x, z = s * 0.066, 0.782
        y = face_y(x, z)
        eyes.append(ball("Head", "eye", "black", (x, y + 0.004, z), (0.021, 0.012, 0.034), rot=(0, 0, s * 18), u=20, v=12))
        shines.append(ball("Head", "sh", "white", (x - 0.006, y - 0.007, z + 0.014), (0.0075, 0.005, 0.0085), u=12, v=8))
        bz = 0.838
        brows.append(ball("Head", "br", "hair", (x * 1.02, face_y(x, bz) - 0.001, bz), (0.03, 0.008, 0.0085), rot=(0, s * 10, s * 20), u=14, v=8))
        cx, cz = s * 0.112, 0.728
        blush.append(ball("Head", "bl", "blush", (cx, face_y(cx, cz) + 0.004, cz), (0.027, 0.008, 0.019), rot=(0, 0, s * 36), u=16, v=8))
    join("Head", "Eyes", "black", eyes)
    join("Head", "EyeShine", "white", shines)
    join("Head", "Brows", "hair", brows)
    join("Head", "Blush", "blush", blush)
    mz = 0.708
    pts = []
    for i in range(7):
        t = i / 6
        x = -0.034 + 0.068 * t
        z = mz + 0.013 * (2 * t - 1) ** 2
        pts.append((x, face_y(x, z) - 0.002, z))
    tube("Head", "Mouth", "mouth", pts, 0.0048)


def build_torso():
    # 윗옷 몸통: 허리 아래로 살짝 내려와 바지를 덮음(이음새가 옷자락처럼 보임)
    body = raw(loft("UpperTorso", "b", "top", TORSO, segs=28, power=2.7, bulge=0.3))
    fuse("UpperTorso", "Body", "top", [body] + shoulder_balls("top"), voxel=0.003, smooth=8, tris=4200)
    loft("UpperTorso", "Inner", "top2", [(z, rx * 0.985, ry * 0.985) for z, rx, ry in TORSO], segs=28, power=2.7, bulge=0.3)
    capsule("UpperTorso", "Neck", "skin", [(0.598, 0.05), (0.632, 0.049)], ball_bottom=False, ball_top=False)
    loft("LowerTorso", "Hips", "bottom", HIPS, segs=18, power=2.7, bulge=0.4)


def build_arms():
    def side(n, s):
        ax, sx = s * ARM_X, s * SHOULDER[0]
        up = [(ELBOW_Z, R_EL, ax), (0.52, 0.047, ax - s * 0.002), (SHOULDER[1], R_SH, sx)]
        lo = [(WRIST_Z, R_WR, ax), (0.43, 0.043, ax), (ELBOW_Z, R_EL, ax)]
        capsule(f"{n}UpperArm", "Sleeve", "top", up)
        # 긴소매 아래팔 + 소맷단(살짝 도톰하게 이어진 단)
        lower = raw(capsule(f"{n}LowerArm", "l", "top", lo, ball_bottom=False))
        cuff = raw(loft(f"{n}LowerArm", "c", "top", [(WRIST_Z - 0.006, R_WR + 0.006, R_WR + 0.006, ax, 0), (WRIST_Z + 0.02, R_WR + 0.0065, R_WR + 0.0065, ax, 0)], segs=16, bulge=0.25))
        fuse(f"{n}LowerArm", "Sleeve", "top", [lower, cuff], voxel=0.003, smooth=4, tris=700)
        # 반소매: 윗팔 위쪽만 소매
        capsule(f"{n}UpperArm", "ShortSleeve", "top", [(0.512, 0.054, ax - s * 0.002), (0.525, 0.0525, ax - s * 0.004), (SHOULDER[1], R_SH + 0.003, sx)], ball_bottom=False)
        capsule(f"{n}UpperArm", "Skin", "skin", [(ELBOW_Z, R_EL - 0.002, ax), (0.505, 0.045, ax - s * 0.002), (0.53, 0.045, sx)])
        capsule(f"{n}LowerArm", "Skin", "skin", [(WRIST_Z, R_WR - 0.001, ax), (0.43, 0.042, ax), (ELBOW_Z, R_EL - 0.002, ax)])
        # 손: 손목 구 + 손바닥 + 엄지를 한 덩어리로
        wrist = ball(f"{n}Hand", "w", "skin", (ax, 0, WRIST_Z), (R_WR - 0.002, R_WR - 0.002, R_WR - 0.002), u=14, v=10)
        palm = ball(f"{n}Hand", "p", "skin", (ax, -0.004, 0.343), (0.036, 0.044, 0.047), u=16, v=12)
        thumb = ball(f"{n}Hand", "t", "skin", (ax - s * 0.016, -0.04, 0.353), (0.015, 0.02, 0.026), rot=(24, 0, 0), u=12, v=8)
        fuse(f"{n}Hand", "Mitten", "skin", [wrist, palm, thumb], voxel=0.003, smooth=6, tris=700)

    both(side)


def build_legs():
    def side(n, s):
        x = s * LEG_X
        D = 1.04
        capsule(f"{n}UpperLeg", "Leg", "bottom", [(KNEE_Z, R_KNEE), (0.24, 0.063), (HIP_Z, R_HIP)], x=x, depth=D)
        capsule(f"{n}LowerLeg", "Leg", "bottom", [(ANKLE_Z, R_ANK + 0.003), (0.13, 0.058), (KNEE_Z, R_KNEE)], x=x, depth=D, ball_bottom=False)
        capsule(f"{n}UpperLeg", "Shorts", "bottom", [(0.222, 0.072), (0.25, 0.072), (HIP_Z, R_HIP + 0.004)], x=x, depth=D, ball_bottom=False)
        capsule(f"{n}UpperLeg", "Skin", "legs", [(KNEE_Z, R_KNEE - 0.004), (0.24, 0.058), (0.285, 0.06)], x=x, depth=D)
        capsule(f"{n}LowerLeg", "Skin", "legs", [(ANKLE_Z, R_ANK - 0.004), (0.13, 0.053), (KNEE_Z, R_KNEE - 0.004)], x=x, depth=D)
        loft(f"{n}LowerLeg", "Cuff", "top2", [(ANKLE_Z - 0.004, 0.064, 0.066, x, 0), (ANKLE_Z + 0.024, 0.064, 0.066, x, 0)], segs=16, bulge=0.15)

        def shoe(name, rings, tris=900, sole=None):
            body = raw(loft(f"{n}Foot", "b", "shoes", [(z, rx, ry, x, cy) for (z, rx, ry, cy) in rings], segs=20, power=2.3, bulge=0.3))
            ankle = raw(ball(f"{n}Foot", "a", "shoes", (x, 0, ANKLE_Z), (R_ANK + 0.001, (R_ANK + 0.001) * 1.04, R_ANK + 0.001), u=14, v=10))
            fuse(f"{n}Foot", name, "shoes", [body, ankle], voxel=0.0032, smooth=5, tris=tris)
            if sole:
                loft(f"{n}Foot", name + "Sole", "sole", [(z, rx, ry, x, cy) for (z, rx, ry, cy) in sole], segs=20, power=2.3, bulge=0.25)

        shoe("Sneaker", [(0.012, 0.059, 0.097, -0.03), (0.04, 0.063, 0.101, -0.032), (0.066, 0.058, 0.08, -0.016), (0.09, 0.054, 0.058, 0.0)],
             sole=[(0.0, 0.063, 0.103, -0.03), (0.02, 0.065, 0.105, -0.031)])
        shoe("Boot", [(0.012, 0.061, 0.099, -0.03), (0.04, 0.066, 0.104, -0.032), (0.07, 0.063, 0.082, -0.014), (0.1, 0.064, 0.067, 0.0), (0.138, 0.066, 0.069, 0.0)], tris=1100,
             sole=[(0.0, 0.065, 0.105, -0.03), (0.018, 0.067, 0.107, -0.031)])
        shoe("Flat", [(0.0, 0.057, 0.095, -0.03), (0.026, 0.061, 0.099, -0.032), (0.05, 0.054, 0.072, -0.014), (0.07, 0.052, 0.055, 0.0)])

    both(side)


# ---------------------------------------------------------------- 옷
def collar_band(seg, slot, z0, z1, r0, r1, gap=0.03, y=0.0):
    """목을 두른 깃: 아래가 넓은 띠를 앞에서 V 로 벌림 (재료)"""
    band = loft(seg, "cb", slot, [(z0, r0 * 1.12, r0, 0, y), ((z0 + z1) / 2, (r0 + r1) / 2 * 1.1, (r0 + r1) / 2, 0, y), (z1, r1 * 1.08, r1, 0, y)], segs=24, bulge=0.2)
    return band


def build_tops():
    # 벨트 + 버클
    loft("LowerTorso", "Belt", "black", [(0.398, 0.1445, 0.1065), (0.424, 0.1445, 0.1065)], segs=28, power=2.7, bulge=0.1)
    ball("LowerTorso", "Buckle", "metal", (0, -0.108, 0.411), (0.02, 0.006, 0.016), u=12, v=8)
    # 줄무늬(마리니에르): 옷 표면에 붙은 얇은 띠
    stripes = []
    for z in (0.425, 0.46, 0.495, 0.53, 0.562):
        rx, ry = None, None
        for a, b in zip(TORSO, TORSO[1:]):
            if a[0] <= z <= b[0]:
                t = (z - a[0]) / (b[0] - a[0])
                rx, ry = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
        stripes.append(loft("UpperTorso", "s", "top2", [(z - 0.008, rx + 0.0045, ry + 0.0045), (z + 0.008, rx + 0.0045, ry + 0.0045)], segs=28, power=2.7, bulge=0.03))
    join("UpperTorso", "Stripes", "top2", stripes)

    def arm_stripes(n, s):
        ax = s * ARM_X
        a = [loft(f"{n}UpperArm", "s", "top2", [(z - 0.007, 0.0515, 0.0515, ax - s * 0.003, 0), (z + 0.007, 0.0515, 0.0515, ax - s * 0.003, 0)], segs=16, bulge=0.03) for z in (0.495, 0.53)]
        join(f"{n}UpperArm", "Stripes", "top2", a)
        b = [loft(f"{n}LowerArm", "s", "top2", [(z - 0.007, 0.048, 0.048, ax, 0), (z + 0.007, 0.048, 0.048, ax, 0)], segs=16, bulge=0.03) for z in (0.42, 0.455)]
        join(f"{n}LowerArm", "Stripes", "top2", b)

    both(arm_stripes)

    # 재킷: 몸통보다 살짝 큰 겉옷을 앞에서 V 로 파내고, 라펠과 깃을 한 표면으로 녹임
    def jacket(name, tris=4800):
        shell = raw(loft("UpperTorso", "j", "top", torso_rings(1.045), segs=28, power=2.7, bulge=0.3))
        pieces = [shell] + shoulder_balls("top", 0.003)
        for s in (-1, 1):
            pieces.append(raw(ball("UpperTorso", "l", "top", (s * 0.047, -0.109, 0.528), (0.03, 0.012, 0.078), rot=(-5, s * 25, 0), u=16, v=10)))
        pieces.append(raw(collar_band("UpperTorso", "top", 0.585, 0.622, 0.092, 0.07, y=0.004)))
        cut = wedge([(0, 0.452), (0.062, 0.64), (-0.062, 0.64)], -0.3, -0.03)
        o = fuse("UpperTorso", name, "top", pieces, voxel=0.003, smooth=7, cutters=[cut], tris=tris)
        bpy.data.objects.remove(cut)
        return o

    jacket("Jacket")
    btn = [ball("UpperTorso", "b", "black", (0.0, -0.1135, z), (0.009, 0.006, 0.009), u=10, v=8) for z in (0.412, 0.438)]
    join("UpperTorso", "Buttons", "black", btn)
    # 셔츠 깃: 목둘레 띠를 앞에서 벌린 것
    band = raw(collar_band("UpperTorso", "top2", 0.59, 0.618, 0.082, 0.064, y=0.002))
    cut = wedge([(0, 0.575), (0.03, 0.64), (-0.03, 0.64)], -0.3, 0.0)
    fuse("UpperTorso", "Collar", "top2", [band], voxel=0.003, smooth=4, cutters=[cut], tris=700)
    bpy.data.objects.remove(cut)

    # 후드티: 몸통 + 뒤로 넘긴 모자 + 앞주머니를 한 표면으로
    body = raw(loft("UpperTorso", "b", "top", torso_rings(1.03), segs=28, power=2.7, bulge=0.3))
    hood = raw(ball("UpperTorso", "h", "top", (0, 0.078, 0.598), (0.108, 0.07, 0.052), rot=(-24, 0, 0), u=20, v=12))
    rim = raw(loft("UpperTorso", "r", "top", [(0.586, 0.092, 0.076, 0, 0.004), (0.622, 0.08, 0.068, 0, 0.004)], segs=20, bulge=0.3))
    pocket = raw(ball("UpperTorso", "p", "top", (0, -0.103, 0.448), (0.078, 0.016, 0.036), u=16, v=10))
    fuse("UpperTorso", "Hoodie", "top", [body, hood, rim, pocket] + shoulder_balls("top", 0.0025), voxel=0.003, smooth=8, tris=4800)
    strings = [tube("UpperTorso", "s", "white", [(s * 0.026, -0.082, 0.606), (s * 0.03, -0.112, 0.575), (s * 0.03, -0.1155, 0.53)], 0.0042) for s in (-1, 1)]
    join("UpperTorso", "HoodStrings", "white", strings)

    # 코트 자락·치마: 허리에서 이어져 아래로 퍼짐 (두께가 있는 천)
    def skirt(name, slot, rings, power=2.7):
        o = loft("LowerTorso", name, slot, rings, segs=28, power=power, cap_bottom=False, bulge=0.1, subsurf=1)
        sol = o.modifiers.new("sol", "SOLIDIFY")
        sol.thickness = 0.01
        sol.offset = -1
        return o

    skirt("CoatSkirt", "top", [(0.168, 0.176, 0.134), (0.23, 0.168, 0.127), (0.31, 0.158, 0.117), (0.38, 0.152, 0.111), (0.43, 0.151, 0.11)])
    loft("LowerTorso", "CoatBelt", "top2", [(0.394, 0.1545, 0.1135), (0.424, 0.1545, 0.1135)], segs=28, power=2.7, bulge=0.1)
    skirt("Skirt", "bottom", [(0.2, 0.19, 0.15), (0.26, 0.176, 0.136), (0.33, 0.158, 0.118), (0.39, 0.147, 0.108), (0.43, 0.144, 0.106)], power=2.4)
    skirt("DressSkirt", "top", [(0.19, 0.196, 0.156), (0.26, 0.178, 0.138), (0.33, 0.16, 0.12), (0.39, 0.15, 0.11), (0.432, 0.1485, 0.109)], power=2.4)


# ---------------------------------------------------------------- 머리카락·모자
def lock(root, mid, tip, r0, flat=0.55, n=7, segs=10):
    """굵은 머리 가닥: 뿌리에서 끝으로 갈수록 가늘어지는 휜 덩어리 (재료)"""
    root, mid, tip = Vector(root), Vector(mid), Vector(tip)
    center = Vector(HEAD_C)
    bm = bmesh.new()
    loops = []
    for i in range(n + 1):
        t = i / n
        p = (1 - t) ** 2 * root + 2 * (1 - t) * t * mid + t * t * tip
        tan = (2 * (1 - t) * (mid - root) + 2 * t * (tip - mid)).normalized()
        out = (p - center)
        out = (out - tan * out.dot(tan)).normalized()  # 머리 바깥 방향
        side = tan.cross(out).normalized()
        r = r0 * max(0.22, (1 - t ** 1.7)) * (0.75 + 0.25 * math.sin(math.pi * min(1, t * 2.2)))
        loops.append([bm.verts.new(p + side * math.cos(2 * math.pi * k / segs) * r + out * math.sin(2 * math.pi * k / segs) * r * flat) for k in range(segs)])
    for a_, b_ in zip(loops, loops[1:]):
        for k in range(segs):
            bm.faces.new((a_[k], a_[(k + 1) % segs], b_[(k + 1) % segs], b_[k]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _new_obj(bm)
    ss = o.modifiers.new("ss", "SUBSURF")
    ss.levels = 1
    return o


def surf(phi_deg, z, k=1.08):
    """머리 표면 위의 점. phi = 0 이 얼굴 정면, + 가 오른쪽(+x)"""
    rx, ry = head_radii(z)
    a = math.radians(phi_deg)
    return (rx * k * math.sin(a), -ry * k * math.cos(a), z)


def build_hair():
    def helmet(z_low, scale=1.05, top=None, back=0.013, lift=0.012):
        """
        머리를 감싸는 덩어리 (얼굴 쪽은 나중에 도려냄).
        뒤로 살짝 밀어(back) 이마 쪽은 두피에 거의 붙고 뒤통수 쪽이 풍성함 → 가발처럼 얹힌 테두리가 안 생김
        """
        rings = [(z + lift * max(0, (z - 0.8)) / (HEAD_TOP - 0.8), rx * scale, ry * scale, 0, back) for z, rx, ry in HEAD_RINGS if z >= z_low and (top is None or z <= top)]
        rings.insert(0, (z_low - 0.012, rings[0][1] * 0.95, rings[0][2] * 0.95, 0, back))
        return raw(loft("Head", "t", "hair", rings, segs=28, bulge=0.5 if top is None else 0.05))

    def face_cut(top=0.868, half_w=0.2, low=0.5):
        """얼굴 창: 이마선이 둥글게 나오도록 앞쪽을 타원으로 도려내는 칼"""
        c = ball("Head", "cut", "none", (0, -0.2, (top + low) / 2), (half_w, 0.2, (top - low) / 2), u=28, v=18)
        PARTS[:] = [p for p in PARTS if p[0] is not c]
        c.hide_render = True
        return c

    def ear_cuts():
        out = []
        for s in (-1, 1):
            c = ball("Head", "cut", "none", (s * 0.19, 0.0, 0.748), (0.05, 0.05, 0.052), u=16, v=12)
            PARTS[:] = [p for p in PARTS if p[0] is not c]
            c.hide_render = True
            out.append(c)
        return out

    def fringe_side():
        # 가르마에서 옆으로 쓸어 넘긴 앞머리 가닥들
        part = -28
        out = []
        for tip, r in ((-78, 0.034), (-52, 0.04), (-10, 0.048), (24, 0.05), (56, 0.044), (80, 0.034)):
            out.append(raw(lock(surf(part, 0.935, 1.0), surf((part + tip) / 2, 0.925, 1.1), surf(tip, 0.868 if abs(tip) < 60 else 0.82, 1.035), r, flat=0.42)))
        return out

    def fringe_bangs():
        # 이마를 덮는 일자 앞머리 가닥들
        return [raw(lock(surf(p, 0.93, 1.0), surf(p, 0.9, 1.1), surf(p, 0.85 - 0.006 * (i % 2), 1.035), 0.046, flat=0.42)) for i, p in enumerate((-68, -42, -15, 13, 40, 66))]

    def sideburns():
        return [raw(lock(surf(s * 82, 0.86, 1.02), surf(s * 80, 0.81, 1.06), surf(s * 76, 0.765, 1.03), 0.02, flat=0.45)) for s in (-1, 1)]

    def side_locks(z_tip=0.66):
        # 얼굴 옆으로 내려오는 긴 가닥
        return [raw(lock(surf(s * 72, 0.9, 1.01), surf(s * 84, 0.79, 1.1), surf(s * 80, z_tip, 1.07), 0.046, flat=0.5)) for s in (-1, 1)]

    def back_curtain(z_low=0.5):
        return [raw(loft("Head", "t", "hair", [(z_low, 0.1, 0.034, 0, 0.128), (z_low + 0.08, 0.146, 0.05, 0, 0.128), (0.68, 0.176, 0.074, 0, 0.116), (0.77, 0.178, 0.085, 0, 0.1)], segs=24, power=2.5, bulge=0.6))]

    def pony():
        return [raw(ball("Head", "k", "hair", (0, 0.158, 0.87), (0.04, 0.04, 0.04), u=14, v=10)),
                raw(lock((0, 0.16, 0.875), (0, 0.27, 0.84), (0, 0.215, 0.66), 0.062, flat=0.9, n=9, segs=12))]

    def curls():
        import random
        rnd = random.Random(7)
        out = []
        for z in (0.83, 0.88, 0.93, 0.965):
            n = {0.83: 11, 0.88: 10, 0.93: 7, 0.965: 3}[z]
            for i in range(n):
                phi = 360 * i / n + rnd.uniform(-10, 10) + (18 if z in (0.88, 0.965) else 0)
                if z == 0.83 and abs((phi + 180) % 360 - 180) < 62:
                    continue  # 이마 쪽은 비움
                x, y, zz = surf(phi, z, 1.1)
                r = rnd.uniform(0.05, 0.062)
                out.append(raw(ball("Head", "c", "hair", (x, y, zz + 0.012), (r, r, r * 0.92), u=12, v=8)))
        out.append(raw(ball("Head", "c", "hair", (0, 0.0, 0.985), (0.07, 0.07, 0.05), u=12, v=8)))
        return out

    def make(name, pieces, cuts, tris=3200, smooth=3):
        fuse("Head", name, "hair", pieces, voxel=0.0034, smooth=smooth, cutters=cuts, tris=tris)
        for c in cuts:
            bpy.data.objects.remove(c)

    # 모자 없을 때
    make("HairShort", [helmet(0.74)] + fringe_side() + sideburns(), [face_cut(0.9, 0.2)] + ear_cuts())
    make("HairBangs", [helmet(0.74)] + fringe_bangs() + sideburns(), [face_cut(0.9, 0.2)] + ear_cuts())
    make("HairBob", [helmet(0.668, 1.07)] + fringe_bangs() + side_locks(0.66), [face_cut(0.9, 0.158, 0.4)], tris=3600)
    make("HairLong", [helmet(0.69, 1.065)] + fringe_side() + side_locks(0.6) + back_curtain(), [face_cut(0.9, 0.158, 0.4)], tris=4200)
    make("HairLongBangs", [helmet(0.69, 1.065)] + fringe_bangs() + side_locks(0.6) + back_curtain(), [face_cut(0.9, 0.158, 0.4)], tris=4200)
    make("HairBun", [helmet(0.74), raw(ball("Head", "b", "hair", (0, 0.05, 0.99), (0.066, 0.066, 0.058), u=16, v=12))] + sideburns(), [face_cut(0.9, 0.2)] + ear_cuts())
    make("HairPony", [helmet(0.74)] + fringe_bangs() + sideburns() + pony(), [face_cut(0.9, 0.2)] + ear_cuts(), tris=3600)
    make("HairCurly", [helmet(0.76, 1.06)] + curls(), [face_cut(0.868, 0.2)] + ear_cuts(), tris=4200, smooth=2)

    # 짧게 민 머리: 두피에 붙은 얇은 층
    make("HairBuzz", [helmet(0.77, 1.022, back=0.004, lift=0.004)], [face_cut(0.905, 0.2)] + ear_cuts(), tris=2000)
    # 뒤로 넘긴 머리: 앞머리 없이 이마가 드러남
    slick = [raw(lock(surf(p, 0.912, 0.99), surf(p * 1.2, 0.955, 1.09), surf(180 - (180 - abs(p)) * 0.5 * (1 if p > 0 else -1), 0.9, 1.07), 0.05, flat=0.4)) for p in (-50, -18, 16, 48)]
    make("HairSlick", [helmet(0.74, 1.045)] + slick + sideburns(), [face_cut(0.912, 0.2)] + ear_cuts())
    # 양갈래
    tails = [raw(lock(surf(s * 112, 0.8, 1.05), (s * 0.275, 0.075, 0.76), (s * 0.225, 0.06, 0.585), 0.06, flat=0.9, n=9, segs=12)) for s in (-1, 1)]
    ties = [raw(ball("Head", "k", "hair", (s * 0.195, 0.062, 0.795), (0.036, 0.036, 0.036), u=12, v=8)) for s in (-1, 1)]
    make("HairPigtails", [helmet(0.74)] + fringe_bangs() + sideburns() + tails + ties, [face_cut(0.9, 0.2)] + ear_cuts(), tris=3800)
    # 양쪽 번(만두머리)
    buns = [raw(ball("Head", "b", "hair", (s * 0.118, 0.03, 0.975), (0.06, 0.06, 0.056), u=16, v=12)) for s in (-1, 1)]
    make("HairTwinBuns", [helmet(0.74)] + fringe_bangs() + sideburns() + buns, [face_cut(0.9, 0.2)] + ear_cuts(), tris=3600)
    # 굽이치는 긴 머리: 어깨로 흘러내리는 굵은 가닥
    waves = []
    for s in (-1, 1):
        waves.append(raw(lock(surf(s * 100, 0.86, 1.04), (s * 0.235, 0.05, 0.7), (s * 0.19, -0.03, 0.555), 0.07, flat=0.75, n=9, segs=12)))
        waves.append(raw(lock(surf(s * 140, 0.86, 1.04), (s * 0.19, 0.17, 0.68), (s * 0.13, 0.13, 0.52), 0.075, flat=0.75, n=9, segs=12)))
    make("HairWavy", [helmet(0.69, 1.065)] + fringe_side() + side_locks(0.62) + back_curtain(0.54) + waves, [face_cut(0.9, 0.158, 0.4)], tris=4600)

    # 수염
    fy = face_y(0, 0.727)
    mou = [raw(lock((0, fy - 0.006, 0.729), (s * 0.03, face_y(s * 0.03, 0.735) - 0.014, 0.734), (s * 0.058, face_y(s * 0.058, 0.72) - 0.003, 0.718), 0.0125, flat=0.6, n=6, segs=8)) for s in (-1, 1)]
    fuse("Head", "Moustache", "hair", mou, voxel=0.0026, smooth=2, tris=700)
    # 턱수염: 머리 아래쪽을 얇게 감싼 층에서 얼굴 윗부분·뒤통수·입 자리를 도려냄 → 턱선을 따라 자연스럽게 붙음
    def beard_shell(scale=1.03):
        rings = [(z, rx * scale, ry * scale) for z, rx, ry in HEAD_RINGS if z <= 0.8]
        rings[0] = (rings[0][0] - 0.004, rings[0][1], rings[0][2])
        return raw(loft("Head", "b", "hair", rings, segs=28, bulge=0.45))

    def beard_cuts(top=0.722, mouth=True):
        cs = [ball("Head", "cut", "none", (0, -0.2, top + 0.085), (0.128, 0.2, 0.085), u=28, v=18),  # 볼·코 주변은 맨살
              wedge([(-0.4, 0.5), (0.4, 0.5), (0.4, 1.0), (-0.4, 1.0)], 0.02, 0.5),  # 귀 뒤로는 없음
              wedge([(-0.4, 0.775), (0.4, 0.775), (0.4, 1.0), (-0.4, 1.0)], -0.5, 0.5)]
        if mouth:
            cs.append(ball("Head", "cut", "none", (0, -0.16, 0.71), (0.05, 0.06, 0.017), u=14, v=10))
        for c in cs:
            PARTS[:] = [p for p in PARTS if p[0] is not c]
        return cs

    cuts = beard_cuts()
    fuse("Head", "Beard", "hair", [beard_shell()], voxel=0.0028, smooth=3, cutters=cuts, tris=1800)
    for c in cuts:
        bpy.data.objects.remove(c)
    # 짧은 턱수염(염소수염): 턱 끝만
    cuts = beard_cuts(top=0.7, mouth=False) + [wedge([(-0.4, 0.5), (-0.07, 0.5), (-0.07, 1.0), (-0.4, 1.0)], -0.5, 0.5), wedge([(0.07, 0.5), (0.4, 0.5), (0.4, 1.0), (0.07, 1.0)], -0.5, 0.5)]
    fuse("Head", "Goatee", "hair", [beard_shell(1.035)], voxel=0.0028, smooth=3, cutters=cuts, tris=700)
    for c in cuts:
        bpy.data.objects.remove(c)

    # 모자 밑으로 보이는 머리 (윗부분 없음)
    def top_cut(z=0.862):
        return wedge([(-0.4, z), (0.4, z), (0.4, 1.3), (-0.4, 1.3)], -0.4, 0.4)

    make("HairUnderShort", [helmet(0.74)] + fringe_bangs() + sideburns(), [face_cut(0.9, 0.2), top_cut()] + ear_cuts(), tris=1600)
    make("HairUnderBob", [helmet(0.668, 1.07)] + fringe_bangs() + side_locks(0.66), [face_cut(0.9, 0.158, 0.4), top_cut()], tris=2200)
    make("HairUnderLong", [helmet(0.69, 1.065)] + fringe_bangs() + side_locks(0.6) + back_curtain(), [face_cut(0.9, 0.158, 0.4), top_cut()], tris=2800)
    make("HairUnderPony", [helmet(0.74)] + fringe_bangs() + sideburns() + pony(), [face_cut(0.9, 0.2), top_cut()] + ear_cuts(), tris=2200)


def build_hats():
    # 베레모
    b = raw(ball("Head", "b", "hat", (0.022, 0.0, 0.955), (0.2, 0.19, 0.05), rot=(-6, -12, 0), u=28, v=14))
    stalk = raw(ball("Head", "s", "hat", (0.035, 0.0, 1.004), (0.012, 0.012, 0.02), u=10, v=8))
    band = raw(loft("Head", "r", "hat", [(0.9, 0.146, 0.135, 0, 0.005), (0.935, 0.138, 0.128, 0.006, 0.005)], segs=24, bulge=0.15))
    fuse("Head", "Beret", "hat", [b, stalk, band], voxel=0.004, smooth=6, tris=2200)
    # 야구모자: 둥근 통 + 앞으로 뻗은 챙 + 꼭지 단추
    dome = loft("Head", "d", "hat", [(0.858, 0.175, 0.161), (0.9, 0.169, 0.156), (0.94, 0.142, 0.132), (0.968, 0.092, 0.086)], segs=28, bulge=0.45, cap_bottom=False)
    brim = loft("Head", "b", "hat", [(0.0, 0.118, 0.1), (0.014, 0.114, 0.096)], segs=24, bulge=0.5)
    brim.matrix_world = Matrix.Translation((0, -0.165, 0.862)) @ Matrix.Rotation(math.radians(-8), 4, "X")
    btn = ball("Head", "k", "hat", (0, 0, 1.006), (0.016, 0.016, 0.009), u=10, v=8)
    join("Head", "Cap", "hat", [dome, brim, btn])
    # 버킷햇
    crown = raw(loft("Head", "c", "hat", [(0.86, 0.174, 0.16), (0.92, 0.16, 0.148), (0.962, 0.13, 0.122)], segs=24, bulge=0.35))
    rim = loft("Head", "r", "hat", [(0.838, 0.258, 0.24), (0.858, 0.228, 0.212), (0.88, 0.176, 0.162)], segs=28, cap_bottom=False, cap_top=False)
    rim.modifiers.new("sol", "SOLIDIFY").thickness = 0.014
    cut = wedge([(-0.4, 0.6), (0.4, 0.6), (0.4, 0.84), (-0.4, 0.84)], -0.4, 0.4)
    bpy.data.objects.remove(cut)
    join("Head", "Bucket", "hat", [crown, rim])
    loft("Head", "BucketBand", "hat2", [(0.878, 0.1775, 0.1635), (0.902, 0.1695, 0.1565)], segs=24, bulge=0.05)
    # 비니
    body = raw(loft("Head", "b", "hat", [(0.85, 0.178, 0.164), (0.91, 0.17, 0.157), (0.96, 0.136, 0.127), (0.99, 0.08, 0.075)], segs=24, bulge=0.55))
    cut = wedge([(-0.3, 0.6), (0.3, 0.6), (0.3, 0.85), (-0.3, 0.85)], -0.4, 0.4)
    fuse("Head", "Beanie", "hat", [body], voxel=0.004, smooth=4, cutters=[cut], tris=1800)
    bpy.data.objects.remove(cut)
    loft("Head", "BeanieFold", "hat2", [(0.84, 0.186, 0.171), (0.886, 0.186, 0.171)], segs=24, bulge=0.14)
    ball("Head", "BeaniePom", "hat2", (0, 0, 1.03), (0.04, 0.04, 0.038), u=16, v=10)

    # 안경·선글라스
    frames = []
    for s in (-1, 1):
        x, z = s * 0.066, 0.782
        y = face_y(x, z) - 0.012
        ring = [(x + math.cos(2 * math.pi * i / 16) * 0.04, y, z + math.sin(2 * math.pi * i / 16) * 0.04) for i in range(17)]
        frames.append(tube("Head", "g", "black", ring, 0.005))
        frames.append(tube("Head", "a", "black", [(s * 0.105, y + 0.004, z + 0.004), (s * 0.165, -0.06, z + 0.006), (s * 0.176, 0.01, z)], 0.0042))
    frames.append(tube("Head", "br", "black", [(-0.027, face_y(0, 0.786) - 0.016, 0.786), (0, face_y(0, 0.79) - 0.02, 0.792), (0.027, face_y(0, 0.786) - 0.016, 0.786)], 0.0045))
    join("Head", "Glasses", "black", frames)
    sg = []
    for s in (-1, 1):
        x, z = s * 0.068, 0.782
        y = face_y(x, z) - 0.01
        sg.append(ball("Head", "l", "black", (x, y, z), (0.048, 0.012, 0.036), rot=(0, 0, s * 20), u=20, v=12))
        sg.append(tube("Head", "a", "black", [(s * 0.11, y + 0.004, z + 0.006), (s * 0.165, -0.06, z + 0.006), (s * 0.176, 0.01, z)], 0.0045))
    sg.append(tube("Head", "br", "black", [(-0.03, face_y(0, 0.79) - 0.016, 0.79), (0.03, face_y(0, 0.79) - 0.016, 0.79)], 0.006))
    join("Head", "Sunglasses", "black", sg)


def build_accessories():
    # 목도리: 목을 두른 고리와 늘어진 자락이 한 천으로 이어짐
    ring = raw(loft("UpperTorso", "r", "accent", [(0.585, 0.1, 0.09), (0.612, 0.108, 0.098), (0.64, 0.094, 0.086)], segs=24, bulge=0.5))
    knot = raw(ball("UpperTorso", "k", "accent", (0.045, -0.096, 0.598), (0.03, 0.024, 0.026), u=14, v=10))
    tail = raw(loft("UpperTorso", "t", "accent", [(0.45, 0.036, 0.015, 0.052, -0.117), (0.5, 0.034, 0.016, 0.052, -0.118), (0.585, 0.03, 0.02, 0.046, -0.103)], segs=16, power=3, bulge=0.35))
    fuse("UpperTorso", "Scarf", "accent", [ring, knot, tail], voxel=0.0036, smooth=6, tris=2200)
    # 배낭
    body = raw(loft("UpperTorso", "b", "bag", [(0.42, 0.095, 0.05, 0, 0.148), (0.47, 0.105, 0.06, 0, 0.153), (0.55, 0.102, 0.058, 0, 0.151), (0.595, 0.08, 0.045, 0, 0.143)], segs=20, power=3, bulge=0.5))
    pocket = raw(ball("UpperTorso", "p", "bag", (0, 0.206, 0.468), (0.07, 0.026, 0.04), u=16, v=10))
    fuse("UpperTorso", "Backpack", "bag", [body, pocket], voxel=0.004, smooth=6, tris=1800)
    straps = [tube("UpperTorso", "s", "bag2", [(s * 0.095, 0.1, 0.6), (s * 0.1, 0.0, 0.615), (s * 0.104, -0.094, 0.578), (s * 0.108, -0.112, 0.5), (s * 0.11, -0.08, 0.44), (s * 0.1, 0.09, 0.435)], 0.012) for s in (-1, 1)]
    join("UpperTorso", "BackpackStraps", "bag2", straps)
    # 크로스백
    strap = tube("UpperTorso", "s", "bag2", [(-0.13, 0.085, 0.588), (-0.11, -0.03, 0.608), (-0.03, -0.112, 0.54), (0.09, -0.112, 0.44), (0.154, -0.03, 0.4), (0.13, 0.092, 0.42), (0.0, 0.114, 0.52), (-0.13, 0.085, 0.588)], 0.008)
    join("UpperTorso", "CrossStrap", "bag2", [strap])
    bag = raw(loft("LowerTorso", "b", "bag", [(0.325, 0.03, 0.055, 0.17, -0.02), (0.36, 0.036, 0.062, 0.172, -0.02), (0.41, 0.032, 0.058, 0.17, -0.02)], segs=16, power=3, bulge=0.5))
    flap = raw(ball("LowerTorso", "f", "bag", (0.2, -0.02, 0.392), (0.012, 0.058, 0.026), u=14, v=10))
    fuse("LowerTorso", "CrossBag", "bag", [bag, flap], voxel=0.0034, smooth=5, tris=1000)
    # 토트백: 어깨에 메고 겨드랑이 아래로 늘어뜨린 납작한 천 가방. 몸통 옆과 팔 사이에 끼어 있고,
    # 팔보다 앞뒤로 넓어서 팔 앞뒤로 가방이 보임. 끈은 어깨 위(목과 팔 사이)를 넘어감
    TX = -0.153
    loft("UpperTorso", "Tote", "bag", [(0.255, 0.012, 0.092, TX, 0.004), (0.285, 0.015, 0.1, TX, 0.004), (0.4, 0.015, 0.102, TX, 0.004), (0.448, 0.013, 0.1, TX, 0.004)], segs=24, power=7, bulge=0.1)
    loft("UpperTorso", "ToteHem", "bag2", [(0.438, 0.0155, 0.103, TX, 0.004), (0.454, 0.0155, 0.103, TX, 0.004)], segs=24, power=7, bulge=0.1)
    th = []
    for dx in (-0.008, 0.008):
        th.append(tube("UpperTorso", "h", "bag2", [(TX + dx, -0.066, 0.45), (TX + dx + 0.004, -0.09, 0.515), (TX + dx + 0.012, -0.082, 0.575), (TX + dx + 0.018, -0.04, 0.602),
                                                    (TX + dx + 0.02, 0.004, 0.609),
                                                    (TX + dx + 0.018, 0.046, 0.602), (TX + dx + 0.012, 0.088, 0.575), (TX + dx + 0.004, 0.096, 0.515), (TX + dx, 0.074, 0.45)], 0.007))
    join("UpperTorso", "ToteHandles", "bag2", th)
    # 카메라
    cb = raw(loft("UpperTorso", "b", "black", [(0.462, 0.046, 0.022, 0, -0.132), (0.512, 0.046, 0.022, 0, -0.132)], segs=16, power=4, bulge=0.25))
    lens = raw(ball("UpperTorso", "l", "black", (0, -0.158, 0.487), (0.024, 0.02, 0.024), u=14, v=10))
    top = raw(ball("UpperTorso", "t", "black", (0.022, -0.132, 0.515), (0.014, 0.012, 0.008), u=10, v=8))
    fuse("UpperTorso", "Camera", "black", [cb, lens, top], voxel=0.003, smooth=3, tris=1000)
    ball("UpperTorso", "CameraLens", "metal", (0, -0.176, 0.487), (0.013, 0.006, 0.013), u=12, v=8)
    cs = [tube("UpperTorso", "s", "black", [(s * 0.04, -0.128, 0.512), (s * 0.07, -0.106, 0.57), (s * 0.085, -0.02, 0.616), (s * 0.06, 0.07, 0.604)], 0.005) for s in (-1, 1)]
    join("UpperTorso", "CameraStrap", "black", cs)
    # 헤드폰
    hp = [tube("UpperTorso", "b", "black", [(-0.1, -0.03, 0.62), (-0.085, 0.07, 0.612), (0, 0.105, 0.608), (0.085, 0.07, 0.612), (0.1, -0.03, 0.62)], 0.01)]
    join("UpperTorso", "Headphones", "black", hp)
    cups = [ball("UpperTorso", "c", "accent", (s * 0.098, -0.06, 0.612), (0.03, 0.042, 0.042), rot=(0, 0, s * 12), u=16, v=10) for s in (-1, 1)]
    join("UpperTorso", "HeadphoneCups", "accent", cups)
    # 바게트 + 종이봉투
    bag = loft("RightLowerArm", "p", "paper", [(0.0, 0.026, 0.026), (0.11, 0.03, 0.03)], segs=16, power=3, bulge=0.2, cap_top=False)
    bread = loft("RightLowerArm", "b", "bread", [(0.08, 0.022, 0.022), (0.16, 0.025, 0.025), (0.25, 0.024, 0.024), (0.31, 0.016, 0.016)], segs=16, bulge=0.9)
    m = Matrix.Translation((0.2, -0.062, 0.335)) @ Matrix.Rotation(math.radians(16), 4, "X")
    for o in (bag, bread):
        o.matrix_world = m
    join("RightLowerArm", "BaguetteBag", "paper", [bag])
    join("RightLowerArm", "Baguette", "bread", [bread])


def build_variety():
    """기준 품질에 맞춘 추가 부품: 모자·옷·신발·소품"""
    # 보터(밀짚모자): 납작한 통 + 평평한 챙 + 리본
    crown = loft("Head", "c", "hat", [(0.872, 0.162, 0.152), (0.9, 0.16, 0.15), (0.95, 0.158, 0.148)], segs=28, power=2.2, bulge=0.1)
    brim = loft("Head", "b", "hat", [(0.866, 0.255, 0.24), (0.874, 0.258, 0.243), (0.882, 0.255, 0.24)], segs=32, bulge=0.2)
    join("Head", "Boater", "hat", [crown, brim])
    loft("Head", "BoaterBand", "hat2", [(0.884, 0.1645, 0.1545), (0.912, 0.1635, 0.1535)], segs=28, power=2.2, bulge=0.05)
    # 머리띠 · 리본
    tube("Head", "Headband", "accent", [surf(-90, 0.83, 1.09), surf(-90, 0.9, 1.1), (0, 0.004, 0.972), surf(90, 0.9, 1.1), surf(90, 0.83, 1.09)], 0.012)
    bow = [raw(ball("Head", "b", "accent", (0.1 + s * 0.04, -0.02, 0.965 + abs(s) * 0.004), (0.04, 0.02, 0.03), rot=(0, s * -25, 0), u=14, v=10)) for s in (-1, 1)]
    bow.append(raw(ball("Head", "k", "accent", (0.1, -0.022, 0.962), (0.016, 0.02, 0.018), u=10, v=8)))
    o = fuse("Head", "Bow", "accent", bow, voxel=0.003, smooth=3, tris=900)
    # 목 폴라
    loft("UpperTorso", "Turtle", "top", [(0.588, 0.07, 0.066), (0.612, 0.067, 0.063), (0.638, 0.062, 0.059)], segs=20, bulge=0.5)
    # 조끼: 소매 없는 겉옷 (안의 셔츠 소매가 보임)
    shell = raw(loft("UpperTorso", "v", "vest", torso_rings(1.05), segs=28, power=2.7, bulge=0.3))
    cut = wedge([(0, 0.47), (0.07, 0.64), (-0.07, 0.64)], -0.3, -0.03)
    arm_cuts = []
    for s in (-1, 1):
        c = ball("UpperTorso", "cut", "none", (s * 0.19, 0, 0.535), (0.06, 0.2, 0.064), u=16, v=12)
        PARTS[:] = [p for p in PARTS if p[0] is not c]
        arm_cuts.append(c)
    fuse("UpperTorso", "Vest", "vest", [shell], voxel=0.003, smooth=6, cutters=[cut] + arm_cuts, tris=3600)
    for c in [cut] + arm_cuts:
        bpy.data.objects.remove(c)
    # 멜빵바지 가슴판 + 어깨끈 + 단추
    bib = raw(loft("UpperTorso", "b", "bottom", [(0.4, 0.092, 0.02, 0, -0.098), (0.47, 0.09, 0.02, 0, -0.1), (0.535, 0.082, 0.02, 0, -0.1)], segs=20, power=4, bulge=0.3))
    back = raw(loft("UpperTorso", "k", "bottom", [(0.4, 0.092, 0.02, 0, 0.098), (0.46, 0.085, 0.02, 0, 0.1), (0.5, 0.06, 0.02, 0, 0.1)], segs=20, power=4, bulge=0.3))
    straps = [raw(tube("UpperTorso", "s", "bottom", [(s * 0.066, -0.108, 0.52), (s * 0.085, -0.094, 0.585), (s * 0.09, 0.0, 0.616), (s * 0.07, 0.096, 0.585), (s * 0.04, 0.11, 0.5)], 0.015)) for s in (-1, 1)]
    fuse("UpperTorso", "Bib", "bottom", [bib, back] + straps, voxel=0.003, smooth=3, tris=2600)
    join("UpperTorso", "BibButtons", "metal", [ball("UpperTorso", "b", "metal", (s * 0.066, -0.122, 0.522), (0.011, 0.006, 0.011), u=10, v=8) for s in (-1, 1)])
    # 긴 앞치마 (카페 직원)
    apron = loft("LowerTorso", "a", "white", [(0.13, 0.15, 0.03, 0, -0.1), (0.25, 0.15, 0.03, 0, -0.094), (0.36, 0.146, 0.03, 0, -0.09), (0.418, 0.142, 0.03, 0, -0.088)], segs=24, power=5, bulge=0.2)
    tie_ = loft("LowerTorso", "t", "white", [(0.398, 0.146, 0.108), (0.42, 0.146, 0.108)], segs=28, power=2.7, bulge=0.1)
    fuse("LowerTorso", "Apron", "white", [raw(apron), raw(tie_)], voxel=0.003, smooth=3, tris=1800)
    # 넥타이 · 나비넥타이
    tie = [raw(ball("UpperTorso", "k", "accent", (0, -0.094, 0.588), (0.018, 0.014, 0.016), u=10, v=8)),
           raw(loft("UpperTorso", "t", "accent", [(0.455, 0.004, 0.006, 0, -0.112), (0.475, 0.022, 0.008, 0, -0.112), (0.56, 0.015, 0.008, 0, -0.104), (0.585, 0.012, 0.008, 0, -0.096)], segs=12, power=3, bulge=0.3))]
    fuse("UpperTorso", "Tie", "accent", tie, voxel=0.0024, smooth=2, tris=700)
    bt = [raw(ball("UpperTorso", "w", "accent", (s * 0.028, -0.096, 0.59), (0.026, 0.012, 0.02), rot=(0, s * 12, 0), u=12, v=8)) for s in (-1, 1)]
    bt.append(raw(ball("UpperTorso", "k", "accent", (0, -0.1, 0.59), (0.011, 0.012, 0.012), u=10, v=8)))
    fuse("UpperTorso", "BowTie", "accent", bt, voxel=0.0024, smooth=2, tris=600)
    # 발목까지 오는 긴 치마
    o = loft("LowerTorso", "LongSkirt", "bottom", [(0.085, 0.2, 0.158), (0.18, 0.186, 0.146), (0.3, 0.164, 0.124), (0.39, 0.148, 0.108), (0.43, 0.144, 0.106)], segs=28, power=2.4, cap_bottom=False, bulge=0.1)
    sol = o.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.01
    sol.offset = -1

    def hands(n, s):
        ax = s * ARM_X
        x = s * LEG_X
        # 하이탑 운동화
        body = raw(loft(f"{n}Foot", "b", "shoes", [(z, rx, ry, x, cy) for (z, rx, ry, cy) in [(0.012, 0.06, 0.098, -0.03), (0.04, 0.064, 0.102, -0.032), (0.07, 0.061, 0.08, -0.014), (0.118, 0.063, 0.066, 0.0)]], segs=20, power=2.3, bulge=0.3))
        ankle = raw(ball(f"{n}Foot", "a", "shoes", (x, 0, ANKLE_Z), (R_ANK + 0.001, (R_ANK + 0.001) * 1.04, R_ANK + 0.001), u=14, v=10))
        fuse(f"{n}Foot", "HighTop", "shoes", [body, ankle], voxel=0.0032, smooth=5, tris=1000)
        loft(f"{n}Foot", "HighTopSole", "sole", [(0.0, 0.064, 0.104, x, -0.03), (0.022, 0.066, 0.106, x, -0.031)], segs=20, power=2.3, bulge=0.25)
        ball(f"{n}Foot", "HighTopToe", "sole", (x, -0.105, 0.036), (0.045, 0.03, 0.026), u=14, v=10)

    both(hands)
    ax = ARM_X
    # 꽃다발 (오른손): 종이로 싼 줄기 + 꽃송이
    wrap = loft("RightHand", "w", "paper", [(0.0, 0.012, 0.012), (0.07, 0.03, 0.03), (0.12, 0.05, 0.05)], segs=14, bulge=0.2, cap_top=False)
    m = Matrix.Translation((ax + 0.004, -0.055, 0.31)) @ Matrix.Rotation(math.radians(22), 4, "X")
    wrap.matrix_world = m
    join("RightHand", "BouquetWrap", "paper", [wrap])
    fl = []
    for i, (fx, fy_, fz, r) in enumerate([(0, 0, 0.14, 0.028), (0.03, 0.01, 0.13, 0.024), (-0.03, 0.008, 0.132, 0.024), (0.012, -0.03, 0.128, 0.022), (-0.014, 0.03, 0.128, 0.022), (0.0, 0.0, 0.168, 0.02)]):
        b = ball("RightHand", "f", "accent", (fx, fy_, fz), (r, r, r * 0.85), u=12, v=8)
        b.matrix_world = m
        fl.append(raw(b))
    fuse("RightHand", "BouquetFlowers", "accent", fl, voxel=0.003, smooth=2, tris=1400)
    lv = []
    for (fx, fy_, fz) in [(0.04, -0.012, 0.11), (-0.042, 0.0, 0.112), (0.0, 0.04, 0.11)]:
        b = ball("RightHand", "l", "leaf", (fx, fy_, fz), (0.02, 0.02, 0.014), u=10, v=6)
        b.matrix_world = m
        lv.append(b)
    join("RightHand", "BouquetLeaves", "leaf", lv)
    # 쇼핑백 (왼손)
    loft("LeftHand", "ShoppingBag", "bag", [(0.16, 0.026, 0.07, -ax - 0.004, -0.004), (0.22, 0.03, 0.074, -ax - 0.004, -0.004), (0.292, 0.03, 0.074, -ax - 0.004, -0.004)], segs=20, power=6, bulge=0.12)
    hd = [tube("LeftHand", "h", "bag2", [(-ax - 0.004, y, 0.292), (-ax - 0.004, y * 0.6, 0.325), (-ax - 0.004, 0, 0.338)], 0.0045) for y in (-0.04, 0.04)]
    join("LeftHand", "ShoppingBagHandles", "bag2", hd)
    # 커피 컵 (오른손)
    loft("RightHand", "CoffeeCup", "white", [(0.325, 0.02, 0.02, ax, -0.062), (0.39, 0.026, 0.026, ax, -0.062)], segs=16, bulge=0.1)
    loft("RightHand", "CoffeeSleeve", "paper", [(0.342, 0.0225, 0.0225, ax, -0.062), (0.37, 0.025, 0.025, ax, -0.062)], segs=16, bulge=0.05)
    loft("RightHand", "CoffeeLid", "black", [(0.388, 0.0275, 0.0275, ax, -0.062), (0.397, 0.026, 0.026, ax, -0.062)], segs=16, bulge=0.3)
    # 접은 우산 (왼팔에 걸침)
    um = loft("LeftLowerArm", "u", "accent", [(0.0, 0.006, 0.006), (0.04, 0.02, 0.02), (0.2, 0.024, 0.024), (0.27, 0.014, 0.014)], segs=14, bulge=0.8)
    m2 = Matrix.Translation((-ax - 0.05, -0.01, 0.13)) @ Matrix.Rotation(math.radians(6), 4, "Y")
    um.matrix_world = m2
    join("LeftLowerArm", "Umbrella", "accent", [um])
    hk = tube("LeftLowerArm", "h", "black", [(-ax - 0.079, -0.01, 0.4), (-ax - 0.083, -0.01, 0.435), (-ax - 0.06, -0.01, 0.462), (-ax - 0.036, -0.01, 0.44)], 0.007)
    join("LeftLowerArm", "UmbrellaHandle", "black", [hk])
    # 기타 가방 (등에 비스듬히)
    body = raw(loft("UpperTorso", "g", "black", [(0.0, 0.075, 0.03), (0.07, 0.105, 0.034), (0.16, 0.085, 0.032), (0.22, 0.1, 0.032), (0.29, 0.07, 0.03), (0.33, 0.03, 0.024), (0.52, 0.026, 0.02), (0.56, 0.034, 0.02)], segs=20, power=2.6, bulge=0.5))
    body.matrix_world = Matrix.Translation((0.06, 0.158, 0.3)) @ Matrix.Rotation(math.radians(-14), 4, "Y")
    fuse("UpperTorso", "GuitarCase", "black", [body], voxel=0.0036, smooth=4, tris=1800)
    join("UpperTorso", "GuitarStrap", "bag2", [tube("UpperTorso", "s", "bag2", [(0.12, 0.115, 0.44), (0.13, -0.03, 0.4), (0.03, -0.112, 0.5), (-0.09, -0.108, 0.585), (-0.11, 0.0, 0.616), (-0.06, 0.11, 0.59)], 0.01)])
    # 옆구리에 낀 신문
    loft("LeftLowerArm", "Newspaper", "paper", [(0.4, 0.012, 0.07, -ax + 0.05, -0.02), (0.5, 0.012, 0.07, -ax + 0.05, -0.02)], segs=14, power=5, bulge=0.1)


def torso_at(z):
    for a, b in zip(TORSO, TORSO[1:]):
        if a[0] <= z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
    return TORSO[0][1], TORSO[0][2]


def build_outfits():
    """착장 확장: 겉옷·소매·바지 모양·모자·소품"""
    # 패딩 점퍼: 가로 누빔이 있는 도톰한 몸통 + 목까지 올라온 깃
    shell = raw(loft("UpperTorso", "p", "top", torso_rings(1.07), segs=28, power=2.7, bulge=0.3))
    pieces = [shell]
    for z in (0.425, 0.47, 0.515, 0.558):
        rx, ry = torso_at(z)
        pieces.append(raw(loft("UpperTorso", "r", "top", [(z - 0.016, rx * 1.075, ry * 1.075), (z, rx * 1.115, ry * 1.115), (z + 0.016, rx * 1.075, ry * 1.075)], segs=28, power=2.7, bulge=0.05)))
    pieces.append(raw(loft("UpperTorso", "c", "top", [(0.585, 0.088, 0.08), (0.618, 0.09, 0.082), (0.648, 0.08, 0.073)], segs=24, bulge=0.5)))
    fuse("UpperTorso", "Puffer", "top", pieces + shoulder_balls("top", 0.007), voxel=0.0032, smooth=5, tris=4800)
    tube("UpperTorso", "PufferZip", "metal", [(0, -0.123, 0.4), (0, -0.126, 0.5), (0, -0.112, 0.585), (0, -0.092, 0.63)], 0.0042)

    def puffer_arm(n, s):
        ax, sx = s * ARM_X, s * SHOULDER[0]
        up = [raw(capsule(f"{n}UpperArm", "u", "top", [(ELBOW_Z, R_EL + 0.005, ax), (0.52, 0.053, ax - s * 0.002), (SHOULDER[1], R_SH + 0.006, sx)]))]
        up += [raw(loft(f"{n}UpperArm", "r", "top", [(z - 0.014, 0.052, 0.052, ax - s * 0.002, 0), (z, 0.059, 0.059, ax - s * 0.002, 0), (z + 0.014, 0.052, 0.052, ax - s * 0.002, 0)], segs=16, bulge=0.05)) for z in (0.492, 0.528)]
        fuse(f"{n}UpperArm", "Puffer", "top", up, voxel=0.003, smooth=4, tris=1000)
        lo = [raw(capsule(f"{n}LowerArm", "l", "top", [(WRIST_Z, R_WR + 0.005, ax), (0.43, 0.049, ax), (ELBOW_Z, R_EL + 0.005, ax)], ball_bottom=False))]
        lo += [raw(loft(f"{n}LowerArm", "r", "top", [(z - 0.014, 0.049, 0.049, ax, 0), (z, 0.056, 0.056, ax, 0), (z + 0.014, 0.049, 0.049, ax, 0)], segs=16, bulge=0.05)) for z in (0.412, 0.448)]
        fuse(f"{n}LowerArm", "Puffer", "top", lo, voxel=0.003, smooth=4, tris=1000)
        # 걷어 올린 소매 끝 (팔꿈치 바로 아래 도톰한 단)
        loft(f"{n}LowerArm", "Roll", "top", [(0.446, R_EL + 0.006, R_EL + 0.006, ax, 0), (0.462, R_EL + 0.0075, R_EL + 0.0075, ax, 0), (0.478, R_EL + 0.006, R_EL + 0.006, ax, 0)], segs=16, bulge=0.3)
        x = s * LEG_X
        # 나팔바지 · 7부 바지 · 양말
        capsule(f"{n}LowerLeg", "Flare", "bottom", [(ANKLE_Z - 0.03, 0.08), (0.11, 0.066), (KNEE_Z, R_KNEE)], x=x, depth=1.04, ball_bottom=False)
        capsule(f"{n}LowerLeg", "Capri", "bottom", [(0.118, 0.064), (0.145, 0.063), (KNEE_Z, R_KNEE)], x=x, depth=1.04, ball_bottom=False)
        loft(f"{n}LowerLeg", "Sock", "white", [(ANKLE_Z - 0.006, 0.0575, 0.0595, x, 0), (0.1, 0.0565, 0.0585, x, 0), (0.122, 0.0575, 0.0595, x, 0)], segs=16, bulge=0.15)

    both(puffer_arm)

    # 카디건: 앞이 곧게 열린 니트 겉옷
    shell = raw(loft("UpperTorso", "c", "top", torso_rings(1.045), segs=28, power=2.7, bulge=0.3))
    cut = wedge([(-0.02, 0.36), (0.02, 0.36), (0.055, 0.64), (-0.055, 0.64)], -0.3, -0.03)
    fuse("UpperTorso", "Cardigan", "top", [shell] + shoulder_balls("top", 0.003), voxel=0.003, smooth=7, cutters=[cut], tris=4400)
    bpy.data.objects.remove(cut)
    # 셔츠 앞단 + 단추 (폴로·셔츠)
    rx, ry = torso_at(0.55)
    loft("UpperTorso", "Placket", "top2", [(0.5, 0.013, 0.006, 0, -ry - 0.001), (0.6, 0.013, 0.006, 0, -ry + 0.012)], segs=10, power=4, bulge=0.2)
    join("UpperTorso", "PlacketButtons", "white", [ball("UpperTorso", "b", "white", (0, -ry - 0.006 + (z - 0.52) * 0.14, z), (0.0065, 0.004, 0.0065), u=8, v=6) for z in (0.52, 0.548, 0.576)])
    # 멜빵
    sus = [tube("UpperTorso", "s", "accent", [(s * 0.07, -0.109, 0.4), (s * 0.078, -0.112, 0.5), (s * 0.086, -0.094, 0.585), (s * 0.088, 0.0, 0.612), (s * 0.07, 0.098, 0.58), (s * 0.03, 0.111, 0.48), (0, 0.11, 0.4)], 0.009) for s in (-1, 1)]
    join("UpperTorso", "Suspenders", "accent", sus)
    # 숄: 어깨를 덮는 천
    o = loft("UpperTorso", "Shawl", "accent", [(0.45, 0.25, 0.158), (0.5, 0.238, 0.15), (0.56, 0.19, 0.128), (0.6, 0.105, 0.09), (0.618, 0.07, 0.066)], segs=28, power=2.3, cap_bottom=False, bulge=0.2)
    sol = o.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.012
    sol.offset = -1
    # 짧은 치마
    o = loft("LowerTorso", "MiniSkirt", "bottom", [(0.25, 0.188, 0.148), (0.31, 0.17, 0.132), (0.38, 0.15, 0.11), (0.43, 0.144, 0.106)], segs=28, power=2.4, cap_bottom=False, bulge=0.1)
    sol = o.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.01
    sol.offset = -1

    # 헌팅캡(납작모자)
    top = raw(ball("Head", "t", "hat", (0, -0.03, 0.918), (0.188, 0.205, 0.058), rot=(9, 0, 0), u=24, v=12))
    brim = raw(ball("Head", "b", "hat", (0, -0.2, 0.884), (0.105, 0.06, 0.016), rot=(-6, 0, 0), u=16, v=8))
    fuse("Head", "FlatCap", "hat", [top, brim], voxel=0.0034, smooth=4, tris=2200)
    # 중절모
    crown = loft("Head", "c", "hat", [(0.872, 0.16, 0.15), (0.92, 0.152, 0.142), (0.962, 0.132, 0.12)], segs=28, power=2.1, bulge=0.25)
    brim = loft("Head", "b", "hat", [(0.862, 0.222, 0.208), (0.872, 0.228, 0.214), (0.882, 0.222, 0.208)], segs=32, bulge=0.2)
    join("Head", "Fedora", "hat", [crown, brim])
    loft("Head", "FedoraBand", "hat2", [(0.884, 0.1625, 0.1525), (0.908, 0.158, 0.148)], segs=28, power=2.1, bulge=0.05)
    # 머릿수건: 머리 위를 감싸고 뒤에서 묶음
    rings = [(z + 0.01 * (z - 0.82) / (HEAD_TOP - 0.82), rx * 1.085, ry * 1.085, 0, 0.012) for z, rx, ry in HEAD_RINGS if z >= 0.83]
    rings.insert(0, (0.815, rings[0][1] * 0.97, rings[0][2] * 0.97, 0, 0.012))
    cap = raw(loft("Head", "s", "accent", rings, segs=28, bulge=0.5))
    knot = raw(ball("Head", "k", "accent", (0, 0.175, 0.835), (0.035, 0.03, 0.03), u=12, v=8))
    tails = [raw(lock((0, 0.18, 0.835), (s * 0.04, 0.22, 0.8), (s * 0.06, 0.2, 0.74), 0.03, flat=0.5, n=6, segs=8)) for s in (-1, 1)]
    cutf = ball("Head", "cut", "none", (0, -0.2, 0.7), (0.2, 0.2, 0.168), u=24, v=16)
    PARTS[:] = [p for p in PARTS if p[0] is not cutf]
    fuse("Head", "Headscarf", "accent", [cap, knot] + tails, voxel=0.0034, smooth=4, cutters=[cutf], tris=2600)
    bpy.data.objects.remove(cutf)

    # 진주 목걸이
    pearls = []
    for i in range(16):
        a = 2 * math.pi * i / 16
        pearls.append(ball("UpperTorso", "p", "white", (0.09 * math.sin(a), -0.08 * math.cos(a), 0.606 - 0.03 * max(0, math.cos(a)) ** 2), (0.0085, 0.0085, 0.0085), u=8, v=6))
    join("UpperTorso", "Necklace", "white", pearls)
    # 허리 가방
    fuse("LowerTorso", "WaistBag", "bag", [raw(ball("LowerTorso", "b", "bag", (0.045, -0.118, 0.398), (0.056, 0.024, 0.03), u=16, v=10)), raw(ball("LowerTorso", "p", "bag", (0.045, -0.136, 0.392), (0.036, 0.012, 0.018), u=12, v=8))], voxel=0.003, smooth=3, tris=900)
    loft("LowerTorso", "WaistBagStrap", "bag2", [(0.392, 0.1455, 0.1075), (0.408, 0.1455, 0.1075)], segs=28, power=2.7, bulge=0.1)
    ax = ARM_X
    # 서류 가방 (왼손)
    loft("LeftHand", "Briefcase", "bag", [(0.19, 0.024, 0.09, -ax - 0.004, -0.004), (0.25, 0.026, 0.094, -ax - 0.004, -0.004), (0.3, 0.024, 0.09, -ax - 0.004, -0.004)], segs=20, power=6, bulge=0.15)
    join("LeftHand", "BriefcaseHandle", "bag2", [tube("LeftHand", "h", "bag2", [(-ax - 0.004, -0.03, 0.3), (-ax - 0.004, -0.02, 0.33), (-ax - 0.004, 0.02, 0.33), (-ax - 0.004, 0.03, 0.3)], 0.006)])
    # 풍선 (오른손)
    join("RightHand", "BalloonString", "black", [tube("RightHand", "s", "black", [(ax, -0.03, 0.35), (ax + 0.02, -0.03, 0.6), (ax + 0.06, -0.02, 0.85), (ax + 0.075, -0.02, 1.02)], 0.0028)])
    bl = [raw(ball("RightHand", "b", "accent", (ax + 0.08, -0.02, 1.12), (0.085, 0.085, 0.1), u=20, v=14)), raw(ball("RightHand", "k", "accent", (ax + 0.076, -0.02, 1.02), (0.014, 0.014, 0.012), u=8, v=6))]
    fuse("RightHand", "Balloon", "accent", bl, voxel=0.0036, smooth=3, tris=1400)
    # 아이스크림 (오른손)
    cone = loft("RightHand", "c", "bread", [(0.0, 0.005, 0.005), (0.075, 0.024, 0.024)], segs=14, bulge=0.15)
    cone.matrix_world = Matrix.Translation((ax, -0.062, 0.325))
    join("RightHand", "IceCone", "bread", [cone])
    ball("RightHand", "IceScoop", "accent", (ax, -0.062, 0.418), (0.03, 0.03, 0.028), u=14, v=10)
    ball("RightHand", "IceScoop2", "white", (ax, -0.062, 0.452), (0.025, 0.025, 0.024), u=14, v=10)
    # 지도 · 휴대전화 (왼손), 스케치북 (왼팔)
    mp = loft("LeftHand", "m", "paper", [(0.0, 0.055, 0.004), (0.13, 0.055, 0.004)], segs=12, power=6, bulge=0.05)
    mp.matrix_world = Matrix.Translation((-ax + 0.01, -0.075, 0.33)) @ Matrix.Rotation(math.radians(-22), 4, "X")
    join("LeftHand", "Map", "paper", [mp])
    ph = loft("LeftHand", "p", "black", [(0.0, 0.02, 0.005), (0.075, 0.02, 0.005)], segs=12, power=6, bulge=0.15)
    ph.matrix_world = Matrix.Translation((-ax, -0.06, 0.335)) @ Matrix.Rotation(math.radians(-18), 4, "X")
    join("LeftHand", "Phone", "black", [ph])
    loft("LeftLowerArm", "Sketchbook", "accent", [(0.39, 0.014, 0.075, -ax + 0.052, -0.02), (0.51, 0.014, 0.075, -ax + 0.052, -0.02)], segs=14, power=6, bulge=0.1)


LOD_RATIO = 0.55  # 면 수 절약: 덩어리마다 남길 면 비율 (매끈한 덩어리라 모양 차이는 거의 없음)
LOD_MIN_TRIS = 300  # 이보다 작은 부품은 그대로


def slim_down():
    """군중으로 쓸 수 있게 면 수를 줄임. 미리보기와 내보내기가 같은 결과를 씀"""
    dg = bpy.context.evaluated_depsgraph_get()
    for o, seg, name, slot in PARTS:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        tris = sum(len(pl.vertices) - 2 for pl in me.polygons)
        bpy.data.meshes.remove(me)
        if tris > LOD_MIN_TRIS:
            d = o.modifiers.new("lod", "DECIMATE")
            d.ratio = max(LOD_RATIO, LOD_MIN_TRIS / tris)


def build_all():
    build_head()
    build_torso()
    build_arms()
    build_legs()
    build_tops()
    build_hair()
    build_hats()
    build_accessories()
    build_variety()
    build_outfits()
    slim_down()


# ---------------------------------------------------------------- 차림 (미리보기용. 게임에서는 PedLooks 가 같은 규칙으로 고름)
def rgb(r, g, b):
    return (r / 255, g / 255, b / 255)


C = dict(
    navy=rgb(32, 44, 84), black=rgb(34, 34, 40), charcoal=rgb(70, 72, 82), grey=rgb(150, 156, 166), white=rgb(246, 244, 238),
    cream=rgb(238, 228, 206), beige=rgb(212, 188, 148), camel=rgb(190, 148, 100), brown=rgb(110, 76, 52), denim=rgb(70, 104, 152),
    lightDenim=rgb(132, 166, 204), olive=rgb(100, 112, 72), burgundy=rgb(126, 38, 56), red=rgb(216, 54, 62), mustard=rgb(228, 176, 52),
    yellow=rgb(255, 210, 63), teal=rgb(44, 150, 150), sky=rgb(120, 190, 232), pink=rgb(255, 120, 164), green=rgb(88, 170, 96),
    violet=rgb(150, 110, 220), tangerine=rgb(255, 138, 61), khaki=rgb(176, 160, 116), paper=rgb(232, 214, 176), bread=rgb(214, 160, 88),
)
SKIN = [rgb(255, 224, 196), rgb(244, 204, 170), rgb(226, 178, 138), rgb(198, 144, 104), rgb(150, 102, 72), rgb(104, 70, 50)]
HAIR = [rgb(28, 24, 24), rgb(58, 40, 30), rgb(92, 62, 40), rgb(134, 88, 52), rgb(206, 170, 104), rgb(176, 84, 44), rgb(168, 168, 172)]

BASE = ["Head__Skin", "Head__Eyes", "Head__EyeShine", "Head__Brows", "Head__Blush", "Head__Mouth", "UpperTorso__Neck", "LowerTorso__Hips", "LeftHand__Mitten", "RightHand__Mitten"]
LONG_SLEEVE = ["LeftUpperArm__Sleeve", "RightUpperArm__Sleeve", "LeftLowerArm__Sleeve", "RightLowerArm__Sleeve"]
SHORT_SLEEVE = ["LeftUpperArm__ShortSleeve", "RightUpperArm__ShortSleeve", "LeftUpperArm__Skin", "RightUpperArm__Skin", "LeftLowerArm__Skin", "RightLowerArm__Skin"]
LONG_LEGS = ["LeftUpperLeg__Leg", "RightUpperLeg__Leg", "LeftLowerLeg__Leg", "RightLowerLeg__Leg"]
SHORTS = ["LeftUpperLeg__Shorts", "RightUpperLeg__Shorts", "LeftUpperLeg__Skin", "RightUpperLeg__Skin", "LeftLowerLeg__Skin", "RightLowerLeg__Skin"]
BARE_LEGS = ["LeftUpperLeg__Skin", "RightUpperLeg__Skin", "LeftLowerLeg__Skin", "RightLowerLeg__Skin"]
STRIPES = ["UpperTorso__Stripes", "LeftUpperArm__Stripes", "RightUpperArm__Stripes", "LeftLowerArm__Stripes", "RightLowerArm__Stripes"]
PLAIN = ["UpperTorso__Body"]
JACKET = ["UpperTorso__Jacket", "UpperTorso__Inner"]
HOODIE = ["UpperTorso__Hoodie", "UpperTorso__HoodStrings"]
BACKPACK = ["UpperTorso__Backpack", "UpperTorso__BackpackStraps"]
SHOES = {
    "sneaker": ["LeftFoot__Sneaker", "RightFoot__Sneaker", "LeftFoot__SneakerSole", "RightFoot__SneakerSole"],
    "boot": ["LeftFoot__Boot", "RightFoot__Boot", "LeftFoot__BootSole", "RightFoot__BootSole"],
    "flat": ["LeftFoot__Flat", "RightFoot__Flat"],
}
# 머리 모양: (모자 없을 때, 모자 밑)
HAIRS = {
    "short": ("Head__HairShort", "Head__HairUnderShort"),
    "bangs": ("Head__HairBangs", "Head__HairUnderShort"),
    "bob": ("Head__HairBob", "Head__HairUnderBob"),
    "long": ("Head__HairLong", "Head__HairUnderLong"),
    "longBangs": ("Head__HairLongBangs", "Head__HairUnderLong"),
    "bun": ("Head__HairBun", "Head__HairUnderShort"),
    "pony": ("Head__HairPony", "Head__HairUnderPony"),
    "curly": ("Head__HairCurly", "Head__HairUnderShort"),
}
HATS = {
    "beret": ["Head__Beret"],
    "cap": ["Head__Cap"],
    "bucket": ["Head__Bucket", "Head__BucketBand"],
    "beanie": ["Head__Beanie", "Head__BeanieFold", "Head__BeaniePom"],
}

HAIRS.update({
    "buzz": ("Head__HairBuzz", "Head__HairUnderShort"),
    "slick": ("Head__HairSlick", "Head__HairUnderShort"),
    "pigtails": ("Head__HairPigtails", "Head__HairUnderShort"),
    "twinBuns": ("Head__HairTwinBuns", "Head__HairUnderShort"),
    "wavy": ("Head__HairWavy", "Head__HairUnderLong"),
})
HATS["boater"] = ["Head__Boater", "Head__BoaterBand"]
HATS["flatcap"] = ["Head__FlatCap"]
HATS["fedora"] = ["Head__Fedora", "Head__FedoraBand"]
HATS["headscarf"] = ["Head__Headscarf"]
PUFFER = ["UpperTorso__Puffer", "UpperTorso__PufferZip", "LeftUpperArm__Puffer", "RightUpperArm__Puffer", "LeftLowerArm__Puffer", "RightLowerArm__Puffer"]
CARDIGAN = ["UpperTorso__Cardigan", "UpperTorso__Inner"]
ROLLED = ["LeftUpperArm__Sleeve", "RightUpperArm__Sleeve", "LeftLowerArm__Skin", "RightLowerArm__Skin", "LeftLowerArm__Roll", "RightLowerArm__Roll"]
SLEEVELESS = ["LeftUpperArm__Skin", "RightUpperArm__Skin", "LeftLowerArm__Skin", "RightLowerArm__Skin"]
FLARE = ["LeftUpperLeg__Leg", "RightUpperLeg__Leg", "LeftLowerLeg__Flare", "RightLowerLeg__Flare"]
CAPRI = ["LeftUpperLeg__Leg", "RightUpperLeg__Leg", "LeftLowerLeg__Capri", "RightLowerLeg__Capri", "LeftLowerLeg__Skin", "RightLowerLeg__Skin"]
SOCKS = ["LeftLowerLeg__Sock", "RightLowerLeg__Sock"]
PLACKET = ["UpperTorso__Placket", "UpperTorso__PlacketButtons", "UpperTorso__Collar"]
WAISTBAG = ["LowerTorso__WaistBag", "LowerTorso__WaistBagStrap"]
BRIEFCASE = ["LeftHand__Briefcase", "LeftHand__BriefcaseHandle"]
BALLOON = ["RightHand__Balloon", "RightHand__BalloonString"]
ICECREAM = ["RightHand__IceCone", "RightHand__IceScoop", "RightHand__IceScoop2"]
SHOES["hightop"] = ["LeftFoot__HighTop", "RightFoot__HighTop", "LeftFoot__HighTopSole", "RightFoot__HighTopSole", "LeftFoot__HighTopToe", "RightFoot__HighTopToe"]
TOTE = ["UpperTorso__Tote", "UpperTorso__ToteHem", "UpperTorso__ToteHandles"]
CAMERA = ["UpperTorso__Camera", "UpperTorso__CameraLens", "UpperTorso__CameraStrap"]
CROSS = ["UpperTorso__CrossStrap", "LowerTorso__CrossBag"]
BELT = ["LowerTorso__Belt", "LowerTorso__Buckle"]
BOUQUET = ["RightHand__BouquetWrap", "RightHand__BouquetFlowers", "RightHand__BouquetLeaves"]
COFFEE = ["RightHand__CoffeeCup", "RightHand__CoffeeSleeve", "RightHand__CoffeeLid"]
SHOPPING = ["LeftHand__ShoppingBag", "LeftHand__ShoppingBagHandles"]
UMBRELLA = ["LeftLowerArm__Umbrella", "LeftLowerArm__UmbrellaHandle"]
BAGUETTE = ["RightLowerArm__Baguette", "RightLowerArm__BaguetteBag"]
HEADPHONES = ["UpperTorso__Headphones", "UpperTorso__HeadphoneCups"]
CUFFS = ["LeftLowerLeg__Cuff", "RightLowerLeg__Cuff"]

FEM_HAIR = ["bob", "long", "longBangs", "bun", "pony", "pigtails", "twinBuns", "wavy", "bangs", "curly"]
MASC_HAIR = ["short", "bangs", "buzz", "slick", "curly", "short"]
NEUTRAL_DARK = ["navy", "black", "charcoal", "brown"]
ACCENT = ["red", "mustard", "teal", "sky", "pink", "green", "violet", "tangerine", "burgundy"]
BRIGHT = ["red", "yellow", "teal", "sky", "pink", "green", "violet", "tangerine", "white"]
JEANS = ["denim", "lightDenim", "navy", "black"]
SLACKS = ["navy", "black", "charcoal", "brown", "khaki", "beige"]


# 체형: 키(h)·몸 너비(w)·머리 크기(head, 목을 중심으로 키움). 아이는 작고 머리가 상대적으로 큼
BODIES = {
    "man": dict(h=1.0, w=1.05, head=1.0),
    "woman": dict(h=0.94, w=0.93, head=1.0),
    "bigMan": dict(h=1.03, w=1.17, head=0.98),
    "tallSlim": dict(h=1.06, w=0.92, head=0.96),
    "teenBoy": dict(h=0.87, w=0.92, head=1.04),
    "teenGirl": dict(h=0.84, w=0.88, head=1.05),
    "boy": dict(h=0.7, w=0.9, head=1.14),
    "girl": dict(h=0.68, w=0.87, head=1.15),
    "elderMan": dict(h=0.95, w=1.04, head=1.0),
    "elderWoman": dict(h=0.9, w=0.98, head=1.0),
}
BODY_WEIGHTS = dict(man=24, woman=26, bigMan=7, tallSlim=7, teenBoy=7, teenGirl=7, boy=6, girl=6, elderMan=5, elderWoman=5)
FEM_BODIES = ("woman", "teenGirl", "girl", "elderWoman")
# 체형별로 나올 수 있는 차림
KINDS_ADULT = ["mariniere", "trench", "tourist", "student", "artist", "blazer", "knit", "waiter", "overalls", "flower", "business", "musician", "raincoat", "dress",
               "puffer", "cardigan", "oldParis", "sporty", "boho", "fashion", "polo", "painter"]
KINDS_TEEN = ["student", "student", "tourist", "artist", "mariniere", "raincoat", "overalls", "dress", "knit", "puffer", "sporty", "school", "school"]
KINDS_CHILD = ["kid", "kid", "raincoat", "overalls", "mariniere", "dress", "school", "school", "puffer"]
KINDS_ELDER = ["trench", "knit", "blazer", "mariniere", "flower", "business", "tourist", "cardigan", "cardigan", "oldParis", "puffer", "boho", "polo"]
FEM_ONLY = ("flower", "dress", "boho")
MASC_ONLY = ("oldParis",)
# 베레모 밑에서 위로 솟는 머리는 납작한 머리로 바꿈 (대머리처럼 보이지 않게 머리 전체를 씀)
BERET_HAIR = {"bun": "bangs", "twinBuns": "bangs", "curly": "short"}


def random_look(rnd):
    """어울리는 색 묶음 안에서 고르는 차림 (게임의 PedLooks 와 같은 생각)"""
    def pick(names):
        return C[rnd.choice(names)]

    def chance(p):
        return rnd.random() < p

    body = rnd.choices(list(BODY_WEIGHTS), weights=list(BODY_WEIGHTS.values()))[0]
    fem = body in FEM_BODIES or (body == "tallSlim" and chance(0.5))
    look = dict(skin=rnd.randrange(len(SKIN)), parts=[], colors={}, hat=None, body=body, scale=rnd.uniform(0.97, 1.03))
    elder = body.startswith("elder")
    hair_color = 6 if elder and chance(0.85) else rnd.choices(range(len(HAIR)), weights=[22, 22, 18, 12, 12, 6, 2])[0]
    look["hair"] = (rnd.choice(FEM_HAIR if fem else MASC_HAIR), hair_color)
    if elder:
        look["hair"] = (rnd.choice(["bun", "bob", "wavy", "bangs"] if fem else ["short", "slick", "buzz"]), hair_color)
    P, K = look["parts"], look["colors"]
    K["sole"] = C["white"]
    pool = KINDS_CHILD if body in ("boy", "girl") else KINDS_TEEN if body.startswith("teen") else KINDS_ELDER if elder else KINDS_ADULT
    pool = [k for k in pool if (fem or k not in FEM_ONLY) and (not fem or k not in MASC_ONLY)]
    kind = rnd.choice(pool)
    look["kind"] = kind
    shoes = "sneaker"
    if kind == "mariniere":
        P += PLAIN + LONG_SLEEVE + STRIPES + LONG_LEGS
        dark = chance(0.3)
        K.update(top=C["navy"] if dark else C["cream"], top2=C["cream"] if dark else pick(["navy", "navy", "red", "black"]), bottom=pick(["black", "navy", "denim", "charcoal"]), shoes=pick(["black", "white", "red"]))
        shoes = rnd.choice(["flat", "sneaker"])
        if chance(0.6):
            look["hat"] = "beret"; K["hat"] = pick(["black", "red", "navy", "burgundy"])
        if chance(0.5):
            P += ["UpperTorso__Scarf"]; K["accent"] = C["red"]
        if chance(0.45):
            P += BAGUETTE
    elif kind == "trench":
        P += JACKET + LONG_SLEEVE + LONG_LEGS + ["LowerTorso__CoatSkirt", "LowerTorso__CoatBelt", "UpperTorso__Buttons"]
        coat = rnd.choice(["beige", "camel", "navy", "black", "charcoal", "olive", "burgundy"])
        K.update(top=C[coat], top2=pick(["white", "cream", "sky"]), bottom=pick(SLACKS), shoes=pick(["black", "brown"]), sole=C["black"])
        shoes = "boot"
        if chance(0.6):
            P += ["UpperTorso__Scarf"]; K["accent"] = pick(ACCENT)
        if chance(0.35):
            P += UMBRELLA; K.setdefault("accent", pick(ACCENT))
        if chance(0.3):
            P += TOTE; K.update(bag=pick(["cream", "brown", "black"]), bag2=C["brown"])
    elif kind == "tourist":
        P += PLAIN + SHORT_SLEEVE
        if chance(0.55):
            P += SHORTS; K["bottom"] = pick(["khaki", "navy", "denim", "beige"])
        else:
            P += LONG_LEGS; K["bottom"] = pick(JEANS)
        K.update(top=pick(BRIGHT), shoes=pick(["white", "red", "yellow", "teal"]))
        if chance(0.7):
            look["hat"] = rnd.choice(["cap", "bucket", "boater"]); K.update(hat=pick(["cream", "sky", "red", "white", "khaki"]), hat2=pick(["brown", "navy", "red"]))
        if chance(0.6):
            P += CAMERA
        if chance(0.5):
            P += BACKPACK; K.update(bag=pick(["teal", "red", "navy", "tangerine", "olive"]), bag2=C["charcoal"])
        if chance(0.3):
            P += ["Head__Sunglasses"]
        if chance(0.3):
            P += ["LeftHand__Map"]
        if chance(0.3) and "LeftUpperLeg__Shorts" in P:
            P += SOCKS
        if chance(0.25):
            P += WAISTBAG; K.setdefault("bag", pick(["black", "teal", "red"])); K.setdefault("bag2", C["black"])
    elif kind == "student":
        P += HOODIE + LONG_SLEEVE + LONG_LEGS + CUFFS
        K.update(top=pick(["grey", "navy", "burgundy", "olive", "mustard", "sky", "cream", "pink"]), top2=C["lightDenim"], bottom=pick(JEANS), shoes=pick(["white", "red", "black", "yellow"]))
        shoes = rnd.choice(["sneaker", "hightop"])
        if chance(0.75):
            P += BACKPACK; K.update(bag=pick(["navy", "black", "red", "teal", "mustard"]), bag2=C["charcoal"])
        if chance(0.3):
            P += HEADPHONES; K["accent"] = pick(ACCENT)
        if chance(0.3):
            P += ["Head__Glasses"]
        if chance(0.25):
            look["hat"] = "beanie"; K.update(hat=pick(ACCENT), hat2=C["cream"])
    elif kind == "artist":
        P += JACKET + LONG_SLEEVE + LONG_LEGS + BELT
        K.update(top=pick(["denim", "lightDenim", "black"]), top2=pick(BRIGHT), bottom=pick(["olive", "black", "khaki", "charcoal"]), shoes=pick(["white", "red", "black"]))
        shoes = "hightop"
        if chance(0.6):
            P += HEADPHONES; K["accent"] = pick(ACCENT)
        if chance(0.5):
            look["hat"] = rnd.choice(["beanie", "beret"]); K.update(hat=pick(ACCENT), hat2=C["cream"])
        if chance(0.4):
            P += TOTE; K.update(bag=pick(["cream", "pink", "yellow"]), bag2=C["black"])
    elif kind == "blazer":
        P += JACKET + LONG_SLEEVE + ["UpperTorso__Buttons"]
        K.update(top=pick(["navy", "black", "charcoal", "camel", "burgundy", "olive"]), top2=pick(["white", "cream", "sky"]), shoes=pick(["black", "brown", "camel"]))
        shoes = "flat"
        if fem and chance(0.5):
            P += BARE_LEGS + ["LowerTorso__Skirt"]; K.update(bottom=pick(SLACKS), legs=C["black"] if chance(0.6) else None)
        else:
            P += LONG_LEGS + BELT; K["bottom"] = pick(SLACKS)
        if chance(0.35):
            P += CROSS; K.update(bag=pick(["brown", "black"]), bag2=C["brown"])
        if chance(0.3):
            P += ["Head__Sunglasses" if chance(0.5) else "Head__Glasses"]
    elif kind == "knit":
        P += PLAIN + LONG_SLEEVE + ["UpperTorso__Turtle" if chance(0.5) else "UpperTorso__Collar"]
        K.update(top=pick(["cream", "mustard", "burgundy", "olive", "navy", "grey", "teal", "camel"]), top2=C["white"], shoes=pick(["black", "brown", "white"]), sole=C["black"])
        shoes = rnd.choice(["boot", "flat"])
        if fem and chance(0.6):
            P += BARE_LEGS + [rnd.choice(["LowerTorso__Skirt", "LowerTorso__LongSkirt"])]; K.update(bottom=pick(["camel", "black", "denim", "burgundy", "khaki"]), legs=pick(["black", "charcoal"]) if chance(0.6) else None)
        else:
            P += LONG_LEGS; K["bottom"] = pick(JEANS)
        if chance(0.4):
            P += TOTE; K.update(bag=pick(["cream", "brown", "black"]), bag2=C["brown"])
        if chance(0.3):
            P += ["UpperTorso__Scarf"]; K["accent"] = pick(ACCENT)
        if chance(0.3):
            P += COFFEE
    elif kind == "waiter":
        P += PLAIN + LONG_SLEEVE + ["UpperTorso__Vest", "UpperTorso__BowTie", "UpperTorso__Collar", "LowerTorso__Apron"] + LONG_LEGS
        K.update(top=C["white"], top2=C["white"], vest=C["black"], accent=pick(["black", "burgundy"]), bottom=C["black"], shoes=C["black"])
        shoes = "flat"
        if not fem:
            look["hair"] = (rnd.choice(["slick", "short"]), look["hair"][1])
            if chance(0.6):
                P += ["Head__Moustache"]
    elif kind == "overalls":
        P += PLAIN + (SHORT_SLEEVE if chance(0.5) else LONG_SLEEVE) + ["UpperTorso__Bib", "UpperTorso__BibButtons"] + LONG_LEGS + CUFFS
        if chance(0.5):
            P += ["UpperTorso__Stripes"]
        K.update(top=pick(["white", "cream", "mustard", "red", "sky"]), top2=pick(["navy", "red", "lightDenim"]), bottom=pick(["denim", "lightDenim", "olive", "khaki"]), shoes=pick(["brown", "white", "red"]), sole=C["black"])
        shoes = rnd.choice(["boot", "hightop"])
        if chance(0.5):
            look["hat"] = rnd.choice(["beret", "cap", "boater"]); K.update(hat=pick(ACCENT + ["cream"]), hat2=C["navy"])
    elif kind == "flower":
        P += PLAIN + SHORT_SLEEVE + BARE_LEGS + ["LowerTorso__DressSkirt", "UpperTorso__Collar"] + BOUQUET
        K.update(top=pick(["burgundy", "navy", "mustard", "teal", "olive", "pink", "sky"]), top2=C["cream"], shoes=pick(["black", "red", "brown"]), accent=pick(["pink", "red", "yellow", "violet", "tangerine"]), legs=None)
        K["bottom"] = K["top"]
        shoes = "flat"
        if chance(0.5):
            look["hat"] = "boater"; K.update(hat=C["cream"], hat2=pick(["red", "navy", "pink"]))
    elif kind == "business":
        P += JACKET + LONG_SLEEVE + LONG_LEGS + ["UpperTorso__Tie", "UpperTorso__Buttons"] + BELT
        suit = rnd.choice(["navy", "charcoal", "black", "brown"])
        K.update(top=C[suit], bottom=C[suit], top2=pick(["white", "sky", "cream"]), accent=pick(["red", "burgundy", "mustard", "teal", "navy"]), shoes=pick(["black", "brown"]))
        shoes = "flat"
        if chance(0.5):
            P += ["LeftLowerArm__Newspaper"]
        if chance(0.5):
            P += COFFEE
        if chance(0.45) and "LeftLowerArm__Newspaper" not in P:
            P += BRIEFCASE; K.update(bag=pick(["brown", "black", "camel"]), bag2=C["black"])
        if chance(0.3):
            P += ["Head__Glasses"]
        if not fem and chance(0.25):
            P += ["Head__Beard" if chance(0.5) else "Head__Moustache"]
    elif kind == "musician":
        P += JACKET + LONG_SLEEVE + LONG_LEGS + ["UpperTorso__GuitarCase", "UpperTorso__GuitarStrap"]
        K.update(top=pick(["black", "olive", "burgundy", "denim"]), top2=pick(["white", "mustard", "red", "cream"]), bottom=pick(["black", "charcoal", "denim"]), shoes=pick(["black", "brown", "red"]), sole=C["black"], bag2=C["brown"])
        shoes = rnd.choice(["boot", "hightop"])
        if chance(0.5):
            look["hat"] = rnd.choice(["beanie", "boater", "beret"]); K.update(hat=pick(["black", "burgundy", "mustard", "cream"]), hat2=C["black"])
        if not fem and chance(0.4):
            P += ["Head__Beard"]
    elif kind == "raincoat":
        P += HOODIE + LONG_SLEEVE + LONG_LEGS + ["LowerTorso__CoatSkirt"]
        K.update(top=pick(["yellow", "yellow", "red", "sky", "teal"]), bottom=pick(["black", "navy", "charcoal"]), shoes=pick(["olive", "brown", "black", "red"]), sole=C["black"])
        shoes = "boot"
        if chance(0.5):
            P += BACKPACK; K.update(bag=pick(["teal", "navy", "tangerine"]), bag2=C["charcoal"])
        if chance(0.4):
            P += UMBRELLA; K["accent"] = pick(ACCENT)
    elif kind == "dress":
        P += PLAIN + (SHORT_SLEEVE if chance(0.5) else LONG_SLEEVE) + BARE_LEGS + ["LowerTorso__DressSkirt"]
        K.update(top=pick(["black", "navy", "burgundy", "red", "olive", "mustard", "teal"]), shoes=pick(["black", "red", "brown", "white"]), legs=C["black"] if chance(0.5) else None)
        K["bottom"] = K["top"]
        shoes = "flat"
        if chance(0.5):
            P += CROSS; K.update(bag=pick(["black", "brown", "red"]), bag2=C["brown"])
        if chance(0.35):
            look["hat"] = "beret"; K["hat"] = pick(["black", "red", "cream"])
        if chance(0.3):
            P += ["Head__Bow" if chance(0.5) else "Head__Headband"]; K["accent"] = pick(ACCENT)
        if chance(0.3):
            P += SHOPPING; K.update(bag=pick(["cream", "pink", "sky"]), bag2=C["charcoal"])
    elif kind == "puffer":
        P += PUFFER + (FLARE if fem and chance(0.3) else LONG_LEGS)
        K.update(top=pick(["olive", "navy", "black", "burgundy", "mustard", "teal", "red", "cream", "sky", "pink"]), bottom=pick(JEANS + ["charcoal", "khaki"]), shoes=pick(["brown", "black", "white", "olive"]), sole=C["black"])
        shoes = rnd.choice(["boot", "hightop"])
        if chance(0.55):
            look["hat"] = "beanie"; K.update(hat=pick(ACCENT + ["cream"]), hat2=pick(["cream", "navy", "charcoal"]))
        if chance(0.5):
            P += ["UpperTorso__Scarf"]; K["accent"] = pick(ACCENT)
        if chance(0.35):
            P += COFFEE
        if chance(0.3):
            P += BACKPACK; K.update(bag=pick(["navy", "black", "teal", "red"]), bag2=C["charcoal"])
    elif kind == "cardigan":
        P += CARDIGAN + LONG_SLEEVE + ["UpperTorso__Buttons"]
        K.update(top=pick(["cream", "mustard", "burgundy", "olive", "navy", "grey", "camel", "pink", "teal"]), top2=pick(["white", "cream", "sky", "black"]), shoes=pick(["brown", "black", "camel"]))
        shoes = "flat"
        if fem and chance(0.55):
            P += BARE_LEGS + [rnd.choice(["LowerTorso__Skirt", "LowerTorso__LongSkirt", "LowerTorso__MiniSkirt"])]; K.update(bottom=pick(["camel", "black", "navy", "burgundy", "khaki", "denim"]), legs=pick(["black", "charcoal"]) if chance(0.5) else None)
        else:
            P += LONG_LEGS; K["bottom"] = pick(SLACKS + JEANS)
        if fem and chance(0.4):
            P += ["UpperTorso__Necklace"]
        if chance(0.35):
            P += ["Head__Glasses"]
        if chance(0.35):
            P += TOTE; K.update(bag=pick(["cream", "brown", "black"]), bag2=C["brown"])
        if chance(0.3):
            P += ["LeftLowerArm__Newspaper"]
    elif kind == "oldParis":
        # 걷어 올린 셔츠 + 멜빵 + 헌팅캡 + 콧수염
        P += PLAIN + ROLLED + PLACKET + ["UpperTorso__Suspenders"] + LONG_LEGS
        K.update(top=pick(["white", "cream", "sky"]), top2=pick(["white", "cream"]), accent=pick(["burgundy", "navy", "black", "red", "brown"]), bottom=pick(["charcoal", "brown", "navy", "khaki"]), shoes=pick(["brown", "black"]), sole=C["black"])
        shoes = rnd.choice(["boot", "flat"])
        if chance(0.7):
            look["hat"] = "flatcap"; K["hat"] = pick(["charcoal", "brown", "navy", "olive", "khaki"])
        if chance(0.6):
            P += [rnd.choice(["Head__Moustache", "Head__Moustache", "Head__Goatee", "Head__Beard"])]
        if chance(0.4):
            P += BAGUETTE
        elif chance(0.4):
            P += ["LeftLowerArm__Newspaper"]
    elif kind == "sporty":
        P += PLAIN + (SLEEVELESS if chance(0.5) else SHORT_SLEEVE) + (SHORTS if chance(0.6) else CAPRI) + SOCKS
        K.update(top=pick(BRIGHT), bottom=pick(["black", "navy", "charcoal", "teal", "violet"]), shoes=pick(["white", "red", "yellow", "teal", "pink"]), legs=None)
        if chance(0.5):
            P += ["Head__Headband"]; K["accent"] = pick(BRIGHT)
        elif chance(0.5):
            look["hat"] = "cap"; K["hat"] = pick(BRIGHT)
        if chance(0.5):
            P += WAISTBAG; K.update(bag=pick(["black", "pink", "yellow", "teal"]), bag2=C["black"])
        if chance(0.4):
            P += HEADPHONES; K.setdefault("accent", pick(ACCENT))
        if fem:
            look["hair"] = (rnd.choice(["pony", "bun", "twinBuns", "bob"]), look["hair"][1])
    elif kind == "boho":
        P += PLAIN + LONG_SLEEVE + BARE_LEGS + ["LowerTorso__LongSkirt", "UpperTorso__Shawl"]
        K.update(top=pick(["cream", "white", "mustard", "olive"]), bottom=pick(["burgundy", "teal", "mustard", "navy", "olive", "tangerine"]), accent=pick(["red", "mustard", "teal", "violet", "tangerine", "cream"]), shoes=pick(["brown", "camel", "black"]), sole=C["black"], legs=None)
        shoes = rnd.choice(["boot", "flat"])
        look["hair"] = (rnd.choice(["wavy", "long", "longBangs", "bun"]), look["hair"][1])
        if chance(0.4):
            look["hat"] = rnd.choice(["headscarf", "boater", "fedora"]); K.update(hat=pick(["cream", "camel", "brown"]), hat2=pick(["burgundy", "navy", "brown"]))
        if chance(0.4):
            P += ["UpperTorso__Necklace"]
        if chance(0.35):
            P += BOUQUET
    elif kind == "fashion":
        P += JACKET + LONG_SLEEVE + ["LowerTorso__CoatSkirt", "LowerTorso__CoatBelt", "Head__Sunglasses"]
        K.update(top=pick(["black", "camel", "cream", "burgundy", "navy", "pink"]), top2=pick(["black", "white", "cream"]), shoes=pick(["black", "red", "camel"]), sole=C["black"])
        shoes = rnd.choice(["boot", "flat"])
        if fem:
            P += BARE_LEGS; K.update(bottom=C["black"], legs=C["black"] if chance(0.7) else None)
            P += ["UpperTorso__Necklace"] if chance(0.5) else []
        else:
            P += (FLARE if chance(0.3) else LONG_LEGS); K["bottom"] = pick(["black", "charcoal", "cream"])
        look["hat"] = rnd.choice(["fedora", "beret", None, "fedora"])
        K.update(hat=pick(["black", "camel", "burgundy", "cream"]), hat2=pick(["black", "burgundy", "cream"]))
        P += SHOPPING; K.update(bag=pick(["cream", "pink", "sky", "black", "mustard"]), bag2=C["charcoal"])
        if chance(0.4):
            P += COFFEE
    elif kind == "polo":
        P += PLAIN + SHORT_SLEEVE + PLACKET + (LONG_LEGS if chance(0.6) else SHORTS + SOCKS) + BELT
        K.update(top=pick(["white", "sky", "pink", "green", "navy", "red", "mustard"]), top2=pick(["white", "cream"]), bottom=pick(["khaki", "beige", "navy", "charcoal"]), shoes=pick(["white", "brown", "camel"]), legs=None)
        shoes = rnd.choice(["flat", "sneaker"])
        if chance(0.45):
            look["hat"] = rnd.choice(["cap", "boater", "flatcap", "fedora"]); K.update(hat=pick(["white", "cream", "navy", "khaki"]), hat2=pick(["navy", "red", "brown"]))
        if chance(0.4):
            P += ["Head__Sunglasses"]
        if chance(0.4):
            P += ["LeftHand__Map"]
        if chance(0.35):
            P += ICECREAM; K["accent"] = pick(["pink", "mustard", "brown", "green"])
        elif chance(0.4):
            P += CAMERA
    elif kind == "painter":
        P += PLAIN + ROLLED + ["UpperTorso__Bib", "UpperTorso__BibButtons", "LeftLowerArm__Sketchbook"] + LONG_LEGS + CUFFS
        K.update(top=pick(["white", "cream", "mustard", "sky", "red"]), top2=pick(["lightDenim", "cream"]), bottom=pick(["denim", "olive", "khaki", "charcoal"]), accent=pick(ACCENT), shoes=pick(["brown", "white", "red"]), sole=C["black"])
        shoes = rnd.choice(["boot", "hightop"])
        look["hat"] = rnd.choice(["beret", "headscarf", "flatcap", None]); K.update(hat=pick(ACCENT + ["black", "cream"]), hat2=C["navy"])
        if not fem and chance(0.35):
            P += [rnd.choice(["Head__Goatee", "Head__Beard", "Head__Moustache"])]
    elif kind == "school":
        # 깃 있는 윗옷 + 짧은 치마/반바지 + 양말 + 배낭
        P += PLAIN + (SHORT_SLEEVE if chance(0.5) else LONG_SLEEVE) + PLACKET + SOCKS
        if fem:
            P += BARE_LEGS + ["LowerTorso__MiniSkirt"]
        else:
            P += SHORTS
        K.update(top=pick(["white", "cream", "sky"]), top2=C["white"], bottom=pick(["navy", "charcoal", "burgundy", "khaki", "olive"]), shoes=pick(["black", "brown", "white", "red"]), legs=None)
        shoes = rnd.choice(["flat", "sneaker"])
        P += BACKPACK; K.update(bag=pick(BRIGHT + ["navy"]), bag2=C["charcoal"])
        if chance(0.35):
            P += ["UpperTorso__Tie"]; K["accent"] = pick(["red", "navy", "burgundy", "green"])
        if chance(0.3):
            P += BALLOON if body in ("boy", "girl") else ICECREAM; K.setdefault("accent", pick(["red", "pink", "yellow", "sky"]))
        if fem and chance(0.4):
            P += ["Head__Bow" if chance(0.5) else "Head__Headband"]; K.setdefault("accent", pick(ACCENT))
    else:  # kid
        if chance(0.35):
            P += BALLOON if chance(0.6) else ICECREAM; K["accent"] = pick(["red", "pink", "yellow", "sky", "green"])
        if chance(0.5):
            P += SOCKS
        P += PLAIN + SHORT_SLEEVE + (SHORTS if chance(0.6) else LONG_LEGS)
        if chance(0.5):
            P += ["UpperTorso__Stripes"]
        K.update(top=pick(BRIGHT), top2=pick(["white", "navy", "red"]), bottom=pick(["denim", "navy", "khaki", "red"]), shoes=pick(["white", "red", "yellow", "sky"]))
        shoes = rnd.choice(["sneaker", "hightop"])
        if fem:
            look["hair"] = (rnd.choice(["pigtails", "twinBuns", "bob", "pony"]), look["hair"][1])
        if chance(0.5):
            look["hat"] = "cap"; K["hat"] = pick(BRIGHT)
        if chance(0.6):
            P += BACKPACK; K.update(bag=pick(BRIGHT), bag2=C["charcoal"])
    P += SHOES[shoes]
    if body in ("girl", "teenGirl") and chance(0.6):
        look["hair"] = (rnd.choice(["pigtails", "twinBuns", "bob", "pony", "longBangs"]), look["hair"][1])
    if look["hat"] is None:
        K.pop("hat", None)
    if body in ("boy", "girl") or body.startswith("teen"):
        for adult_only in ("Head__Moustache", "Head__Beard", "Head__Goatee", "LeftLowerArm__Newspaper", "RightHand__CoffeeCup", "RightHand__CoffeeSleeve", "RightHand__CoffeeLid"):
            if adult_only in P:
                P.remove(adult_only)
    if (elder or body == "bigMan") and not fem and not any(f in P for f in ("Head__Moustache", "Head__Beard", "Head__Goatee")) and chance(0.35):
        P.append(rnd.choice(["Head__Moustache", "Head__Beard", "Head__Goatee"]))
    if "Head__Beard" in P and chance(0.6) and "Head__Moustache" not in P:
        P.append("Head__Moustache")  # 턱수염은 콧수염과 이어지는 편이 자연스러움
    if elder and "Head__Glasses" not in P and "Head__Sunglasses" not in P and chance(0.5):
        P.append("Head__Glasses")
    if look["hat"] == "beret":
        look["hair"] = (BERET_HAIR.get(look["hair"][0], look["hair"][0]), look["hair"][1])
    if look["hat"] and look["hat"] != "beret":
        for clash in ("Head__Bow", "Head__Headband"):
            if clash in P:
                P.remove(clash)
    if look["hat"] and "Head__Bow" in P:
        P.remove("Head__Bow")
    return look


def make_samples(n, seed=3):
    import random
    rnd = random.Random(seed)
    return [random_look(rnd) for _ in range(n)]


def resolve(sample):
    """차림 → (부품 이름 목록, 색칸별 색). 미리보기와 게임용 내보내기가 같이 씀"""
    skin = SKIN[sample["skin"]]
    style, hi = sample["hair"]
    hair = HAIR[hi]
    colors = dict(skin=skin, hair=hair, black=(0.05, 0.05, 0.06), white=(1, 1, 1), mouth=(0.42, 0.14, 0.12), metal=(0.72, 0.72, 0.76),
                  blush=tuple(skin[i] * 0.72 + (1.0, 0.45, 0.5)[i] * 0.28 for i in range(3)), paper=C["paper"], bread=C["bread"], sole=C["white"], leaf=C["green"], vest=C["black"])
    colors.update({k: v for k, v in sample["colors"].items() if v is not None})
    colors.setdefault("legs", skin)
    colors.setdefault("top2", colors.get("top"))
    colors.setdefault("hat2", colors.get("hat"))
    colors.setdefault("accent", C["red"])
    colors.setdefault("bag", C["brown"])
    colors.setdefault("bag2", C["charcoal"])
    names = list(BASE) + list(sample["parts"])
    hat = sample.get("hat")
    full, under = HAIRS[style]
    if hat:
        names += HATS[hat]
        # 베레모는 작고 비스듬히 얹는 모자라 머리 전체가 보여야 함 (위로 솟는 머리는 차림을 고를 때 납작한 머리로 바꿔 둠)
        names.append(full if hat == "beret" else under)
    else:
        names.append(full)
    seen, out = set(), []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out, colors


def assemble(sample, objs_by_key, offset_x, yaw_deg):
    """표본 한 사람을 조립해 옆으로 늘어놓음 (미리보기)"""
    names, colors = resolve(sample)
    root = bpy.data.objects.new("person", None)
    bpy.context.scene.collection.objects.link(root)
    for key in names:
        src = objs_by_key[key]
        o = src.copy()
        bpy.context.scene.collection.objects.link(o)
        slot = src.name.split("__")[2]
        col = colors.get(slot, (1, 0, 1))
        mat = bpy.data.materials.new("m")
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (col[0] ** 2.2, col[1] ** 2.2, col[2] ** 2.2, 1)
        b.inputs["Roughness"].default_value = 0.85
        o.data = o.data.copy()
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.hide_render = False
        o.parent = root
    root.location.x = offset_x
    root.rotation_euler.z = math.radians(yaw_deg)
    sc_ = sample.get("scale", 1.0)
    bd = BODIES[sample.get("body", "man")]
    root.scale = (sc_ * bd["w"], sc_ * bd["w"], sc_ * bd["h"])
    # 머리는 목을 중심으로 따로 키움 (몸 너비·키 배율을 되돌리고 머리 배율만)
    neck = Vector(JOINTS["Neck"][2])
    hk = bd["head"] * (bd["h"] + bd["w"]) / 2
    fix = Matrix.Translation(neck) @ Matrix.Diagonal((hk / bd["w"], hk / bd["w"], hk / bd["h"], 1)) @ Matrix.Translation(-neck)
    for ch in root.children:
        if ch.name.startswith("Head__"):
            ch.matrix_local = fix @ ch.matrix_local
    return root


def render_preview(path, samples, yaws, cols=8):
    sc = bpy.context.scene
    objs_by_key = {}
    for o, seg, name, slot in PARTS:
        objs_by_key[f"{seg}__{name}"] = o
        o.hide_render = True
    rows = math.ceil(len(samples) / cols)
    for i, s in enumerate(samples):
        r = assemble(s, objs_by_key, (i % cols - (cols - 1) / 2) * 0.62, yaws[i % len(yaws)])
        r.location.z = -(i // cols) * 1.16
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 2400
    sc.render.resolution_y = int(2400 * (rows * 1.16) / (cols * 0.62))
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.78, 0.82, 0.9, 1)
    bg.inputs[1].default_value = 0.9
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6
    sun.data.angle = math.radians(12)
    sun.rotation_euler = (math.radians(52), 0, math.radians(28))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = cols * 0.62
    cam.location = (0, -8, 0.5 - (rows - 1) * 1.16 / 2 + 8 * math.tan(math.radians(6)))
    cam.rotation_euler = (math.radians(84), 0, 0)
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def export_kit(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    manifest = {"bodies": BODIES, "height": EXPORT_HEIGHT, "front": "-Y(Blender) = +Z(glTF)", "joints": {}, "root": [c * EXPORT_HEIGHT for c in ROOT_POS], "parts": []}
    for j, (p0, p1, pos) in JOINTS.items():
        manifest["joints"][j] = {"part0": p0, "part1": p1, "pos": [round(c * EXPORT_HEIGHT, 5) for c in pos]}
    total = 0
    # 기준점: 크기·위치를 맞추기 위한 작은 상자 (몸 중심)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=0.02)
    bmesh.ops.translate(bm, vec=ROOT_POS, verts=bm.verts)
    marker = _new_obj(bm)
    marker.name = "Root__Marker__none"
    export = [marker]
    for o, seg, name, slot in PARTS:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        n = bpy.data.objects.new(o.name, me)
        sc.collection.objects.link(n)
        for p in me.polygons:
            p.use_smooth = True
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        total += tris
        bb = [Vector(v.co) for v in me.vertices]
        mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        manifest["parts"].append({"name": o.name, "segment": seg, "part": name, "slot": slot, "tris": tris,
                                  "center": [round(c * EXPORT_HEIGHT, 5) for c in (mn + mx) / 2], "size": [round(c * EXPORT_HEIGHT, 5) for c in (mx - mn)]})
        export.append(n)
    originals = [o for o, *_ in PARTS]
    for o in originals:
        bpy.data.objects.remove(o)
    for o in export:
        o.scale = (EXPORT_HEIGHT,) * 3
    bpy.ops.object.select_all(action="DESELECT")
    for o in export:
        o.select_set(True)
    bpy.context.view_layer.objects.active = export[0]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out_dir, "PedKit.glb"), export_format="GLB", use_selection=True, export_apply=True, export_materials="NONE", export_yup=True)
    try:
        bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, "PedKit.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    except Exception as e:  # FBX 내보내기가 없는 빌드
        print("FBX 건너뜀:", e)
    manifest["totalTris"] = total
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print(f"부품 {len(manifest['parts'])}개, 삼각형 합계 {total}")


PERSONA_OF = dict(tourist="tourist", polo="tourist", raincoat="tourist",
                  student="student", school="student", kid="student", sporty="student", puffer="student",
                  artist="artist", painter="artist", musician="artist", boho="artist", overalls="artist")


def export_looks(path, count=480, seed=20):
    """게임이 쓰는 차림 표 (src/shared/PedKitLooks.luau). 차림 규칙을 Luau 로 다시 짜지 않고 결과를 그대로 넘김"""
    slot_of = {f"{seg}__{name}": slot for _, seg, name, slot in PARTS}
    center = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for o, seg, name, slot in PARTS:
        if f"{seg}__{name}" in ("Head__Skin", "Head__Eyes", "LeftHand__Mitten", "RightHand__Mitten"):
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            me.transform(o.matrix_world)
            xs = [v.co for v in me.vertices]
            mn = Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs)))
            mx = Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
            center[f"{seg}__{name}"] = (mn + mx) / 2 * EXPORT_HEIGHT
    names_all, index = [], {}
    looks = []
    for look in make_samples(count, seed):
        names, colors = resolve(look)
        ids, slots = [], {}
        for n in names:
            full = f"{n}__{slot_of[n]}"
            if full not in index:
                names_all.append(full)
                index[full] = len(names_all)
            ids.append(index[full])
            col = colors.get(slot_of[n])
            assert col is not None, (n, slot_of[n], look["kind"])
            slots[slot_of[n]] = int(round(col[0] * 255)) * 65536 + int(round(col[1] * 255)) * 256 + int(round(col[2] * 255))
        looks.append((PERSONA_OF.get(look["kind"], "local"), look["kind"], look["body"], look["scale"], ids, slots))

    def v3(v):
        return "{%s}" % ",".join(str(round(c, 5)) for c in v)

    L = ["-- 자동 생성 파일 (tools/peds_blender/build_kit.py --looks). 직접 고치지 마세요.",
         "-- 행인 차림 표: 부품 키트(assets/peds/PedKit)의 메시 이름과 색칸별 색. 좌표는 Blender 기준(x 오른쪽, y 뒤, z 위)",
         "return {",
         f"height={EXPORT_HEIGHT},",
         "refs={root=%s,head=%s,eyes=%s,leftHand=%s,rightHand=%s}," % (v3([c * EXPORT_HEIGHT for c in ROOT_POS]), v3(center["Head__Skin"]), v3(center["Head__Eyes"]), v3(center["LeftHand__Mitten"]), v3(center["RightHand__Mitten"])),
         "joints={" + ",".join('%s={p0="%s",p1="%s",pos=%s}' % (j, p0, p1, v3([c * EXPORT_HEIGHT for c in pos])) for j, (p0, p1, pos) in JOINTS.items()) + "},",
         "bodies={" + ",".join("%s={h=%s,w=%s,head=%s}" % (k, b["h"], b["w"], b["head"]) for k, b in BODIES.items()) + "},",
         "names={" + ",".join('"%s"' % n for n in names_all) + "},",
         "-- looks: {사람 종류, 차림, 체형, 크기 배율, {부품 번호…}, {색칸=0xRRGGBB…}}",
         "looks={"]
    for persona, kind, body, scale, ids, slots in looks:
        L.append('{"%s","%s","%s",%s,{%s},{%s}},' % (persona, kind, body, round(scale, 3), ",".join(map(str, ids)), ",".join("%s=%d" % kv for kv in sorted(slots.items()))))
    L.append("}}")
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"차림 {len(looks)}가지, 쓰인 부품 {len(names_all)}개 → {path}")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    if "--preview" in args:
        path = os.path.abspath(args[args.index("--preview") + 1])
        yaws = [0, 26, -26, 0, 14, -14, 0, 150] if "--turn" not in args else [180, 90, -90, 150, -150, 180, 45, -45]
        seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 3
        render_preview(path, make_samples(24, seed), yaws)
    elif "--out" in args:
        if "--looks" in args:
            export_looks(os.path.abspath(args[args.index("--looks") + 1]))
        export_kit(os.path.abspath(args[args.index("--out") + 1]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
