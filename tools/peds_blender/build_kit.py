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
    "LeftShoulder": ("UpperTorso", "LeftUpperArm", (-0.178, 0, 0.565)),
    "RightShoulder": ("UpperTorso", "RightUpperArm", (0.178, 0, 0.565)),
    "LeftElbow": ("LeftUpperArm", "LeftLowerArm", (-0.192, 0, 0.47)),
    "RightElbow": ("RightUpperArm", "RightLowerArm", (0.192, 0, 0.47)),
    "LeftWrist": ("LeftLowerArm", "LeftHand", (-0.196, 0, 0.385)),
    "RightWrist": ("RightLowerArm", "RightHand", (0.196, 0, 0.385)),
    "LeftHip": ("LowerTorso", "LeftUpperLeg", (-0.072, 0, 0.30)),
    "RightHip": ("LowerTorso", "RightUpperLeg", (0.072, 0, 0.30)),
    "LeftKnee": ("LeftUpperLeg", "LeftLowerLeg", (-0.072, 0, 0.185)),
    "RightKnee": ("RightUpperLeg", "RightLowerLeg", (0.072, 0, 0.185)),
    "LeftAnkle": ("LeftLowerLeg", "LeftFoot", (-0.072, 0, 0.075)),
    "RightAnkle": ("RightLowerLeg", "RightFoot", (0.072, 0, 0.075)),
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
    cu.bevel_resolution = max(1, segs // 4)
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


# ---------------------------------------------------------------- 몸
def build_head():
    loft("Head", "Skin", "skin", HEAD_RINGS, segs=16, subsurf=1, bulge=0.42)
    # 귀·코
    ears = []
    for s in (-1, 1):
        ears.append(ball("Head", "e", "skin", (s * 0.172, 0.012, 0.752), (0.022, 0.03, 0.038), u=10, v=6))
    ears.append(ball("Head", "n", "skin", (0, face_y(0, 0.748) - 0.004, 0.748), (0.014, 0.013, 0.012), u=10, v=6))
    join("Head", "EarsNose", "skin", ears)
    # 눈: 세로로 긴 검은 타원 + 흰 반짝임
    eyes, shines, brows, blush = [], [], [], []
    for s in (-1, 1):
        x, z = s * 0.066, 0.782
        y = face_y(x, z)
        eyes.append(ball("Head", "eye", "black", (x, y + 0.004, z), (0.021, 0.012, 0.034), rot=(0, 0, s * 18), u=12, v=8))
        shines.append(ball("Head", "sh", "white", (x - 0.006, y - 0.007, z + 0.014), (0.0075, 0.005, 0.0085), u=8, v=6))
        bz = 0.838
        brows.append(ball("Head", "br", "hair", (x * 1.02, face_y(x, bz) - 0.001, bz), (0.03, 0.008, 0.0085), rot=(0, s * 10, s * 20), u=10, v=6))
        cx, cz = s * 0.112, 0.728
        blush.append(ball("Head", "bl", "blush", (cx, face_y(cx, cz) + 0.003, cz), (0.027, 0.008, 0.019), rot=(0, 0, s * 36), u=10, v=6))
    join("Head", "Eyes", "black", eyes)
    join("Head", "EyeShine", "white", shines)
    join("Head", "Brows", "hair", brows)
    join("Head", "Blush", "blush", blush)
    # 웃는 입
    mz = 0.708
    pts = []
    for i in range(5):
        t = i / 4
        x = -0.034 + 0.068 * t
        z = mz + 0.013 * (2 * t - 1) ** 2
        pts.append((x, face_y(x, z) - 0.002, z))
    tube("Head", "Mouth", "mouth", pts, 0.0048)


def build_torso():
    # 윗몸: 어깨가 둥근 네모 통
    loft(
        "UpperTorso",
        "Body",
        "top",
        [(0.405, 0.132, 0.098), (0.45, 0.14, 0.102), (0.52, 0.15, 0.106), (0.575, 0.146, 0.1), (0.603, 0.105, 0.078)],
        segs=14,
        power=2.7,
        bulge=0.35,
    )
    loft("UpperTorso", "Neck", "skin", [(0.59, 0.052, 0.05), (0.635, 0.05, 0.048)], segs=10, bulge=0.2)
    # 아랫몸(골반): 아래옷 색
    loft("LowerTorso", "Hips", "bottom", [(0.3, 0.128, 0.094), (0.33, 0.138, 0.1), (0.37, 0.14, 0.102), (0.425, 0.134, 0.099)], segs=14, power=2.7, bulge=0.18)


def build_arms():
    def side(n, s):
        x0, x1, x2 = s * 0.186, s * 0.193, s * 0.197
        # 긴소매
        loft(f"{n}UpperArm", "Sleeve", "top", [(0.462, 0.047, 0.047, x1, 0), (0.5, 0.049, 0.049, x1 - s * 0.002, 0), (0.555, 0.052, 0.052, x0, 0), (0.578, 0.045, 0.047, x0 - s * 0.006, 0)], segs=10, bulge=0.35)
        loft(f"{n}LowerArm", "Sleeve", "top", [(0.392, 0.045, 0.045, x2, 0), (0.43, 0.046, 0.046, x2, 0), (0.478, 0.047, 0.047, x1, 0)], segs=10, bulge=0.3)
        loft(f"{n}LowerArm", "Cuff", "top", [(0.384, 0.049, 0.049, x2, 0), (0.404, 0.049, 0.049, x2, 0)], segs=10, bulge=0.15)
        # 반소매: 윗팔 위쪽만 소매, 나머지는 맨살
        loft(f"{n}UpperArm", "ShortSleeve", "top", [(0.515, 0.056, 0.056, x1 - s * 0.003, 0), (0.555, 0.055, 0.055, x0, 0), (0.578, 0.046, 0.048, x0 - s * 0.006, 0)], segs=10, bulge=0.4)
        loft(f"{n}UpperArm", "Skin", "skin", [(0.462, 0.044, 0.044, x1, 0), (0.53, 0.046, 0.046, x1 - s * 0.003, 0)], segs=10, bulge=0.5)
        loft(f"{n}LowerArm", "Skin", "skin", [(0.388, 0.04, 0.04, x2, 0), (0.43, 0.043, 0.043, x2, 0), (0.478, 0.044, 0.044, x1, 0)], segs=10, bulge=0.5)
        # 벙어리장갑 손
        hand = [
            loft(f"{n}Hand", "h", "skin", [(0.318, 0.03, 0.036, x2, 0), (0.345, 0.04, 0.045, x2, 0), (0.378, 0.036, 0.04, x2, 0)], segs=10, bulge=0.7),
            ball(f"{n}Hand", "t", "skin", (x2 - s * 0.012, -0.04, 0.352), (0.016, 0.02, 0.024), rot=(20, 0, 0), u=8, v=6),
        ]
        join(f"{n}Hand", "Mitten", "skin", hand)

    both(side)


def build_legs():
    def side(n, s):
        x = s * 0.072
        # 긴 바지
        loft(f"{n}UpperLeg", "Leg", "bottom", [(0.178, 0.062, 0.064, x, 0), (0.23, 0.064, 0.066, x, 0), (0.3, 0.068, 0.072, x, 0), (0.318, 0.058, 0.064, x, 0)], segs=10, bulge=0.3)
        loft(f"{n}LowerLeg", "Leg", "bottom", [(0.072, 0.06, 0.062, x, 0), (0.13, 0.061, 0.063, x, 0), (0.192, 0.062, 0.064, x, 0)], segs=10, bulge=0.3)
        # 반바지: 넓적다리 위쪽만 바지
        loft(f"{n}UpperLeg", "Shorts", "bottom", [(0.222, 0.071, 0.074, x, 0), (0.3, 0.07, 0.074, x, 0), (0.318, 0.058, 0.064, x, 0)], segs=10, bulge=0.3)
        loft(f"{n}UpperLeg", "Skin", "legs", [(0.178, 0.056, 0.058, x, 0), (0.25, 0.06, 0.062, x, 0)], segs=10, bulge=0.5)
        loft(f"{n}LowerLeg", "Skin", "legs", [(0.072, 0.05, 0.052, x, 0), (0.13, 0.054, 0.056, x, 0), (0.192, 0.056, 0.058, x, 0)], segs=10, bulge=0.5)
        # 접어 올린 바짓단
        loft(f"{n}LowerLeg", "Cuff", "top2", [(0.07, 0.066, 0.068, x, 0), (0.098, 0.066, 0.068, x, 0)], segs=10, bulge=0.12)

        # 신발: 앞이 둥글고 통통하게
        def shoe(name, rings, slot="shoes"):
            return loft(f"{n}Foot", name, slot, [(z, rx, ry, x, cy) for (z, rx, ry, cy) in rings], segs=12, power=2.4, bulge=0.3)

        # 운동화 + 밑창
        shoe("Sneaker", [(0.014, 0.06, 0.098, -0.03), (0.04, 0.064, 0.102, -0.032), (0.066, 0.058, 0.08, -0.016), (0.086, 0.054, 0.06, 0.0)])
        shoe("SneakerSole", [(0.0, 0.064, 0.104, -0.03), (0.02, 0.066, 0.106, -0.031)], "sole")
        # 부츠 (발목 위까지)
        shoe("Boot", [(0.0, 0.062, 0.1, -0.03), (0.035, 0.068, 0.106, -0.032), (0.07, 0.064, 0.082, -0.014), (0.1, 0.066, 0.068, 0.0), (0.135, 0.068, 0.07, 0.0)])
        # 납작한 구두
        shoe("Flat", [(0.0, 0.058, 0.096, -0.03), (0.026, 0.062, 0.1, -0.032), (0.05, 0.054, 0.072, -0.014), (0.064, 0.05, 0.052, 0.0)])

    both(side)


# ---------------------------------------------------------------- 옷 덧조각
def build_tops():
    # 니트 밑단 (허리의 도톰한 띠)
    loft("LowerTorso", "Hem", "top", [(0.385, 0.146, 0.108), (0.43, 0.146, 0.108)], segs=14, power=2.7, bulge=0.12)
    # 벨트 + 버클
    loft("LowerTorso", "Belt", "black", [(0.395, 0.144, 0.106), (0.424, 0.144, 0.106)], segs=14, power=2.7, bulge=0.1)
    ball("LowerTorso", "Buckle", "metal", (0, -0.108, 0.41), (0.02, 0.006, 0.017), u=8, v=6)
    # 줄무늬 (마리니에르): 몸통과 팔을 두르는 띠
    stripes = []
    for z in (0.44, 0.48, 0.52, 0.56):
        rx = 0.1395 + (z - 0.44) * 0.085 if z < 0.53 else 0.151
        stripes.append(loft("UpperTorso", "s", "top2", [(z - 0.009, rx + 0.004, 0.106), (z + 0.009, rx + 0.004, 0.106)], segs=14, power=2.7, bulge=0.05))
    join("UpperTorso", "Stripes", "top2", stripes)

    def arm_stripes(n, s):
        x1, x2 = s * 0.193, s * 0.197
        a = [loft(f"{n}UpperArm", "s", "top2", [(z - 0.008, 0.054, 0.054, x1 - s * 0.002, 0), (z + 0.008, 0.054, 0.054, x1 - s * 0.002, 0)], segs=10, bulge=0.05) for z in (0.49, 0.53)]
        join(f"{n}UpperArm", "Stripes", "top2", a)
        b = [loft(f"{n}LowerArm", "s", "top2", [(z - 0.008, 0.05, 0.05, x2, 0), (z + 0.008, 0.05, 0.05, x2, 0)], segs=10, bulge=0.05) for z in (0.42, 0.455)]
        join(f"{n}LowerArm", "Stripes", "top2", b)

    both(arm_stripes)

    # 재킷: 안에 받쳐 입은 셔츠(앞판) + 깃 + 라펠
    panel = loft("UpperTorso", "p", "top2", [(0.44, 0.012, 0.016, 0, -0.094), (0.5, 0.034, 0.018, 0, -0.097), (0.585, 0.06, 0.02, 0, -0.086)], segs=10, bulge=0.3)
    join("UpperTorso", "ShirtPanel", "top2", [panel])
    lap = []
    for s in (-1, 1):
        lap.append(ball("UpperTorso", "l", "top", (s * 0.05, -0.103, 0.525), (0.03, 0.011, 0.075), rot=(-6, s * 24, 0), u=10, v=6))
        lap.append(ball("UpperTorso", "c", "top", (s * 0.066, -0.062, 0.603), (0.042, 0.034, 0.013), rot=(18, s * 10, s * -14), u=10, v=6))
    join("UpperTorso", "Lapels", "top", lap)
    btn = [ball("UpperTorso", "b", "black", (0.0, -0.108, z), (0.009, 0.006, 0.009), u=8, v=6) for z in (0.425, 0.455)]
    join("UpperTorso", "Buttons", "black", btn)
    # 셔츠 깃 (니트·티 위로 보이는 작은 깃)
    col = [ball("UpperTorso", "c", "top2", (s * 0.042, -0.064, 0.606), (0.036, 0.03, 0.011), rot=(22, s * 8, s * -18), u=10, v=6) for s in (-1, 1)]
    join("UpperTorso", "Collar", "top2", col)

    # 트렌치코트 자락: 골반에 붙어 무릎 위까지, 아래로 살짝 퍼짐
    loft("LowerTorso", "CoatSkirt", "top", [(0.168, 0.168, 0.128), (0.26, 0.158, 0.118), (0.36, 0.149, 0.11), (0.43, 0.146, 0.107)], segs=14, power=2.7, cap_bottom=False, cap_top=True, bulge=0.1)
    loft("LowerTorso", "CoatBelt", "top2", [(0.392, 0.151, 0.112), (0.424, 0.151, 0.112)], segs=14, power=2.7, bulge=0.1)
    # 치마: 무릎 위 길이, 종 모양
    loft("LowerTorso", "Skirt", "bottom", [(0.2, 0.185, 0.146), (0.27, 0.168, 0.13), (0.36, 0.148, 0.11), (0.43, 0.14, 0.104)], segs=14, power=2.4, cap_bottom=False, bulge=0.1)
    # 원피스 치마 (윗옷 색)
    loft("LowerTorso", "DressSkirt", "top", [(0.19, 0.192, 0.152), (0.27, 0.17, 0.132), (0.36, 0.15, 0.112), (0.43, 0.142, 0.105)], segs=14, power=2.4, cap_bottom=False, bulge=0.1)
    # 후드티: 뒤로 넘긴 모자 + 앞주머니 + 끈
    hood = [
        ball("UpperTorso", "h", "top", (0, 0.07, 0.6), (0.105, 0.07, 0.05), rot=(-22, 0, 0), u=12, v=8),
        loft("UpperTorso", "r", "top", [(0.588, 0.085, 0.07, 0, 0.004), (0.622, 0.078, 0.066, 0, 0.004)], segs=12, bulge=0.2),
    ]
    join("UpperTorso", "Hood", "top", hood)
    ball("UpperTorso", "Pocket", "top", (0, -0.1, 0.445), (0.075, 0.016, 0.034), u=12, v=6)
    strings = [tube("UpperTorso", "s", "white", [(s * 0.028, -0.085, 0.6), (s * 0.03, -0.108, 0.57), (s * 0.03, -0.112, 0.525)], 0.0045) for s in (-1, 1)]
    join("UpperTorso", "HoodStrings", "white", strings)


# ---------------------------------------------------------------- 머리카락·모자
def build_hair():
    cx, cy, cz = HEAD_C

    def top_cap(name, scale=1.075, tilt=-14, zc=0.8, lift=0.016):
        # 머리 위를 덮는 뚜껑: 뒤로 기울여 이마는 드러나고 뒤통수는 덮음
        rings = []
        for z, rx, ry in HEAD_RINGS:
            if z >= zc:
                rings.append((z + lift * (z - zc) / (HEAD_TOP - zc), rx * scale, ry * scale))
        rings.insert(0, (zc - 0.012, rings[0][1] * 0.985, rings[0][2] * 0.985))
        o = loft("Head", name, "hair", rings, segs=16, bulge=0.45, cap_bottom=False)
        piv = Matrix.Translation((cx, cy, cz))
        o.matrix_world = piv @ Matrix.Rotation(math.radians(tilt), 4, "X") @ piv.inverted()
        return o

    # 윗머리(모자를 쓰면 빠짐)
    # 1) 가르마 탄 짧은 머리: 뚜껑 + 옆으로 넘긴 앞머리 덩어리
    t = top_cap("t")
    fringe = [
        ball("Head", "f", "hair", (0.06, -0.118, 0.895), (0.1, 0.05, 0.04), rot=(18, 14, -14), u=12, v=8),
        ball("Head", "f", "hair", (-0.085, -0.105, 0.888), (0.07, 0.05, 0.036), rot=(16, -20, 22), u=12, v=8),
    ]
    join("Head", "HairTopShort", "hair", [t] + fringe)
    # 2) 일자 앞머리
    t = top_cap("t")
    bang = ball("Head", "f", "hair", (0, -0.112, 0.878), (0.15, 0.062, 0.046), rot=(14, 0, 0), u=14, v=8)
    join("Head", "HairTopBangs", "hair", [t, bang])
    # 3) 올림머리(이마가 훤함) + 정수리 번
    t = top_cap("t", tilt=-8, zc=0.835)
    bun = ball("Head", "b", "hair", (0, 0.035, 0.985), (0.062, 0.062, 0.055), u=12, v=8)
    join("Head", "HairTopBun", "hair", [t, bun])
    # 4) 곱슬: 둥근 덩어리 여럿
    curls = []
    pts = [(0, -0.08, 0.93, 0.075), (0.1, -0.05, 0.91, 0.07), (-0.1, -0.05, 0.91, 0.07), (0.06, 0.04, 0.955, 0.08), (-0.06, 0.04, 0.955, 0.08), (0.145, 0.03, 0.87, 0.065), (-0.145, 0.03, 0.87, 0.065), (0, 0.12, 0.9, 0.08), (0.11, 0.11, 0.85, 0.07), (-0.11, 0.11, 0.85, 0.07), (0, 0.0, 0.975, 0.07)]
    for x, y, z, r in pts:
        curls.append(ball("Head", "c", "hair", (x, y, z), (r, r, r * 0.92), u=10, v=8))
    join("Head", "HairTopCurly", "hair", curls)

    # 아랫머리(모자를 써도 남음)
    # a) 짧게: 구레나룻 + 목덜미
    low = [ball("Head", "n", "hair", (0, 0.07, 0.76), (0.158, 0.105, 0.105), u=14, v=8)]
    for s in (-1, 1):
        low.append(ball("Head", "s", "hair", (s * 0.156, -0.05, 0.808), (0.016, 0.026, 0.04), u=10, v=6))
    join("Head", "HairLowShort", "hair", low)
    # b) 단발: 턱선까지 옆·뒤를 감쌈
    bob = [
        ball("Head", "b", "hair", (0, 0.04, 0.748), (0.203, 0.162, 0.135), u=16, v=10),
    ]
    join("Head", "HairLowBob", "hair", bob)
    # c) 긴 머리: 단발 + 등 뒤로 내려오는 자락
    lng = [
        ball("Head", "b", "hair", (0, 0.055, 0.75), (0.192, 0.15, 0.135), u=16, v=10),
        loft("Head", "t", "hair", [(0.5, 0.11, 0.035, 0, 0.125), (0.58, 0.15, 0.05, 0, 0.125), (0.68, 0.172, 0.07, 0, 0.115), (0.76, 0.17, 0.08, 0, 0.1)], segs=12, power=2.5, bulge=0.5),
    ]
    for s in (-1, 1):
        lng.append(loft("Head", "s", "hair", [(0.58, 0.03, 0.04, s * 0.158, -0.02), (0.66, 0.04, 0.055, s * 0.168, -0.03), (0.75, 0.042, 0.06, s * 0.166, -0.035)], segs=10, bulge=0.6))
    join("Head", "HairLowLong", "hair", lng)
    # d) 포니테일: 짧은 아랫머리 + 뒤로 묶은 꼬리
    pony = [
        ball("Head", "n", "hair", (0, 0.07, 0.765), (0.158, 0.105, 0.1), u=14, v=8),
        ball("Head", "k", "hair", (0, 0.16, 0.86), (0.035, 0.035, 0.035), u=10, v=6),
        loft("Head", "p", "hair", [(0.66, 0.02, 0.02, 0, 0.215), (0.72, 0.04, 0.04, 0, 0.22), (0.8, 0.046, 0.046, 0, 0.205), (0.85, 0.036, 0.036, 0, 0.18)], segs=10, bulge=0.7),
    ]
    join("Head", "HairLowPony", "hair", pony)


def build_hats():
    # 베레모: 납작하고 한쪽으로 기운 원반 + 꼭지 + 띠
    b = ball("Head", "b", "hat", (0.022, 0.0, 0.955), (0.2, 0.19, 0.05), rot=(-6, -12, 0), u=18, v=8)
    stalk = ball("Head", "s", "hat", (0.035, 0.0, 1.006), (0.011, 0.011, 0.018), u=8, v=6)
    band = loft("Head", "r", "hat", [(0.905, 0.142, 0.132, 0, 0.005), (0.932, 0.135, 0.125, 0.006, 0.005)], segs=16, bulge=0.1)
    join("Head", "Beret", "hat", [b, stalk, band])
    # 야구모자: 둥근 통 + 앞 챙
    dome = loft("Head", "d", "hat", [(0.862, 0.172, 0.158), (0.9, 0.165, 0.152), (0.945, 0.135, 0.126), (0.972, 0.085, 0.08)], segs=16, bulge=0.5, cap_bottom=False)
    join("Head", "Cap", "hat", [dome])
    brim = loft("Head", "Brim", "hat2", [(0.866, 0.115, 0.085, 0, -0.185), (0.878, 0.11, 0.08, 0, -0.18)], segs=14, bulge=0.3)
    brim.name = "Head__CapBrim__hat2"
    brim.data.name = brim.name
    PARTS[-1] = (brim, "Head", "CapBrim", "hat2")
    # 버킷햇(햇빛 가리개): 통 + 아래로 처진 넓은 챙
    crown = loft("Head", "c", "hat", [(0.872, 0.172, 0.158), (0.92, 0.158, 0.146), (0.962, 0.128, 0.12)], segs=16, bulge=0.3, cap_bottom=False)
    rim = loft("Head", "r", "hat", [(0.838, 0.255, 0.238), (0.858, 0.226, 0.21), (0.878, 0.178, 0.164)], segs=18, cap_bottom=False, cap_top=False)
    rim.modifiers.new("sol", "SOLIDIFY").thickness = 0.012
    join("Head", "Bucket", "hat", [crown, rim])
    loft("Head", "BucketBand", "hat2", [(0.876, 0.176, 0.162), (0.9, 0.169, 0.156)], segs=16, bulge=0.05)
    # 비니: 통통한 통 + 접은 단 + 방울
    body = loft("Head", "b", "hat", [(0.86, 0.176, 0.162), (0.91, 0.168, 0.155), (0.96, 0.135, 0.126), (0.99, 0.08, 0.075)], segs=16, bulge=0.55, cap_bottom=False)
    join("Head", "Beanie", "hat", [body])
    loft("Head", "BeanieFold", "hat2", [(0.84, 0.184, 0.169), (0.884, 0.184, 0.169)], segs=16, bulge=0.12)
    ball("Head", "BeaniePom", "hat2", (0, 0, 1.03), (0.04, 0.04, 0.038), u=10, v=8)

    # 안경: 둥근 테 둘 + 다리
    frames = []
    for s in (-1, 1):
        x, z = s * 0.066, 0.782
        y = face_y(x, z) - 0.012
        ring = []
        for i in range(13):
            a = 2 * math.pi * i / 12
            ring.append((x + math.cos(a) * 0.04, y - abs(math.sin(a)) * 0.0, z + math.sin(a) * 0.04))
        frames.append(tube("Head", "g", "black", ring, 0.0052))
        frames.append(tube("Head", "a", "black", [(s * 0.105, y + 0.004, z + 0.004), (s * 0.165, -0.06, z + 0.006), (s * 0.176, 0.01, z)], 0.0045))
    frames.append(tube("Head", "br", "black", [(-0.027, face_y(0, 0.786) - 0.016, 0.786), (0, face_y(0, 0.79) - 0.02, 0.792), (0.027, face_y(0, 0.786) - 0.016, 0.786)], 0.0048))
    join("Head", "Glasses", "black", frames)
    # 선글라스: 까만 알 + 다리
    sg = []
    for s in (-1, 1):
        x, z = s * 0.068, 0.782
        y = face_y(x, z) - 0.01
        sg.append(ball("Head", "l", "black", (x, y, z), (0.048, 0.012, 0.036), rot=(0, 0, s * 20), u=12, v=8))
        sg.append(tube("Head", "a", "black", [(s * 0.11, y + 0.004, z + 0.006), (s * 0.165, -0.06, z + 0.006), (s * 0.176, 0.01, z)], 0.0048))
    sg.append(tube("Head", "br", "black", [(-0.03, face_y(0, 0.79) - 0.016, 0.79), (0.03, face_y(0, 0.79) - 0.016, 0.79)], 0.006))
    join("Head", "Sunglasses", "black", sg)


def build_accessories():
    # 목도리: 목을 두른 도톰한 고리 + 앞으로 늘어진 자락
    ring = loft("UpperTorso", "r", "accent", [(0.585, 0.098, 0.088, 0, 0.0), (0.612, 0.106, 0.096, 0, 0.0), (0.64, 0.094, 0.086, 0, 0.0)], segs=14, bulge=0.5)
    tail = loft("UpperTorso", "t", "accent", [(0.455, 0.036, 0.016, 0.05, -0.108), (0.5, 0.034, 0.018, 0.05, -0.108), (0.59, 0.034, 0.022, 0.046, -0.092)], segs=10, power=3, bulge=0.3)
    join("UpperTorso", "Scarf", "accent", [ring, tail])
    # 배낭 + 앞주머니 + 어깨끈
    loft("UpperTorso", "Backpack", "bag", [(0.42, 0.095, 0.05, 0, 0.145), (0.47, 0.105, 0.06, 0, 0.15), (0.55, 0.102, 0.058, 0, 0.148), (0.595, 0.08, 0.045, 0, 0.14)], segs=12, power=3, bulge=0.5)
    ball("UpperTorso", "BackpackPocket", "bag2", (0, 0.205, 0.465), (0.068, 0.024, 0.038), u=12, v=6)
    straps = []
    for s in (-1, 1):
        straps.append(tube("UpperTorso", "s", "bag2", [(s * 0.095, 0.1, 0.6), (s * 0.1, 0.0, 0.612), (s * 0.104, -0.092, 0.575), (s * 0.108, -0.108, 0.5), (s * 0.11, -0.075, 0.44), (s * 0.1, 0.09, 0.435)], 0.013))
    join("UpperTorso", "BackpackStraps", "bag2", straps)
    # 크로스백: 어깨에서 반대쪽 허리로 내려오는 끈 + 작은 가방
    strap = tube("UpperTorso", "s", "bag2", [(-0.13, 0.085, 0.585), (-0.11, -0.03, 0.604), (-0.03, -0.108, 0.54), (0.09, -0.108, 0.44), (0.152, -0.03, 0.4), (0.13, 0.09, 0.42), (0.0, 0.112, 0.52), (-0.13, 0.085, 0.585)], 0.0085)
    join("UpperTorso", "CrossStrap", "bag2", [strap])
    loft("LowerTorso", "CrossBag", "bag", [(0.325, 0.03, 0.055, 0.168, -0.02), (0.36, 0.036, 0.062, 0.17, -0.02), (0.41, 0.032, 0.058, 0.168, -0.02)], segs=10, power=3, bulge=0.5)
    # 토트백: 어깨에 멘 납작한 가방 (왼쪽 옆구리)
    loft("UpperTorso", "Tote", "bag", [(0.36, 0.022, 0.085, -0.242, 0.0), (0.42, 0.028, 0.095, -0.244, 0.0), (0.5, 0.024, 0.09, -0.242, 0.0)], segs=10, power=3.5, bulge=0.3)
    th = [tube("UpperTorso", "h", "bag2", [(-0.244, y, 0.5), (-0.232, y * 0.9, 0.57), (-0.19, y * 0.7, 0.612), (-0.14, y * 0.6, 0.605)], 0.007) for y in (-0.05, 0.05)]
    join("UpperTorso", "ToteHandles", "bag2", th)
    # 목에 건 카메라
    cam = [
        loft("UpperTorso", "b", "black", [(0.462, 0.046, 0.022, 0, -0.128), (0.512, 0.046, 0.022, 0, -0.128)], segs=10, power=4, bulge=0.25),
        ball("UpperTorso", "l", "black", (0, -0.156, 0.487), (0.023, 0.018, 0.023), u=10, v=8),
    ]
    join("UpperTorso", "Camera", "black", cam)
    ball("UpperTorso", "CameraLens", "metal", (0, -0.172, 0.487), (0.013, 0.006, 0.013), u=8, v=6)
    cs = [tube("UpperTorso", "s", "black", [(s * 0.04, -0.124, 0.512), (s * 0.07, -0.1, 0.57), (s * 0.085, -0.02, 0.612), (s * 0.06, 0.07, 0.6)], 0.0055) for s in (-1, 1)]
    join("UpperTorso", "CameraStrap", "black", cs)
    # 목에 건 헤드폰
    hp = [tube("UpperTorso", "b", "black", [(-0.1, -0.03, 0.618), (-0.085, 0.07, 0.61), (0, 0.105, 0.606), (0.085, 0.07, 0.61), (0.1, -0.03, 0.618)], 0.011)]
    join("UpperTorso", "Headphones", "black", hp)
    cups = [ball("UpperTorso", "c", "accent", (s * 0.098, -0.06, 0.61), (0.03, 0.042, 0.042), rot=(0, 0, s * 12), u=10, v=8) for s in (-1, 1)]
    join("UpperTorso", "HeadphoneCups", "accent", cups)
    # 바게트: 오른쪽 아래팔에 끼고 앞으로 비스듬히 + 종이봉투
    bag = loft("RightLowerArm", "p", "paper", [(0.0, 0.026, 0.026), (0.11, 0.03, 0.03)], segs=10, power=3, bulge=0.2, cap_top=False)
    bread = loft("RightLowerArm", "b", "bread", [(0.08, 0.022, 0.022), (0.16, 0.025, 0.025), (0.25, 0.024, 0.024), (0.31, 0.016, 0.016)], segs=10, bulge=0.9)
    m = Matrix.Translation((0.2, -0.062, 0.335)) @ Matrix.Rotation(math.radians(16), 4, "X")
    for o in (bag, bread):
        o.matrix_world = m
    join("RightLowerArm", "BaguetteBag", "paper", [bag])
    join("RightLowerArm", "Baguette", "bread", [bread])


def build_all():
    build_head()
    build_torso()
    build_arms()
    build_legs()
    build_tops()
    build_hair()
    build_hats()
    build_accessories()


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

BASE = ["Head__Skin", "Head__EarsNose", "Head__Eyes", "Head__EyeShine", "Head__Brows", "Head__Blush", "Head__Mouth", "UpperTorso__Body", "UpperTorso__Neck", "LowerTorso__Hips", "LeftHand__Mitten", "RightHand__Mitten"]
LONG_SLEEVE = ["LeftUpperArm__Sleeve", "RightUpperArm__Sleeve", "LeftLowerArm__Sleeve", "RightLowerArm__Sleeve", "LeftLowerArm__Cuff", "RightLowerArm__Cuff"]
SHORT_SLEEVE = ["LeftUpperArm__ShortSleeve", "RightUpperArm__ShortSleeve", "LeftUpperArm__Skin", "RightUpperArm__Skin", "LeftLowerArm__Skin", "RightLowerArm__Skin"]
LONG_LEGS = ["LeftUpperLeg__Leg", "RightUpperLeg__Leg", "LeftLowerLeg__Leg", "RightLowerLeg__Leg"]
SHORTS = ["LeftUpperLeg__Shorts", "RightUpperLeg__Shorts", "LeftUpperLeg__Skin", "RightUpperLeg__Skin", "LeftLowerLeg__Skin", "RightLowerLeg__Skin"]
BARE_LEGS = ["LeftUpperLeg__Skin", "RightUpperLeg__Skin", "LeftLowerLeg__Skin", "RightLowerLeg__Skin"]
STRIPES = ["UpperTorso__Stripes", "LeftUpperArm__Stripes", "RightUpperArm__Stripes", "LeftLowerArm__Stripes", "RightLowerArm__Stripes"]
SHOES = {
    "sneaker": ["LeftFoot__Sneaker", "RightFoot__Sneaker", "LeftFoot__SneakerSole", "RightFoot__SneakerSole"],
    "boot": ["LeftFoot__Boot", "RightFoot__Boot"],
    "flat": ["LeftFoot__Flat", "RightFoot__Flat"],
}
HAIRS = {
    "short": ["Head__HairTopShort", "Head__HairLowShort"],
    "bangs": ["Head__HairTopBangs", "Head__HairLowShort"],
    "bob": ["Head__HairTopBangs", "Head__HairLowBob"],
    "long": ["Head__HairTopShort", "Head__HairLowLong"],
    "longBangs": ["Head__HairTopBangs", "Head__HairLowLong"],
    "bun": ["Head__HairTopBun", "Head__HairLowShort"],
    "pony": ["Head__HairTopBangs", "Head__HairLowPony"],
    "curly": ["Head__HairTopCurly", "Head__HairLowShort"],
}
HATS = {
    "beret": ["Head__Beret"],
    "cap": ["Head__Cap", "Head__CapBrim"],
    "bucket": ["Head__Bucket", "Head__BucketBand"],
    "beanie": ["Head__Beanie", "Head__BeanieFold", "Head__BeaniePom"],
}

SAMPLES = [
    # 파리지앵: 줄무늬 + 베레모 + 목도리 + 바게트
    dict(skin=1, hair=("bob", 1), parts=LONG_SLEEVE + STRIPES + LONG_LEGS + SHOES["flat"] + ["UpperTorso__Scarf", "RightLowerArm__Baguette", "RightLowerArm__BaguetteBag"], hat="beret",
         colors=dict(top=C["cream"], top2=C["navy"], bottom=C["black"], shoes=C["black"], hat=C["red"], accent=C["red"])),
    # 트렌치코트
    dict(skin=0, hair=("short", 2), parts=LONG_SLEEVE + LONG_LEGS + SHOES["boot"] + ["LowerTorso__CoatSkirt", "LowerTorso__CoatBelt", "UpperTorso__Lapels", "UpperTorso__ShirtPanel", "UpperTorso__Buttons", "UpperTorso__Scarf"],
         colors=dict(top=C["beige"], top2=C["camel"], bottom=C["navy"], shoes=C["brown"], accent=C["burgundy"])),
    # 관광객: 반팔 + 반바지 + 버킷햇 + 카메라 + 배낭
    dict(skin=2, hair=("short", 3), parts=SHORT_SLEEVE + SHORTS + SHOES["sneaker"] + ["UpperTorso__Camera", "UpperTorso__CameraLens", "UpperTorso__CameraStrap", "UpperTorso__Backpack", "UpperTorso__BackpackPocket", "UpperTorso__BackpackStraps"], hat="bucket",
         colors=dict(top=C["teal"], bottom=C["khaki"], shoes=C["white"], sole=C["white"], hat=C["cream"], hat2=C["brown"], bag=C["tangerine"], bag2=C["brown"], legs=None)),
    # 학생: 후드티 + 청바지 + 배낭 + 안경
    dict(skin=3, hair=("curly", 0), parts=LONG_SLEEVE + LONG_LEGS + SHOES["sneaker"] + ["UpperTorso__Hood", "UpperTorso__Pocket", "UpperTorso__HoodStrings", "LowerTorso__Hem", "Head__Glasses", "UpperTorso__Backpack", "UpperTorso__BackpackPocket", "UpperTorso__BackpackStraps", "LeftLowerLeg__Cuff", "RightLowerLeg__Cuff"],
         colors=dict(top=C["mustard"], top2=C["lightDenim"], bottom=C["denim"], shoes=C["red"], sole=C["white"], bag=C["navy"], bag2=C["charcoal"])),
    # 원피스 + 긴 머리 + 크로스백
    dict(skin=1, hair=("longBangs", 5), parts=SHORT_SLEEVE + BARE_LEGS + SHOES["flat"] + ["LowerTorso__DressSkirt", "UpperTorso__CrossStrap", "LowerTorso__CrossBag", "UpperTorso__Collar"],
         colors=dict(top=C["burgundy"], top2=C["cream"], bottom=C["burgundy"], shoes=C["black"], legs=C["black"], bag=C["brown"], bag2=C["brown"])),
    # 예술가: 재킷 + 색 셔츠 + 비니 + 헤드폰
    dict(skin=4, hair=("short", 0), parts=LONG_SLEEVE + LONG_LEGS + SHOES["sneaker"] + ["UpperTorso__Lapels", "UpperTorso__ShirtPanel", "UpperTorso__Headphones", "UpperTorso__HeadphoneCups", "LowerTorso__Belt", "LowerTorso__Buckle"], hat="beanie",
         colors=dict(top=C["denim"], top2=C["pink"], bottom=C["olive"], shoes=C["white"], sole=C["white"], hat=C["tangerine"], hat2=C["cream"], accent=C["pink"])),
    # 니트 + 치마 + 스타킹 + 토트백 + 올림머리
    dict(skin=0, hair=("bun", 4), parts=LONG_SLEEVE + BARE_LEGS + SHOES["boot"] + ["LowerTorso__Skirt", "LowerTorso__Hem", "UpperTorso__Collar", "UpperTorso__Tote", "UpperTorso__ToteHandles"],
         colors=dict(top=C["olive"], top2=C["cream"], bottom=C["camel"], shoes=C["brown"], legs=C["charcoal"], bag=C["cream"], bag2=C["brown"])),
    # 재킷 차림 + 선글라스 + 포니테일
    dict(skin=2, hair=("pony", 1), parts=LONG_SLEEVE + LONG_LEGS + SHOES["flat"] + ["UpperTorso__Lapels", "UpperTorso__ShirtPanel", "UpperTorso__Buttons", "Head__Sunglasses", "LowerTorso__Belt", "LowerTorso__Buckle"],
         colors=dict(top=C["navy"], top2=C["white"], bottom=C["beige"], shoes=C["camel"])),
    # 야구모자 + 줄무늬 반팔 + 청반바지
    dict(skin=5, hair=("short", 0), parts=SHORT_SLEEVE + ["UpperTorso__Stripes"] + SHORTS + SHOES["sneaker"], hat="cap",
         colors=dict(top=C["white"], top2=C["red"], bottom=C["denim"], shoes=C["yellow"], sole=C["white"], hat=C["sky"], hat2=C["navy"], legs=None)),
    # 비옷(노란 코트) + 부츠 + 배낭
    dict(skin=1, hair=("bangs", 6), parts=LONG_SLEEVE + LONG_LEGS + SHOES["boot"] + ["LowerTorso__CoatSkirt", "UpperTorso__Hood", "UpperTorso__Buttons", "UpperTorso__Backpack", "UpperTorso__BackpackPocket", "UpperTorso__BackpackStraps"],
         colors=dict(top=C["yellow"], bottom=C["charcoal"], shoes=C["olive"], bag=C["teal"], bag2=C["navy"])),
]


def assemble(sample, objs_by_key, offset_x, yaw_deg):
    """표본 한 사람을 조립해 옆으로 늘어놓음 (미리보기)"""
    skin = SKIN[sample["skin"]]
    style, hi = sample["hair"]
    hair = HAIR[hi]
    colors = dict(skin=skin, hair=hair, black=(0.05, 0.05, 0.06), white=(1, 1, 1), mouth=(0.42, 0.14, 0.12), metal=(0.72, 0.72, 0.76),
                  blush=tuple(skin[i] * 0.72 + (1.0, 0.45, 0.5)[i] * 0.28 for i in range(3)), paper=C["paper"], bread=C["bread"], sole=C["white"])
    colors.update({k: v for k, v in sample["colors"].items() if v is not None})
    colors.setdefault("legs", skin)
    colors.setdefault("top2", colors.get("top"))
    colors.setdefault("hat2", colors.get("hat"))
    names = list(BASE) + list(sample["parts"])
    hat = sample.get("hat")
    hair_parts = HAIRS[style]
    if hat:
        names += HATS[hat]
        names += [hair_parts[1]] if hat != "beret" else hair_parts  # 베레모는 윗머리 위에 얹음
    else:
        names += hair_parts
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
    return root


def render_preview(path, samples, yaws, cols=5):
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
    sc.render.resolution_x = 2000
    sc.render.resolution_y = int(2000 * (rows * 1.16) / (cols * 0.62))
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
    manifest = {"height": EXPORT_HEIGHT, "front": "-Y(Blender) = +Z(glTF)", "joints": {}, "root": [c * EXPORT_HEIGHT for c in ROOT_POS], "parts": []}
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


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    if "--preview" in args:
        path = os.path.abspath(args[args.index("--preview") + 1])
        yaws = [0, 28, -28, 0, 155] if "--turn" not in args else [180, 90, -90, 150, -150]
        render_preview(path, SAMPLES, yaws)
    elif "--out" in args:
        export_kit(os.path.abspath(args[args.index("--out") + 1]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
