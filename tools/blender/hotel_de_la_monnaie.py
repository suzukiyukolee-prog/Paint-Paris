"""
파리 조폐국 (슬롯 id: Hotel_de_la_Monnaie) 을 코드로 짓기.
실행:  python tools/blender/hotel_de_la_monnaie.py [--render 폴더] [--views quay,close,rear] [--nobake]
결과:  assets/landmarks/Hotel_de_la_Monnaie.glb

배치: 강변을 따라 긴 신고전주의 궁. 가운데 돌출부에 아치 다섯, 이오니아 기둥 여섯, 다락층 앞 조각상 여섯. 뒤로 안뜰들.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, ball, box, column, cone, extrude, lbox, prism, pyramid, ring, strip, wf
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- 이 스크립트 전용 도우미
IDM = Matrix.Identity(4)  # (u, v, w) = (x, y, z): 바닥 다각형을 위로 밀어 올릴 때 씀


def slab(p, poly, z0, z1, col, bev=0.0):
    """볼록 바닥 다각형(x, y)을 z0~z1 로 세운 덩어리."""
    extrude(p, IDM, poly, z0, z1, col, bev=bev)


def _ccw(poly):
    return list(poly) if kit._area(poly) > 0 else list(poly)[::-1]


def sides(poly, z=0.0):
    """다각형의 변마다 (벽 틀, 길이). 바깥이 -w."""
    q = _ccw(poly)[::-1]
    for i in range(len(q)):
        a, b = q[i], q[(i + 1) % len(q)]
        yield wf(a, b, z), math.dist(a, b)


def wfo(a, b, toward, z=0.0):
    """a-b 변의 벽 틀. toward 점이 있는 쪽이 바깥."""
    left = (b[0] - a[0]) * (toward[1] - a[1]) - (b[1] - a[1]) * (toward[0] - a[0]) > 0
    return wf(a, b, z) if left else wf(b, a, z)


def inset(poly, d):
    """볼록 다각형을 안쪽으로 d 만큼 줄인 것 (d < 0 이면 키움). 반시계 방향으로 돌려줌."""
    q = _ccw(poly)
    n = len(q)
    lines = []
    for i in range(n):
        a, b = q[i], q[(i + 1) % n]
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        lines.append(((a[0] - uy * d, a[1] + ux * d), (ux, uy)))
    out = []
    for i in range(n):
        (p0, d0), (p1, d1) = lines[i - 1], lines[i]
        den = d0[0] * d1[1] - d0[1] * d1[0]
        if abs(den) < 1e-6:
            out.append(p1)
            continue
        t = ((p1[0] - p0[0]) * d1[1] - (p1[1] - p0[1]) * d1[0]) / den
        out.append((p0[0] + d0[0] * t, p0[1] + d0[1] * t))
    return out


def roof(p, poly, z0, z1, ins, col="roof", over=0.3, top=None):
    """볼록 다각형 위의 모임지붕(위가 평평한 뿔대). ins = 꼭대기가 안으로 들어간 거리."""
    q = inset(poly, -over) if over else _ccw(poly)
    t = inset(q, ins)
    n = len(q)
    for i in range(n):
        j = (i + 1) % n
        p.face([(*q[i], z0), (*q[j], z0), (*t[j], z1), (*t[i], z1)], col)
    p.face([(*v, z1) for v in t], top or col)
    p.face([(*v, z0) for v in reversed(q)], col)


def upface(p, pts, col):
    """법선이 위를 보도록 방향을 맞춘 면."""
    pts = [Vector(q) for q in pts]
    n = Vector((0, 0, 0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    p.face(pts, col, flip=n.z < 0)


def rwin(p, M, uc, v0, W, H, fw=0.25, sill=True, bars=True, glass="glass", frame="trim", cheap=False):
    """네모 창: 유리판 + 돌 테두리 + 창턱 + 흰 창살. cheap = 뒤쪽 벽용(유리판 + 테두리 판 하나)."""
    if cheap:
        lbox(p, M, uc - W / 2, uc + W / 2, v0, v0 + H, -0.2, 0.2, glass)
        lbox(p, M, uc - W / 2 - fw, uc + W / 2 + fw, v0 - fw, v0 + H + fw, -0.13, 0.2, frame)
        return
    lbox(p, M, uc - W / 2, uc + W / 2, v0, v0 + H, -0.03, 0.3, glass)
    lbox(p, M, uc - W / 2 - fw, uc + W / 2 + fw, v0 + H, v0 + H + fw, -0.28, 0.15, frame)
    for s in (-1, 1):
        lbox(p, M, uc + s * (W / 2 + fw / 2) - fw / 2, uc + s * (W / 2 + fw / 2) + fw / 2, v0, v0 + H, -0.2, 0.15, frame)
    if sill:
        lbox(p, M, uc - W / 2 - fw - 0.12, uc + W / 2 + fw + 0.12, v0 - 0.3, v0, -0.4, 0.15, frame)
    if False:  # 창살은 받은 창 그림에 들어 있음
        lbox(p, M, uc - 0.06, uc + 0.06, v0, v0 + H, -0.1, 0.1, "white")
        lbox(p, M, uc - W / 2, uc + W / 2, v0 + H * 0.62, v0 + H * 0.62 + 0.12, -0.1, 0.1, "white")


def awin(p, M, uc, v0, W, top, fw=0.3, n=6, glass="glass", frame="trim", key=True, bars=False):
    """반원 아치 창: 유리판 + 아치 테두리 + 쐐기돌."""
    hs = top - W / 2
    a = arch(W, v0, hs, W / 2, n, uc)
    extrude(p, M, a, -0.03, 0.3, glass)
    strip(p, M, a, arch(W + 2 * fw, v0, hs, W / 2 + fw, n, uc), -0.25, 0.15, frame)
    if key:
        lbox(p, M, uc - 0.28, uc + 0.28, top - 0.1, top + fw + 0.3, -0.38, 0.15, frame, bev=0.06)
    if False:  # 창살은 받은 창 그림에 들어 있음
        lbox(p, M, uc - 0.06, uc + 0.06, v0, top, -0.1, 0.1, "white")
        lbox(p, M, uc - W / 2, uc + W / 2, hs - 0.06, hs + 0.06, -0.1, 0.1, "white")


def balus(p, M, u0, u1, v, h=1.0, step=1.0, col="trim", w0=-0.1, w1=0.25, rings=True):
    """난간: 아래 띠 + 고리 줄(또는 작은 기둥) + 손잡이 띠."""
    lbox(p, M, u0, u1, v, v + 0.18, w0 - 0.05, w1 + 0.05, col)
    lbox(p, M, u0, u1, v + h - 0.22, v + h, w0 - 0.1, w1 + 0.1, col, bev=0.07)
    n = max(1, int((u1 - u0) / step))
    r = (h - 0.4) / 2
    for i in range(n):
        u = u0 + (i + 0.5) * (u1 - u0) / n
        if rings:
            ring(p, M, u, v + 0.18 + r, r * 0.5, r, w0 + 0.04, w1 - 0.04, col, 6)
        else:
            lbox(p, M, u - 0.13, u + 0.13, v + 0.18, v + h - 0.22, w0 + 0.03, w1 - 0.03, col)


def statue(p, x, y, z, h=2.2, col="white"):
    """조각상을 단순한 둥근 덩어리로: 옷자락 + 어깨 + 머리."""
    r = h * 0.2
    prism(p, x, y, z, z + h * 0.62, r * 1.15, col, 6, r1=r * 0.78)
    prism(p, x, y, z + h * 0.62, z + h * 0.8, r * 0.98, col, 6, r1=r * 0.55)
    ball(p, x, y, z + h * 0.9, r * 0.62, col, 6, 3)


def urn(p, x, y, z, s=1.0, col="trim"):
    """돌 항아리 장식."""
    prism(p, x, y, z, z + 0.4 * s, 0.3 * s, col, 6, r1=0.15 * s)
    ball(p, x, y, z + 0.78 * s, 0.42 * s, col, 6, 4)
    ball(p, x, y, z + 1.25 * s, 0.16 * s, col, 6, 3)


def lathe(p, cx, cy, prof, col, n=24, a0=0.0, cap=True):
    """회전체: prof = [(반지름, 높이)...] 아래에서 위로."""
    prev = None
    for r, z in prof:
        cur = [Vector((cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n), z)) for i in range(n)]
        if prev:
            for i in range(n):
                j = (i + 1) % n
                p.face([prev[i], prev[j], cur[j], cur[i]], col)
        prev = cur
    if cap:
        p.face(prev, col)


def facade(p, M, L, H, floors, bay=4.0, margin=1.0, plinth=True, cornice=True, bands=(), pil=0.0, detail=True, corbels=True, u0=0.0):
    """벽 한 면 꾸미기: 층마다 창 줄, 기단, 층 띠, 처마 띠와 받침돌, 붙임기둥.
    floors = [("a" 아치 | "r" 네모, 바닥 높이, 폭, 높이)...]. 돌려주는 값 (칸 수, 칸 폭)."""
    n = max(1, int(round((L - 2 * margin) / bay)))
    b = (L - 2 * margin) / n
    for i in range(n):
        uc = u0 + margin + (i + 0.5) * b
        for kind, v0, W, Hh in floors:
            if kind == "a":
                awin(p, M, uc, v0, W, v0 + Hh, bars=detail, n=6 if detail else 4, key=detail)
            else:
                rwin(p, M, uc, v0, W, Hh, bars=detail, cheap=not detail)
    if plinth:
        lbox(p, M, u0, u0 + L, 0, 0.7, -0.25, 0.2, "shade", bev=0.12)
    for v in bands:
        lbox(p, M, u0, u0 + L, v, v + 0.35, -0.22, 0.2, "trim", bev=0.08 if detail else 0.0)
    if cornice:
        lbox(p, M, u0 - 0.3, u0 + L + 0.3, H - 0.6, H, -0.5, 0.2, "trim", bev=0.12)
        if corbels and detail:
            for k in range(int((L - 0.4) / 1.3)):
                lbox(p, M, u0 + 0.45 + k * 1.3, u0 + 0.9 + k * 1.3, H - 1.05, H - 0.6, -0.38, 0.1, "trim")
    if pil:
        for i in range(n + 1):
            u = u0 + margin + i * b
            lbox(p, M, u - pil / 2, u + pil / 2, 0.7, H - 1.05, -0.3, 0.1, "trim", bev=0.08)
            lbox(p, M, u - pil / 2 - 0.12, u + pil / 2 + 0.12, H - 1.6, H - 1.05, -0.42, 0.1, "trim", bev=0.08)
    return n, b


def block(p, pr, poly, H, floors, rh=3.0, ins=3.0, rcol="roof", **kw):
    """한 동: 몸통 + 모든 변에 창 + 모임지붕."""
    slab(p, poly, 0, H, "stone")
    for M, L in sides(poly):
        facade(p, M, L, H, floors, **kw)
    if rh:
        roof(pr, poly, H, H + rh, ins, rcol)


def place(parts, origin, t):
    """지은 좌표(a, b)를 슬롯 좌표로 옮김: 슬롯 = origin + a * t + b * (-t.y, t.x)."""
    for p in parts.values():
        for v in p.verts:
            a, b = v.x, v.y
            v.x = origin[0] + a * t[0] - b * t[1]
            v.y = origin[1] + a * t[1] + b * t[0]


def l2s(origin, t, a, b, z):
    return (origin[0] + a * t[0] - b * t[1], origin[1] + a * t[1] + b * t[0], z)

ID = "Hotel_de_la_Monnaie"
# 지은 좌표: a = 강변 정면을 따라, b = 건물 안쪽. 정면은 -b(센 강, 콩티 강변길)를 봄.
# 슬롯 좌표에서는 정면이 +Y 쪽(약 5도 기울어짐)이라, 다 지은 뒤 place() 로 돌려 놓는다. 윤곽은 kit_data.rings(ID).
ORIGIN = (-2.35, 57.2)  # 가운데 돌출부 앞 벽 가운데 (슬롯 좌표)
T = (-0.9964, -0.0843)

FD = 15.7  # 강변 동 깊이
H = 19.5  # 처마 높이
HA = 23.6  # 가운데 다락층 꼭대기
CW = 12.5  # 가운데 돌출부 반폭
COLS_A = (-11.5, -6.9, -2.3, 2.3, 6.9, 11.5)
FLOORS = [("a", 1.2, 2.1, 4.4), ("r", 8.0, 1.9, 4.2), ("r", 14.3, 1.7, 2.2)]
OUT = (0, -500)


def centre(p):
    slab(p, [(-CW, -1.0), (CW, -1.0), (CW, FD), (-CW, FD)], 0, HA, "stone")
    box(p, -13.6, 13.6, -3.3, -1.0, 0, 0.35, "shade", bev=0.1)  # 계단
    box(p, -12.7, 12.7, -2.3, -1.0, 0, 7.0, "stone", bev=0.15)  # 아치 다섯이 뚫린 1층 받침
    box(p, -12.9, 12.9, -2.5, -1.0, 6.5, 7.0, "trim", bev=0.12)
    Mp = wfo((-12.7, -2.3), (12.7, -2.3), OUT)
    Mw = wfo((-CW, -1.0), (CW, -1.0), OUT)
    for k in range(5):
        uc = 12.7 + (k - 2) * 4.6
        a = arch(3.0, 0.35, 4.1, 1.5, 7, uc)
        extrude(p, Mp, a, -0.03, 0.4, "pink" if k == 2 else "glass")
        strip(p, Mp, a, arch(3.7, 0.35, 4.1, 1.85, 7, uc), -0.25, 0.3, "trim")
        lbox(p, Mp, uc - 0.32, uc + 0.32, 5.5, 6.3, -0.4, 0.2, "trim", bev=0.07)
        if k == 2:
            lbox(p, Mp, uc - 0.05, uc + 0.05, 0.35, 5.5, -0.1, 0.1, "dark")
            for s in (-1, 1):
                lbox(p, Mp, uc + s * 0.75 - 0.5, uc + s * 0.75 + 0.5, 1.0, 3.6, -0.12, 0.1, "pink", bev=0.05)
                ball(p, s * 0.3, -2.42, 2.4, 0.15, "gold", 6, 3)
        else:
            lbox(p, Mp, uc - 0.07, uc + 0.07, 0.35, 5.6, -0.12, 0.1, "white")
            lbox(p, Mp, uc - 1.5, uc + 1.5, 4.0, 4.16, -0.12, 0.1, "white")
            lbox(p, Mp, uc - 1.5, uc + 1.5, 0.35, 1.3, -0.14, 0.1, "trim", bev=0.06)
        uw = CW + (k - 2) * 4.6
        rwin(p, Mw, uw, 8.2, 2.0, 4.6)
        lbox(p, Mw, uw - 1.5, uw + 1.5, 13.2, 13.5, -0.4, 0.1, "trim", bev=0.06)
        rwin(p, Mw, uw, 14.5, 1.8, 2.0, sill=False)
    for a in COLS_A:  # 이오니아 기둥 여섯 + 다락층 앞 조각상 여섯
        column(p, a, -1.7, 7.0, 17.2, 0.68, n=10)
        for s in (-1, 1):
            ball(p, a + s * 0.78, -1.75, 16.75, 0.36, "trim", 6, 3)
        box(p, a - 0.65, a + 0.65, -2.35, -1.1, 19.4, 20.1, "trim", bev=0.1)
        statue(p, a, -1.72, 20.1, 2.7, "white")
    box(p, -12.7, 12.7, -2.4, -1.0, 17.2, 19.0, "trim", bev=0.14)  # 엔타블러처
    box(p, -13.0, 13.0, -2.8, -1.0, 19.0, 19.5, "trim", bev=0.12)
    for k in range(18):
        lbox(p, Mp, 0.6 + k * 1.42, 1.1 + k * 1.42, 18.5, 19.0, -0.35, 0.1, "trim")
    for k in range(5):  # 다락층 판
        uw = CW + (k - 2) * 4.6
        lbox(p, Mw, uw - 1.45, uw + 1.45, 20.3, 22.5, -0.12, 0.1, "trim", bev=0.08)
    lbox(p, Mw, -0.3, 2 * CW + 0.3, HA - 0.6, HA, -0.5, 0.2, "trim", bev=0.12)
    for sx in (-1, 1):  # 돌출부 옆면과 안뜰 쪽
        Ms = wfo((sx * CW, -1.0), (sx * CW, 0.0), (sx * 500, 0))
        lbox(p, Ms, 0, 1.0, HA - 0.6, HA, -0.5, 0.2, "trim", bev=0.12)
        Mu = wfo((sx * CW, 0.0), (sx * CW, FD), (sx * 500, 0), z=H)
        lbox(p, Mu, -1.0, FD, HA - H - 0.6, HA - H, -0.5, 0.2, "trim", bev=0.12)
    Mb = wfo((-CW, FD), (CW, FD), (0, 500))
    facade(p, Mb, 2 * CW, HA, [("a", 0.6, 3.0, 5.2), ("r", 8.2, 2.0, 4.6), ("r", 14.5, 1.8, 2.0)], bay=4.6, margin=1.0, bands=(6.6,))
    for k in (-1, 0, 1):
        extrude(p, Mb, arch(2.4, 0.3, 3.9, 1.2, 5, CW + k * 4.6 * 1.0), -0.06, 0.3, "dark")


def front_side(p, s):
    a0, a1 = (CW, 56.9) if s > 0 else (-57.0, -CW)
    e1 = 56.5 if s > 0 else -54.3  # 끝 벽이 조금 비스듬함
    poly = [(a0, 0), (a1, 0), (e1, FD), (a0, FD)] if s > 0 else [(a1, 0), (a0, 0), (e1, FD), (a1, FD)]
    slab(p, poly, 0, H, "stone")
    lo, hi = min(a0, a1), max(a0, a1)
    M = wfo((lo, 0), (hi, 0), OUT)
    L = hi - lo
    n, b = facade(p, M, L, H, FLOORS, bay=4.0, margin=0.55, bands=(6.5, 13.3))
    for i in range(n):
        uc = 0.55 + (i + 0.5) * b
        lbox(p, M, uc - 1.45, uc + 1.45, 12.5, 12.8, -0.5, 0.1, "trim", bev=0.06)  # 2층 창 위 작은 처마
        lbox(p, M, uc - 1.3, uc + 1.3, 7.05, 7.7, -0.3, 0.1, "trim", bev=0.06)  # 창 아래 난간 판
    balus(p, M, 0.3, L - 0.3, H, 1.1, 1.05)
    for i in range(0, n + 1, 2):
        u = min(L - 0.4, max(0.4, 0.55 + i * b))
        lbox(p, M, u - 0.35, u + 0.35, H, H + 1.25, -0.2, 0.35, "trim", bev=0.08)
    ea, eb = (a1, 0), (e1, FD)
    Me = wfo(ea, eb, (s * 500, 0))
    facade(p, Me, math.dist(ea, eb), H, FLOORS, bay=4.0, margin=1.6, bands=(6.5, 13.3))
    balus(p, Me, 0.3, math.dist(ea, eb) - 0.3, H, 1.1, 1.05)
    c0, c1 = (min(a0, e1), FD), (max(a0, e1), FD)
    Mb = wfo(c0, c1, (0, 500))
    facade(p, Mb, c1[0] - c0[0], H, FLOORS, bay=4.4, margin=1.2, bands=(6.5,), detail=False, corbels=False)


def hall(p, pr):
    """가운데 안뜰 끝의 주조실: 기둥 넷과 삼각 박공."""
    Hh = 19.0
    slab(p, [(-10, 56.0), (10, 56.0), (10, 68.0), (-10, 68.0)], 0, Hh, "stone", bev=0.2)
    M = wfo((-10, 56.0), (10, 56.0), OUT)
    for k, x in enumerate((-6.6, -2.2, 2.2, 6.6)):
        column(p, x, 54.9, 0.5, 13.0, 0.6, n=8)
    box(p, -8.2, 8.2, 54.0, 56.0, 0, 0.5, "shade", bev=0.1)
    box(p, -7.8, 7.8, 54.1, 56.1, 13.0, 14.6, "trim", bev=0.12)
    Mc = wf((0, 54.0), (-1, 54.0))
    extrude(p, Mc, [(-8.2, 14.6), (8.2, 14.6), (0, 18.0)], 0, 2.2, "trim")
    ring(p, Mc, 0, 15.9, 0.5, 0.85, -0.12, 0.1, "gold", 10)
    extrude(p, M, arch(2.8, 0.5, 5.2, 1.4, 6, 10.0), -0.05, 0.3, "pink")
    strip(p, M, arch(2.8, 0.5, 5.2, 1.4, 6, 10.0), arch(3.4, 0.5, 5.2, 1.7, 6, 10.0), -0.25, 0.15, "trim")
    for s in (-1, 1):
        rwin(p, M, 10.0 + s * 4.4, 2.0, 1.6, 3.6)
        rwin(p, M, 10.0 + s * 4.4, 8.0, 1.6, 3.4)
        rwin(p, M, 10.0 + s * 7.9, 8.0, 1.5, 3.4, bars=False)
    rwin(p, M, 10.0, 8.6, 2.0, 3.0)
    for Ms, L in sides([(-10, 56.0), (10, 56.0), (10, 68.0), (-10, 68.0)]):
        lbox(p, Ms, -0.2, L + 0.2, Hh - 0.6, Hh, -0.45, 0.2, "trim", bev=0.12)
    roof(pr, [(-10, 56.0), (10, 56.0), (10, 68.0), (-10, 68.0)], Hh, Hh + 3.2, 5.0, "zinc")


def courts(p, p2, pr):
    Hc = 17.0
    fl = [("r", 1.4, 1.8, 3.6), ("r", 7.4, 1.8, 3.6), ("r", 12.6, 1.6, 1.8)]
    kw = dict(bay=4.4, margin=1.4, bands=(6.2,), detail=False, rcol="zinc")
    block(p, pr, [(47.0, 15.0), (56.4, 15.0), (57.8, 52.6), (47.0, 60.0)], Hc, fl, 3.0, 3.8, **kw)
    block(p, pr, [(15.0, 15.0), (23.5, 15.0), (23.5, 60.0), (15.0, 60.0)], Hc, fl, 3.0, 3.6, **kw)
    block(p, pr, [(-23.6, 15.0), (-15.0, 15.0), (-15.0, 67.0), (-26.8, 67.0), (-26.9, 43.9)], Hc, fl, 3.0, 3.6, **kw)
    block(p, pr, [(-15.5, 58.0), (47.5, 58.0), (47.5, 67.5), (-15.5, 67.5)], Hc, fl, 3.0, 4.0, **kw)
    kw["bay"] = 4.6
    block(p2, pr, [(49.2, 81.4), (-5.9, 117.8), (-14.8, 101.6), (39.1, 66.1)], Hc, fl, 3.6, 7.0, **kw)
    block(p2, pr, [(-22.0, 67.0), (-22.0, 101.0), (-40.0, 99.3), (-33.0, 67.5)], Hc - 1.0, fl, 3.0, 4.6, **kw)
    block(p2, pr, [(-40.0, 99.0), (-31.0, 98.0), (-34.1, 114.5), (-37.3, 115.2)], Hc - 4.0, fl[:2], 2.0, 1.4, **kw)
    # 안뜰 바닥
    box(p, -15.0, 15.0, 15.0, 58.0, 0, 0.12, "shade")
    box(p, 23.5, 47.0, 15.0, 58.0, 0, 0.12, "shade")
    slab(p2, [(-22.0, 67.5), (39.0, 67.5), (-14.0, 101.0), (-22.0, 101.0)], 0, 0.12, "shade")


def roofs(pr):
    roof(pr, [(-56.0, 1.0), (56.0, 1.0), (55.6, FD - 0.6), (-53.8, FD - 0.6)], H + 0.1, H + 3.3, 5.6, "zinc", over=0.0)
    roof(pr, [(-CW, -1.0), (CW, -1.0), (CW, FD), (-CW, FD)], HA, HA + 2.4, 6.0, "zinc", over=-0.5)
    for a in (-40.0, -24.0, 24.0, 40.0):  # 굴뚝
        box(pr, a - 1.2, a + 1.2, 7.0, 8.4, H + 2.0, H + 5.6, "stone", bev=0.12)
        box(pr, a - 1.35, a + 1.35, 6.85, 8.55, H + 5.2, H + 5.7, "trim", bev=0.1)


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Centre", "FrontA", "FrontB", "Courts", "Rear", "Roofs")}
    centre(parts["Centre"])
    front_side(parts["FrontA"], 1)
    front_side(parts["FrontB"], -1)
    hall(parts["Centre"], parts["Roofs"])
    courts(parts["Courts"], parts["Rear"], parts["Roofs"])
    roofs(parts["Roofs"])
    place(parts, ORIGIN, T)
    v = lambda a, b, z: l2s(ORIGIN, T, a, b, z)
    views = {
        "quay": (v(55, -150, 60), v(0, 35, 6), 36),
        "close": (v(24, -44, 13), v(0, 0, 12), 35),
        "rear": (v(-110, 210, 110), v(5, 55, 2), 36),
    }
    kit.finish(parts, ID, views=views)


main()
