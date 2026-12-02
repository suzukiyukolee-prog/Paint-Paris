"""
라 사마리텐 백화점 (슬롯 id: La_Samaritaine) 을 코드로 짓기.
실행:  python tools/blender/la_samaritaine.py [--render 폴더] [--views front,back,close] [--nobake]

배치(슬롯 좌표): 센 강 쪽 아르데코 정면이 -X 를 봄(모서리가 깎인 짧은 변). 그 뒤 +X 쪽은 초록 철골의
아르누보 건물, -Y 변이 모네 거리(rue de la Monnaie), 가운데에 유리 지붕. 단위 m.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, ball, box, extrude, lbox, prism, ring, strip, wf
from mathutils import Matrix, Vector

ID = "La_Samaritaine"
I = Matrix.Identity(4)
PERP = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))  # (바깥, 위, 벽 따라) 좌표

# 바닥 윤곽 (시계 방향, kit_data.rings 를 조금 다듬은 것)
DECO = [(-29.6, -22.9), (-54.0, -17.7), (-58.7, -11.2), (-55.5, 28.4), (-49.6, 33.8), (-29.6, 33.8)]
NOUV = [(-29.6, 33.8), (56.5, 33.8), (58.8, -33.8), (-29.6, -22.9)]
H_D = 27.0  # 아르데코 처마
H_N = 26.0  # 아르누보 처마
TOWERS = [((-53.76, -12.57), (-0.81, -0.586)), ((-50.39, 28.74), (-0.675, 0.7375))]  # (중심, 바깥 방향)
TR = 5.0
SX, SY = 0.983, 0.972  # 차양·처마가 튀어나오는 만큼 몸통을 살짝 줄여 슬롯 상자에 맞춤
DECO = [(x * SX, y * SY) for x, y in DECO]
NOUV = [(x * SX, y * SY) for x, y in NOUV]
TOWERS = [((x * SX, y * SY), n) for (x, y), n in TOWERS]


def inset(poly, d):
    """시계 방향 볼록 다각형을 안쪽으로 d 만큼 줄임(음수면 키움)."""
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        t = (b - a).normalized()
        nin = Vector((t.y, -t.x))  # 시계 방향이면 오른쪽이 안
        lines.append((a + nin * d, t))
    out = []
    for i in range(n):
        (p0, t0), (p1, t1) = lines[i - 1], lines[i]
        den = t0.x * t1.y - t0.y * t1.x
        s = ((p1.x - p0.x) * t1.y - (p1.y - p0.y) * t1.x) / den
        q = p0 + t0 * s
        out.append((q.x, q.y))
    return out


def slab(p, poly, z0, z1, col, bev=0.0):
    extrude(p, I, poly, z0, z1, col, bev=bev)


def frustum(p, lo_poly, hi_poly, z0, z1, col, top=None):
    lo = [(x, y, z0) for x, y in lo_poly]
    hi = [(x, y, z1) for x, y in hi_poly]
    n = len(lo)
    for i in range(n):
        j = (i + 1) % n
        p.face([lo[i], lo[j], hi[j], hi[i]], col)
    p.face(hi, top or col, flip=True)


def segarc(W, v0, rise, n=6, uc=0.0, base=None):
    """활꼴 아치 윤곽: 폭 W, 아치 시작 높이 v0, 솟은 높이 rise. base 를 주면 아래 두 점까지 붙임."""
    R = (W * W / 4 + rise * rise) / (2 * rise)
    a = math.asin(min(1.0, W / 2 / R))
    if rise > W / 2:
        a = math.pi - a
    pts = [(uc - R * math.sin(a - 2 * a * i / n) * 1.0, v0 + rise - R + R * math.cos(a - 2 * a * i / n)) for i in range(n + 1)]
    if base is not None:
        pts = [(uc - W / 2, base)] + pts + [(uc + W / 2, base)]
    return pts


def dome(p, cx, cy, z0, r, h, col, n=16, k=5):
    prev = None
    for j in range(k + 1):
        phi = math.pi / 2 * j / k
        rr, z = r * math.cos(phi), z0 + h * math.sin(phi)
        cur = [Vector((cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n), z)) for i in range(n)]
        if prev:
            for i in range(n):
                q = (i + 1) % n
                if j == k:
                    p.face([prev[i], prev[q], cur[0]], col)
                else:
                    p.face([prev[i], prev[q], cur[q], cur[i]], col)
        prev = cur


def awning(p, M, u0, u1, v, out=1.7, drop=1.1):
    """분홍 차양: 벽에서 비스듬히 내려오는 쐐기 + 앞 드림."""
    Mp = M @ PERP
    extrude(p, Mp, [(-0.05, v), (out, v - drop), (out, v - drop - 0.45), (-0.05, v - 0.5)], u0, u1, "awning")
    lbox(p, M, u0 - 0.08, u1 + 0.08, v - 0.05, v + 0.22, -0.3, 0.1, "trim", bev=0.06)


def fan(p, M, uc, v, s=1.0, w0=-0.5):
    """아르데코 금빛 부채 장식: 가운데가 높은 계단꼴 깃 다섯."""
    for k, (du, h) in enumerate(((0, 2.6), (-0.62, 1.9), (0.62, 1.9), (-1.24, 1.2), (1.24, 1.2))):
        lbox(p, M, uc + (du - 0.26) * s, uc + (du + 0.26) * s, v, v + h * s, w0 + 0.06 * abs(du), 0.1, "gold", bev=0.07 if k == 0 else 0.0)


def shop(p, M, uc, W, door=False):
    """1층 진열창: 활꼴 아치 유리 + 테두리 + 받침."""
    v0, hs, rise = 0.9, 4.9, 1.3
    a = segarc(W, hs, rise, 6, uc, base=v0)
    extrude(p, M, a, -0.07, 0.3, "glass")
    strip(p, M, a, segarc(W + 0.7, hs, rise + 0.3, 6, uc, base=v0), -0.28, 0.15, "trim")
    lbox(p, M, uc - W / 2, uc + W / 2, v0 - 0.1, v0 + 0.75, -0.12, 0.2, "dark")
    for du in ((-W / 6, W / 6) if not door else (-W / 4, 0, W / 4)):
        lbox(p, M, uc + du - 0.07, uc + du + 0.07, v0, hs + rise * 0.8, -0.1, 0.2, "dark")
    lbox(p, M, uc - W / 2, uc + W / 2, hs - 0.1, hs + 0.08, -0.1, 0.2, "dark")


def deco_wall(p, M, u0, bays, door=None):
    """아르데코 벽: 돌기둥 사이마다 진열창·차양, 3층 높이 세로창, 금 장식."""
    u = u0
    L = sum(bays)
    lbox(p, M, u0, u0 + L, 0, 0.8, -0.3, 0.2, "shade", bev=0.14)
    lbox(p, M, u0, u0 + L, 7.1, 7.9, -0.75, 0.2, "trim", bev=0.16)
    lbox(p, M, u0, u0 + L, H_D - 0.9, H_D, -0.9, 0.2, "trim", bev=0.18)
    lbox(p, M, u0, u0 + L, H_D - 1.5, H_D - 0.9, -0.6, 0.2, "trim", bev=0.1)
    for k, bw in enumerate(bays + [0]):
        lbox(p, M, u - 0.62, u + 0.62, 0, H_D - 1.4, -0.6, 0.3, "stone", bev=0.2)  # 기둥
        lbox(p, M, u - 0.72, u + 0.72, 0, 1.1, -0.72, 0.3, "shade", bev=0.14)
        lbox(p, M, u - 0.22, u + 0.22, 8.6, H_D - 2.4, -0.82, 0.0, "trim", bev=0.1)  # 기둥 가운데 세로 띠
        lbox(p, M, u - 0.3, u + 0.3, 5.2, 6.9, -0.85, 0.0, "gold", bev=0.1)  # 1층 금 등
        lbox(p, M, u - 0.4, u + 0.4, H_D - 4.2, H_D - 2.2, -0.9, 0.0, "gold", bev=0.1)
        if not bw:
            break
        uc = u + bw / 2
        u += bw
        W = bw - 1.9
        is_door = door == k
        shop(p, M, uc, W, is_door)
        if is_door:
            # 정문: 유리문 넷 + 금테 청록 부채꼴 캐노피
            for du in (-1.5, 0, 1.5):
                lbox(p, M, uc + du - 0.09, uc + du + 0.09, 0.2, 4.9, -0.16, 0.2, "gold")
            lbox(p, M, uc - W / 2, uc + W / 2, 0.0, 0.9, -0.05, 0.25, "glass")
            lbox(p, M, uc - W / 2 - 0.9, uc + W / 2 + 0.9, 4.75, 5.15, -3.6, 0.1, "gold", bev=0.12)
            for wv in (-3.5, -1.8):
                a_in = segarc(W + 0.6, 5.15, 2.3, 8, uc, base=5.15)
                extrude(p, M, a_in, wv, wv + 0.25, "glass")
                strip(p, M, a_in[1:-1], segarc(W + 1.6, 5.15, 2.75, 8, uc), wv - 0.12, wv + 0.37, "gold")
                for t in (-0.3, -0.15, 0, 0.15, 0.3):
                    lbox(p, M, uc + t * W - 0.08, uc + t * W + 0.08, 5.15, 5.15 + 2.3 * (1 - (t * 2) ** 2) + 0.2, wv - 0.1, wv + 0.3, "gold")
            a_in = segarc(W + 0.6, 5.15, 2.3, 8)
            for i in range(8):  # 캐노피 유리 지붕 (두 부채꼴 사이)
                (ua, va), (ub, vb) = a_in[i], a_in[i + 1]
                P = [M @ Vector((uc + ua, va + 0.02, -3.4)), M @ Vector((uc + ub, vb + 0.02, -3.4)), M @ Vector((uc + ub, vb + 0.02, -1.7)), M @ Vector((uc + ua, va + 0.02, -1.7))]
                p.face(P, "glass")
            for s in (-1, 1):
                kit.column(p, *(M @ Vector((uc + s * (W / 2 + 0.5), 0, -3.2)))[:2], 0, 4.75, 0.28, "gold")
        else:
            awning(p, M, uc - W / 2 - 0.25, uc + W / 2 + 0.25, 5.0)
        # 세로창 (3개 층을 하나로 묶음)
        gw = bw - 2.2
        lbox(p, M, uc - gw / 2, uc + gw / 2, 8.9, 22.6, -0.07, 0.3, "glass")
        lbox(p, M, uc - gw / 2 - 0.3, uc + gw / 2 + 0.3, 8.5, 8.95, -0.5, 0.2, "trim", bev=0.1)
        for s in (-1, 1):
            lbox(p, M, uc + s * (gw / 2 + 0.15) - 0.15, uc + s * (gw / 2 + 0.15) + 0.15, 8.9, 22.6, -0.3, 0.2, "trim")
        nm = 2 if gw > 4.4 else 1
        for i in range(nm):
            um = uc - gw / 2 + (i + 1) * gw / (nm + 1)
            lbox(p, M, um - 0.11, um + 0.11, 8.9, 22.6, -0.2, 0.2, "trim")
        for v in (13.2, 17.9):  # 층 사이 금빛 판
            lbox(p, M, uc - gw / 2, uc + gw / 2, v, v + 0.9, -0.14, 0.2, "gilt")
        for v in (11.0, 15.6, 20.3):
            lbox(p, M, uc - gw / 2, uc + gw / 2, v, v + 0.14, -0.1, 0.2, "trim")
        a = segarc(gw + 0.6, 22.6, 0.9, 5, uc, base=22.6)
        extrude(p, M, a, -0.4, 0.2, "trim")
        fan(p, M, uc, 22.7, 0.95 if is_door else 0.78)


def deco(pf, ps, pr):
    slab(ps, DECO, 0, H_D, "stone")
    E = [(DECO[i], DECO[(i + 1) % 6]) for i in range(6)]
    # 강변 정면 (-X): 가운데 넓은 정문 칸
    M = wf(*E[2])
    L = math.dist(*E[2])
    side = (L - 12.0 - 8.4) / 4
    deco_wall(pf, M, 6.0, [side, side, 8.4, side, side], door=2)
    uc = L / 2
    # 계단처럼 올라가는 윗부분 (가운데가 가장 높음)
    for hw, v0, v1, w1 in ((uc - 6.0, H_D, 29.4, 3.2), (9.4, 29.4, 32.2, 3.0), (5.6, 32.2, 34.9, 2.8), (2.6, 34.9, 37.2, 2.6)):
        lbox(pf, M, uc - hw, uc + hw, v0 - 0.3, v1, -0.1, w1, "stone", bev=0.25)
        lbox(pf, M, uc - hw - 0.15, uc + hw + 0.15, v1 - 0.45, v1, -0.3, w1 + 0.1, "trim", bev=0.12)
        for s in (-1, 1):
            if hw > 3:
                lbox(pf, M, uc + s * (hw - 0.9) - 0.32, uc + s * (hw - 0.9) + 0.32, v0, v1 + 1.3, -0.38, 0.5, "gold", bev=0.1)
    for du, top in ((0, 39.2), (-1.0, 38.2), (1.0, 38.2), (-2.0, 37.6), (2.0, 37.6)):  # 꼭대기 금 깃
        lbox(pf, M, uc + du - 0.36, uc + du + 0.36, 30.2, top, -0.42 + 0.05 * abs(du), 0.6, "gold", bev=0.12)
    for du in (-7.4, -4.2, 4.2, 7.4):  # 윗단 작은 창
        lbox(pf, M, uc + du - 0.8, uc + du + 0.8, 29.9, 31.5, -0.16, 0.2, "glass")
        lbox(pf, M, uc + du - 0.95, uc + du + 0.95, 29.6, 29.9, -0.3, 0.2, "trim")
    for i in range(10):
        ux = 7.0 + i * (L - 14.0) / 9
        if abs(ux - uc) > 3.0:
            lbox(pf, M, ux - 0.7, ux + 0.7, 27.5, 28.8, -0.16, 0.2, "glass")
    for du in (-3.6, 3.6):
        lbox(pf, M, uc + du - 0.7, uc + du + 0.7, 32.6, 34.2, -0.16, 0.2, "glass")
    # 옆면
    M1 = wf(*E[0])
    deco_wall(ps, M1, 0.9, [6.1, 6.1, 6.1])
    M5 = wf(*E[4])
    deco_wall(ps, M5, 5.6, [4.6, 4.6, 4.6])
    for Ms, u0, u1 in ((M1, 0.2, 19.6), (M5, 5.3, 19.8)):
        lbox(ps, Ms, u0, u1, H_D - 0.3, 29.4, 0.6, 3.2, "stone", bev=0.25)
        lbox(ps, Ms, u0, u1, 29.0, 29.5, 0.4, 3.3, "trim", bev=0.12)
        for i in range(4):
            ux = u0 + 2.2 + i * (u1 - u0 - 4.4) / 3
            lbox(ps, Ms, ux - 0.7, ux + 0.7, 27.5, 28.7, 0.52, 0.8, "glass")
    # 뒤쪽 군청 지붕 + 지붕창
    frustum(pr, inset(DECO, 2.2), inset(DECO, 5.6), 29.3, 34.4, "roof")
    frustum(pr, inset(DECO, 5.6), inset(DECO, 10.5), 34.4, 36.6, "roof", top="zinc")
    slab(pr, inset(DECO, 5.3), 34.2, 34.7, "trim", bev=0.15)
    c = inset(DECO, 10.5)
    for i in range(len(c)):  # 지붕 꼭대기 금 난간 구슬
        ball(pr, c[i][0], c[i][1], 37.0, 0.45, "gold", 6, 3)
    slab(pr, inset(DECO, 1.0), H_D - 0.2, H_D + 0.1, "zinc")
    for Ms, us in ((M, (9.0, 30.8)), (M1, (5.0, 12.0)), (M5, (9.0, 15.5))):
        for ux in us:
            lbox(pr, Ms, ux - 1.3, ux + 1.3, 29.5, 32.4, 2.6, 5.4, "roof", bev=0.3)
            lbox(pr, Ms, ux - 1.45, ux + 1.45, 29.5, 32.6, 2.45, 2.8, "stone", bev=0.15)
            extrude(pr, Ms, segarc(1.9, 31.4, 0.6, 4, ux, base=30.1), 2.3, 2.6, "glass")
            lbox(pr, Ms, ux - 1.6, ux + 1.6, 32.5, 32.9, 2.3, 5.3, "glass", bev=0.15)


def towers(p):
    for (cx, cy), (nx, ny) in TOWERS:
        prism(p, cx, cy, 0, 30.0, TR, "stone", 16)
        prism(p, cx, cy, 0, 0.9, TR + 0.3, "shade", 16, bev=0.14)
        for z0, z1, dr in ((7.1, 7.9, 0.55), (H_D - 1.5, H_D - 0.9, 0.45), (H_D - 0.9, H_D, 0.75), (29.6, 30.4, 0.5)):
            prism(p, cx, cy, z0, z1, TR + dr, "trim", 16, bev=0.14)
        a0 = math.atan2(ny, nx)
        for k in range(-2, 3):
            a = a0 + k * math.radians(45)
            c, s = math.cos(a), math.sin(a)
            Rf = TR * math.cos(math.pi / 16)
            P = (cx + Rf * c, cy + Rf * s)
            M = wf((P[0] - s * 1.5, P[1] + c * 1.5), (P[0] + s * 1.5, P[1] - c * 1.5))  # u 0..3, 가운데 1.5
            if abs(k) < 2:
                shop(p, M, 1.5, 2.4)
                awning(p, M, 0.1, 2.9, 5.0, out=1.4)
            for v0, v1 in ((9.2, 12.6), (14.0, 17.4), (18.8, 22.2)):
                lbox(p, M, 0.7, 2.3, v0, v1, -0.06, 0.3, "glass")
                lbox(p, M, 0.5, 2.5, v0 - 0.35, v0, -0.3, 0.2, "trim", bev=0.08)
                lbox(p, M, 0.5, 2.5, v1, v1 + 0.3, -0.25, 0.2, "trim", bev=0.08)
                lbox(p, M, 1.44, 1.56, v0, v1, -0.14, 0.2, "trim")
            fan(p, M, 1.5, 22.6, 0.55, w0=-0.4)
            lbox(p, M, 0.75, 2.25, 27.4, 29.0, -0.06, 0.3, "glass")
            # 기둥 사이 금 세로 띠
            a2 = a + math.radians(22.5)
            if k < 2:
                prism(p, cx + (TR + 0.05) * math.cos(a2), cy + (TR + 0.05) * math.sin(a2), 8.6, 24.6, 0.3, "trim", 6)
                ball(p, cx + (TR + 0.1) * math.cos(a2), cy + (TR + 0.1) * math.sin(a2), 25.0, 0.42, "gold", 6, 3)
        # 북 + 청록 돔 + 금 꼭대기
        prism(p, cx, cy, 30.4, 32.6, TR - 0.7, "stone", 16)
        for i in range(8):
            a = a0 + i * math.pi / 4
            c, s = math.cos(a), math.sin(a)
            Rf = (TR - 0.7) * math.cos(math.pi / 16)
            P = (cx + Rf * c, cy + Rf * s)
            M = wf((P[0] - s, P[1] + c), (P[0] + s, P[1] - c))
            extrude(p, M, segarc(1.3, 31.9, 0.4, 3, 1.0, base=30.8), -0.08, 0.3, "glass")
        prism(p, cx, cy, 32.6, 33.2, TR - 0.3, "trim", 16, bev=0.14)
        dome(p, cx, cy, 33.2, TR - 0.75, 4.4, "glass", 16, 5)
        for i in range(8):  # 돔 금 갈비
            a = a0 + i * math.pi / 4 + math.pi / 8
            Mr = wf((cx, cy), (cx + math.cos(a), cy + math.sin(a)))
            A = [((TR - 0.75) * math.cos(math.pi / 2 * j / 5), 33.2 + 4.4 * math.sin(math.pi / 2 * j / 5)) for j in range(6)]
            B = [((TR - 0.5) * math.cos(math.pi / 2 * j / 5), 33.2 + 4.65 * math.sin(math.pi / 2 * j / 5)) for j in range(6)]
            strip(p, Mr, A, B, -0.12, 0.12, "gold")
        prism(p, cx, cy, 37.5, 38.1, 0.95, "gold", 8, r1=0.6)
        ball(p, cx, cy, 38.7, 0.75, "gold", 8, 4)
        prism(p, cx, cy, 39.2, 40.4, 0.16, "gold", 6, r1=0.05)


def flower(p, M, uc, vc, r, w=-0.2, halo=True):
    extrude(p, M, kit.circle(uc, vc, r, 8), w, 0.1, "pink")
    extrude(p, M, kit.circle(uc, vc, r * 0.42, 6), w - 0.1, 0.1, "gold")
    if halo:
        ring(p, M, uc, vc, r * 1.2, r * 1.5, w + 0.06, 0.1, "gold", 10)


def nouveau_wall(p, M, L, n, door=None):
    """아르누보 벽: 초록 철 기둥, 큰 유리 칸, 꽃무늬 띠."""
    bw = L / n
    lbox(p, M, 0, L, 0, 0.7, -0.3, 0.2, "green", bev=0.12)
    lbox(p, M, 0, L, 6.3, 6.7, -0.55, 0.2, "green", bev=0.1)
    lbox(p, M, 0, L, 8.3, 8.75, -0.5, 0.2, "green", bev=0.1)
    lbox(p, M, 0, L, 6.7, 8.3, -0.12, 0.2, "floral")  # 꽃무늬 띠 (받은 그림)
    lbox(p, M, 0, L, 22.6, 24.9, -0.12, 0.2, "floral")  # 위 꽃무늬 띠 (받은 그림)
    lbox(p, M, 0, L, 24.9, 25.4, -0.6, 0.2, "green", bev=0.1)
    lbox(p, M, 0, L, 25.4, H_N, -0.95, 0.2, "green", bev=0.16)
    for k in range(n + 1):
        u = k * bw
        lbox(p, M, u - 0.5, u + 0.5, 0, 25.2, -0.6, 0.2, "green", bev=0.16)
        lbox(p, M, u - 0.65, u + 0.65, 0, 1.2, -0.75, 0.2, "green", bev=0.12)
        lbox(p, M, u - 0.62, u + 0.62, 21.6, 22.4, -0.78, 0.0, "gold", bev=0.12)
        ball(p, *(M @ Vector((u, 26.5, -0.5))), 0.5, "gold", 6, 3)
        prism(p, *(M @ Vector((u, 0, -0.5)))[:2], H_N, 26.2, 0.36, "green", 6)
        if k == n:
            break
        uc = u + bw / 2
        W = bw - 1.5
        # 1층 진열창
        lbox(p, M, uc - W / 2, uc + W / 2, 0.7, 6.3, -0.07, 0.3, "glass")
        lbox(p, M, uc - W / 2, uc + W / 2, 0.7, 1.3, -0.12, 0.2, "dark")
        if door == k:
            lbox(p, M, uc - 1.5, uc + 1.5, 0.2, 4.4, -0.2, 0.2, "pink", bev=0.08)
            lbox(p, M, uc - 0.06, uc + 0.06, 0.2, 4.4, -0.26, 0.2, "dark")
            for s in (-1, 1):
                ball(p, *(M @ Vector((uc + s * 0.35, 2.3, -0.3))), 0.14, "gold", 6, 3)
        for du in (-W / 6, W / 6):
            lbox(p, M, uc + du - 0.07, uc + du + 0.07, 1.3 if door != k else 4.4, 6.3, -0.12, 0.2, "green")
        awning(p, M, uc - W / 2 - 0.1, uc + W / 2 + 0.1, 5.3, out=1.6, drop=1.0)
        # 아래 꽃무늬 띠: 분홍 꽃 + 금 고리
        flower(p, M, uc, 7.5, 0.5)
        for s in (-1, 1):
            extrude(p, M, kit.circle(uc + s * W * 0.3, 7.5, 0.3, 6), -0.2, 0.1, "gold")
            extrude(p, M, kit.circle(uc + s * W * 0.43, 7.5, 0.22, 6), -0.2, 0.1, "pink")
        # 큰 유리 칸 (활꼴 아치)
        a = segarc(W, 19.6, 2.3, 6, uc, base=8.75)
        extrude(p, M, a, -0.07, 0.3, "glass")
        strip(p, M, a, segarc(W + 0.7, 19.6, 2.6, 6, uc, base=8.75), -0.36, 0.15, "green")
        lbox(p, M, uc - W / 2 - 0.3, uc + W / 2 + 0.3, 19.6, 22.6, 0.12, 0.3, "trim")  # 아치 옆 삼각 벽
        for du in (-W / 6, W / 6):
            lbox(p, M, uc + du - 0.1, uc + du + 0.1, 8.75, 21.4, -0.2, 0.2, "green")
        for v in (12.4, 16.0, 19.6):
            lbox(p, M, uc - W / 2, uc + W / 2, v - 0.1, v + 0.1, -0.16, 0.2, "green")
        for s in (-1, 1):  # 아치 어깨의 꽃
            flower(p, M, uc + s * (W / 2 - 0.55), 21.6, 0.42, w=-0.12, halo=False)
        # 위 꽃무늬 띠
        flower(p, M, uc, 23.75, 0.55)
        for s in (-1, 1):
            flower(p, M, uc + s * W * 0.33, 23.75, 0.36, halo=False)


def nouveau(pa, pb, pc, pr):
    slab(pr, NOUV, 0, H_N, "trim")
    Ls = [math.dist(NOUV[i], NOUV[(i + 1) % 4]) for i in range(3)]
    nouveau_wall(pa, wf(NOUV[0], NOUV[1]), Ls[0], 12)
    nouveau_wall(pb, wf(NOUV[1], NOUV[2]), Ls[1], 9, door=4)
    nouveau_wall(pc, wf(NOUV[2], NOUV[3]), Ls[2], 12, door=6)
    slab(pr, inset(NOUV, 1.2), H_N - 0.1, H_N + 0.25, "zinc")
    # 아트리움 유리 지붕: 초록 테두리의 둥근 유리 볼트
    x0, x1, yc, W = -24.0, 50.0, 3.0, 40.0
    zb, rise = 28.2, 7.0
    box(pr, x0 - 0.5, x1 + 0.5, yc - W / 2 - 0.5, yc + W / 2 + 0.5, H_N, zb - 0.4, "glass")
    box(pr, x0 - 0.8, x1 + 0.8, yc - W / 2 - 0.8, yc + W / 2 + 0.8, zb - 0.5, zb + 0.1, "green", bev=0.15)
    box(pr, x0 - 0.7, x1 + 0.7, yc - W / 2 - 0.7, yc + W / 2 + 0.7, H_N, H_N + 0.6, "green", bev=0.12)
    Mx = wf((x0, 0), (x0, 1))  # u = y, w = +x
    arc = segarc(W, zb, rise, 12, yc)
    extrude(pr, Mx, arc, 0, x1 - x0, "glass")
    nb = 12
    for i in range(nb + 1):
        w = i * (x1 - x0) / nb
        thick = 0.3 if i in (0, nb) else 0.16
        strip(pr, Mx, arc, segarc(W + 0.9, zb, rise + 0.45, 12, yc), w - thick, w + thick, "green")
        for y in (yc - W / 2, yc + W / 2):  # 옆 유리벽의 기둥
            box(pr, x0 + w - 0.22, x0 + w + 0.22, y - 0.62, y + 0.62, H_N + 0.5, zb - 0.4, "green")
    for j in (2, 4, 6, 8, 10):  # 길이 방향 살 + 용마루
        y, z = arc[j]
        t = 0.3 if j == 6 else 0.14
        box(pr, x0, x1, y - t, y + t, z - 0.1, z + 0.32 + (0.25 if j == 6 else 0), "green", bev=0.1 if j == 6 else 0)
    for i in range(nb + 1):
        if i % 3 == 0:
            ball(pr, x0 + i * (x1 - x0) / nb, yc, zb + rise + 0.95, 0.42, "gold", 6, 3)
    for xe in (x0, x1):  # 양 끝 유리벽의 부챗살
        Me = wf((xe, 0), (xe, 1))
        for k in range(-3, 4):
            y = yc + k * W / 8
            top = arc[6 + int(round(k * 1.5))][1] if k % 2 == 0 else (arc[6 + (3 * k - 1) // 2][1] + arc[6 + (3 * k + 1) // 2][1]) / 2
            lbox(pr, Me, y - 0.12, y + 0.12, zb, top, -0.3, 0.3, "green")


def main():
    kit.reset_scene()
    names = ("DecoFront", "DecoSides", "Towers", "DecoRoof", "NouveauWest", "NouveauNorth", "NouveauEast", "GlassRoof")
    P = {n: Part(n) for n in names}
    deco(P["DecoFront"], P["DecoSides"], P["DecoRoof"])
    towers(P["Towers"])
    nouveau(P["NouveauWest"], P["NouveauNorth"], P["NouveauEast"], P["GlassRoof"])
    views = {
        "close": ((-92, -40, 20), (-48, 4, 15), 40),
        "side": ((-20, -95, 30), (10, -25, 14), 40),
        "roofv": ((-70, 60, 75), (0, 5, 22), 40),
    }
    if os.environ.get("PP_GROUND"):  # 확인용 렌더에서만: 어두운 바닥
        P["Ground"] = Part("Ground")
        box(P["Ground"], -260, 260, -260, 260, -0.4, -0.1, "roof")
    kit.finish(P, ID, views=views)


main()
