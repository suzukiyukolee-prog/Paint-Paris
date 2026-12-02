# Paint Paris 만들 에셋 목록 (2D · 3D)

모든 회색 박스는 아래 이름의 에셋을 정해진 폴더에 넣으면 코드가 자동으로 바꿔 끼웁니다.
크기·면수 규칙은 [ASSETS.md](ASSETS.md)가 기준이고, 이 문서는 **무엇을 만들지**와 **어떻게 뽑을지**를 정리합니다.

> **복사해서 바로 쓰는 완성 프롬프트(3D 59개·2D 48개, 카툰 스타일, 3D·2D 각각 한 번에 복사)는 [PROMPTS.md](PROMPTS.md)**, 브랜드(색·글꼴·UI·카툰 규칙)는 [BRAND.md](BRAND.md)에 있어요. 아래 프롬프트는 요약본이에요.

- 우선순위: **P1** 게임 느낌을 바로 바꾸는 것 → **P2** 자주 보이는 것 → **P3** 있으면 좋은 것
- 개수 = 맵에 놓이는 수 (같은 에셋을 반복해서 씀)
- 지도에 실제 위치가 있는 것: 소품 5,514개, 랜드마크 18곳, 다리 14곳

---

## 3D 제작 흐름 (GPT 2D → Tripo 3D → Studio)

1. **GPT로 참고 이미지 만들기**: 아래 항목별 영어 프롬프트 + 공통 꼬리말을 붙여 씁니다.
   - 랜드마크·다리처럼 앞뒤가 다른 것은 **같은 대화에서 정면·왼쪽·뒤·오른쪽 4장**을 같은 스타일로 뽑아 Tripo의 멀티뷰(multiview)로 넘기면 모양이 더 정확합니다.
2. **Tripo**: 이미지 → 3D. 받은 뒤 **저폴리(smart low poly) / 면 수 제한**을 각 항목의 삼각형 예산에 맞춰 줄이고, 텍스처는 512 또는 1024.
3. **내보내기**: GLB(또는 FBX). 바닥판·그림자판이 붙어 나오면 지우세요.
4. **Studio**: 3D Importer로 가져오기 → Model 이름을 표의 **id**로 → 표의 **폴더**에 넣기.
   크기는 코드가 맞추고, 방향이 틀리면 Model 숫자 속성 `YawOffset`(90·180·270), 크기 미세 조정은 `ScaleMultiplier`.
5. 사람 모양(경찰)만 예외: Tripo 모델을 Studio **Avatar Setup**으로 R15 리그를 씌운 뒤 넣습니다.

### GPT 공통 꼬리말 (모든 3D 참고 이미지 프롬프트 끝에 붙이기)
```
single isolated object, centered, entire object fully visible with margin, plain pure white background,
three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane,
no people, no text, no logos, no watermark, realistic proportions, clean readable silhouette,
stylized realistic game asset reference, slightly simplified shapes, matte materials
```
- 정면도가 필요한 것(외벽 모듈)은 `three-quarter front view` 대신 `straight-on front orthographic elevation view`.
- 멀티뷰는 `front view` / `left side view` / `back view` / `right side view`로 바꿔 4번.

> Tripo Studio MCP가 이 환경에 연결되어 있어서, 원하시면 이미지만 주시면 제가 Tripo 생성·저폴리·내보내기까지 대신 돌릴 수도 있어요.

---

## 3D 목록

### A. 플레이어·경찰 (P1)

| id | 이름 | 폴더 | 크기 | 삼각형 | 메모 |
|---|---|---|---|---|---|
| `Skateboard` | 스케이트보드 | `ServerStorage/ParisAssets` | 길이 0.8m (자동 4.2스터드) | 1,500 | **길이 방향 = 앞뒤(Z)**. 바닥면이 평평하게 |
| `SprayCan` | 스프레이 캔 | `ServerStorage/ParisAssets` | 높이 0.2m (자동 1.4스터드) | 800 | 오른손에 붙음. 노즐이 위 |
| `Cop` | 경찰 | `ServerStorage/ParisAssets` | 사람 1.8m | 8,000 | **R15 리그 필요**(Avatar Setup). 짙은 남색 제복·모자, **실제 경찰 마크·글자 없이** |

```
Skateboard: a street skateboard, black grip tape top, worn hot pink wooden deck with a simple abstract
spray-paint splash graphic on the bottom, white urethane wheels, silver trucks
```
```
SprayCan: an aerosol spray paint can, matte black body with a hot pink cap and a blank color band label,
slightly scuffed metal
```
```
Cop: a stylized fictional city police officer character in A-pose, dark navy blue uniform jacket and trousers,
round flat-top kepi cap with a thin red band, black boots, white gloves, plain uniform without any badges,
emblems, flags or lettering, friendly cartoonish-realistic proportions
```

### B. 건물 외벽 모듈 (P1) — `ReplicatedStorage/ParisFacadeAssets`

세 개가 **모두** 있어야 바뀝니다. 폭 4m 기준으로 크기가 맞춰지니 **폭:높이 비율**을 지키세요. 정면이 -Z(길 쪽), 바닥 가운데가 기준.
Tripo로 뽑은 뒤 Blender에서 폭·높이를 딱 맞추는 걸 권합니다(이어 붙일 때 틈이 안 생기게).

| id | 이름 | 폭 × 높이 | 삼각형 | 메모 |
|---|---|---|---|---|
| `GroundBay` | 1층 상가 칸 | 4m × 4.7m | 600 | **벽 면 +0.2스터드 안은 평평하게**(그림판 자리) → 평평한 금속 셔터/벽. 위에 메자닌 작은 창 + 처마 띠 |
| `FloorBay` | 위층 한 층 칸 | 4m × 3m | 600 | 크림색 석회암, 프렌치 창 1개, 창틀·몰딩 |
| `RoofBay` | 망사르드 지붕 칸 | 4m × 4m | 600 | 회청색 아연판, 아래쪽 약 70° 가파름, 도머창 1개 |

```
GroundBay: one 4-meter-wide bay of a Parisian Haussmann building ground floor, cream limestone pilasters on
both sides, a flat closed grey metal roll-down shop shutter filling the lower part, a small mezzanine window
above it, a carved limestone cornice band on top, straight-on front orthographic elevation view
```
```
FloorBay: one 4-meter-wide by 3-meter-tall bay of a Parisian Haussmann apartment facade, cream limestone wall,
one tall French window with grey-blue frames and a small wrought iron guardrail, simple stone moulding below,
straight-on front orthographic elevation view
```
```
RoofBay: one 4-meter-wide section of a Parisian zinc mansard roof, steep blue-grey zinc lower slope with one
dormer window, short upper slope, terracotta chimney pot optional, straight-on front orthographic elevation view
```

### C. 거리 소품 (P1·P2) — `ReplicatedStorage/ParisPropAssets`

높이 기준으로 자동 크기 조절. 정면(-Z)이 도로 쪽.

| 순위 | id | 이름 | 실제 크기 (폭×깊이×높이 m) | 개수 | 삼각형 |
|---|---|---|---|---|---|
| P1 | `lamp` | 가로등 | 0.6 × 0.6 × 5 | 1,546 | 800 |
| P1 | `tree` | 플라타너스 | 8 × 8 × 14 | 2,414 | 2,500 |
| P1 | `bouquiniste` | 부키니스트 상자 | 2 × 0.75 × 0.8 | 700 | 300 |
| P1 | `metro` | 지하철 입구 (기마르) | 3 × 6 × 3.5 | 54 | 3,000 |
| P1 | `terrace` | 카페 테라스 세트 | 4 × 2.5 × 1 | 187 | 1,500 |
| P2 | `bench` | 벤치 | 1.8 × 0.6 × 0.8 | 479 | 400 |
| P2 | `morris` | 모리스 광고 기둥 | 1.5 × 1.5 × 4 | 24 | 1,200 |
| P2 | `kiosk` | 신문 가판대 | 2.6 × 2.6 × 3.6 | 12 | 1,500 |
| P2 | `wallace` | 월리스 분수 | 0.8 × 0.8 × 2.7 | 9 | 2,000 |
| P3 | `bike` | 공유 자전거 거치대 | 8 × 1.5 × 1.1 | 48 | 2,000 |
| P3 | `statue` | 조각상 | 1.5 × 1.5 × 4 | 37 | 2,500 |
| P3 | `fountain` | 광장 분수 | 4 × 4 × 2 | 4 | 2,000 |

```
lamp: a classic Parisian cast-iron street lamp post, dark green ornate fluted pole with a decorative base,
one glass lantern head on top, 19th-century style
```
```
tree: a mature London plane tree as found on Paris boulevards, mottled camouflage-pattern bark, tall straight
trunk, broad rounded canopy of large maple-like leaves, lowpoly-friendly leaf clusters
```
```
bouquiniste: a closed Parisian bouquiniste bookseller box, long dark green painted wooden box with a sloped
lid and metal hinges, as mounted on a stone parapet, padlock, no text
```
```
metro: an Art Nouveau Paris metro entrance in the style of Hector Guimard, dark green cast-iron railings with
organic plant-like curves around a stair opening, two curved lamp stems with orange-red glass lamps, an arched
yellow sign panel left blank (no letters)
```
```
terrace: a Parisian cafe terrace set, three small round marble bistro tables with black cast-iron bases and
six woven rattan bistro chairs in red and cream, arranged in a row
```
```
bench: a Parisian public bench, dark green cast-iron legs and armrests with wooden slat seat and backrest
```
```
morris: a Parisian Morris advertising column, dark green cylindrical column with a small domed zinc roof and
decorative top finial, poster area with blank generic colorful posters (no text)
```
```
kiosk: a traditional Parisian newspaper kiosk, dark green hexagonal booth with a rounded dome roof and
decorative crest, closed shutters, no text
```
```
wallace: a Wallace drinking fountain from Paris, dark green cast iron, four draped caryatid figures supporting
a small dome, on an octagonal base
```
```
bike: a row of four generic city share bicycles locked to a grey metal docking rack, plain grey and silver
bikes with baskets, no brand colors or logos
```
```
statue: a generic bronze statue of a 19th-century figure in a long coat standing on a simple stone pedestal,
green patina bronze
```
```
fountain: a small round stone plaza fountain, low circular basin with a central carved column and a small
upper bowl
```

### D. 다리 (P2) — `ServerStorage/ParisAssets`

바닥 넓이에 맞춰 크기가 정해지고 **물 높이부터** 세웁니다. 실제 비율이면 상판이 거리 높이에 맞아요(어긋나면 `YOffset` 속성).
걷는 면은 숨겨진 회색 발판이 그대로 맡으니 메시 충돌은 신경 쓰지 않아도 됩니다. **멀티뷰 4장** 권장, 삼각형 1만~2만.

| id | 다리 | 메모 (사진 참고해서 프롬프트 보정) |
|---|---|---|
| `Pont_Neuf` | 퐁뇌프 | P2 최우선(시작 지점). 시테섬 끝을 가로지르는 두 구간의 돌 아치, 반원형 돌출 벤치 자리 |
| `Pont_des_Arts` | 퐁데자르 | 보행자 전용 철 아치 + 나무 바닥 |
| `Pont_au_Change` | 퐁오샹주 | 돌 아치 |
| `Pont_Notre_Dame` | 퐁노트르담 | |
| `Pont_d_Arcole` | 퐁다르콜 | 철 아치 하나 |
| `Pont_Saint_Michel` | 퐁생미셸 | 돌 아치 |
| `Petit_Pont_Cardinal_Lustiger` | 프티퐁 | 짧은 돌 아치 |
| `Pont_au_Double` | 퐁오두블 | 철 아치 하나 |
| `Pont_de_l_Archeveche` | 퐁드라르슈베셰 | 돌 아치 |
| `Pont_Saint_Louis` | 퐁생루이 | 보행자 다리 |
| `Pont_Louis_Philippe` | 퐁루이필리프 | 돌 아치 |
| `Pont_Marie` | 퐁마리 | 돌 아치, 아치 사이 벽감 |
| `Pont_de_Sully` | 퐁드쉴리 | |
| `Pont_de_la_Tournelle` | 퐁드라투르넬 | |

```
<다리 이름>, Paris, a historic bridge over the Seine river, viewed from the river side so the arches and piers
are visible down to the waterline, cut off at the waterline (no water), with its parapets and lamp posts
```

### E. 랜드마크 (P2·P3) — `ServerStorage/ParisAssets`

바닥 넓이로 크기가 맞춰져요. **멀티뷰 4장** 필수. 큰 것은 탑·몸체·지붕을 따로 뽑아 Studio에서 합치세요(메시 하나당 삼각형 한도 약 2만, 올리기 전 확인).
⚠️ 표시는 현대 건축이라 게시 전 저작권 확인이 필요합니다.

| 순위 | id | 랜드마크 | 바닥 (m) | 삼각형 |
|---|---|---|---|---|
| P2 | `Cathedrale_Notre_Dame_de_Paris` | 노트르담 대성당 | 135 × 79 | 6만 (나눠서) |
| P2 | `Sainte_Chapelle` | 생트샤펠 | 42 × 18 | 2만 |
| P2 | `Hotel_de_ville` | 파리 시청 | 144 × 89 | 4만 |
| P2 | `Tour_Saint_Jacques` | 생자크 탑 | 13 × 12 | 1.5만 |
| P2 | `Palais_de_Justice_de_Paris` | 법원·콩시에르주리 | 221 × 211 | 5만 |
| P2 | `Palais_du_Louvre` | 루브르 궁 | 393 × 275 | 6만 (나눠서) |
| P3 | `Pyramide_du_Louvre` ⚠️ | 루브르 피라미드 | 37 × 37 | 5천 |
| P3 | `La_Samaritaine` | 사마리텐 (상호·로고 빼기) | 77 × 42 | 2만 |
| P3 | `Institut_de_France` | 프랑스 학사원 | 234 × 106 | 3만 |
| P3 | `Hotel_de_la_Monnaie` | 파리 조폐국 | 120 × 114 | 2만 |
| P3 | `Eglise_Saint_Germain_l_Auxerrois` | 생제르맹 로세루아 성당 | 78 × 40 | 2만 |
| P3 | `Eglise_Saint_Gervais` | 생제르베 성당 | 79 × 42 | 2만 |
| P3 | `Eglise_Saint_Sulpice` | 생쉴피스 성당 | 122 × 57 | 2만 |
| P3 | `Theatre_du_Chatelet` | 샤틀레 극장 | 92 × 45 | 1.5만 |
| P3 | `Theatre_de_la_Ville` | 테아트르 드 라 빌 | 48 × 46 | 1.5만 |
| P3 | `Centre_Georges_Pompidou` ⚠️ | 퐁피두 센터 | 167 × 66 | 2만 |
| P3 | `Hotel_de_Soubise` | 수비즈 저택 | 126 × 52 | 1.5만 |
| P3 | `Grands_Depots` | 그랑 데포 | 98 × 83 | 1만 |

```
<랜드마크 이름>, Paris, the complete building as a standalone architectural model, accurate overall massing
and roofline, simplified ornament suitable for a game, <front view | left side view | back view | right side view>
```

### F. 3D 개수 요약

| 묶음 | 종류 수 | 순위 |
|---|---|---|
| 플레이어·경찰 | 3 | P1 |
| 외벽 모듈 | 3 | P1 |
| 거리 소품 | 12 | P1 5 · P2 4 · P3 3 |
| 다리 | 14 | P2 |
| 랜드마크 | 18 | P2 6 · P3 12 |
| **합계** | **50** | |

---

## 2D 목록 (GPT로 바로 사용)

### G. 게임 페이지·브랜딩 (P1)

| id | 용도 | 크기 | 메모 |
|---|---|---|---|
| `icon` | 게임 아이콘 | 512 × 512 PNG | 작게 봐도 읽히게. 스프레이 캔 + 에펠탑 실루엣 대신 지붕선 정도 |
| `thumb_1~3` | 게임 썸네일 | 1920 × 1080 | 실제 플레이 화면 캡처 + 보정 권장 (가장 정확) |
| `logo` | 타이틀 로고 "PAINT PARIS" | 1024 × 512 투명 PNG | 그래피티 글씨체 느낌 + 파랑·하양·빨강 포인트 |

```
icon: square mobile game icon, a hot pink spray paint can spraying a colorful graffiti splash over a Parisian
zinc rooftop skyline at sunset, bold shapes, high contrast, no text, centered, rounded-square safe area
```
```
logo: graffiti-style wordmark reading "PAINT PARIS", chunky spray-paint letters in hot pink and yellow with a
navy outline, small blue-white-red drip accents, transparent background
```

### H. HUD 아이콘 (P2) — 투명 PNG 256 × 256, 단색 흰색(코드에서 색을 입힘)

| id | 용도 |
|---|---|
| `ic_spray` | 칠하기 버튼(모바일) |
| `ic_boost` | 부스트 버튼·게이지 |
| `ic_tag` | 태그(F) 버튼 |
| `ic_color` | 색 바꾸기 버튼 |
| `ic_heat` | 수배 표시 (경찰 모자 실루엣) |
| `ic_wall` | 내 작품(그린 벽) |
| `ic_star` | 점수 |

```
ic_<이름>: flat white glyph icon of <spray can | lightning bolt | graffiti tag scribble | paint palette |
police kepi cap silhouette | brick wall with a flag | star>, simple thick shapes, centered, transparent
background, no text, consistent stroke style across the set
```

### I. 재질 텍스처 (P2) — 이음매 없는(seamless) 1024 × 1024

Studio `MaterialService`에 **MaterialVariant**를 아래 이름으로 만들고 ColorMap에 넣으면, 그 재질 전체(지형 포함)에 자동 적용됩니다(`MapConfig.MaterialVariants`).
노멀맵·거칠기맵은 있으면 더 좋고, 없어도 됩니다.

| MaterialVariant 이름 | 기본 재질 | 쓰이는 곳 | 프롬프트 요지 |
|---|---|---|---|
| `ParisPave` | Cobblestone | 센강 아래 강변 | grey granite cobblestone setts, Paris quay |
| `ParisTrottoir` | Pavement | 보도 | light beige Paris sidewalk asphalt with fine grit |
| `ParisAsphalte` | Asphalt | 도로 | dark grey city asphalt with subtle wear |
| `ParisPierre` | Limestone | 건물·강둑·다리 | cream Lutetian limestone ashlar blocks |
| `ParisZinc` | Slate | 망사르드 지붕 | blue-grey zinc roofing standing seams |
| `ParisMetal` | Metal | 셔터·발코니 | grey corrugated metal roll-down shutter slats |

```
seamless tileable PBR albedo texture, <프롬프트 요지>, top-down orthographic, even flat lighting,
no shadows, no perspective, 1024x1024
```

### J. 포스터·간판 (P3)

| id | 용도 | 크기 | 메모 |
|---|---|---|---|
| `poster_1~4` | 모리스 기둥 포스터 | 1024 × 2048 | **가상의** 공연·서커스 포스터, 실제 상표·인물 없이 |
| `metro_sign` | 지하철 간판 | 2048 × 256 | "METROPOLITAIN" 아르누보 글씨 (지금은 기본 글꼴로 씀) |

### K. 2D 개수 요약

| 묶음 | 개수 | 순위 |
|---|---|---|
| 브랜딩 | 5 | P1 |
| HUD 아이콘 | 7 | P2 |
| 재질 텍스처 | 6 | P2 |
| 포스터·간판 | 5 | P3 |
| **합계** | **23** | |

---

## 연결 상태 (코드 쪽은 다 준비됨)

| 묶음 | 넣으면 자동 반영 | 비고 |
|---|---|---|
| 거리 소품 12 | ✅ | 플레이하면 바로 |
| 외벽 모듈 3 | ✅ | 셋 다 있어야 |
| 경찰·보드·캔 | ✅ | 경찰은 R15 리그 |
| 다리 14 · 랜드마크 18 | ✅ | 넣으면 서버가 맵을 새로 지음(조금 느려짐) |
| 재질 텍스처 6 | ✅ | MaterialVariant 이름만 맞추거나 `Images.luau`에 ID |
| 효과음 | ✅ | `GameConfig.Sounds`에 ID |
| 2D 이미지 48개 (아이콘·로고·핀·엠블럼·포스터·간판·로딩·마스코트) | ✅ | `src/shared/Images.luau`에 ID만 넣으면 ([ASSETS.md](ASSETS.md) 6-1) |
