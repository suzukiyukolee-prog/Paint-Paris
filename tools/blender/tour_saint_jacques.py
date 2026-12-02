"""
생자크 탑 (슬롯 id: Tour_Saint_Jacques) 을 코드로 짓기.
실행:  python tools/blender/tour_saint_jacques.py [--render 폴더] [--views front,back,close] [--nobake]

배치: 슬롯 가운데가 원점. 네모난 플랑부아양 고딕 종탑(난간까지 약 49 m, 계단탑 위 성 야고보 상까지 약 56 m).
+X 면이 서쪽 정면(리볼리 길 서쪽·샤틀레 쪽), 팔각 계단탑과 성 야고보 상은 북서 모서리(+X, -Y).
아래층은 네 면이 모두 뚫린 큰 아치(가운데에 파스칼 상), 그 위로 막힌 창 층, 유리창 층, 덧창살 종루 층.

주의: kit 의 둥글림(bev)은 깎인 면을 돌색으로 칠하므로 돌 계열(stone/trim/shade) 조각에만 bev 를 씀.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
import kit_data
from kit import Part, arch, arch_top, ball, box, column, cone, extrude, lbox, pinnacle, prism, ring, strip, wf, window

ID = "Tour_Saint_Jacques"
S = kit_data.slot(ID)
HX, HY = S["w"] / 2, S["d"] / 2
P = 1.35  # 아래층 버팀벽이 튀어나온 길이
BX, BY = HX - P - 0.16, HY - P - 0.16
C = [(BX, BY), (BX, -BY), (-BX, -BY), (-BX, BY)]  # 시계 방향 (wf 로 걸으면 바깥이 왼쪽)
Z1, Z2, Z3, Z4 = 11.5, 22.0, 31.5, 46.5  # 층 사이 띠 높이
PIER = 2.5
BW = 2.0  # 버팀벽 폭
TUR = 1  # 계단탑이 붙는 모서리 번호 (+X, -Y)


def faces():
    for i in range(4):
        a, b = C[i], C[(i + 1) % 4]
        yield i, wf(a, b), math.dist(a, b)


def world(M, u, v, w):
    q = M @ kit.Vector((u, v, w))
    return q.x, q.y, q.z


def statue(p, x, y, z, h, col="trim", n=8):
    """서 있는 사람 모양: 긴 옷 + 어깨 + 머리."""
    prism(p, x, y, z, z + h * 0.62, h * 0.2, col, n, r1=h * 0.13)
    prism(p, x, y, z + h * 0.62, z + h * 0.78, h * 0.17, col, n, r1=h * 0.1)
    ball(p, x, y, z + h * 0.88, h * 0.12, col, 8, 4)


def gable(p, M, uc, v0, half, vt, w0=-0.4, crockets=3, col="trim"):
    """아치 위 뾰족 박공(두 갈래 띠) + 잎 장식 구슬 + 꼭대기 작은 첨탑."""
    for s in (-1, 1):
        x0 = uc + s * half
        extrude(p, M, [(x0, v0), (x0 - s * 0.4, v0), (uc, vt - 0.5), (uc, vt)], w0, 0.0, col)
        for k in range(1, crockets + 1):
            t = k / (crockets + 1)
            x, y, z = world(M, x0 + (uc - x0) * t + s * 0.1, v0 + (vt - v0) * t + 0.1, w0 + 0.12)
            ball(p, x, y, z, 0.17, col, 6, 3)
    x, y, z = world(M, uc, vt - 0.25, w0 + 0.2)
    pinnacle(p, x, y, z, 0.4, 0.35, 1.0)


def buttress_stage(p, M, u0, v0, v1, proj, deco=True):
    """버팀벽 한 단: 몸통 + 위쪽 물매 띠 + 앞면의 막힌 아치 장식 + 단 위의 작은 첨탑."""
    lbox(p, M, u0, u0 + BW, v0, v1, -proj, 0.3, "stone", bev=0.14)
    lbox(p, M, u0 - 0.1, u0 + BW + 0.1, v1 - 0.45, v1, -proj - 0.14, 0.3, "trim", bev=0.1)
    if deco:
        uc = u0 + BW / 2
        Mo = M @ kit.Matrix.Translation((0, 0, -proj))
        a_in = arch(0.9, v0 + 1.2, v1 - 2.6, uc=uc, n=4)
        strip(p, Mo, a_in, arch(1.3, v0 + 1.2, v1 - 2.6, 1.1, uc=uc, n=4), -0.12, 0.05, "trim")
        extrude(p, Mo, a_in, -0.04, 0.05, "shade")


def base(p):
    """아래층: 모서리 기둥 넷 + 네 면의 큰 뚫린 아치 + 천장 + 가운데 파스칼 상."""
    box(p, -BX - 0.25, BX + 0.25, -BY - 0.25, BY + 0.25, 0, 0.35, "shade", bev=0.1)  # 바닥판
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * BX, sx * (BX - PIER)))
            y0, y1 = sorted((sy * BY, sy * (BY - PIER)))
            box(p, x0, x1, y0, y1, 0, Z1, "stone", bev=0.2)
            box(p, x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, 0, 1.1, "shade", bev=0.15)
    box(p, -BX + 0.3, BX - 0.3, -BY + 0.3, BY - 0.3, 10.6, Z1, "stone")  # 천장
    hs = 5.2
    for i, M, L in faces():
        W = L - 2 * PIER
        uc = L / 2
        top = arch_top(W, hs)
        a = arch(W, 0, hs, uc=uc, jamb=False)
        strip(p, M, a, [(x, Z1) for x, _ in a], 0, 1.3, "stone")  # 아치 위 벽
        mid = arch(W - 0.6, 0.35, hs, W - 0.3, uc=uc)
        inner = arch(W - 1.2, 0.35, hs, W - 0.6, uc=uc)
        strip(p, M, mid, arch(W, 0.35, hs, uc=uc), -0.3, 0.5, "trim")
        strip(p, M, inner, mid, 0.1, 0.8, "trim")
        for s in (-1, 1):  # 아치 양옆 둥근 붙임기둥
            x, y, _ = world(M, uc + s * (W / 2 - 0.3), 0, -0.05)
            column(p, x, y, 0.35, hs, 0.22)
        gable(p, M, uc, hs + 0.3 * W, W / 2 + 0.3, Z1 - 0.3, crockets=3)
        ring(p, M, uc, top + 0.75, 0.3, 0.52, -0.3, 0.02, "gold", 10)
        lbox(p, M, 0, L, Z1 - 0.5, Z1, -0.4, 0.2, "trim", bev=0.12)
        for u0 in (0.1, L - 0.1 - BW):
            buttress_stage(p, M, u0, 0, Z1, P - 0.02, deco=False)
            lbox(p, M, u0 - 0.12, u0 + BW + 0.12, 0, 1.3, -P, 0.3, "shade", bev=0.15)
            lbox(p, M, u0 - 0.08, u0 + BW + 0.08, 6.6, 7.05, -P + 0.02, 0.3, "trim", bev=0.1)
            uc2 = u0 + BW / 2
            Mo = M @ kit.Matrix.Translation((0, 0, -P + 0.02))
            for v0, v1 in ((1.9, 5.0), (7.5, 9.6)):  # 버팀벽 앞면의 막힌 아치 둘
                a_in = arch(0.9, v0, v1, uc=uc2, n=4)
                strip(p, Mo, a_in, arch(1.3, v0, v1, 1.1, uc=uc2, n=4), -0.1, 0.05, "trim")
                extrude(p, Mo, a_in, -0.03, 0.05, "shade")
    # 파스칼 상 (흰 대리석) 과 받침
    prism(p, 0, 0, 0.35, 1.0, 1.25, "shade", 8, r1=1.1)
    prism(p, 0, 0, 1.0, 2.6, 0.85, "trim", 8)
    prism(p, 0, 0, 2.6, 2.9, 1.0, "trim", 8)
    statue(p, 0, 0, 2.9, 3.4, "white")


def level(p, lo, hi, proj, kind):
    """가운데 층: 몸통 + 굵은 모서리 버팀벽 + 면 가운데의 좁고 긴 첨두창 한 쌍 (kind: plain / glass / belfry)."""
    box(p, -BX + 0.05, BX - 0.05, -BY + 0.05, BY - 0.05, lo - 0.2, hi, "stone", bev=0.2)  # 유리판이 묻히지 않게 살짝 안으로
    for i, M, L in faces():
        uc = L / 2
        f0, f1 = BW + 0.12, L - BW - 0.12  # 버팀벽 사이 벽면
        if kind == "plain":  # 거의 민벽: 작은 창 하나 + 고리 난간 발코니, 아래에는 아치 위 난간
            window(p, M, uc, lo + 5.6, 1.3, lo + 7.4, fw=0.24, tracery=False)
            lbox(p, M, uc - 1.25, uc + 1.25, lo + 4.2, lo + 4.5, -0.75, 0.1, "trim", bev=0.08)
            lbox(p, M, uc - 1.25, uc + 1.25, lo + 5.35, lo + 5.6, -0.75, -0.45, "trim", bev=0.07)
            for k in (-1, 0, 1):
                ring(p, M, uc + k * 0.8, lo + 4.93, 0.24, 0.42, -0.72, -0.5, "trim", 10)
            lbox(p, M, f0, f1, lo + 1.45, lo + 1.72, -0.5, -0.2, "trim", bev=0.07)
            n = int((f1 - f0) / 0.95)
            for k in range(n):
                ring(p, M, f0 + (k + 0.5) * (f1 - f0) / n, lo + 0.98, 0.26, 0.46, -0.46, -0.24, "trim", 10)
            for s in (-1, 1):  # 좁은 화살 구멍
                lbox(p, M, uc + s * 1.9 - 0.14, uc + s * 1.9 + 0.14, lo + 2.6, lo + 4.0, -0.04, 0.2, "dark")
        else:
            W = 1.35
            v0 = lo + 1.5
            hs = hi - (5.4 if kind == "belfry" else 3.6)
            for s in (-1, 1):
                ucw = uc + s * (W / 2 + 0.38)
                window(p, M, ucw, v0, W, hs, fw=0.24, tracery=False, sill=False)
                k = 0
                while v0 + 1.7 + k * 1.9 < hs:  # 창을 가로지르는 돌 띠와 동그란 장식
                    lbox(p, M, ucw - W / 2, ucw + W / 2, v0 + 1.6 + k * 1.9, v0 + 1.78 + k * 1.9, -0.14, 0.1, "trim")
                    ring(p, M, ucw, v0 + 0.75 + k * 1.9, 0.2, 0.36, -0.12, 0.1, "trim", 8)
                    k += 1
                gable(p, M, ucw, hs + 0.5 * W, W / 2 + 0.3, arch_top(W, hs) + 1.7, w0=-0.34, crockets=2)
            lbox(p, M, uc - W - 0.9, uc + W + 0.9, v0 - 0.4, v0, -0.5, 0.15, "trim", bev=0.1)
            for s in (-1, 0, 1):  # 창 사이·양옆의 가는 둥근 기둥
                x, y, _ = world(M, uc + s * (W + 0.72), 0, -0.2)
                column(p, x, y, v0, hs + 0.3, 0.17)
            if kind == "belfry":  # 창 위의 화려한 띠: 막힌 작은 아치 줄 + 고리 줄
                top = arch_top(W, hs)
                n = int((f1 - f0) / 0.8)
                for k in range(n):
                    u = f0 + (k + 0.5) * (f1 - f0) / n
                    if abs(u - uc) > W + 0.9:
                        strip(p, M, arch(0.36, hs - 1.5, hs + 1.2, uc=u, n=3), arch(0.62, hs - 1.5, hs + 1.2, 0.5, uc=u, n=3), -0.14, 0.05, "trim")
                    ring(p, M, u, hi - 1.75, 0.2, 0.36, -0.2, 0.05, "trim", 8)
                lbox(p, M, f0, f1, hi - 2.5, hi - 2.25, -0.26, 0.1, "trim", bev=0.07)
        lbox(p, M, 0, L, lo + 0.25, lo + 0.6, -0.3, 0.2, "trim", bev=0.1)
        lbox(p, M, 0, L, hi - 0.5, hi, -0.42, 0.2, "trim", bev=0.12)
        for k in range(int((f1 - f0) / 0.9)):
            lbox(p, M, f0 + 0.2 + k * 0.9, f0 + 0.55 + k * 0.9, hi - 0.95, hi - 0.5, -0.3, 0.1, "trim", bev=0.07)
        for u0 in (0.1, L - 0.1 - BW):
            buttress_stage(p, M, u0, lo, hi, proj)
            x, y, _ = world(M, u0 + BW / 2, 0, -proj - 0.2)
            pinnacle(p, x, y, lo + 0.1, 0.5, 1.5, 1.6)  # 아래 단이 물러난 자리에 선 작은 첨탑
            if kind == "glass":  # 받침 위 성인상 + 덮개
                xs, ys, _ = world(M, u0 + BW / 2, 0, -proj - 0.3)
                zc = hi - 4.6
                prism(p, xs, ys, zc - 0.5, zc, 0.12, "trim", 8, r1=0.42)
                statue(p, xs, ys, zc, 1.9)
                prism(p, xs, ys, zc + 2.15, zc + 2.45, 0.46, "trim", 8)
                cone(p, xs, ys, zc + 2.45, 0.42, 1.1, "trim")


def top(p):
    """처마 띠, 낙숫물받이, 고리 난간, 버팀벽 꼭대기 첨탑, 모서리의 짐승 상."""
    box(p, -BX - 0.35, BX + 0.35, -BY - 0.35, BY + 0.35, Z4 - 0.1, Z4 + 0.5, "trim", bev=0.16)
    for i, M, L in faces():
        for k in range(int(L / 0.95)):
            lbox(p, M, 0.3 + k * 0.95, 0.68 + k * 0.95, Z4 - 0.6, Z4 - 0.1, -0.5, 0.1, "trim", bev=0.07)
        lbox(p, M, 0.2, L - 0.2, Z4 + 0.5, Z4 + 0.75, -0.3, 0.1, "trim", bev=0.07)
        lbox(p, M, 0.2, L - 0.2, Z4 + 1.85, Z4 + 2.15, -0.34, 0.14, "trim", bev=0.08)
        n = int((L - 4.4) / 1.0)
        for k in range(n):
            ring(p, M, 2.2 + (k + 0.5) * (L - 4.4) / n, Z4 + 1.3, 0.3, 0.52, -0.25, 0.05, "trim", 10)
        for u0 in (0.1, L - 0.1 - BW):
            uc = u0 + BW / 2
            x, y, _ = world(M, uc, 0, -0.25)
            pinnacle(p, x, y, Z4 + 0.4, 1.1, 2.4, 3.4)
            for t in (0.3, 0.55):  # 첨탑 뿔의 잎 장식
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    r = 0.56 * (1 - t) + 0.05
                    ball(p, x + dx * r, y + dy * r, Z4 + 3.13 + 3.4 * t, 0.15, "trim", 6, 3)
            # 낙숫물받이 (길게 내민 돌)
            lbox(p, M, uc - 0.16, uc + 0.16, Z4 - 0.75, Z4 - 0.4, -1.15, 0, "trim", bev=0.08)
            xg, yg, _ = world(M, uc, 0, -1.1)
            ball(p, xg, yg, Z4 - 0.5, 0.22, "trim", 6, 3)
    for i, (cx, cy) in enumerate(C):
        if i == TUR:
            continue
        sx, sy = math.copysign(1, cx), math.copysign(1, cy)
        x, y = cx - sx * 0.15, cy - sy * 0.15
        box(p, x - 0.75, x + 0.75, y - 0.75, y + 0.75, Z4 + 0.4, Z4 + 2.7, "stone", bev=0.16)
        box(p, x - 0.9, x + 0.9, y - 0.9, y + 0.9, Z4 + 2.6, Z4 + 3.0, "trim", bev=0.12)
        # 웅크린 짐승 (사자·황소·독수리를 둥근 덩어리로)
        ball(p, x, y, Z4 + 3.55, 0.72, "trim", 8, 4)
        ball(p, x + sx * 0.5, y + sy * 0.5, Z4 + 4.2, 0.46, "trim", 8, 4)
        for d in (-1, 1):
            cone(p, x + sx * 0.5 + d * sy * 0.26, y + sy * 0.5 - d * sx * 0.26, Z4 + 4.45, 0.14, 0.5, "trim", 6)


def turret(p):
    """북서 모서리의 팔각 계단탑과 그 위 성 야고보 상."""
    cx, cy = C[TUR]
    sx, sy = math.copysign(1, cx), math.copysign(1, cy)
    x, y = cx - sx * 0.1, cy - sy * 0.1
    r = 1.5
    top_z = 51.5
    prism(p, x, y, 0, top_z, r, "stone", 8)
    prism(p, x, y, 0, 1.3, r + 0.15, "shade", 8)
    for z in (Z1 - 0.5, Z2 - 0.5, Z3 - 0.5, Z4 - 0.1, 50.2):
        prism(p, x, y, z, z + 0.5, r + 0.2, "trim", 8)
    ang = math.atan2(sy, sx)
    for k, z in enumerate((5.0, 9.0, 15.5, 20.0, 27.0, 31.0, 38.0, 42.5, 48.3)):  # 계단을 따라 올라가는 좁은 창
        a = ang + (math.pi / 4 if k % 2 else -math.pi / 4)
        d = r * math.cos(math.pi / 8)
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        tx, ty = -math.sin(a), math.cos(a)
        Mw = wf((px + tx * 0.4, py + ty * 0.4), (px - tx * 0.4, py - ty * 0.4))
        lbox(p, Mw, 0.2, 0.6, z, z + 1.7, -0.04, 0.2, "dark")
        lbox(p, Mw, 0.1, 0.7, z - 0.22, z, -0.12, 0.2, "trim")
    # 꼭대기: 고리 난간 받침 + 야고보 상 (순례자 지팡이는 금색)
    prism(p, x, y, top_z, top_z + 0.4, r + 0.3, "trim", 8)
    prism(p, x, y, top_z + 0.4, top_z + 1.0, r + 0.05, "stone", 8)
    prism(p, x, y, top_z + 1.0, top_z + 1.3, r + 0.25, "trim", 8)
    for k in range(8):  # 꼭대기를 두른 작은 첨탑 여덟
        a = k * math.pi / 4
        pinnacle(p, x + (r + 0.02) * math.cos(a), y + (r + 0.02) * math.sin(a), top_z + 1.3, 0.5, 0.6, 1.5, ball_top=False)
    prism(p, x, y, top_z + 1.3, top_z + 2.6, 1.0, "trim", 8, r1=0.65)
    prism(p, x, y, top_z + 2.6, top_z + 2.9, 0.8, "trim", 8)
    statue(p, x, y, top_z + 2.9, 3.4, "trim")
    prism(p, x + 0.7, y - 0.2, top_z + 2.9, top_z + 6.3, 0.07, "gold", 6)
    ball(p, x + 0.7, y - 0.2, top_z + 6.4, 0.17, "gold", 6, 3)


def main():
    kit.reset_scene()
    parts = {n: Part(n) for n in ("Base", "Blind", "Windows", "Belfry", "Top", "Turret")}
    base(parts["Base"])
    level(parts["Blind"], Z1, Z2, 1.0, "plain")
    level(parts["Windows"], Z2, Z3, 0.78, "glass")
    level(parts["Belfry"], Z3, Z4, 0.6, "belfry")
    top(parts["Top"])
    turret(parts["Turret"])
    kit.finish(
        parts,
        ID,
        views={
            "close": ((-30, -22, 12), (0, 0, 9), 36),
            "crown": ((26, -22, 58), (0, 0, 46), 40),
            "tall": ((62, -50, 34), (0, 0, 27), 36),
            "tallw": ((80, 12, 30), (0, 0, 27), 36),
            "tallback": ((-58, 55, 36), (0, 0, 27), 36),
        },
    )


main()
