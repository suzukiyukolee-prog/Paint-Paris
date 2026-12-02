"""
루브르 피라미드 (슬롯 id: Pyramide_du_Louvre) 를 코드로 짓기.
실행:  python tools/blender/pyramide_du_louvre.py [--render 폴더] [--views front,back] [--nobake]

배치: 슬롯 가운데가 원점, 네모 바닥이 슬롯 상자에 꼭 맞음. 입구는 서쪽(-X, 카루젤 쪽) 면.
유리는 불투명한 청록 판, 그 위에 마름모꼴 흰 강철 격자(한 변 18칸)가 살짝 튀어나옴.

주의: kit 의 둥글림(bev)은 깎인 면을 돌색으로 칠하므로, 흰색·유리 조각에는 bev 를 쓰지 않음.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
import kit_data
from kit import Part, ball, box, lbox
from mathutils import Matrix, Vector

ID = "Pyramide_du_Louvre"
S = kit_data.slot(ID)
HW, HD, H = S["w"] / 2, S["d"] / 2, S["height"]
N = 18  # 바닥 한 변의 칸 수 (실제와 같음)
IN = 0.3  # 바닥 테두리 폭만큼 유리면을 안으로


def frame(a, b, up):
    """a → b 가 u, up 이 v 인 틀 (kit.wf 와 같은 규칙: w = u × v)."""
    u = (b - a).normalized()
    v = (up - up.dot(u) * u).normalized()
    w = u.cross(v)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2] = u[i], v[i], w[i]
    m.translation = a
    return m


def rail(p, a, b, n, width, h0, h1, col, bev=0.0):
    """a 에서 b 까지, 면의 바깥 방향 n 으로 h0~h1 만큼 솟은 막대."""
    lbox(p, frame(a, b, n), 0, (b - a).length, h0, h1, -width / 2, width / 2, col, bev)


def main():
    kit.reset_scene()
    glass, grid, base = Part("Glass"), Part("Grid"), Part("Base")
    hx, hy = HW - IN, HD - IN
    apex = Vector((0, 0, H))
    corners = [Vector((-hx, -hy, 0.3)), Vector((hx, -hy, 0.3)), Vector((hx, hy, 0.3)), Vector((-hx, hy, 0.3))]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        glass.face([a, b, apex], "curtain")
        n = (b - a).cross(apex - a).normalized()
        for k in range(1, N):
            t = k / N
            pt = a + (b - a) * t
            # 두 방향의 비스듬한 살 → 마름모 격자. 3칸마다 조금 굵게
            wd = 0.28 if k % 3 == 0 else 0.17
            ht = 0.18 if k % 3 == 0 else 0.12
            rail(grid, pt, b + (apex - b) * (1 - t), n, wd, -0.05, ht, "white")
            rail(grid, pt, a + (apex - a) * t, n, wd, -0.05, ht + 0.01, "white")
        # 모서리 굵은 살 (두 면에 걸침)
        up = (a.normalized() + Vector((0, 0, 1.2))).normalized()
        rail(grid, a, apex, up, 0.5, -0.25, 0.26, "white")
    glass.face(list(reversed(corners)), "curtain")
    ball(grid, 0, 0, H - 0.12, 0.42, "white", 8, 4)
    # 바닥 테두리: 낮은 돌 받침 + 흰 강철 띠
    box(base, -HW, HW, -HD, HD, 0, 0.3, "zinc")
    for x0, x1, y0, y1 in ((-HW + 0.08, HW - 0.08, -HD + 0.08, -HD + 0.75), (-HW + 0.08, HW - 0.08, HD - 0.75, HD - 0.08), (-HW + 0.08, -HW + 0.75, -HD + 0.08, HD - 0.08), (HW - 0.75, HW - 0.08, -HD + 0.08, HD - 0.08)):
        box(base, x0, x1, y0, y1, 0.25, 0.6, "white")
    # 입구 (서쪽 면): 유리면에서 튀어나온 낮은 문틀 + 차양 + 문
    zt = 3.3
    xf = -HW + 0.5
    xb = -hx + zt * hx / H + 0.4  # 문틀 위쪽이 유리면에 묻히는 곳
    dw = 3.3
    box(base, xf, xb, -dw, dw, 0.25, zt, "white")
    box(base, xf - 0.4, xb, -dw - 0.35, dw + 0.35, zt - 0.1, zt + 0.3, "zinc")  # 차양
    box(base, xf - 0.06, xf + 0.3, -dw + 0.45, dw - 0.45, 0.3, zt - 0.45, "dark")
    for s in (-1, 1):
        box(base, xf - 0.14, xf + 0.2, s * 0.1, s * (dw - 0.7), 0.32, zt - 0.7, "curtain") if s > 0 else box(
            base, xf - 0.14, xf + 0.2, -(dw - 0.7), -0.1, 0.32, zt - 0.7, "curtain"
        )
        ball(base, xf - 0.2, s * 0.42, 1.45, 0.12, "pink", 6, 3)
    kit.finish({"Glass": glass, "Grid": grid, "Base": base}, ID, views={"door": ((-46, -14, 9), (-10, 0, 5), 50)})


main()
