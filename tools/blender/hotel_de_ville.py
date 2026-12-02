"""
파리 시청 오텔 드 빌 (슬롯 id: Hotel_de_ville) 을 코드로 짓기. 신르네상스 양식.
실행:  python tools/blender/hotel_de_ville.py [--render 폴더] [--views front,back,centre,corner] [--nobake]

배치(슬롯 좌표, m): 유명한 정면(광장 쪽, 서쪽)이 -Y 를 봄. 건물은 X 방향으로 길다(-X 리볼리 길, +X 센강 쪽).
가운데 시계 박공과 종루, 그 양옆 안쪽 파빌리온, 들어간 날개, 네 모퉁이 파빌리온, 안뜰 셋.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, ball, box, column, cone, extrude, lbox, prism, ring, strip, wf
from mathutils import Vector

ID = "Hotel_de_ville"
H = 19.0  # 처마 높이
RH = 7.5  # 날개 지붕 높이

if os.environ.get("PP_FAST"):  # 빠른 확인용 렌더 (작게, 샘플 적게)
    _render = kit.render
    kit.render = lambda path, pos, target, lens=40: _render(path, pos, target, lens=lens, res=(1200, 800), samples=10)


# ------------------------------------------------------------------ 공용 도우미
def oface(p, pts, col, inside):
    """면 하나. inside(안쪽 점)에서 멀어지는 쪽이 바깥이 되도록 방향을 맞춘다."""
    pts = [Vector(q) for q in pts]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    c = sum(pts, Vector()) / len(pts)
    p.face(pts, col, flip=n.dot(c - inside) < 0)


def slab(p, pts, z0, z1, col, bev=0.0):
    """볼록한 바닥 다각형을 세운 기둥."""
    pts = list(pts)
    if kit._area(pts) < 0:
        pts.reverse()
    lo = [(x, y, z0) for x, y in pts]
    hi = [(x, y, z1) for x, y in pts]
    p.face(hi, col, bev=bev)
    p.face(reversed(lo), col, bev=bev)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        p.face([lo[i], lo[j], hi[j], hi[i]], col, bev=bev)


def hroof(p, M, u0, u1, w0, w1, z0, h, su=(3.0, 3.0), sw=(3.0, 3.0), col="roof", top="zinc", end=None):
    """가파른 지붕(위가 평평하거나 용마루): 벽 틀 M 에서 바닥 네모 → 안으로 들인 윗네모."""
    half = (w1 - w0) / 2 - 0.2
    sw = (min(sw[0], half), min(sw[1], half))
    B = [(u0, w0), (u1, w0), (u1, w1), (u0, w1)]
    T = [(u0 + su[0], w0 + sw[0]), (u1 - su[1], w0 + sw[0]), (u1 - su[1], w1 - sw[1]), (u0 + su[0], w1 - sw[1])]
    b = [M @ Vector((u, z0, w)) for u, w in B]
    t = [M @ Vector((u, z0 + h, w)) for u, w in T]
    inside = M @ Vector(((u0 + u1) / 2, z0 + h / 2, (w0 + w1) / 2))
    for i in range(4):
        j = (i + 1) % 4
        c = col
        if end and i in (1, 3) and su[0 if i == 3 else 1] == 0:
            c = end
        oface(p, [b[i], b[j], t[j], t[i]], c, inside)
    oface(p, t, top, inside)


def dome(p, cx, cy, z0, R, hd, col, n=4, steps=5, a0=None, r_top=0.0):
    a0 = math.pi / n if a0 is None else a0
    k = 1 / math.cos(math.pi / n)
    for i in range(steps):
        a, b = math.pi / 2 * i / steps, math.pi / 2 * (i + 1) / steps
        r0, r1 = max(R * math.cos(a), r_top), max(R * math.cos(b), r_top + 0.05)
        prism(p, cx, cy, z0 + hd * math.sin(a), z0 + hd * math.sin(b), r0 * k, col, n, r1=r1 * k, a0=a0)


def statue(p, x, y, z, h, col="trim"):
    prism(p, x, y, z, z + h * 0.72, h * 0.2, col, 6, r1=h * 0.12)
    ball(p, x, y, z + h * 0.84, h * 0.14, col, 6, 3)


def finial(p, x, y, z, h, col="gold"):
    prism(p, x, y, z, z + h, 0.12, col, 6, r1=0.04)
    ball(p, x, y, z + h * 0.35, 0.28, col, 6, 3)


def dormer(pr, M, uc, z, s=1.0, front="trim"):
    lbox(pr, M, uc - 0.9 * s, uc + 0.9 * s, z, z + 2.4 * s, 0.5, 2.9, "roof")
    lbox(pr, M, uc - 1.0 * s, uc + 1.0 * s, z, z + 2.4 * s, 0.32, 0.55, front)
    lbox(pr, M, uc - 0.6 * s, uc + 0.6 * s, z + 0.4 * s, z + 2.0 * s, 0.26, 0.5, "glass")
    extrude(pr, M, [(uc - 1.25 * s, z + 2.4 * s), (uc + 1.25 * s, z + 2.4 * s), (uc, z + 3.5 * s)], 0.26, 3.0, "roof", cap_col=front)



def chimney(pr, M, u, w, z0, z1):
    lbox(pr, M, u - 0.75, u + 0.75, z0, z1, w - 0.55, w + 0.55, "stone", bev=0.15)
    lbox(pr, M, u - 0.9, u + 0.9, z1 - 0.9, z1 - 0.4, w - 0.7, w + 0.7, "trim")
    lbox(pr, M, u - 0.5, u + 0.5, z1, z1 + 0.5, w - 0.35, w + 0.35, "brick")


def rbays(p, pr, M, L, Hh=H, mod=4.5, m=0.9, stat=True, dorm=True, u0=0.0, u1=None, bal=False, door=(), dz=(0, 0)):
    """신르네상스 칸: 1층 반원 아치 창, 2층 십자 창살 긴 창 + 삼각 덮개, 창 사이 벽감과 조각상, 다락층 창, 처마, 난간, 돌 지붕창."""
    u1 = L if u1 is None else u1
    n = max(1, round((u1 - u0 - 2 * m) / mod))
    bw = (u1 - u0 - 2 * m) / n
    lbox(p, M, u0 - 0.25, u1 + 0.25, 0, 1.0, -0.4, 0.2, "shade", bev=0.14)
    lbox(p, M, u0 - 0.2, u1 + 0.2, 6.3, 6.95, -0.45, 0.2, "trim", bev=0.12)
    lbox(p, M, u0 - 0.2, u1 + 0.2, 13.2, 13.7, -0.4, 0.2, "trim")
    lbox(p, M, u0 - 0.35, u1 + 0.35, Hh - 1.0, Hh - 0.2, -0.7, 0.2, "trim", bev=0.15)
    if not bal:
        lbox(p, M, u0 - 0.2, u1 + 0.2, Hh - 0.2, Hh + 0.9, -0.35, 0.1, "trim")
    else:
        lbox(p, M, u0 - 0.2, u1 + 0.2, Hh + 0.85, Hh + 1.15, -0.45, 0.0, "trim")
    for i in range(n + 1):
        u = u0 + m + i * bw
        lbox(p, M, u - 0.75, u + 0.75, 1.0, 6.3, -0.3, 0.1, "stone", bev=0.12)
        lbox(p, M, u - 0.7, u + 0.7, 6.95, 13.2, -0.28, 0.1, "trim")
        lbox(p, M, u - 0.45, u + 0.45, 13.7, Hh - 1.0, -0.26, 0.1, "trim")
        lbox(p, M, u - 0.6, u + 0.6, Hh - 1.7, Hh - 1.0, -0.5, 0.1, "trim")
        if stat:  # 벽감 + 조각상 + 작은 덮개
            a = arch(0.9, 8.3, 10.9, 0.45, 3, u)
            extrude(p, M, a, -0.34, 0.0, "dark")
            lbox(p, M, u - 0.6, u + 0.6, 7.7, 8.3, -0.75, 0.0, "trim", bev=0.1)
            q = M @ Vector((u, 0, -0.45))
            statue(p, q.x, q.y, 8.3, 2.5, "white")
            extrude(p, M, [(u - 0.75, 11.6), (u + 0.75, 11.6), (u, 12.5)], -0.5, 0.0, "trim")
        if bal:
            lbox(p, M, u - 0.35, u + 0.35, Hh - 0.2, Hh + 1.3, -0.5, 0.05, "trim", bev=0.08)
        elif stat:
            q = M @ Vector((u, 0, -0.1))
            ball(p, q.x, q.y, Hh + 1.2, 0.3, "trim", 6, 3)
    for i in range(n):
        uc = u0 + m + (i + 0.5) * bw
        ww = min(1.15, bw / 2 - 1.0)
        a = arch(2 * ww, 1.6, 4.3, ww, 4, uc)
        if i in door:
            a = arch(2 * ww + 0.3, 0.3, 4.4, ww + 0.15, 4, uc)
            extrude(p, M, a, -0.14, 0.1, "pink")
            lbox(p, M, uc - 0.05, uc + 0.05, 0.3, 4.4 + ww, -0.2, 0.1, "dark")
            strip(p, M, a, arch(2 * ww + 1.0, 0.3, 4.4, ww + 0.5, 4, uc), -0.3, 0.1, "trim")
            ball(p, *(M @ Vector((uc, 4.4 + ww + 0.75, -0.3))), 0.3, "gold", 6, 3)
        else:
            extrude(p, M, a, -0.14, 0.1, "glass")
            strip(p, M, a, arch(2 * ww + 0.6, 1.6, 4.3, ww + 0.3, 4, uc), -0.26, 0.1, "trim")
        lbox(p, M, uc - ww - 0.25, uc + ww + 0.25, 7.7, 12.3, -0.12, 0.1, "trim")
        lbox(p, M, uc - ww, uc + ww, 7.95, 12.05, -0.19, 0.1, "glass")
        lbox(p, M, uc - 0.08, uc + 0.08, 7.95, 12.05, -0.25, 0.1, "trim")
        lbox(p, M, uc - ww, uc + ww, 10.5, 10.68, -0.25, 0.1, "trim")
        extrude(p, M, [(uc - ww - 0.4, 12.3), (uc + ww + 0.4, 12.3), (uc, 13.1)], -0.42, 0.0, "trim")
        lbox(p, M, uc - ww * 0.8 - 0.2, uc + ww * 0.8 + 0.2, 14.3, 17.0, -0.12, 0.1, "trim")
        lbox(p, M, uc - ww * 0.8, uc + ww * 0.8, 14.5, 16.8, -0.19, 0.1, "glass")
        for s in (-1, 1):
            lbox(p, M, uc + s * bw * 0.2 - 0.2, uc + s * bw * 0.2 + 0.2, Hh - 1.55, Hh - 1.0, -0.55, 0.1, "trim")
        if bal:
            for k in range(3):
                ring(p, M, uc + (k - 1) * (bw - 0.9) / 3, Hh + 0.33, 0.28, 0.5, -0.4, -0.1, "trim", 8)
        if dorm and pr is not None and dz[0] < uc < L - dz[1]:
            dormer(pr, M, uc, Hh + 0.7, 1.15, "trim")
            ball(pr, *(M @ Vector((uc, Hh + 0.7 + 3.5 * 1.15 + 0.2, 0.4))), 0.24, "gold", 6, 3)


def back(p, M, L, D, Hh=H, mod=5.0):
    """안뜰 쪽 벽: 창 유리와 띠만."""
    n = max(1, int((L - 5) / mod))
    lbox(p, M, 2, L - 2, Hh - 0.7, Hh, D - 0.1, D + 0.4, "trim")
    lbox(p, M, 2, L - 2, 6.3, 6.8, D - 0.1, D + 0.25, "trim")
    for i in range(n):
        uc = 2.5 + (L - 5) * (i + 0.5) / n
        for v0, v1 in ((1.6, 5.4), (7.8, 12.2), (14.2, 16.6)):
            lbox(p, M, uc - 1.0, uc + 1.0, v0, v1, D - 0.1, D + 0.14, "glass")


def wing(p, pr, a, b, D, Hh=H, rh=RH, hip=(0, 0), inner=True, chim=True, **kw):
    M = wf(a, b)
    L = math.dist(a, b)
    lbox(p, M, 0, L, 0, Hh, 0, D, "stone")
    s = min(D / 2 - 0.9, rh * 0.75)
    hroof(pr, M, -0.3, L + 0.3, -0.3, D + 0.3, Hh, rh, su=(s * hip[0], s * hip[1]), sw=(s, s))
    lbox(pr, M, s * hip[0], L - s * hip[1], Hh + rh - 0.1, Hh + rh + 0.45, s - 0.5, s - 0.25, "gold")  # 용마루 금 장식
    rbays(p, pr, M, L, Hh, dz=((s + 1.2) * hip[0], (s + 1.2) * hip[1]), **kw)
    if inner:
        back(p, M, L, D, Hh)
    if chim:
        k = max(1, int(L / 11))
        for i in range(k):
            chimney(pr, M, (i + 0.5) * L / k, D - s + 1.2, Hh + rh - 3.5, Hh + rh + 2.6)
    return M, L


def pav(p, pr, x0, x1, y0, y1, faces, Hp=21.5, rh=11.0, **kw):
    """높고 가파른 슬레이트 지붕의 파빌리온(네모). faces: 칸을 붙일 면 w(x0) n(y1) e(x1) s(y0)."""
    box(p, x0, x1, y0, y1, 0, Hp, "stone", bev=0.2)
    E = {"w": ((x0, y0), (x0, y1)), "n": ((x0, y1), (x1, y1)), "e": ((x1, y1), (x1, y0)), "s": ((x1, y0), (x0, y0))}
    for k in faces:
        a, b = E[k]
        L = math.dist(a, b)
        rbays(p, None, wf(a, b), L, Hp, mod=L / 3 - 0.5, m=0.8, dorm=False, **kw)
        Mf = wf(a, b)
        dormer(pr, Mf, L / 2, Hp + 0.8, 1.7, "trim")  # 큰 돌 지붕창
        ball(pr, *(Mf @ Vector((L / 2, Hp + 7.1, 0.4))), 0.36, "gold", 6, 3)
        for s in (-1, 1):
            q = Mf @ Vector((L / 2 + s * 2.2, 0, 0.45))
            ball(pr, q.x, q.y, Hp + 1.4, 0.4, "trim", 6, 3)
    M = wf(*E["s"])
    Lx, Ly = x1 - x0, y1 - y0
    s = min(Lx, Ly) * 0.36
    hroof(pr, M, -0.3, Lx + 0.3, -0.3, Ly + 0.3, Hp, rh, su=(s, s), sw=(s, s))
    zt = Hp + rh
    for w in (s - 0.3, Ly - s + 0.3):
        lbox(pr, M, s - 0.3, Lx - s + 0.3, zt, zt + 0.55, w - 0.12, w + 0.12, "gold")
    for u in (s - 0.3, Lx - s + 0.3):
        lbox(pr, M, u - 0.12, u + 0.12, zt, zt + 0.55, s - 0.3, Ly - s + 0.3, "gold")
        for w in (s - 0.3, Ly - s + 0.3):
            q = M @ Vector((u, 0, w))
            finial(pr, q.x, q.y, zt, 2.6)
    chimney(pr, M, Lx * 0.5, Ly - 1.8, Hp + 3.0, zt + 2.8)


def iwing(p, pr, x0, x1, y0, y1, Hh=18.5, rh=6.5):
    """안뜰 사이 가로 날개(Y 방향): 양쪽 면에 값싼 창."""
    box(p, x0, x1, y0, y1, 0, Hh, "stone")
    M = wf((x0, y0), (x0, y1))
    L = y1 - y0
    back(p, wf((x0, y1), (x0, y0)), L, 0.0, Hh)
    back(p, M, L, x1 - x0, Hh)
    s = (x1 - x0) / 2 - 0.9
    hroof(pr, M, -0.3, L + 0.3, -0.3, x1 - x0 + 0.3, Hh, rh, su=(0, 0), sw=(s, s))
    for i in range(3):
        chimney(pr, M, (i + 0.5) * L / 3, (x1 - x0) / 2, Hh + rh - 1.0, Hh + rh + 2.4)


def centre(p, pr, pc):
    """가운데 몸체: 문 셋, 난간, 시계 박공, 뒤의 종루."""
    a, b = (16.4, -43.4), (-18.0, -43.4)
    M = wf(a, b)
    L = math.dist(a, b)
    lbox(p, M, 0, L, 0, H, 0, 15.0, "stone")
    hroof(pr, M, -0.3, L + 0.3, -0.3, 15.3, H, RH, su=(0, 0), sw=(5.6, 5.6))
    lbox(pr, M, 0, L, H + RH - 0.1, H + RH + 0.45, 5.1, 5.35, "gold")
    rbays(p, pr, M, L, H, mod=4.7, m=0.9, bal=True, door=(2, 3, 4), dorm=True)
    back(p, M, L, 15.0, H)
    uc = L / 2
    # 시계 박공
    z = H - 0.2
    lbox(p, M, uc - 3.6, uc + 3.6, z, z + 7.6, -0.55, 2.4, "stone", bev=0.2)
    for s in (-1, 1):
        lbox(p, M, uc + s * 3.3 - 0.5, uc + s * 3.3 + 0.5, z, z + 7.0, -0.85, 0.2, "trim", bev=0.12)
        q = M @ Vector((uc + s * 5.2, 0, -0.1))
        lbox(p, M, uc + s * 5.2 - 0.9, uc + s * 5.2 + 0.9, z, z + 1.9, -0.6, 1.2, "trim", bev=0.15)
        statue(p, q.x, q.y, z + 1.9, 2.8, "white")
        extrude(p, M, [(uc + s * 3.8, z + 1.9), (uc + s * 3.8, z + 5.2), (uc + s * 4.4, z + 1.9)], -0.3, 0.6, "trim")
        q = M @ Vector((uc + s * 3.3, 0, -0.3))
        ball(p, q.x, q.y, z + 8.6, 0.4, "gold", 8, 4)
    lbox(p, M, uc - 4.2, uc + 4.2, z + 7.0, z + 7.8, -1.0, 2.6, "trim", bev=0.15)
    extrude(p, M, [(uc - 4.0, z + 7.8), (uc + 4.0, z + 7.8), (uc, z + 10.2)], -0.8, 2.4, "trim")
    extrude(p, M, [(uc - 2.6, z + 8.1), (uc + 2.6, z + 8.1), (uc, z + 9.6)], -0.95, -0.7, "stone")
    q = M @ Vector((uc, 0, 0.6))
    statue(p, q.x, q.y, z + 10.0, 2.6, "white")
    vc, r = z + 3.9, 1.9
    extrude(p, M, kit.circle(uc, vc, r, 20), -0.75, 0.0, "white")
    ring(p, M, uc, vc, r, r + 0.4, -0.9, 0.0, "gold", 20)
    ring(p, M, uc, vc, r + 0.4, r + 0.7, -0.72, 0.0, "trim", 20)
    for i in range(12):
        a_ = i * math.pi / 6
        ball(p, *(M @ Vector((uc + (r - 0.35) * math.sin(a_), vc + (r - 0.35) * math.cos(a_), -0.78))), 0.13, "gold", 6, 3)
    extrude(p, M, [(uc - 0.09, vc), (uc + 0.09, vc), (uc + 0.05, vc + 1.4), (uc - 0.05, vc + 1.4)], -0.9, -0.72, "dark")
    extrude(p, M, [(uc, vc - 0.09), (uc + 1.0, vc + 0.35), (uc + 0.92, vc + 0.5), (uc - 0.07, vc + 0.07)], -0.9, -0.72, "dark")
    ball(p, *(M @ Vector((uc, vc, -0.9))), 0.2, "gold", 6, 3)
    # 종루 (네모 받침 + 기둥 두른 팔각 등탑 + 돔 + 작은 등탑 + 뾰족 지붕)
    cx, cy = q.x, -43.4 + 7.5
    z = H + RH - 1.5
    hb = 3.6
    box(pc, cx - hb, cx + hb, cy - hb, cy + hb, z, z + 7.0, "stone", bev=0.3)
    box(pc, cx - hb - 0.4, cx + hb + 0.4, cy - hb - 0.4, cy + hb + 0.4, z + 6.4, z + 7.3, "trim", bev=0.2)
    for Mf in (wf((cx + hb, cy - hb), (cx - hb, cy - hb)), wf((cx - hb, cy + hb), (cx + hb, cy + hb)), wf((cx - hb, cy - hb), (cx - hb, cy + hb)), wf((cx + hb, cy + hb), (cx + hb, cy - hb))):
        a_ = arch(2.6, z + 2.0, z + 4.2, 1.3, 4, hb)
        extrude(pc, Mf, a_, -0.08, 0.2, "dark")
        strip(pc, Mf, a_, arch(3.3, z + 2.0, z + 4.2, 1.65, 4, hb), -0.24, 0.1, "trim")
        for k in range(4):
            lbox(pc, Mf, 0.9 + k * (2 * hb - 1.8) / 3 - 0.2, 0.9 + k * (2 * hb - 1.8) / 3 + 0.2, z + 5.8, z + 6.4, -0.3, 0.1, "trim")
    for s in (-1, 1):
        for t in (-1, 1):
            statue(pc, cx + s * (hb - 0.1), cy + t * (hb - 0.1), z + 7.3, 2.6, "white")
    z += 7.3
    prism(pc, cx, cy, z, z + 0.7, 3.2, "trim", 8)
    for i in range(8):
        a_ = (i + 0.5) * math.pi / 4
        column(pc, cx + 2.6 * math.cos(a_), cy + 2.6 * math.sin(a_), z + 0.7, z + 7.0, 0.32)
    prism(pc, cx, cy, z + 0.7, z + 7.0, 1.8, "dark", 8)
    prism(pc, cx, cy, z + 7.0, z + 7.8, 3.3, "trim", 8)
    for i in range(8):
        a_ = (i + 0.5) * math.pi / 4
        ball(pc, cx + 3.0 * math.cos(a_), cy + 3.0 * math.sin(a_), z + 8.1, 0.32, "gold", 6, 3)
    dome(pc, cx, cy, z + 7.8, 2.9, 3.4, "roof", 8, 4, r_top=1.0)
    prism(pc, cx, cy, z + 11.1, z + 11.5, 1.5, "gold", 8)
    for i in range(6):
        a_ = i * math.pi / 3
        prism(pc, cx + 1.0 * math.cos(a_), cy + 1.0 * math.sin(a_), z + 11.5, z + 13.6, 0.15, "trim", 6)
    prism(pc, cx, cy, z + 11.5, z + 13.6, 0.65, "dark", 6)
    prism(pc, cx, cy, z + 13.6, z + 14.0, 1.45, "trim", 8)
    cone(pc, cx, cy, z + 14.0, 1.3, 3.8, "roof", 8)
    finial(pc, cx, cy, z + 17.4, 2.6)


def main():
    kit.reset_scene()
    names = ("Centre", "Campanile", "FrontL", "FrontR", "SideL", "SideR", "Back", "Inner", "RoofF", "RoofB", "RoofP")
    P = {n: Part(n) for n in names}
    RF, RB, RP = P["RoofF"], P["RoofB"], P["RoofP"]
    centre(P["Centre"], RF, P["Campanile"])
    # 안쪽 파빌리온 (가운데 몸체 양옆)
    pav(P["Centre"], RP, 16.4, 30.0, -44.8, -28.0, "s", rh=11.5)
    pav(P["Centre"], RP, -31.6, -18.0, -44.8, -28.0, "s", rh=11.5)
    # 들어간 날개 + 모퉁이 파빌리온
    wing(P["FrontR"], RF, (57.2, -38.6), (30.0, -38.6), 13)
    pav(P["FrontR"], RP, 57.2, 71.4, -41.6, -24.5, "se")
    wing(P["FrontL"], RF, (-31.6, -38.6), (-58.0, -38.6), 13)
    pav(P["FrontL"], RP, -72.1, -58.0, -41.6, -24.5, "sw")
    # 옆면
    wing(P["SideL"], RB, (-71.5, -24.5), (-71.5, 26.5), 14, stat=False)
    pav(P["SideL"], RP, -72.0, -58.0, 26.5, 41.4, "wn", stat=False)
    wing(P["SideR"], RB, (65.3, 22.0), (65.3, -24.5), 14, stat=False)
    pav(P["SideR"], RP, 57.5, 71.5, 22.0, 40.3, "en", stat=False)
    # 뒷면 (로보 길)
    wing(P["Back"], RB, (-58.0, 41.2), (-38.8, 41.2), 14, stat=False)
    wing(P["Back"], RB, (-38.8, 44.9), (39.6, 44.3), 17.5, hip=(1, 1), stat=False, door=(8,))
    wing(P["Back"], RB, (39.6, 40.4), (57.5, 40.4), 14, stat=False)
    # 안뜰 사이 날개
    iwing(P["Inner"], RB, -31.6, -18.0, -28.0, 27.5)
    iwing(P["Inner"], RB, 16.4, 30.0, -28.0, 27.5)
    v = {
        "centre": ((-12, -112, 30), (-1, -40, 21), 36),
        "corner": ((108, -92, 26), (55, -36, 14), 36),
    }
    kit.finish(P, ID, views=v)


main()
