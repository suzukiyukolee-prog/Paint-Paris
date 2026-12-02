"""
생쉴피스 성당 (슬롯 id: Eglise_Saint_Sulpice) 을 코드로 짓기.
실행:  python tools/blender/eglise_saint_sulpice.py [--render 폴더] [--views front,back,close] [--nobake]

배치(슬롯 좌표, m): 2층 열주랑 서쪽 정면이 -X 를 봄. 북탑(+Y, 약 73 m)이 남탑(-Y, 약 68 m)보다 높음.
본당은 X 방향으로 길고, 익랑은 x = 2 부근, 동쪽 끝(+X)에 둥근 성모 예배당.
건물 축이 슬롯에 대해 약 1.6도 틀어져 있어(OSM 윤곽), 축에 맞춰 지은 뒤 마지막에 전체를 돌린다.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, ball, box, column, cone, extrude, lbox, prism, ring, strip, wf, window
from mathutils import Vector

ID = "Eglise_Saint_Sulpice"
SKEW = math.atan(0.0276)  # 축 기울기
YOFF = 0.1

NH = 8.3  # 본당 반폭
YO = 17.7  # 측랑·예배당 바깥벽
AH = 15.5  # 바깥벽 높이
ATOP = 19.5
NAVE_H, RIDGE = 33.0, 42.0
FW = -59.8  # 정면 벽면
XN0 = -46.2  # 탑 뒤 = 본당 시작
TX, TY, THW = -53.0, 21.1, 6.8  # 탑 중심, 반폭
TX0, TX1 = -6.8, 11.4  # 익랑
TYE = 27.8  # 익랑 끝벽
XA = 28.5  # 반원 끝의 중심
L1C, L1T, L2C, L2T = 13.5, 16.8, 28.5, 31.8  # 정면: 기둥 끝 / 엔타블러처 끝
FT = 33.8  # 정면 덩어리 꼭대기 (탑이 올라서는 높이)


def baluster_row(p, M, u0, u1, v, h=1.3, w=-0.25):
    lbox(p, M, u0, u1, v, v + 0.22, w - 0.22, w + 0.22, "trim")
    lbox(p, M, u0, u1, v + h - 0.25, v + h, w - 0.26, w + 0.26, "trim", bev=0.07)
    n = max(1, int((u1 - u0) / 0.8))
    for i in range(n):
        q = M @ Vector((u0 + (i + 0.5) * (u1 - u0) / n, v + 0.22, w))
        prism(p, q.x, q.y, q.z, q.z + h - 0.47, 0.21, "trim", 6, r1=0.1)


def entablature(p, M, u0, u1, v, h, wo, w1=0.2, dent=0.9):
    lbox(p, M, u0, u1, v, v + h * 0.3, wo, w1, "trim", bev=0.08)
    lbox(p, M, u0 + 0.05, u1 - 0.05, v + h * 0.3, v + h * 0.66, wo + 0.12, w1, "stone")
    lbox(p, M, u0 - 0.3, u1 + 0.3, v + h * 0.66, v + h, wo - 0.5, w1, "trim", bev=0.15)
    if dent:
        n = int((u1 - u0) / dent)
        for i in range(n):
            uu = u0 + (i + 0.5) * (u1 - u0) / n
            lbox(p, M, uu - 0.19, uu + 0.19, v + h * 0.44, v + h * 0.66, wo - 0.24, wo + 0.2, "trim")


def statue(p, x, y, z, h, col="trim"):
    prism(p, x, y, z, z + h * 0.12, h * 0.24, col, 8)
    prism(p, x, y, z + h * 0.12, z + h * 0.72, h * 0.2, col, 8, r1=h * 0.13)
    ball(p, x, y, z + h * 0.66, h * 0.19, col, 8, 4)
    ball(p, x, y, z + h * 0.88, h * 0.12, col, 8, 4)


def urn(p, x, y, z, r, col="trim", top="gold"):
    prism(p, x, y, z, z + r * 0.8, r * 0.45, col, 8, r1=r * 0.8)
    ball(p, x, y, z + r * 1.5, r, col, 8, 4)
    cone(p, x, y, z + r * 2.2, r * 0.4, r * 1.1, top)


def rwin(p, M, uc, v0, W, hs, fw=0.32, bars=1, glass="glass"):
    """둥근 아치 창 + 창살 + 쐐기돌."""
    window(p, M, uc, v0, W, hs, R=W / 2, fw=fw, tracery=False, glass=glass)
    for k in range(bars):
        uu = uc + (k - (bars - 1) / 2) * W / (bars + 1)
        lbox(p, M, uu - 0.08, uu + 0.08, v0, hs + W / 2 - 0.1, -0.14, 0.1, "trim")
    lbox(p, M, uc - W / 2, uc + W / 2, hs - 0.1, hs + 0.1, -0.14, 0.1, "trim")
    lbox(p, M, uc - 0.32, uc + 0.32, hs + W / 2 - 0.1, hs + W / 2 + fw + 0.3, -0.5, 0.1, "trim", bev=0.08)


def door(p, M, uc, v0, W, hs):
    a = arch(W, v0, hs, W / 2, 8, uc)
    extrude(p, M, a, -0.05, 0.3, "pink")
    strip(p, M, a, arch(W + 0.9, v0, hs, W / 2 + 0.45, 8, uc), -0.35, 0.2, "trim")
    lbox(p, M, uc - 0.06, uc + 0.06, v0, hs + W / 2, -0.12, 0.1, "dark")
    lbox(p, M, uc - W / 2, uc + W / 2, hs - 0.15, hs + 0.15, -0.16, 0.1, "trim")
    for s in (-1, 1):
        lbox(p, M, uc + s * W / 4 - W * 0.16, uc + s * W / 4 + W * 0.16, v0 + 0.6, hs - 0.6, -0.14, 0.1, "pink", bev=0.05)
        q = M @ Vector((uc + s * 0.32, v0 + 2.4, -0.2))
        ball(p, q.x, q.y, q.z, 0.15, "gold", 6, 3)


def tang(cx, cy, r, a, L):
    """원 위 각도 a 지점에 접하는 벽 틀 (u: 0..L, 가운데가 접점, 바깥이 원 밖)."""
    nx, ny = math.cos(a), math.sin(a)
    dx, dy = ny, -nx
    px, py = cx + r * nx - dx * L / 2, cy + r * ny - dy * L / 2
    return wf((px, py), (px + dx, py + dy))


def colonnade(p):
    """탑 사이 2층 열주랑 (아래 도리아, 위 이오니아)과 탑 밑동 정면."""
    M = wf((FW, -TY - THW), (FW, TY + THW))
    U = lambda y: y + TY + THW
    Wd = 2 * (TY + THW)
    yc = TY - THW  # 14.3: 열주랑 반폭
    xc = FW - 0.5  # 기둥 중심
    # 계단과 바닥
    box(p, FW - 1.8, FW + 3.8, -TY - THW - 0.2, TY + THW + 0.2, 0, 0.4, "shade", bev=0.1)
    box(p, FW - 1.5, FW + 3.8, -TY - THW, TY + THW, 0.4, 0.8, "shade", bev=0.1)
    box(p, FW - 1.25, FW + 3.8, -TY - THW, TY + THW, 0.8, 1.2, "shade", bev=0.1)
    # 뒷벽 (로지아 안쪽) 과 그 위 덩어리
    box(p, FW + 3.8, XN0, -yc, yc, 0, L2T, "stone")
    Mb = wf((FW + 3.8, -yc), (FW + 3.8, yc))
    ys = [-yc + (i + 0.5) * 2 * yc / 5 for i in range(5)]
    for i, y in enumerate(ys):
        door(p, Mb, y + yc, 1.2, 3.4 if i != 2 else 3.9, 7.4 if i != 2 else 7.8)
        lbox(p, Mb, y + yc - 1.6, y + yc + 1.6, 10.6, 12.4, -0.2, 0.1, "trim", bev=0.1)  # 문 위 부조판
        rwin(p, Mb, y + yc, 18.4, 3.4, 24.0, bars=2)
    # 두 층의 엔타블러처 (정면 전체 폭) + 로지아 천장
    for vc, vt in ((L1C, L1T), (L2C, L2T)):
        entablature(p, M, 0, Wd, vc, vt - vc, -1.3)
        box(p, FW, FW + 3.9, -yc, yc, vc + 0.2, vt, "stone")
    # 기둥: 앞줄 + 뒷줄 (탑 사이 4곳), 층마다
    for y in [-yc + (i + 1) * 2 * yc / 5 for i in range(4)]:
        for x in (xc, xc + 2.9):
            column(p, x, y, 1.2, L1C, 0.85, "trim", 10)
            column(p, x, y, L1T, L2C, 0.75, "trim", 10)
            if x == xc:
                for s in (-1, 1):
                    ball(p, x - 0.15, y + s * 0.9, L2C - 0.55, 0.36, "gold", 8, 4)
        lbox(p, M, U(y) - 1.0, U(y) + 1.0, L1T, L1T + 1.1, -1.4, 3.0, "trim", bev=0.1)
    baluster_row(p, M, U(-yc) + 0.4, U(yc) - 0.4, L1T, h=1.25, w=-1.0)  # 위층 로지아 난간
    # 열주랑 위 난간과 테라스
    baluster_row(p, M, U(-yc), U(yc), L2T, h=1.5, w=-0.9)
    for y in [-yc + i * 2 * yc / 5 for i in range(6)]:
        lbox(p, M, U(y) - 0.55, U(y) + 0.55, L2T, L2T + 1.8, -1.45, -0.35, "trim", bev=0.12)
    # 탑 밑동: 정면(쌍기둥 + 문 + 큰 창), 바깥 옆면·뒷면(붙임기둥 + 창)
    for s in (-1, 1):
        cy = s * TY
        box(p, FW, XN0, cy - THW, cy + THW, 0, FT, "stone")
        uc = U(cy)
        for d in (-5.6, -3.8, 3.8, 5.6):
            column(p, xc, cy + d, 1.2, L1C, 0.85, "trim", 10)
            column(p, xc, cy + d, L1T + 1.1, L2C, 0.75, "trim", 10)
            for k in (-1, 1):
                ball(p, xc - 0.15, cy + d + k * 0.9, L2C - 0.55, 0.36, "gold", 8, 4)
        for d in (-4.7, 4.7):
            lbox(p, M, uc + d - 2.0, uc + d + 2.0, L1T, L1T + 1.1, -1.4, 0, "trim", bev=0.12)
        door(p, M, uc, 1.2, 4.2, 7.6)
        lbox(p, M, uc - 2.0, uc + 2.0, 10.6, 12.4, -0.2, 0.1, "trim", bev=0.1)
        rwin(p, M, uc, 18.6, 4.2, 24.2, bars=2)
        lbox(p, M, uc - THW, uc + THW, L2T, FT, -0.9, 0.1, "stone", bev=0.15)  # 탑 받침 띠
        lbox(p, M, uc - THW - 0.15, uc + THW + 0.15, FT - 0.5, FT, -1.2, 0.1, "trim", bev=0.12)
        # 바깥 옆면
        yo = cy + s * THW
        Ms = wf((XN0, yo), (FW, yo)) if s > 0 else wf((FW, yo), (XN0, yo))
        Ls = XN0 - FW
        lbox(p, Ms, 0, Ls, 0, 1.2, -0.4, 0.1, "shade", bev=0.15)
        for vc, vt in ((L1C, L1T), (L2C, L2T)):
            entablature(p, Ms, 0, Ls, vc, vt - vc, -0.75, dent=0)
        lbox(p, Ms, -0.15, Ls + 0.15, FT - 0.5, FT, -0.7, 0.1, "trim", bev=0.12)
        for uu in (1.3, 3.2, Ls - 3.2, Ls - 1.3):
            lbox(p, Ms, uu - 0.7, uu + 0.7, 1.2, L1C, -0.55, 0.1, "trim", bev=0.15)
            lbox(p, Ms, uu - 0.62, uu + 0.62, L1T, L2C, -0.5, 0.1, "trim", bev=0.15)
        rwin(p, Ms, Ls / 2, 4.0, 3.6, 8.6, bars=2)
        rwin(p, Ms, Ls / 2, 18.6, 3.6, 24.0, bars=2)
        # 뒷면 (측랑 지붕 위로 보이는 부분)
        Mk = wf((XN0, cy - THW), (XN0, cy + THW))
        Mk = wf((XN0, cy + THW), (XN0, cy - THW))
        entablature(p, Mk, 0, 2 * THW, L2C, L2T - L2C, -0.5, dent=0)
        lbox(p, Mk, 0, 2 * THW, FT - 0.5, FT, -0.5, 0.1, "trim", bev=0.12)
    # 테라스 뒤, 본당 지붕 끝 박공 벽
    Mg = wf((XN0 - 0.9, 0), (XN0 - 0.9, 1))
    extrude(p, Mg, [(-NH - 1.2, L2T - 0.2), (NH + 1.2, L2T - 0.2), (0, RIDGE + 1.0)], 0, 1.0, "stone")
    Mgf = wf((XN0 - 0.9, -1), (XN0 - 0.9, 1))
    extrude(p, Mgf, kit.circle(1.0, 35.6, 1.5, 12), -0.1, 0.1, "glass")
    ring(p, Mgf, 1.0, 35.6, 1.5, 2.0, -0.3, 0.1, "trim", 12)
    kit.cross(p, XN0 - 0.4, 0, RIDGE + 0.9, 3.0)


def tower(p, s, sq_top, rd_top, R, north):
    """탑 윗부분: 네모 단(면마다 쌍기둥 + 키 큰 아치 구멍 + 박공) → 둥근 단(기둥 고리 + 아치 구멍) → 난간."""
    cx, cy = TX, s * TY
    hw = 6.2
    z0 = FT
    zc = sq_top - 2.6  # 기둥 끝
    box(p, cx - hw, cx + hw, cy - hw, cy + hw, z0, sq_top, "stone", bev=0.3)
    box(p, cx - hw - 0.35, cx + hw + 0.35, cy - hw - 0.35, cy + hw + 0.35, z0, z0 + 1.7, "stone", bev=0.2)
    faces = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    for nx, ny in faces:
        tx, ty = ny, -nx  # 걸을 때 바깥이 왼쪽
        px, py = cx + nx * hw - tx * hw, cy + ny * hw - ty * hw
        M = wf((px, py), (px + tx, py + ty))
        W = 2 * hw
        entablature(p, M, 0, W, zc, 2.6, -0.95, dent=0.95)
        for u in (1.0, 2.75, W - 2.75, W - 1.0):
            q = M @ Vector((u, 0, -0.45))
            column(p, q.x, q.y, z0 + 1.7, zc, 0.62, "trim", 8)
            prism(p, q.x, q.y, zc - 1.4, zc - 0.5, 0.7, "gold", 8, r1=0.95)
        a = arch(4.0, z0 + 2.6, zc - 4.6, 2.0, 8, W / 2)
        extrude(p, M, a, -0.03, 0.4, "dark")
        strip(p, M, a, arch(4.8, z0 + 2.6, zc - 4.6, 2.4, 8, W / 2), -0.35, 0.2, "trim")
        nl = int((zc - 4.6 - z0 - 2.6) / 1.1)
        for j in range(1, nl + 2):
            lbox(p, M, W / 2 - 1.95, W / 2 + 1.95, z0 + 2.6 + j * 1.1 - 0.3, z0 + 2.6 + j * 1.1, -0.16, 0.2, "shade")
        lbox(p, M, W / 2 - 2.6, W / 2 + 2.6, z0 + 2.1, z0 + 2.6, -0.5, 0.2, "trim", bev=0.1)
        lbox(p, M, W / 2 - 0.4, W / 2 + 0.4, zc - 2.7, zc - 1.6, -0.55, 0.1, "trim", bev=0.1)
        # 박공: 북탑은 세모, 남탑은 활꼴
        if north:
            extrude(p, M, [(-0.4, sq_top), (W + 0.4, sq_top), (W / 2, sq_top + 3.4)], -1.35, 0.6, "trim", bev=0.1)
            extrude(p, M, [(1.6, sq_top + 0.35), (W - 1.6, sq_top + 0.35), (W / 2, sq_top + 2.75)], -1.5, -1.3, "stone")
        else:
            h2, rise = W / 2 + 0.4, 2.6
            Rr = (h2 * h2 + rise * rise) / (2 * rise)
            a0 = math.asin(h2 / Rr)
            arc = [(W / 2 + Rr * math.sin(a0 * (2 * i / 10 - 1)), sq_top - (Rr - rise) + Rr * math.cos(a0 * (2 * i / 10 - 1))) for i in range(11)]
            extrude(p, M, arc, -1.35, 0.6, "trim")
            extrude(p, M, [(W / 2 + (u - W / 2) * 0.8, sq_top + 0.3 + (v - sq_top) * 0.72) for u, v in arc], -1.5, -1.3, "stone")
        extrude(p, M, kit.circle(W / 2, sq_top + 1.2, 0.55, 10), -1.62, -1.45, "gold")
    for sx in (-1, 1):  # 네 모서리: 북탑은 앉은 조각상, 남탑은 단지
        for sy in (-1, 1):
            x, y = cx + sx * (hw + 0.1), cy + sy * (hw + 0.1)
            box(p, x - 0.9, x + 0.9, y - 0.9, y + 0.9, sq_top, sq_top + 1.3, "trim", bev=0.15)
            if north:
                statue(p, x, y, sq_top + 1.3, 3.6)
            else:
                urn(p, x, y, sq_top + 1.3, 0.8)
    # 둥근 단
    zr0 = sq_top + 2.2
    zr1 = rd_top - 3.4  # 기둥 끝
    prism(p, cx, cy, sq_top, zr0, R + 1.5, "stone", 16, r1=R + 1.2, bev=0.12)
    prism(p, cx, cy, zr0, zr0 + 0.5, R + 1.35, "trim", 16)
    prism(p, cx, cy, zr0, zr1 + 0.2, R, "stone", 16)
    for i in range(16):
        a = i * math.pi / 8
        ap = R * math.cos(math.pi / 16)
        if i % 2 == 0:  # 아치 구멍 + 덧창살
            Mt = tang(cx, cy, ap, a, 2.0)
            Wo = 2 * R * math.sin(math.pi / 16) * 0.72
            aa = arch(Wo, zr0 + 1.4, zr1 - 2.2, Wo / 2, 6, 1.0)
            extrude(p, Mt, aa, -0.04, 0.3, "dark")
            strip(p, Mt, aa, arch(Wo + 0.5, zr0 + 1.4, zr1 - 2.2, Wo / 2 + 0.25, 6, 1.0), -0.25, 0.1, "trim")
            for j in range(1, int((zr1 - 2.2 - zr0 - 1.4) / 1.1) + 1):
                lbox(p, Mt, 1.0 - Wo / 2, 1.0 + Wo / 2, zr0 + 1.4 + j * 1.1 - 0.28, zr0 + 1.4 + j * 1.1, -0.12, 0.1, "shade")
        else:  # 사이마다 둥근 기둥
            column(p, cx + (R + 0.35) * math.cos(a), cy + (R + 0.35) * math.sin(a), zr0 + 0.5, zr1, 0.55, "trim", 8)
    prism(p, cx, cy, zr1, zr1 + 0.7, R + 1.0, "trim", 16, bev=0.08)
    prism(p, cx, cy, zr1 + 0.7, zr1 + 1.5, R + 0.85, "stone", 16)
    prism(p, cx, cy, zr1 + 1.5, zr1 + 2.1, R + 1.5, "trim", 16, bev=0.12)
    zt = zr1 + 2.1
    for i in range(16):  # 꼭대기 난간
        a = i * math.pi / 8
        Lf = 2 * (R + 1.0) * math.sin(math.pi / 16)
        baluster_row(p, tang(cx, cy, (R + 1.0) * math.cos(math.pi / 16), a, Lf), 0, Lf, zt, h=rd_top - zt, w=0.0)
    if north:
        for i in range(8):
            a = math.pi / 8 + i * math.pi / 4
            x, y = cx + (R + 1.0) * math.cos(a), cy + (R + 1.0) * math.sin(a)
            prism(p, x, y, zt, rd_top + 0.2, 0.42, "trim", 8)
            ball(p, x, y, rd_top + 0.55, 0.42, "trim", 8, 4)
    prism(p, cx, cy, zt, zt + 0.5, R * 0.6, "lead", 16, r1=0.5)


def scroll(p, Mf, L, v_top, t=1.1):
    """본당 벽에서 측랑 지붕 위로 휘어 내려오는 고전식 버팀벽(오목한 소용돌이 꼴)."""
    n = 10
    A, B = [], []
    v_out = AH + 2.2
    for i in range(n + 1):
        k = i / n
        u = 0.1 + k * L
        A.append((u, v_out + (v_top - v_out) * (1 - math.sin(k * math.pi / 2)) ** 1.25))
        B.append((u, ATOP - (ATOP - AH) * k - 0.4))
    strip(p, Mf, A, B, -t / 2, t / 2, "stone")
    strip(p, Mf, A, [(u, v + 0.4) for u, v in A], -t / 2 - 0.15, t / 2 + 0.15, "trim")


def side(p, pr, s, xa, xb, bounds, wins):
    """본당·성가대의 한쪽 면 (s = +1 북, -1 남)."""
    yn, yo = s * NH, s * YO
    L = xb - xa

    def F(y):
        if s > 0:
            return wf((xa, y), (xb, y)), (lambda x: x - xa)
        return wf((xb, y), (xa, y)), (lambda x: xb - x)

    Mw, U = F(yn)
    entablature(p, Mw, 0, L, NAVE_H - 2.2, 2.2, -0.5, dent=1.2)
    lbox(p, Mw, 0, L, ATOP - 0.2, ATOP + 0.5, -0.3, 0.1, "trim", bev=0.1)
    for x in wins:
        rwin(p, Mw, U(x), 21.4, 3.6, 26.6, bars=2)
    for x in bounds:
        lbox(p, Mw, U(x) - 0.95, U(x) + 0.95, ATOP, NAVE_H - 2.2, -0.45, 0.1, "stone", bev=0.15)
    box(p, xa, xb, min(yn, yo), max(yn, yo), 0, AH, "stone")
    Mo, Uo = F(yo)
    lbox(p, Mo, 0, L, 0, 1.3, -0.4, 0.2, "shade", bev=0.15)
    entablature(p, Mo, 0, L, AH - 1.8, 1.8, -0.4, dent=1.2)
    for x in wins:
        rwin(p, Mo, Uo(x), 4.2, 3.2, 9.4, bars=2)
        lbox(p, Mo, Uo(x) - 2.3, Uo(x) + 2.3, 3.5, 4.0, -0.5, 0.1, "trim", bev=0.1)
    for x in bounds:
        u = Uo(x)
        lbox(p, Mo, u - 0.9, u + 0.9, 0, AH + 2.6, -0.6, 0.9, "stone", bev=0.2)
        lbox(p, Mo, u - 1.05, u + 1.05, AH + 2.6, AH + 3.2, -0.75, 1.05, "trim", bev=0.14)
        q = Mo @ Vector((u, AH + 3.2, 0.15))
        urn(p, q.x, q.y, q.z, 0.7)
        scroll(p, wf((x, yn), (x, yn + s)), YO - NH - 0.2, 28.4)
    extrude(pr, wf((xa, 0), (xa, 1)), [(yo + s * 0.3, AH), (yn, AH), (yn, ATOP)], 0, L, "roof")


def nave(pn, ps, pr):
    box(pn, XN0, XA, -NH, NH, AH - 1, NAVE_H, "stone")
    Mr = wf((XN0, 0), (XN0, 1))
    extrude(pr, Mr, [(-NH - 0.9, NAVE_H - 0.3), (NH + 0.9, NAVE_H - 0.3), (0, RIDGE)], 0, XA - XN0, "roof")
    box(pr, XN0, XA, -0.25, 0.25, RIDGE - 0.15, RIDGE + 0.35, "lead", bev=0.1)
    nb = [-39.6, -31.4, -23.2, -15.0]
    nw = [-43.2, -35.5, -27.3, -19.1, -10.9]
    for s, p in ((1, pn), (-1, ps)):
        side(p, pr, s, XN0, TX0, nb, nw)


def choir(p, pr):
    for s in (1, -1):
        side(p, pr, s, TX1, XA, [19.6, 27.9], [15.5, 23.8])
    # 회랑(반원) + 높은 성가대 끝(반원)
    n = 24
    prism(p, XA, 0, 0, AH, YO / math.cos(math.pi / n), "stone", n)
    prism(p, XA, 0, 0, 1.3, (YO + 0.4) / math.cos(math.pi / n), "shade", n)
    prism(p, XA, 0, AH - 0.6, AH, (YO + 0.75) / math.cos(math.pi / n), "trim", n)
    prism(p, XA, 0, AH - 1.8, AH - 1.25, (YO + 0.4) / math.cos(math.pi / n), "trim", n)
    prism(pr, XA, 0, AH, ATOP, (YO + 0.6) / math.cos(math.pi / n), "roof", n, r1=NH)
    for k in range(-5, 6):
        if abs(k) <= 1:
            continue
        rwin(p, tang(XA, 0, YO, k * 2 * math.pi / n, 4.0), 2.0, 4.2, 2.6, 9.4, bars=1)
    m = 16
    prism(p, XA, 0, AH - 1, NAVE_H, NH / math.cos(math.pi / m), "stone", m)
    prism(p, XA, 0, NAVE_H - 0.75, NAVE_H, (NH + 0.9) / math.cos(math.pi / m), "trim", m)
    prism(p, XA, 0, NAVE_H - 2.2, NAVE_H - 1.5, (NH + 0.45) / math.cos(math.pi / m), "trim", m)
    prism(p, XA, 0, ATOP - 0.2, ATOP + 0.5, (NH + 0.3) / math.cos(math.pi / m), "trim", m)
    for k in range(-3, 4):
        rwin(p, tang(XA, 0, NH, k * 2 * math.pi / m, 3.0), 1.5, 21.4, 2.0, 26.6, fw=0.26, bars=1)
    cone(pr, XA, 0, NAVE_H - 0.3, NH + 0.95, RIDGE - NAVE_H + 0.3, "roof", 16)
    ball(pr, XA, 0, RIDGE + 0.3, 0.5, "gold", 8, 4)
    # 반원을 따라 방사형 버팀벽
    for deg in (-67, -33, 33, 67):
        a = math.radians(deg)
        dx, dy = math.cos(a), math.sin(a)
        bx, by = XA + NH * dx * 0.97, NH * dy * 0.97
        scroll(p, wf((bx, by), (bx + dx, by + dy)), YO - NH - 0.2, 28.4)
        ex, ey = XA + (YO - 0.1) * dx, (YO - 0.1) * dy
        prism(p, ex, ey, 0, AH + 2.6, 1.15, "stone", 8)
        prism(p, ex, ey, AH + 2.6, AH + 3.2, 1.35, "trim", 8)
        urn(p, ex, ey, AH + 3.2, 0.7)


def transept(p, pr):
    xm = (TX0 + TX1) / 2
    W = TX1 - TX0
    box(p, TX0, TX1, -TYE, TYE, 0, NAVE_H, "stone")
    # 지붕: 끝이 우진각인 맞배
    Y = TYE + 0.5
    x0, x1 = TX0 - 0.7, TX1 + 0.7
    yr = Y - 7.5
    z = NAVE_H - 0.3
    R0, R1 = (xm, -yr, RIDGE), (xm, yr, RIDGE)
    pr.face([(x0, Y, z), (x0, -Y, z), R0, R1], "roof")
    pr.face([(x1, -Y, z), (x1, Y, z), R1, R0], "roof")
    pr.face([(x0, -Y, z), (x1, -Y, z), R0], "roof")
    pr.face([(x1, Y, z), (x0, Y, z), R1], "roof")
    box(pr, xm - 0.25, xm + 0.25, -yr, yr, RIDGE - 0.15, RIDGE + 0.35, "lead", bev=0.1)
    for s in (-1, 1):
        y = s * TYE
        M = wf((TX0, y), (TX1, y)) if s > 0 else wf((TX1, y), (TX0, y))
        cyc = y + s * 0.45  # 기둥 중심
        lbox(p, M, -0.3, W + 0.3, 0, 1.2, -0.9, 0.2, "shade", bev=0.15)
        entablature(p, M, 0, W, 13.0, 2.8, -0.95, dent=1.0)
        entablature(p, M, 0, W, 28.2, 2.8, -0.9, dent=1.0)
        lbox(p, M, 0, W, 31.0, NAVE_H, -0.3, 0.2, "stone")
        for u in (1.2, 4.0, 5.8, W - 5.8, W - 4.0, W - 1.2):
            q = M @ Vector((u, 0, -0.45))
            column(p, q.x, q.y, 1.2, 13.0, 0.75, "trim", 10)
            column(p, q.x, q.y, 15.8, 28.2, 0.65, "trim", 10)
            for k in (-1, 1):
                qq = M @ Vector((u + k * 0.78, 27.75, -0.6))
                ball(p, qq.x, qq.y, qq.z, 0.3, "gold", 8, 4)
        door(p, M, W / 2, 1.2, 3.8, 7.2)
        lbox(p, M, W / 2 - 2.4, W / 2 + 2.4, 10.2, 12.0, -0.2, 0.1, "trim", bev=0.1)
        rwin(p, M, W / 2, 18.0, 4.6, 23.4, bars=3)
        for u in (2.6, W - 2.6):  # 벽감 + 조각상
            lbox(p, M, u - 0.9, u + 0.9, 3.2, 8.2, -0.05, 0.2, "dark")
            q = M @ Vector((u, 3.2, -0.35))
            statue(p, q.x, q.y, q.z, 3.6)
            lbox(p, M, u - 1.0, u + 1.0, 2.6, 3.2, -0.8, 0.1, "trim", bev=0.1)
        # 박공
        extrude(p, M, [(-0.4, NAVE_H), (W + 0.4, NAVE_H), (W / 2, NAVE_H + 5.2)], -1.3, 0.8, "trim", bev=0.12)
        extrude(p, M, [(2.4, NAVE_H + 0.45), (W - 2.4, NAVE_H + 0.45), (W / 2, NAVE_H + 4.2)], -1.45, -1.25, "stone")
        extrude(p, M, kit.circle(W / 2, NAVE_H + 1.8, 0.8, 12), -1.58, -1.4, "gold")
        q = M @ Vector((W / 2, NAVE_H + 5.0, -0.3))
        kit.cross(p, q.x, q.y, q.z, 2.6, along="x")
        for u in (0.4, W - 0.4):
            q = M @ Vector((u, NAVE_H, -0.5))
            urn(p, q.x, q.y, q.z + 0.3, 0.75)
        # 익랑 옆벽 (측랑 바깥으로 나온 부분)
        for xw, out in ((TX0, -1), (TX1, 1)):
            a, b = (xw, s * YO), (xw, s * TYE)
            Ms = wf(a, b) if (out * s) < 0 else wf(b, a)
            Ls = TYE - YO
            lbox(p, Ms, 0, Ls, 0, 1.2, -0.4, 0.2, "shade", bev=0.15)
            entablature(p, Ms, 0, Ls, 13.0, 2.8, -0.45, dent=0)
            rwin(p, Ms, Ls / 2, 4.2, 3.0, 9.0, bars=2)
            rwin(p, Ms, Ls / 2, 18.4, 3.0, 23.6, bars=2)
        for xw, out in ((TX0, -1), (TX1, 1)):  # 위쪽 처마 띠 (본당 벽 높이에서 끝까지)
            a, b = (xw, s * NH), (xw, s * TYE)
            Ms = wf(a, b) if (out * s) < 0 else wf(b, a)
            entablature(p, Ms, 0, TYE - NH, NAVE_H - 2.2, 2.2, -0.5, dent=1.2)


def lady_chapel(p):
    cx, r, n = 51.0, 7.4, 16
    c = math.cos(math.pi / n)
    H = 19.0
    prism(p, cx, 0, 0, H, r / c, "stone", n)
    prism(p, cx, 0, 0, 1.3, (r + 0.4) / c, "shade", n)
    prism(p, cx, 0, H - 0.7, H, (r + 0.7) / c, "trim", n, bev=0.1)
    prism(p, cx, 0, H - 2.0, H - 1.4, (r + 0.35) / c, "trim", n)
    for k in range(-5, 6):
        a = k * 2 * math.pi / n
        if abs(k) <= 4 and k != 0:
            rwin(p, tang(cx, 0, r, a, 2.8), 1.4, 5.0, 1.9, 11.6, fw=0.26, bars=1)
        a2 = a + math.pi / n  # 모서리 붙임기둥
        prism(p, cx + (r / c) * math.cos(a2), (r / c) * math.sin(a2), 1.3, H - 2.0, 0.5, "trim", 8)
    prism(p, cx, 0, H, H + 2.0, (r - 0.9) / c, "stone", n)
    prism(p, cx, 0, H + 1.6, H + 2.1, (r - 0.6) / c, "trim", n)
    prev = None
    for k in range(7):  # 돔
        a = k / 6 * math.radians(78)
        rr, z = (r - 0.8) * math.cos(a) / c, H + 2.1 + 6.4 * math.sin(a)
        if prev:
            prism(p, cx, 0, prev[1], z, prev[0], "roof", n, r1=rr)
        prev = (rr, z)
    zl = prev[1]
    prism(p, cx, 0, zl - 0.3, zl + 2.2, 1.25, "trim", 8)
    for i in range(8):
        a = i * math.pi / 4
        extrude(p, tang(cx, 0, 1.25 * math.cos(math.pi / 8), a, 1.0), arch(0.5, zl + 0.3, zl + 1.4, 0.25, 4, 0.5), -0.05, 0.1, "dark")
    prism(p, cx, 0, zl + 2.2, zl + 2.5, 1.6, "trim", 8)
    cone(p, cx, 0, zl + 2.5, 1.45, 1.8, "lead")
    ball(p, cx, 0, zl + 4.4, 0.4, "gold", 8, 4)
    # 동쪽 끝의 내민 둥근 벽감 (받침 위에 뜬 반원통)
    nx = cx + r - 0.3
    prism(p, nx, 0, 2.2, 5.6, 0.5, "trim", 12, r1=2.9)
    prism(p, nx, 0, 5.6, 14.6, 2.7, "stone", 12)
    prism(p, nx, 0, 5.6, 6.1, 2.95, "trim", 12)
    prism(p, nx, 0, 14.0, 14.6, 3.0, "trim", 12)
    rwin(p, tang(nx, 0, 2.7 * math.cos(math.pi / 12), 0, 1.6), 0.8, 7.4, 1.0, 11.2, fw=0.2, bars=0)
    prev = None
    for k in range(5):
        a = k / 4 * math.radians(80)
        rr, z = 2.85 * math.cos(a), 14.6 + 2.6 * math.sin(a)
        if prev:
            prism(p, nx, 0, prev[1], z, prev[0], "lead", 12, r1=rr)
        prev = (rr, z)
    ball(p, nx, 0, prev[1] + 0.3, 0.4, "gold", 8, 4)


def main():
    kit.reset_scene()
    names = ("Colonnade", "TowerN", "TowerS", "NaveN", "NaveS", "Transept", "Choir", "LadyChapel", "Roofs")
    parts = {n: Part(n) for n in names}
    colonnade(parts["Colonnade"])
    tower(parts["TowerN"], 1, 55.0, 73.0, 5.0, True)
    tower(parts["TowerS"], -1, 53.0, 68.0, 4.6, False)
    nave(parts["NaveN"], parts["NaveS"], parts["Roofs"])
    transept(parts["Transept"], parts["Roofs"])
    choir(parts["Choir"], parts["Roofs"])
    lady_chapel(parts["LadyChapel"])
    c, sn = math.cos(SKEW), math.sin(SKEW)
    for part in parts.values():  # 축 기울기만큼 전체를 돌림
        for v in part.verts:
            v.x, v.y = v.x * c - v.y * sn, v.x * sn + v.y * c + YOFF
    kit.finish(parts, ID, views={"close": ((-118, -42, 30), (-56, -2, 26), 40), "east": ((98, -40, 34), (36, 0, 14), 40)})


main()
