"""
팔레 드 쥐스티스 + 콩시에르주리 (슬롯 id: Palais_de_Justice_de_Paris) 를 코드로 짓기.
실행:  python tools/blender/palais_de_justice_de_paris.py [--render 폴더] [--views front,back,river,mai,harlay] [--nobake]

배치(슬롯 좌표, m): -X = 북쪽 센강(콩시에르주리 둥근 탑 셋), +Y = 동쪽 팔레 대로(시계탑은 -X,+Y 모퉁이, 쿠르 뒤 메 입구),
-Y = 서쪽 아를레 정면(큰 계단), +X = 남쪽 오르페브르 강변. 생트샤펠 자리(x 0..20, y 41..85)는 비워 둠.
벽은 실제 OSM 윤곽의 변을 따라 가고, 변마다 칸(베이) 모듈을 반복해 붙인다.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import Part, arch, ball, box, column, cone, extrude, lbox, prism, ring, strip, wf
from mathutils import Vector

ID = "Palais_de_Justice_de_Paris"
H = 19.0  # 처마 높이
RH = 7.0  # 지붕 높이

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


def bays(p, pr, M, L, Hh=H, mod=4.6, m=1.0, dorm=True, u0=0.0, u1=None, pil=True, big=False, cont=True, dz=(0, 0)):
    """고전 양식 칸 반복: 1층 창, 띠, 2층 긴 창 + 덮개돌, 3층 작은 창, 벽기둥, 받침돌 줄 처마, 난간벽, 지붕창."""
    u1 = L if u1 is None else u1
    n = max(1, round((u1 - u0 - 2 * m) / mod))
    bw = (u1 - u0 - 2 * m) / n
    if cont:
        lbox(p, M, u0 - 0.25, u1 + 0.25, 0, 1.0, -0.32, 0.2, "shade", bev=0.12)
        lbox(p, M, u0 - 0.2, u1 + 0.2, 6.5, 7.05, -0.3, 0.2, "trim")
        lbox(p, M, u0 - 0.35, u1 + 0.35, Hh - 0.95, Hh - 0.2, -0.6, 0.2, "trim", bev=0.14)
        lbox(p, M, u0 - 0.2, u1 + 0.2, Hh - 0.2, Hh + 0.85, -0.3, 0.15, "trim")
    k = (Hh - 7.0) / 12.0
    for i in range(n + 1):
        u = u0 + m + i * bw
        if pil:
            lbox(p, M, u - 0.38, u + 0.38, 1.0, Hh - 0.95, -0.26, 0.1, "trim")
            lbox(p, M, u - 0.52, u + 0.52, Hh - 1.75, Hh - 0.95, -0.42, 0.1, "trim")
    for i in range(n):
        uc = u0 + m + (i + 0.5) * bw
        ww = min(1.25, bw * 0.3)
        if big:  # 큰 반원 아치 창 (법정 홀)
            a = arch(2 * ww + 0.6, 1.8, 11.0, ww + 0.3, 4, uc)
            extrude(p, M, a, -0.14, 0.1, "glass")
            strip(p, M, a, arch(2 * ww + 1.2, 1.8, 11.0, ww + 0.6, 4, uc), -0.26, 0.1, "trim")
            lbox(p, M, uc - 0.1, uc + 0.1, 1.8, 11.0 + ww, -0.2, 0.1, "trim")
            lbox(p, M, uc - ww - 0.3, uc + ww + 0.3, 7.0, 7.3, -0.2, 0.1, "trim")
        else:
            lbox(p, M, uc - ww - 0.25, uc + ww + 0.25, 1.7, 5.9, -0.1, 0.1, "trim")
            lbox(p, M, uc - ww, uc + ww, 2.0, 5.6, -0.17, 0.1, "glass")
            lbox(p, M, uc - ww - 0.25, uc + ww + 0.25, 7.9, 7.0 + 6.3 * k, -0.1, 0.1, "trim")
            lbox(p, M, uc - ww, uc + ww, 8.2, 7.0 + 6.0 * k, -0.17, 0.1, "glass")
            lbox(p, M, uc - ww - 0.45, uc + ww + 0.45, 7.0 + 6.3 * k, 7.0 + 6.8 * k, -0.4, 0.1, "trim", bev=0.1)
        lbox(p, M, uc - ww * 0.8 - 0.2, uc + ww * 0.8 + 0.2, 7.0 + 7.6 * k, 7.0 + 10.4 * k, -0.1, 0.1, "trim")
        lbox(p, M, uc - ww * 0.8, uc + ww * 0.8, 7.0 + 7.85 * k, 7.0 + 10.15 * k, -0.17, 0.1, "glass")
        for s in (-1, 1):
            lbox(p, M, uc + s * bw * 0.22 - 0.2, uc + s * bw * 0.22 + 0.2, Hh - 1.5, Hh - 0.95, -0.48, 0.1, "trim")
        if dorm and pr is not None and dz[0] < uc < L - dz[1]:
            dormer(pr, M, uc, Hh + 0.7)


def back(p, M, L, D, Hh=H, mod=5.4):
    """안뜰 쪽 벽: 창 유리와 띠만 (값싸게)."""
    n = max(1, int((L - 6) / mod))
    lbox(p, M, 2, L - 2, Hh - 0.7, Hh, D - 0.1, D + 0.4, "trim")
    for i in range(n):
        uc = 3 + (L - 6) * (i + 0.5) / n
        for v0, v1 in ((1.6, 5.6), (8.0, 12.2), (13.8, 16.4)):
            lbox(p, M, uc - 1.0, uc + 1.0, v0, v1, D - 0.1, D + 0.14, "glass")


def wing(p, pr, a, b, D, Hh=H, rh=RH, hip=(1, 1), style="cl", inner=True, **kw):
    """윤곽의 변 a→b 를 따라 가는 날개 건물: 몸통 + 지붕 + 바깥 칸 + 안뜰 쪽 창."""
    M = wf(a, b)
    L = math.dist(a, b)
    lbox(p, M, 0, L, 0, Hh, 0, D, "stone")
    s = rh * 0.42
    hroof(pr, M, -0.3, L + 0.3, -0.3, D + 0.3, Hh, rh, su=(s * hip[0], s * hip[1]), sw=(s, s))
    dz = ((s + 1.2) * hip[0], (s + 1.2) * hip[1])
    if style == "cl":
        bays(p, pr, M, L, Hh, dz=dz, **kw)
    elif style == "big":
        bays(p, pr, M, L, Hh, big=True, mod=5.6, dz=dz, **kw)
    elif style == "goth":
        gothic(p, pr, M, L, Hh, dz)
    if inner:
        back(p, M, L, D, Hh)
    return M, L


def iwing(p, pr, x0, x1, y0, y1, Hh=18.0, rh=6.0, skip="", gable=False):
    """안쪽 날개(네모): 네 면에 값싼 창, 긴 쪽으로 지붕."""
    box(p, x0, x1, y0, y1, 0, Hh, "stone")
    E = {"w": ((x0, y0), (x0, y1)), "n": ((x0, y1), (x1, y1)), "e": ((x1, y1), (x1, y0)), "s": ((x1, y0), (x0, y0))}
    for k, (a, b) in E.items():
        if k in skip:
            continue
        M = wf(a, b)
        L = math.dist(a, b)
        lbox(p, M, 0, L, Hh - 0.8, Hh, -0.35, 0.1, "trim")
        lbox(p, M, 0, L, 6.4, 6.8, -0.18, 0.1, "trim")
        n = max(1, int((L - 3) / 5.4))
        for i in range(n):
            uc = 1.5 + (L - 3) * (i + 0.5) / n
            lbox(p, M, uc - 1.0, uc + 1.0, 1.5, 5.5, -0.12, 0.1, "glass")
            lbox(p, M, uc - 1.25, uc + 1.25, 7.5, 12.3, -0.1, 0.1, "trim")
            lbox(p, M, uc - 1.0, uc + 1.0, 7.8, 12.0, -0.17, 0.1, "glass")
            lbox(p, M, uc - 0.85, uc + 0.85, 13.6, 16.2, -0.12, 0.1, "glass")
    a, b = E["w"] if (y1 - y0) >= (x1 - x0) else E["n"]
    M = wf(a, b)
    L = math.dist(a, b)
    Dd = (x1 - x0) if (y1 - y0) >= (x1 - x0) else (y1 - y0)
    s = rh * 0.45
    if gable:
        hroof(pr, M, -0.2, L + 0.2, -0.4, Dd + 0.4, Hh, rh + 2.5, su=(0, 0), sw=(99, 99), end="stone")
    else:
        hroof(pr, M, -0.3, L + 0.3, -0.3, Dd + 0.3, Hh, rh, su=(s, s), sw=(s, s))


# ------------------------------------------------------------------ 콩시에르주리 (센강 쪽)
def gothic(p, pr, M, L, Hh, dz=(0, 0)):
    """신고딕 강변 벽: 버팀 띠, 아래층 뾰족 창, 위층 십자 창살 창, 받침돌 처마, 총안 난간, 지붕창."""
    mod = 5.0
    n = max(1, round((L - 2) / mod))
    bw = (L - 2) / n
    lbox(p, M, -0.2, L + 0.2, 0, 1.2, -0.4, 0.2, "shade", bev=0.14)
    lbox(p, M, -0.2, L + 0.2, 7.6, 8.1, -0.3, 0.2, "trim")
    lbox(p, M, -0.3, L + 0.3, Hh - 1.0, Hh - 0.3, -0.6, 0.2, "trim", bev=0.14)
    lbox(p, M, -0.2, L + 0.2, Hh - 0.3, Hh + 0.5, -0.45, 0.0, "trim")
    for i in range(n + 1):
        u = 1 + i * bw
        lbox(p, M, u - 0.5, u + 0.5, 0, Hh - 1.0, -0.75, 0.1, "stone", bev=0.14)
        lbox(p, M, u - 0.62, u + 0.62, 7.5, 8.2, -0.9, 0.1, "trim", bev=0.1)
    k = int(L / 1.5)
    for i in range(k):  # 총안(톱니 난간)
        u = (i + 0.5) * L / k
        lbox(p, M, u - 0.42, u + 0.42, Hh + 0.5, Hh + 1.25, -0.45, 0.0, "trim")
        lbox(p, M, u - 0.2, u + 0.2, Hh - 1.55, Hh - 1.0, -0.5, 0.1, "trim")
    for i in range(n):
        uc = 1 + (i + 0.5) * bw
        a = arch(1.7, 1.8, 4.6, 1.7, 3, uc)
        extrude(p, M, a, -0.12, 0.1, "glass")
        strip(p, M, a, arch(2.3, 1.8, 4.6, 2.0, 3, uc), -0.24, 0.1, "trim")
        lbox(p, M, uc - 1.4, uc + 1.4, 9.4, 14.8, -0.12, 0.1, "trim")
        lbox(p, M, uc - 1.15, uc + 1.15, 9.65, 14.55, -0.18, 0.1, "glass")
        lbox(p, M, uc - 0.09, uc + 0.09, 9.65, 14.55, -0.24, 0.1, "trim")
        lbox(p, M, uc - 1.15, uc + 1.15, 12.6, 12.8, -0.24, 0.1, "trim")
        lbox(p, M, uc - 1.6, uc + 1.6, 14.8, 15.25, -0.36, 0.1, "trim", bev=0.1)
        if dz[0] < uc < L - dz[1]:
            dormer(pr, M, uc, Hh + 0.6, 1.1)


def tframe(cx, cy, r, a):
    """둥근 탑 표면의 접선 벽 틀 (u = 1 이 가운데)."""
    px, py = cx + r * math.cos(a), cy + r * math.sin(a)
    dx, dy = math.sin(a), -math.cos(a)
    return wf((px - dx, py - dy), (px + dx, py + dy))


def rtower(p, cx, cy, r, hw, hc, cren=False):
    """중세 둥근 탑: 살짝 좁아지는 몸통, 띠, 벌어지는 받침 고리, 원뿔 슬레이트 지붕, 금 꼭대기."""
    prism(p, cx, cy, 0, 1.6, r + 0.5, "shade", 16, r1=r + 0.25)
    prism(p, cx, cy, 0, hw, r + 0.12, "stone", 16, r1=r)
    for z in (8.2, 14.6):
        prism(p, cx, cy, z, z + 0.45, r + 0.3, "trim", 16)
    prism(p, cx, cy, hw - 1.7, hw - 0.6, r, "trim", 16, r1=r + 0.7)
    prism(p, cx, cy, hw - 0.6, hw + 0.5, r + 0.7, "trim", 16)
    for i in range(16):  # 받침돌(마시쿨리) 줄
        a = (i + 0.5) * math.pi / 8
        Mt = tframe(cx, cy, r + 0.35, a)
        lbox(p, Mt, 0.72, 1.28, hw - 2.3, hw - 1.1, -0.3, 0.3, "trim")
    zc = hw + 0.5
    if cren:
        for i in range(12):
            a = i * math.pi / 6
            Mt = tframe(cx, cy, r + 0.7, a)
            lbox(p, Mt, 0.5, 1.5, hw + 0.5, hw + 1.5, 0.0, 0.5, "trim")
        prism(p, cx, cy, hw + 0.5, hw + 2.2, r - 0.5, "stone", 16)
        zc = hw + 2.2
        cone(p, cx, cy, zc, r - 0.1, hc - 1.7, "roof", 16)
    else:
        cone(p, cx, cy, zc, r + 0.85, hc, "roof", 16)
    finial(p, cx, cy, zc + (hc - (1.7 if cren else 0)) - 0.5, 2.2)
    for a in (math.pi, math.pi * 0.72, math.pi * 1.28):  # 강 쪽으로 난 좁은 창
        for z in (4.0, 10.2, 16.2):
            Mt = tframe(cx, cy, r + 0.1, a)
            lbox(p, Mt, 0.72, 1.28, z, z + 2.2, -0.08, 0.3, "trim")
            lbox(p, Mt, 0.84, 1.16, z + 0.15, z + 2.05, -0.13, 0.3, "dark")


def clock_tower(p):
    """시계탑(투르 드 로를로주): 네모 몸통, 동쪽(+Y) 면에 금빛 시계, 톱니 난간, 가파른 지붕과 작은 종루."""
    x0, x1, y0, y1 = -113.8, -106.4, 86.9, 94.3
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    HT = 30.0
    box(p, x0, x1, y0, y1, 0, HT, "stone", bev=0.3)
    box(p, x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, 0, 1.4, "shade", bev=0.18)
    for z in (8.4, 19.0):
        box(p, x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, z, z + 0.55, "trim", bev=0.14)
    box(p, x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, HT - 1.2, HT, "trim", bev=0.2)
    faces = [wf((x0, y1), (x1, y1)), wf((x1, y1), (x1, y0)), wf((x1, y0), (x0, y0)), wf((x0, y0), (x0, y1))]
    W = x1 - x0
    for fi, M in enumerate(faces):
        for i in range(6):  # 받침돌 + 톱니 난간
            u = (i + 0.5) * W / 6
            lbox(p, M, u - 0.25, u + 0.25, HT - 2.0, HT - 1.2, -0.45, 0.1, "trim")
            lbox(p, M, u - 0.38, u + 0.38, HT, HT + 1.1, -0.5, 0.0, "trim")
        for uc in (W * 0.3, W * 0.7):  # 꼭대기 층 아치 구멍
            a = arch(1.5, 21.0, 25.6, 0.75, 4, uc)
            extrude(p, M, a, -0.06, 0.2, "dark")
            strip(p, M, a, arch(2.1, 21.0, 25.6, 1.05, 4, uc), -0.2, 0.1, "trim")
        if fi != 0:
            lbox(p, M, W / 2 - 0.75, W / 2 + 0.75, 11.0, 15.0, -0.1, 0.1, "trim")
            lbox(p, M, W / 2 - 0.5, W / 2 + 0.5, 11.25, 14.75, -0.16, 0.1, "glass")
        lbox(p, M, W / 2 - 0.6, W / 2 + 0.6, 2.4, 5.6, -0.1, 0.1, "trim")
        lbox(p, M, W / 2 - 0.4, W / 2 + 0.4, 2.6, 5.4, -0.16, 0.1, "glass" if fi else "pink")
    # 시계: 파란 판 + 금 테 + 금 눈금·바늘, 양옆 조각상, 작은 지붕 덮개
    M = faces[0]
    uc, vc, r = W / 2, 13.4, 2.1
    lbox(p, M, uc - 3.0, uc + 3.0, vc - 3.6, vc + 3.2, -0.3, 0.1, "trim", bev=0.15)
    lbox(p, M, uc - 2.6, uc + 2.6, vc - 2.6, vc + 2.6, -0.42, 0.1, "blue", bev=0.1)
    extrude(p, M, kit.circle(uc, vc, r, 20), -0.52, 0.0, "white")
    ring(p, M, uc, vc, r, r + 0.38, -0.66, 0.0, "gold", 20)
    ring(p, M, uc, vc, 0.0001, 0.3, -0.72, 0.0, "gold", 8)
    for i in range(12):
        a = i * math.pi / 6
        ball(p, *(M @ Vector((uc + (r - 0.38) * math.sin(a), vc + (r - 0.38) * math.cos(a), -0.56))), 0.15, "gold", 6, 3)
    extrude(p, M, [(uc - 0.1, vc), (uc + 0.1, vc), (uc + 0.06, vc + 1.5), (uc - 0.06, vc + 1.5)], -0.66, -0.5, "gold")
    extrude(p, M, [(uc, vc - 0.1), (uc + 1.05, vc + 0.5), (uc + 0.95, vc + 0.66), (uc - 0.08, vc + 0.08)], -0.66, -0.5, "gold")
    for s in (-1, 1):
        q = M @ Vector((uc + s * 2.55, vc - 3.2, -0.75))
        lbox(p, M, uc + s * 2.55 - 0.5, uc + s * 2.55 + 0.5, vc - 4.2, vc - 3.2, -1.2, 0.0, "trim", bev=0.12)
        statue(p, q.x, q.y, vc - 3.2, 2.6)
        ball(p, *(M @ Vector((uc + s * 2.2, vc + 2.2, -0.5))), 0.3, "gold", 6, 3)
    extrude(p, M, [(uc - 3.5, vc + 3.2), (uc + 3.5, vc + 3.2), (uc, vc + 5.0)], -1.3, 0.0, "roof", cap_col="trim")
    ball(p, *(M @ Vector((uc, vc + 4.0, -1.35))), 0.4, "gold", 8, 4)
    # 지붕 + 종루
    hroof(p, faces[0], -0.2, W + 0.2, -0.2, (y1 - y0) + 0.2, HT + 0.2, 7.0, su=(2.5, 2.5), sw=(2.5, 2.5), top="roof")
    z = HT + 7.2
    prism(p, cx, cy, z, z + 0.5, 1.9, "trim", 8)
    for i in range(8):
        a = i * math.pi / 4
        column(p, cx + 1.45 * math.cos(a), cy + 1.45 * math.sin(a), z + 0.5, z + 3.6, 0.2)
    prism(p, cx, cy, z + 0.5, z + 3.6, 1.0, "dark", 8)
    prism(p, cx, cy, z + 3.6, z + 4.1, 1.95, "trim", 8)
    dome(p, cx, cy, z + 4.1, 1.75, 2.2, "roof", 8, 4)
    finial(p, cx, cy, z + 6.1, 3.0)


def river(p, pr, pt):
    wing(p, pr, (-102.6, -14.0), (-107.5, 17.4), 16, style="goth", hip=(1, 0))
    wing(p, pr, (-105.2, 20.0), (-105.8, 37.5), 15, style=None, hip=(0, 0), inner=False)
    Mg = wf((-105.2, 26.0), (-105.8, 31.3))  # 쌍둥이 탑 사이 입구
    lbox(p, Mg, 0, 5.3, H - 1.0, H + 0.6, -0.5, 0.1, "trim", bev=0.12)
    a = arch(2.6, 0, 3.4, 2.6, 4, 2.65)
    extrude(p, Mg, a, -0.2, 0.1, "pink")
    strip(p, Mg, a, arch(3.4, 0, 3.4, 3.0, 4, 2.65), -0.4, 0.1, "trim")
    lbox(p, Mg, 1.6, 3.7, 9.0, 14.0, -0.12, 0.1, "trim")
    lbox(p, Mg, 1.85, 3.45, 9.25, 13.75, -0.18, 0.1, "glass")
    wing(p, pr, (-107.7, 39.7), (-110.6, 86.6), 16, style="goth", hip=(0, 0))
    rtower(pt, -98.4, -15.8, 4.3, 19.5, 12.0, cren=True)  # 투르 봉벡
    rtower(pt, -106.8, 21.8, 4.4, 22.0, 13.5)  # 투르 드 세자르
    rtower(pt, -107.4, 35.3, 4.4, 22.0, 13.5)  # 투르 다르장


# ------------------------------------------------------------------ 쿠르 뒤 메 (동쪽 입구)
def cour_du_mai(p, pr, pg):
    yb, yf = 63.5, 71.4
    xa, xb = -35.6, -14.2
    box(p, -44, -6, 43, 64, 0, H, "stone")
    hroof(pr, wf((-44, 43), (-44, 64)), -0.3, 21.3, -0.3, 38.3, H, 6.0, su=(2.7, 2.7), sw=(2.7, 2.7))
    for a, b in (((-43.6, yb), (xa, yb)), ((xb, yb), (-5.9, yb))):
        bays(p, pr, wf(a, b), math.dist(a, b), H, mod=4.0, m=0.6)
    for a, b in (((-44, 43), (-44, 64)), ((-6, 43), (-44, 43))):
        back(p, wf(b, a), math.dist(a, b), 0.0, H)
    # 앞으로 나온 가운데 몸체
    W = xb - xa
    M = wf((xa, yf), (xb, yf))
    HP = 4.2  # 계단 꼭대기(주층 바닥)
    box(p, xa, xb, yb - 1, yf, 0, 20.5, "stone", bev=0.2)
    lbox(p, M, -0.3, W + 0.3, 0, HP, -0.4, 0.2, "shade", bev=0.15)
    for i in range(9):  # 큰 계단
        lbox(p, M, 1.6 - 0.12 * i, W - 1.6 + 0.12 * i, 0, HP - i * (HP / 9), -1.2 - 0.85 * (i + 1), -1.2 - 0.85 * i + 0.1, "trim")
    lbox(p, M, 0.4, W - 0.4, 0, HP, -1.3, 0.0, "trim")
    for s in (0, 1):  # 계단 옆 받침대 + 사자
        u = 0.9 if s == 0 else W - 0.9
        lbox(p, M, u - 0.9, u + 0.9, 0, HP + 0.6, -6.5, -0.4, "stone", bev=0.2)
        lbox(p, M, u - 0.6, u + 0.6, HP + 0.6, HP + 1.7, -6.0, -3.6, "trim", bev=0.3)
        ball(p, *(M @ Vector((u, HP + 2.0, -6.0))), 0.62, "trim", 8, 4)
    cols = [W / 2 - 6.6, W / 2 - 2.4, W / 2 + 2.4, W / 2 + 6.6]
    for u in cols:  # 큰 기둥 넷
        q = M @ Vector((u, 0, -0.75))
        lbox(p, M, u - 1.0, u + 1.0, HP, HP + 0.9, -1.4, 0.0, "trim", bev=0.12)
        column(p, q.x, q.y, HP + 0.9, 15.6, 0.72, n=12)
    for i, uc in enumerate((W / 2 - 4.5, W / 2, W / 2 + 4.5)):  # 문 셋 + 위 창
        a = arch(2.5, HP, HP + 4.0, 1.25, 5, uc)
        extrude(p, M, a, -0.14, 0.1, "pink")
        strip(p, M, a, arch(3.2, HP, HP + 4.0, 1.6, 5, uc), -0.26, 0.1, "trim")
        lbox(p, M, uc - 0.05, uc + 0.05, HP, HP + 4.6, -0.2, 0.1, "dark")
        lbox(p, M, uc - 1.35, uc + 1.35, 11.0, 14.6, -0.12, 0.1, "trim")
        lbox(p, M, uc - 1.05, uc + 1.05, 11.3, 14.3, -0.2, 0.1, "glass")
    for u in (1.4, W - 1.4):
        lbox(p, M, u - 0.75, u + 0.75, 5.4, 9.8, -0.12, 0.1, "trim")
        lbox(p, M, u - 0.5, u + 0.5, 5.65, 9.55, -0.2, 0.1, "glass")
    lbox(p, M, -0.4, W + 0.4, 15.6, 17.4, -1.7, 0.2, "trim", bev=0.2)  # 엔타블러처
    for i in range(16):
        u = 0.4 + i * (W - 0.8) / 15
        lbox(p, M, u - 0.22, u + 0.22, 15.0, 15.6, -1.5, 0.1, "trim")
    lbox(p, M, -0.2, W + 0.2, 17.4, 20.5, -0.5, 0.2, "stone", bev=0.15)  # 다락층
    lbox(p, M, -0.4, W + 0.4, 20.3, 21.0, -0.8, 0.3, "trim", bev=0.15)
    for u in cols:  # 다락층 앞 조각상 넷
        q = M @ Vector((u, 0, -1.1))
        statue(p, q.x, q.y, 17.4, 2.9)
    ring(p, M, W / 2, 19.0, 0.55, 1.0, -0.75, -0.4, "gold", 12)
    extrude(p, M, kit.circle(W / 2, 19.0, 0.6, 12), -0.62, -0.4, "blue")
    hroof(pr, M, 0.3, W - 0.3, 0.2, 8.5, 21.0, 1.6, su=(3, 3), sw=(3, 3), col="zinc")
    # 네모 돔
    cx, cy = (xa + xb) / 2, 55.5
    box(pr, cx - 9.0, cx + 9.0, cy - 7.5, cy + 7.5, 19.0, 21.6, "stone", bev=0.2)
    box(pr, cx - 9.3, cx + 9.3, cy - 7.8, cy + 7.8, 21.3, 22.0, "trim", bev=0.15)
    dome(pr, cx, cy, 22.0, 8.6, 7.0, "roof", 4, 5, a0=math.pi / 4, r_top=1.6)
    for s in (-1, 1):
        for t in (-1, 1):
            finial(pr, cx + s * 8.6, cy + t * 7.2, 22.0, 1.8)
    prism(pr, cx, cy, 28.9, 29.5, 2.3, "trim", 8)
    prism(pr, cx, cy, 29.5, 31.0, 1.3, "lead", 8, r1=0.9)
    dome(pr, cx, cy, 31.0, 1.3, 1.2, "lead", 8, 3)
    finial(pr, cx, cy, 31.9, 2.6)
    for i in (-1, 1):  # 돔의 둥근 창
        q = wf((cx - 1, cy + 7.6), (cx + 1, cy + 7.6))
        ring(pr, q, 1 + i * 4.0, 24.0, 0.6, 0.95, 1.6, 2.6, "trim", 10)
    # 금빛 철문 울타리 (안뜰 입구)
    a, b = (-45.0, 103.6), (-8.4, 104.3)
    Mg = wf(a, b)
    L = math.dist(a, b)
    lbox(pg, Mg, 0, L, 0, 0.8, -0.3, 0.3, "shade", bev=0.12)
    n = 44
    for i in range(n + 1):
        u = i * L / n
        c = abs(u - L / 2)
        if c < 2.6 or abs(c - 9.5) < 1.4:
            continue
        lbox(pg, Mg, u - 0.1, u + 0.1, 0.8, 5.4, -0.1, 0.1, "gold")
    for v in (1.4, 4.6):
        lbox(pg, Mg, 0, L, v, v + 0.16, -0.07, 0.07, "gold")
    for uc, hw, hh in ((L / 2, 2.6, 8.2), (L / 2 - 9.5, 1.4, 6.6), (L / 2 + 9.5, 1.4, 6.6)):  # 문 셋
        for s in (-1, 1):
            lbox(pg, Mg, uc + s * (hw + 0.45) - 0.45, uc + s * (hw + 0.45) + 0.45, 0, hh - 1.2, -0.45, 0.45, "stone", bev=0.15)
            q = Mg @ Vector((uc + s * (hw + 0.45), 0, 0))
            ball(pg, q.x, q.y, hh - 0.8, 0.5, "gold", 8, 4)
        lbox(pg, Mg, uc - hw, uc + hw, 0.3, hh - 2.6, -0.1, 0.1, "pink")
        for k in range(1, 4):
            lbox(pg, Mg, uc - hw + k * hw / 2 - 0.06, uc - hw + k * hw / 2 + 0.06, 0.3, hh - 2.6, -0.16, 0.16, "gold")
        strip(pg, Mg, arch(2 * hw, hh - 2.6, hh - 2.6, hw, 4, uc, jamb=False), arch(2 * hw + 0.8, hh - 2.6, hh - 2.6, hw + 0.4, 4, uc, jamb=False), -0.14, 0.14, "gold")
        ball(pg, *(Mg @ Vector((uc, hh - 2.6 + hw + 0.9, 0))), 0.55, "gold", 8, 4)
        ring(pg, Mg, uc, hh - 2.6 + hw * 0.45, hw * 0.2, hw * 0.4, -0.12, 0.12, "gold", 10)


# ------------------------------------------------------------------ 아를레 정면 (서쪽)
def harlay(p, pr):
    HH = 21.0
    box(p, -45.0, 11.1, -103.2, -86.0, 0, HH, "stone", bev=0.25)
    box(p, -30.2, -2.8, -106.7, -100.0, 0, HH, "stone", bev=0.25)
    box(p, -47.5, 12.3, -90.8, -70.6, 0, 20.0, "stone")  # 뒤쪽 큰 홀(베스티뷜)
    hroof(pr, wf((12.3, -90.8), (-47.5, -90.8)), -0.2, 60.0, 2.5, 20.5, 20.0, 6.0, su=(3, 3), sw=(4, 4))
    back(p, wf((12.3, -90.8), (-47.5, -90.8)), 59.8, 20.2, 20.0)
    hroof(pr, wf((11.1, -103.2), (-45.0, -103.2)), 0.5, 55.6, 0.6, 15.0, HH + 1.6, 2.6, su=(4, 4), sw=(4, 4), col="zinc")
    hroof(pr, wf((-2.8, -106.7), (-30.2, -106.7)), 0.6, 26.8, 0.6, 8.0, HH + 1.6, 3.4, su=(4, 4), sw=(3.5, 3.5), col="zinc")
    segs = [((11.1, -103.2), (-2.8, -103.2), 2), ((-2.8, -106.7), (-30.2, -106.7), 5), ((-30.2, -103.2), (-45.0, -103.2), 2)]
    for a, b, n in segs:
        M = wf(a, b)
        L = math.dist(a, b)
        centre = n == 5
        lbox(p, M, -0.3, L + 0.3, 0, 2.6, -0.5, 0.2, "shade", bev=0.18)
        lbox(p, M, -0.4, L + 0.4, 17.4, 19.6, -1.0, 0.2, "trim", bev=0.2)  # 엔타블러처
        lbox(p, M, -0.3, L + 0.3, 19.6, HH + 1.8, -0.4, 0.3, "stone", bev=0.15)  # 다락 난간벽
        lbox(p, M, -0.4, L + 0.4, HH + 1.5, HH + 2.1, -0.6, 0.4, "trim", bev=0.12)
        k = int(L / 1.3)
        for i in range(k):
            u = (i + 0.5) * L / k
            lbox(p, M, u - 0.22, u + 0.22, 16.8, 17.4, -0.85, 0.1, "trim")
        bw = (L - 1.8) / n
        for i in range(n + 1):  # 붙임 기둥
            u = 0.9 + i * bw
            q = M @ Vector((u, 0, -0.45))
            lbox(p, M, u - 1.0, u + 1.0, 2.6, 3.6, -0.95, 0.0, "trim", bev=0.12)
            column(p, q.x, q.y, 3.6, 17.4, 0.78, n=12)
            if centre and 0 < i < n:
                q = M @ Vector((u, 0, -1.9))
                lbox(p, M, u - 0.7, u + 0.7, 0, 4.4, -2.6, -0.4, "stone", bev=0.15)
                statue(p, q.x, q.y, 4.4, 3.2)
            q = M @ Vector((u, 0, -0.1))
            ball(p, q.x, q.y, HH + 2.5, 0.5, "trim", 8, 4)
        for i in range(n):
            uc = 0.9 + (i + 0.5) * bw
            ww = bw / 2 - 1.25
            a_ = arch(2 * ww, 4.2, 13.2, ww, 5, uc)
            extrude(p, M, a_, -0.14, 0.1, "glass")
            strip(p, M, a_, arch(2 * ww + 0.7, 4.2, 13.2, ww + 0.35, 5, uc), -0.26, 0.1, "trim")
            lbox(p, M, uc - ww, uc + ww, 9.2, 9.5, -0.22, 0.1, "trim")
            lbox(p, M, uc - 0.09, uc + 0.09, 4.2, 13.2 + ww, -0.22, 0.1, "trim")
            if centre and 1 <= i <= 3:
                lbox(p, M, uc - ww, uc + ww, 2.6, 8.4, -0.2, 0.1, "pink")
                lbox(p, M, uc - 0.05, uc + 0.05, 2.6, 8.4, -0.26, 0.1, "dark")
                lbox(p, M, uc - ww - 0.3, uc + ww + 0.3, 8.4, 9.0, -0.4, 0.1, "trim", bev=0.1)
            ring(p, M, uc, 15.9, 0.35, 0.65, -0.2, 0.1, "gold", 10)
        if centre:  # 큰 계단
            for i in range(5):
                lbox(p, M, 4.6 - 0.25 * i, L - 4.6 + 0.25 * i, 0, 2.6 - i * 0.52, -0.5 - 0.4 * (i + 1), -0.5 - 0.4 * i + 0.1, "trim")
            for u in (3.4, L - 3.4):
                lbox(p, M, u - 0.9, u + 0.9, 0, 3.0, -2.5, -0.4, "stone", bev=0.2)
                lbox(p, M, u - 0.55, u + 0.55, 3.0, 3.9, -2.3, -0.7, "trim", bev=0.25)
                ball(p, *(M @ Vector((u, 4.2, -2.3))), 0.55, "trim", 8, 4)
            ring(p, M, L / 2, 20.9, 0.7, 1.2, -0.7, -0.3, "gold", 12)
    for a, b in (((-45.0, -103.2), (-45.0, -90.8)), ((11.1, -90.8), (11.1, -103.2))):  # 옆면
        M = wf(a, b)
        lbox(p, M, 0, 12.4, 17.4, 19.6, -0.9, 0.2, "trim", bev=0.2)
        lbox(p, M, 0, 12.4, 0, 2.6, -0.45, 0.2, "shade", bev=0.18)
        a_ = arch(4.0, 4.2, 13.2, 2.0, 5, 6.2)
        extrude(p, M, a_, -0.14, 0.1, "glass")
        strip(p, M, a_, arch(4.7, 4.2, 13.2, 2.35, 5, 6.2), -0.26, 0.1, "trim")


# ------------------------------------------------------------------ 모퉁이·탑
def pavilion(p, pr, a, b, D, Hp=21.5, rh=8.5, out=0.8, n=3):
    """앞으로 조금 나온 높은 지붕의 파빌리온."""
    M = wf(a, b)
    L = math.dist(a, b)
    lbox(p, M, 0, L, 0, Hp, -out, D, "stone", bev=0.2)
    Mo = wf(tuple((M @ Vector((0, 0, -out)))[:2]), tuple((M @ Vector((L, 0, -out)))[:2]))
    bays(p, None, Mo, L, Hp, mod=L / n - 0.5, m=0.7, dorm=False)
    hroof(pr, M, -0.3, L + 0.3, -out - 0.3, D + 0.3, Hp, rh, su=(3.2, 3.2), sw=(3.2, 3.2))
    dormer(pr, Mo, L / 2, Hp + 0.7, 1.25)
    for u in (3.2, L - 3.2):
        for w in (-out + 3.2, D - 3.2):
            q = M @ Vector((u, 0, w))
            finial(pr, q.x, q.y, Hp + rh - 0.2, 2.2)


def south_tower(p, pr):
    x0, x1, y0, y1 = 94.3, 103.3, 22.6, 30.6
    box(p, x0, x1, y0, y1, 0, 23.0, "stone", bev=0.25)
    box(p, x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, 22.0, 23.0, "trim", bev=0.15)
    box(p, x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, 0, 1.2, "shade", bev=0.12)
    for M, L in ((wf((x1, y1), (x1, y0)), y1 - y0), (wf((x1, y0), (x0, y0)), x1 - x0)):
        for v0, v1 in ((2.0, 5.8), (8.2, 13.0), (15.0, 19.5)):
            for uc in (L * 0.3, L * 0.7):
                lbox(p, M, uc - 0.95, uc + 0.95, v0, v1, -0.1, 0.1, "trim")
                lbox(p, M, uc - 0.7, uc + 0.7, v0 + 0.25, v1 - 0.25, -0.17, 0.1, "glass")
        lbox(p, M, 0, L, 6.6, 7.1, -0.3, 0.1, "trim")
    M = wf((x1, y1), (x1, y0))
    hroof(pr, M, -0.2, 8.2, -0.2, 9.2, 23.0, 10.5, su=(3.0, 3.0), sw=(3.6, 3.6))
    dormer(pr, M, 4.0, 23.5, 1.3)
    for u in (3.0, 5.0):
        q = M @ Vector((u, 0, 4.5))
        finial(pr, q.x, q.y, 33.2, 3.0)
    lbox(pr, M, 2.8, 5.2, 33.4, 33.9, 3.3, 5.7, "lead", bev=0.1)


def main():
    kit.reset_scene()
    names = ("West", "Harlay", "North", "River", "Towers", "Clock", "East", "Mai", "Gate", "EastS", "South", "InnerA", "InnerB", "RoofW", "RoofN", "RoofE", "RoofS", "RoofI")
    P = {n: Part(n) for n in names}
    # 서쪽(아를레 길)
    wing(P["West"], P["RoofW"], (77.5, -73.4), (45.0, -75.1), 14, hip=(1, 0))
    wing(P["West"], P["RoofW"], (48.9, -83.4), (12.1, -85.3), 16, hip=(1, 0))
    wing(P["West"], P["RoofW"], (-46.0, -87.9), (-83.1, -89.7), 16, hip=(0, 1))
    harlay(P["Harlay"], P["RoofW"])
    # 북쪽(센강): 비스듬한 긴 날개 + 가운데 파빌리온, 콩시에르주리, 시계탑
    wing(P["North"], P["RoofN"], (-83.1, -89.7), (-100.1, -20.7), 16, hip=(1, 1))
    pavilion(P["North"], P["RoofN"], (-89.9, -62.4), (-93.3, -46.9), 14.5)
    river(P["River"], P["RoofN"], P["Towers"])
    clock_tower(P["Clock"])
    # 동쪽(팔레 대로)
    wing(P["East"], P["RoofE"], (-106.6, 94.2), (-85.1, 96.3), 12, hip=(0, 0), style="big")
    wing(P["East"], P["RoofE"], (-84.9, 98.8), (-45.9, 103.3), 14, hip=(0, 1), style="big")
    wing(P["East"], P["RoofE"], (-45.7, 103.3), (-43.6, 62.7), 12, hip=(1, 0), mod=4.2)
    cour_du_mai(P["Mai"], P["RoofE"], P["Gate"])
    wing(P["EastS"], P["RoofE"], (-5.9, 63.0), (-7.6, 90.0), 7.5, rh=5.0, hip=(0, 0), mod=4.2)
    wing(P["EastS"], P["RoofE"], (-7.6, 90.0), (-8.6, 105.6), 11.6, hip=(0, 1), mod=4.2)
    wing(P["EastS"], P["RoofE"], (-8.6, 105.7), (3.2, 105.9), 14, hip=(1, 0), mod=3.6)
    wing(P["EastS"], P["RoofE"], (3.1, 104.5), (101.1, 98.8), 14, hip=(0, 1))
    pavilion(P["EastS"], P["RoofE"], (101.1, 98.8), (107.3, 91.7), 9.0, out=0.0, n=2)
    # 남쪽(오르페브르 강변)
    wing(P["South"], P["RoofS"], (106.4, 89.0), (105.3, 62.7), 12, hip=(0, 0))
    wing(P["South"], P["RoofS"], (105.3, 62.7), (102.2, 30.4), 12, hip=(0, 0))
    south_tower(P["South"], P["RoofS"])
    wing(P["South"], P["RoofS"], (95.0, 23.4), (88.4, 23.9), 12, hip=(0, 1), dorm=False, m=0.8)
    wing(P["South"], P["RoofS"], (88.6, 23.9), (84.4, -15.7), 14, hip=(1, 0))
    wing(P["South"], P["RoofS"], (84.4, -15.7), (77.5, -73.4), 14, hip=(0, 1))
    # 안쪽 날개들 (생트샤펠 안뜰 x -6..46, y 38..90 은 비움)
    A, B, R = P["InnerA"], P["InnerB"], P["RoofI"]
    iwing(A, R, -44, -30, -70.6, 43)
    iwing(A, R, -8, 6, -70.6, 26)
    iwing(A, R, -86, -44, -24, -10, skip="we")
    iwing(A, R, -30, -8, -24, -10, skip="we")
    iwing(A, R, -30, -8, 14, 27, skip="we")
    iwing(A, R, -19, -6, 27, 44, skip="s")
    iwing(B, R, 6, 71, -24, -10, skip="we")
    iwing(B, R, -6, 90, 24, 38, skip="w")
    iwing(B, R, 46, 65, 38, 91, skip="sn")
    iwing(B, R, 65, 94, 56, 68, skip="we")
    for x0, x1 in ((-95, -75.5), (-75.5, -56)):  # 살 데 파 페르뒤: 쌍둥이 박공 지붕
        iwing(B, R, x0, x1, 56, 88, Hh=19.0, rh=6.0, skip="wen", gable=True)
    v = {
        "river": ((-190, -30, 38), (-104, 22, 14), 40),
        "mai": ((-70, 185, 45), (-45, 85, 12), 36),
        "harlay": ((-20, -175, 30), (-17, -100, 11), 36),
        "clock": ((-135, 135, 22), (-110, 92, 17), 40),
    }
    kit.finish(P, ID, views=v)


main()
