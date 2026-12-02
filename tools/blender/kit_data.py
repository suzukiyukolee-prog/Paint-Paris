"""
지도 데이터(src/data)에서 랜드마크 자리와 실제 바닥 윤곽을 읽어, 모델 좌표(m)로 돌려준다.

모델을 이 좌표로 지으면 게임이 자리(슬롯)에 놓을 때 방향·크기가 그대로 맞는다.
  모델 X = 슬롯의 긴(또는 sx) 방향, 모델 Y = 북쪽에 가까운 쪽(로블록스 -Z), 원점 = 슬롯 가운데, 단위 m.
"""
import math
import os
import re

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src", "data"))
M = 3.0  # 스터드 / m


def slot(ident):
    """슬롯 한 줄 → {x, z, sx, sz, h, yaw} (스터드·라디안) 와 w, d, height (m)."""
    txt = open(os.path.join(DATA, "Slots.luau"), encoding="utf8").read()
    m = re.search(r'\{id="' + re.escape(ident) + r'",name="[^"]*",([^}]*)\}', txt)
    if not m:
        raise KeyError(ident)
    s = {k: float(v) for k, v in re.findall(r"(\w+)=(-?[\d.]+)", m.group(1))}
    s["w"], s["d"], s["height"] = s["sx"] / M, s["sz"] / M, s["h"] / M
    return s


def _local(s, X, Z):
    dx, dz = X - s["x"], Z - s["z"]
    c, sn = math.cos(s["yaw"]), math.sin(s["yaw"])
    lx = dx * c - dz * sn
    lz = dx * sn + dz * c
    return (lx / M, -lz / M)


def _clockwise(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a < 0 else ring[::-1]


def rings(ident):
    """이 슬롯에 속한 건물 윤곽들: [{ring: [(x, y)...] 시계 방향(kit.wf 로 걸으면 바깥이 왼쪽), h: 높이 m, base: 시작 높이 m, name}]"""
    s = slot(ident)
    out = []
    for line in open(os.path.join(DATA, "Heroes.luau"), encoding="utf8"):
        m = re.search(r"r=\{([^}]*)\}", line)
        if not m:
            continue
        v = [float(t) for t in m.group(1).split(",")]
        pts = [_local(s, v[i], v[i + 1]) for i in range(0, len(v), 2)]
        if abs(pts[0][0]) > s["w"] / 2 + 0.5 or abs(pts[0][1]) > s["d"] / 2 + 0.5:
            continue
        h = float(re.search(r"\{h=([\d.]+)", line).group(1)) / M
        b = re.search(r"[,{]m=([\d.]+)", line)
        n = re.search(r'n="([^"]*)"', line)
        out.append({"ring": _clockwise(pts), "h": h, "base": float(b.group(1)) / M if b else 0.0, "name": n.group(1) if n else None})
    return out


if __name__ == "__main__":
    import sys

    for ident in sys.argv[1:]:
        s = slot(ident)
        print(ident, f"{s['w']:.1f} x {s['d']:.1f} m, h {s['height']:.1f} m")
        for r in rings(ident):
            xs = [p[0] for p in r["ring"]]
            ys = [p[1] for p in r["ring"]]
            print(f"  {r['name']}: {len(r['ring'])} pts, h {r['h']:.1f}, base {r['base']:.1f}, x {min(xs):.1f}..{max(xs):.1f}, y {min(ys):.1f}..{max(ys):.1f}")
