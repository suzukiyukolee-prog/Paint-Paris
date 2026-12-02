"""assets/landmarks/*.fit.json 을 모아 src/data/LandmarkFit.luau 를 만든다 (게임이 랜드마크를 제자리에 놓는 값)."""
import glob
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
rows = []
for path in sorted(glob.glob(os.path.join(ROOT, "assets", "landmarks", "*.fit.json"))):
    ident = os.path.basename(path)[: -len(".fit.json")]
    if not os.path.exists(os.path.join(ROOT, "assets", "landmarks", ident + ".glb")):
        continue
    f = json.load(open(path))
    rows.append(f'\t{ident} = {{ sizeX = {f["sizeX"]}, sizeZ = {f.get("sizeZ", 0)}, ox = {f["ox"]}, oz = {f["oz"]} }}, -- 삼각형 {f["tris"]}')
out = "-- 자동 생성 파일 (tools/blender/make_fit.py). 직접 고치지 마세요.\n-- 코드로 지은 랜드마크(assets/landmarks/<id>.glb)의 배치 값. 단위 스터드.\nreturn {\n" + "\n".join(rows) + "\n}\n"
open(os.path.join(ROOT, "src", "data", "LandmarkFit.luau"), "w", encoding="utf8").write(out)
print(out)
