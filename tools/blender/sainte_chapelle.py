"""
생트샤펠 (슬롯 id: Sainte_Chapelle) 을 코드로 짓기.
실행:  python tools/blender/sainte_chapelle.py [--render 폴더] [--views front,back,close] [--nobake]

배치: 슬롯 가운데가 원점, 건물은 X 방향으로 김. 서쪽 정면(장미창 + 2층 현관)이 -X, 일곱 면 후진(앱스)이 +X.
높고 좁은 왕실 예배당: 아래 예배당(낮은 창) 위로 15 m 짜리 스테인드글라스 창이 가는 버팀벽 사이를 가득 채우고,
창마다 뾰족 박공, 버팀벽마다 첨탑, 가파른 슬레이트 지붕에 금빛 용마루 장식과 가는 납 첨탑(십자가 끝 약 75 m).

주의: kit 의 둥글림(bev)은 깎인 면을 돌색으로 칠하므로 돌 계열(stone/trim/shade) 조각에만 bev 를 씀.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, arch_top, ball, box, column, cone, extrude, lbox, pinnacle, prism, ring, strip, wf, window

ID = "Sainte_Chapelle"

HW = 6.2  # 본당 벽 (y = ±HW)
XW = -13.6  # 서쪽 정면 벽
XA = 12.8  # 후진 중심
BAYS = [-12.4, -6.1, 0.0, 6.1, XA]  # 버팀벽 자리 (지도 윤곽의 버팀벽 위치)
ZL = 9.0  # 아래 예배당 위 띠
ZC = 28.3  # 처마 띠 아래
ZB = 30.3  # 난간 위
ZE, ZR = 29.2, 42.0  # 지붕 처마, 용마루
PX0 = -19.3  # 현관 앞면
PHW = 5.8  # 현관 반폭
SPX = 7.0  # 첨탑 자리 (지도)


def world(M, u, v, w):
    q = M @ kit.Vector((u, v, w))
    return q.x, q.y, q.z


def statue(p, x, y, z, h, col="trim", n=8):
    prism(p, x, y, z, z + h * 0.62, h * 0.2, col, n, r1=h * 0.13)
    prism(p, x, y, z + h * 0.62, z + h * 0.78, h * 0.17, col, n, r1=h * 0.1)
    ball(p, x, y, z + h * 0.88, h * 0.12, col, 8, 4)


def gable(p, M, uc, v0, half, vt, w0=-0.4, w1=0.0, crockets=3, col="trim", fill=None, t=0.42):
    """뾰족 박공: 두 갈래 띠 + 잎 장식 구슬 + 꼭대기 작은 첨탑. fill 을 주면 안쪽을 그 색 판으로 메움."""
    if fill:
        extrude(p, M, [(uc - half, v0), (uc + half, v0), (uc, vt - 0.3)], w0 + 0.15, w1, fill)
    for s in (-1, 1):
        x0 = uc + s * half
        extrude(p, M, [(x0, v0), (x0 - s * t, v0), (uc, vt - t * 1.25), (uc, vt)], w0, w1, col)
        for k in range(1, crockets + 1):
            f = k / (crockets + 1)
            x, y, z = world(M, x0 + (uc - x0) * f + s * 0.1, v0 + (vt - v0) * f + 0.1, w0 + 0.12)
            ball(p, x, y, z, 0.18, col, 6, 3)
    x, y, z = world(M, uc, vt - 0.25, (w0 + w1) / 2)
    pinnacle(p, x, y, z, 0.42, 0.35, 1.1)


def balustrade(p, M, u0, u1, v, w0, h=1.4):
    """고리 난간: 아래위 띠 사이에 동그란 고리 줄."""
    lbox(p, M, u0, u1, v, v + 0.24, w0 - 0.05, w0 + 0.4, "trim", bev=0.07)
    lbox(p, M, u0, u1, v + h - 0.26, v + h, w0 - 0.08, w0 + 0.4, "trim", bev=0.07)
    n = max(1, int((u1 - u0) / 1.0))
    for i in range(n):
        ring(p, M, u0 + (i + 0.5) * (u1 - u0) / n, v + h / 2 - 0.01, 0.28, 0.47, w0 + 0.05, w0 + 0.3, "trim", 8)


def big_window(p, M, uc, v0, W, hs):
    """위 예배당의 큰 창: 창살 셋으로 네 칸, 위쪽에 작은 아치 둘과 동그란 장미 셋."""
    outer = arch(W, v0, hs, uc=uc)
    top = arch_top(W, hs)
    extrude(p, M, outer, -0.02, 0.3, "glass")
    strip(p, M, outer, arch(W + 0.64, v0, hs, W + 0.32, uc=uc), -0.34, 0.15, "trim")
    strip(p, M, arch(W - 0.26, v0, hs, W - 0.13, uc=uc), outer, -0.17, 0.15, "trim")
    lbox(p, M, uc - W / 2 - 0.45, uc + W / 2 + 0.45, v0 - 0.45, v0, -0.55, 0.15, "trim", bev=0.1)
    half = W / 2
    sv = hs - 0.3
    for s in (-1, 1):
        c = uc + s * W / 4
        strip(p, M, arch(half - 0.42, sv, sv, half - 0.42, 5, c, jamb=False), arch(half - 0.12, sv, sv, half - 0.12, 5, c, jamb=False), -0.15, 0.1, "trim")
        ring(p, M, c, sv + half * 0.4, half * 0.14, half * 0.27, -0.14, 0.1, "trim", 10)
        lbox(p, M, c - 0.08, c + 0.08, v0, sv + half * 0.13, -0.14, 0.1, "trim")
    lbox(p, M, uc - 0.11, uc + 0.11, v0, sv + half * 0.75, -0.17, 0.1, "trim")
    rv = sv + half * 0.86 + (top - sv - half * 0.86) * 0.36
    ring(p, M, uc, rv, W * 0.115, W * 0.2, -0.16, 0.1, "trim", 12)
    ring(p, M, uc, rv, W * 0.04, W * 0.085, -0.15, 0.1, "gold", 8)
    k = 1
    while v0 + k * 3.0 < sv - 1.0:  # 유리를 가로지르는 띠
        lbox(p, M, uc - W / 2, uc + W / 2, v0 + k * 3.0, v0 + k * 3.0 + 0.13, -0.1, 0.1, "trim")
        k += 1


def bay(p, M, L, W, big=True):
    """벽 한 칸(길이 L, 가운데에 창): 받침, 아래 예배당 창, 띠, 위 예배당 큰 창, 박공, 처마, 난간."""
    uc = L / 2
    lbox(p, M, 0, L, 0, 1.2, -0.35, 0.2, "shade", bev=0.15)
    if big:
        window(p, M, uc, 3.6, W - 0.9, 4.6, fw=0.28)
        big_window(p, M, uc, ZL + 1.6, W, 21.6)
        top = arch_top(W, 21.6)
    else:
        window(p, M, uc, 3.4, W, 5.4, fw=0.22, tracery=False)
        window(p, M, uc, ZL + 1.6, W, 23.0, fw=0.24, sill=True)
        top = arch_top(W, 23.0)
        k = 1
        while ZL + 1.6 + k * 3.0 < 21.5:
            lbox(p, M, uc - W / 2, uc + W / 2, ZL + 1.6 + k * 3.0, ZL + 1.73 + k * 3.0, -0.1, 0.1, "trim")
            k += 1
    lbox(p, M, 0, L, ZL - 0.5, ZL, -0.45, 0.2, "trim", bev=0.12)  # 아래·위 예배당 사이 띠
    lbox(p, M, 0, L, ZC, ZC + 0.6, -0.55, 0.2, "trim", bev=0.12)  # 처마 띠
    for k in range(int(L / 0.8)):
        u = (k + 0.5) * L / int(L / 0.8)
        if abs(u - uc) > W * 0.33 or not big:
            lbox(p, M, u - 0.17, u + 0.17, ZC - 0.45, ZC, -0.42, 0.1, "trim")
    balustrade(p, M, 0, L, ZC + 0.6, -0.5, ZB - ZC - 0.6)
    # 창 위 박공: 처마와 난간을 뚫고 올라감
    gv = ZB + (1.6 if big else 0.9)
    gable(p, M, uc, top - 0.9, W / 2 + 0.38, gv, w0=-0.62, w1=-0.1, crockets=3 if big else 2, fill="stone")
    r = 0.62 if big else 0.36
    vc = top + (gv - top) * 0.36
    for k in range(3):  # 금빛 세잎 장식
        a = math.pi / 2 + k * 2 * math.pi / 3
        ring(p, M, uc + r * 0.55 * math.cos(a), vc + r * 0.55 * math.sin(a), r * 0.3, r * 0.56, -0.68, -0.4, "gold", 8)


def buttress(p, x, y, dx, dy, bw=1.3, proj=1.7):
    """가는 버팀벽: 세 단으로 물러나며 올라가 꼭대기에 첨탑."""
    h = bw / 2
    M = wf((x - dy * h, y + dx * h), (x + dy * h, y - dx * h))
    lbox(p, M, 0, bw, 0, ZL, -proj, 0.3, "stone", bev=0.16)
    lbox(p, M, -0.12, bw + 0.12, 0, 1.3, -proj - 0.02, 0.3, "shade", bev=0.15)
    lbox(p, M, -0.1, bw + 0.1, ZL - 0.5, ZL + 0.05, -proj - 0.02, 0.3, "trim", bev=0.12)
    lbox(p, M, 0, bw, ZL, 20.0, -proj + 0.3, 0.3, "stone", bev=0.16)
    lbox(p, M, -0.08, bw + 0.08, 19.6, 20.1, -proj + 0.2, 0.3, "trim", bev=0.12)
    lbox(p, M, 0, bw, 20.0, ZC + 1.0, -proj + 0.6, 0.3, "stone", bev=0.16)
    lbox(p, M, -0.1, bw + 0.1, ZC + 0.7, ZC + 1.25, -proj + 0.48, 0.3, "trim", bev=0.12)
    # 앞면의 작은 박공 장식 (단이 바뀌는 곳마다)
    for v, pr in ((16.6, proj - 0.3), (24.6, proj - 0.6)):
        extrude(p, M, [(0.05, v), (bw - 0.05, v), (bw / 2, v + 1.5)], -pr - 0.14, -pr + 0.1, "trim")
    # 낙숫물받이
    lbox(p, M, bw / 2 - 0.15, bw / 2 + 0.15, ZC - 0.1, ZC + 0.25, -proj - 0.35, 0, "trim", bev=0.07)
    xo, yo = x + dx * (proj - 0.6) * 0.52, y + dy * (proj - 0.6) * 0.52
    s = bw * 0.82
    pinnacle(p, xo, yo, ZC + 1.2, s, 2.6, 4.0)
    for t in (0.4,):
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r = s * 0.56 * (1 - t) + 0.04
            ball(p, xo + ax * r, yo + ay * r, ZC + 1.2 + 2.6 + s * 0.3 + 4.0 * t, 0.15, "trim", 6, 3)


def sides(pn, ps):
    for p, s in ((pn, 1), (ps, -1)):
        for i in range(4):
            x0, x1 = BAYS[i], BAYS[i + 1]
            M = wf((x0, HW), (x1, HW)) if s > 0 else wf((x1, -HW), (x0, -HW))
            bay(p, M, x1 - x0, 4.3)
        for i in range(4):  # 후진이 시작하는 곳의 버팀벽은 apse() 가 세움
            buttress(p, BAYS[i], s * HW, 0, s)
    box(pn, XW + 0.5, XA, -HW + 0.05, HW - 0.05, 0, ZC + 0.6, "stone")  # 유리판이 묻히지 않게 벽을 살짝 안으로
    # 남쪽 낮은 부속 건물(성 루이의 기도실 자리)과 북쪽 작은 성구실: 지도 윤곽을 따름
    box(ps, 6.7, 10.4, -8.7, -HW, 0, 8.2, "stone", bev=0.15)
    box(ps, 6.6, 10.5, -8.8, -HW, 0, 1.0, "shade", bev=0.12)
    lbox(ps, wf((10.4, -8.7), (6.7, -8.7)), -0.1, 3.8, 7.7, 8.2, -0.1, 0.3, "trim", bev=0.1)
    window(ps, wf((10.4, -8.75), (6.7, -8.75)), 1.85, 2.6, 1.7, 4.6, fw=0.22, sill=False)
    extrude(ps, wf((6.6, 0), (6.6, 1)), [(-8.85, 8.2), (-HW, 8.2), (-HW, 10.6)], 0, 3.9, "roof")
    box(pn, 11.3, 16.2, 4.2, 8.5, 0, 6.6, "stone", bev=0.15)
    box(pn, 11.2, 16.3, 4.2, 8.6, 0, 1.0, "shade", bev=0.12)
    lbox(pn, wf((11.3, 8.5), (16.2, 8.5)), -0.1, 5.0, 6.1, 6.6, -0.08, 0.3, "trim", bev=0.1)
    window(pn, wf((11.3, 8.55), (16.2, 8.55)), 2.45, 2.2, 1.7, 3.6, fw=0.22, sill=False)
    extrude(pn, wf((11.2, 0), (11.2, 1)), [(4.2, 6.6), (8.65, 6.6), (4.2, 9.4)], 0, 5.1, "roof")


def apse_pts(r):
    return [(XA + r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in [90 - k * 180 / 7 for k in range(8)]]


def apse(pa, pb, p_roof):
    pts = apse_pts(HW)
    lo = [(x, y, 0) for x, y in pts]
    hi = [(x, y, ZC + 0.6) for x, y in pts]
    for i in range(7):
        p = pa if i < 4 else pb
        p.face([lo[i], lo[i + 1], hi[i + 1], hi[i]], "stone")
        bay(p, wf(pts[i], pts[i + 1]), math.dist(pts[i], pts[i + 1]), 1.3, big=False)
    pa.face(hi, "stone", flip=True)
    for i in range(8):
        p = pa if i < 4 else pb
        x, y = pts[i]
        a = math.atan2(y, x - XA)
        buttress(p, x, y, math.cos(a), math.sin(a), bw=1.05, proj=1.8 if 0 < i < 7 else 1.7)
    # 지붕: 일곱 면이 용마루 끝으로 모임
    e = [(x, y, ZE) for x, y in apse_pts(HW - 0.25)]
    B = (XA, 0, ZR)
    for i in range(7):
        p_roof.face([e[i], e[i + 1], B], "roof", flip=True)
    p_roof.face([e[7], e[0], B], "roof", flip=True)


def roof(p):
    extrude(p, wf((XW + 0.6, 0), (XW + 0.6, 1)), [(-HW + 0.25, ZE), (HW - 0.25, ZE), (0, ZR)], 0, XA - XW - 0.6, "roof")
    # 금빛 용마루 장식: 띠 + 작은 뾰족 장식 줄
    box(p, XW + 0.8, XA, -0.14, 0.14, ZR - 0.25, ZR + 0.22, "gold")
    n = int((XA - XW - 1.2) / 0.9)
    for i in range(n):
        x = XW + 1.2 + i * 0.9
        if abs(x - SPX) > 2.0:
            cone(p, x, 0, ZR + 0.2, 0.2, 0.95, "gold", 6)
            ball(p, x + 0.45, 0, ZR + 0.42, 0.15, "gold", 6, 3)
    # 후진 끝의 천사상
    prism(p, XA + 0.1, 0, ZR - 0.5, ZR + 0.7, 0.5, "lead", 8, r1=0.3)
    statue(p, XA + 0.1, 0, ZR + 0.7, 2.6, "gold")
    for s in (-1, 1):  # 날개
        extrude(p, wf((XA + 0.35, 0), (XA + 0.35, 1)), [(s * 0.15, ZR + 2.0), (s * 0.95, ZR + 3.4), (s * 0.3, ZR + 2.6)], -0.06, 0.06, "gold")
    # 지붕창 (양쪽 둘씩)
    for s in (-1, 1):
        for x in (-8.5, -2.0):
            yb = s * 3.6
            Md = wf((x - 0.8, yb), (x + 0.8, yb)) if s > 0 else wf((x + 0.8, yb), (x - 0.8, yb))
            lbox(p, Md, 0.1, 1.5, 34.2, 35.9, 0.0, 1.6, "roof")
            extrude(p, Md, arch(0.8, 34.4, 35.0, uc=0.8, n=4), -0.1, 0.05, "glass")
            extrude(p, Md, [(-0.15, 35.8), (1.75, 35.8), (0.8, 37.1)], -0.2, 1.8, "roof", cap_col="lead")
            ball(p, x, yb + s * 0.1, 37.2, 0.15, "gold", 6, 3)


def spire(p):
    """지붕 한가운데의 가는 납 첨탑(플레슈): 팔각 받침 → 열린 아치 층 → 뾰족 박공 고리 → 긴 뿔 → 금 십자가."""
    x = SPX
    prism(p, x, 0, 37.5, 44.0, 2.1, "lead", 8, r1=1.8)
    prism(p, x, 0, 43.8, 44.4, 2.25, "zinc", 8)
    for k in range(8):  # 받침을 두른 작은 상
        a = k * math.pi / 4 + math.pi / 8
        statue(p, x + 1.95 * math.cos(a), 1.95 * math.sin(a), 44.4, 1.7, "lead", 6)
    prism(p, x, 0, 44.4, 50.6, 1.15, "dark", 8)
    for k in range(8):  # 열린 아치 층: 가는 기둥 + 뾰족 박공
        a = k * math.pi / 4
        cx, cy = x + 1.55 * math.cos(a), 1.55 * math.sin(a)
        prism(p, cx, cy, 44.4, 50.4, 0.15, "lead", 6)
        cone(p, cx, cy, 51.0, 0.26, 2.3, "lead", 6)
        ball(p, cx, cy, 53.2, 0.13, "gold", 6, 3)
        a2 = a + math.pi / 8
        d = 1.55 * math.cos(math.pi / 8)
        mx, my = x + d * math.cos(a2), d * math.sin(a2)
        tx, ty = -math.sin(a2), math.cos(a2)
        Mg = wf((mx + tx * 0.6, my + ty * 0.6), (mx - tx * 0.6, my - ty * 0.6))
        extrude(p, Mg, [(0.0, 50.9), (1.2, 50.9), (0.6, 53.0)], -0.08, 0.1, "lead")
        strip(p, Mg, arch(0.72, 44.4, 49.0, uc=0.6, n=3), arch(1.08, 44.4, 49.0, 0.9, uc=0.6, n=3), -0.06, 0.1, "lead")
    prism(p, x, 0, 50.4, 51.0, 1.85, "zinc", 8)
    cone(p, x, 0, 51.0, 1.45, 19.5, "lead", 8)
    for z, r in ((55.0, 1.12), (59.0, 0.82), (63.0, 0.52)):  # 뿔을 두른 띠와 잎 장식
        prism(p, x, 0, z, z + 0.3, r + 0.1, "zinc", 8)
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            ball(p, x + (r + 0.16) * math.cos(a), (r + 0.16) * math.sin(a), z + 0.5, 0.15, "gold", 6, 3)
    # 금 왕관(가시관) 고리
    prism(p, x, 0, 56.6, 57.1, 1.25, "gold", 8, r1=1.35)
    for k in range(8):
        a = k * math.pi / 4
        cone(p, x + 1.3 * math.cos(a), 1.3 * math.sin(a), 57.0, 0.14, 0.6, "gold", 6)
    ball(p, x, 0, 70.4, 0.32, "gold", 8, 4)
    kit.cross(p, x, 0, 70.4, 3.6, along="y")


def turret(p, s):
    """정면 양옆 팔각 계단탑: 띠, 좁은 창, 열린 꼭대기 층, 돌 뿔 지붕과 금 왕관."""
    x, y, r = -14.2, s * 7.2, 1.6
    prism(p, x, y, 0, 33.0, r, "stone", 8)
    prism(p, x, y, 0, 1.3, r + 0.14, "shade", 8)
    for z in (ZL - 0.5, 17.6, ZC + 0.1, 32.6):
        prism(p, x, y, z, z + 0.5, r + 0.16, "trim", 8)
    d = r * math.cos(math.pi / 8)
    for k, z in enumerate((4.0, 11.5, 15.0, 20.0, 24.0, 30.0)):
        for a in ((math.pi, s * math.pi / 2) if k % 2 == 0 else (math.pi + s * math.pi / 4 * -1, s * math.pi / 2)):
            px, py = x + d * math.cos(a), y + d * math.sin(a)
            tx, ty = -math.sin(a), math.cos(a)
            Mw = wf((px + tx * 0.35, py + ty * 0.35), (px - tx * 0.35, py - ty * 0.35))
            lbox(p, Mw, 0.17, 0.53, z, z + 1.8, -0.04, 0.2, "dark")
            lbox(p, Mw, 0.08, 0.62, z - 0.2, z, -0.1, 0.2, "trim")
    prism(p, x, y, 33.1, 36.4, 0.95, "dark", 8)  # 열린 꼭대기 층
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        column(p, x + 1.32 * math.cos(a), y + 1.32 * math.sin(a), 33.1, 36.4, 0.17, n=6)
        pinnacle(p, x + 1.45 * math.cos(a), y + 1.45 * math.sin(a), 36.9, 0.3, 0.3, 1.0, ball_top=False)
    prism(p, x, y, 36.4, 36.9, r + 0.1, "trim", 8)
    cone(p, x, y, 36.9, 1.4, 8.2, "trim")
    prism(p, x, y, 39.6, 40.0, 1.05, "gold", 8, r1=1.13)  # 왕관
    for k in range(8):
        a = k * math.pi / 4
        cone(p, x + 1.07 * math.cos(a), y + 1.07 * math.sin(a), 39.95, 0.13, 0.55, "gold", 6)
    ball(p, x, y, 45.0, 0.3, "gold", 8, 4)


def west_front(p):
    """정면 벽: 큰 플랑부아양 장미창, 난간, 작은 둥근 창이 있는 박공."""
    box(p, XW + 0.05, XW + 1.0, -HW, HW, 0, ZC + 0.6, "stone")
    Mc = wf((XW, 0), (XW, 1))  # u = +y, 바깥은 -x
    Mf = wf((XW, -HW), (XW, HW))
    vc, r = 22.4, 4.25
    extrude(p, Mc, kit.circle(0, vc, r, 32), -0.02, 0.3, "glass")
    ring(p, Mc, 0, vc, r, r + 0.75, -0.6, 0.2, "trim", 32)
    ring(p, Mc, 0, vc, r + 0.75, r + 1.0, -0.4, 0.2, "stone", 32)
    ring(p, Mc, 0, vc, r - 0.36, r, -0.38, 0.1, "gold", 32)
    ring(p, Mc, 0, vc, 0.45, 0.85, -0.42, 0.1, "gold", 12)
    for i in range(6):  # 불꽃 모양 살을 고리와 살로 단순화
        a = math.pi / 2 + i * math.pi / 3
        ca, sa = math.cos(a), math.sin(a)
        ring(p, Mc, 1.75 * ca, vc + 1.75 * sa, 0.55, 0.86, -0.36, 0.1, "gold", 12)
        for b in (a + math.pi / 12, a - math.pi / 12, a + math.pi / 4):
            cb, sb = math.cos(b), math.sin(b)
            if b != a + math.pi / 4:
                ring(p, Mc, 3.28 * cb, vc + 3.28 * sb, 0.36, 0.6, -0.33, 0.1, "gold", 8)
        b = a + math.pi / 6
        cb, sb, t = math.cos(b), math.sin(b), 0.09
        extrude(p, Mc, [(cb * 0.85 - sb * t, vc + sb * 0.85 + cb * t), (cb * 0.85 + sb * t, vc + sb * 0.85 - cb * t), (cb * 3.9 + sb * t, vc + sb * 3.9 - cb * t), (cb * 3.9 - sb * t, vc + sb * 3.9 + cb * t)], -0.3, 0.1, "gold")
    lbox(p, Mf, 0, 2 * HW, ZC, ZC + 0.6, -0.5, 0.2, "trim", bev=0.12)
    balustrade(p, Mf, 1.2, 2 * HW - 1.2, ZC + 0.6, -0.45, ZB - ZC - 0.6)
    # 박공 벽
    extrude(p, Mc, [(-6.4, ZC + 0.6), (6.4, ZC + 0.6), (0, ZR + 1.2)], 0.05, 1.0, "stone")
    gable(p, Mc, 0, ZC + 0.9, 6.5, ZR + 1.7, w0=-0.3, w1=1.1, crockets=6, t=0.7)
    extrude(p, Mc, kit.circle(0, 34.6, 1.55, 16), -0.03, 0.2, "glass")
    ring(p, Mc, 0, 34.6, 1.55, 2.05, -0.35, 0.2, "trim", 16)
    ring(p, Mc, 0, 34.6, 0.5, 0.8, -0.2, 0.1, "gold", 10)
    for i in range(6):
        a = i * math.pi / 3
        ring(p, Mc, 1.08 * math.cos(a), 34.6 + 1.08 * math.sin(a), 0.22, 0.42, -0.18, 0.1, "gold", 8)
    kit.cross(p, XW + 0.5, 0, ZR + 2.6, 3.4)


def porch(p):
    """2층 현관: 층마다 가운데 넓은 아치와 양옆 좁은 아치, 앞 버팀벽 넷, 고리 난간."""
    M = wf((PX0, -PHW), (PX0, PHW))  # u: 0..11.6, 바깥 = -x
    L = 2 * PHW
    Z1, Z2 = 8.6, 16.6
    box(p, PX0 + 1.2, XW, -PHW, PHW, 0, Z2, "stone")
    box(p, PX0 - 0.3, XW, -PHW - 0.3, PHW + 0.3, 0, 0.7, "shade", bev=0.15)
    pier, ws = 0.9, [1.9, 4.2, 1.9]
    for lo, hi, proj in ((0.0, Z1, 1.6), (Z1, Z2, 1.05)):
        u = 0.0
        for k in range(4):
            lbox(p, M, u, u + pier, lo, hi, -0.3, 1.2, "stone", bev=0.12)
            lbox(p, M, u - 0.1, u + pier + 0.1, lo, hi - 0.5, -proj, 0.2, "stone", bev=0.15)  # 앞 버팀벽
            lbox(p, M, u - 0.2, u + pier + 0.2, hi - 0.9, hi - 0.4, -proj + 0.02, 0.2, "trim", bev=0.12)
            if lo == 0:
                lbox(p, M, u - 0.2, u + pier + 0.2, 0, 1.2, -proj, 0.2, "shade", bev=0.14)
                lbox(p, M, u - 0.16, u + pier + 0.16, 4.3, 4.75, -proj + 0.02, 0.2, "trim", bev=0.1)
            else:
                x, y, _ = world(M, u + pier / 2, 0, -0.55)
                pinnacle(p, x, y, hi - 0.4, 0.8, 2.4, 2.8)
                xs, ys, _ = world(M, u + pier / 2, 0, -proj - 0.05)
                statue(p, xs, ys, lo + 2.3, 2.0)  # 버팀벽 앞 성인상
                prism(p, xs, ys, lo + 1.7, lo + 2.3, 0.14, "trim", 8, r1=0.45)
                cone(p, xs, ys, lo + 4.6, 0.42, 1.0, "trim")
            if k < 3:
                W = ws[k]
                uc = u + pier + W / 2
                hs = lo + (4.3 if k == 1 else 5.3) - (0.5 if lo else 0)
                v0 = lo + (0.7 if lo == 0 else 1.5)
                a = arch(W, lo, hs, uc=uc, jamb=False)
                strip(p, M, a, [(q, hi) for q, _ in a], 0, 1.2, "stone")
                mid = arch(W - 0.5, v0, hs, W - 0.25, uc=uc)
                inner = arch(W - 1.0, v0, hs, W - 0.5, uc=uc)
                strip(p, M, mid, arch(W, v0, hs, uc=uc), -0.28, 0.5, "trim")
                strip(p, M, inner, mid, 0.1, 0.8, "trim")
                if k == 1:  # 가운데: 문 + 유리 팀파눔 + 가운데 기둥의 상
                    extrude(p, M, inner, 0.95, 1.25, "glass")
                    dw = W * 0.34
                    lbox(p, M, uc - dw, uc + dw, v0, hs + 0.2, 0.6, 1.0, "pink")
                    lbox(p, M, uc - 0.05, uc + 0.05, v0, hs + 0.2, 0.56, 0.7, "dark")
                    lbox(p, M, uc - dw - 0.4, uc + dw + 0.4, hs + 0.2, hs + 0.62, 0.4, 1.0, "trim", bev=0.1)
                    for s in (-1, 1):
                        xb, yb, _ = world(M, uc + s * 0.3, 0, 0.5)
                        ball(p, xb, yb, v0 + 1.5, 0.13, "gold", 6, 3)
                    top = arch_top(W, hs)
                    ring(p, M, uc, hs + 0.62 + (top - hs - 0.62) * 0.4, 0.36, 0.66, 0.7, 1.0, "gold", 10)
                else:
                    extrude(p, M, inner, 0.95, 1.25, "glass")
                    lbox(p, M, uc - 0.06, uc + 0.06, v0, hs + 0.5, 0.8, 1.0, "trim")
                if lo:  # 위층 아치 아래 고리 난간
                    balustrade(p, M, uc - W / 2, uc + W / 2, lo + 0.1, 0.1, 1.3)
                gable(p, M, uc, hs + 0.42 * W, W / 2 + 0.2, hi + (1.3 if k == 1 and lo else 0.2 if k == 1 else -0.9), w0=-0.34, crockets=3 if k == 1 else 1, t=0.34)
                u += pier + W
        lbox(p, M, 0, L, hi - 0.45, hi, -0.4, 0.2, "trim", bev=0.12)
    balustrade(p, M, 0.9, L - 0.9, Z2, -0.05, 1.3)
    # 옆면: 층마다 아치창 하나와 띠
    for Ms in (wf((PX0 + 1.2, PHW), (XW, PHW)), wf((XW, -PHW), (PX0 + 1.2, -PHW))):
        Ls = XW - PX0 - 1.2
        for lo, hi in ((0.0, Z1), (Z1, Z2)):
            window(p, Ms, Ls / 2 - 0.3, lo + 1.8, 2.0, lo + 4.6, fw=0.26)
            lbox(p, Ms, 0, Ls, hi - 0.45, hi, -0.3, 0.2, "trim", bev=0.12)
        balustrade(p, Ms, 0, Ls - 1.0, Z2, -0.05, 1.3)


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Porch", "WestFront", "Turrets", "North", "South", "ApseN", "ApseS", "Roof", "Spire")}
    porch(parts["Porch"])
    west_front(parts["WestFront"])
    turret(parts["Turrets"], 1)
    turret(parts["Turrets"], -1)
    sides(parts["North"], parts["South"])
    apse(parts["ApseN"], parts["ApseS"], parts["Roof"])
    roof(parts["Roof"])
    spire(parts["Spire"])
    kit.finish(
        parts,
        ID,
        views={
            "close": ((-40, -22, 16), (-14, 0, 15), 36),
            "side": ((6, -62, 26), (2, 0, 22), 36),
            "apse": ((48, 26, 30), (12, 0, 20), 36),
            "whole": ((-78, -70, 62), (0, 0, 30), 36),
            "wholeback": ((80, 68, 62), (0, 0, 30), 36),
        },
    )


main()
