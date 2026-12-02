"""
루브르 궁 (슬롯 id: Palais_du_Louvre) 을 코드로 짓기. 유리 피라미드는 다른 랜드마크라 짓지 않음.
실행:  python tools/blender/palais_du_louvre.py [--render 폴더] [--views front,back,court,east] [--nobake]
결과:  assets/landmarks/Palais_du_Louvre.glb

배치(슬롯 좌표, m): +X 쪽 큰 네모가 쿠르 카레(동쪽 +X 면이 페로의 열주랑), 가운데 빈 마당이 쿠르 나폴레옹(서쪽 -X 로 열림),
+Y 쪽 날개가 리슐리외(리볼리 거리), -Y 쪽 날개가 드농(센 강). 유명한 시계관(파비용 드 로를로주)은 -X 를 봄.
벽은 실제 지도(OSM) 윤곽의 변마다 창 칸을 이어 붙여 만들고, 큰 모서리와 날개 가운데에 파비용을 얹는다.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
import kit_data
from kit import Part, arch, ball, extrude, lbox, prism, ring, strip, wf
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ID = "Palais_du_Louvre"
RING = max((r["ring"] for r in kit_data.rings(ID) if r["name"] != "Pyramide du Louvre"), key=len)
NR = len(RING)

H = 21.0  # 벽 꼭대기(테라스) 높이
PAR = H + 0.75  # 난간 꼭대기
BAY = 5.3  # 창 칸 폭
Z1, Z2, ZC = 7.6, 15.6, 19.3  # 1층 띠, 2층 띠, 처마 밑

# ------------------------------------------------------------------ 작은 도구


def V2(p):
    return Vector((p[0], p[1]))


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def ccw(poly):
    return list(poly) if kit._area(poly) > 0 else list(poly)[::-1]


def inset(poly, d):
    """볼록 다각형(반시계)을 안쪽으로 d 만큼 줄인 것. d 가 음수면 넓힘."""
    poly = ccw(poly)
    n = len(poly)
    lines = []
    for i in range(n):
        p, q = V2(poly[i]), V2(poly[(i + 1) % n])
        dr = (q - p).normalized()
        nl = Vector((-dr.y, dr.x))
        lines.append((p + nl * d, dr))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1.x * d2.y - d1.y * d2.x
        t = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den
        out.append(tuple(p1 + d1 * t))
    return out


def inside(poly, x, y):
    poly = ccw(poly)
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) < 0:
            return False
    return True


def upface(p, pts, col, bev=0.0):
    """위를 보는 면(지붕 조각). 감는 방향을 알아서 맞춤."""
    pts = [Vector(q) for q in pts]
    nz = sum(pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y for i in range(len(pts)))
    p.face(pts if nz > 0 else pts[::-1], col, bev=bev)


def panel(p, M, pts, w, col):
    """벽 앞에 붙는 얇은 판 한 장 (바깥을 봄)."""
    pts = list(pts)
    if kit._area(pts) > 0:
        pts.reverse()
    p.face([M @ Vector((u, v, w)) for u, v in pts], col)


def rect(p, M, u0, u1, v0, v1, w, col):
    W, Hh = u1 - u0, v1 - v0
    if col == "glass" and 0.7 <= W <= 2.8 and 1.25 <= Hh / W <= 2.7:
        kit.decal(p, M, u0, u1, v0, v1, w, "window")
        return
    panel(p, M, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], w, col)


def box5(p, M, u0, u1, v0, v1, w0, col, w1=0.0, bev=0.0):
    """뒤가 뚫린 상자(벽에 붙는 조각용, 삼각형 10개)."""
    poly = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    f = [M @ Vector((u, v, w0)) for u, v in poly]
    b = [M @ Vector((u, v, w1)) for u, v in poly]
    p.face(reversed(f), col, bev=bev)
    for i in range(4):
        j = (i + 1) % 4
        p.face([f[i], f[j], b[j], b[i]], col, bev=bev)


def W3(M, u, w):
    q = M @ Vector((u, 0, w))
    return q.x, q.y


def statue(p, x, y, z, s=1.0, col="trim"):
    prism(p, x, y, z, z + 0.45 * s, 0.5 * s, col, 6)
    prism(p, x, y, z + 0.45 * s, z + 2.0 * s, 0.4 * s, col, 6, r1=0.27 * s)
    ball(p, x, y, z + 2.28 * s, 0.33 * s, col, 6, 3)


def urn(p, x, y, z, s=1.0, col="trim"):
    prism(p, x, y, z, z + 0.5 * s, 0.3 * s, col, 6, r1=0.2 * s)
    ball(p, x, y, z + 0.95 * s, 0.5 * s, col, 6, 3)


# ------------------------------------------------------------------ 파비용(돌출 건물) 자리

PAVS = []


def add_pav(part, i0, i1, s0, s1, out, D, kind, faces=(0,), Hp=None, dome=9.5, clock=False):
    """윤곽의 i0 → i1 변을 따라 s0..s1 m 구간에, 벽에서 out 만큼 나온 파비용 자리를 등록."""
    a, b = V2(RING[i0]), V2(RING[i1])
    d = (b - a).normalized()
    L = (b - a).length
    s1 = L + s1 if s1 <= 0 else s1
    nl = Vector((-d.y, d.x))
    A, B = a + d * s0 + nl * out, a + d * s1 + nl * out
    M = wf(A, B)
    PAVS.append(dict(part=part, M=M, Mi=M.inverted(), W=(B - A).length, D=D + out, kind=kind, faces=faces, Hp=Hp or (28.5 if kind == "dome" else 25.6), dome=dome, clock=clock))


def in_pav(x, y, m=0.3):
    for pv in PAVS:
        q = pv["Mi"] @ Vector((x, y, 0))
        if -m < q.x < pv["W"] + m and -m < q.z < pv["D"] + m:
            return True
    return False


# ------------------------------------------------------------------ 벽: 윤곽 변마다 창 칸을 이어 붙임


def bay(p, M, uc, bw, style):
    if style == "colon":  # 페로의 열주랑: 아래는 닫힌 기단, 위는 쌍기둥 뒤의 깊은 벽
        rect(p, M, uc - 1.15, uc + 1.15, 2.6, 6.2, -0.08, "trim")
        rect(p, M, uc - 0.8, uc + 0.8, 3.0, 5.8, -0.16, "glass")
        rect(p, M, uc - 1.3, uc + 1.3, 9.6, 14.6, -0.14, "trim")
        rect(p, M, uc - 0.9, uc + 0.9, 10.0, 14.2, -0.22, "glass")
        panel(p, M, kit.circle(uc, 16.9, 0.95, 8), -0.14, "trim")
        panel(p, M, kit.circle(uc, 16.9, 0.6, 8), -0.22, "gold")
        return
    aw = min(3.3, bw - 1.7)
    panel(p, M, arch(aw + 0.8, 1.0, 5.0, aw / 2 + 0.4, 4, uc), -0.08, "trim")
    panel(p, M, arch(aw, 1.0, 5.0, aw / 2, 4, uc), -0.16, "glass")
    box5(p, M, uc - 0.32, uc + 0.32, 5.0 + aw / 2 - 0.2, 5.0 + aw / 2 + 0.75, -0.3, "trim")
    ww = min(2.0, bw - 2.6)
    rect(p, M, uc - ww / 2 - 0.38, uc + ww / 2 + 0.38, 9.0, 14.2, -0.08, "trim")
    rect(p, M, uc - ww / 2, uc + ww / 2, 9.4, 13.8, -0.16, "glass")
    box5(p, M, uc - ww / 2 - 0.6, uc + ww / 2 + 0.6, 8.65, 9.0, -0.38, "trim")
    extrude(p, M, [(uc - ww / 2 - 0.75, 14.35), (uc + ww / 2 + 0.75, 14.35), (uc, 15.3)], -0.42, 0.0, "trim")
    rect(p, M, uc - ww / 2 - 0.3, uc + ww / 2 + 0.3, 16.25, 18.75, -0.08, "trim")
    rect(p, M, uc - ww / 2 + 0.05, uc + ww / 2 - 0.05, 16.55, 18.45, -0.16, "glass")


def facade(p, a, b, style="std", statues=False, trims=True):
    L = math.dist(a, b)
    if L < 0.05:
        return
    M = wf(a, b)
    rect(p, M, 0, L, 0, H, 0, "stone")
    deep = 1.25 if style == "colon" else 0.0
    if trims:
        box5(p, M, -0.3, L + 0.3, 0, 1.0, -0.3, "shade")
        box5(p, M, -0.4 - deep, L + 0.4 + deep, Z1, Z1 + 0.65, -0.42 - deep, "trim")
        if style != "colon":
            box5(p, M, -0.25, L + 0.25, Z2, Z2 + 0.42, -0.26, "trim")
        box5(p, M, -0.7 - deep, L + 0.7 + deep, ZC, ZC + 0.9, -0.72 - deep, "trim")
        lbox(p, M, -0.45 - deep, L + 0.45 + deep, ZC + 0.9, PAR, -0.46 - deep, 0.3, "trim")
    if style == "plain" or L < 3.6:
        return
    n = max(1, round(L / BAY))
    bw = L / n
    if style == "colon":
        rect(p, M, 0.1, L - 0.1, Z1 + 0.65, ZC, -0.06, "shade")
    for i in range(n):
        uc = (i + 0.5) * bw
        if not in_pav(*W3(M, uc, 0.2)):
            bay(p, M, uc, bw, style)
    for i in range(n + 1):
        u = i * bw
        x, y = W3(M, u, 0.2)
        if in_pav(x, y):
            continue
        if style == "colon":
            for s in (-0.62, 0.62):
                if -0.2 < u + s < L + 0.2:
                    cx, cy = W3(M, u + s, -0.85)
                    prism(p, cx, cy, Z1 + 0.65, ZC, 0.4, "trim", 6)
                    prism(p, cx, cy, ZC - 0.7, ZC, 0.56, "trim", 6, r1=0.62)
        else:
            box5(p, M, u - 0.6, u + 0.6, 1.0, Z1, -0.24, "stone")
            box5(p, M, u - 0.45, u + 0.45, Z1 + 0.65, ZC, -0.3, "trim")
            if statues and 0 < i < n:
                sx, sy = W3(M, u, -0.05)
                statue(p, sx, sy, PAR, 1.0)


# ------------------------------------------------------------------ 지붕


def mansard_ring(p, O, T, z0, rise, ins, top, col="zinc"):
    """안마당을 두른 날개의 망사르 지붕: 바깥·안쪽 가파른 면 + 완만한 윗면."""
    O = ccw(O)
    O1, R, I1, I = inset(O, ins), inset(O, T / 2), inset(O, T - ins), inset(O, T)
    z1, z2 = z0 + rise, z0 + rise + top
    n = len(O)
    for i in range(n):
        j = (i + 1) % n
        for A, B, za, zb in ((O, O1, z0, z1), (O1, R, z1, z2), (R, I1, z2, z1), (I1, I, z1, z0)):
            upface(p, [(*A[i], za), (*A[j], za), (*B[j], zb), (*B[i], zb)], col)
        for A, B in ((O1, I1),):  # 가파른 면 꼭대기의 납작한 테
            pass
    return R, I, z2


def mansard_solid(p, O, z0, rise, ins, top, ins2, col="zinc"):
    O = ccw(O)
    O1, O2 = inset(O, ins), inset(O, ins2)
    z1, z2 = z0 + rise, z0 + rise + top
    n = len(O)
    for i in range(n):
        j = (i + 1) % n
        upface(p, [(*O[i], z0), (*O[j], z0), (*O1[j], z1), (*O1[i], z1)], col)
        upface(p, [(*O1[i], z1), (*O1[j], z1), (*O2[j], z2), (*O2[i], z2)], col)
    upface(p, [(*q, z2) for q in O2], col)


BLOCKS = []  # 다른 지붕 밑에 묻히는 지붕창을 빼기 위한 덩어리 목록


def buried(x, y, me):
    return any(b is not me and inside(b, x, y) for b in BLOCKS)


def dormers(p, a, b, z0, me, step=BAY):
    """지붕 가장자리 a → b (걸을 때 바깥이 왼쪽) 를 따라 지붕창."""
    L = math.dist(a, b)
    M = wf(a, b)
    n = max(1, round(L / step))
    for i in range(n):
        uc = (i + 0.5) * L / n
        x, y = W3(M, uc, 1.0)
        if in_pav(x, y, 1.2) or buried(x, y, me):
            continue
        box5(p, M, uc - 1.05, uc + 1.05, z0 + 0.2, z0 + 3.3, 0.3, "stone", w1=1.9)
        rect(p, M, uc - 0.6, uc + 0.6, z0 + 0.9, z0 + 2.9, 0.22, "glass")
        extrude(p, M, [(uc - 1.4, z0 + 3.3), (uc + 1.4, z0 + 3.3), (uc, z0 + 4.25)], 0.12, 2.1, "trim")


def chimneys(p, R, z, me, step=27.0):
    R = ccw(R)
    for i in range(len(R)):
        a, b = R[i], R[(i + 1) % len(R)]
        L = math.dist(a, b)
        M = wf(a, b)
        n = int(L / step)
        for k in range(n):
            u = (k + 0.5) * L / max(n, 1)
            x, y = W3(M, u, 0)
            if in_pav(x, y, 2.0) or buried(x, y, me):
                continue
            lbox(p, M, u - 1.5, u + 1.5, z - 1.0, z + 2.6, -0.7, 0.7, "stone", bev=0.15)
            lbox(p, M, u - 1.7, u + 1.7, z + 2.6, z + 3.0, -0.9, 0.9, "trim", bev=0.1)


def hip_glass(p, poly, z0, h, col="curtain", rib="white"):
    """안마당을 덮는 유리 지붕(납작한 꼭대기의 우진각)."""
    poly = ccw(poly)
    xs, ys = [q[0] for q in poly], [q[1] for q in poly]
    d = min(max(xs) - min(xs), max(ys) - min(ys)) * 0.3
    top = inset(poly, d)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        upface(p, [(*poly[i], z0), (*poly[j], z0), (*top[j], z0 + h), (*top[i], z0 + h)], col)
        M = wf(top[i], top[j], z0 + h)
        lbox(p, M, -0.2, math.dist(top[i], top[j]) + 0.2, -0.1, 0.3, -0.25, 0.25, rib)
    upface(p, [(*q, z0 + h) for q in top], col)


# ------------------------------------------------------------------ 파비용


def sqdome(p, M, W, D, z0, h, crest=True):
    """네모 돔(프랑스식 '앵페리알' 지붕): 아래는 가파르고 위로 갈수록 눕는다."""
    m = min(W, D) / 2
    lv = [(0.0, 0.0), (0.05, 0.2), (0.13, 0.42), (0.25, 0.62), (0.4, 0.8), (0.58, 0.93), (0.7, 1.0)]
    prev = None
    for s, t in lv:
        e = 0.5 + s * m
        z = z0 + t * h
        cur = [M @ Vector((u, z, w)) for u, w in ((e, e), (W - e, e), (W - e, D - e), (e, D - e))]
        if prev:
            for i in range(4):
                j = (i + 1) % 4
                upface(p, [prev[i], prev[j], cur[j], cur[i]], "zinc")
        prev = cur
    upface(p, prev, "zinc")
    e = 0.5 + 0.7 * m
    zt = z0 + h
    lbox(p, M, e - 0.3, W - e + 0.3, zt, zt + 0.35, e - 0.3, D - e + 0.3, "lead", bev=0.1)
    if crest:
        for u0, u1, w0, w1 in ((e, W - e, e - 0.12, e + 0.12), (e, W - e, D - e - 0.12, D - e + 0.12), (e - 0.12, e + 0.12, e, D - e), (W - e - 0.12, W - e + 0.12, e, D - e)):
            lbox(p, M, u0, u1, zt + 0.35, zt + 1.15, w0, w1, "gold")
        for u, w in ((e, e), (W - e, e), (W - e, D - e), (e, D - e)):
            x, y = W3(M, u, w)
            prism(p, x, y, zt + 0.3, zt + 1.6, 0.22, "gold", 6)
            ball(p, x, y, zt + 1.9, 0.42, "gold", 6, 3)


def decor(p, M, W, Hp, kind, clock=False):
    """파비용 한 면의 장식: 큰 아치문, 쌍기둥, 큰 창, 다락층, 박공."""
    cu = W / 2
    cz = min(11.0, W * 0.5)  # 가운데 구역 폭
    sz = (W - cz) / 2
    aw = min(4.6, cz - 5.6)
    for u0 in (0.0, W - 1.4):  # 모서리 붙임기둥
        box5(p, M, u0, u0 + 1.4, 1.1, Hp - 0.9, -0.4, "stone")
    # 아치문
    strip(p, M, arch(aw, 1.1, 4.8, aw / 2, 5, cu), arch(aw + 1.3, 1.1, 4.8, aw / 2 + 0.65, 5, cu), -0.45, 0.1, "trim")
    panel(p, M, arch(aw, 1.1, 4.8, aw / 2, 5, cu), -0.07, "dark")
    lbox(p, M, cu - aw * 0.4, cu + aw * 0.4, 1.1, 4.7, -0.22, 0.0, "pink", bev=0.08)
    rect(p, M, cu - 0.05, cu + 0.05, 1.1, 4.7, -0.26, "dark")
    for s in (-1, 1):
        x, y = W3(M, cu + s * 0.35, -0.3)
        ball(p, x, y, 2.8, 0.16, "gold", 6, 3)
    lbox(p, M, cu - 0.45, cu + 0.45, 4.8 + aw / 2 - 0.1, Z1, -0.6, 0.0, "trim", bev=0.12)
    # 쌍기둥 (아래층, 위층) 과 그 위 돌림띠
    c1, c2 = aw / 2 + 1.15, aw / 2 + 2.35
    for s in (-1, 1):
        ua, ub = sorted((cu + s * (c1 - 0.6), cu + s * (c2 + 0.6)))
        box5(p, M, ua, ub, 1.0, 2.0, -1.5, "stone")
        lbox(p, M, ua, ub, Z1 - 0.5, Z1 + 0.75, -1.55, 0.0, "trim", bev=0.14)
        lbox(p, M, ua, ub, ZC - 0.4, ZC + 1.0, -1.55, 0.0, "trim", bev=0.14)
        for c in (c1, c2):
            x, y = W3(M, cu + s * c, -0.9)
            prism(p, x, y, 2.0, Z1 - 0.5, 0.42, "trim", 6)
            prism(p, x, y, Z1 + 0.75, ZC - 0.4, 0.4, "trim", 6)
            prism(p, x, y, ZC - 1.0, ZC - 0.4, 0.5, "trim", 6, r1=0.62)
        if kind == "dome":
            x, y = W3(M, cu + s * (c1 + c2) / 2, -0.85)
            statue(p, x, y, ZC + 1.0, 1.55)
    # 2층 큰 아치창 + 발코니
    a2 = aw * 0.9
    strip(p, M, arch(a2, 9.0, 12.4, a2 / 2, 5, cu), arch(a2 + 1.0, 9.0, 12.4, a2 / 2 + 0.5, 5, cu), -0.35, 0.1, "trim")
    panel(p, M, arch(a2, 9.0, 12.4, a2 / 2, 5, cu), -0.08, "glass")
    lbox(p, M, cu - a2 / 2 - 0.8, cu + a2 / 2 + 0.8, Z1 + 0.6, 9.0, -0.8, 0.0, "trim", bev=0.12)
    rect(p, M, cu - a2 * 0.42, cu + a2 * 0.42, 16.2, 18.7, -0.08, "trim")
    rect(p, M, cu - a2 * 0.42 + 0.3, cu + a2 * 0.42 - 0.3, 16.5, 18.4, -0.16, "glass")
    box5(p, M, c1 - 0.6 + cu - 2 * (c1 - 0.6), cu + c1 - 0.6, Z2, Z2 + 0.42, -0.26, "trim")
    # 옆 구역: 보통 창 칸
    if sz >= 3.6:
        for s in (-1, 1):
            bay(p, M, cu + s * (cz / 2 + sz / 2 + 0.3), min(sz, 5.3), "std")
    # 다락층
    za, zb = ZC + 1.0, Hp - 0.9
    if zb - za > 5.5:
        vc = (za + zb) / 2 + 0.1
        r = min(1.9, (zb - za) * 0.3)
        ring(p, M, cu, vc, r, r + 0.5, -0.45, 0.1, "gold" if clock else "trim", 12)
        panel(p, M, kit.circle(cu, vc, r, 12), -0.1, "white" if clock else "glass")
        if clock:
            box5(p, M, cu - 0.09, cu + 0.09, vc, vc + r * 0.8, -0.2, "dark")
            box5(p, M, cu, cu + r * 0.55, vc - 0.09, vc + 0.09, -0.2, "dark")
            x, y = W3(M, cu, -0.2)
            ball(p, x, y, vc, 0.22, "gold", 6, 3)
        if sz >= 3.6:
            for s in (-1, 1):
                us = cu + s * (cz / 2 + sz / 2 + 0.3)
                rect(p, M, us - 1.25, us + 1.25, za + 1.0, zb - 1.0, -0.08, "trim")
                rect(p, M, us - 0.85, us + 0.85, za + 1.4, zb - 1.4, -0.16, "glass")
    else:
        for k in (-1, 0, 1):
            us = cu + k * (cz / 2 + sz / 2 + 0.3) if sz >= 3.6 else cu + k * W * 0.27
            rect(p, M, us - 1.0, us + 1.0, za + 0.7, zb - 0.6, -0.08, "trim")
            rect(p, M, us - 0.65, us + 0.65, za + 1.05, zb - 0.95, -0.16, "glass")
    # 박공
    if kind == "ped":
        gh = W * 0.15
        extrude(p, M, [(-0.6, Hp), (W + 0.6, Hp), (cu, Hp + gh)], -1.0, 0.8, "trim", bev=0.12)
        panel(p, M, [(1.6, Hp + 0.45), (W - 1.6, Hp + 0.45), (cu, Hp + gh - 0.6)], -1.08, "stone")
        ring(p, M, cu, Hp + gh * 0.4, gh * 0.12, gh * 0.24, -1.3, -1.0, "gold", 10)
        for u in (0.3, W - 0.3):
            x, y = W3(M, u, -0.2)
            urn(p, x, y, Hp, 1.3)
    elif kind == "dome":
        gw, gh = cz / 2 + 1.2, 3.0
        extrude(p, M, [(cu - gw, Hp), (cu + gw, Hp), (cu, Hp + gh)], -1.1, 0.6, "trim", bev=0.12)
        panel(p, M, [(cu - gw + 1.5, Hp + 0.45), (cu + gw - 1.5, Hp + 0.45), (cu, Hp + gh - 0.55)], -1.18, "stone")
        x, y = W3(M, cu, -1.3)
        ball(p, x, y, Hp + gh * 0.38, 0.5, "gold", 8, 4)
        x, y = W3(M, cu, -0.3)
        urn(p, x, y, Hp + gh - 0.1, 1.3, "gold")


def pavilion(pv):
    p, M, W, D, Hp, kind = pv["part"], pv["M"], pv["W"], pv["D"], pv["Hp"], pv["kind"]
    lbox(p, M, 0, W, 0, Hp, 0, D, "stone", bev=0.3)
    lbox(p, M, -0.35, W + 0.35, 0, 1.1, -0.35, D + 0.35, "shade", bev=0.15)
    for v0, v1, e in ((Z1, Z1 + 0.65, 0.5), (ZC, ZC + 1.0, 0.85), (Hp - 0.9, Hp, 0.95)):
        lbox(p, M, -e, W + e, v0, v1, -e, D + e, "trim", bev=0.16)
    c = [W3(M, 0, 0), W3(M, W, 0), W3(M, W, D), W3(M, 0, D)]
    F = [wf(c[i], c[(i + 1) % 4]) for i in range(4)]
    Wd = [W, D, W, D]
    for i in range(4):
        if i in pv["faces"]:
            decor(p, F[i], Wd[i], Hp, kind, pv["clock"] and i == 0)
        else:  # 장식 없는 면: 보통 창 칸 + 다락 창
            for u0 in (0.0, Wd[i] - 1.4):
                box5(p, F[i], u0, u0 + 1.4, 1.1, Hp - 0.9, -0.4, "stone")
            n = max(1, round((Wd[i] - 2.8) / 5.6))
            bw = (Wd[i] - 2.8) / n
            for k in range(n):
                uc = 1.4 + (k + 0.5) * bw
                bay(p, F[i], uc, bw, "std")
                if Hp - ZC > 7:
                    rect(p, F[i], uc - 1.1, uc + 1.1, ZC + 2.2, Hp - 2.0, -0.08, "trim")
                    rect(p, F[i], uc - 0.75, uc + 0.75, ZC + 2.6, Hp - 2.4, -0.16, "glass")
    if kind == "dome":
        h = pv["dome"]
        sqdome(p, M, W, D, Hp, h)
        for i in range(4):  # 돔 아래쪽의 둥근 지붕창
            if i in pv["faces"] or i == 2:
                uc = Wd[i] / 2
                for du in ((-Wd[i] * 0.27, Wd[i] * 0.27) if Wd[i] > 20 else (0.0,)):
                    if i in pv["faces"] and du == 0.0:
                        continue  # 가운데는 박공이 가림 → 양옆에만
                    lbox(p, F[i], uc + du - 1.5, uc + du + 1.5, Hp, Hp + 3.0, 0.7, 3.2, "stone", bev=0.25)
                    ring(p, F[i], uc + du, Hp + 1.55, 0.7, 1.1, 0.5, 0.8, "trim", 8)
                    panel(p, F[i], kit.circle(uc + du, Hp + 1.55, 0.7, 10), 0.62, "glass")
                if i in pv["faces"] and Wd[i] <= 20:
                    for du in (-Wd[i] * 0.3, Wd[i] * 0.3):
                        lbox(p, F[i], uc + du - 1.2, uc + du + 1.2, Hp, Hp + 2.6, 0.7, 2.8, "stone", bev=0.2)
                        panel(p, F[i], kit.circle(uc + du, Hp + 1.4, 0.65, 10), 0.62, "glass")
        for u0 in (1.0, W - 3.0):  # 높은 굴뚝
            lbox(p, M, u0, u0 + 2.0, Hp, Hp + h * 0.82, D / 2 - 2.2, D / 2 + 2.2, "stone", bev=0.2)
            lbox(p, M, u0 - 0.2, u0 + 2.2, Hp + h * 0.82, Hp + h * 0.82 + 0.5, D / 2 - 2.4, D / 2 + 2.4, "trim", bev=0.12)
    else:  # 낮은 지붕 + 난간 + 모서리 항아리
        for i in range(4):
            lbox(p, F[i], -0.3, Wd[i] + 0.3, Hp, Hp + 1.0, -0.3, 0.2, "trim", bev=0.1)
            x, y = W3(F[i], 0.0, 0.0)
            if kind == "corner":
                urn(p, x, y, Hp + 1.0, 1.4)
        m = min(W, D) / 2
        lo = [M @ Vector((u, Hp + 0.6, w)) for u, w in ((0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, D - 0.6), (0.6, D - 0.6))]
        e = m * 0.72
        hi = [M @ Vector((u, Hp + 3.4, w)) for u, w in ((e, e), (W - e, e), (W - e, D - e), (e, D - e))]
        for i in range(4):
            upface(p, [lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]], "zinc")
        upface(p, hi, "zinc")


# ------------------------------------------------------------------ 조립


def main():
    kit.reset_scene()
    names = ["Denon_Court", "Denon_Seine", "CC_West", "Rich_Court", "Rich_Rivoli", "CC_North", "CC_East", "CC_South", "CC_Court", "Roof_CC", "Roof_Denon", "Roof_Rich", "Terrace", "Pav_Denon", "Pav_Rich", "Pav_Horloge", "Pav_CC_East", "Pav_CC_N", "Pav_CC_S", "Pav_Rivoli", "Pav_Seine"]
    P = {n: Part(n) for n in names}

    # 파비용 자리 (윤곽 꼭짓점 번호 기준)
    add_pav(P["Pav_Denon"], 13, 22, -1.6, 0.0, 2.3, 18, "dome", faces=(0, 3))  # 몰리앵
    add_pav(P["Pav_Denon"], 23, 40, 0.0, 0.0, 4.4, 18, "dome", dome=10.5)  # 드농
    add_pav(P["Pav_Denon"], 41, 54, 0.0, 0.0, 2.5, 18, "dome")  # 다뤼
    add_pav(P["Pav_Rich"], 88, 98, 0.0, 0.0, 3.0, 18, "dome")  # 콜베르
    add_pav(P["Pav_Rich"], 99, 116, 0.0, 0.0, 4.3, 18, "dome", dome=10.5)  # 리슐리외
    add_pav(P["Pav_Rich"], 116, 117, math.dist(RING[116], RING[117]) - 24.0, 0.0, 2.3, 21, "dome", faces=(0, 1, 2))  # 튀르고
    add_pav(P["Pav_Horloge"], 64, 78, 6.0, -6.0, 6.3, 22.8, "dome", faces=(0, 2), Hp=30.0, dome=12.0, clock=True)  # 시계관(쉴리)
    add_pav(P["Pav_CC_East"], 144, 159, 0.0, 0.0, 3.8, 22.5, "ped", faces=(0, 2))  # 열주랑 가운데
    add_pav(P["Pav_CC_East"], 141, 142, 0.0, 0.0, 0.6, 20.2, "corner", faces=(0, 3))
    add_pav(P["Pav_CC_East"], 162, 163, 0.0, 0.0, 0.6, 20.0, "corner", faces=(0, 1))
    add_pav(P["Pav_CC_S"], 167, 169, -1.6, 22.0, 0.7, 22.5, "ped", faces=(0, 2))
    add_pav(P["Pav_CC_N"], 133, 134, -1.0, 23.4, 0.7, 22.5, "ped", faces=(0, 2))
    add_pav(P["Pav_CC_S"], 174, 175, 0.0, 0.0, 0.6, 20.0, "corner", faces=(0, 1))
    add_pav(P["Pav_CC_N"], 127, 128, 0.0, 0.0, 0.6, 20.0, "corner", faces=(0, 3))
    L = math.dist(RING[123], RING[124])
    add_pav(P["Pav_Rivoli"], 123, 124, -0.6, 19.0, 0.8, 18, "dome", faces=(0, 3))  # 리볼리 쪽 두 모서리
    add_pav(P["Pav_Rivoli"], 123, 124, L - 19, L + 0.6, 0.8, 18, "dome", faces=(0, 1))
    L = math.dist(RING[184], RING[185])
    add_pav(P["Pav_Seine"], 184, 185, L - 6, L + 12, 2.2, 17, "dome")  # 센 강 쪽 문
    add_pav(P["Pav_Seine"], 182, 183, -1.6, 19.0, 0.7, 18, "dome", faces=(0, 3))
    L = math.dist(RING[190], RING[191])
    add_pav(P["Pav_Seine"], 190, 191, L - 20, L + 5.8, 0.7, 19, "dome", faces=(0, 1))

    # 덩어리(지붕) 윤곽
    OC = [(34.5, -82.5), (199.8, -70.9), (187.2, 90.8), (25.6, 79.6)]  # 쿠르 카레 바깥
    IC = inset(OC, 22.0)  # 쿠르 카레 안마당
    DB = [(-184.2, -145.4), (25.8, -133.1), (20.1, -61.4), (-183.6, -69.4)]  # 드농 덩어리
    RB = [(-114.4, 61.2), (14.4, 65.9), (10.3, 131.6), (-56.8, 135.0), (-114.2, 110.7)]  # 리슐리외 덩어리
    W1 = [(-188.1, 57.8), (-106.0, 61.7), (-106.0, 81.3), (-188.8, 78.6)]  # 북서쪽 얇은 날개
    LS = [(14.0, -73.5), (40.0, -71.5), (40.0, -59.4), (14.0, -60.6)]  # 드농 ↔ 쿠르 카레 이음
    LN = [(8.0, 66.1), (34.0, 67.7), (33.0, 78.9), (8.0, 77.8)]
    BLOCKS.extend([OC, DB, RB, W1, LS, LN])
    Q = inset(DB, 18.0)
    bt = lambda t: lerp(Q[0], Q[1], t)
    tp = lambda t: lerp(Q[3], Q[2], t)
    lefuel = [bt(0.0), bt(0.33), tp(0.33), tp(0.0)]
    visconti = [bt(0.43), bt(0.68), tp(0.68), tp(0.43)]
    sphinx = [bt(0.76), bt(1.0), tp(1.0), tp(0.76)]

    # 벽: 실제 윤곽의 변마다
    def region(i):
        if 13 <= i <= 59:
            return "Denon_Court"
        if 60 <= i <= 82:
            return "CC_West"
        if 83 <= i <= 116:
            return "Rich_Court"
        if 117 <= i <= 125:
            return "Rich_Rivoli"
        if 126 <= i <= 141:
            return "CC_North"
        if 142 <= i <= 162:
            return "CC_East"
        if 163 <= i <= 176:
            return "CC_South"
        return "Denon_Seine"

    for i in range(NR):
        a, b = RING[i], RING[(i + 1) % NR]
        style = "colon" if 143 <= i <= 160 and math.dist(a, b) > 5 else "std"
        facade(P[region(i)], a, b, style, statues=13 <= i <= 116)
    for i in range(4):
        facade(P["CC_Court"], IC[i], IC[(i + 1) % 4], "std")
        facade(P["Denon_Seine"], lefuel[i], lefuel[(i + 1) % 4], "std")

    # 테라스(벽 꼭대기를 덮는 판): 윤곽에서 안마당 둘을 뺀 모양
    loops = [[Vector(q) for q in RING], [Vector(q) for q in IC], [Vector(q) for q in lefuel]]
    flat = [q for lp in loops for q in lp]
    T = P["Terrace"]
    for tri in tessellate_polygon([[Vector((q.x, q.y, 0)) for q in lp] for lp in loops]):
        upface(T, [(flat[k].x, flat[k].y, H) for k in tri], "lead")

    # 지붕
    rc, rd, rr = P["Roof_CC"], P["Roof_Denon"], P["Roof_Rich"]
    R, I, z = mansard_ring(rc, inset(OC, 1.6), 22.0 - 3.2, H, 2.6, 1.5, 0.9)
    chimneys(rc, R, z, OC, 33.0)
    O = inset(DB, 1.5)
    R, I, z = mansard_ring(rd, O, 18.0 - 2.7, H, 5.0, 2.1, 0.9)
    for i in range(4):
        dormers(rd, O[(i + 1) % 4], O[i], H, DB)
    dormers(rd, lerp(I[0], I[1], 0.0), lerp(I[0], I[1], 0.33), H, DB)
    dormers(rd, lerp(I[3], I[2], 0.33), lerp(I[3], I[2], 0.0), H, DB)
    chimneys(rd, R, z, DB)
    for t0, t1 in ((0.33, 0.43), (0.68, 0.76)):  # 안마당 사이 가로 날개
        e = 0.007
        b0, b1, t0_, t1_ = bt(t0 + e), bt(t1 - e), tp(t0 + e), tp(t1 - e)
        mansard_solid(rd, [lerp(b0, t0_, -0.2), lerp(b1, t1_, -0.2), lerp(b1, t1_, 1.2), lerp(b0, t0_, 1.2)], H, 4.9, 2.1, 0.8, 4.5)
    hip_glass(T, inset(visconti, -1.0), H + 0.3, 2.0)
    hip_glass(T, inset(sphinx, -1.0), H + 0.3, 3.2)
    O = inset(RB, 1.5)
    R, I, z = mansard_ring(rr, O, 17.0 - 2.5, H, 5.0, 2.1, 0.9)
    for i in range(5):
        dormers(rr, O[(i + 1) % 5], O[i], H, RB)
    chimneys(rr, R, z, RB)
    for x0, x1, y0, y1 in ((-74.0, -62.0, 70.0, 122.0), (-32.0, -20.0, 71.5, 126.0)):
        mansard_solid(rr, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], H, 4.9, 2.1, 0.8, 4.5)
    hip_glass(T, inset(RB, 16.0), H + 0.3, 3.4)
    O = inset(W1, 1.5)
    mansard_solid(rr, O, H, 5.0, 2.1, 0.9, 6.5)
    dormers(rr, O[1], O[0], H, W1)
    dormers(rr, O[3], O[2], H, W1)
    chimneys(rr, [lerp(O[0], O[3], 0.5), lerp(O[1], O[2], 0.5)], H + 5.9, W1)
    mansard_solid(rd, inset(LS, 1.5), H, 4.9, 2.1, 0.8, 3.6)
    mansard_solid(rr, inset(LN, 1.5), H, 4.9, 2.1, 0.8, 3.4)

    for pv in PAVS:
        pavilion(pv)

    kit.finish(
        P,
        ID,
        views={
            "front": ((-300, -370, 250), (0, -15, 0), 42),
            "back": ((330, 350, 250), (10, 10, 0), 42),
            "court": ((-215, -8, 55), (20, 4, 10), 30),  # 피라미드 마당에서 시계관 쪽
            "close": ((-70, -5, 20), (-96, -66, 15), 32),  # 드농 파비용 가까이
            "east": ((300, 60, 45), (190, 15, 12), 32),  # 열주랑
            "clock": ((-45, 4, 24), (30, 4, 20), 35),
        },
    )


main()
