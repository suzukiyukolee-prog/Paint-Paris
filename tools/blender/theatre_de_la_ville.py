"""
시립 극장 테아트르 드 라 빌 (슬롯 id: Theatre_de_la_Ville) 을 코드로 짓기.
실행:  python tools/blender/theatre_de_la_ville.py [--render 폴더] [--views front,back,close] [--nobake]
결과:  assets/landmarks/Theatre_de_la_Ville.glb

배치: 슬롯 좌표 그대로. 정문(샤틀레 광장 쪽 면)이 -Y 를 봄. 단위 m.
     샤틀레 극장의 쌍둥이: 아래층 둥근 아치 5칸, 위층 쌍기둥 아치 창, 둥근 창으로 꾸민 다락, 난간과 항아리,
     슬레이트 지붕 가운데에 둥글게 굽은 큰 지붕.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, ball, box, column, cone, extrude, lbox, prism, ring, strip, wf
from mathutils import Vector

ID = "Theatre_de_la_Ville"

# 주요 치수 (실제 윤곽을 직사각형으로 단순화)
XW, XE = -22.3, 22.3  # 서·동 벽
YF, YB = -21.0, 23.5  # 정면(광장)·뒷벽
CX = (XW + XE) / 2
DEPTH = 1.6  # 정면 아케이드·로지아 깊이
Z_G = 7.4  # 아래층 꼭대기 (띠 아래)
Z_E = 15.4  # 위층 엔태블러처 아래
Z_A = 16.3  # 다락 아래
Z_C = 19.4  # 처마 아래
Z_T = 20.1  # 처마 위 = 지붕 시작
Z_M = 24.0  # 망사르 지붕 꼭대기
PAV = 6.8  # 정면 양 끝 모퉁이 건물 폭


def at(M, u, w, v=0.0):
    q = M @ Vector((u, v, w))
    return q.x, q.y


def round_win(p, M, uc, v0, W, hs, wo=0.0, fw=0.3, key=True, bars=True, n=8):
    """반원 아치 창: 유리 + 테두리 + 쐐기돌 + 창살."""
    a = arch(W, v0, hs, W / 2, n, uc)
    extrude(p, M, a, wo - 0.03, wo + 0.3, "glass")
    strip(p, M, a, arch(W + 2 * fw, v0, hs, W / 2 + fw, n, uc), wo - 0.28, wo + 0.15, "trim")
    if key:
        lbox(p, M, uc - 0.28, uc + 0.28, hs + W / 2 - 0.15, hs + W / 2 + fw + 0.3, wo - 0.42, wo, "trim", bev=0.08)
    if bars:
        lbox(p, M, uc - 0.07, uc + 0.07, v0, hs + W / 2, wo - 0.1, wo, "trim")
        lbox(p, M, uc - W / 2, uc + W / 2, hs - 0.08, hs + 0.08, wo - 0.1, wo, "trim")


def rect_win(p, M, uc, v0, W, H, wo=0.0, hood=True):
    """네모 창: 둥근 테두리 + 유리 + 창살 + 창턱 (+ 처마돌)."""
    lbox(p, M, uc - W / 2 - 0.28, uc + W / 2 + 0.28, v0 - 0.1, v0 + H + 0.28, wo - 0.16, wo + 0.1, "trim", bev=0.1)
    lbox(p, M, uc - W / 2, uc + W / 2, v0, v0 + H, wo - 0.22, wo + 0.05, "glass")
    lbox(p, M, uc - 0.06, uc + 0.06, v0, v0 + H, wo - 0.27, wo, "trim")
    lbox(p, M, uc - W / 2, uc + W / 2, v0 + H * 0.64 - 0.05, v0 + H * 0.64 + 0.05, wo - 0.27, wo, "trim")
    lbox(p, M, uc - W / 2 - 0.45, uc + W / 2 + 0.45, v0 - 0.42, v0 - 0.1, wo - 0.42, wo + 0.1, "trim", bev=0.1)
    if hood:
        lbox(p, M, uc - W / 2 - 0.5, uc + W / 2 + 0.5, v0 + H + 0.38, v0 + H + 0.72, wo - 0.45, wo + 0.1, "trim", bev=0.1)


def balustrade(p, M, u0, u1, v0, w=0.0, h=1.1):
    """난간: 위아래 띠 사이 동그란 고리 줄."""
    lbox(p, M, u0, u1, v0, v0 + 0.2, w - 0.2, w + 0.2, "trim")
    lbox(p, M, u0, u1, v0 + h - 0.25, v0 + h, w - 0.24, w + 0.24, "trim", bev=0.07)
    n = max(1, int((u1 - u0) / 0.85))
    for i in range(n):
        ring(p, M, u0 + (i + 0.5) * (u1 - u0) / n, v0 + h / 2 - 0.02, 0.19, 0.34, w - 0.09, w + 0.09, "trim", 8)


def urn(p, x, y, z, s=1.0):
    prism(p, x, y, z, z + 0.2 * s, 0.3 * s, "trim", 8)
    prism(p, x, y, z + 0.2 * s, z + 0.6 * s, 0.16 * s, "trim", 8, r1=0.42 * s)
    ball(p, x, y, z + 0.78 * s, 0.42 * s, "trim", 8, 4)
    ball(p, x, y, z + 1.25 * s, 0.17 * s, "gold", 6, 3)


def frustum(p, x0, x1, y0, y1, z0, ix, iy, z1, col, top_col):
    """네모 바닥에서 안으로 기울어 올라가는 지붕 (꼭대기는 평평)."""
    lo = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    hi = [(x0 + ix, y0 + iy, z1), (x1 - ix, y0 + iy, z1), (x1 - ix, y1 - iy, z1), (x0 + ix, y1 - iy, z1)]
    for i in range(4):
        j = (i + 1) % 4
        p.face([lo[i], lo[j], hi[j], hi[i]], col)
    p.face(hi, top_col)


def garland(p, M, uc, v, half, w, n=5):
    """늘어진 금빛 꽃줄: 구슬 줄."""
    for i in range(n):
        t = i / (n - 1) * 2 - 1
        x, y = at(M, uc + t * half, w)
        ball(p, x, y, v - 0.35 * (1 - t * t), 0.2 if i != n // 2 else 0.27, "gold", 6, 3)


def pavilion(p, M, u0):
    """정면 양 끝 모퉁이 건물: 문 하나, 발코니 창, 둥근 창, 난간과 항아리."""
    uc = u0 + PAV / 2
    wo = -0.5
    lbox(p, M, u0, u0 + PAV, 0, Z_T, wo, DEPTH + 0.2, "stone", bev=0.2)
    lbox(p, M, u0 - 0.15, u0 + PAV + 0.15, 0, 0.9, wo - 0.25, 0.5, "shade", bev=0.15)
    for uu in (u0 + 0.6, u0 + PAV - 0.6):  # 모서리 붙임기둥
        lbox(p, M, uu - 0.6, uu + 0.6, 0.9, Z_G, wo - 0.28, wo + 0.2, "stone", bev=0.15)
        lbox(p, M, uu - 0.55, uu + 0.55, 8.0, Z_E, wo - 0.25, wo + 0.2, "stone", bev=0.14)
        lbox(p, M, uu - 0.55, uu + 0.55, Z_A, Z_C, wo - 0.22, wo + 0.2, "stone", bev=0.12)
    # 아래층: 아치 문
    round_win(p, M, uc, 0.9, 2.6, 4.5, wo, fw=0.35, bars=False)
    lbox(p, M, uc - 1.12, uc + 1.12, 0.9, 4.35, wo - 0.14, wo + 0.1, "pink", bev=0.06)
    lbox(p, M, uc - 0.04, uc + 0.04, 0.9, 4.35, wo - 0.17, wo, "dark")
    lbox(p, M, uc - 1.3, uc + 1.3, 4.3, 4.6, wo - 0.2, wo + 0.1, "trim", bev=0.08)
    for s in (-1, 1):
        x, y = at(M, uc + s * 0.25, wo - 0.16)
        ball(p, x, y, 2.5, 0.12, "gold", 6, 3)
    lbox(p, M, u0 - 0.1, u0 + PAV + 0.1, Z_G, 8.0, wo - 0.45, 0.2, "trim", bev=0.14)
    # 위층: 발코니 + 큰 창 + 삼각 박공
    lbox(p, M, uc - 1.8, uc + 1.8, 8.0, 8.3, wo - 0.95, wo, "trim", bev=0.1)
    balustrade(p, M, uc - 1.7, uc + 1.7, 8.3, wo - 0.75, 0.95)
    rect_win(p, M, uc, 9.0, 2.2, 4.3, wo, hood=True)
    extrude(p, M, [(uc - 1.75, 14.0), (uc + 1.75, 14.0), (uc, 15.0)], wo - 0.42, wo + 0.1, "trim")
    lbox(p, M, u0 - 0.1, u0 + PAV + 0.1, Z_E, Z_A, wo - 0.45, 0.2, "trim", bev=0.14)
    # 다락: 둥근 창
    extrude(p, M, kit.circle(uc, 17.85, 0.85, 12), wo - 0.08, wo + 0.1, "glass")
    ring(p, M, uc, 17.85, 0.85, 1.2, wo - 0.3, wo + 0.1, "trim", 12)
    ring(p, M, uc, 17.85, 0.66, 0.85, wo - 0.2, wo + 0.1, "gold", 12)
    lbox(p, M, u0 - 0.2, u0 + PAV + 0.2, Z_C, Z_T, wo - 0.7, 0.2, "trim", bev=0.16)
    for i in range(5):
        lbox(p, M, u0 + 0.5 + i * 1.15, u0 + 0.9 + i * 1.15, Z_C - 0.5, Z_C, wo - 0.5, wo + 0.1, "trim", bev=0.07)
    # 난간 + 모서리 받침과 항아리
    balustrade(p, M, u0 + 0.9, u0 + PAV - 0.9, Z_T, wo - 0.2, 1.2)
    for uu in (u0 + 0.45, u0 + PAV - 0.45):
        lbox(p, M, uu - 0.5, uu + 0.5, Z_T, Z_T + 1.4, wo - 0.7, wo + 0.3, "trim", bev=0.1)
        x, y = at(M, uu, wo - 0.2)
        urn(p, x, y, Z_T + 1.4)


def front(p, q, pv):
    M = wf((XE, YF), (XW, YF))  # u: 동 → 서, -w 가 광장 쪽
    L = XE - XW
    nb = 5
    B = (L - 2 * PAV) / nb
    for dy, z in ((3.05, 0.25), (2.35, 0.5), (1.65, 0.75)):  # 계단
        box(p, XW + PAV - 1.2, XE - PAV + 1.2, YF - dy, YF + DEPTH, 0, z, "shade", bev=0.08)
    pavilion(pv, M, 0)
    pavilion(pv, M, L - PAV)
    W, hs = B - 2.0, 5.0  # 아래층 아치
    W2, hs2 = B - 1.8, 12.3  # 로지아 아치
    for i in range(nb + 1):
        u = PAV + i * B
        # 아래층 기둥(피어) + 받침 + 아치 받침띠
        lbox(p, M, u - 1.0, u + 1.0, 0, Z_G, -0.25, DEPTH, "stone", bev=0.15)
        lbox(p, M, u - 1.12, u + 1.12, 0.7, 1.5, -0.42, 0.3, "shade", bev=0.12)
        lbox(p, M, u - 1.12, u + 1.12, hs - 0.3, hs + 0.1, -0.42, DEPTH - 0.2, "trim", bev=0.1)
        lbox(p, M, u - 0.8, u + 0.8, Z_G, 8.0, -1.15, 0.2, "trim", bev=0.14)
        # 로지아: 피어 + 받침대 위 둥근 기둥
        lbox(q, M, u - 0.9, u + 0.9, 8.0, Z_E, 0.0, DEPTH, "stone", bev=0.12)
        lbox(q, M, u - 0.65, u + 0.65, 8.0, 9.2, -1.05, 0.1, "stone", bev=0.12)
        for du in (-0.36, 0.36):  # 쌍기둥
            x, y = at(M, u + du, -0.55)
            column(q, x, y, 9.2, Z_E, 0.29)
        lbox(q, M, u - 0.8, u + 0.8, Z_E, Z_A, -1.12, 0.2, "trim", bev=0.14)
        # 다락 붙임기둥 + 난간 받침 + 항아리
        lbox(q, M, u - 0.7, u + 0.7, Z_A, Z_C, -0.3, 0.2, "stone", bev=0.12)
        lbox(q, M, u - 0.6, u + 0.6, Z_T, Z_T + 1.4, -0.85, 0.15, "trim", bev=0.1)
        x, y = at(M, u, -0.35)
        urn(q, x, y, Z_T + 1.4, 1.25 if i in (2, 3) else 1.0)
    for i in range(nb):
        uc = PAV + (i + 0.5) * B
        # 아래층 아치: 위 벽, 몰딩, 쐐기돌, 문과 부채꼴 유리, 매달린 등
        a = arch(W, 0, hs, W / 2, uc=uc, jamb=False)
        strip(p, M, a, [(x, Z_G) for x, _ in a], 0, DEPTH, "stone")
        strip(p, M, arch(W, hs, hs, W / 2, uc=uc, jamb=False), arch(W + 0.8, hs, hs, W / 2 + 0.4, uc=uc, jamb=False), -0.2, 0.4, "trim")
        lbox(p, M, uc - 0.34, uc + 0.34, hs + W / 2 - 0.2, hs + W / 2 + 0.85, -0.42, 0.1, "trim", bev=0.1)
        x, y = at(M, uc, -0.45)
        ball(p, x, y, hs + W / 2 + 0.3, 0.2, "gold", 6, 3)
        lbox(p, M, uc - 1.4, uc + 1.4, 0.75, 4.3, DEPTH - 0.25, DEPTH + 0.1, "pink", bev=0.06)
        lbox(p, M, uc - 0.045, uc + 0.045, 0.75, 4.3, DEPTH - 0.29, DEPTH, "dark")
        for s in (-1, 1):
            lbox(p, M, uc + s * 0.72 - 0.45, uc + s * 0.72 + 0.45, 1.3, 3.8, DEPTH - 0.33, DEPTH, "pink", bev=0.05)
            x, y = at(M, uc + s * 0.2, DEPTH - 0.3)
            ball(p, x, y, 2.5, 0.12, "gold", 6, 3)
        lbox(p, M, uc - 1.6, uc + 1.6, 4.3, 4.6, DEPTH - 0.3, DEPTH + 0.1, "trim", bev=0.08)
        fan = arch(3.0, 4.6, 4.7, 1.5, 8, uc)
        extrude(p, M, fan, DEPTH - 0.12, DEPTH + 0.1, "glass")
        strip(p, M, fan, arch(3.5, 4.6, 4.7, 1.75, 8, uc), DEPTH - 0.22, DEPTH + 0.1, "trim")
        x, y = at(M, uc, DEPTH * 0.5)
        box(p, x - 0.04, x + 0.04, y - 0.04, y + 0.04, 5.55, hs + W / 2, "dark")
        ball(p, x, y, 5.3, 0.3, "gold", 8, 4)
        lbox(p, M, uc - B / 2, uc + B / 2, Z_G, 8.0, -0.45, 0.2, "trim", bev=0.14)  # 층 사이 띠
        # 로지아: 난간, 아치, 안쪽 벽의 큰 아치 창
        balustrade(q, M, uc - B / 2 + 0.65, uc + B / 2 - 0.65, 8.0, -0.15, 1.15)
        a = arch(W2, 0, hs2, W2 / 2, uc=uc, jamb=False)
        strip(q, M, a, [(x, Z_E) for x, _ in a], 0, 0.9, "stone")
        strip(q, M, arch(W2 - 0.5, hs2, hs2, W2 / 2 - 0.25, uc=uc, jamb=False), arch(W2 + 0.3, hs2, hs2, W2 / 2 + 0.15, uc=uc, jamb=False), -0.18, 0.5, "trim")
        lbox(q, M, uc - 0.3, uc + 0.3, hs2 + W2 / 2 - 0.45, Z_E, -0.36, 0.1, "trim", bev=0.1)
        round_win(q, M, uc, 8.3, 2.9, 11.6, DEPTH, fw=0.3)
        lbox(q, M, uc - B / 2, uc + B / 2, Z_E, Z_A, -0.5, 0.2, "trim", bev=0.14)  # 엔태블러처
        # 다락: 금테 둥근 창 + 양옆 꽃줄
        extrude(q, M, kit.circle(uc, 17.85, 0.8, 12), -0.1, 0.1, "glass")
        ring(q, M, uc, 17.85, 0.8, 1.2, -0.3, 0.1, "trim", 12)
        ring(q, M, uc, 17.85, 0.62, 0.8, -0.2, 0.1, "gold", 12)
        lbox(q, M, uc - 0.25, uc + 0.25, 18.95, 19.4, -0.4, 0.1, "trim", bev=0.08)
        for s_ in (-1, 1):
            garland(q, M, uc + s_ * 1.85, 18.3, 0.45, -0.18, 3)
        lbox(q, M, uc - B / 2, uc + B / 2, Z_C, Z_T, -0.75, 0.2, "trim", bev=0.16)  # 처마
        for k in range(5):
            uu = uc - B / 2 + 0.95 + k * (B - 1.9) / 4
            lbox(q, M, uu - 0.2, uu + 0.2, Z_C - 0.5, Z_C, -0.55, 0.1, "trim", bev=0.07)
        balustrade(q, M, uc - B / 2 + 0.6, uc + B / 2 - 0.6, Z_T, -0.35, 1.2)
        if i == nb // 2:  # 가운데 칸 위 둥근 머리 장식: 금테 원반
            crown = arch(4.6, Z_T, Z_T + 1.2, 2.3, 8, uc)
            extrude(q, M, crown, -0.6, 0.15, "trim")
            strip(q, M, crown, arch(5.2, Z_T, Z_T + 1.2, 2.6, 8, uc), -0.75, 0.15, "stone")
            extrude(q, M, kit.circle(uc, Z_T + 1.75, 0.95, 16), -0.72, -0.5, "pink")
            ring(q, M, uc, Z_T + 1.75, 0.95, 1.3, -0.85, -0.5, "gold", 16)
            x, y = at(M, uc, -0.3)
            urn(q, x, y, Z_T + 3.75, 1.2)
    lbox(q, M, PAV, L - PAV, Z_E, Z_T, 0, DEPTH + 0.2, "stone")  # 다락 벽 (로지아 위)


def side_wall(p, M, L, nb, skip=(), doors=(), annex=None):
    """옆·뒷벽: 일정한 칸. 아래층 아치 창, 위 두 층 네모 창, 붙임기둥, 처마와 받침돌, 낮은 난간벽."""
    B = L / nb
    lbox(p, M, -0.3, L + 0.3, 0, 0.85, -0.3, 0.2, "shade", bev=0.15)
    lbox(p, M, -0.35, L + 0.35, Z_G, 8.0, -0.4, 0.2, "trim", bev=0.14)
    lbox(p, M, -0.2, L + 0.2, 13.75, 14.05, -0.22, 0.1, "trim")
    lbox(p, M, -0.3, L + 0.3, 18.3, 18.75, -0.32, 0.1, "trim", bev=0.1)
    lbox(p, M, -0.6, L + 0.6, Z_C, Z_T, -0.65, 0.2, "trim", bev=0.16)
    lbox(p, M, -0.2, L + 0.2, Z_T, Z_T + 0.75, -0.2, 0.3, "trim", bev=0.1)
    for i in range(nb + 1):
        u = i * B
        lbox(p, M, u - 0.45, u + 0.45, 0.85, Z_G, -0.28, 0.1, "stone", bev=0.12)
        lbox(p, M, u - 0.38, u + 0.38, 8.0, 18.3, -0.24, 0.1, "stone")
        if i % 2 == 0:
            lbox(p, M, u - 0.42, u + 0.42, Z_T, Z_T + 1.15, -0.32, 0.4, "trim", bev=0.1)
            x, y = at(M, u, 0.05)
            ball(p, x, y, Z_T + 1.4, 0.32, "trim", 6, 3)
    for i in range(nb):
        uc = (i + 0.5) * B
        if i not in skip:
            round_win(p, M, uc, 1.0, 2.4, 4.4, fw=0.3, bars=i not in doors, n=6)
            if i in doors:
                lbox(p, M, uc - 1.02, uc + 1.02, 0.5, 4.3, -0.13, 0.1, "pink", bev=0.06)
                lbox(p, M, uc - 0.04, uc + 0.04, 0.5, 4.3, -0.16, 0, "dark")
                lbox(p, M, uc - 1.2, uc + 1.2, 4.25, 4.5, -0.2, 0.1, "trim", bev=0.07)
        rect_win(p, M, uc, 9.2, 1.9, 3.5, hood=True)
        rect_win(p, M, uc, 14.8, 1.9, 2.7, hood=False)
        for k in (-1, 0, 1):
            lbox(p, M, uc + k * B / 3 - 0.2, uc + k * B / 3 + 0.2, Z_C - 0.5, Z_C, -0.5, 0.1, "trim")
    if annex:  # 벽에서 튀어나온 낮은 출입구 건물
        u0, u1, dep = annex
        um = (u0 + u1) / 2
        lbox(p, M, u0, u1, 0, 8.6, -dep, 0.2, "stone", bev=0.2)
        lbox(p, M, u0 - 0.12, u1 + 0.12, 0, 0.85, -dep - 0.15, 0.2, "shade", bev=0.12)
        lbox(p, M, u0 - 0.15, u1 + 0.15, 8.2, 8.75, -dep - 0.2, 0.2, "trim", bev=0.14)
        lbox(p, M, u0 + 0.2, u1 - 0.2, 8.75, 9.5, -dep + 0.1, 0.2, "trim", bev=0.1)
        round_win(p, M, um, 0.85, 2.6, 4.6, -dep, fw=0.32, bars=False)
        lbox(p, M, um - 1.1, um + 1.1, 0.5, 4.45, -dep - 0.13, -dep + 0.1, "pink", bev=0.06)
        lbox(p, M, um - 0.04, um + 0.04, 0.5, 4.45, -dep - 0.16, -dep, "dark")
        lbox(p, M, um - 1.3, um + 1.3, 4.4, 4.68, -dep - 0.2, -dep + 0.1, "trim", bev=0.07)
        for uu in (u0 + 0.25, u1 - 0.25):
            x, y = at(M, uu, -dep + 0.45)
            ball(p, x, y, 9.85, 0.4, "trim", 8, 4)


def dormer(p, M, uc):
    """망사르 지붕창: 둥근 머리 (돌 테 + 아치 유리)."""
    z = Z_T
    body = arch(1.9, z + 0.55, z + 2.0, 0.95, 5, uc)
    extrude(p, M, body, 0.85, 2.9, "stone")
    strip(p, M, body, arch(2.3, z + 0.55, z + 2.0, 1.15, 5, uc), 0.7, 3.0, "trim")
    extrude(p, M, arch(1.1, z + 0.95, z + 1.95, 0.55, 5, uc), 0.78, 1.0, "glass")
    lbox(p, M, uc - 0.04, uc + 0.04, z + 0.95, z + 2.45, 0.74, 0.9, "trim")


def chimney(p, x, y, along_y=True):
    hx, hy = (0.7, 1.6) if along_y else (1.6, 0.7)
    box(p, x - hx, x + hx, y - hy, y + hy, Z_M - 1.6, Z_M + 2.2, "stone", bev=0.12)
    box(p, x - hx - 0.15, x + hx + 0.15, y - hy - 0.15, y + hy + 0.15, Z_M + 2.0, Z_M + 2.4, "trim", bev=0.1)
    for k in (-1, 0, 1):
        prism(p, x + (0 if along_y else k * 0.95), y + (k * 0.95 if along_y else 0), Z_M + 2.4, Z_M + 3.1, 0.24, "pink", 8, r1=0.2)


def roofs(p, Ms):
    ins = 3.0
    x0, x1, y0, y1 = XW + 0.3, XE - 0.3, YF + 0.6, YB - 0.3
    frustum(p, x0, x1, y0, y1, Z_T, ins, ins, Z_M, "roof", "zinc")
    # 꼭대기 둘레 턱
    for a, b, c, d in ((x0 + ins - 0.3, x1 - ins + 0.3, y0 + ins - 0.3, y0 + ins + 0.3), (x0 + ins - 0.3, x1 - ins + 0.3, y1 - ins - 0.3, y1 - ins + 0.3), (x0 + ins - 0.3, x0 + ins + 0.3, y0 + ins, y1 - ins), (x1 - ins - 0.3, x1 - ins + 0.3, y0 + ins, y1 - ins)):
        box(p, a, b, c, d, Z_M - 0.15, Z_M + 0.3, "zinc", bev=0.12)
    for name, (M, L, nb) in Ms.items():
        B = L / nb
        for i in range(nb):
            if name == "front":
                if i in (1, 3, 5):
                    dormer(p, M, PAV + (i - 0.5) * (L - 2 * PAV) / 5)
            elif (i % 2 == 1) and 0 < i < nb - 1:
                dormer(p, M, (i + 0.5) * B)
    for y in (-11, 2, 15):  # 굴뚝
        chimney(p, x0 + ins + 0.2, y)
        chimney(p, x1 - ins - 0.2, y)


def center(p):
    """가운데 큰 지붕: 앞뒤로 긴 둥근(반타원) 지붕. 앞뒤 끝은 부채꼴 유리창이 있는 벽."""
    R, rise, n = 13.2, 4.8, 14
    y0, y1 = -13.6, YB - 2.2
    box(p, CX - R, CX + R, y0, y1, Z_M - 0.2, Z_M + 0.8, "stone", bev=0.15)
    box(p, CX - R - 0.3, CX + R + 0.3, y0 - 0.3, y1 + 0.3, Z_M + 0.4, Z_M + 0.9, "trim", bev=0.14)
    zb = Z_M + 0.9
    prof = [(R * math.cos(math.pi * i / n), zb + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        (xa, za), (xb, zc) = prof[i], prof[i + 1]
        p.face([(CX + xa, y0 + 0.1, za), (CX + xa, y1 - 0.1, za), (CX + xb, y1 - 0.1, zc), (CX + xb, y0 + 0.1, zc)], "zinc")
    Mf = wf((CX + R, y0), (CX - R, y0))  # 앞 끝벽 (u = R - x)
    Mb = wf((CX - R, y1), (CX + R, y1))
    pu = [(R - x, z) for x, z in prof]
    out = [(R - x * 1.035, zb + (z - zb) * 1.06) for x, z in prof]
    inn = [(R - x * 0.9, zb + (z - zb) * 0.86) for x, z in prof]
    L = y1 - y0
    for k in range(7):  # 지붕 갈빗대
        w = 0.4 + k * (L - 1.2) / 6
        strip(p, Mf, pu, out, w, w + 0.4, "roof")
    for Mg in (Mf, Mb):
        extrude(p, Mg, pu, 0, 0.6, "stone")
        strip(p, Mg, inn, out, -0.35, 0.5, "trim")
        g = [(R - x * 0.62, zb + 0.5 + (z - zb) * 0.6) for x, z in prof]
        g2 = [(R - x * 0.7, zb + 0.5 + (z - zb) * 0.69) for x, z in prof]
        extrude(p, Mg, g, -0.1, 0.1, "glass")
        strip(p, Mg, g, g2, -0.22, 0.1, "trim")
        lbox(p, Mg, R - R * 0.72, R + R * 0.72, zb + 0.15, zb + 0.5, -0.3, 0.1, "trim", bev=0.1)
        for k in (3, 5, 7, 9, 11):  # 부채살
            a = math.pi * k / n
            ca, sa = math.cos(a), math.sin(a)
            e0, e1 = (R, zb + 0.5), (R - R * 0.62 * ca, zb + 0.5 + rise * 0.6 * sa)
            t = 0.09
            extrude(p, Mg, [(e0[0] - sa * t, e0[1] - ca * t), (e0[0] + sa * t, e0[1] + ca * t), (e1[0] + sa * t, e1[1] + ca * t), (e1[0] - sa * t, e1[1] - ca * t)], -0.18, 0.0, "trim")
        ring(p, Mg, R, zb + 0.5 + 0.2, 0.9, 1.5, -0.3, 0.1, "gold", 12)
        extrude(p, Mg, kit.circle(R, zb + 0.7, 0.9, 12), -0.24, 0.1, "pink")
    zt = zb + rise
    box(p, CX - 0.25, CX + 0.25, y0, y1, zt - 0.1, zt + 0.35, "roof", bev=0.1)  # 용마루
    for k in range(7):
        y = y0 + 0.6 + k * (L - 1.2) / 6
        ball(p, CX, y, zt + 0.6, 0.32, "gold", 8, 4)
    # 용마루 위 작은 채광탑
    lx, ly = CX + 1.0, 4.0
    zl = zt - 0.3
    prism(p, lx, ly, zl, zl + 0.7, 2.1, "trim", 8, bev=0.1)
    prism(p, lx, ly, zl + 0.7, zl + 2.0, 1.55, "stone", 8)
    for k in range(8):
        a = math.pi / 8 + (k + 0.5) * math.pi / 4
        d = 1.55 * math.cos(math.pi / 8)
        cx_, cy_ = lx + d * math.cos(a), ly + d * math.sin(a)
        Mk = wf((cx_ - math.sin(a) * 0.45, cy_ + math.cos(a) * 0.45), (cx_ + math.sin(a) * 0.45, cy_ - math.cos(a) * 0.45))
        extrude(p, Mk, arch(0.7, zl + 0.85, zl + 1.4, 0.35, 4, 0.45), -0.06, 0.1, "glass")
    prism(p, lx, ly, zl + 2.0, zl + 2.35, 1.95, "trim", 8, bev=0.1)
    for k in range(4):  # 둥근 돔
        a0, a1 = k * math.pi / 8, (k + 1) * math.pi / 8
        prism(p, lx, ly, zl + 2.35 + 1.1 * math.sin(a0), zl + 2.35 + 1.1 * math.sin(a1), 1.75 * math.cos(a0), "zinc", 8, r1=max(0.05, 1.75 * math.cos(a1)))
    ball(p, lx, ly, zl + 3.65, 0.3, "gold", 8, 4)


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("FrontLow", "FrontUp", "Pavilions", "West", "East", "Back", "Roofs", "Center")}
    front(parts["FrontLow"], parts["FrontUp"], parts["Pavilions"])
    box(parts["Roofs"], XW, XE, YF + DEPTH, YB, 0, Z_T, "stone")  # 몸통
    LS = YB - YF
    LB = XE - XW
    walls = {
        "west": (wf((XW, YF), (XW, YB)), LS, 11),
        "east": (wf((XE, YB), (XE, YF)), LS, 11),
        "back": (wf((XW, YB), (XE, YB)), LB, 11),
    }
    side_wall(parts["West"], *walls["west"], doors=(5,))
    side_wall(parts["East"], *walls["east"], doors=(5,))
    side_wall(parts["Back"], *walls["back"], doors=(4, 6))
    Ms = {"front": (wf((XE, YF + 0.3), (XW, YF + 0.3)), LB, 6)}
    Ms.update(walls)
    roofs(parts["Roofs"], Ms)
    center(parts["Center"])
    kit.finish(parts, ID, views={"close": ((CX - 30, YF - 52, 16), (CX, YF, 11), 36), "roof": ((CX - 30, YF - 30, 48), (CX, 4, 24), 40)})


main()
