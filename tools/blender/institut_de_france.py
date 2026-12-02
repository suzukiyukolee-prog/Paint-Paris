"""
프랑스 학사원 (슬롯 id: Institut_de_France) 을 코드로 짓기.
실행:  python tools/blender/institut_de_france.py [--render 폴더] [--views quay,close,rear] [--nobake]
결과:  assets/landmarks/Institut_de_France.glb

배치: 금빛 갈비 돔의 예배당이 가운데, 굽은 두 날개가 앞마당을 감싸고 양 끝에 네모 파빌리온. 정면은 센 강 쪽.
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

ID = "Institut_de_France"
# 지은 좌표: a = 강변 정면을 따라(동쪽 +), b = 건물 안쪽(남쪽). 정면은 -b(센 강)를 봄.
# 슬롯 좌표에서는 정면이 약 (+0.74, -0.68) 방향(대각선)을 보므로, 다 지은 뒤 place() 로 돌려 놓는다.
# 윤곽은 Heroes.luau 의 "Institut de France" 줄(OSM)을 이 좌표로 옮겨 읽은 값.
ORIGIN = (64.7, 1.1)  # 두 끝 파빌리온 가운데 (슬롯 좌표)
T = (0.678, 0.735)  # a 축 방향 (슬롯 좌표)

CY = 34.5  # 돔 중심 (a = 0)
HB = 17.0  # 예배당 몸통 높이
WING_H = 11.0  # 굽은 날개 높이
PAV_H = 17.0
R0, R1 = 21.0, 29.0  # 굽은 날개 앞·뒤 반지름
A0, A1, NB = 90.0, 12.0, 7


def chapel(p):
    slab(p, [(-13.8, 23.5), (13.8, 23.5), (13.8, 46.5), (-13.8, 46.5)], 0, HB, "stone")
    box(p, -14.7, 4.6, 46.0, 48.5, 0, 12.0, "stone")
    box(p, -15.0, 4.9, 45.9, 48.8, 11.5, 12.1, "trim", bev=0.12)
    Mf = wf((13.8, 23.5), (-13.8, 23.5))  # u = 13.8 - a
    lbox(p, Mf, 0, 27.6, 0, 0.9, -0.3, 0.2, "shade", bev=0.14)
    lbox(p, Mf, -0.3, 27.9, 13.3, 15.2, -0.35, 0.2, "trim", bev=0.14)  # 엔타블러처 띠
    lbox(p, Mf, -0.5, 28.1, 15.2, 15.7, -0.75, 0.2, "trim", bev=0.12)
    lbox(p, Mf, -0.4, 28.0, HB - 0.5, HB, -0.5, 0.2, "trim", bev=0.12)
    for s in (-1, 1):  # 포르티코 양옆 벽: 아치 벽감 + 윗창 + 붙임기둥
        uc = 13.8 + s * 10.4
        awin(p, Mf, uc, 1.6, 2.4, 6.6)
        rwin(p, Mf, uc, 8.4, 1.9, 3.4)
        for du in (-3.0, 3.0):
            lbox(p, Mf, uc + du - 0.5, uc + du + 0.5, 0.9, 13.3, -0.35, 0.1, "trim", bev=0.1)
            lbox(p, Mf, uc + du - 0.65, uc + du + 0.65, 12.3, 13.3, -0.5, 0.1, "trim", bev=0.1)
        statue(p, s * 10.4, 23.0, HB, 2.4)
        urn(p, s * 13.3, 23.9, HB, 1.3)
    # 포르티코: 계단 + 둥근 기둥 여섯 + 삼각 박공
    for k in range(3):
        box(p, -8.4 + k * 0.5, 8.4 - k * 0.5, 15.9 + k * 0.6, 23.5, k * 0.4, (k + 1) * 0.4, "shade", bev=0.1)
    for x in (-6.2, -3.75, -1.25, 1.25, 3.75, 6.2):
        column(p, x, 18.5, 1.2, 13.3, 0.62, n=10)
    for s in (-1, 1):
        column(p, s * 6.2, 21.2, 1.2, 13.3, 0.62, n=10)
        lbox(p, Mf, 13.8 + s * 6.2 - 0.7, 13.8 + s * 6.2 + 0.7, 1.2, 13.3, -0.3, 0.1, "trim", bev=0.1)
    box(p, -7.0, 7.0, 17.7, 23.6, 13.3, 15.2, "trim", bev=0.14)
    box(p, -7.4, 7.4, 17.3, 23.6, 15.2, 15.7, "trim", bev=0.12)
    Mc = wf((0, 17.5), (-1, 17.5))  # u = -a
    extrude(p, Mc, [(-7.3, 15.7), (7.3, 15.7), (0, 19.3)], 0, 8.0, "stone")
    for s in (-1, 1):
        extrude(p, Mc, [(s * 7.7, 15.6), (s * 6.9, 15.6), (0, 18.9), (0, 19.75)], -0.3, 8.0, "trim")
    extrude(p, Mc, kit.circle(0, 17.05, 0.85, 16), -0.1, 0.1, "white")  # 박공 속 둥근 판
    ring(p, Mc, 0, 17.05, 0.85, 1.15, -0.2, 0.1, "gold", 16)
    statue(p, 0, 17.9, 19.6, 2.0)
    for s in (-1, 1):
        urn(p, s * 7.0, 17.9, 15.7, 1.1)
    # 포르티코 안쪽 벽: 큰 문 + 양옆 벽감
    Md = wf((1, 23.5), (-1, 23.5))  # u = 1 - a
    extrude(p, Md, arch(3.0, 1.2, 6.2, 1.5, 6, 1.0), -0.05, 0.3, "pink")
    strip(p, Md, arch(3.0, 1.2, 6.2, 1.5, 6, 1.0), arch(3.7, 1.2, 6.2, 1.85, 6, 1.0), -0.3, 0.15, "trim")
    lbox(p, Md, 0.94, 1.06, 1.2, 7.6, -0.12, 0.1, "dark")
    for s in (-1, 1):
        ball(p, s * 0.35, 23.4, 3.6, 0.16, "gold", 6, 3)
        awin(p, Md, 1.0 + s * 4.0, 2.2, 1.5, 6.0, key=False, glass="dark")
        statue(p, s * 4.0, 23.2, 2.2, 2.6)
        rwin(p, Md, 1.0 + s * 4.0, 8.6, 1.5, 2.6)
    rwin(p, Md, 1.0, 9.2, 2.2, 2.6)
    # 옆·뒤 벽
    for a, b in (((13.8, 46.5), (13.8, 23.5)), ((-13.8, 23.5), (-13.8, 46.5)), ((-13.8, 46.5), (13.8, 46.5))):
        M = wf(a, b)
        L = math.dist(a, b)
        facade(p, M, L, HB, [("a", 3.0, 2.0, 5.0), ("r", 11.6, 1.8, 3.0)], bay=4.6, margin=1.5, bands=(13.3,))


def dome(p):
    R = 8.3
    box(p, -9.6, 9.6, CY - 9.6, CY + 9.6, HB - 0.2, HB + 1.6, "stone", bev=0.3)
    box(p, -9.9, 9.9, CY - 9.9, CY + 9.9, HB + 1.2, HB + 1.7, "trim", bev=0.14)
    z0, z1 = HB + 1.6, 27.4
    prism(p, 0, CY, z0, z1, R, "stone", 24)
    prism(p, 0, CY, z0, z0 + 0.7, R + 0.3, "shade", 24)
    for i in range(24):
        th = 2 * math.pi * i / 24
        d = math.pi / 24
        a = (R * math.cos(th + d), CY + R * math.sin(th + d))
        b = (R * math.cos(th - d), CY + R * math.sin(th - d))
        M = wf(a, b)
        L = math.dist(a, b)
        if i % 3 == 0:  # 여덟 방향 큰 아치 창
            awin(p, M, L / 2, z0 + 1.5, 1.45, z1 - 2.0, fw=0.22, n=5)
        else:  # 창 사이 붙임기둥 한 쌍
            lbox(p, M, L / 2 - 0.5, L / 2 + 0.5, z0 + 0.7, z1 - 1.1, -0.32, 0.1, "trim", bev=0.1)
            lbox(p, M, L / 2 - 0.65, L / 2 + 0.65, z1 - 1.8, z1 - 1.1, -0.45, 0.1, "trim", bev=0.1)
    prism(p, 0, CY, z1 - 1.1, z1 - 0.3, R + 0.35, "trim", 24)
    prism(p, 0, CY, z1 - 0.3, z1 + 0.3, R + 0.8, "trim", 24, bev=0.12)
    prism(p, 0, CY, z1 + 0.3, z1 + 1.5, R - 0.1, "stone", 24)
    prism(p, 0, CY, z1 + 1.5, z1 + 1.9, R + 0.2, "trim", 24)
    for i in range(12):  # 돔 받침 위 작은 항아리
        th = 2 * math.pi * (i + 0.5) / 12
        urn(p, (R + 0.35) * math.cos(th), CY + (R + 0.35) * math.sin(th), z1 + 0.3, 0.9)
    # 납판 돔 + 금빛 갈비 + 금테 둥근 창
    zb, Rd, Hd = z1 + 1.9, R - 0.15, 9.0
    prof = [(Rd * math.cos(math.radians(f)), zb + Hd * math.sin(math.radians(f))) for f in (0, 11, 22, 33, 44, 55, 66, 75, 80)]
    lathe(p, 0, CY, prof, "lead", 24, a0=math.pi / 24)
    for i in range(12):
        th = 2 * math.pi * i / 12 + math.pi / 12
        M = wf((0, CY), (math.cos(th), CY + math.sin(th)))
        A = [(r - 0.05, z - 0.05) for r, z in prof]
        B = [(r + 0.3 * math.cos(math.radians(f)), z + 0.3 * math.sin(math.radians(f))) for (r, z), f in zip(prof, (0, 11, 22, 33, 44, 55, 66, 75, 80))]
        strip(p, M, A, B, -0.24, 0.24, "gold")
        if i % 2 == 0:
            th2 = th + math.pi / 12
            rr = Rd * math.cos(math.radians(24))
            zz = zb + Hd * math.sin(math.radians(24))
            c = (rr * math.cos(th2), CY + rr * math.sin(th2))
            tx, ty = -math.sin(th2), math.cos(th2)
            Mo = wf((c[0] + tx, c[1] + ty), (c[0] - tx, c[1] - ty))
            extrude(p, Mo, kit.circle(1.0, zz, 0.6, 10), -0.55, 0.6, "glass")
            ring(p, Mo, 1.0, zz, 0.6, 0.92, -0.7, 0.6, "gold", 10)
        else:
            th2 = th + math.pi / 12
            rr = Rd * math.cos(math.radians(40)) + 0.15
            ball(p, rr * math.cos(th2), CY + rr * math.sin(th2), zb + Hd * math.sin(math.radians(40)), 0.42, "gold", 6, 3)
    prism(p, 0, CY, zb, zb + 0.45, Rd + 0.25, "gold", 24)
    # 금빛 꼭대기 탑(랜턴)
    zt = prof[-1][1]
    prism(p, 0, CY, zt - 0.3, zt + 0.4, 2.1, "lead", 12)
    prism(p, 0, CY, zt + 0.4, zt + 0.8, 1.75, "gold", 8)
    prism(p, 0, CY, zt + 0.8, zt + 3.4, 1.3, "gold", 8)
    for i in range(8):
        th = 2 * math.pi * i / 8
        d = math.pi / 8
        a = (1.3 * math.cos(th + d), CY + 1.3 * math.sin(th + d))
        b = (1.3 * math.cos(th - d), CY + 1.3 * math.sin(th - d))
        M = wf(a, b)
        L = math.dist(a, b)
        extrude(p, M, arch(0.55, zt + 1.1, zt + 2.6, 0.275, 3, L / 2), -0.06, 0.1, "glass")
    prism(p, 0, CY, zt + 3.4, zt + 3.8, 1.7, "gold", 8)
    lathe(p, 0, CY, [(1.5 * math.cos(math.radians(f)), zt + 3.8 + 1.7 * math.sin(math.radians(f))) for f in (0, 25, 50, 75)], "gold", 8, a0=math.pi / 8)
    ball(p, 0, CY, zt + 5.9, 0.5, "gold", 8, 4)
    kit.cross(p, 0, CY, zt + 6.2, 2.2, along="x")


def wing(p, pr, sx, y0, y1):
    """굽은 날개 + 이음 동 + 끝 파빌리온 (sx = +1 동, -1 서)."""
    C = (sx * 14.0, 2.5)

    def pt(R, deg):
        return (C[0] + sx * R * math.cos(math.radians(deg)), C[1] + R * math.sin(math.radians(deg)))

    far = (sx * 200.0, 200.0)
    for i in range(NB):
        d0 = A0 + (A1 - A0) * i / NB
        d1 = A0 + (A1 - A0) * (i + 1) / NB
        f0, f1, b0, b1 = pt(R0, d0), pt(R0, d1), pt(R1, d0), pt(R1, d1)
        slab(p, [f0, f1, b1, b0], 0, WING_H, "stone")
        M = wfo(f0, f1, C)
        L = math.dist(f0, f1)
        awin(p, M, L / 2, 0.9, 2.3, 5.5, bars=True)
        rwin(p, M, L / 2, 7.2, 1.7, 2.3)
        lbox(p, M, -0.02, L + 0.02, 0, 0.7, -0.25, 0.2, "shade", bev=0.12)
        lbox(p, M, -0.02, L + 0.02, 6.1, 6.5, -0.25, 0.2, "trim", bev=0.08)
        lbox(p, M, -0.05, L + 0.05, WING_H - 0.6, WING_H, -0.5, 0.3, "trim", bev=0.12)
        for k in range(3):
            lbox(p, M, 0.55 + k * 1.3, 1.0 + k * 1.3, WING_H - 1.05, WING_H - 0.6, -0.38, 0.1, "trim")
        balus(p, M, 0.45, L - 0.45, WING_H, 1.0, 0.8)
        for fp in ((f0, f1) if i == NB - 1 else (f0,)):  # 칸 사이 붙임기둥 + 난간 받침 + 항아리
            dx, dy = C[0] - fp[0], C[1] - fp[1]
            n = math.hypot(dx, dy)
            px, py = fp[0] + dx / n * 0.12, fp[1] + dy / n * 0.12
            box(p, px - 0.42, px + 0.42, py - 0.42, py + 0.42, 0.7, WING_H - 0.6, "trim", bev=0.1)
            box(p, px - 0.4, px + 0.4, py - 0.4, py + 0.4, WING_H, WING_H + 1.1, "trim", bev=0.1)
            urn(p, px, py, WING_H + 1.1, 1.0)
        Mb = wfo(b0, b1, far)
        Lb = math.dist(b0, b1)
        rwin(p, Mb, Lb / 2, 1.6, 1.8, 3.0, bars=False)
        rwin(p, Mb, Lb / 2, 7.0, 1.8, 2.4, bars=False)
        lbox(p, Mb, -0.05, Lb + 0.05, WING_H - 0.6, WING_H, -0.4, 0.3, "trim", bev=0.12)
        # 낮은 슬레이트 지붕
        g0, g1 = pt((R0 + R1) / 2, d0), pt((R0 + R1) / 2, d1)
        e0, e1, h0, h1 = pt(R0 + 0.9, d0), pt(R0 + 0.9, d1), pt(R1 + 0.3, d0), pt(R1 + 0.3, d1)
        upface(pr, [(*e0, WING_H), (*e1, WING_H), (*g1, WING_H + 2.6), (*g0, WING_H + 2.6)], "roof")
        upface(pr, [(*h0, WING_H), (*h1, WING_H), (*g1, WING_H + 2.6), (*g0, WING_H + 2.6)], "roof")
    # 이음 동 (굽은 날개 끝 ~ 파빌리온)
    xa, xb = sorted((sx * 33.8, sx * 45.5))
    link = [(xa, 7.0), (xb, 7.0), (xb, 12.0), (xa, 12.0)]
    slab(p, link, 0, WING_H, "stone")
    Ml = wfo((xa, 7.0), (xb, 7.0), (0, -50))
    facade(p, Ml, xb - xa, WING_H, [("a", 0.9, 2.3, 4.6), ("r", 7.2, 1.7, 2.3)], bay=4.5, margin=1.4, bands=(6.1,))
    balus(p, Ml, 0.3, xb - xa - 0.3, WING_H, 1.0, 0.8)
    roof(pr, link, WING_H, WING_H + 2.0, 2.2, over=0.0)
    # 끝 파빌리온
    xa, xb = sorted((sx * 45.0, sx * 65.0))
    pav = [(xa, y0), (xb, y0), (xb, y1), (xa, y1)]
    slab(p, pav, 0, PAV_H, "stone", bev=0.25)
    cx, cy = (xa + xb) / 2, (y0 + y1) / 2
    for k, (M, L) in enumerate(sides(pav)):
        back = (M @ Vector((L / 2, 0, 0))).y > y1 - 0.5
        facade(p, M, L, PAV_H, [("a", 1.0, 2.6, 5.6), ("r", 8.4, 2.0, 4.0), ("r", 13.6, 1.6, 1.3)], bay=5.2, margin=2.2, bands=(7.2,), pil=0.9, detail=not back)
        lbox(p, M, 0.2, L - 0.2, PAV_H - 0.1, PAV_H + 0.5, -0.15, 0.4, "trim", bev=0.1)
    for ex in (xa, xb):
        for ey in (y0, y1):
            box(p, ex - 0.75, ex + 0.75, ey - 0.75, ey + 0.75, 0, PAV_H - 0.6, "stone", bev=0.2)
            urn(p, ex + (0.3 if ex < cx else -0.3), ey + (0.3 if ey < cy else -0.3), PAV_H + 0.5, 1.5)
    rp = inset(pav, 0.5)
    roof(pr, rp, PAV_H + 0.4, PAV_H + 7.2, 5.6, over=0.0, top="lead")
    tp = inset(rp, 5.6)
    for M, L in sides(tp, PAV_H + 7.2):
        lbox(pr, M, -0.2, L + 0.2, 0, 0.45, -0.25, 0.25, "lead", bev=0.1)
    for q in tp:
        prism(pr, q[0], q[1], PAV_H + 7.5, PAV_H + 8.3, 0.22, "gold", 6, r1=0.1)
        ball(pr, q[0], q[1], PAV_H + 8.5, 0.3, "gold", 6, 3)
    for M, L in sides(rp, PAV_H + 0.4):  # 지붕창
        lbox(pr, M, L / 2 - 1.1, L / 2 + 1.1, 0.6, 3.2, 0.3, 2.6, "roof")
        lbox(pr, M, L / 2 - 1.2, L / 2 + 1.2, 0.6, 3.2, 0.1, 0.5, "trim", bev=0.1)
        extrude(pr, M, arch(1.3, 1.0, 2.1, 0.65, 4, L / 2), -0.02, 0.3, "glass")
        extrude(pr, M, [(L / 2 - 1.5, 3.2), (L / 2 + 1.5, 3.2), (L / 2, 4.3)], 0.0, 2.6, "trim")


def vadd(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


def courts(p, pr):
    """정면 뒤쪽 동들 (첫째 안뜰 둘레)."""
    fl = [("r", 1.6, 1.7, 3.0), ("r", 6.4, 1.7, 3.0), ("r", 10.6, 1.5, 1.6)]
    H = 14.0
    kw = dict(bay=4.4, margin=1.4, bands=(5.4,), detail=False)
    block(p, pr, [(-64.6, 7.5), (-56.6, 7.5), (-56.6, 41.0), (-64.3, 41.0)], H, fl, 3.2, 3.6, **kw)  # 서쪽 동
    block(p, pr, [(-64.3, 40.0), (-13.8, 40.0), (-13.8, 48.5), (-37.3, 62.4), (-58.5, 48.6), (-64.8, 43.8)], H, fl, 3.6, 4.2, **kw)
    block(p, pr, [(39.7, 12.0), (25.8, 46.3), (18.4, 43.3), (28.2, 19.2)], H, fl, 3.2, 3.6, **kw)  # 동쪽 비스듬한 동
    block(p, pr, [(13.0, 39.5), (26.0, 39.5), (25.8, 46.4), (13.0, 46.5)], H, fl, 3.0, 3.2, **kw)
    box(p, 55.0, 65.0, 10.5, 12.0, 0, 9.0, "stone")


def rear(pn, ps, pr):
    """뒤로 길게 뻗는 두 동 (둘째·셋째 안뜰)."""
    fl = [("r", 1.6, 1.7, 3.0), ("r", 6.4, 1.7, 3.0), ("r", 10.6, 1.5, 1.6)]
    H = 14.0
    kw = dict(bay=4.5, margin=1.5, bands=(5.4,), detail=False)
    # 북쪽 긴 동: 바깥 변 (-14.7, 48.5) → (-89.1, 161.5), 두께 11.3
    a, b = (-14.7, 48.5), (-89.1, 161.5)
    L = math.dist(a, b)
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n = (-d[1], d[0])  # 안뜰 쪽
    if n[0] > 0:
        n = (-n[0], -n[1])
    Wn = 11.3
    block(pn, pr, [a, vadd(a, d, L - 6.0), vadd(vadd(a, d, L - 6.0), n, Wn), vadd(a, n, Wn)], H, fl, 3.8, 5.0, **kw)
    e0 = vadd(a, d, L - 7.0)
    block(pn, pr, [e0, b, vadd(b, n, 22.7), vadd(e0, n, 22.7)], H + 1.5, fl, 3.6, 3.2, **kw)  # 끝 머리 동
    # 남쪽 동: 안쪽 변 (-58.5, 48.6) → (-98.4, 109.8), 두께 8.3
    a2, b2 = (-58.5, 48.6), (-98.4, 109.8)
    L2 = math.dist(a2, b2)
    d2 = ((b2[0] - a2[0]) / L2, (b2[1] - a2[1]) / L2)
    n2 = (d2[1], -d2[0])
    if n2[0] > 0:
        n2 = (-n2[0], -n2[1])
    block(ps, pr, [vadd(a2, d2, -4.0), b2, vadd(b2, n2, 7.4), vadd(vadd(a2, d2, -4.0), n2, 7.4)], H, fl, 3.2, 3.5, **kw)
    # 두 동을 잇는 가로 동 (셋째 안뜰 앞)
    c0 = vadd(b2, d2, -7.5)
    gap = (a[0] + n[0] * Wn - c0[0]) * (-n[0]) + (a[1] + n[1] * Wn - c0[1]) * (-n[1])
    m = (-n[0], -n[1])
    block(ps, pr, [c0, b2, vadd(b2, m, gap + 1.0), vadd(c0, m, gap + 1.0)], H - 2.0, fl[:2], 3.0, 3.4, **kw)


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Chapel", "Dome", "WingE", "WingW", "Courts", "RearN", "RearS", "RoofsF", "RoofsR")}
    chapel(parts["Chapel"])
    dome(parts["Dome"])
    wing(parts["WingE"], parts["RoofsF"], 1, -9.5, 11.7)
    wing(parts["WingW"], parts["RoofsF"], -1, -8.3, 11.0)
    courts(parts["Courts"], parts["RoofsF"])
    rear(parts["RearN"], parts["RearS"], parts["RoofsR"])
    place(parts, ORIGIN, T)
    v = lambda a, b, z: l2s(ORIGIN, T, a, b, z)
    views = {
        "quay": (v(-45, -125, 55), v(-5, 30, 8), 36),
        "close": (v(38, -62, 22), v(2, 24, 15), 35),
        "pav": (v(10, -40, 16), v(50, 8, 9), 32),
        "rear": (v(-190, 230, 110), v(-45, 70, 4), 36),
    }
    kit.finish(parts, ID, views=views)


main()
