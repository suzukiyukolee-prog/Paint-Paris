"""
생제르맹 로세루아 성당 (슬롯 id: Eglise_Saint_Germain_l_Auxerrois) 을 코드로 짓기.
실행:  python tools/blender/eglise_saint_germain_l_auxerrois.py [--render 폴더] [--views front,back,west] [--nobake]
결과:  assets/landmarks/Eglise_Saint_Germain_l_Auxerrois.glb

배치: 서쪽 정면이 -X 를 봄. 본당은 X 방향으로 길고, 종탑은 남쪽(-Y). 단위 m.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, arch_top, ball, box, column, cone, extrude, lbox, pinnacle, prism, pyramid, ring, strip, wf, window

ID = "Eglise_Saint_Germain_l_Auxerrois"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# 주요 치수
PX = 5.0  # 현관(포치) 깊이: x 0..PX
NAVE_HW = 6.0  # 본당 반폭
AISLE = 8.0  # 측랑 폭
BODY_HW = NAVE_HW + AISLE  # 14
X0, X1 = PX, 55.0  # 본당 범위
BAYS = 8
BAY = (X1 - X0) / BAYS
NAVE_H = 20.0
AISLE_H = 9.5
AISLE_TOP = 12.5  # 측랑 지붕이 본당 벽에 닿는 높이
RIDGE = 28.6


def trefoil(p, M, uc, vc, r, w0, w1, col, n=10):
    """세잎 장식: 동그라미 셋."""
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3
        ring(p, M, uc + r * 0.55 * math.cos(a), vc + r * 0.55 * math.sin(a), r * 0.3, r * 0.55, w0, w1, col, n)


def porch(p):
    H = 10.0
    M = wf((0, -15), (0, 15))  # u: 0..30
    box(p, 1.2, PX, -15, 15, 0, H, "stone")  # 현관 몸통 (문 뒤는 막힘)
    box(p, -0.45, PX + 0.1, -15.4, 15.4, 0, 0.7, "shade", bev=0.15)  # 기단
    piers, widths = 0.9, [4.65, 4.65, 6.0, 4.65, 4.65]
    u = 0.0
    for k in range(6):  # 아치 사이 기둥 + 둥근 붙임기둥 + 꼭대기 첨탑
        lbox(p, M, u, u + piers, 0, H, -0.55, 1.2, "stone", bev=0.14)
        y = -15 + u + piers / 2
        column(p, -0.62, y, 0.7, 4.0, 0.2)
        lbox(p, M, u - 0.14, u + piers + 0.14, 4.0, 4.4, -0.9, 0.2, "trim", bev=0.1)
        lbox(p, M, u - 0.14, u + piers + 0.14, H - 0.55, H, -0.75, 0.2, "trim", bev=0.1)
        pinnacle(p, -0.2, y, H, 0.8, 2.2, 2.3)
        if k < 5:
            W = widths[k]
            uc = u + piers + W / 2
            hs = 3.6 if k == 2 else 4.0
            top = arch_top(W, hs)
            a = arch(W, 0, hs, uc=uc, jamb=False)
            strip(p, M, a, [(x, H) for x, _ in a], 0, 1.2, "stone")  # 아치 위 벽
            # 두 겹 아치 몰딩 (바깥쪽이 더 튀어나옴)
            mid = arch(W - 0.6, 0, hs, W - 0.3, uc=uc)
            inner = arch(W - 1.2, 0, hs, W - 0.6, uc=uc)
            strip(p, M, mid, arch(W, 0, hs, uc=uc), -0.3, 0.5, "trim")
            strip(p, M, inner, mid, 0.1, 0.8, "trim")
            extrude(p, M, inner, 0.95, 1.25, "glass")  # 문 위 유리(팀파눔)
            dw = W * 0.29
            lbox(p, M, uc - dw, uc + dw, 0.7, hs + 0.4, 0.6, 1.0, "pink", bev=0.06)  # 문
            lbox(p, M, uc - 0.045, uc + 0.045, 0.7, hs + 0.4, 0.56, 0.7, "dark")
            for s in (-1, 1):
                lbox(p, M, uc + s * dw * 0.5 - dw * 0.3, uc + s * dw * 0.5 + dw * 0.3, 1.2, hs - 0.3, 0.5, 0.62, "pink", bev=0.05)
                ball(p, 0.5, -15 + uc + s * 0.3, 2.3, 0.13, "gold", 6, 3)
            lbox(p, M, uc - dw - 0.45, uc + dw + 0.45, hs + 0.4, hs + 0.85, 0.4, 1.0, "trim", bev=0.1)
            trefoil(p, M, uc, hs + 0.85 + (top - hs - 0.85) * 0.42, W * 0.2, 0.7, 1.0, "trim")
            # 아치 위 뾰족 박공 + 잎 장식 구슬 + 꼭대기
            gv = H + (3.4 if k == 2 else 2.4)
            v0 = hs + 0.35 * W
            for s in (-1, 1):
                x0 = uc + s * (W / 2 + 0.25)
                extrude(p, M, [(x0, v0), (x0 - s * 0.45, v0), (uc, gv - 0.55), (uc, gv)], -0.4, 0.0, "trim")
                for t in (0.25, 0.5, 0.75):
                    ball(p, -0.3, -15 + x0 + (uc - x0) * t + s * 0.12, v0 + (gv - v0) * t + 0.1, 0.17, "trim", 6, 3)
            extrude(p, M, [(uc - (gv - H) * 0.42, H), (uc + (gv - H) * 0.42, H), (uc, gv - 0.4)], -0.15, 0.35, "trim")
            trefoil(p, M, uc, top + (gv - top) * 0.33, 0.5, -0.3, -0.12, "gold", 8)
            pinnacle(p, -0.2, -15 + uc, gv - 0.3, 0.42, 0.4, 1.1)
            # 난간: 위아래 띠 사이에 동그란 고리 줄
            lbox(p, M, uc - W / 2, uc + W / 2, H + 1.15, H + 1.42, -0.05, 0.4, "trim", bev=0.07)
            n = int(W / 1.0)
            for i in range(n):
                x = uc - W / 2 + (i + 0.5) * W / n
                if abs(x - uc) > (gv - H) * 0.42 - 0.3:
                    ring(p, M, x, H + 0.6, 0.3, 0.5, 0.05, 0.3, "trim", 10)
            u += piers + W
    # 현관 옆면: 막힌 벽 + 창 하나, 난간 띠
    for Ms in (wf((1.2, 15), (PX, 15)), wf((PX, -15), (1.2, -15))):
        window(p, Ms, (PX - 1.2) / 2, 1.6, 2.0, 5.0)
        lbox(p, Ms, 0, PX - 1.2, H - 0.55, H, -0.2, 0.2, "trim", bev=0.1)
        lbox(p, Ms, 0, PX - 1.2, H, H + 1.42, 0, 0.4, "trim", bev=0.07)


def flying(p, Mf, t):
    """버팀 아치: 본당 벽(u=0)에서 바깥 버팀벽으로 내려가는 팔. 아래쪽이 아치라 가운데가 가늘다."""
    n = 10
    A, B = [], []
    for i in range(n + 1):
        k = i / n
        u = 0.2 + k * (AISLE + 0.6)
        A.append((u, 18.4 - k * 6.0))
        B.append((u, 16.6 - k * 5.9 + 1.25 * math.sin(math.pi * k)))
    strip(p, Mf, A, B, -t / 2, t / 2, "stone")
    strip(p, Mf, A, [(u, v + 0.32) for u, v in A], -t / 2 - 0.13, t / 2 + 0.13, "trim")


def west_front(p):
    M = wf((PX, -NAVE_HW), (PX, NAVE_HW))  # u: 0..12, 가운데 6
    box(p, PX, PX + 1.0, -NAVE_HW, NAVE_HW, 0, NAVE_H, "stone")
    Mc = wf((PX, 0), (PX, 1))
    extrude(p, Mc, [(-6.9, 19.4), (6.9, 19.4), (0, RIDGE + 0.9)], 0, 0.9, "stone")  # 박공 벽
    for s in (-1, 1):  # 박공 테두리 + 잎 장식 구슬
        extrude(p, Mc, [(s * 7.2, 19.2), (s * 6.5, 19.2), (0, RIDGE + 0.55), (0, RIDGE + 1.35)], -0.3, 1.1, "trim")
        for t in (0.2, 0.4, 0.6, 0.8):
            ball(p, PX + 0.4, s * 7.0 * (1 - t), 19.4 + (RIDGE + 1.2 - 19.4) * t + 0.25, 0.3, "trim", 6, 3)
    kit.cross(p, PX + 0.4, 0, RIDGE + 1.1, 3.8)
    # 장미창: 둥근 테 + 꽃잎 고리 8 + 바깥 작은 고리 8 + 살
    vc, r = 15.3, 4.2
    extrude(p, Mc, kit.circle(0, vc, r, 32), -0.02, 0.3, "glass")
    ring(p, Mc, 0, vc, r, r + 0.8, -0.6, 0.2, "trim", 32)
    ring(p, Mc, 0, vc, r + 0.8, r + 1.05, -0.4, 0.2, "stone", 32)
    ring(p, Mc, 0, vc, r - 0.4, r, -0.38, 0.1, "gold", 32)
    ring(p, Mc, 0, vc, 0.5, 0.95, -0.42, 0.1, "gold", 12)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        ring(p, Mc, 2.2 * math.cos(a), vc + 2.2 * math.sin(a), 0.72, 1.02, -0.34, 0.1, "gold", 12)
        b = a + math.pi / 8
        cb, sb = math.cos(b), math.sin(b)
        ring(p, Mc, 3.3 * cb, vc + 3.3 * sb, 0.3, 0.52, -0.32, 0.1, "gold", 8)
        t = 0.1
        extrude(p, Mc, [(cb * 0.95 - sb * t, vc + sb * 0.95 + cb * t), (cb * 0.95 + sb * t, vc + sb * 0.95 - cb * t), (cb * 2.8 + sb * t, vc + sb * 2.8 - cb * t), (cb * 2.8 - sb * t, vc + sb * 2.8 + cb * t)], -0.3, 0.1, "gold")
    lbox(p, M, 0, 12, 20.4, 20.9, -0.4, 0.2, "trim", bev=0.12)  # 장미창 위 띠
    for i in range(8):  # 뚫린 아케이드 띠
        ring(p, M, 0.75 + i * 1.5, 21.55, 0.34, 0.6, -0.25, 0.05, "trim", 10)
    lbox(p, M, 0, 12, 22.2, 22.6, -0.35, 0.2, "trim", bev=0.1)
    window(p, Mc, 0, 23.0, 1.7, 24.6, fw=0.25)
    # 양옆 팔각 계단탑 + 둥근 뿔 지붕
    for s in (-1, 1):
        y = s * (NAVE_HW + 0.7)
        cx = PX + 0.3
        prism(p, cx, y, 0, 21.6, 1.35, "stone", 8)
        for z in (11.2, 16.0, 21.2):
            prism(p, cx, y, z, z + 0.5, 1.55, "trim", 8)
        for z in (12.6, 17.4):  # 좁은 창
            lbox(p, wf((cx - 1.26, y - 1), (cx - 1.26, y + 1)), 0.8, 1.2, z, z + 2.0, -0.03, 0.2, "dark")
        prism(p, cx, y, 21.7, 23.6, 1.1, "trim", 8)
        prism(p, cx, y, 23.6, 24.0, 1.35, "trim", 8)
        cone(p, cx, y, 24.0, 1.25, 4.2, "trim")
        ball(p, cx, y, 28.1, 0.36, "trim", 8, 4)
        # 측랑 서쪽 끝 벽과 반쪽 버팀 아치
        y0, y1 = (NAVE_HW, BODY_HW) if s > 0 else (-BODY_HW, -NAVE_HW)
        box(p, PX, PX + 0.8, y0, y1, 0, AISLE_H, "stone")
        flying(p, wf((PX + 0.4, s * NAVE_HW), (PX + 0.4, s * (NAVE_HW + 1))), 0.7)


def side(p, p_roof, s):
    """본당 한쪽 옆면(s = +1 북, -1 남): 높은 창, 측랑 벽·창·버팀벽·버팀 아치, 지붕."""
    Mw = wf((X0, NAVE_HW), (X1, NAVE_HW)) if s > 0 else wf((X1, -NAVE_HW), (X0, -NAVE_HW))
    lbox(p, Mw, 0, X1 - X0, NAVE_H - 0.7, NAVE_H - 0.1, -0.5, 0.2, "trim", bev=0.12)  # 처마 띠
    for i in range(int((X1 - X0) / 1.25)):  # 처마 밑 받침돌 줄
        lbox(p, Mw, 0.4 + i * 1.25, 0.85 + i * 1.25, NAVE_H - 1.25, NAVE_H - 0.7, -0.4, 0.1, "trim", bev=0.08)
    for i in range(BAYS):
        window(p, Mw, (i + 0.5) * BAY, 13.6, 2.3, 15.9, fw=0.28)
    y = s * BODY_HW
    y0, y1 = (NAVE_HW, BODY_HW) if s > 0 else (-BODY_HW, -NAVE_HW)
    box(p, X0 + 0.8, X1, y0, y1, 0, AISLE_H, "stone")
    Ma = wf((X0, y), (X1, y)) if s > 0 else wf((X1, y), (X0, y))
    lbox(p, Ma, 0, X1 - X0, 0, 0.8, -0.35, 0.2, "shade", bev=0.15)
    lbox(p, Ma, 0, X1 - X0, AISLE_H - 0.55, AISLE_H, -0.45, 0.2, "trim", bev=0.12)
    for i in range(BAYS):
        window(p, Ma, (i + 0.5) * BAY, 2.6, 2.8, 5.2)
    for i in range(BAYS + 1):
        ub = i * BAY
        x = X0 + ub if s > 0 else X1 - ub
        lbox(p, Ma, ub - 0.65, ub + 0.65, 0, 6.2, -1.9, 0, "stone", bev=0.16)
        lbox(p, Ma, ub - 0.78, ub + 0.78, 5.9, 6.45, -2.08, 0, "trim", bev=0.16)
        lbox(p, Ma, ub - 0.6, ub + 0.6, 6.4, 11.2, -1.25, 0.3, "stone", bev=0.16)
        lbox(p, Ma, ub - 0.74, ub + 0.74, 11.0, 11.5, -1.42, 0.4, "trim", bev=0.14)
        pinnacle(p, x, s * (BODY_HW + 0.45), 11.5, 0.95, 1.5, 2.6)
        if i > 0:
            flying(p, wf((x, s * NAVE_HW), (x, s * (NAVE_HW + 1))), 0.55)
    # 측랑 지붕 (본당 벽에 기대는 한쪽 경사)
    Mx = wf((X0 + 0.8, 0), (X0 + 0.8, 1))
    extrude(p_roof, Mx, [(s * (BODY_HW + 0.35), AISLE_H), (s * NAVE_HW, AISLE_H), (s * NAVE_HW, AISLE_TOP)], 0, X1 - X0 - 0.8, "roof")
    for i in (1, 3, 5):  # 지붕창
        x = X0 + (i + 0.5) * BAY + BAY / 2
        Md = wf((x - 1, s * 5.0), (x + 1, s * 5.0)) if s > 0 else wf((x + 1, s * 5.0), (x - 1, s * 5.0))
        lbox(p_roof, Md, 0.1, 1.9, 21.6, 23.6, 0.05, 1.7, "roof")
        lbox(p_roof, Md, 0.05, 1.95, 21.6, 23.6, -0.12, 0.1, "pink", bev=0.06)
        extrude(p_roof, Md, arch(1.0, 21.9, 22.6, uc=1.0, n=5), -0.18, 0.0, "glass")
        extrude(p_roof, Md, [(-0.25, 23.5), (2.25, 23.5), (1.0, 24.8)], -0.3, 1.8, "roof", cap_col="pink")
        ball(p_roof, x, s * 5.25, 24.9, 0.16, "pink", 6, 3)


def nave(p_n, p_s, p_roof):
    box(p_n, X0 + 1, X1, -NAVE_HW, NAVE_HW, AISLE_TOP - 1, NAVE_H, "stone")
    extrude(p_n, wf((X1 - 0.8, 0), (X1 - 0.8, 1)), [(-6.8, 19.4), (6.8, 19.4), (0, RIDGE + 0.6)], 0, 0.8, "stone")  # 동쪽 박공
    Mr = wf((X0 + 0.9, 0), (X0 + 0.9, 1))
    extrude(p_roof, Mr, [(-6.75, 19.55), (6.75, 19.55), (0, RIDGE)], 0, X1 - X0 - 1.5, "roof")
    box(p_roof, X0 + 0.9, X1 - 0.6, -0.2, 0.2, RIDGE - 0.15, RIDGE + 0.32, "shade", bev=0.1)
    side(p_n, p_roof, 1)
    side(p_s, p_roof, -1)


def tower(p):
    x0, x1, y0, y1 = 40.0, 48.0, -BODY_HW - 8.0, -BODY_HW
    H = 32.0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box(p, x0, x1, y0, y1, 0, H, "stone", bev=0.3)
    box(p, x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, 0, 0.9, "shade", bev=0.18)
    for z in (14.6, 23.0, 31.4):
        box(p, x0 - 0.32, x1 + 0.32, y0 - 0.32, y1 + 0.32, z, z + 0.6, "trim", bev=0.16)
    for px_ in (x0 + 0.45, x1 - 0.45):  # 모서리 기둥
        for py in (y0 + 0.45, y1 - 0.45):
            box(p, px_ - 0.75, px_ + 0.75, py - 0.75, py + 0.75, 0.9, H - 0.6, "stone", bev=0.22)
    walls = [(wf((x1, y0), (x0, y0)), (0, -1)), (wf((x0, y0), (x0, y1)), (-1, 0)), (wf((x1, y1), (x1, y0)), (1, 0)), (wf((x0, y1), (x1, y1)), (0, 1))]
    for M, (nx, ny) in walls:
        for v0 in (16.6, 25.0):
            for uc in (2.55, 5.45):  # 층마다 둥근 아치 구멍 한 쌍
                extrude(p, M, arch(1.9, v0, v0 + 3.2, 0.95, 6, uc), -0.02, 0.4, "dark")
                strip(p, M, arch(1.9, v0, v0 + 3.2, 0.95, 6, uc), arch(2.5, v0, v0 + 3.2, 1.25, 6, uc), -0.3, 0.2, "trim")
                for k in range(1, 4):  # 종탑 덧창살
                    lbox(p, M, uc - 0.9, uc + 0.9, v0 + k * 0.85, v0 + k * 0.85 + 0.22, -0.12, 0.2, "shade")
            lbox(p, M, 1.0, 7.0, v0 - 0.35, v0, -0.45, 0.2, "trim", bev=0.1)
            # 두 구멍 사이 둥근 기둥
            column(p, cx + nx * 4.22 + abs(ny) * 0, cy + ny * 4.22, v0, v0 + 3.3, 0.24)
        strip(p, M, arch(2.6, 6.0, 9.6, 1.3, 6, 4.0), arch(3.2, 6.0, 9.6, 1.6, 6, 4.0), -0.2, 0.1, "trim")  # 아래층 막힌 아치
        for i in range(6):  # 처마 밑 받침돌
            lbox(p, M, 1.1 + i * 1.08, 1.5 + i * 1.08, H - 1.2, H - 0.6, -0.3, 0.1, "trim", bev=0.07)
    # 지붕: 아래가 살짝 퍼지는 뾰족 지붕 + 구슬
    prism(p, cx, cy, H, H + 1.3, 4.85 * math.sqrt(2), "roof", 4, r1=4.0 * math.sqrt(2), a0=math.pi / 4)
    pyramid(p, cx, cy, H + 1.3, 4.0, 7.4, "roof")
    prism(p, cx, cy, H + 8.2, H + 8.7, 0.3, "roof", 8)
    ball(p, cx, cy, H + 9.1, 0.55, "roof", 8, 4)


def apse(p_wall, p_roof):
    hw, H = 9.0, 13.5
    xa = 62.0
    pts = [(X1, hw), (xa, hw)] + [(xa + hw * math.cos(math.radians(a)), hw * math.sin(math.radians(a))) for a in (45, 0, -45)] + [(xa, -hw), (X1, -hw)]
    lo = [(x, y, 0) for x, y in pts]
    hi = [(x, y, H) for x, y in pts]
    n = len(pts)
    for i in range(n - 1):
        p_wall.face([lo[i], lo[i + 1], hi[i + 1], hi[i]], "stone")
        a, b = pts[i], pts[i + 1]
        Mw = wf(a, b)
        L = math.dist(a, b)
        window(p_wall, Mw, L / 2, 3.0, 2.2, 8.4)
        lbox(p_wall, Mw, 0, L, H - 0.6, H, -0.4, 0.2, "trim", bev=0.12)
        for k in range(int(L / 1.2)):
            lbox(p_wall, Mw, 0.4 + k * 1.2, 0.8 + k * 1.2, H - 1.15, H - 0.6, -0.3, 0.1, "trim", bev=0.07)
        lbox(p_wall, Mw, 0, L, 0, 0.8, -0.35, 0.2, "shade", bev=0.15)
    p_wall.face(hi, "stone", flip=True)
    for i in range(1, n):  # 모서리 버팀벽 + 첨탑
        x, y = pts[i]
        ang = math.atan2(y, x - xa) if x > xa + 0.1 else math.copysign(math.pi / 2, y)
        dx, dy = math.cos(ang), math.sin(ang)
        Mb = wf((x - dy * 0.6, y + dx * 0.6), (x + dy * 0.6, y - dx * 0.6))
        lbox(p_wall, Mb, 0, 1.2, 0, 7.5, -1.5, 0.4, "stone", bev=0.16)
        lbox(p_wall, Mb, -0.12, 1.32, 7.3, 7.8, -1.68, 0.4, "trim", bev=0.14)
        lbox(p_wall, Mb, 0.05, 1.15, 7.8, H + 0.6, -0.9, 0.4, "stone", bev=0.16)
        pinnacle(p_wall, x + dx * 0.35, y + dy * 0.35, H + 0.6, 0.85, 1.0, 2.2)
    # 지붕: 용마루 A-B 로 모이는 경사면
    A, B = (X1 - 0.2, 0, 20.0), (xa + 1.0, 0, 20.0)
    e = [(x + (0.4 if x > xa else 0), y * 1.04, H) for x, y in pts]
    p_roof.face([e[0], e[1], B, A], "roof", flip=True)
    for i in range(1, 5):
        p_roof.face([e[i], e[i + 1], B], "roof", flip=True)
    p_roof.face([e[5], e[6], A, B], "roof", flip=True)
    p_roof.face([e[6], e[0], A], "roof", flip=True)
    kit.cross(p_roof, xa + 1.0, 0, 19.8, 2.6, along="y")


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Porch", "WestFront", "North", "South", "Roofs", "Tower", "Apse")}
    porch(parts["Porch"])
    west_front(parts["WestFront"])
    nave(parts["North"], parts["South"], parts["Roofs"])
    tower(parts["Tower"])
    apse(parts["Apse"], parts["Roofs"])
    out = os.path.join(ROOT, "assets", "landmarks")
    _, objs = kit.build(list(parts.values()), ID)
    total = 0
    for ob in objs:
        t = kit.tri_count(ob)
        total += t
        print(f"{ob.name:10s} {t:6d} tris")
    print("total", total)
    if "--nobake" not in sys.argv:
        kit.bake(objs)
    kit.export_glb(os.path.join(out, ID + ".glb"))
    if "--render" in sys.argv:
        d = sys.argv[sys.argv.index("--render") + 1]
        os.makedirs(d, exist_ok=True)
        views = {"front": ((-58, -74, 42), (35, -3, 12), 36), "back": ((120, 62, 46), (34, -3, 11), 42), "west": ((-70, 0, 15), (10, 0, 15), 55), "close": ((-22, -30, 14), (6, -4, 11), 40)}
        only = sys.argv[sys.argv.index("--views") + 1].split(",") if "--views" in sys.argv else list(views)
        for name in only:
            pos, target, lens = views[name]
            kit.render(os.path.join(d, name + ".png"), pos, target, lens=lens)


main()
