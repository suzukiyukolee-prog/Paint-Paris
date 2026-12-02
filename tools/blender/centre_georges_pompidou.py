"""
퐁피두 센터 (슬롯 id: Centre_Georges_Pompidou) 를 코드로 짓기.
실행:  python tools/blender/centre_georges_pompidou.py [--render 폴더] [--views front,back,esc,pipes] [--nobake]

배치(슬롯 좌표): 건물은 Y 방향으로 길다(북쪽이 -Y). 광장 쪽 서쪽 정면(유리 통 에스컬레이터)이 +X,
색색 배관이 달린 동쪽 뒷면(르나르 거리)이 -X 를 봄. 단위 m.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, ball, box, extrude, lbox, prism, strip, wf
from mathutils import Matrix, Vector

ID = "Centre_Georges_Pompidou"

FL = 7.0  # 층 높이
NF = 6
H = FL * NF  # 42
NB = 13  # 긴 변 칸 수
BAY = 12.6
Y0 = -NB * BAY / 2  # -81.9
XCE, XCW = -25.0, 20.2  # 큰 기둥 줄 (동, 서)
XE, XW = -32.3, 27.4  # 바깥 가새 면 (동, 서)
GE, GW = -24.0, 19.2  # 유리벽
GY = 78.6  # 유리 끝벽 (±)
XT, TR = 30.2, 1.9  # 에스컬레이터 통의 중심 x, 반지름


def rod(p, a, b, r0, col, r1=None, n=6):
    """두 점 사이 둥근 막대 (끝 반지름을 다르게 줄 수 있음)."""
    a, b = Vector(a), Vector(b)
    r1 = r0 if r1 is None else r1
    d = (b - a).normalized()
    e1 = d.cross(Vector((0, 0, 1)))
    if e1.length < 1e-4:
        e1 = Vector((1, 0, 0))
    e1.normalize()
    e2 = d.cross(e1)
    lo = [a + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r0 for i in range(n)]
    hi = [b + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r1 for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        p.face([lo[i], lo[j], hi[j], hi[i]], col)
    p.face(hi, col)
    p.face(reversed(lo), col)


def body(p):
    """유리 상자 + 층 띠 + 창살 + 큰 기둥."""
    box(p, GE, GW, -GY, GY, 0, H, "curtain")
    walls = [(wf((GE, GY), (GE, -GY)), 2 * GY), (wf((GW, -GY), (GW, GY)), 2 * GY), (wf((GE, -GY), (GW, -GY)), GW - GE), (wf((GW, GY), (GE, GY)), GW - GE)]
    for M, L in walls:
        for k in range(NF + 1):
            z = k * FL
            lbox(p, M, 0, L, max(0, z - 0.45), min(H + 0.3, z + 0.45), -0.3, 0.2, "white", bev=0.1)
        n = int(round(L / 3.15))
        for i in range(n + 1):
            u = i * L / n
            big = i % 4 == 0
            lbox(p, M, u - (0.2 if big else 0.09), u + (0.2 if big else 0.09), 0, H, -0.22 if big else -0.14, 0.2, "white")
        for k in range(NF):  # 층 가운데 가로 창살
            lbox(p, M, 0, L, k * FL + 3.5, k * FL + 3.64, -0.1, 0.2, "white")
    # 광장 쪽 출입구 (분홍 문 + 흰 차양)
    Mw = walls[1][0]
    for uc in (GY - 10, GY + 10):
        lbox(p, Mw, uc - 3.2, uc + 3.2, 0, 4.2, -0.3, 0.2, "pink", bev=0.1)
        lbox(p, Mw, uc - 0.07, uc + 0.07, 0, 4.2, -0.36, 0.2, "dark")
        lbox(p, Mw, uc - 4.0, uc + 4.0, 4.3, 4.8, -3.0, 0.2, "red", bev=0.12)
    # 큰 기둥 (둥근 흰 관)
    for k in range(NB + 1):
        y = Y0 + k * BAY
        for x in (XCE, XCW):
            prism(p, x, y, 0, H + 1.2, 0.62, "white", 10)
            prism(p, x, y, 0, 0.7, 0.95, "white", 10, bev=0.1)


def frame(p, xo, xc, s):
    """한쪽 긴 면의 바깥 뼈대: 게르베레트(팔 보), 세로·가로 당김대, X 가새. s = 바깥 방향(±1)."""
    for k in range(NB + 1):
        y = Y0 + k * BAY
        M = wf((xc, y), (xc + s, y))  # u = 바깥, w = 벽 따라
        L = abs(xo - xc)
        for f in range(1, NF + 1):
            z = f * FL
            extrude(p, M, [(-1.5, z - 0.45), (0, z - 1.05), (L, z - 0.22), (L, z + 0.26), (0, z + 0.95), (-1.5, z + 0.45)], -0.28, 0.28, "white")
            ball(p, xc, y, z, 0.9, "white", 6, 3)
        rod(p, (xo, y, 0), (xo, y, H + 0.4), 0.2, "white", n=6)
        ball(p, xo, y, H + 0.5, 0.36, "white", 6, 3)
    for f in range(0, NF + 1):
        z = max(0.25, f * FL)
        rod(p, (xo, Y0, z), (xo, -Y0, z), 0.2, "white", n=6)
    for k in range(NB):
        ya, yb = Y0 + k * BAY, Y0 + (k + 1) * BAY
        for f in range(NF):
            z0, z1 = max(0.25, f * FL), (f + 1) * FL
            rod(p, (xo, ya, z0), (xo, yb, z1), 0.13, "white", n=4)
            rod(p, (xo, ya, z1), (xo, yb, z0), 0.13, "white", n=4)


def ends(p):
    """양 끝 면: 층마다 깊은 트러스(위·아래 줄 + 지그재그) 와 그 사이 X 가새."""
    for ye in (Y0, -Y0):
        n = 8
        dx = (XCW - XCE) / n
        for f in range(1, NF + 1):
            zt, zb = f * FL + 0.1, f * FL - 2.7
            rod(p, (XCE, ye, zt), (XCW, ye, zt), 0.3, "white", n=8)
            rod(p, (XCE, ye, zb), (XCW, ye, zb), 0.26, "white", n=8)
            for i in range(n):
                xa, xb = XCE + i * dx, XCE + (i + 1) * dx
                za, zb2 = (zb, zt) if i % 2 == 0 else (zt, zb)
                rod(p, (xa, ye, za), (xb, ye, zb2), 0.17, "white", n=6)
            # 아래층 트러스와의 사이를 큰 X 로
            z0 = (f - 1) * FL + 0.1 if f > 1 else 0.2
            for i in range(3):
                xa, xb = XCE + i * (XCW - XCE) / 3, XCE + (i + 1) * (XCW - XCE) / 3
                rod(p, (xa, ye, z0), (xb, ye, zb), 0.12, "white", n=4)
                rod(p, (xa, ye, zb), (xb, ye, z0), 0.12, "white", n=4)
                if i:
                    rod(p, (xa, ye, z0), (xa, ye, zb), 0.16, "white", n=6)
        # 끝 면의 바깥 모서리까지 이어지는 층 보
        for f in range(1, NF + 1):
            rod(p, (XE, ye, f * FL), (XCE, ye, f * FL), 0.2, "white", n=6)
            rod(p, (XCW, ye, f * FL), (XW, ye, f * FL), 0.2, "white", n=6)
        # 끝 면에서 유리벽까지: 층마다 난간 달린 발코니
        s = 1 if ye > 0 else -1
        for f in range(1, NF):
            box(p, GE, GW, min(ye, s * GY), max(ye, s * GY), f * FL - 0.2, f * FL + 0.1, "white")


def tube_frame(a, b):
    """통 좌표: u = +X(옆), v = 통의 위쪽, w = 진행 반대 방향. a, b 는 (y, z)."""
    d = Vector((0, b[0] - a[0], b[1] - a[1])).normalized()
    n = Vector((0, -d.z, d.y))
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2] = (1, 0, 0)[i], n[i], -d[i]
    M.translation = Vector((XT, a[0], a[1]))
    return M, math.dist(a, b)


def half(r, n=8, v0=0.0):
    return [(r * math.cos(math.pi * i / n), v0 + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def escalator(p):
    """서쪽 정면을 비스듬히 타고 오르는 유리 통 에스컬레이터 (북쪽 아래 → 남쪽 위)."""
    zc = 2.3  # 층 바닥에서 통 중심까지
    path = [(-67.0, zc)]
    y = -58.6
    for k in range(5):
        path.append((y, k * FL + zc))
        path.append((y + 13.0, (k + 1) * FL + zc))
        y += 21.4
    path.append((77.0, 5 * FL + zc))
    for a, b in zip(path, path[1:]):
        M, L = tube_frame(a, b)
        slope = abs(b[1] - a[1]) > 0.1
        extrude(p, M, half(TR, 8), -L - 0.25, 0.25, "curtain")
        lbox(p, M, -TR - 0.12, TR + 0.12, -0.75, 0.05, -L - 0.3, 0.3, "red", bev=0.15)
        for s in (-1, 1):
            lbox(p, M, s * (TR + 0.05) - 0.14, s * (TR + 0.05) + 0.14, -0.05, 0.3, -L - 0.3, 0.3, "white")
        lbox(p, M, -0.12, 0.12, TR - 0.08, TR + 0.16, -L - 0.3, 0.3, "white")
        n = max(2, int(round(L / 2.7)))
        for i in range(n + 1):  # 흰 테(고리)
            w = -i * L / n
            big = i in (0, n)
            t = 0.26 if big else 0.13
            strip(p, M, half(TR - 0.05, 8), half(TR + (0.34 if big else 0.2), 8), w - t, w + t, "white")
        if not slope:  # 층 참: 건물로 건너가는 다리 + 매다는 팔
            for yy in (a[0] + 1.5, b[0] - 1.5) if b[0] - a[0] < 12 else [a[0] + 2 + i * (b[0] - a[0] - 4) / 3 for i in range(4)]:
                z = a[1] - zc
                box(p, GW, XT, yy - 1.1, yy + 1.1, z - 0.25, z + 0.1, "white", bev=0.08)
                for dy in (-1.1, 1.1):
                    rod(p, (GW, yy + dy, z + 1.2), (XT - TR, yy + dy, z + 1.2), 0.07, "white", n=4)
        else:  # 비탈: 바깥 뼈대에서 받치는 팔
            for t in (0.25, 0.75):
                yy, zz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                rod(p, (XW, yy, zz - 0.4), (XT, yy, zz - 0.6), 0.18, "white", n=6)
                rod(p, (XW, yy, zz + 2.6), (XT, yy, zz + TR), 0.1, "white", n=4)
    for y, z in path[1:-1]:
        ball(p, XT + TR * 0.0, y, z - 0.3, 0.1, "white", 4, 2)
    for y, z in (path[0], path[-1]):  # 통의 양 끝 마개
        Me = wf((XT - 2, y), (XT + 2, y)) if y > 0 else wf((XT + 2, y), (XT - 2, y))
        extrude(p, Me, half(TR + 0.3, 8, z) if True else [], -0.3, 0.3, "white")
        for i in range(len(half(TR, 8))):
            pass
    # 1층 승강장 상자 (윤곽의 돌출부)
    box(p, XW - 0.4, 32.4, -68.0, -56.4, 0, 1.6, "white", bev=0.15)
    box(p, XW, 32.0, -67.6, -62.0, 1.6, 4.4, "curtain")
    box(p, XW - 0.3, 32.3, -67.9, -61.7, 4.4, 4.9, "red", bev=0.15)
    for x in (XW + 0.2, 31.9):
        for yy in (-67.6, -62.0):
            prism(p, x, yy, 1.6, 4.4, 0.2, "white", 6)
    # 층마다 서쪽 복도(난간 달린 흰 갑판)
    for f in range(1, NF):
        z = f * FL
        box(p, XW - 2.6, XW - 0.2, Y0 + 1, -Y0 - 1, z - 0.22, z + 0.08, "white")
        rod(p, (XW - 0.3, Y0, z + 1.25), (XW - 0.3, -Y0, z + 1.25), 0.09, "white", n=4)
        rod(p, (XW - 0.3, Y0, z + 0.65), (XW - 0.3, -Y0, z + 0.65), 0.06, "white", n=4)


def collar(p, x, y, z, r, col):
    prism(p, x, y, z - 0.28, z + 0.28, r + 0.22, col, 8)


def vpipe(p, x, y, r, col, z0=0.0, z1=H + 2.5, over=True, n=8):
    """세로 배관: 층마다 이음 테, 위에서 지붕으로 꺾임."""
    prism(p, x, y, z0, z1, r, col, n)
    for f in range(1, NF + 1):
        if z0 < f * FL - 2.2 < z1 and (r > 0.8 or f % 2 == 0):
            collar(p, x, y, f * FL - 2.2, r, col)
    if over:
        ball(p, x, y, z1, r * 1.04, col, n, 4)
        rod(p, (x, y, z1), (GE + 3.5, y, z1), r, col, n=n)
        prism(p, GE + 3.5, y, H, z1, r * 1.0, col, n)
        ball(p, GE + 3.5, y, z1, r * 1.04, col, n, 3)
    else:
        prism(p, x, y, z1, z1 + 0.4, r * 1.25, col, n)


def funnel(p, x, y, z0, h, r, ang, col="white", inner="blue"):
    """환기 깔때기: 세로 관이 위에서 꺾여 나팔처럼 벌어짐."""
    prism(p, x, y, z0, z0 + h, r, col, 12)
    prism(p, x, y, z0, z0 + 0.5, r * 1.3, col, 12, bev=0.1)
    ball(p, x, y, z0 + h, r * 1.03, col, 12, 5)
    c, s = math.cos(ang), math.sin(ang)
    a = (x, y, z0 + h)
    b = (x + c * r * 1.6, y + s * r * 1.6, z0 + h + r * 0.35)
    e = (x + c * r * 3.0, y + s * r * 3.0, z0 + h + r * 0.75)
    rod(p, a, b, r, col, n=12)
    rod(p, b, e, r, col, r1=r * 1.75, n=12)
    rod(p, (e[0] - c * 0.25, e[1] - s * 0.25, e[2] - 0.06), (e[0] + c * 0.04, e[1] + s * 0.04, e[2] + 0.01), r * 1.5, inner, r1=r * 1.6, n=12)


def pipes(pa, pb):
    """동쪽 면의 색 배관: 파랑(공기), 초록(물), 노랑(전기), 빨강(승강기)."""
    xp = (XCE + XE) / 2 - 0.2  # 배관 중심 줄
    seq = "ACABACBACABCA"
    for k in range(NB):
        p = pa if k < 7 else pb
        y = Y0 + k * BAY
        kind = seq[k]
        if kind == "A":
            vpipe(p, xp, y + 3.0, 1.35, "blue")
            vpipe(p, xp, y + 9.6, 1.35, "blue")
            vpipe(p, xp - 1.2, y + 5.7, 0.5, "green", z1=H - 1.0 - (k % 3) * FL, over=False, n=8)
            vpipe(p, xp - 1.2, y + 7.0, 0.5, "green", z1=H + 1.0, over=False, n=8)
            box(p, xp + 0.6, xp + 1.7, y + 5.8, y + 6.9, 0, H - 3.0, "gold", bev=0.15)
            box(p, xp + 0.4, xp + 1.9, y + 5.6, y + 7.1, H - 3.0, H - 1.2, "gold", bev=0.2)
        elif kind == "C":
            for dy in (2.4, 6.3, 10.2):
                vpipe(p, xp + 0.4, y + dy, 1.15, "blue")
            for dy in (4.35, 8.25):
                vpipe(p, xp - 1.6, y + dy, 0.42, "gold", z1=H + 0.6, over=False, n=8)
            vpipe(p, xp - 2.6, y + 6.3, 0.5, "green", z1=H - 8.0, over=False, n=8)
        else:  # B: 빨간 승강기 틀과 승강기 칸
            for dy in (2.6, 10.0):
                box(p, xp - 1.6, xp + 1.6, y + dy - 1.5, y + dy + 1.5, H, H + 3.4, "red", bev=0.3)  # 권상기 집
                for sx in (-1.3, 1.3):
                    for sy in (-1.3, 1.3):
                        box(p, xp + sx - 0.16, xp + sx + 0.16, y + dy + sy - 0.16, y + dy + sy + 0.16, 0, H, "red")
                for f in range(1, NF + 1):
                    box(p, xp - 1.5, xp + 1.5, y + dy - 1.5, y + dy + 1.5, f * FL - 0.2, f * FL + 0.1, "red")
                zc = (9.0 if dy < 5 else 24.0) + (k % 4) * 3.5
                box(p, xp - 1.25, xp + 1.25, y + dy - 1.25, y + dy + 1.25, zc, zc + 3.6, "red", bev=0.25)
                box(p, xp - 1.35, xp - 1.1, y + dy - 0.8, y + dy + 0.8, zc + 1.0, zc + 2.8, "curtain")
            vpipe(p, xp, y + 6.3, 1.2, "blue")
            vpipe(p, xp - 2.0, y + 6.3, 0.45, "green", z1=H + 1.2, over=False, n=8)
        # 1층: 파란 공기 흡입 상자
        if kind != "B":
            box(p, xp - 2.4, GE - 0.2, y + 1.2, y + 11.4, 0, 3.2, "blue", bev=0.3)
            for i in range(4):
                box(p, xp - 2.5, xp - 2.2, y + 2.0 + i * 2.4, y + 3.6 + i * 2.4, 0.8, 2.6, "white")
    # 층마다 동쪽 점검 통로 (얇은 흰 갑판)
    for f in range(1, NF):
        z = f * FL
        box(pb, XE + 0.5, XE + 1.7, Y0, -Y0, z - 0.15, z + 0.05, "white")
        rod(pb, (XE + 0.5, Y0, z + 1.1), (XE + 0.5, -Y0, z + 1.1), 0.07, "white", n=4)


def roof(p):
    box(p, GE - 0.3, GW + 0.3, -GY - 0.3, GY + 0.3, H, H + 0.5, "white", bev=0.15)
    # 지붕 트러스의 윗줄 (기둥 줄마다)
    for k in range(NB + 1):
        y = Y0 + k * BAY
        rod(p, (XCE, y, H + 1.0), (XCW, y, H + 1.0), 0.3, "white", n=6)
    # 파란 냉각 설비 상자, 흰 틀
    for i, (yc, L) in enumerate(((-56, 18), (-20, 22), (22, 20), (56, 16))):
        x0, x1 = -8.0 + (i % 2) * 3, 10.0 + (i % 2) * 3
        box(p, x0, x1, yc - L / 2, yc + L / 2, H + 0.5, H + 5.2, "blue", bev=0.5)
        for j in range(int(L / 4)):
            prism(p, (x0 + x1) / 2, yc - L / 2 + 2.4 + j * 4, H + 5.2, H + 6.0, 1.5, "white", 10, bev=0.1)
            prism(p, (x0 + x1) / 2, yc - L / 2 + 2.4 + j * 4, H + 5.9, H + 6.1, 1.2, "dark", 10)
        for xx in (x0 - 0.1, x1 + 0.1):
            for j in range(int(L / 3)):
                box(p, xx - 0.12, xx + 0.12, yc - L / 2 + 1.0 + j * 3, yc - L / 2 + 2.6 + j * 3, H + 1.6, H + 4.2, "white")
    # 길게 누운 관: 파랑, 초록, 노랑
    rod(p, (-14.5, -70, H + 2.2), (-14.5, 70, H + 2.2), 1.3, "blue", n=10)
    for yy in range(-70, 71, 14):
        rod(p, (-14.5, yy - 0.3, H + 2.2), (-14.5, yy + 0.3, H + 2.2), 1.55, "blue", n=10)
        box(p, -15.6, -13.4, yy - 0.25, yy + 0.25, H + 0.4, H + 1.6, "white")
    rod(p, (15.5, -74, H + 1.3), (15.5, 40, H + 1.3), 0.55, "green", n=8)
    rod(p, (17.0, -40, H + 1.2), (17.0, 74, H + 1.2), 0.5, "gold", n=8)
    box(p, 12.5, 17.5, 48, 60, H + 0.5, H + 3.6, "red", bev=0.4)
    box(p, -6, 2, -76, -70, H + 0.5, H + 3.2, "gold", bev=0.4)
    # 흰 환기 깔때기들
    for x, y, a in ((13.5, -70, 0.3), (13.5, -63, 0.0), (13.5, -56, -0.3), (-5, 72.5, 1.2), (2, 72.5, 1.57), (9, 72.5, 1.9), (14, 8, 0.0), (14, 15, 0.0)):
        funnel(p, x, y, H + 0.5, 3.4, 1.25, a)


def main():
    kit.reset_scene()
    names = ("Body", "FrameWest", "FrameEast", "Ends", "Escalator", "PipesNorth", "PipesSouth", "Roof")
    P = {n: Part(n) for n in names}
    body(P["Body"])
    frame(P["FrameWest"], XW, XCW, 1)
    frame(P["FrameEast"], XE, XCE, -1)
    ends(P["Ends"])
    escalator(P["Escalator"])
    pipes(P["PipesNorth"], P["PipesSouth"])
    roof(P["Roof"])
    # 광장 바닥의 큰 흰 깔때기 둘 (서쪽 정면 남쪽 끝, 윤곽 안)
    for y, a in ((66.0, 0.5), (73.0, 0.9)):
        funnel(P["Escalator"], XW + 2.2, y, 0, 4.2, 1.2, a)
    views = {
        "esc": ((95, -120, 38), (26, -30, 18), 40),
        "pipes": ((-85, -75, 26), (-28, -20, 18), 40),
        "westfull": ((200, -60, 70), (0, 0, 18), 40),
    }
    if os.environ.get("PP_GROUND"):  # 확인용 렌더에서만: 흰 뼈대가 보이도록 어두운 바닥
        P["Ground"] = Part("Ground")
        box(P["Ground"], -260, 260, -260, 260, -0.4, -0.1, "roof")
    kit.finish(P, ID, views=views)


main()
