"""
노트르담 대성당 (슬롯 id: Cathedrale_Notre_Dame_de_Paris) 을 코드로 짓기.
실행:  python tools/blender/cathedrale_notre_dame_de_paris.py [--render 폴더] [--views front,back,west] [--nobake]
결과:  assets/landmarks/Cathedrale_Notre_Dame_de_Paris.glb

배치(슬롯 좌표, kit_data.rings 와 같음): 서쪽 정면(두 탑)이 +X 를 봄. 본당 축은 y = CY 로 X 방향,
동쪽 끝 둥근 후진이 -X. 남쪽(+Y)에 성구실. 단위 m.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, arch_top, ball, box, circle, cone, extrude, lbox, pinnacle, prism, ring, strip, wf
from mathutils import Matrix, Vector

ID = "Cathedrale_Notre_Dame_de_Paris"

CY = -13.2  # 본당 축
XF = 63.8  # 서쪽 정면 벽
XT0 = 50.6  # 탑 동쪽 면
TC, THY = 13.6, 7.1  # 탑 중심(축에서), 탑 반폭(y)
TXC, THX = (XF + XT0) / 2, (XF - XT0) / 2
TX, THW = -3.4, 7.6  # 익랑(트랜셉트) 중심 x, 반폭
TEND = 25.3  # 익랑 끝 벽 (축에서)
AX = -43.5  # 후진 반원 중심
U1, U2, U3 = 7.8, 14.1, 24.1  # 높은 창 벽 / 트리뷴 벽 / 예배실 바깥벽 (축에서)
CH, TRH, NH, RIDGE = 12.0, 21.0, 33.0, 45.0
V1, V2, V3, V4, V5 = 15.2, 20.8, 33.0, 43.3, 44.7  # 정면 층: 문 위 / 왕의 회랑 위 / 장미층 위 / 큰 회랑 위 / 난간 위
TOWER_H = 66.6


def T(M, dw):
    return M @ Matrix.Translation((0, 0, dw))


def pt(M, u, v, w):
    return M @ Vector((u, v, w))


def fstrip(part, M, A, B, w0, w1, col, closed=False):
    """kit.strip 과 같지만 벽에 묻히는 뒷면(w1)은 만들지 않음 → 삼각형 절약."""
    n = len(A)
    e = kit._eps()
    w0, w1 = w0 - e, w1 + e
    segs = n if closed else n - 1
    for i in range(segs):
        j = (i + 1) % n
        poly = [A[i], A[j], B[j], B[i]]
        flip = kit._area(poly) < 0
        P0 = [M @ Vector((u, v, w0)) for u, v in poly]
        P1 = [M @ Vector((u, v, w1)) for u, v in poly]
        part.face(reversed(P0), col, flip)
        part.face([P0[0], P0[1], P1[1], P1[0]], col, flip)
        part.face([P0[2], P0[3], P1[3], P1[2]], col, flip)
        if not closed and i == segs - 1:
            part.face([P0[1], P0[2], P1[2], P1[1]], col, flip)
        if not closed and i == 0:
            part.face([P0[3], P0[0], P1[0], P1[3]], col, flip)


def fring(part, M, uc, vc, r0, r1, w0, w1, col, n=12):
    fstrip(part, M, circle(uc, vc, r0, n), circle(uc, vc, r1, n), w0, w1, col, closed=True)


def win(p, M, uc, v0, W, hs, n=5, fw=0.3, tr=True, sill=True, glass="glass"):
    """가벼운 첨두창."""
    a = arch(W, v0, hs, W, n, uc)
    extrude(p, M, a, -0.03, 0.25, glass)
    fstrip(p, M, a, arch(W + 2 * fw, v0, hs, W + fw, n, uc), -0.3, 0.15, "trim")
    if sill:
        lbox(p, M, uc - W / 2 - fw - 0.15, uc + W / 2 + fw + 0.15, v0 - 0.4, v0, -0.5, 0.15, "trim", bev=0.1)
    if tr:
        top = arch_top(W, hs)
        r = W * 0.2
        vc = hs + (top - hs) * 0.4
        lbox(p, M, uc - 0.1, uc + 0.1, v0, vc - r, -0.16, 0.1, "trim")
        fring(p, M, uc, vc, r * 0.55, r, -0.16, 0.1, "trim", 8)


def rose(p, M, uc, vc, r, nsp=12, col="trim", acc="gold"):
    """장미창: 유리 원판 + 테 + 살 + 바깥 작은 고리 줄."""
    extrude(p, M, circle(uc, vc, r, 24), -0.03, 0.2, "glass")
    fring(p, M, uc, vc, r, r + 0.7, -0.6, 0.2, "trim", 24)
    fring(p, M, uc, vc, r + 0.7, r + 0.95, -0.4, 0.2, "stone", 24)
    fring(p, M, uc, vc, r - 0.3, r, -0.36, 0.1, acc, 24)
    fring(p, M, uc, vc, r * 0.1, r * 0.22, -0.4, 0.1, acc, 10)
    fring(p, M, uc, vc, r * 0.5, r * 0.56, -0.3, 0.1, col, 24)
    for i in range(nsp):
        a = 2 * math.pi * i / nsp
        c, s = math.cos(a), math.sin(a)
        t = 0.09
        r0, r1 = r * 0.22, r - 0.25
        extrude(p, M, [(uc + c * r0 - s * t, vc + s * r0 + c * t), (uc + c * r0 + s * t, vc + s * r0 - c * t), (uc + c * r1 + s * t, vc + s * r1 - c * t), (uc + c * r1 - s * t, vc + s * r1 + c * t)], -0.32, 0.1, col)
        b = a + math.pi / nsp
        fring(p, M, uc + r * 0.77 * math.cos(b), vc + r * 0.77 * math.sin(b), r * 0.085, r * 0.15, -0.3, 0.1, acc, 8)


def fig(p, P, h, col="trim", n=6):
    """조각상을 암시하는 둥근 몸 + 머리."""
    x, y, z = P
    prism(p, x, y, z, z + h * 0.76, h * 0.17, col, n, r1=h * 0.11)
    ball(p, x, y, z + h * 0.87, h * 0.13, col, 6, 3)


def balustrade(p, M, u0, u1, v, w=-0.25, h=1.3, step=1.15, back=False):
    lbox(p, M, u0, u1, v + h - 0.26, v + h, w - 0.14, w + 0.2, "trim", bev=0.07)
    n = max(1, int((u1 - u0) / step))
    for i in range(n):
        (ring if back else fring)(p, M, u0 + (i + 0.5) * (u1 - u0) / n, v + (h - 0.26) / 2, 0.26, 0.48, w - 0.05, w + 0.15, "trim", 6)


def corbels(p, M, u0, u1, v, step=1.3, w=-0.35):
    n = int((u1 - u0) / step)
    for i in range(n):
        u = u0 + (i + 0.5) * (u1 - u0) / n
        lbox(p, M, u - 0.22, u + 0.22, v - 0.55, v, w, 0.1, "trim")


def rect_faces(x0, x1, y0, y1):
    """네모 몸통의 네 벽 틀 (시계 방향): [(M, 길이, 이름)]"""
    return [
        (wf((x1, y1), (x1, y0)), y1 - y0, "px"),
        (wf((x1, y0), (x0, y0)), x1 - x0, "ny"),
        (wf((x0, y0), (x0, y1)), y1 - y0, "nx"),
        (wf((x0, y1), (x1, y1)), x1 - x0, "py"),
    ]


# ---------------------------------------------------------------- 서쪽 정면
def portal(p, M, uc, W, hs, nl, st, ua, ub):
    """깊게 들어간 문: 겹겹의 아치 + 팀파눔 + 분홍 문 두 짝 + 가운데 기둥 조각 + 문설주 조각 줄."""
    D = 1.8
    a = arch(W, 0, hs, uc=uc, jamb=False, n=8)
    fstrip(p, M, a, [(x, V1) for x, _ in a], 0, D, "stone")
    lbox(p, M, ua, uc - W / 2, 0, V1, 0, D, "stone")
    lbox(p, M, uc + W / 2, ub, 0, V1, 0, D, "stone")
    for k in range(nl):
        Wk, Rk = W - k * st, W - k * st / 2
        fstrip(p, M, arch(Wk - st, 0, hs, Rk - st / 2, 8, uc), arch(Wk, 0, hs, Rk, 8, uc), k * 0.4 - (0.25 if k == 0 else 0), D, "trim" if k % 2 == 0 else "stone")
        for s in (-1, 1):  # 문설주 조각상
            u = uc + s * (Wk / 2 - st / 2)
            lbox(p, M, u - 0.33, u + 0.33, 0, 2.3, k * 0.4 + 0.02, k * 0.4 + 0.6, "shade", bev=0.08)
            fig(p, pt(M, u, 2.3, k * 0.4 + 0.33), 2.9)
    Wi, Ri = W - nl * st, W - nl * st / 2
    wb = nl * 0.4
    hd = hs - 0.6
    extrude(p, M, arch(Wi, hd, hs, Ri, 8, uc), wb + 0.25, D + 0.1, "trim")  # 팀파눔
    lbox(p, M, uc - Wi / 2, uc + Wi / 2, hd - 0.7, hd, wb + 0.05, D, "trim", bev=0.12)
    top = arch_top(Wi, hs, Ri)
    # 팀파눔 조각: 가운데 큰 상 + 금빛 후광 + 양옆 작은 상, 상인방 위 작은 상 줄
    fig(p, pt(M, uc, hd + 0.9 + (top - hd) * 0.12, wb + 0.2), (top - hd) * 0.5, "trim")
    fring(p, M, uc, hd + 0.9 + (top - hd) * 0.55, 0.38, 0.6, wb + 0.1, wb + 0.28, "gold", 8)
    nf = int(Wi / 0.75)
    for i in range(nf):
        u = uc - Wi / 2 + (i + 0.5) * Wi / nf
        if abs(u - uc) > 0.6:
            fig(p, pt(M, u, hd, wb + 0.12), min(1.5, 0.9 + 0.35 * (Wi / 2 - abs(u - uc))), "trim", 5)
    lbox(p, M, uc - Wi / 2, uc + Wi / 2, 0, hd - 0.7, wb + 0.75, D, "dark")
    dw = (Wi - 0.9) / 2
    for s in (-1, 1):  # 문짝
        c = uc + s * (0.45 + dw / 2)
        lbox(p, M, c - dw / 2 + 0.08, c + dw / 2 - 0.08, 0.25, hd - 0.75, wb + 0.5, wb + 0.8, "pink", bev=0.06)
        for vv0, vv1 in ((0.7, (hd - 0.75) * 0.5 - 0.1), ((hd - 0.75) * 0.5 + 0.2, hd - 1.2)):
            lbox(p, M, c - dw / 2 + 0.4, c + dw / 2 - 0.4, vv0, vv1, wb + 0.42, wb + 0.55, "pink", bev=0.05)
        ball(p, *pt(M, c - s * (dw / 2 - 0.28), (hd - 0.75) * 0.5 + 0.05, wb + 0.42), 0.14, "gold", 6, 3)
    lbox(p, M, uc - 0.4, uc + 0.4, 0, hd - 0.7, wb + 0.2, wb + 0.9, "trim", bev=0.1)  # 가운데 기둥
    fig(p, pt(M, uc, 2.0, wb + 0.08), 2.8)
    lbox(p, M, ua, ub, 0, 0.9, -0.15, 0.3, "shade", bev=0.1)


def west_low(p):
    """문 셋 + 버팀벽 넷 + 왕의 회랑."""
    M = wf((XF, CY), (XF, CY - 1))  # u: 북쪽이 +, 가운데 0
    box(p, XT0, XF - 1.7, CY - TC - THY, CY + TC + THY, 0, V1, "stone")
    BU = [-(TC + 6.0), -(TC - 6.0), TC - 6.0, TC + 6.0]
    portal(p, M, 0.0, 9.2, 6.6, 4, 0.9, BU[1] + 1.1, BU[2] - 1.1)
    for s in (-1, 1):
        portal(p, M, s * TC, 7.2, 6.0, 3, 0.85, s * TC - 4.9, s * TC + 4.9)
    for ub in BU:
        lbox(p, M, ub - 1.1, ub + 1.1, 0, V1, -3.4, 1.8, "stone", bev=0.25)
        lbox(p, M, ub - 1.25, ub + 1.25, 0, 1.0, -3.55, 0.3, "shade", bev=0.15)
        # 벽감 + 조각상 + 작은 지붕
        extrude(p, M, arch(1.3, 7.6, 10.6, 1.3, 5, ub), -3.45, -3.2, "dark")
        strip(p, M, arch(1.3, 7.6, 10.6, 1.3, 5, ub), arch(1.75, 7.6, 10.6, 1.52, 5, ub), -3.62, -3.2, "trim")
        lbox(p, M, ub - 1.0, ub + 1.0, 7.0, 7.6, -3.85, -3.2, "trim", bev=0.12)
        fig(p, pt(M, ub, 7.6, -3.62), 2.7)
        # 왕의 회랑 높이의 버팀벽
        lbox(p, M, ub - 1.05, ub + 1.05, V1, V2, -2.7, 0.2, "stone", bev=0.2)
        lbox(p, M, ub - 1.3, ub + 1.3, V1 - 0.1, V1 + 0.6, -3.65, 0.2, "trim", bev=0.15)
        lbox(p, M, ub - 1.3, ub + 1.3, V2 - 0.6, V2, -3.2, 0.2, "trim", bev=0.15)
        fig(p, pt(M, ub, V1 + 0.6, -3.05), 3.6)
    # 왕의 회랑: 띠 둘 사이에 둥근 기둥과 왕 조각상 줄
    HW = TC + THY
    lbox(p, M, -HW, HW, V1 - 0.05, V1 + 0.6, -1.25, 0.2, "trim", bev=0.15)
    lbox(p, M, -HW, HW, V2 - 0.6, V2, -1.25, 0.2, "trim", bev=0.15)
    lbox(p, M, -HW, HW, V1 + 0.6, V2 - 0.6, -0.05, 0.2, "shade")
    spans = [(BU[0] - 1.1, -HW, 0)] + [(BU[i] + 1.05, BU[i + 1] - 1.05, 0) for i in range(3)]
    for ua, ub, _ in spans[1:]:
        n = int(round((ub - ua) / 1.42))
        d = (ub - ua) / n
        for i in range(n + 1):
            x, y, z = pt(M, ua + i * d, V1 + 0.6, -0.85)
            prism(p, x, y, z, V2 - 0.6, 0.15, "trim", 6)
        for i in range(n):
            uc = ua + (i + 0.5) * d
            fig(p, pt(M, uc, V1 + 0.6, -0.5), 3.5)
            strip(p, M, arch(d - 0.3, 0, V2 - 1.7, d * 0.5, 3, uc, jamb=False), arch(d, 0, V2 - 1.7, d * 0.62, 3, uc, jamb=False), -1.0, -0.7, "trim")
    # 회랑 위 난간
    for i in range(3):
        balustrade(p, M, BU[i] + 1.05, BU[i + 1] - 1.05, V2, w=-0.95)


def west_mid(p, pc):
    """장미층 + 큰 회랑(뚫린 아케이드)."""
    M = wf((XF, CY), (XF, CY - 1))
    HW = TC + THY
    box(pc, XT0 + 3.5, XF, CY - (TC - THY) - 0.1, CY + (TC - THY) + 0.1, V1, V3, "stone")  # 두 탑 사이 몸통
    BU = [-(TC + 6.0), -(TC - 6.0), TC - 6.0, TC + 6.0]
    for ub in BU:
        lbox(p, M, ub - 1.0, ub + 1.0, V2, V3, -2.3, 0.2, "stone", bev=0.22)
        lbox(p, M, ub - 1.2, ub + 1.2, V3 - 0.1, V3 + 0.8, -2.6, 0.2, "trim", bev=0.15)
        lbox(p, M, ub - 0.9, ub + 0.9, V3 + 0.8, V4, -1.7, 0.2, "stone", bev=0.2)
        lbox(p, M, ub - 1.1, ub + 1.1, V4 - 0.9, V4, -2.0, 0.2, "trim", bev=0.15)
        lbox(p, M, ub - 0.85, ub + 0.85, V4, V5 + 0.3, -1.5, 0.2, "stone", bev=0.15)
    # 가운데 큰 장미창 + 성모와 두 천사
    rose(pc, M, 0, 27.4, 4.8)
    fig(pc, pt(M, 0, V2 + 1.3, -0.9), 3.0, "white")
    ring(pc, M, 0, V2 + 4.1, 0.3, 0.5, -1.0, -0.85, "gold", 8)
    for s in (-1, 1):
        fig(pc, pt(M, s * 2.2, V2 + 1.3, -0.9), 2.3, "white")
        # 양옆 칸: 큰 아치 아래 쌍둥이 창 + 동그란 창
        uc = s * TC
        big = arch(8.2, V2 + 1.2, 26.0, 8.2, 8, uc)
        extrude(p, M, big, -0.02, 0.2, "shade")
        fstrip(p, M, big, arch(9.0, V2 + 1.2, 26.0, 8.6, 8, uc), -0.5, 0.2, "trim")
        Mi = T(M, -0.1)
        for t in (-1, 1):
            win(p, Mi, uc + t * 2.0, V2 + 1.6, 3.0, 25.6, tr=False, sill=False, fw=0.25)
        ring(p, Mi, uc, 30.3, 0.9, 1.45, -0.3, 0.1, "trim", 12)
        extrude(p, Mi, circle(uc, 30.3, 0.95, 12), -0.05, 0.1, "glass")
    lbox(p, M, -HW, HW, V3 - 0.1, V3 + 0.8, -1.2, 0.3, "trim", bev=0.15)
    # 큰 회랑: 가느다란 기둥과 뾰족 아치 줄. 두 탑 사이는 뒤가 뚫려 있음
    zc, za = V3 + 0.8, 39.6
    for i in range(3):
        ua, ub = BU[i] + 0.9, BU[i + 1] - 0.9
        part = pc if i == 1 else p
        if i != 1:
            lbox(part, M, ua, ub, zc, V4 - 0.9, -0.05, 0.2, "shade")
        else:
            lbox(part, M, ua, ub, V3, zc, -0.9, 3.0, "stone")  # 테라스 바닥
            lbox(part, M, ua, ub, V4 - 1.9, V5 + 0.3, -0.75, 0.2, "stone")  # 아치 위 들보(뒤쪽에서도 보임)
        n = int(round((ub - ua) / 1.45))
        d = (ub - ua) / n
        for k in range(n + 1):
            x, y, z = pt(M, ua + k * d, zc, -0.5)
            prism(part, x, y, z, z + 0.35, 0.3, "trim", 6, r1=0.2)
            prism(part, x, y, z + 0.35, za - 0.3, 0.17, "trim", 6)
            prism(part, x, y, za - 0.3, za, 0.18, "trim", 6, r1=0.32)
        for k in range(n):
            uc = ua + (k + 0.5) * d
            a = arch(d - 0.3, 0, za, d - 0.3, 4, uc, jamb=False)
            strip(part, M, a, [(x, V4 - 1.5) for x, _ in a], -0.72, -0.3, "trim")
    lbox(p, M, -HW, HW, V4 - 1.6, V4 - 0.9, -0.85, 0.2, "trim", bev=0.1)
    corbels(p, M, -HW, HW, V4 - 0.35, 1.25, -1.1)
    lbox(p, M, -HW, HW, V4 - 0.4, V4, -1.3, 0.2, "trim", bev=0.12)
    for i in range(3):
        balustrade(pc if i == 1 else p, M, BU[i] + 0.85, BU[i + 1] - 0.85, V4, w=-1.0, h=V5 - V4, back=i == 1)
    # 난간 모서리의 작은 괴물상(키메라)
    for ub in BU:
        for t in (-1, 1):
            ball(p, *pt(M, ub + t * 0.6, V5 + 0.6, -1.25), 0.38, "shade", 6, 3)


def tower(p, s):
    """종탑 하나 (s = -1 남쪽 탑(+Y), +1 북쪽 탑(-Y)). 아래 몸통 + 긴 종루 창 + 난간."""
    ty = CY - s * TC
    x0, x1, y0, y1 = XT0, XF, ty - THY, ty + THY
    box(p, x0, x1, y0, y1, V1, TOWER_H, "stone")
    # 아래쪽 바깥 옆면 (북탑은 -Y 면, 남탑은 +Y 면)
    Ms = wf((XF, y0), (XT0, y0)) if s > 0 else wf((XT0, y1), (XF, y1))
    L = XF - XT0
    lbox(p, Ms, 0, L, 0, 1.0, -0.15, 0.2, "shade", bev=0.1)
    for v, pr in ((V1, 0.5), (V2, 0.5), (V3, 0.7), (V4 - 0.4, 0.8)):
        lbox(p, Ms, 0, L, v - 0.6, v, -pr, 0.2, "trim", bev=0.12)
    for ub in (1.1, L - 1.1):
        lbox(p, Ms, ub - 1.05, ub + 1.05, 0, V1, -3.3, 0.2, "stone", bev=0.25)
        lbox(p, Ms, ub - 1.2, ub + 1.2, V1 - 0.6, V1, -3.45, 0.2, "trim", bev=0.15)
        lbox(p, Ms, ub - 1.0, ub + 1.0, V1, V3, -2.3, 0.2, "stone", bev=0.22)
        lbox(p, Ms, ub - 1.15, ub + 1.15, V3 - 0.6, V3 + 0.2, -2.5, 0.2, "trim", bev=0.15)
        lbox(p, Ms, ub - 0.9, ub + 0.9, V3 + 0.2, V5 + 0.3, -1.6, 0.2, "stone", bev=0.2)
    win(p, Ms, L / 2, 3.5, 2.6, 9.5)
    win(p, Ms, L / 2, V2 + 2.0, 3.2, 27.0)
    for u in (L / 2 - 2.2, L / 2 + 2.2):
        win(p, Ms, u, V3 + 2.0, 1.8, 39.0, tr=False, glass="dark")
    balustrade(p, Ms, 2.0, L - 2.0, V4, w=-0.6, h=V5 - V4)
    # 종루: 네 면에 긴 창 둘씩
    cx = (x0 + x1) / 2
    z0, zs = V5 + 2.6, 58.5
    for M, Lf, nm in rect_faces(x0, x1, y0, y1):
        h = Lf / 2
        Mc = T(M @ Matrix.Translation((h, 0, 0)), 0)
        for t in (-1, 1):  # 모서리 버팀 기둥 (위로 갈수록 가늘게)
            lbox(p, Mc, t * (h - 1.0) - 1.05, t * (h - 1.0) + 1.05, V5, 60.5, -0.75, 0.3, "stone", bev=0.22)
            lbox(p, Mc, t * (h - 1.0) - 1.15, t * (h - 1.0) + 1.15, 60.3, 60.9, -0.9, 0.3, "trim", bev=0.14)
            lbox(p, Mc, t * (h - 0.9) - 0.85, t * (h - 0.9) + 0.85, 60.9, TOWER_H - 1.2, -0.45, 0.3, "stone", bev=0.2)
            uo = t * 2.15
            a = arch(2.7, z0, zs, 2.7, 6, uo)
            extrude(p, Mc, a, -0.03, 0.3, "dark")
            fstrip(p, Mc, a, arch(3.3, z0, zs, 3.0, 6, uo), -0.4, 0.2, "trim")
            fstrip(p, Mc, arch(3.3, z0, zs, 3.0, 6, uo), arch(3.75, z0, zs, 3.22, 6, uo), -0.2, 0.2, "stone")
            for k in range(8):  # 종루 덧창살
                v = z0 + 0.7 + k * 1.55
                lbox(p, Mc, uo - 1.3, uo + 1.3, v, v + 0.4, -0.2, 0.2, "shade")
            for uu in (uo - 1.62, uo + 1.62):  # 창 옆 가는 기둥
                x, y, z = pt(Mc, uu, z0, -0.42)
                prism(p, x, y, z, zs, 0.14, "trim", 6)
        lbox(p, Mc, -h + 1.8, h - 1.8, V5 + 1.9, z0, -0.5, 0.2, "trim", bev=0.12)
        lbox(p, Mc, -h, h, V5 - 0.2, V5 + 0.5, -0.35, 0.2, "trim", bev=0.1)
        # 처마: 받침돌 줄 + 띠 + 난간
        corbels(p, Mc, -h + 0.3, h - 0.3, TOWER_H - 0.7, 1.2, -0.6)
        lbox(p, Mc, -h - 0.5, h + 0.5, TOWER_H - 0.75, TOWER_H, -0.9, 0.3, "trim", bev=0.14)
        balustrade(p, Mc, -h + 0.5, h - 0.5, TOWER_H, w=-0.55, h=1.7, step=1.25, back=True)
        for k in range(4):  # 처마 밑 잎 장식 구슬
            ball(p, *pt(Mc, -h + (k + 0.5) * h / 2, 63.0, -0.25), 0.3, "trim", 6, 3)
    for sx in (-1, 1):  # 꼭대기 모서리 기둥과 작은 뿔
        for sy in (-1, 1):
            px_, py = cx + sx * (THX + 0.15), ty + sy * (THY + 0.15)
            box(p, px_ - 0.6, px_ + 0.6, py - 0.6, py + 0.6, TOWER_H, TOWER_H + 1.9, "trim", bev=0.12)
            cone(p, px_, py, TOWER_H + 1.9, 0.55, 0.5, "trim")
    # 납 지붕 (낮은 팔각 뿔)
    prism(p, cx, ty, TOWER_H, TOWER_H + 0.5, 5.6, "lead", 8)
    prism(p, cx, ty, TOWER_H + 0.5, TOWER_H + 2.3, 5.4, "lead", 8, r1=0.5)


# ---------------------------------------------------------------- 옆면 (본당·성가대)
def flyer(p, Mr, u0=U1 + 0.15, u1=U3 - 3.2, t=0.6):
    """한 번에 길게 건너뛰는 버팀 아치 (노트르담의 특징)."""
    n = 7
    A, B = [], []
    for i in range(n + 1):
        k = i / n
        u = u0 + k * (u1 - u0)
        A.append((u, 30.6 - k * 6.4))
        B.append((u, 28.6 - k * 9.6 + 3.6 * math.sin(math.pi * k) ** 0.9 * (1 - 0.35 * k)))
    strip(p, Mr, A, B, -t / 2, t / 2, "stone")
    strip(p, Mr, A, [(u, v + 0.35) for u, v in A], -t / 2 - 0.14, t / 2 + 0.14, "trim")


def pier(p, Mr, flying=True):
    """바깥 버팀벽 기둥 + 꼭대기 첨탑 + 버팀 아치. Mr: u = 축에서 바깥으로, w = 두께 방향."""
    lbox(p, Mr, U3 - 3.3, U3 + 0.05, 0, 14.6, -0.95, 0.95, "stone", bev=0.2)
    lbox(p, Mr, U3 - 3.4, U3 + 0.19, 0, 1.0, -1.05, 1.05, "shade")
    lbox(p, Mr, U3 - 3.4, U3 + 0.17, 14.4, 15.0, -1.08, 1.08, "trim")
    lbox(p, Mr, U3 - 3.3, U3 - 0.5, 15.0, 24.6, -0.85, 0.85, "stone", bev=0.2)
    lbox(p, Mr, U3 - 3.45, U3 - 0.35, 24.4, 25.0, -1.0, 1.0, "trim", bev=0.14)
    x, y, _ = pt(Mr, U3 - 1.5, 0, 0)
    pinnacle(p, x, y, 25.0, 1.35, 2.0, 4.2)
    x, y, _ = pt(Mr, U3 - 0.02, 0, 0)  # 물받이 괴물(가고일) 암시
    ball(p, x, y, 13.6, 0.33, "shade", 6, 3)
    if flying:
        flyer(p, Mr)
        lbox(p, Mr, U2 - 0.1, U2 + 0.55, CH + 1.0, TRH, -0.5, 0.5, "stone")
        lbox(p, Mr, U1 - 0.1, U1 + 0.5, TRH + 1.5, NH - 0.8, -0.5, 0.5, "stone")


def wall_bay(p, levels, bay_gable=True):
    """벽 한 칸의 세 층 창. levels = [(M, uc, 칸 폭)] 순서: 예배실, 트리뷴, 높은 창."""
    (M3, u3, L3), (M2, u2, L2), (M1, u1, L1) = levels
    if L3 > 9:  # 후진의 넓은 예배실 칸: 창 둘 + 사이 작은 버팀벽
        for t in (-1, 1):
            win(p, M3, u3 + t * L3 * 0.24, 3.2, 3.0, 6.6)
            extrude(p, M3, [(u3 + t * L3 * 0.24 - 2.3, CH), (u3 + t * L3 * 0.24 + 2.3, CH), (u3 + t * L3 * 0.24, CH + 2.5)], -0.3, 0.3, "stone", cap_col="trim")
        lbox(p, M3, u3 - 0.7, u3 + 0.7, 0, CH + 0.6, -1.3, 0.2, "stone", bev=0.18)
        lbox(p, M3, u3 - 0.8, u3 + 0.8, CH + 0.5, CH + 1.0, -1.42, 0.2, "trim", bev=0.12)
        x, y, _ = pt(M3, u3, 0, -0.5)
        pinnacle(p, x, y, CH + 1.0, 0.9, 0.8, 2.2)
    else:
        W = min(3.2, L3 - 2.8)
        win(p, M3, u3, 3.2, W, 6.8)
        if bay_gable:  # 창 위 작은 박공 + 구슬
            extrude(p, M3, [(u3 - 2.35, CH), (u3 + 2.35, CH), (u3, CH + 2.7)], -0.3, 0.3, "stone", cap_col="trim")
            ring(p, M3, u3, CH + 0.75, 0.3, 0.55, -0.42, -0.2, "trim", 8)
            ball(p, *pt(M3, u3, CH + 2.75, 0), 0.3, "trim", 6, 3)
    W2 = min(3.0, L2 - 2.2)
    win(p, M2, u2, CH + 3.0, W2, 16.4, tr=W2 > 2.4)
    W1 = min(3.6, L1 - 1.6)
    win(p, M1, u1, TRH + 2.3, W1, 27.6 if W1 > 3 else 28.4)


def side_bays(p, pr, xa, xb, nb, s):
    """본당 옆면 한 쪽(s = +1 남쪽 +Y, -1 북쪽 -Y), xa < xb."""
    L = xb - xa
    bw = L / nb

    def wall(d):
        y = CY + s * d
        return wf((xa, y), (xb, y)) if s > 0 else wf((xb, y), (xa, y))

    M3, M2, M1 = wall(U3 - 0.3), wall(U2), wall(U1)
    y3, y2, y1 = CY + s * (U3 - 0.3), CY + s * U2, CY + s * U1
    box(p, xa, xb, min(y1, y3), max(y1, y3), 0, CH, "stone")
    box(p, xa, xb, min(y1, y2), max(y1, y2), CH - 0.5, TRH, "stone")
    lbox(p, M3, 0, L, 0, 0.9, -0.15, 0.2, "shade")
    lbox(p, M3, 0, L, CH - 0.6, CH, -0.35, 0.2, "trim", bev=0.12)
    lbox(p, M2, 0, L, TRH - 0.6, TRH, -0.35, 0.2, "trim", bev=0.12)
    lbox(p, M1, 0, L, NH - 0.75, NH, -0.5, 0.2, "trim", bev=0.14)
    corbels(p, M1, 0.2, L - 0.2, NH - 0.75, 1.45)
    balustrade(p, M1, 0, L, NH, w=-0.3, h=1.2, step=1.45)
    for i in range(nb):
        uc = (i + 0.5) * bw
        wall_bay(p, [(M3, uc, bw), (M2, uc, bw), (M1, uc, bw)])
    for i in range(1, nb):
        x = xa + i * bw
        pier(p, wf((x, CY), (x, CY + s)))
    # 지붕: 예배실 위와 트리뷴 위 (한쪽 경사, 납판)
    Mx = wf((xa, 0), (xa, 1))
    extrude(pr, Mx, [(CY + s * (U3 - 0.1), CH), (y2, CH), (y2, CH + 1.7)], 0, L, "lead")
    extrude(pr, Mx, [(CY + s * (U2 + 0.2), TRH), (y1, TRH), (y1, TRH + 1.6)], 0, L, "lead")


# ---------------------------------------------------------------- 후진 (둥근 동쪽 끝)
def apse(p_lo, p_hi, pr):
    N = 5
    ang = [math.radians(90 + 180 * k / N) for k in range(N + 1)]

    def P(r, k):
        return (AX + r * math.cos(ang[k]), CY + r * math.sin(ang[k]))

    for k in range(N):
        lv = []
        for r, z0, z1, part in ((U3 - 0.3, 0, CH, p_lo), (U2, CH - 0.5, TRH, p_hi), (U1, TRH - 0.5, NH, p_hi)):
            A, B = P(r, k + 1), P(r, k)
            part.face([(*A, z0), (*B, z0), (*B, z1), (*A, z1)], "stone")
            M = wf(A, B)
            L = math.dist(A, B)
            lv.append((M, L / 2, L))
            if r > U2:
                lbox(part, M, 0, L, 0, 0.9, -0.15, 0.2, "shade")
                lbox(part, M, -0.1, L + 0.1, CH - 0.6, CH, -0.35, 0.2, "trim", bev=0.12)
            elif r > U1:
                lbox(part, M, -0.1, L + 0.1, TRH - 0.6, TRH, -0.35, 0.2, "trim", bev=0.12)
            else:
                lbox(part, M, -0.15, L + 0.15, NH - 0.75, NH, -0.5, 0.2, "trim", bev=0.14)
                corbels(part, M, 0.2, L - 0.2, NH - 0.75, 1.2)
                balustrade(part, M, 0.1, L - 0.1, NH, w=-0.3, h=1.2, step=1.2)
        # 층마다 다른 메시에 담기 위해 따로 호출
        _apse_bay(p_lo, p_hi, lv)
        # 지붕 띠
        for ro, zo, ri, zi in ((U3 - 0.1, CH, U2, CH + 1.7), (U2 + 0.2, TRH, U1, TRH + 1.6)):
            Ao, Bo, Ai, Bi = P(ro, k + 1), P(ro, k), P(ri, k + 1), P(ri, k)
            pr.face([(*Ao, zo), (*Bo, zo), (*Bi, zi), (*Ai, zi)], "lead")
        A, B = P(U1 + 0.45, k + 1), P(U1 + 0.45, k)
        pr.face([(*A, NH), (*B, NH), (AX, CY, RIDGE)], "lead")
    for k in range(N + 1):
        c, s = math.cos(ang[k]), math.sin(ang[k])
        pier(p_lo if k % 2 == 0 else p_hi, wf((AX, CY), (AX + c, CY + s)))


def _apse_bay(p_lo, p_hi, lv):
    (M3, u3, L3), (M2, u2, L2), (M1, u1, L1) = lv
    for t in (-1, 1):
        uu = u3 + t * L3 * 0.25
        win(p_lo, M3, uu, 3.2, 3.0, 6.6)
        extrude(p_lo, M3, [(uu - 2.3, CH), (uu + 2.3, CH), (uu, CH + 2.5)], -0.3, 0.3, "stone", cap_col="trim")
        ball(p_lo, *pt(M3, uu, CH + 2.55, 0), 0.3, "trim", 6, 3)
    lbox(p_lo, M3, u3 - 0.7, u3 + 0.7, 0, CH + 0.6, -1.25, 0.2, "stone", bev=0.18)
    lbox(p_lo, M3, u3 - 0.8, u3 + 0.8, CH + 0.5, CH + 1.0, -1.35, 0.2, "trim", bev=0.12)
    x, y, _ = pt(M3, u3, 0, -0.5)
    pinnacle(p_lo, x, y, CH + 1.0, 0.9, 0.8, 2.2)
    for t in (-1, 1):
        win(p_hi, M2, u2 + t * L2 * 0.23, CH + 3.0, 2.2, 16.6, tr=False)
    win(p_hi, M1, u1, TRH + 2.3, min(3.0, L1 - 1.7), 28.0)


# ---------------------------------------------------------------- 익랑 (트랜셉트)
def transept(p, pr, s):
    """익랑 한 팔과 그 끝 정면 (s = +1 남쪽 +Y, -1 북쪽 -Y): 문, 창 줄, 큰 장미창, 박공."""
    ye = CY + s * TEND
    y_in = CY + s * U1
    box(p, TX - THW, TX + THW, min(ye, y_in), max(ye, y_in), 0, NH, "stone")
    M = wf((TX, ye), (TX + s, ye))  # u = 가운데 0
    lbox(p, M, -THW, THW, 0, 1.0, -0.15, 0.2, "shade", bev=0.1)
    for t in (-1, 1):  # 모서리 버팀벽 + 팔각 작은 탑
        lbox(p, M, t * 7.9 - 1.25, t * 7.9 + 1.25, 0, NH - 3, -0.65, 2.2, "stone", bev=0.25)
        lbox(p, M, t * 7.9 - 1.3, t * 7.9 + 1.3, 0, 1.0, -0.7, 2.3, "shade", bev=0.12)
        for v in (12.4, 20.4, NH - 3.4):
            lbox(p, M, t * 7.9 - 1.3, t * 7.9 + 1.3, v, v + 0.6, -0.7, 2.3, "trim", bev=0.12)
        x, y, _ = pt(M, t * 7.6, 0, 0.6)
        prism(p, x, y, NH - 3, 38.5, 1.25, "stone", 8)
        prism(p, x, y, 38.5, 39.1, 1.5, "trim", 8)
        for k in range(8):
            a = k * math.pi / 4
            lbox(p, wf((x + 1.16 * math.cos(a) + 0.3 * math.sin(a), y + 1.16 * math.sin(a) - 0.3 * math.cos(a)), (x + 1.16 * math.cos(a) - 0.3 * math.sin(a), y + 1.16 * math.sin(a) + 0.3 * math.cos(a))), 0.1, 0.5, 34.5, 37.6, -0.05, 0.2, "dark")
        cone(p, x, y, 39.1, 1.4, 5.6, "trim")
        ball(p, x, y, 44.6, 0.36, "trim", 6, 3)
    # 문 (박공 달린)
    W, hs = 4.6, 4.6
    top = arch_top(W, hs)
    extrude(p, M, arch(W, 0, hs, W, 6, 0), -0.05, 0.2, "dark")
    fstrip(p, M, arch(W, 0, hs, W, 6, 0), arch(W + 1.2, 0, hs, W + 0.6, 6, 0), -0.62, 0.2, "trim")
    fstrip(p, M, arch(W + 1.2, 0, hs, W + 0.6, 6, 0), arch(W + 2.2, 0, hs, W + 1.1, 6, 0), -0.4, 0.2, "stone")
    extrude(p, M, arch(W - 0.1, hs - 0.4, hs, W - 0.05, 6, 0), -0.2, 0.1, "trim")
    ring(p, M, 0, hs + 1.3, 0.4, 0.75, -0.35, -0.15, "gold", 8)
    lbox(p, M, -W / 2, W / 2, hs - 1.0, hs - 0.4, -0.3, 0.1, "trim", bev=0.1)
    for t in (-1, 1):
        lbox(p, M, t * 1.05 - 0.9, t * 1.05 + 0.9, 0.2, hs - 1.0, -0.22, 0.1, "pink", bev=0.06)
        lbox(p, M, t * 1.05 - 0.55, t * 1.05 + 0.55, 0.7, hs - 1.5, -0.3, -0.15, "pink", bev=0.05)
        ball(p, *pt(M, t * 0.35, 2.0, -0.3), 0.13, "gold", 6, 3)
        fig(p, pt(M, t * 3.3, 1.6, -0.55), 2.6)
        extrude(p, M, [(t * 3.6, hs + 2.6), (t * 3.0, hs + 2.6), (0, 12.2), (0, 13.1)], -0.6, 0.0, "trim")
        pinnacle(p, *pt(M, t * 4.9, 0, 0.0)[:2], 1.0, 0.9, 8.0, 2.4)
    fig(p, pt(M, 0, 0.2, -0.35), 2.9)
    ball(p, *pt(M, 0, 13.3, -0.3), 0.35, "trim", 6, 3)
    # 창 줄(클레르부아) + 띠
    lbox(p, M, -6.65, 6.65, 13.2, 13.8, -0.45, 0.2, "trim", bev=0.12)
    for i in range(7):
        win(p, M, -5.4 + i * 1.8, 14.2, 1.15, 16.6, n=3, fw=0.18, tr=False, sill=False)
    lbox(p, M, -6.65, 6.65, 18.0, 18.6, -0.45, 0.2, "trim", bev=0.12)
    rose(p, M, 0, 25.3, 5.5, nsp=12)
    for t in (-1, 1):  # 장미창 아래 모서리 작은 창
        ring(p, M, t * 5.4, 19.8, 0.45, 0.8, -0.3, 0.1, "trim", 8)
        extrude(p, M, circle(t * 5.4, 19.8, 0.5, 8), -0.05, 0.1, "glass")
    lbox(p, M, -THW, THW, NH - 0.75, NH, -0.5, 0.2, "trim", bev=0.14)
    balustrade(p, M, -6.3, 6.3, NH, w=-0.3, h=1.2)
    # 박공: 작은 장미창 + 테두리 + 꼭대기
    extrude(p, M, [(-THW - 0.2, NH), (THW + 0.2, NH), (0, RIDGE + 1.0)], 0.3, 1.2, "stone")
    for t in (-1, 1):
        extrude(p, M, [(t * (THW + 0.5), NH - 0.1), (t * (THW - 0.3), NH - 0.1), (0, RIDGE + 0.5), (0, RIDGE + 1.5)], 0.1, 1.4, "trim")
        for k in (0.25, 0.5, 0.75):
            ball(p, *pt(M, t * THW * (1 - k), NH + (RIDGE + 1.4 - NH) * k + 0.25, 0.7), 0.3, "trim", 6, 3)
    Mg = T(M, 0.3)
    extrude(p, Mg, circle(0, 38.2, 1.7, 16), -0.04, 0.1, "glass")
    ring(p, Mg, 0, 38.2, 1.7, 2.2, -0.35, 0.1, "trim", 16)
    ring(p, Mg, 0, 38.2, 0.5, 0.85, -0.2, 0.1, "gold", 8)
    for k in range(6):
        a = k * math.pi / 3
        ring(p, Mg, 1.15 * math.cos(a), 38.2 + 1.15 * math.sin(a), 0.28, 0.5, -0.2, 0.1, "gold", 6)
    pinnacle(p, *pt(M, 0, 0, 0.7)[:2], RIDGE + 1.2, 0.8, 0.8, 2.6)
    # 팔 옆벽: 높은 창과 처마
    for sx in (-1, 1):
        xw = TX + sx * THW
        a, b = (xw, CY + s * U3), (xw, ye)
        if sx * s > 0:
            a, b = b, a
        Ms = wf(a, b)
        L = TEND - U3
        Lw = TEND - U1
        Mw = wf((xw, ye), (xw, y_in)) if sx * s > 0 else wf((xw, y_in), (xw, ye))
        uc = (TEND - U1) / 2 + (0.6 if sx * s > 0 else -0.6)
        win(p, Mw, uc, TRH + 2.3, 3.6, 27.6)
        win(p, Mw, Lw - (U2 + U3) / 2 + U1 if sx * s > 0 else (U2 + U3) / 2 - U1, CH + 3.2, 2.6, 16.4, tr=False)
        lbox(p, Mw, 0, Lw, NH - 0.75, NH, -0.5, 0.2, "trim", bev=0.14)
        corbels(p, Mw, 0.3, Lw - 0.3, NH - 0.75, 1.45)
        balustrade(p, Mw, 0.4, Lw - 2.0 if sx * s < 0 else Lw - 0.4, NH, w=-0.3, h=1.2, step=1.45)
    # 지붕
    My = wf((0, max(ye, y_in) + (0 if s > 0 else 0.6)), (1, max(ye, y_in) + (0 if s > 0 else 0.6)))
    extrude(pr, My, [(TX - THW - 0.45, NH), (TX + THW + 0.45, NH), (TX, RIDGE)], 0.7 if s > 0 else 0, TEND - U1 + (0.6 if s > 0 else -0.1), "lead")


# ---------------------------------------------------------------- 지붕과 첨탑
def roofs(p):
    box(p, AX, XT0 + 3.6, CY - U1, CY + U1, TRH - 0.5, NH, "stone")  # 본당 높은 몸통
    Mx = wf((AX, 0), (AX, 1))
    extrude(p, Mx, [(CY - U1 - 0.45, NH), (CY + U1 + 0.45, NH), (CY, RIDGE)], 0, XT0 + 1.0 - AX, "lead")
    # 탑 사이 박공 벽
    extrude(p, wf((XT0 + 0.8, 0), (XT0 + 0.8, 1)), [(CY - U1 - 0.6, NH), (CY + U1 + 0.6, NH), (CY, RIDGE + 0.9)], 0, 1.0, "stone", cap_col="stone")
    Mg = wf((XT0 + 1.8, CY), (XT0 + 1.8, CY - 1))
    extrude(p, Mg, circle(0, 37.6, 1.6, 12), -0.05, 0.1, "glass")
    ring(p, Mg, 0, 37.6, 1.6, 2.1, -0.3, 0.1, "trim", 12)
    # 용마루 장식
    box(p, AX, XT0 + 0.8, CY - 0.18, CY + 0.18, RIDGE - 0.2, RIDGE + 0.4, "zinc", bev=0.08)
    box(p, TX - 0.18, TX + 0.18, CY - TEND + 1.2, CY + TEND - 1.2, RIDGE - 0.2, RIDGE + 0.4, "zinc", bev=0.08)
    n = 30
    for i in range(n):
        x = AX + 1.5 + i * (XT0 - AX - 2.0) / (n - 1)
        if abs(x - TX) > 5:
            ball(p, x, CY, RIDGE + 0.6, 0.26, "zinc", 5, 2)
    kit.cross(p, AX - 0.2, CY, RIDGE - 0.3, 3.2, "gold", along="y")


def spire(p):
    cx, cy = TX, CY
    prism(p, cx, cy, 40.0, 49.5, 3.3, "lead", 8, bev=0.15)
    prism(p, cx, cy, 49.5, 50.3, 3.75, "lead", 8, bev=0.1)
    # 두 층의 뚫린 아케이드
    for z0, z1, r in ((50.3, 57.8, 2.75), (58.6, 64.4, 2.2)):
        prism(p, cx, cy, z0, z1, r - 0.45, "dark", 8)
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            prism(p, x, y, z0, z1, 0.3, "lead", 6)
            pinnacle(p, x, y, z1 + 0.6, 0.55, 0.3, 2.0, col="lead", ball_top=False)
            a2 = a + math.pi / 8  # 면마다 뾰족 아치 + 박공
            ca, sa = math.cos(a2), math.sin(a2)
            rr = r * math.cos(math.pi / 8)
            hw = r * math.sin(math.pi / 8)
            Mf = wf((cx + rr * ca + hw * sa, cy + rr * sa - hw * ca), (cx + rr * ca - hw * sa, cy + rr * sa + hw * ca))
            W = 2 * hw - 0.5
            ar = arch(W, 0, z1 - W * 0.95, W, 4, hw, jamb=False)
            strip(p, Mf, ar, [(u, z1) for u, _ in ar], -0.12, 0.25, "lead")
            extrude(p, Mf, [(0.0, z1), (2 * hw, z1), (hw, z1 + 1.9)], -0.14, 0.3, "lead")
        prism(p, cx, cy, z1, z1 + 0.8, r + 0.4, "lead", 8, bev=0.1)
    # 가느다란 뾰족탑 + 모서리 잎 장식
    z0, z1, r0 = 65.2, 91.0, 2.0
    cone(p, cx, cy, z0, r0, z1 - z0 + 1.0, "lead")
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        for i in range(1, 9):
            t = i / 9.5
            rr = r0 * (1 - t * (z1 - z0) / (z1 - z0 + 1.0)) + 0.1
            ball(p, cx + rr * math.cos(a), cy + rr * math.sin(a), z0 + t * (z1 - z0), 0.3 - 0.12 * t, "lead", 5, 2)
    ball(p, cx, cy, 90.6, 0.55, "gold", 8, 4)
    kit.cross(p, cx, cy, 91.0, 4.2, "gold", along="y")
    ball(p, cx, cy, 95.6, 0.4, "gold", 6, 3)  # 꼭대기 수탉 암시
    cone(p, cx + 0.1, cy, 95.5, 0.25, 0.5, "gold", 5)
    # 지붕 골짜기를 따라 내려가는 초록 구리 사도상
    sl = (RIDGE - NH) / (U1 + 0.45)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for d in (3.3, 4.9, 6.5):
                x, y = cx + sx * d, cy + sy * d
                z = RIDGE - d * sl
                prism(p, x, y, z - 0.6, z + 0.5, 0.75, "lead", 6)
                fig(p, (x, y, z + 0.5), 2.6, "green")


# ---------------------------------------------------------------- 성구실 (남쪽)
def gable_roof_x(p, x0, x1, y0, y1, z, zr, col="roof"):
    extrude(p, wf((x0, 0), (x0, 1)), [(y0 - 0.35, z), (y1 + 0.35, z), ((y0 + y1) / 2, zr)], -0.3, x1 - x0 + 0.3, col, cap_col="stone")


def sacristy(p):
    H = 9.6
    ax0, ax1, ay0, ay1 = -43.4, -13.6, 21.0, 31.5  # 긴 몸통
    bx0, bx1, by1 = -38.2, -28.8, 38.9  # 남쪽 돌출부
    box(p, ax0, ax1, ay0, ay1, 0, H, "stone")
    box(p, bx0, bx1, ay1 - 0.5, by1, 0, H, "stone")
    for lx0, lx1 in ((-19.5, -14.2), (-38.2, -34.9)):  # 성당과 잇는 통로
        box(p, lx0, lx1, 10.0, ay0 + 0.5, 0, 7.6, "stone")
        box(p, lx0 - 0.2, lx1 + 0.2, 10.5, ay0, 7.5, 8.0, "trim", bev=0.1)
        box(p, lx0 + 0.3, lx1 - 0.3, 10.5, ay0, 8.0, 8.5, "lead", bev=0.2)
        for M, L, nm in rect_faces(lx0, lx1, 11.0, ay0):
            if nm in ("px", "nx"):
                win(p, M, L / 2 + 0.6, 1.8, 2.0, 4.2, tr=False)
    gable_roof_x(p, ax0, ax1, ay0, ay1, H, H + 6.0)
    # 돌출부 지붕 (용마루가 남북)
    extrude(p, wf((0, by1), (1, by1)), [(bx0 - 0.35, H), (bx1 + 0.35, H), ((bx0 + bx1) / 2, H + 5.4)], -0.3, by1 - ay1 + 5.0, "roof", cap_col="stone")
    box(p, ax0, ax1, (ay0 + ay1) / 2 - 0.15, (ay0 + ay1) / 2 + 0.15, H + 5.85, H + 6.3, "zinc", bev=0.07)
    for M, L, nm in rect_faces(ax0, ax1, ay0, ay1):
        lbox(p, M, 0, L, 0, 0.8, -0.15, 0.2, "shade")
        lbox(p, M, 0, L, H - 0.6, H, -0.35, 0.2, "trim", bev=0.12)
        if nm in ("px", "nx"):
            win(p, M, L / 2, 2.2, 3.0, 5.4)
            ring(p, M, L / 2, H + 2.2, 0.5, 0.9, -0.3, -0.05, "trim", 8)
            for u in (0, L):
                lbox(p, M, u - 0.6, u + 0.6, 0, H - 1.5, -0.9, 0.2, "stone", bev=0.15)
        elif nm == "ny":  # 안뜰 쪽
            for u in (8.0, 12.0, 16.0, 20.0, 27.0):
                win(p, M, u, 2.4, 2.0, 5.2, tr=False)
        else:  # 남쪽 벽 (py: x0 → x1)
            for u in (2.6, 12.2, 16.9, 21.6, 26.3):
                win(p, M, u, 2.2, 2.4, 5.2)
            for u in (0.3, 14.55, 19.25, 23.95, L - 0.3):
                lbox(p, M, u - 0.5, u + 0.5, 0, H - 1.6, -0.85, 0.2, "stone", bev=0.15)
                x, y, _ = pt(M, u, 0, -0.3)
                pinnacle(p, x, y, H - 1.6, 0.7, 0.6, 1.8)
    for M, L, nm in rect_faces(bx0, bx1, ay1, by1):
        if nm == "ny":
            continue
        lbox(p, M, 0, L, 0, 0.8, -0.15, 0.2, "shade")
        lbox(p, M, 0, L, H - 0.6, H, -0.35, 0.2, "trim", bev=0.12)
        if nm == "py":
            win(p, M, L / 2, 2.4, 3.6, 6.2)
            ring(p, M, L / 2, H + 1.9, 0.5, 0.9, -0.3, -0.05, "trim", 8)
            for u in (0.1, L - 0.1):  # 모서리 버팀벽 + 첨탑 (슬롯 남쪽 끝까지)
                lbox(p, M, u - 0.6, u + 0.6, 0, H - 1.0, -1.0, 0.2, "stone", bev=0.18)
                x, y, _ = pt(M, u, 0, -0.4)
                pinnacle(p, x, y, H - 1.0, 0.85, 0.8, 2.4)
            lbox(p, M, L / 2 - 0.9, L / 2 + 0.9, 0.2, 1.9, -0.25, 0.1, "trim", bev=0.1)
            pinnacle(p, *pt(M, L / 2, 0, 0.3)[:2], H + 5.2, 0.6, 0.5, 1.6)
        else:
            win(p, M, L / 2, 2.2, 2.4, 5.2)
            lbox(p, M, L / 2 - 0.75, L / 2 + 0.75, 0.2, 2.0, -0.2, 0.1, "pink", bev=0.06) if nm == "px" else None


def main():
    kit.reset_scene()
    names = ("WestLow", "WestMid", "WestCentre", "TowerN", "TowerS", "NaveN", "NaveS", "ChoirN", "ChoirS", "TranseptN", "TranseptS", "ApseLow", "ApseHigh", "Roofs", "Spire", "Sacristy")
    P = {n: Part(n) for n in names}
    west_low(P["WestLow"])
    west_mid(P["WestMid"], P["WestCentre"])
    tower(P["TowerN"], 1)
    tower(P["TowerS"], -1)
    xn0, xn1 = TX + THW, XT0
    side_bays(P["NaveN"], P["Roofs"], xn0, xn1, 8, -1)
    side_bays(P["NaveS"], P["Roofs"], xn0, xn1, 8, 1)
    side_bays(P["ChoirN"], P["Roofs"], AX, TX - THW, 5, -1)
    side_bays(P["ChoirS"], P["Roofs"], AX, TX - THW, 5, 1)
    transept(P["TranseptN"], P["Roofs"], -1)
    transept(P["TranseptS"], P["Roofs"], 1)
    apse(P["ApseLow"], P["ApseHigh"], P["Roofs"])
    roofs(P["Roofs"])
    spire(P["Spire"])
    sacristy(P["Sacristy"])
    kit.finish(
        P,
        ID,
        views={
            "close": ((104, 22, 14), (62, -12, 15), 32),
            "facade": ((200, -13.2, 30), (60, -13.2, 35), 40),
            "apse": ((-105, -62, 40), (-30, -10, 20), 36),
            "southside": ((10, 110, 45), (-5, -5, 22), 36),
        },
    )


main()
