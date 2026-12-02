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
    "zinc": ("#9DB0C4", "#71869B"),  # 파리 아연 지붕 (회청색)
    "lead": ("#A3AEBD", "#7C8798"),  # 납판 돔
    "green": ("#3C8062", "#22503C"),  # 칠한 주철
    "white": ("#FAFAF5", "#D9DCE2"),
    "red": ("#EE4B43", "#C4302B"),
    "blue": ("#3E7BE0", "#2A57B0"),
    "brick": ("#D9785A", "#B5553D"),  # 붉은 벽돌
    # 아래는 그림이 있으면 그림으로, 없으면 이 색으로 칠해지는 장식용 색
    "stained": ("#3F63D8", "#2A3FA0"),  # 고딕 스테인드글라스
    "curtain": ("#4CC9D6", "#2596AD"),  # 현대식 유리벽
    "floral": ("#F6A63C", "#E07F22"),  # 아르누보 꽃무늬 판
    "gilt": ("#FFCE45", "#F2A51C"),  # 아르데코 금색 모자이크
    "pave": ("#D9D2C2", "#BFB7A6"),  # 안뜰 바닥
    "frieze": ("#FFF0CC", "#EBCB8E"),  # 돋을새김 띠 (band 로 붙임)
    "statues": ("#FFF0CC", "#EBCB8E"),  # 조각상 줄 (band 로 붙임)
    "rose_window": ("#3CC0CF", "#1E8FA8"),  # 아래 넷은 decal / disc 로 붙이는 한 장짜리 장식
    "clock": ("#3E7BE0", "#2A57B0"),
    "window": ("#3CC0CF", "#1E8FA8"),
    "big_door": ("#F4507F", "#D62A62"),
    "awning": ("#F4507F", "#D62A62"),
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
        self.faces = []  # (인덱스 튜플, 색 번호, 모서리 둥글림 반지름, 직접 준 그림 좌표 또는 None)

    def face(self, pts, col, flip=False, bev=0.0, uv=None):
        base = len(self.verts)
        pts = list(pts)
        if flip:
            pts.reverse()
            uv = list(reversed(uv)) if uv else None
        self.verts.extend(Vector(p) for p in pts)
        self.faces.append((tuple(range(base, base + len(pts))), COLS.index(col), bev, uv))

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


def extrude(part, M, poly, w0, w1, col, cap_col=None, bev=0.0):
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
    part.face(reversed(f), cap_col or col, bev=bev)
    part.face(b, col, bev=bev)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        part.face([f[i], f[j], b[j], b[i]], col, bev=bev)


def lbox(part, M, u0, u1, v0, v1, w0, w1, col, bev=0.0, auto=True):
    extrude(part, M, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], w0, w1, col, bev=bev)
    if auto:
        _ornament(part, M, min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), min(w0, w1), col)


def _ornament(part, M, u0, u1, v0, v1, w, col):
    """받은 장식 그림을 맞는 자리에 자동으로 붙임: 창 모양 유리 → window, 문 모양 분홍 → big_door, 긴 몰딩 띠 → frieze."""
    W, H = u1 - u0, v1 - v0
    if W <= 0 or H <= 0:
        return
    if col == "glass" and 0.7 <= W <= 2.8 and 1.25 <= H / W <= 2.7 and H <= 7.5:
        decal(part, M, u0, u1, v0, v1, w - 0.045, "window")
    elif col == "pink" and 1.0 <= W <= 5.0 and 1.1 <= H / W <= 2.8 and H >= 2.2:
        decal(part, M, u0, u1, v0, v1, w - 0.045, "big_door")
    elif col == "trim" and W >= 8.0 and 0.7 <= H <= 1.6:
        band(part, M, u0, u1, v0, v1, w - 0.045, "frieze")


I4 = wf((0, 0), (1, 0))  # u = +X, v = +Z, w = -Y


def box(part, x0, x1, y0, y1, z0, z1, col, bev=0.0):
    lbox(part, I4, x0, x1, z0, z1, -y1, -y0, col, bev, auto=False)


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


def decal(part, M, u0, u1, v0, v1, w, name):
    """한 장짜리 장식 그림(window, big_door, clock, awning ...)을 벽의 네모 자리에 꽉 채워 붙인다. w = 벽에서 튀어나온 정도(음수)."""
    P = [M @ Vector(p) for p in ((u0, v0, w), (u1, v0, w), (u1, v1, w), (u0, v1, w))]
    # 벽 틀에서 u 는 바깥에서 볼 때 왼쪽으로 가므로 그림이 뒤집히지 않게 좌우를 바꿔 줌
    part.face(reversed(P), name, uv=[(1, 1), (0, 1), (0, 0), (1, 0)])


def band(part, M, u0, u1, v0, v1, w, name, aspect=2.0):
    """가로로 이어지는 띠 그림(frieze, statues)을 붙인다. 그림은 가로:세로 = aspect, 띠 높이에 맞춰 가로로 반복."""
    n = max(1, round((u1 - u0) / ((v1 - v0) * aspect)))
    P = [M @ Vector(p) for p in ((u0, v0, w), (u1, v0, w), (u1, v1, w), (u0, v1, w))]
    part.face(reversed(P), name, uv=[(n, 1), (0, 1), (0, 0), (n, 0)])


def disc(part, M, uc, vc, r, w, name, n=32):
    """둥근 장식 그림(rose_window, clock)을 원판에 붙인다."""
    pts, uvs = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append(M @ Vector((uc + r * math.cos(a), vc + r * math.sin(a), w)))
        uvs.append((0.5 - 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    part.face(reversed(pts), name, uv=list(reversed(uvs)))


def arch(W, v0, hs, R=None, n=8, uc=0.0, jamb=True):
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


def window(part, M, uc, v0, W, hs, R=None, fw=0.3, glass="glass", frame="trim", tracery=True, n=8, sill=True):
    """첨두창: 유리판 + 두 겹 돌 테두리 + 창살 둘과 동그란 장식."""
    R = R or W
    extrude(part, M, arch(W, v0, hs, R, n, uc), -0.02, 0.3, glass)
    strip(part, M, arch(W, v0, hs, R, n, uc), arch(W + 2 * fw, v0, hs, R + fw, n, uc), -0.3, 0.15, frame)
    strip(part, M, arch(W - 0.24, v0, hs, R - 0.12, n, uc), arch(W, v0, hs, R, n, uc), -0.14, 0.15, frame)
    if sill:
        lbox(part, M, uc - W / 2 - fw - 0.15, uc + W / 2 + fw + 0.15, v0 - 0.4, v0, -0.5, 0.15, frame, bev=0.1)
    if tracery:
        top = arch_top(W, hs, R)
        r = W * 0.21
        vc = hs + (top - hs) * 0.34
        lbox(part, M, uc - 0.09, uc + 0.09, v0, vc - r, -0.16, 0.1, frame)
        ring(part, M, uc, vc, r * 0.55, r, -0.16, 0.1, frame, 10)
        for s in (-1, 1):  # 아래쪽 작은 아치 둘
            sw = W / 2 - 0.2
            a_in = arch(sw - 0.2, hs - 0.5, hs - 0.5, sw - 0.2, 4, uc + s * W / 4, jamb=False)
            a_out = arch(sw, hs - 0.5, hs - 0.5, sw, 4, uc + s * W / 4, jamb=False)
            strip(part, M, a_in, a_out, -0.14, 0.1, frame)


def pyramid(part, cx, cy, z0, half, h, col, n=4, a0=math.pi / 4):
    r = half / math.cos(math.pi / n)
    base = [Vector((cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n), z0)) for i in range(n)]
    apex = Vector((cx, cy, z0 + h))
    for i in range(n):
        part.face([base[i], base[(i + 1) % n], apex], col)
    part.face(reversed(base), col)


def cone(part, cx, cy, z0, r, h, col, n=8):
    """둥근 뿔 (매끈하게 보이도록 8각 이상)."""
    pyramid(part, cx, cy, z0, r * math.cos(math.pi / n), h, col, n, a0=math.pi / n)


def prism(part, cx, cy, z0, z1, r0, col, n=8, r1=None, a0=None, bev=0.0):
    """n각 기둥(위아래 반지름을 다르게 줄 수 있음). 8각 이상이면 둥근 기둥으로 보임."""
    r1 = r0 if r1 is None else r1
    a0 = math.pi / n if a0 is None else a0
    lo = [Vector((cx + r0 * math.cos(a0 + 2 * math.pi * i / n), cy + r0 * math.sin(a0 + 2 * math.pi * i / n), z0)) for i in range(n)]
    hi = [Vector((cx + r1 * math.cos(a0 + 2 * math.pi * i / n), cy + r1 * math.sin(a0 + 2 * math.pi * i / n), z1)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        part.face([lo[i], lo[j], hi[j], hi[i]], col, bev=bev)
    part.face(hi, col, bev=bev)
    part.face(reversed(lo), col, bev=bev)


def ball(part, cx, cy, cz, r, col, n=8, rings=4):
    """작은 공 (꼭대기 구슬, 잎 장식)."""
    prev = None
    for k in range(rings + 1):
        phi = -math.pi / 2 + math.pi * k / rings
        rr, z = r * math.cos(phi), cz + r * math.sin(phi)
        cur = [Vector((cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n), z)) for i in range(n)]
        if prev:
            for i in range(n):
                j = (i + 1) % n
                if k == 1:
                    part.face([prev[0], cur[j], cur[i]], col)
                elif k == rings:
                    part.face([prev[i], prev[j], cur[0]], col)
                else:
                    part.face([prev[i], prev[j], cur[j], cur[i]], col)
        prev = cur


def column(part, cx, cy, z0, z1, r, col="trim", n=8):
    """둥근 기둥: 받침 + 몸통 + 머리."""
    prism(part, cx, cy, z0, z0 + r * 0.9, r * 1.45, col, n, r1=r * 1.1)
    prism(part, cx, cy, z0 + r * 0.9, z1 - r * 1.2, r, col, n)
    prism(part, cx, cy, z1 - r * 1.2, z1, r * 1.05, col, n, r1=r * 1.6)


def pinnacle(part, cx, cy, z0, s, shaft, spire, col="trim", ball_top=True, round_=False):
    """작은 첨탑: 기둥 + 모자 + 둥근 뿔 지붕 + 꼭대기 구슬."""
    if round_:
        prism(part, cx, cy, z0, z0 + shaft, s / 2, col, 8)
        prism(part, cx, cy, z0 + shaft, z0 + shaft + s * 0.3, s * 0.68, col, 8)
    else:
        box(part, cx - s / 2, cx + s / 2, cy - s / 2, cy + s / 2, z0, z0 + shaft, col, bev=s * 0.12)
        c = s * 0.68
        box(part, cx - c, cx + c, cy - c, cy + c, z0 + shaft, z0 + shaft + s * 0.3, col, bev=s * 0.08)
    cone(part, cx, cy, z0 + shaft + s * 0.3, s * 0.56, spire, col)
    if ball_top:
        ball(part, cx, cy, z0 + shaft + s * 0.3 + spire * 0.93, s * 0.3, col, 6, 3)


def cross(part, cx, cy, z0, h, col="gold", along="y"):
    """꼭대기 십자가: 둥근 받침, 끝마다 구슬."""
    t = h * 0.1
    prism(part, cx, cy, z0, z0 + h * 0.14, t * 2.6, col, 8, r1=t * 1.5)
    box(part, cx - t, cx + t, cy - t, cy + t, z0, z0 + h * 0.95, col, bev=t * 0.4)
    arm = h * 0.3
    za = z0 + h * 0.62
    ball(part, cx, cy, z0 + h * 0.97, t * 1.5, col, 6, 3)
    if along == "y":
        box(part, cx - t * 0.9, cx + t * 0.9, cy - arm, cy + arm, za - t * 0.9, za + t * 0.9, col, bev=t * 0.35)
        for s in (-1, 1):
            ball(part, cx, cy + s * arm, za, t * 1.5, col, 6, 3)
    else:
        box(part, cx - arm, cx + arm, cy - t * 0.9, cy + t * 0.9, za - t * 0.9, za + t * 0.9, col, bev=t * 0.35)
        for s in (-1, 1):
            ball(part, cx + s * arm, cy, za, t * 1.5, col, 6, 3)


# ---------------------------------------------------------------- Blender 로 넘기기
import bmesh  # noqa: E402

SMOOTH_ANGLE = math.radians(46)  # 이보다 완만하게 꺾이는 모서리는 둥글게 보이도록 매끈하게 처리
BLOCK = {  # 색마다 줄눈 무늬: (가로 칸, 세로 칸, 줄 굵기, 줄 색을 얼마나 어둡게)
    "stone": (1.7, 0.85, 0.035, 0.84),
    "shade": (1.7, 0.85, 0.035, 0.86),
    "roof": (0.8, 0.55, 0.05, 0.8),
    "glass": (0.55, 0.8, 0.04, 0.72),
    "pink": (0.5, 30.0, 0.03, 0.8),
    "zinc": (0.6, 30.0, 0.04, 0.84),
    "lead": (0.7, 30.0, 0.05, 0.86),
    "green": (0.6, 0.6, 0.04, 0.8),
    "brick": (0.5, 0.2, 0.02, 0.82),
}
# GPT 로 뽑은 이어 붙는 무늬 그림이 assets/textures 에 있으면 임시 무늬 대신 그것을 씀: 색 → (파일, 그림 한 장이 덮는 m)
TEXTURES = {
    "stone": ("stone.png", 3.4),
    "shade": ("shade.png", 3.4),
    "gold": ("gold.png", 3.0),
    "white": ("white.png", 3.0),
    "dark": ("dark.png", 2.4),
    "red": ("red.png", 3.0),
    "blue": ("blue.png", 3.0),
    "roof": ("roof.png", 3.0),
    "zinc": ("zinc.png", 2.5),
    "lead": ("lead.png", 3.0),
    "glass": ("glass.png", 2.8),
    "pink": ("door.png", 1.6),
    "green": ("iron.png", 2.0),
    "trim": ("trim.png", 3.0),
    "stained": ("stained.png", 3.0),
    "curtain": ("curtain.png", 6.0),
    "floral": ("floral.png", 3.0),
    "gilt": ("gilt.png", 2.0),
    "pave": ("pave.png", 3.6),
    # 크기 None = 조각이 직접 준 좌표(0~1)를 그대로 씀
    "frieze": ("frieze.png", None),
    "statues": ("statues.png", None),
    "rose_window": ("rose_window.png", None),
    "clock": ("clock.png", None),
    "window": ("window.png", None),
    "big_door": ("big_door.png", None),
    "awning": ("awning.png", 4.0),
}
TEX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "textures"))


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _material(name):
    """색 하나의 재질: 높이에 따른 그라데이션 × 줄눈 무늬. 구울 때만 쓰고, 결과물에는 구운 그림이 들어간다."""
    top, bot = (_hex(c) for c in PALETTE[name])
    mat = bpy.data.materials.new("src_" + name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    rng = N.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0
    rng.inputs["From Max"].default_value = GRAD_TOP
    L.new(sep.outputs["Z"], rng.inputs["Value"])
    grad = N.new("ShaderNodeMix")
    grad.data_type = "RGBA"
    grad.inputs[6].default_value = (*[c**2.2 for c in bot], 1)
    grad.inputs[7].default_value = (*[c**2.2 for c in top], 1)
    L.new(rng.outputs["Result"], grad.inputs[0])
    color = grad.outputs[2]
    tex_file = os.path.join(TEX_DIR, TEXTURES[name][0]) if name in TEXTURES else None
    if tex_file and os.path.exists(tex_file):
        uv = N.new("ShaderNodeUVMap")
        uv.uv_map = "Detail"
        mp = N.new("ShaderNodeMapping")
        k = 1 / TEXTURES[name][1] if TEXTURES[name][1] else 1.0
        mp.inputs["Scale"].default_value = (k, k, k)
        L.new(uv.outputs["UV"], mp.inputs["Vector"])
        img = N.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(tex_file, check_existing=True)
        L.new(mp.outputs["Vector"], img.inputs["Vector"])
        color = img.outputs["Color"]  # 받은 그림 색 그대로 (그늘·그라데이션 없음)
    elif name in BLOCK:
        bw, bh, mortar, dark = BLOCK[name]
        uv = N.new("ShaderNodeUVMap")
        uv.uv_map = "Detail"
        brick = N.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 1
        brick.inputs["Brick Width"].default_value = bw
        brick.inputs["Row Height"].default_value = bh
        brick.inputs["Mortar Size"].default_value = mortar
        brick.inputs["Mortar Smooth"].default_value = 0.6
        brick.inputs["Bias"].default_value = 0
        brick.inputs["Color1"].default_value = (1, 1, 1, 1)
        brick.inputs["Color2"].default_value = (0.93, 0.93, 0.93, 1)
        brick.inputs["Mortar"].default_value = (dark, dark, dark, 1)
        L.new(uv.outputs["UV"], brick.inputs["Vector"])
        mul = N.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1
        L.new(color, mul.inputs[6])
        L.new(brick.outputs["Color"], mul.inputs[7])
        color = mul.outputs[2]
    L.new(color, bsdf.inputs["Base Color"])
    L.new(color, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 1
    bsdf.inputs["Specular IOR Level"].default_value = 0
    return mat


def _detail_uv(face):
    """줄눈 무늬용 좌표: 면이 놓인 평면 위에서 (가로, 위쪽) m 단위. 같은 벽면의 조각끼리 무늬가 이어진다."""
    n = face.normal
    if abs(n.z) > 0.9:
        ua, va = Vector((1, 0, 0)), Vector((0, 1, 0))
    else:
        ua = Vector((0, 0, 1)).cross(n).normalized()
        va = n.cross(ua)
    return ua, va


def build(parts, root_name):
    """Part 목록 → Blender 오브젝트들(빈 부모 아래). 모서리 둥글림과 매끈한 음영까지 처리."""
    mats = [_material(n) for n in COLS]
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)
    objs = []
    for p in parts:
        if not p.faces:
            continue
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in p.verts]
        bevl = bm.faces.layers.float.new("bev")
        fixed = bm.faces.layers.int.new("fixed_uv")
        duv = bm.loops.layers.uv.new("Detail")
        for idx, ci, bev, uv in p.faces:
            try:
                f = bm.faces.new([vs[i] for i in idx])
            except ValueError:
                continue
            f.material_index = ci
            f[bevl] = bev
            if uv:
                f[fixed] = 1
                for l, t in zip(f.loops, uv):
                    l[duv].uv = t
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.normal_update()
        # 둥글림: 표시된 조각의 꺾인 모서리만 한 번 깎고, 매끈한 음영으로 둥글게 보이게 함
        groups = {}
        for e in bm.edges:
            if len(e.link_faces) == 2:
                a, b = e.link_faces
                r = min(a[bevl], b[bevl])
                if r > 0 and e.calc_face_angle(0) > math.radians(40):
                    groups.setdefault(round(r, 3), []).append(e)
        for r, edges in groups.items():
            edges = [e for e in edges if e.is_valid]
            bmesh.ops.bevel(bm, geom=edges, offset=r, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bm.normal_update()
        for f in bm.faces:
            f.smooth = True
            if f[fixed]:
                continue
            ua, va = _detail_uv(f)
            for l in f.loops:
                l[duv].uv = (l.vert.co.dot(ua), l.vert.co.dot(va))
        me = bpy.data.meshes.new(p.name)
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(m)
        me.set_sharp_from_angle(angle=SMOOTH_ANGLE)
        ob = bpy.data.objects.new(p.name, me)
        ob.parent = root
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    return root, objs


def finish(parts, ident, views=None, bake_size=1024, slot_local=True):
    """건물 스크립트의 마무리: 짓기 → 삼각형 수 출력 → 굽기 → GLB 저장 → (요청 시) 확인용 렌더.
    명령줄:  --nobake (굽기 생략, 빠른 확인)   --render 폴더   --views front,back,west,close   --noexport"""
    import sys

    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    _, objs = build(list(parts.values()) if isinstance(parts, dict) else parts, ident)
    total = 0
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for ob in objs:
        t = tri_count(ob)
        total += t
        print(f"{ob.name:14s} {t:6d} tris" + ("   <-- 메시 하나 한도(약 2만) 근처, 나누세요" if t > 18000 else ""))
        for v in ob.data.vertices:
            for i in range(3):
                lo[i] = min(lo[i], v.co[i])
                hi[i] = max(hi[i], v.co[i])
    size = hi - lo
    print(f"total {total} tris, size {size.x:.1f} x {size.y:.1f} x {size.z:.1f} m")
    # 게임이 자리에 정확히 놓도록: 모델 테두리 상자의 X 크기와, 슬롯 가운데에서 본 상자 중심 위치(스터드)
    import json

    fit = {"sizeX": round(size.x * 3, 2), "sizeZ": round(size.y * 3, 2), "ox": round((lo.x + hi.x) / 2 * 3, 2) if slot_local else 0, "oz": round(-(lo.y + hi.y) / 2 * 3, 2) if slot_local else 0, "tris": total}
    os.makedirs(os.path.join(root_dir, "assets", "landmarks"), exist_ok=True)
    with open(os.path.join(root_dir, "assets", "landmarks", ident + ".fit.json"), "w") as fh:
        json.dump(fit, fh)
    if "--nobake" not in sys.argv:
        objs = assemble(objs)
        for ob in objs:
            t = tri_count(ob)
            if t > 18000:
                print(f"{ob.name:24s} {t:6d} tris   <-- 메시 하나 한도(약 2만) 근처")
        print(f"meshes {len(objs)}")
    if "--noexport" not in sys.argv and "--nobake" not in sys.argv:
        export_glb(os.path.join(root_dir, "assets", "landmarks", ident + ".glb"))
        export_fbx(os.path.join(root_dir, "assets", "landmarks", "fbx", ident + ".fbx"))
    if "--render" in sys.argv:
        d = sys.argv[sys.argv.index("--render") + 1]
        os.makedirs(d, exist_ok=True)
        c = (lo + hi) / 2
        c.z = hi.z * 0.42
        R = max(size.x, size.y, size.z * 1.3) * 0.5
        auto = {
            "front": ((c.x - 1.9 * R, c.y - 2.3 * R, c.z + 1.25 * R), tuple(c), 36),
            "back": ((c.x + 2.1 * R, c.y + 2.1 * R, c.z + 1.35 * R), tuple(c), 36),
            "west": ((c.x - 3.2 * R, c.y, c.z + 0.15 * R), tuple(c), 40),
            "south": ((c.x, c.y - 3.2 * R, c.z + 0.15 * R), tuple(c), 40),
            "top": ((c.x, c.y - 0.01, c.z + 3.4 * R), tuple(c), 40),
        }
        auto.update(views or {})
        only = sys.argv[sys.argv.index("--views") + 1].split(",") if "--views" in sys.argv else ["front", "back"]
        for name in only:
            pos, target, lens = auto[name]
            render(os.path.join(d, f"{ident}_{name}.png"), pos, target, lens=lens)
    return objs


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def bake(objs, size=1024, samples=4):
    """오브젝트마다 받은 무늬 그림들을 한 장으로 모아 붙인다 (그늘은 넣지 않음. 조명은 게임이 맡음)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    world = bpy.data.worlds.new("BakeWorld")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.72
    sc.world = world
    bs = sc.render.bake
    bs.use_pass_direct = bs.use_pass_indirect = bs.use_pass_diffuse = bs.use_pass_emit = True
    bs.use_pass_glossy = bs.use_pass_transmission = False
    bs.margin = 6
    src = [m for m in bpy.data.materials if m.name.startswith("src_")]
    imgs = {}
    for ob in objs:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        atlas = ob.data.uv_layers.new(name="Atlas")
        ob.data.uv_layers.active = atlas
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0015, area_weight=0.0, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        img = bpy.data.images.new(ob.name + "_tex", size, size, alpha=False)
        imgs[ob.name] = img
        for m in src:  # 굽는 대상 그림 지정 (선택된 이미지 노드)
            node = m.node_tree.nodes.get("BakeTarget") or m.node_tree.nodes.new("ShaderNodeTexImage")
            node.name = "BakeTarget"
            node.image = img
            m.node_tree.nodes.active = node
        bpy.ops.object.bake(type="EMIT", uv_layer="Atlas", margin=6)  # 그림 색만 옮김 (그늘 없음)
    for ob in objs:
        me = ob.data
        me.uv_layers.remove(me.uv_layers["Detail"])
        mat = bpy.data.materials.new(ob.name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tex = nt.nodes.new("ShaderNodeTexImage")
        imgs[ob.name].pack()
        tex.image = imgs[ob.name]
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.9
        me.materials.clear()
        me.materials.append(mat)
        for poly in me.polygons:
            poly.material_index = 0


def assemble(objs):
    """받은 무늬 그림을 그대로 붙인다: 메시를 그림(색)별로 나누고, 그림이 벽 크기에 맞게 반복되도록 좌표만 맞춤.
    굽지 않으므로 가까이서 봐도 그림이 선명하고, 같은 그림은 모든 건물이 함께 씀."""
    final = {}

    def mat_for(name):
        if name in final:
            return final[name]
        mat = bpy.data.materials.new("tex_" + name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.9
        tex_file = os.path.join(TEX_DIR, TEXTURES[name][0]) if name in TEXTURES else None
        if tex_file and os.path.exists(tex_file):
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(tex_file, check_existing=True)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            top, bot = (_hex(c) for c in PALETTE[name])
            bsdf.inputs["Base Color"].default_value = (*[((a + b) / 2) ** 2.2 for a, b in zip(top, bot)], 1)
        final[name] = mat
        return mat

    out = []
    for ob in objs:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        base = ob.name
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="MATERIAL")
        bpy.ops.object.mode_set(mode="OBJECT")
        for piece in list(bpy.context.selected_objects):
            me = piece.data
            if not me.polygons:
                bpy.data.objects.remove(piece)
                continue
            name = COLS[me.polygons[0].material_index] if len(me.materials) > 1 else me.materials[0].name[4:]
            src = me.materials[me.polygons[0].material_index]
            name = src.name[4:] if src and src.name.startswith("src_") else name
            k = 1 / TEXTURES[name][1] if name in TEXTURES and TEXTURES[name][1] else 1.0
            uv = me.uv_layers["Detail"]
            if k != 1.0:
                for d in uv.data:
                    d.uv = (d.uv[0] * k, d.uv[1] * k)
            uv.name = "UVMap"
            me.materials.clear()
            me.materials.append(mat_for(name))
            for poly in me.polygons:
                poly.material_index = 0
            piece.name = f"{base}_{name}"
            out.append(piece)
    return out


def export_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, use_selection=True, export_image_format="JPEG", export_jpeg_quality=88)


def export_fbx(path):
    """로블록스에 올릴 FBX (그림 포함)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)


def render(path, cam_pos, target, lens=40, res=(1500, 1000), samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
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
    sun.data.energy = 1.6
    sun.data.angle = math.radians(12)
    sun.rotation_euler = (Vector(target) - (Vector(cam_pos) + Vector((40, -30, 60)))).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    for m in bpy.data.materials:  # 굽기 전 재질은 스스로 빛나게 돼 있으므로, 확인용 그림에서는 끔
        if m.name.startswith("src_") and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Emission Strength"].default_value = 0
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for ob in (cam, sun):
        bpy.data.objects.remove(ob)
