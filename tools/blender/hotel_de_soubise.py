"""
수비즈 저택 (슬롯 id: Hotel_de_Soubise) 을 코드로 짓기.
실행:  python tools/blender/hotel_de_soubise.py [--render 폴더] [--views court,close,gate] [--nobake]
결과:  assets/landmarks/Hotel_de_Soubise.glb

배치: 굽은 정문(-X 끝) → 쌍기둥 회랑이 두른 말굽 안뜰 → 쌍기둥과 박공, 조각상의 본관 정면(-X 를 봄), 뒤로 슬레이트 지붕 동들.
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

ID = "Hotel_de_Soubise"
# 슬롯 좌표 그대로 지음. 길(프랑부르주아 길)과 굽은 정문이 -X 끝, 말굽 모양 안뜰이 +X 로 뻗고, 본관 정면은 x = XF 에서 -X(정문 쪽)를 봄.
YC = -1.0  # 안뜰 축
XC = -31.5  # 말굽 반원의 중심
XF = 9.0  # 본관 정면
RC, RB = 16.5, 20.2  # 기둥 줄, 회랑 뒷벽 반지름(곧은 구간은 축에서의 거리)
C0, C1, ENT = 0.3, 6.0, 7.0  # 기둥 바닥·꼭대기, 엔타블러처 꼭대기
MASS_H = 7.4
NS, NA = 11, 15  # 곧은 구간 칸 수(한쪽), 반원 칸 수
GATE_R, GATE_CX = 16.9, -70.4  # 길 쪽으로 오목한 정문 벽


def y_north(x):
    return 23.4 + (x + 52.4) * 0.0262


def y_south(x):
    return -22.4 - (x + 62.6) * 0.1552 if x < -34.9 else -26.7 + (x + 34.9) * 0.0213


def outer(deg):
    """안뜰 중심에서 deg 방향으로 나간 선이 대지 바깥 윤곽과 만나는 점."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    best = 1e9
    if s > 1e-6:
        best = min(best, (23.4 + 0.0262 * (XC + 52.4) - YC) / (s - 0.0262 * c))
    if s < -1e-6:
        for k, y0, x0 in ((-0.1552, -22.4, -62.6), (0.0213, -26.7, -34.9)):
            t = (y0 + k * (XC - x0) - YC) / (s - k * c)
            x = XC + t * c
            if t > 0 and ((k < 0) == (x < -34.9)):
                best = min(best, t)
    if c < -1e-6:
        xw = -57.4 if s > 0 else -60.3
        best = min(best, (xw - XC) / c)
    x, y = XC + best * c, YC + best * s
    if x < -57.0 and abs(y - YC) < 12.0:
        x = GATE_CX + math.sqrt(GATE_R**2 - (y - YC) ** 2)
    if x < -57.0 and y > 17.7:  # 북서 모서리가 깎여 있음
        x = max(x, -57.2 + (y - 17.7) * 0.75)
    return (x, y)


def pair(p, x, y, tx, ty, z0, z1, r=0.34):
    """쌍기둥: 접선 방향으로 나란한 둥근 기둥 둘 + 함께 쓰는 받침."""
    for s in (-1, 1):
        column(p, x + s * 0.52 * tx, y + s * 0.52 * ty, z0, z1, r)
    prism(p, x, y, 0, z0, 1.05, "shade", 8)


def bay(p, pr, c0, c1, b0, b1, o0, o1, ci, co, gate=False, out_wall=True):
    """회랑 한 칸: 엔타블러처, 난간, 테라스, 뒷벽과 창, 뒤쪽 낮은 동과 지붕. ci/co = 기둥 줄 안·밖 점."""
    ctr = (XC, YC) if c0[0] < XC + 0.01 and c1[0] < XC + 0.01 else ((c0[0] + c1[0]) / 2, YC)
    slab(p, [ci[0], ci[1], co[1], co[0]], C1, ENT, "trim")
    M = wfo(c0, c1, ctr)
    L = math.dist(c0, c1)
    lbox(p, M, -0.03, L + 0.03, ENT - 0.32, ENT, -0.75, 0.5, "trim", bev=0.1)
    balus(p, M, 0.0, L, ENT, 1.0, 0.95, w0=-0.2, w1=0.2)
    slab(p, [c0, c1, b1, b0], ENT - 0.55, ENT - 0.12, "lead")
    slab(p, [b0, b1, o1, o0], 0, MASS_H, "stone")
    Mb = wfo(b0, b1, ctr)
    Lb = math.dist(b0, b1)
    if gate:
        a = arch(2.8, 0.0, 3.4, 1.4, 6, Lb / 2)
        extrude(p, Mb, a, -0.05, 0.3, "pink")
        strip(p, Mb, a, arch(3.4, 0.0, 3.4, 1.7, 6, Lb / 2), -0.25, 0.15, "trim")
        lbox(p, Mb, Lb / 2 - 0.05, Lb / 2 + 0.05, 0, 4.7, -0.1, 0.1, "dark")
    else:
        awin(p, Mb, Lb / 2, 0.5, 1.7, 4.6, fw=0.22, n=4, key=False)
    m0 = ((b0[0] + o0[0]) / 2, (b0[1] + o0[1]) / 2)
    m1 = ((b1[0] + o1[0]) / 2, (b1[1] + o1[1]) / 2)
    zr = MASS_H + min(2.6, 0.3 * math.dist(b0, o0))
    upface(pr, [(*b0, MASS_H), (*b1, MASS_H), (*m1, zr), (*m0, zr)], "roof")
    upface(pr, [(*o0, MASS_H), (*o1, MASS_H), (*m1, zr), (*m0, zr)], "roof")
    if out_wall:
        far = (o0[0] + (o0[0] - ctr[0]), o0[1] + (o0[1] - ctr[1]))
        Mo = wfo(o0, o1, far)
        Lo = math.dist(o0, o1)
        lbox(p, Mo, -0.05, Lo + 0.05, MASS_H - 0.5, MASS_H, -0.35, 0.2, "trim", bev=0.1)
        lbox(p, Mo, 0, Lo, 0, 0.6, -0.2, 0.2, "shade", bev=0.1)
        return Mo, Lo
    return None, 0


def straight(p, pr, s):
    """안뜰 긴 변의 회랑 (s = +1 북, -1 남)."""
    b = (XF - XC) / NS
    yo = y_north if s > 0 else y_south
    for i in range(NS):
        x0, x1 = XC + i * b, XC + (i + 1) * b
        pts = [[(x, YC + s * r) for x in (x0, x1)] for r in (RC, RB, RC - 0.45, RC + 0.45)]
        o = [(x0, yo(x0)), (x1, yo(x1))]
        Mo, Lo = bay(p, pr, pts[0][0], pts[0][1], pts[1][0], pts[1][1], o[0], o[1], pts[2], pts[3])
        rwin(p, Mo, Lo / 2, 2.0, 1.4, 2.6, bars=False)
        if i < NS - 1:
            pair(p, x1, YC + s * RC, 1, 0, C0, C1)


def hemicycle(p, pr, pg):
    """정문 쪽 반원 회랑과 그 뒤 동, 길 쪽 오목한 벽과 정문."""
    def pt(r, deg):
        return (XC + r * math.cos(math.radians(deg)), YC + r * math.sin(math.radians(deg)))

    step = 180.0 / NA
    for k in range(NA):
        d0, d1 = 90 + k * step, 90 + (k + 1) * step
        gate = k == NA // 2
        o0, o1 = outer(d0), outer(d1)
        Mo, Lo = bay(p, pr, pt(RC, d0), pt(RC, d1), pt(RB, d0), pt(RB, d1), o0, o1, [pt(RC - 0.45, d0), pt(RC - 0.45, d1)], [pt(RC + 0.45, d0), pt(RC + 0.45, d1)], gate=gate)
        for d in ((d0, d1) if k == NA - 1 else (d0,)):
            c = pt(RC, d)
            pair(p, c[0], c[1], -math.sin(math.radians(d)), math.cos(math.radians(d)), C0, C1)
        recess = o0[0] < -52 and abs((o0[1] + o1[1]) / 2 - YC) < 12.5
        if gate:
            portal(pg, Mo, Lo)
        elif recess:  # 오목한 정문 벽: 막힌 벽감과 높인 난간벽
            lbox(pg, Mo, -0.05, Lo + 0.05, 0, 8.6, -0.02, 0.9, "stone", bev=0.12)
            lbox(pg, Mo, -0.1, Lo + 0.1, 8.0, 8.6, -0.3, 1.0, "trim", bev=0.12)
            lbox(pg, Mo, 0, Lo, 0, 0.7, -0.22, 0.2, "shade", bev=0.1)
            a = arch(min(2.0, Lo - 1.2), 1.2, 4.4, min(2.0, Lo - 1.2) / 2, 5, Lo / 2)
            extrude(pg, Mo, a, -0.1, 0.2, "shade")
            strip(pg, Mo, a, arch(min(2.0, Lo - 1.2) + 0.5, 1.2, 4.4, min(2.0, Lo - 1.2) / 2 + 0.25, 5, Lo / 2), -0.26, 0.15, "trim")
            urn(pg, *( (Mo @ Vector((0.0, 0, 0.45)))[:2] ), 8.6, 1.1)
        elif Lo > 3.2:
            n = max(1, int(Lo / 4.5))
            for i in range(n):
                rwin(p, Mo, (i + 0.5) * Lo / n, 2.0, 1.4, 2.6, bars=False)


def portal(p, M, L):
    """정문: 쌍기둥 사이 분홍 큰 문, 둥근 박공과 금장식."""
    u = L / 2
    lbox(p, M, u - 4.0, u + 4.0, 0, 9.4, -0.25, 1.4, "stone", bev=0.18)
    a = arch(3.2, 0.0, 4.2, 1.6, 7, u)
    extrude(p, M, a, -0.3, 0.3, "pink")
    strip(p, M, a, arch(4.0, 0.0, 4.2, 2.0, 7, u), -0.5, 0.2, "trim")
    lbox(p, M, u - 0.06, u + 0.06, 0, 5.7, -0.36, 0.1, "dark")
    for s in (-1, 1):
        lbox(p, M, u + s * 0.8 - 0.5, u + s * 0.8 + 0.5, 0.8, 3.6, -0.38, 0.1, "pink", bev=0.05)
        g = M @ Vector((u + s * 0.3, 2.4, -0.42))
        ball(p, g.x, g.y, g.z, 0.15, "gold", 6, 3)
        for du in (2.55, 3.45):
            c = M @ Vector((u + s * du, 0, -0.8))
            column(p, c.x, c.y, 0.5, 6.6, 0.33)
        lbox(p, M, u + s * 3.0 - 0.95, u + s * 3.0 + 0.95, 0, 0.5, -1.35, 0.1, "shade", bev=0.1)
        lbox(p, M, u + s * 3.0 - 0.95, u + s * 3.0 + 0.95, 6.6, 7.7, -1.3, 0.1, "trim", bev=0.12)
        c = M @ Vector((u + s * 3.0, 0, -0.7))
        urn(p, c.x, c.y, 7.7, 1.5)
    lbox(p, M, u - 2.1, u + 2.1, 6.6, 7.7, -0.6, 0.1, "trim", bev=0.12)
    top = [(u - 2.4 + 4.8 * i / 8, 7.7 + 1.9 * (1 - (2 * i / 8 - 1) ** 2)) for i in range(9)]
    extrude(p, M, top, -0.55, 0.6, "trim")  # 둥근 박공
    ring(p, M, u, 8.5, 0.35, 0.65, -0.7, -0.5, "gold", 10)
    for s in (-1, 1):
        g = M @ Vector((u + s * 1.15, 8.2, -0.62))
        ball(p, g.x, g.y, g.z, 0.26, "gold", 6, 3)
    lbox(p, M, u - 4.2, u + 4.2, 9.2, 9.8, -0.5, 1.6, "trim", bev=0.14)


def logis(p, pb, pr):
    H = 14.0
    box(pb, XF, 17.0, -25.5, 25.5, 0, H, "stone")
    box(pb, 16.5, 21.3, -25.5, 6.0, 0, 12.5, "stone")
    Mf = wf((XF, -25.5), (XF, 25.5))
    Ma = wf((XF - 1.2, -25.5), (XF - 1.2, 25.5))
    U0 = YC + 25.5
    lbox(p, Mf, 0, 51, 0, 0.6, -0.25, 0.2, "shade", bev=0.12)
    lbox(p, Mf, -0.3, 51.3, H - 0.7, H, -0.55, 0.2, "trim", bev=0.12)
    for k in range(26):
        u = U0 - 16.6 + k * 1.3
        if abs(u - U0) > 7.4:
            lbox(p, Mf, u, u + 0.45, H - 1.15, H - 0.7, -0.4, 0.1, "trim")
    # 가운데 돌출부: 위아래 두 층의 쌍기둥 넷, 삼각 박공, 조각상
    lbox(p, Mf, U0 - 6.9, U0 + 6.9, 0, H, -1.2, 0.2, "stone", bev=0.15)
    lbox(p, Ma, U0 - 7.6, U0 + 7.6, 0, 0.3, -1.7, 0.1, "shade", bev=0.1)
    for k in (-1, 0, 1):
        uc = U0 + k * 4.25
        if k == 0:
            a = arch(2.4, 0.3, 4.3, 1.2, 6, uc)
            extrude(p, Ma, a, -0.04, 0.3, "pink")
            strip(p, Ma, a, arch(3.0, 0.3, 4.3, 1.5, 6, uc), -0.25, 0.15, "trim")
            lbox(p, Ma, uc - 0.05, uc + 0.05, 0.3, 5.5, -0.1, 0.1, "dark")
            for s in (-1, 1):
                ball(p, XF - 1.3, uc - 25.5 + s * 0.3, 2.4, 0.14, "gold", 6, 3)
        else:
            awin(p, Ma, uc, 0.6, 2.3, 5.5, bars=True)
        awin(p, Ma, uc, 8.0, 2.1, 12.2, bars=True)
    xc = XF - 1.2 - 0.62
    for u in (-6.35, -2.12, 2.12, 6.35):
        for s in (-1, 1):
            column(p, xc, YC + u + s * 0.5, 0.3, 6.2, 0.36)
            column(p, xc, YC + u + s * 0.5, 7.3, 12.6, 0.33)
    lbox(p, Ma, U0 - 7.3, U0 + 7.3, 6.2, 7.3, -1.15, 0.1, "trim", bev=0.12)
    lbox(p, Ma, U0 - 7.3, U0 + 7.3, 12.6, 13.6, -1.15, 0.1, "trim", bev=0.12)
    lbox(p, Ma, U0 - 7.6, U0 + 7.6, 13.6, 14.1, -1.45, 0.1, "trim", bev=0.1)
    extrude(p, Ma, [(U0 - 7.6, 14.1), (U0 + 7.6, 14.1), (U0, 17.5)], -1.15, 2.5, "stone")
    for s in (-1, 1):
        extrude(p, Ma, [(U0 + s * 8.0, 14.0), (U0 + s * 7.2, 14.0), (U0, 17.2), (U0, 18.0)], -1.5, 2.5, "trim")
        statue(p, XF - 2.0, YC + s * 4.6, 15.8, 2.2)
        urn(p, XF - 2.0, YC + s * 7.3, 14.5, 1.2)
    ring(p, Ma, U0, 15.4, 0.45, 0.85, -1.3, -1.1, "gold", 12)
    for s in (-1, 1):
        ball(p, XF - 2.45, YC + s * 1.7, 15.0, 0.3, "gold", 6, 3)
    urn(p, XF - 2.0, YC, 17.9, 1.2)
    # 양옆 칸: 아치 창 두 층, 1층 쌍기둥(회랑이 이어짐)과 그 위 조각상
    for s in (-1, 1):
        for du in (9.35, 13.95):
            awin(p, Mf, U0 + s * du, 0.6, 2.2, 5.4, bars=True)
            awin(p, Mf, U0 + s * du, 8.0, 2.0, 12.0, bars=True)
        for du in (11.65, 16.3):
            for t in (-1, 1):
                column(p, XF - 0.65, YC + s * du + t * 0.5, 0.3, 6.2, 0.36)
            statue(p, XF - 0.7, YC + s * du, 7.3, 2.7)
        a0, a1 = sorted((U0 + s * 6.9, U0 + s * 17.2))
        lbox(p, Mf, a0, a1, 6.2, 7.3, -1.15, 0.1, "trim", bev=0.12)
        lbox(p, Mf, a0, a1, 0, 0.3, -1.3, 0.1, "shade", bev=0.1)
        balus(p, Mf, a0 + 0.4, a1, H, 1.0, 0.95)
        rwin(p, Mf, U0 + s * 21.3, 9.6, 1.6, 2.8)
    # 옆·뒤 벽
    fl = [("r", 1.6, 1.6, 3.2), ("r", 8.2, 1.6, 3.2)]
    kw = dict(bay=4.4, margin=1.3, bands=(6.6,), detail=False)
    facade(pb, wf((XF, 25.5), (17.0, 25.5)), 8.0, H, fl, **kw)
    facade(pb, wf((17.0, 25.5), (17.0, 6.0)), 19.5, H, fl, **kw)
    facade(pb, wf((21.3, -25.5), (XF, -25.5)), 12.3, 12.5, fl[:1] + [("r", 7.4, 1.6, 3.0)], **kw)
    facade(pb, wf((21.3, -6.5), (21.3, -25.5)), 19.0, 12.5, fl[:1] + [("r", 7.4, 1.6, 3.0)], **kw)
    lbox(pb, wf((17.0, 6.0), (17.0, -25.5)), 0, 31.5, H - 0.7, H, -0.5, 0.2, "trim", bev=0.12)
    roof(pr, [(XF, -25.5), (17.0, -25.5), (17.0, 25.5), (XF, 25.5)], H + 0.05, 18.9, 3.7, "roof", over=0.25, top="lead")
    roof(pr, [(16.8, -25.5), (21.3, -25.5), (21.3, 6.0), (16.8, 6.0)], 12.5, 14.6, 2.0, "roof", over=0.2)
    for y in (-18.0, -7.0, 5.0, 16.0):  # 굴뚝
        box(pr, 12.3, 13.7, y - 0.9, y + 0.9, 17.5, 20.6, "stone", bev=0.12)
        box(pr, 12.15, 13.85, y - 1.05, y + 1.05, 20.2, 20.7, "trim", bev=0.1)
    for y in (-12.5, -1.0, 10.5):  # 안뜰 쪽 지붕창
        Md = wf((XF + 1.3, y - 1), (XF + 1.3, y + 1))
        lbox(pr, Md, 0.1, 1.9, 15.0, 17.0, 0.0, 2.2, "roof")
        lbox(pr, Md, 0.0, 2.0, 15.0, 17.0, -0.15, 0.1, "trim", bev=0.08)
        extrude(pr, Md, arch(1.1, 15.3, 16.1, 0.55, 4, 1.0), -0.2, 0.0, "glass")
        extrude(pr, Md, [(-0.2, 17.0), (2.2, 17.0), (1.0, 17.9)], -0.3, 2.2, "trim")
    # 뒤쪽 동들
    fl2 = [("r", 1.6, 1.6, 3.0), ("r", 7.0, 1.6, 3.0)]
    block(pb, pr, [(21.0, -6.5), (52.5, -6.2), (52.2, 6.3), (21.0, 6.0)], 12.0, fl2, 3.0, 4.6, **kw)
    block(pb, pr, [(45.2, 5.5), (52.2, 5.5), (52.2, 16.0), (45.2, 16.0)], 12.0, fl2, 2.6, 3.0, **kw)
    block(pb, pr, [(45.0, 15.1), (62.8, 15.2), (62.4, 27.2), (45.0, 26.7)], 12.0, fl2, 3.0, 4.4, **kw)


def court(p):
    for s in (-1, 1):
        for x0, x1 in ((-30.0, -13.0), (-9.0, 5.0)):
            box(p, x0, x1, YC + s * 2.2 - (10.0 if s < 0 else 0), YC + s * 2.2 + (10.0 if s > 0 else 0), 0, 0.2, "pave", bev=0.08)
    prism(p, XC - 3.0, YC, 0, 0.22, 7.0, "pave", 16)


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Facade", "Logis", "ColonN", "ColonS", "Hemi", "Gate", "Roofs")}
    logis(parts["Facade"], parts["Logis"], parts["Roofs"])
    straight(parts["ColonN"], parts["Roofs"], 1)
    straight(parts["ColonS"], parts["Roofs"], -1)
    hemicycle(parts["Hemi"], parts["Roofs"], parts["Gate"])
    court(parts["Gate"])
    views = {
        "court": ((-88, -42, 52), (-8, -1, 3), 36),
        "close": ((-26, -9, 10), (9, -1, 8), 26),
        "gate": ((-92, -22, 14), (-54, -1, 4), 32),
    }
    kit.finish(parts, ID, views=views)


main()
