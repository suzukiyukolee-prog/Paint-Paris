"""
생제르베 생프로테 성당 (슬롯 id: Eglise_Saint_Gervais) 을 코드로 짓기.
실행:  python tools/blender/eglise_saint_gervais.py [--render 폴더] [--views front,back,close] [--nobake]

배치(슬롯 좌표, m): 고전 양식 서쪽 정면(3단 쌍기둥: 도리아·이오니아·코린트 + 둥근 박공)이 -X 를 봄.
고딕 본당은 X 방향으로 길고(축 y = -3.25), 버팀 아치와 가파른 슬레이트 지붕. 종탑은 북쪽(+Y).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, arch_top, ball, box, column, cone, extrude, lbox, pinnacle, prism, pyramid, ring, strip, wf, window
from mathutils import Matrix

ID = "Eglise_Saint_Gervais"
IZ = Matrix.Identity(4)  # u = x, v = y, w = z (바닥 다각형을 위로 밀 때)

AY = -3.25  # 본당 축
NH = 5.5  # 본당 반폭
AW = 6.75  # 측랑 폭
FX = -38.2  # 정면 벽
FD = 3.6  # 정면 덩어리 두께
XB = FX + FD  # 본당 시작
XE = 25.0  # 본당 곧은 부분 끝
XC = -27.15  # 예배당 줄 시작
YS, YN = -19.75, 19.5  # 남·북 바깥벽
BAYS = 8
BAY = (XE - XB) / BAYS
TB = 5  # 익랑이 있는 칸
NAVE_H, RIDGE = 25.0, 33.6
AH, ATOP = 13.0, 16.2  # 측랑 벽 높이, 측랑 지붕이 본당에 닿는 높이
CH = 10.0  # 예배당 벽 높이
L1T, L2T, L3T = 12.6, 23.2, 33.0  # 정면 각 단의 윗선


def baluster_row(p, M, u0, u1, v, h=1.25, w=-0.25):
    """고전식 난간: 아래·위 띠 + 통통한 난간동자."""
    lbox(p, M, u0, u1, v, v + 0.22, w - 0.22, w + 0.22, "trim")
    lbox(p, M, u0, u1, v + h - 0.25, v + h, w - 0.26, w + 0.26, "trim", bev=0.07)
    n = max(1, int((u1 - u0) / 0.75))
    for i in range(n):
        q = M @ kit.Vector((u0 + (i + 0.5) * (u1 - u0) / n, v + 0.22, w))
        prism(p, q.x, q.y, q.z, q.z + h - 0.47, 0.2, "trim", 6, r1=0.1)


def entablature(p, M, u0, u1, v, h, wo, dent=True):
    """기둥 위 수평 띠 3겹: 아키트레이브, 프리즈, 돌출 코니스 (+ 이빨 장식)."""
    lbox(p, M, u0, u1, v, v + h * 0.3, wo, 0.2, "trim", bev=0.08)
    lbox(p, M, u0 + 0.05, u1 - 0.05, v + h * 0.3, v + h * 0.66, wo + 0.12, 0.2, "stone")
    lbox(p, M, u0 - 0.3, u1 + 0.3, v + h * 0.66, v + h, wo - 0.45, 0.2, "trim", bev=0.14)
    if dent:
        n = int((u1 - u0) / 0.8)
        for i in range(n):
            uu = u0 + (i + 0.5) * (u1 - u0) / n
            lbox(p, M, uu - 0.17, uu + 0.17, v + h * 0.46, v + h * 0.66, wo - 0.22, 0.1, "trim")


def statue(p, x, y, z, h, col="trim"):
    """조각상을 둥근 덩어리로: 받침 + 몸 + 어깨 + 머리."""
    prism(p, x, y, z, z + h * 0.12, h * 0.24, col, 8)
    prism(p, x, y, z + h * 0.12, z + h * 0.72, h * 0.2, col, 8, r1=h * 0.13)
    ball(p, x, y, z + h * 0.66, h * 0.19, col, 8, 4)
    ball(p, x, y, z + h * 0.88, h * 0.12, col, 8, 4)


def rwin(p, M, uc, v0, W, hs, fw=0.3, bars=1):
    """둥근 아치 창 + 세로 창살 + 쐐기돌."""
    window(p, M, uc, v0, W, hs, R=W / 2, fw=fw, tracery=False)
    for k in range(bars):
        uu = uc + (k - (bars - 1) / 2) * W / (bars + 1) * 1.0
        lbox(p, M, uu - 0.08, uu + 0.08, v0, hs + W / 2 - 0.1, -0.14, 0.1, "trim")
    lbox(p, M, uc - W / 2, uc + W / 2, hs - 0.1, hs + 0.1, -0.14, 0.1, "trim")
    lbox(p, M, uc - 0.3, uc + 0.3, hs + W / 2 - 0.1, hs + W / 2 + fw + 0.3, -0.45, 0.1, "trim", bev=0.08)


def facade(p):
    Y0, Y1 = AY - NH - AW, AY + NH + AW  # -15.5 .. 9
    Wd = Y1 - Y0
    uc = Wd / 2
    M = wf((FX, Y0), (FX, Y1))
    box(p, FX, XB, Y0, Y1, 0, L2T, "stone")
    box(p, FX, XB, AY - 6.4, AY + 6.4, L2T, L3T, "stone")
    box(p, FX - 1.3, FX, Y0 - 0.1, Y1 + 0.1, 0, 0.35, "shade", bev=0.1)  # 계단
    box(p, FX - 0.95, FX, Y0, Y1, 0.35, 0.7, "shade", bev=0.1)
    lbox(p, M, 0, Wd, 0.7, 2.0, -0.3, 0.1, "shade", bev=0.12)
    pairs = [1.9, 8.2, 16.3, 22.6]
    cx = FX - 0.85

    # 1단: 도리아
    entablature(p, M, 0, Wd, 10.4, L1T - 10.4, -0.45)
    for u in pairs:
        lbox(p, M, u - 1.5, u + 1.5, 0.7, 2.0, -1.5, 0, "shade", bev=0.15)
        for d in (-0.78, 0.78):
            column(p, cx, Y0 + u + d, 2.0, 10.4, 0.5, "trim", 10)
            lbox(p, M, u + d - 0.72, u + d + 0.72, 10.05, 10.42, -1.57, -0.1, "trim", bev=0.08)  # 네모 머릿돌
        entablature(p, M, u - 1.45, u + 1.45, 10.4, L1T - 10.4, -1.45, dent=False)
        for d in (-0.9, 0, 0.9):  # 트리글리프
            lbox(p, M, u + d - 0.2, u + d + 0.2, 11.1, 11.82, -1.42, 0, "shade")
    # 가운데 문 (둥근 아치) + 양옆 문
    for uu, W, hs in ((uc, 4.0, 6.0), (5.05, 2.5, 5.0), (Wd - 5.05, 2.5, 5.0)):
        a = arch(W, 0.7, hs, W / 2, 8, uu)
        extrude(p, M, a, -0.05, 0.3, "pink")
        strip(p, M, a, arch(W + 0.8, 0.7, hs, W / 2 + 0.4, 8, uu), -0.35, 0.2, "trim")
        lbox(p, M, uu - 0.06, uu + 0.06, 0.7, hs + W / 2, -0.12, 0.1, "dark")
        lbox(p, M, uu - W / 2, uu + W / 2, hs - 0.15, hs + 0.15, -0.16, 0.1, "trim")
        for s in (-1, 1):
            lbox(p, M, uu + s * W / 4 - W * 0.16, uu + s * W / 4 + W * 0.16, 1.3, hs - 0.6, -0.14, 0.1, "pink", bev=0.05)
            q = M @ kit.Vector((uu + s * 0.3, 3.0, -0.2))
            ball(p, q.x, q.y, q.z, 0.13, "gold", 6, 3)
        lbox(p, M, uu - 0.3, uu + 0.3, hs + W / 2 - 0.1, hs + W / 2 + 0.75, -0.5, 0.1, "trim", bev=0.08)
    for uu in (5.05, Wd - 5.05):  # 옆문 위 둥근 장식창
        extrude(p, M, kit.circle(uu, 8.6, 0.85, 12), -0.03, 0.2, "glass")
        ring(p, M, uu, 8.6, 0.85, 1.2, -0.3, 0.1, "trim", 12)
    # 가운데 문 위 세모 박공
    extrude(p, M, [(uc - 5.7, L1T), (uc + 5.7, L1T), (uc, L1T + 2.5)], -1.4, 0.1, "trim", bev=0.1)
    extrude(p, M, [(uc - 4.2, L1T + 0.25), (uc + 4.2, L1T + 0.25), (uc, L1T + 2.05)], -1.52, -1.3, "stone")
    extrude(p, M, kit.circle(uc, L1T + 0.95, 0.42, 10), -1.62, -1.5, "gold")

    # 2단: 이오니아
    lbox(p, M, 0, Wd, L1T, 13.8, -0.25, 0.1, "stone")
    entablature(p, M, 0, Wd, 21.2, L2T - 21.2, -0.4)
    for u in pairs:
        lbox(p, M, u - 1.45, u + 1.45, L1T, 13.8, -1.45, 0, "stone", bev=0.12)
        for d in (-0.78, 0.78):
            column(p, cx, Y0 + u + d, 13.8, 21.2, 0.45, "trim", 10)
            for s in (-1, 1):  # 소용돌이 머리 장식
                ball(p, cx - 0.1, Y0 + u + d + s * 0.55, 20.8, 0.26, "gold", 8, 4)
        entablature(p, M, u - 1.4, u + 1.4, 21.2, L2T - 21.2, -1.4, dent=False)
    rwin(p, M, uc, 15.6, 3.8, 18.0, bars=2)
    for uu in (5.05, Wd - 5.05):
        rwin(p, M, uu, 14.9, 2.5, 17.6)

    # 3단: 코린트 (가운데만) + 둥근 박공
    u0, u1 = uc - 6.4, uc + 6.4
    lbox(p, M, u0, u1, L2T, 24.4, -0.25, 0.1, "stone")
    entablature(p, M, u0, u1, 31.2, L3T - 31.2, -0.4)
    for u in pairs[1:3]:
        lbox(p, M, u - 1.4, u + 1.4, L2T, 24.4, -1.4, 0, "stone", bev=0.12)
        for d in (-0.78, 0.78):
            column(p, cx, Y0 + u + d, 24.4, 31.2, 0.42, "trim", 10)
            prism(p, cx, Y0 + u + d, 30.25, 30.95, 0.5, "gold", 8, r1=0.72)  # 잎 모양 머리
        entablature(p, M, u - 1.35, u + 1.35, 31.2, L3T - 31.2, -1.35, dent=False)
    rwin(p, M, uc, 25.3, 3.4, 27.7, bars=2)
    # 둥근(활꼴) 박공
    hw, rise = 6.9, 3.4
    R = (hw * hw + rise * rise) / (2 * rise)
    a0 = math.asin(hw / R)
    arc = [(uc + R * math.sin(a0 * (2 * i / 12 - 1)), L3T - (R - rise) + R * math.cos(a0 * (2 * i / 12 - 1))) for i in range(13)]
    extrude(p, M, arc, -0.6, FD * 0.6, "stone")
    inner = [(uc + (u - uc) * 0.86, L3T + 0.15 + (v - L3T) * 0.8) for u, v in arc]
    strip(p, M, inner, [(u, v + 0.12) for u, v in arc], -1.65, 0.2, "trim")
    lbox(p, M, uc - hw - 0.2, uc + hw + 0.2, L3T - 0.05, L3T + 0.4, -1.75, 0.2, "trim", bev=0.1)
    extrude(p, M, kit.circle(uc, L3T + 1.5, 0.75, 12), -0.75, -0.5, "gold")
    box(p, cx - 0.6, cx + 1.2, AY - 0.6, AY + 0.6, L3T + rise - 0.1, L3T + rise + 0.9, "trim", bev=0.12)
    kit.cross(p, cx + 0.3, AY, L3T + rise + 0.9, 2.7)
    for s in (-1, 1):  # 박공 양끝 단지
        prism(p, cx + 0.3, AY + s * 6.3, L3T + 0.4, L3T + 1.0, 0.3, "trim", 8, r1=0.5)
        ball(p, cx + 0.3, AY + s * 6.3, L3T + 1.45, 0.55, "trim", 8, 4)
        cone(p, cx + 0.3, AY + s * 6.3, L3T + 1.8, 0.3, 0.8, "gold")
    # 3단 양옆: 난간 + 앉은 조각상
    baluster_row(p, M, 0.2, u0 - 0.2, L2T, w=-0.5)
    baluster_row(p, M, u1 + 0.2, Wd - 0.2, L2T, w=-0.5)
    for u in (pairs[0], pairs[3]):
        lbox(p, M, u - 1.2, u + 1.2, L2T, L2T + 1.5, -1.5, 0.6, "trim", bev=0.14)
        statue(p, cx + 0.3, Y0 + u, L2T + 1.5, 3.3)
    for s in (-1, 1):  # 3단 덩어리 옆의 작은 버팀 소용돌이
        ub = uc + s * 6.4
        extrude(p, M, [(ub, L2T), (ub + s * 2.6, L2T), (ub + s * 0.5, L2T + 5.0), (ub, L2T + 5.0)], 0.3, 1.5, "stone", bev=0.15)
        q = M @ kit.Vector((ub + s * 2.4, L2T + 0.6, 0.9))
        ball(p, q.x, q.y, q.z, 0.75, "trim", 8, 4)
    # 정면 덩어리 옆면: 띠 돌리기
    for Ms in (wf((XB, Y1), (FX, Y1)), wf((FX, Y0), (XB, Y0))):
        lbox(p, Ms, 0, FD, 0, 2.0, -0.3, 0.1, "shade", bev=0.12)
        entablature(p, Ms, 0, FD, 10.4, L1T - 10.4, -0.45, dent=False)
        entablature(p, Ms, 0, FD, 21.2, L2T - 21.2, -0.4, dent=False)
    for Ms in (wf((XB, AY + 6.4), (FX, AY + 6.4)), wf((FX, AY - 6.4), (XB, AY - 6.4))):
        entablature(p, Ms, 0, FD, 31.2, L3T - 31.2, -0.4, dent=False)


def flying(p, Mf, t, L, v0=22.4, drop=5.2):
    n = 10
    A, B = [], []
    for i in range(n + 1):
        k = i / n
        u = 0.2 + k * (L + 0.4)
        A.append((u, v0 - k * drop))
        B.append((u, v0 - 1.8 - k * (drop - 0.1) + 1.2 * math.sin(math.pi * k)))
    strip(p, Mf, A, B, -t / 2, t / 2, "stone")
    strip(p, Mf, A, [(u, v + 0.32) for u, v in A], -t / 2 - 0.13, t / 2 + 0.13, "trim")


def side(p, pr, s):
    """본당 한쪽(s = +1 북, -1 남)."""
    yn, ya, yo = AY + s * NH, AY + s * (NH + AW), (YN if s > 0 else YS)
    L = XE - XB

    def fr(y):  # 바깥이 s 쪽인 벽 틀과 x → u 변환
        if s > 0:
            return wf((XB, y), (XE, y)), (lambda x: x - XB)
        return wf((XE, y), (XB, y)), (lambda x: XE - x)

    Mw, U = fr(yn)
    lbox(p, Mw, 0, L, NAVE_H - 0.7, NAVE_H - 0.1, -0.5, 0.2, "trim", bev=0.12)
    for i in range(int(L / 1.3)):
        lbox(p, Mw, 0.4 + i * 1.3, 0.85 + i * 1.3, NAVE_H - 1.25, NAVE_H - 0.7, -0.4, 0.1, "trim", bev=0.08)
    for i in range(BAYS):
        if i != TB:
            window(p, Mw, U(XB + (i + 0.5) * BAY), 17.4, 2.7, 20.3, fw=0.28)
    # 측랑
    y0, y1 = min(yn, ya), max(yn, ya)
    box(p, XB, XE + 2, y0, y1, 0, AH, "stone")
    Ma, _ = fr(ya)
    lbox(p, Ma, 0, L, AH - 0.5, AH, -0.4, 0.2, "trim", bev=0.1)
    uw = U(XB + 0.5 * BAY)  # 서쪽 첫 칸은 측랑 벽이 바로 보임
    window(p, Ma, uw, 2.8, 2.8, 6.4)
    lbox(p, Ma, uw - BAY / 2, uw + BAY / 2, 0, 0.9, -0.35, 0.2, "shade", bev=0.15)
    Mx = wf((XB, 0), (XB, 1))
    extrude(pr, Mx, [(ya + s * 0.35, AH), (yn, AH), (yn, ATOP)], 0, XE + 2 - XB, "roof")
    # 버팀 기둥 + 버팀 아치
    for i in range(BAYS + 1):
        x = XB + i * BAY
        if i == 0:
            x += 0.7
        ya0, ya1 = sorted((ya - s * 0.4, ya + s * 1.3))
        box(p, x - 0.65, x + 0.65, ya0, ya1, 0, 18.0, "stone", bev=0.16)
        box(p, x - 0.8, x + 0.8, ya0 - 0.15, ya1 + 0.15, 17.8, 18.4, "trim", bev=0.14)
        pinnacle(p, x, ya + s * 0.45, 18.4, 1.0, 1.4, 2.8)
        if i not in (TB, TB + 1):
            flying(p, wf((x, yn), (x, yn + s)), 0.6, AW)
    # 예배당 줄
    c0, c1 = min(ya, yo), max(ya, yo)
    xc1 = 27.0
    box(p, XC, xc1, c0, c1, 0, CH, "stone")
    Mo, Uo = (wf((XC, yo), (xc1, yo)), (lambda x: x - XC)) if s > 0 else (wf((xc1, yo), (XC, yo)), (lambda x: xc1 - x))
    Lc = xc1 - XC
    lbox(p, Mo, 0, Lc, 0, 0.9, -0.35, 0.2, "shade", bev=0.15)
    lbox(p, Mo, 0, Lc, CH - 0.55, CH, -0.45, 0.2, "trim", bev=0.12)
    for i in range(1, BAYS):
        if i == TB or (s > 0 and i == 3):
            continue
        window(p, Mo, Uo(XB + (i + 0.5) * BAY), 2.4, 2.6, 5.4)
    for i in range(1, BAYS + 1):
        ub = Uo(XB + i * BAY)
        lbox(p, Mo, ub - 0.6, ub + 0.6, 0, 7.0, -1.2, 0, "stone", bev=0.16)
        lbox(p, Mo, ub - 0.72, ub + 0.72, 6.8, 7.3, -1.32, 0, "trim", bev=0.14)
        lbox(p, Mo, ub - 0.5, ub + 0.5, 7.3, CH + 0.3, -0.7, 0.2, "stone", bev=0.14)
        q = Mo @ kit.Vector((ub, CH + 0.3, -0.25))
        pinnacle(p, q.x, q.y, q.z, 0.7, 0.7, 1.7)
    Mxc = wf((XC, 0), (XC, 1))
    if s < 0:  # 남쪽: 측랑 벽에 기대는 한쪽 경사
        extrude(pr, Mxc, [(yo - 0.35, CH), (ya, CH), (ya, AH - 0.5)], 0, Lc, "roof")
        box(p, XC, XC + 0.6, c0, c1, CH - 0.2, CH + 0.2, "trim")
    else:  # 북쪽: 맞배 지붕 + 양끝 박공 벽
        ym = (ya + yo) / 2
        extrude(pr, Mxc, [(ya, CH), (yo + 0.35, CH), (ym, CH + 4.6)], 0.3, Lc - 0.3, "roof")
        for xg in (XC, xc1 - 0.6):
            extrude(p, wf((xg, 0), (xg, 1)), [(ya, CH), (yo, CH), (ym, CH + 4.9)], 0, 0.6, "stone")
        window(p, wf((XC, ya), (XC, yo)), (yo - ya) / 2, 2.6, 2.8, 5.6)
        lbox(p, wf((XC, ya), (XC, yo)), 0, yo - ya, 0, 0.9, -0.35, 0.2, "shade", bev=0.15)
    # 서쪽 첫 칸 뒤 예배당 줄의 서쪽 끝 벽(남쪽)
    if s < 0:
        Mwst = wf((XC, yo), (XC, ya))
        lbox(p, Mwst, 0, ya - yo, 0, 0.9, -0.35, 0.2, "shade", bev=0.15)


def nave(pn, ps, pr):
    box(pn, XB, XE, AY - NH, AY + NH, AH - 1, NAVE_H, "stone")
    Mr = wf((XB - 0.1, 0), (XB - 0.1, 1))
    extrude(pr, Mr, [(AY - NH - 0.75, NAVE_H - 0.4), (AY + NH + 0.75, NAVE_H - 0.4), (AY, RIDGE)], 0, XE - XB + 0.1, "roof")
    box(pr, XB, XE, AY - 0.2, AY + 0.2, RIDGE - 0.15, RIDGE + 0.32, "shade", bev=0.1)
    side(pn, pr, 1)
    side(ps, pr, -1)


def transept(p, pr):
    x0, x1 = XB + TB * BAY, XB + (TB + 1) * BAY
    xm = (x0 + x1) / 2
    TR = 32.0
    box(p, x0, x1, YS, YN, 0, NAVE_H, "stone")
    extrude(pr, kit.I4, [(x0 - 0.5, NAVE_H - 0.4), (x1 + 0.5, NAVE_H - 0.4), (xm, TR)], -YN + 0.7, -YS - 0.7, "roof")
    # 교차부 작은 납 첨탑
    prism(pr, xm, AY, RIDGE - 1.2, RIDGE + 1.6, 1.0, "lead", 8)
    prism(pr, xm, AY, RIDGE + 1.6, RIDGE + 2.0, 1.3, "lead", 8)
    cone(pr, xm, AY, RIDGE + 2.0, 1.1, 6.5, "lead")
    ball(pr, xm, AY, RIDGE + 8.5, 0.35, "gold", 8, 4)
    for s in (-1, 1):
        y = YN if s > 0 else YS
        M = wf((x0, y), (x1, y)) if s > 0 else wf((x1, y), (x0, y))
        W = x1 - x0
        extrude(p, M, [(-0.3, NAVE_H - 0.5), (W + 0.3, NAVE_H - 0.5), (W / 2, TR + 0.9)], 0, 0.8, "stone")
        for k in (-1, 1):  # 박공 테두리
            extrude(p, M, [(W / 2 + k * (W / 2 + 0.6), NAVE_H - 0.7), (W / 2 + k * (W / 2 - 0.1), NAVE_H - 0.7), (W / 2, TR + 0.5), (W / 2, TR + 1.3)], -0.3, 1.0, "trim")
        q = M @ kit.Vector((W / 2, TR + 1.0, 0.4))
        pinnacle(p, q.x, q.y, q.z, 0.6, 0.5, 1.6)
        lbox(p, M, 0, W, 0, 0.9, -0.35, 0.2, "shade", bev=0.15)
        lbox(p, M, 0, W, NAVE_H - 0.9, NAVE_H - 0.4, -0.4, 0.2, "trim", bev=0.1)
        window(p, M, W / 2, 9.0, 3.8, 17.0, fw=0.35)
        ring(p, M, W / 2, 27.3, 0.9, 1.3, -0.3, 0.1, "trim", 12)
        extrude(p, M, kit.circle(W / 2, 27.3, 0.9, 12), -0.05, 0.1, "glass")
        # 옆문
        a = arch(2.4, 0.5, 4.6, uc=W / 2)
        extrude(p, M, a, -0.05, 0.3, "pink")
        strip(p, M, a, arch(3.1, 0.5, 4.6, 2.75, uc=W / 2), -0.35, 0.2, "trim")
        lbox(p, M, W / 2 - 0.05, W / 2 + 0.05, 0.5, 6.4, -0.12, 0.1, "dark")
        for uu in (0, W):  # 모서리 버팀벽
            lbox(p, M, uu - 0.7, uu + 0.7, 0, 20.0, -1.2, 0.2, "stone", bev=0.18)
            lbox(p, M, uu - 0.82, uu + 0.82, 19.8, 20.4, -1.3, 0.2, "trim", bev=0.14)
            lbox(p, M, uu - 0.55, uu + 0.55, 20.4, NAVE_H + 0.5, -0.6, 0.3, "stone", bev=0.14)
            q = M @ kit.Vector((uu, NAVE_H + 0.5, -0.1))
            pinnacle(p, q.x, q.y, q.z, 0.85, 1.0, 2.4)


def tower(p):
    x0, x1, y0, y1 = XB + 3 * BAY + 0.1, XB + 4 * BAY - 0.1, 12.2, YN
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hw = (x1 - x0) / 2
    H = 38.0
    box(p, x0, x1, y0, y1, 0, H, "stone", bev=0.3)
    box(p, x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, 0, 1.0, "shade", bev=0.18)
    for z in (15.0, 25.4):
        box(p, x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, z, z + 0.6, "trim", bev=0.16)
    box(p, x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, H - 1.3, H - 0.8, "trim", bev=0.12)
    box(p, x0 - 0.6, x1 + 0.6, y0 - 0.6, y1 + 0.6, H - 0.8, H, "trim", bev=0.2)
    for px_ in (x0 + 0.4, x1 - 0.4):
        for py in (y0 + 0.4, y1 - 0.4):
            box(p, px_ - 0.75, px_ + 0.75, py - 0.75, py + 0.75, 1.0, H - 1.3, "stone", bev=0.22)
    Wt = x1 - x0
    walls = [wf((x1, y0), (x0, y0)), wf((x0, y0), (x0, y1)), wf((x1, y1), (x1, y0)), wf((x0, y1), (x1, y1))]
    for k, M in enumerate(walls):
        # 종루: 키 큰 둥근 아치 구멍 한 쌍 + 덧창살
        for uc in (Wt / 2 - 1.35, Wt / 2 + 1.35):
            a = arch(1.8, 27.0, 34.2, 0.9, 6, uc)
            extrude(p, M, a, -0.02, 0.4, "dark")
            strip(p, M, a, arch(2.4, 27.0, 34.2, 1.2, 6, uc), -0.3, 0.2, "trim")
            for j in range(1, 8):
                lbox(p, M, uc - 0.85, uc + 0.85, 27.0 + j * 0.9, 27.22 + j * 0.9, -0.12, 0.2, "shade")
        lbox(p, M, 1.2, Wt - 1.2, 26.6, 27.0, -0.45, 0.2, "trim", bev=0.1)
        lbox(p, M, Wt / 2 - 0.25, Wt / 2 + 0.25, 27.0, 35.6, -0.4, 0.1, "trim", bev=0.1)
        if k != 0:
            window(p, M, Wt / 2, 17.0, 1.8, 20.5, fw=0.25)  # 중간층 고딕 창
            window(p, M, Wt / 2, 4.0, 2.0, 8.5, fw=0.25)
        for i in range(5):
            lbox(p, M, 1.3 + i * 1.12, 1.7 + i * 1.12, H - 1.85, H - 1.3, -0.3, 0.1, "trim", bev=0.07)
        baluster_row(p, M, 0.3, Wt - 0.3, H, h=1.2, w=-0.2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            xx, yy = cx + sx * (hw + 0.1), cy + sy * (hw + 0.1)
            box(p, xx - 0.45, xx + 0.45, yy - 0.45, yy + 0.45, H, H + 1.5, "trim", bev=0.1)
            ball(p, xx, yy, H + 1.9, 0.5, "trim", 8, 4)
    # 꼭대기: 팔각 등탑 + 납 돔 + 십자가
    prism(p, cx, cy, H, H + 0.6, 2.9, "trim", 8)
    prism(p, cx, cy, H + 0.6, H + 4.6, 2.4, "stone", 8)
    for i in range(8):
        a = math.pi / 8 + (i + 0.5) * math.pi / 4
        d = 2.4 * math.cos(math.pi / 8)
        px_, py = cx + d * math.cos(a), cy + d * math.sin(a)
        Mo = wf((px_ + math.sin(a), py - math.cos(a)), (px_ - math.sin(a), py + math.cos(a)))
        extrude(p, Mo, arch(0.9, H + 1.2, H + 3.2, 0.45, 5, 1.0), -0.06, 0.2, "dark")
    prism(p, cx, cy, H + 4.6, H + 5.1, 2.75, "trim", 8)
    prev = None
    for k in range(7):  # 돔
        a = k / 6 * math.pi / 2
        r, z = 2.5 * math.cos(a) + 0.02, H + 5.1 + 3.2 * math.sin(a)
        if prev:
            prism(p, cx, cy, prev[1], z, prev[0], "lead", 12, r1=r)
        prev = (r, z)
    prism(p, cx, cy, H + 8.2, H + 9.4, 0.5, "lead", 8)
    ball(p, cx, cy, H + 9.7, 0.55, "gold", 8, 4)
    kit.cross(p, cx, cy, H + 10.0, 2.4)


def chevet(pw, pr):
    # 높은 성가대 끝 (반팔각)
    xa = XE + 2.0
    pts = [(XE, AY + NH), (xa, AY + NH)] + [(xa + NH * math.cos(math.radians(a)), AY + NH * math.sin(math.radians(a))) for a in (45, 0, -45)] + [(xa, AY - NH), (XE, AY - NH)]
    n = len(pts)
    lo = [(x, y, AH - 1) for x, y in pts]
    hi = [(x, y, NAVE_H) for x, y in pts]
    for i in range(n - 1):
        pw.face([lo[i], lo[i + 1], hi[i + 1], hi[i]], "stone")
        a, b = pts[i], pts[i + 1]
        Mw = wf(a, b)
        Lw = math.dist(a, b)
        if Lw > 3:
            window(pw, Mw, Lw / 2, 17.4, 2.3, 20.3, fw=0.26)
        lbox(pw, Mw, 0, Lw, NAVE_H - 0.7, NAVE_H - 0.1, -0.5, 0.2, "trim", bev=0.12)
        for k in range(int(Lw / 1.3)):
            lbox(pw, Mw, 0.4 + k * 1.3, 0.85 + k * 1.3, NAVE_H - 1.25, NAVE_H - 0.7, -0.4, 0.1, "trim", bev=0.08)
    A, B = (XE - 0.2, AY, RIDGE), (xa + 0.3, AY, RIDGE)
    e = [(x + (0.5 if x > xa else 0), AY + (y - AY) * 1.13, NAVE_H - 0.4) for x, y in pts]
    pr.face([e[0], e[1], B, A], "roof", flip=True)
    for i in range(1, 5):
        pr.face([e[i], e[i + 1], B], "roof", flip=True)
    pr.face([e[5], e[6], A, B], "roof", flip=True)
    kit.cross(pr, xa + 0.3, AY, RIDGE - 0.2, 2.6, along="y")

    # 낮은 회랑 + 예배당 (실제 윤곽을 따름), 동쪽 끝은 곧은 벽 + 큰 버팀벽 넷
    low = [(27.0, YN - 1.0), (30.7, 17.7), (34.6, 15.8), (36.7, 11.0), (36.7, -13.5), (33.3, -16.2), (29.4, -19.0), (27.0, YS)]  # 시계 방향
    m = len(low)
    H = 12.5
    for i in range(m - 1):
        a, b = low[i], low[i + 1]
        pw.face([(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], H), (a[0], a[1], H)], "stone")
        Mw = wf(a, b)
        Lw = math.dist(a, b)
        lbox(pw, Mw, 0, Lw, 0, 0.9, -0.35, 0.2, "shade", bev=0.15)
        lbox(pw, Mw, 0, Lw, H - 0.55, H, -0.45, 0.2, "trim", bev=0.12)
        if i == 3:
            for uu in (4.6, 12.5, 20.3):
                window(pw, Mw, uu, 2.6, 2.6, 6.2)
            for uu, wd in ((1.8, 3.4), (8.2, 2.9), (16.3, 2.9), (22.75, 3.4)):  # 큰 버팀벽 넷
                lbox(pw, Mw, uu - wd / 2, uu + wd / 2, 0, 8.5, -2.7, 0, "stone", bev=0.2)
                lbox(pw, Mw, uu - wd / 2 - 0.12, uu + wd / 2 + 0.12, 8.3, 8.9, -2.75, 0, "trim", bev=0.16)
                lbox(pw, Mw, uu - wd / 2 + 0.4, uu + wd / 2 - 0.4, 8.9, H + 0.4, -1.5, 0.2, "stone", bev=0.16)
                q = Mw @ kit.Vector((uu, H + 0.4, -0.65))
                pinnacle(pw, q.x, q.y, q.z, 1.0, 1.0, 2.6)
        else:
            window(pw, Mw, Lw / 2, 2.6, min(2.4, Lw * 0.5), 6.0)
    for i in range(1, m - 1):
        if i in (3, 4):
            continue
        x, y = low[i]
        ang = math.atan2(y - AY, x - 24)
        dx, dy = math.cos(ang), math.sin(ang)
        Mb = wf((x - dy * 0.6, y + dx * 0.6), (x + dy * 0.6, y - dx * 0.6))
        lbox(pw, Mb, 0, 1.2, 0, 8.0, -1.3, 0.4, "stone", bev=0.16)
        lbox(pw, Mb, -0.12, 1.32, 7.8, 8.3, -1.42, 0.4, "trim", bev=0.14)
        lbox(pw, Mb, 0.1, 1.1, 8.3, H + 0.4, -0.7, 0.4, "stone", bev=0.14)
        pinnacle(pw, x + dx * 0.2, y + dy * 0.2, H + 0.4, 0.8, 0.9, 2.0)
    # 지붕: 바깥 처마에서 성가대 벽으로 올라가는 경사면
    cxr, cyr = 26.0, AY
    eo = [(x + 0.3 * (1 if x > 30 else 0), y * 1.015, H) for x, y in low]
    ei = [(cxr + (x - cxr) * 0.42, cyr + (y - cyr) * 0.42, ATOP + 0.4) for x, y in low]
    for i in range(m - 1):
        pr.face([eo[i], eo[i + 1], ei[i + 1], ei[i]], "roof", flip=True)
    pr.face(ei, "roof", flip=True)
    # 성가대 버팀 아치 넷
    for ang in (60, 20, -20, -60):
        a = math.radians(ang)
        dx, dy = math.cos(a), math.sin(a)
        bx, by = xa + NH * dx * 0.98, AY + NH * dy * 0.98
        flying(pw, wf((bx, by), (bx + dx, by + dy)), 0.6, 6.2)
        ex, ey = bx + dx * 6.6, by + dy * 6.6
        prism(pw, ex, ey, 11.5, 17.6, 0.75, "stone", 8)
        prism(pw, ex, ey, 17.6, 18.1, 0.95, "trim", 8)
        pinnacle(pw, ex, ey, 18.1, 0.9, 1.0, 2.4)


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Facade", "North", "South", "Transept", "Roofs", "Tower", "Chevet")}
    facade(parts["Facade"])
    nave(parts["North"], parts["South"], parts["Roofs"])
    transept(parts["Transept"], parts["Roofs"])
    tower(parts["Tower"])
    chevet(parts["Chevet"], parts["Roofs"])
    kit.finish(parts, ID, views={"close": ((-78, -34, 20), (-38, -3, 18), 42), "tow": ((-45, 62, 40), (-5, 10, 22), 40)})


main()
