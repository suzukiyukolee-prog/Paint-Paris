"""
그랑 데포 (슬롯 id: Grands_Depots) 를 코드로 짓기: 낮은 19세기 상가 홀.
실행:  python tools/blender/grands_depots.py [--render 폴더] [--views front,back,close] [--nobake]

배치(슬롯 좌표): 실제 윤곽(kit_data.rings)을 그대로 따라 돌과 철의 아치 회랑이 빙 두르고,
날개마다 초록 철골 유리 박공지붕. 가장 긴 동쪽 변(+X)과 남쪽 변(-Y)에 분홍 문. 단위 m.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
import kit_data
from kit import Part, arch, ball, box, extrude, lbox, strip, wf
from mathutils import Matrix

ID = "Grands_Depots"
I = Matrix.Identity(4)
HW = 7.0  # 벽 높이 (난간 위 7.5, 유리 지붕 용마루 약 10)

# 볼록 조각으로 나눈 몸통 (윤곽 꼭짓점 기준)
BLOCKS = {
    "A": [(10.4, 49.3), (40.6, 50.1), (40.72, 37.7), (10.8, 37.3)],
    "B": [(28.7, 37.7), (40.72, 37.7), (41.45, -38.0), (30.1, -37.7)],
    "B2": [(41.4, -32.2), (42.3, -32.1), (42.5, -37.5), (41.4, -37.5)],
    "C": [(2.3, -39.13), (42.5, -37.06), (42.8, -48.2), (2.7, -47.5)],
    "D": [(1.55, -18.3), (14.2, -18.1), (14.5, -39.5), (2.4, -39.5)],
    "Bay": [(1.2, -18.3), (4.7, -15.2), (10.9, -15.2), (14.2, -18.1)],
    "E": [(-30.0, -18.8), (1.2, -18.3), (2.0, -30.0), (-29.6, -30.6)],
    "F": [(-40.7, -3.7), (-30.6, -3.4), (-29.2, -48.7), (-40.6, -49.0)],
}
# 유리 지붕: (용마루 방향, 가로 범위, 세로 범위)
ROOFS = [("x", 10.9, 40.3, 37.8, 49.5), ("y", 29.4, 41.0, -38.0, 38.5), ("x", 2.8, 42.4, -47.6, -38.3), ("y", 2.5, 14.1, -39.0, -18.6), ("x", -30.5, 3.0, -30.2, -18.9), ("y", -40.4, -30.1, -48.6, -4.0)]


def bay(p, M, uc, bw, door=False):
    """아치 칸 하나: 반원 아치 유리 + 돌 테두리 + 초록 철 창살 + 이맛돌."""
    W = bw - 1.9
    v0, hs = 0.55, 3.3
    top = hs + W / 2
    a = arch(W, v0, hs, W / 2, 4, uc)
    extrude(p, M, a, -0.08, 0.3, "glass")
    strip(p, M, arch(W, v0, hs, W / 2, 4, uc, jamb=False), arch(W + 0.8, v0, hs, W / 2 + 0.4, 4, uc, jamb=False), -0.3, 0.15, "trim")
    lbox(p, M, uc - W / 2, uc + W / 2, hs - 0.12, hs + 0.12, -0.16, 0.2, "green")  # 아치 밑 가로 철
    if door:
        lbox(p, M, uc - 1.25, uc + 1.25, 0.1, hs - 0.1, -0.2, 0.2, "pink", bev=0.08)
        lbox(p, M, uc - 0.05, uc + 0.05, 0.1, hs - 0.1, -0.26, 0.2, "dark")
        for s in (-1, 1):
            ball(p, *(M @ kit.Vector((uc + s * 0.3, 1.7, -0.3))), 0.13, "gold", 6, 3)
        lbox(p, M, uc - 0.07, uc + 0.07, hs, top, -0.14, 0.2, "green")
        # 문 위 작은 박공과 금 구슬
        extrude(p, M, [(uc - bw / 2 + 0.2, HW + 0.5), (uc + bw / 2 - 0.2, HW + 0.5), (uc, HW + 2.3)], -0.3, 0.3, "trim")
        extrude(p, M, kit.circle(uc, HW + 1.15, 0.42, 8), -0.42, 0.0, "pink")
        ball(p, *(M @ kit.Vector((uc, HW + 2.5, 0.0))), 0.33, "gold", 6, 3)
    else:
        lbox(p, M, uc - W / 2, uc + W / 2, v0, v0 + 0.55, -0.12, 0.2, "green")  # 아랫단
        for du in (-W / 6, W / 6):
            lbox(p, M, uc + du - 0.07, uc + du + 0.07, v0, top - 0.25, -0.14, 0.2, "green")
    extrude(p, M, [(uc - 0.3, top - 0.25), (uc + 0.3, top - 0.25), (uc + 0.45, top + 0.7), (uc - 0.45, top + 0.7)], -0.45, 0.1, "gold")


def walls(parts, ring):
    n = len(ring)
    k_part = 0
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        L = math.dist(a, b)
        if L < 2.0:
            continue
        M = wf(a, b)
        nb = max(1, int(round(L / 7.5)))
        p = min(parts, key=lambda q: len(q.faces))
        bw = L / nb
        lbox(p, M, 0, L, 0, 0.55, -0.3, 0.2, "shade", bev=0.12)
        lbox(p, M, 0, L, HW - 0.75, HW - 0.2, -0.45, 0.2, "trim", bev=0.12)
        lbox(p, M, 0, L, HW - 0.2, HW + 0.5, -0.25, 0.25, "stone", bev=0.1)  # 난간
        doors = {nb // 2} if L > 60 else set()
        if L > 60:
            doors |= {nb // 2 - 4, nb // 2 + 4}
        elif 35 < L < 60:
            doors = {nb // 2}
        for k in range(nb + 1):
            u = k * bw
            if 0 < k < nb or True:
                lbox(p, M, u - 0.55, u + 0.55, 0, HW - 0.7, -0.4, 0.2, "stone", bev=0.16)  # 돌기둥
                lbox(p, M, u - 0.68, u + 0.68, 3.0, 3.45, -0.52, 0.2, "trim")  # 아치 받침띠
                lbox(p, M, u - 0.3, u + 0.3, HW - 0.2, HW + 0.85, -0.38, 0.38, "trim")  # 난간 기둥
            if k < nb:
                bay(p, M, u + bw / 2, bw, door=k in doors)


def glass_roof(p, axis, a0, a1, b0, b1):
    """초록 철골 유리 박공지붕. axis 방향으로 용마루. a = x 범위, b = y 범위."""
    if axis == "x":
        M = wf((a0, 0), (a0, 1))  # u = y, w = +x
        c0, c1, L = b0, b1, a1 - a0
    else:
        M = wf((0, b0), (-1, b0))  # u = -x, w = +y
        c0, c1, L = -a1, -a0, b1 - b0
    z0 = HW + 0.3
    rise = (c1 - c0) * 0.26
    cm = (c0 + c1) / 2
    tri = [(c0, z0), (c1, z0), (cm, z0 + rise)]
    extrude(p, M, tri, 0, L, "glass")
    big = [(c0 - 0.35, z0), (cm, z0 + rise + 0.3), (c1 + 0.35, z0)]
    small = [(c0, z0 - 0.1), (cm, z0 + rise - 0.05), (c1, z0 - 0.1)]
    nr = max(2, int(round(L / 6.0)))
    for i in range(nr + 1):
        w = i * L / nr
        t = 0.22 if i in (0, nr) else 0.11
        strip(p, M, small, big, w - t, w + t, "green")
    lbox(p, M, cm - 0.28, cm + 0.28, z0 + rise - 0.1, z0 + rise + 0.55, -0.2, L + 0.2, "green", bev=0.1)  # 용마루
    for s in (-1, 1):  # 처마 홈통과 중간 도리
        lbox(p, M, cm + s * (c1 - c0) / 2 - 0.25, cm + s * (c1 - c0) / 2 + 0.25, z0 - 0.15, z0 + 0.2, -0.2, L + 0.2, "green")
        lbox(p, M, cm + s * (c1 - c0) / 4 - 0.1, cm + s * (c1 - c0) / 4 + 0.1, z0 + rise / 2 - 0.05, z0 + rise / 2 + 0.22, 0, L, "green")
    for w in (-0.25, L + 0.25):  # 박공 끝 꼭대기 금 구슬
        ball(p, *(M @ kit.Vector((cm, z0 + rise + 0.95, w))), 0.36, "gold", 6, 3)
        lbox(p, M, cm - 0.1, cm + 0.1, z0, z0 + rise, w - 0.12, w + 0.12, "green")


def main():
    kit.reset_scene()
    P = {n: Part(n) for n in ("WallsA", "WallsB", "WallsC", "Body", "Roofs")}
    ring = kit_data.rings(ID)[0]["ring"]
    for poly in BLOCKS.values():
        extrude(P["Body"], I, poly, 0, HW, "stone")
        extrude(P["Body"], I, poly, HW - 0.05, HW + 0.3, "zinc")
    walls([P["WallsA"], P["WallsB"], P["WallsC"]], ring)
    for r in ROOFS:
        glass_roof(P["Roofs"], *r)
    # 모서리가 깎인 돌출 칸 위: 작은 유리 뿔 지붕
    kit.pyramid(P["Roofs"], 7.8, -17.4, HW + 0.3, 2.0, 1.8, "glass", n=4)
    ball(P["Roofs"], 7.8, -17.4, HW + 2.3, 0.3, "gold", 6, 3)
    views = {"close": ((62, -78, 14), (30, -44, 4), 40), "inner": ((-45, 45, 40), (0, -10, 4), 40)}
    if os.environ.get("PP_GROUND"):  # 확인용 렌더에서만: 어두운 바닥
        P["Ground"] = Part("Ground")
        box(P["Ground"], -260, 260, -260, 260, -0.4, -0.1, "roof")
    kit.finish(P, ID, views=views)


main()
