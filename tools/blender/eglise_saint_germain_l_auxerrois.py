"""
생제르맹 로세루아 성당 (슬롯 id: Eglise_Saint_Germain_l_Auxerrois) 을 코드로 짓기.
실행:  python tools/blender/eglise_saint_germain_l_auxerrois.py [--render 폴더]
결과:  assets/landmarks/Eglise_Saint_Germain_l_Auxerrois.glb

배치: 서쪽 정면이 -X 를 봄. 본당은 X 방향으로 길고, 종탑은 남쪽(-Y). 단위 m.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, arch_top, box, extrude, lbox, pinnacle, prism, pyramid, ring, strip, wf, window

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


def porch(p):
    H = 10.0
    M = wf((0, -15), (0, 15))  # u: 0..30
    box(p, 1.2, PX, -15, 15, 0, H, "stone")  # 현관 몸통 (문 뒤는 막힘)
    box(p, -0.3, PX + 0.1, -15.3, 15.3, 0, 0.7, "shade")  # 기단
    piers, widths = 0.9, [4.65, 4.65, 6.0, 4.65, 4.65]
    u = 0.0
    for k in range(6):  # 아치 사이 기둥 + 꼭대기 첨탑
        lbox(p, M, u, u + piers, 0, H, -0.55, 1.2, "stone")
        lbox(p, M, u - 0.12, u + piers + 0.12, 3.6, 4.0, -0.7, 0.2, "trim")
        lbox(p, M, u - 0.12, u + piers + 0.12, H - 0.5, H, -0.7, 0.2, "trim")
        pinnacle(p, -0.2, -15 + u + piers / 2, H, 0.75, 2.2, 2.0)
        if k < 5:
            W = widths[k]
            uc = u + piers + W / 2
            hs = 3.6 if k == 2 else 4.0
            top = arch_top(W, hs)
            a = arch(W, 0, hs, uc=uc, jamb=False)
            strip(p, M, a, [(x, H) for x, _ in a], 0, 1.2, "stone")  # 아치 위 벽
            inner = arch(W - 0.7, 0, hs, W - 0.35, uc=uc)
            strip(p, M, inner, arch(W, 0, hs, uc=uc), -0.25, 0.5, "trim")  # 아치 몰딩
            extrude(p, M, inner, 0.95, 1.25, "glass")  # 문 위 유리(팀파눔)
            dw = W * 0.31
            lbox(p, M, uc - dw, uc + dw, 0.7, hs + 0.5, 0.6, 1.0, "pink")  # 문
            lbox(p, M, uc - 0.05, uc + 0.05, 0.7, hs + 0.5, 0.55, 0.7, "dark")
            for s in (-1, 1):
                lbox(p, M, uc + s * dw * 0.5 - dw * 0.32, uc + s * dw * 0.5 + dw * 0.32, 1.3, hs - 0.2, 0.52, 0.62, "pink")
                lbox(p, M, uc + s * (dw + 0.25) - 0.25, uc + s * (dw + 0.25) + 0.25, 0.7, hs + 0.5, 0.45, 1.0, "trim")
            lbox(p, M, uc - dw - 0.5, uc + dw + 0.5, hs + 0.5, hs + 0.95, 0.4, 1.0, "trim")
            r = W * 0.17
            vc = hs + (top - hs) * 0.42
            ring(p, M, uc, vc, r * 0.5, r, 0.7, 1.0, "trim", 8)
            lbox(p, M, uc - 0.09, uc + 0.09, hs + 0.95, vc - r, 0.75, 1.0, "trim")
            # 아치 위 뾰족 박공 + 꼭대기 장식
            gv = H + (3.4 if k == 2 else 2.4)
            for s in (-1, 1):
                x0 = uc + s * (W / 2 + 0.25)
                v0 = hs + 0.35 * W
                extrude(p, M, [(x0, v0), (x0 - s * 0.45, v0), (uc, gv - 0.55), (uc, gv)], -0.4, 0.0, "trim")
            extrude(p, M, [(uc - (gv - H) * 0.42, H), (uc + (gv - H) * 0.42, H), (uc, gv - 0.4)], -0.15, 0.35, "trim")
            ring(p, M, uc, top + (gv - top) * 0.36, 0.2, 0.42, -0.3, -0.12, "gold", 8)
            pinnacle(p, -0.2, -15 + uc, gv - 0.3, 0.42, 0.5, 1.0)
            # 난간
            lbox(p, M, uc - W / 2, uc + W / 2, H + 1.15, H + 1.4, 0, 0.4, "trim")
            n = int(W / 0.62)
            for i in range(n):
                x = uc - W / 2 + (i + 0.5) * W / n
                if abs(x - uc) > (gv - H) * 0.42 * (1 - 0.6 / (gv - H)) - 0.1:
                    lbox(p, M, x - 0.11, x + 0.11, H, H + 1.15, 0.08, 0.32, "trim")
            u += piers + W
    # 현관 옆면: 막힌 벽 + 창 하나, 난간 띠
    for s, Ms in ((1, wf((1.2, 15), (PX, 15))), (-1, wf((PX, -15), (1.2, -15)))):
        window(p, Ms, (PX - 1.2) / 2, 1.6, 2.0, 5.0)
        lbox(p, Ms, 0, PX - 1.2, H - 0.5, H, -0.2, 0.2, "trim")
        lbox(p, Ms, 0, PX - 1.2, H, H + 1.4, 0, 0.4, "trim")


def west_front(p):
    M = wf((PX, -NAVE_HW), (PX, NAVE_HW))  # u: 0..12, 가운데 6
    box(p, PX, PX + 1.0, -NAVE_HW, NAVE_HW, 0, NAVE_H, "stone")
    Mc = wf((PX, 0), (PX, 1))
    extrude(p, Mc, [(-6.9, 19.4), (6.9, 19.4), (0, RIDGE + 0.9)], 0, 0.9, "stone")  # 박공 벽
    for s in (-1, 1):  # 박공 테두리
        extrude(p, Mc, [(s * 7.2, 19.2), (s * 6.5, 19.2), (0, RIDGE + 0.55), (0, RIDGE + 1.35)], -0.3, 1.1, "trim")
    kit.cross(p, PX + 0.4, 0, RIDGE + 1.2, 3.6)
    # 장미창
    vc, r = 15.3, 4.2
    extrude(p, Mc, kit.circle(0, vc, r, 20), -0.05, 0.3, "glass")
    ring(p, Mc, 0, vc, r, r + 0.75, -0.55, 0.2, "trim", 20)
    ring(p, Mc, 0, vc, r - 0.45, r, -0.35, 0.1, "gold", 20)
    ring(p, Mc, 0, vc, 0.55, 1.0, -0.4, 0.1, "gold", 10)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        c, s_ = math.cos(a), math.sin(a)
        ring(p, Mc, 2.35 * c, vc + 2.35 * s_, 0.75, 1.1, -0.32, 0.1, "gold", 8)
        b = a + math.pi / 8
        cb, sb = math.cos(b), math.sin(b)
        t = 0.11
        extrude(p, Mc, [(cb * 1.0 - sb * t, vc + sb * 1.0 + cb * t), (cb * 1.0 + sb * t, vc + sb * 1.0 - cb * t), (cb * 3.8 + sb * t, vc + sb * 3.8 - cb * t), (cb * 3.8 - sb * t, vc + sb * 3.8 + cb * t)], -0.3, 0.1, "gold")
    lbox(p, M, 0, 12, 20.0, 20.6, -0.35, 0.2, "trim")  # 장미창 위 띠
    # 장미창 위 뚫린 아케이드 띠
    for i in range(8):
        ring(p, M, 0.75 + i * 1.5, 21.35, 0.33, 0.6, -0.25, 0.05, "trim", 8)
    lbox(p, M, 0, 12, 22.0, 22.4, -0.3, 0.2, "trim")
    window(p, Mc, 0, 22.9, 1.7, 24.6, fw=0.25)
    # 양옆 계단탑 버팀벽 + 첨탑
    for s in (-1, 1):
        y = s * (NAVE_HW + 0.7)
        box(p, PX - 0.8, PX + 1.4, y - 1.1, y + 1.1, 0, 21.5, "stone")
        for z in (11.2, 16.0, 21.0):
            box(p, PX - 0.95, PX + 1.5, y - 1.25, y + 1.25, z, z + 0.45, "trim")
        pinnacle(p, PX + 0.3, y, 21.45, 1.5, 3.2, 3.6)
        # 측랑 서쪽 끝 벽과 반쪽 버팀 아치
        y0, y1 = (NAVE_HW, BODY_HW) if s > 0 else (-BODY_HW, -NAVE_HW)
        box(p, PX, PX + 0.8, y0, y1, 0, AISLE_H, "stone")
        Mf = wf((PX + 0.4, s * NAVE_HW), (PX + 0.4, s * (NAVE_HW + 1)))
        flying(p, Mf, 0.7)


def flying(p, Mf, t):
    """버팀 아치: 본당 벽(u=0)에서 바깥 버팀벽(u≈AISLE)으로 내려가는 비스듬한 팔."""
    n = 8
    A, B = [], []
    for i in range(n + 1):
        k = i / n
        u = 0.2 + k * (AISLE + 0.6)
        A.append((u, 18.4 - k * 6.0))
        # 아래쪽은 위로 볼록한 아치 (가운데가 가늘어짐)
        B.append((u, 16.6 - k * 5.9 + 1.25 * math.sin(math.pi * k)))
    strip(p, Mf, A, B, -t / 2, t / 2, "stone")
    strip(p, Mf, A, [(u, v + 0.3) for u, v in A], -t / 2 - 0.12, t / 2 + 0.12, "trim")


def nave(p_wall, p_roof):
    # 본당 벽과 동쪽 박공
    box(p_wall, X0 + 1, X1, -NAVE_HW, NAVE_HW, AISLE_TOP - 1, NAVE_H, "stone")
    Me = wf((X1, 1), (X1, 0))
    extrude(p_wall, wf((X1 - 0.8, 0), (X1 - 0.8, 1)), [(-6.8, 19.4), (6.8, 19.4), (0, RIDGE + 0.6)], 0, 0.8, "stone")
    # 지붕
    Mr = wf((X0 + 0.9, 0), (X0 + 0.9, 1))
    extrude(p_roof, Mr, [(-6.75, 19.55), (6.75, 19.55), (0, RIDGE)], 0, X1 - X0 - 1.7, "roof")
    box(p_roof, X0 + 0.9, X1 - 0.8, -0.18, 0.18, RIDGE - 0.15, RIDGE + 0.3, "shade")
    for s, Mw in ((1, wf((X0, NAVE_HW), (X1, NAVE_HW))), (-1, wf((X1, -NAVE_HW), (X0, -NAVE_HW)))):
        lbox(p_wall, Mw, 0, X1 - X0, NAVE_H - 0.7, NAVE_H - 0.1, -0.45, 0.2, "trim")  # 처마 띠
        for i in range(BAYS):
            uc = (i + 0.5) * BAY
            window(p_wall, Mw, uc, 13.6, 2.3, 15.9, fw=0.28)
        # 측랑: 벽, 창, 버팀벽, 버팀 아치, 지붕
        y = s * BODY_HW
        y0, y1 = (NAVE_HW, BODY_HW) if s > 0 else (-BODY_HW, -NAVE_HW)
        box(p_wall, X0 + 0.8, X1, y0, y1, 0, AISLE_H, "stone")
        Ma = wf((X0, y), (X1, y)) if s > 0 else wf((X1, y), (X0, y))
        lbox(p_wall, Ma, 0, X1 - X0, 0, 0.8, -0.3, 0.2, "shade")
        lbox(p_wall, Ma, 0, X1 - X0, AISLE_H - 0.55, AISLE_H, -0.4, 0.2, "trim")
        for i in range(BAYS):
            window(p_wall, Ma, (i + 0.5) * BAY, 2.6, 2.8, 5.2)
        for i in range(BAYS + 1):
            ub = i * BAY
            x = X0 + ub if s > 0 else X1 - ub
            lbox(p_wall, Ma, ub - 0.65, ub + 0.65, 0, 6.2, -1.9, 0, "stone")
            lbox(p_wall, Ma, ub - 0.75, ub + 0.75, 5.9, 6.4, -2.05, 0, "trim")
            lbox(p_wall, Ma, ub - 0.6, ub + 0.6, 6.4, 11.2, -1.25, 0.3, "stone")
            lbox(p_wall, Ma, ub - 0.72, ub + 0.72, 11.0, 11.45, -1.4, 0.4, "trim")
            pinnacle(p_wall, x, s * (BODY_HW + 0.45), 11.45, 0.95, 1.5, 2.4)
            if 0 < i:
                flying(p_wall, wf((x, s * NAVE_HW), (x, s * (NAVE_HW + 1))), 0.55)
        # 측랑 지붕 (본당 벽에 기대는 한쪽 경사)
        Mx = wf((X0 + 0.8, 0), (X0 + 0.8, 1))
        extrude(p_roof, Mx, [(s * (BODY_HW + 0.35), AISLE_H), (s * NAVE_HW, AISLE_H), (s * NAVE_HW, AISLE_TOP)], 0, X1 - X0 - 0.8, "roof")
        # 지붕창 3개
        for i in (1, 3, 5):
            x = X0 + (i + 0.5) * BAY + BAY / 2
            Md = wf((x - 1, s * 5.0), (x + 1, s * 5.0)) if s > 0 else wf((x + 1, s * 5.0), (x - 1, s * 5.0))
            lbox(p_roof, Md, 0.1, 1.9, 21.6, 23.6, 0.05, 1.7, "roof")
            lbox(p_roof, Md, 0.05, 1.95, 21.6, 23.6, -0.12, 0.1, "pink")
            extrude(p_roof, Md, arch(1.0, 21.9, 22.6, uc=1.0), -0.18, 0.0, "glass")
            extrude(p_roof, Md, [(-0.25, 23.5), (2.25, 23.5), (1.0, 24.7)], -0.3, 1.8, "roof", cap_col="pink")


def tower(p):
    x0, x1, y0, y1 = 40.0, 48.0, -BODY_HW - 8.0, -BODY_HW
    H = 32.0
    box(p, x0, x1, y0, y1, 0, H, "stone")
    box(p, x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, 0, 0.9, "shade")
    for z in (14.6, 23.0, 31.4):
        box(p, x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, z, z + 0.6, "trim")
    for cx in (x0 + 0.5, x1 - 0.5):  # 모서리 기둥
        for cy in (y0 + 0.5, y1 - 0.5):
            box(p, cx - 0.75, cx + 0.75, cy - 0.75, cy + 0.75, 0, H, "stone")
    walls = [wf((x1, y0), (x0, y0)), wf((x0, y0), (x0, y1)), wf((x1, y1), (x1, y0)), wf((x0, y1), (x1, y1))]
    for M in walls:
        for v0 in (16.6, 25.0):
            for uc in (2.55, 5.45):  # 층마다 둥근 아치 구멍 한 쌍
                extrude(p, M, arch(1.9, v0, v0 + 3.2, 0.95, 5, uc), -0.02, 0.4, "dark")
                strip(p, M, arch(1.9, v0, v0 + 3.2, 0.95, 5, uc), arch(2.5, v0, v0 + 3.2, 1.25, 5, uc), -0.28, 0.2, "trim")
                lbox(p, M, uc - 1.4, uc + 1.4, v0 - 0.3, v0, -0.4, 0.2, "trim")
            lbox(p, M, 3.75, 4.25, v0, v0 + 3.2, -0.3, 0.2, "trim")
        # 아래층 막힌 아치 장식
        strip(p, M, arch(2.6, 6.0, 9.6, 1.3, 5, 4.0), arch(3.2, 6.0, 9.6, 1.6, 5, 4.0), -0.2, 0.1, "trim")
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    pyramid(p, cx, cy, H, 4.75, 8.2, "roof")
    prism(p, cx, cy, H + 7.6, H + 8.6, 0.5, "roof", 8)


def apse(p_wall, p_roof):
    hw, H = 9.0, 13.5
    xa = 62.0
    ringpts = [(X1, hw), (xa, hw)] + [(xa + hw * math.cos(math.radians(a)), hw * math.sin(math.radians(a))) for a in (45, 0, -45)] + [(xa, -hw), (X1, -hw)]
    M0 = wf((0, 0), (1, 0))
    # 몸통 (위에서 본 모양을 그대로 세움)
    lo = [(x, y, 0) for x, y in ringpts]
    hi = [(x, y, H) for x, y in ringpts]
    n = len(ringpts)
    for i in range(n - 1):
        p_wall.face([lo[i], lo[i + 1], hi[i + 1], hi[i]], "stone")
        a, b = ringpts[i], ringpts[i + 1]
        Mw = wf(a, b)
        L = math.dist(a, b)
        window(p_wall, Mw, L / 2, 3.0, 2.2, 8.4)
        lbox(p_wall, Mw, 0, L, H - 0.6, H, -0.35, 0.2, "trim")
        lbox(p_wall, Mw, 0, L, 0, 0.8, -0.3, 0.2, "shade")
    p_wall.face(hi, "stone", flip=True)
    # 모서리 버팀벽 + 첨탑
    for i in range(1, n):
        x, y = ringpts[i]
        ang = math.atan2(y, x - xa) if x > xa - 0.1 else math.copysign(math.pi / 2, y)
        if i == n - 1:
            ang = -math.pi / 2
        dx, dy = math.cos(ang), math.sin(ang)
        Mb = wf((x - dy * 0.6, y + dx * 0.6), (x + dy * 0.6, y - dx * 0.6))
        lbox(p_wall, Mb, 0, 1.2, 0, 7.5, -1.5, 0.4, "stone")
        lbox(p_wall, Mb, -0.1, 1.3, 7.3, 7.75, -1.65, 0.4, "trim")
        lbox(p_wall, Mb, 0.05, 1.15, 7.75, H + 0.6, -0.9, 0.4, "stone")
        pinnacle(p_wall, x + dx * 0.35, y + dy * 0.35, H + 0.6, 0.85, 1.0, 2.0)
    # 지붕: 용마루 A-B 로 모이는 경사면
    A, B = (X1 - 0.2, 0, 20.0), (xa + 1.0, 0, 20.0)
    e = [(x * 1.0 + (0.4 if x > xa else 0), y * 1.04, H) for x, y in ringpts]
    p_roof.face([e[0], e[1], B, A], "roof", flip=True)
    for i in range(1, 4):
        p_roof.face([e[i], e[i + 1], B], "roof", flip=True)
    p_roof.face([e[4], e[5], B], "roof", flip=True)
    p_roof.face([e[5], e[6], A, B], "roof", flip=True)
    p_roof.face([e[6], e[0], A], "roof", flip=True)
    kit.cross(p_roof, xa + 1.0, 0, 19.8, 2.6, along="y")


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Porch", "WestFront", "Walls", "Roofs", "Tower", "Apse")}
    porch(parts["Porch"])
    west_front(parts["WestFront"])
    nave(parts["Walls"], parts["Roofs"])
    tower(parts["Tower"])
    apse(parts["Apse"], parts["Roofs"])
    out = os.path.join(ROOT, "assets", "landmarks")
    os.makedirs(out, exist_ok=True)
    kit.build(list(parts.values()), ID, os.path.join(out, "palette.png"))
    total = 0
    for p in parts.values():
        total += p.tris()
        print(f"{p.name:10s} {p.tris():6d} tris")
    print("total", total)
    kit.export_glb(os.path.join(out, ID + ".glb"))
    if "--render" in sys.argv:
        d = sys.argv[sys.argv.index("--render") + 1]
        os.makedirs(d, exist_ok=True)
        views = {"front": ((-58, -74, 42), (35, -3, 12), 36), "back": ((120, 62, 46), (34, -3, 11), 50), "west": ((-70, 0, 15), (10, 0, 15), 55)}
        only = sys.argv[sys.argv.index("--views") + 1].split(",") if "--views" in sys.argv else list(views)
        for name in only:
            pos, target, lens = views[name]
            kit.render(os.path.join(d, name + ".png"), pos, target, lens=lens)


main()
