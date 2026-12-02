# 랜드마크를 코드로 짓기 (Blender 파이썬)

Tripo가 뭉개는 복잡한 건물을 파이썬으로 직접 짓습니다. 건물 하나 = 스크립트 하나, 결과는 `assets/landmarks/<id>.glb`.

```bash
pip install bpy
```

```bash
python tools/blender/<건물>.py --nobake --render 폴더 --views front,back
```

```bash
python tools/blender/<건물>.py
```

- `--nobake`: 그림 굽기를 건너뛰는 빠른 확인(수십 초). GLB는 저장하지 않음
- `--render 폴더`: 확인용 그림 저장. `--views` 는 `front,back,west,south,top` 과 스크립트가 추가한 이름
- 옵션 없이 실행: 무늬·그늘을 메시마다 그림 한 장(1024)으로 굽고 GLB 저장 (몇 분)

## 좌표
- 단위 m, Z 가 위. **`kit_data.slot(id)` / `kit_data.rings(id)` 가 주는 좌표계로 지으면 게임 자리에 방향·크기가 그대로 맞음**
  (원점 = 슬롯 가운데, X = 슬롯의 sx 방향, Y = 로블록스 -Z 쪽). `python tools/blender/kit_data.py <id>` 로 윤곽 확인.
- `rings()` 는 실제 지도(OSM)의 바닥 윤곽과 부분별 높이. 시계 방향이라 `kit.wf(a, b)` 로 변을 따라가면 바깥이 왼쪽.

## 도구 (`kit.py`)
| 함수 | 무엇 |
|---|---|
| `Part(name)` | 메시 한 덩어리. 하나에 삼각형 1.8만 이하로 나눠 담기 |
| `wf(p0, p1, z)` | 벽 틀. u = 벽 따라, v = 위, w = 벽 안쪽(-w 가 튀어나옴) |
| `box`, `lbox`, `extrude` | 상자(세계 좌표 / 벽 좌표), 볼록 다각형 기둥. `bev=` 로 모서리 둥글림 |
| `strip`, `ring`, `circle`, `arch`, `arch_top` | 두 곡선 사이 띠, 고리, 원, 첨두·반원 아치 윤곽 |
| `window` | 첨두창(유리 + 테두리 + 창살) |
| `prism`, `cone`, `pyramid`, `ball`, `column` | 둥근 기둥·뿔·구슬·머리 달린 기둥 |
| `pinnacle`, `cross` | 작은 첨탑, 십자가 |
| `finish(parts, id)` | 짓기 → 굽기 → 저장 → 렌더 |

색은 `PALETTE` 의 이름으로 줍니다: `stone trim shade roof zinc lead glass pink gold dark green white red blue brick`.
`assets/textures/` 에 `stone.png roof.png zinc.png lead.png glass.png door.png iron.png` (이어 붙는 무늬)이 있으면 임시 무늬 대신 그 그림을 씁니다.

## 규칙
- 겹치는 조각은 그냥 겹쳐 둠(안 보이는 면은 상관없음). 조각마다 아주 조금씩 크기가 달라져 깜빡임이 안 생김.
- 큰 덩어리(버팀벽, 기둥, 띠)에만 `bev` 를 주기. 삼각형이 3~4배로 늘어남.
- 건물 전체 4만~7만 삼각형, 메시 하나 1.8만 이하.
