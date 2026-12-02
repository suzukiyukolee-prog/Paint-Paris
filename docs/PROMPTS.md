# Paint Paris 에셋 프롬프트 — 한 번에 복사

3D 이미지를 다시 만들 때는 아래 **분리 제작 및 조립**과 **3D** 블록을 함께 적용해요. 2D 이미지는 2D 블록을 따로 복사해요.
- 각 덩어리 맨 앞에 GPT용 지시가 들어 있어요: 순서대로 한 장씩, 파일 이름 = id, 같은 카툰 스타일, 브랜드 색, **술·흡연·도박·상표·실존 인물 금지**.
- 3D는 받은 이미지를 Tripo로 넘겨요. `[4 VIEWS]` 표시는 정면·왼쪽·뒤·오른쪽 4장 → Tripo 멀티뷰.
- GPT가 중간에 멈추면 "이어서 다음 번호부터 계속" 이라고 하면 돼요.
- 넣을 폴더·면수 예산: [ASSET_LIST.md](ASSET_LIST.md), 브랜드: [BRAND.md](BRAND.md)

### 분리 제작 및 조립

참조 PNG는 [`assets/tripo-references`](../assets/tripo-references/)에 ID별로 저장해요. 이 절의 제작 규칙은 아래 기본 프롬프트에 우선해요.

#### 캐릭터와 손 소품

- `Cop`, `Tourist1`–`Tourist4`는 정면과 후면만 만들어요. 파일명은 `<ID>_front.png`, `<ID>_back.png`예요. 손에 소품이 있는 캐릭터는 양손을 비운 A포즈로 만들어요.
- `Tourist2_back`은 접힌 노란 후드를 가리고 배낭 위 청록색 롤이 끊기지 않게 보여요. 목에 걸린 카메라와 헤드폰, 등에 멘 배낭은 원래 캐릭터 구성에 포함해요.
- `Pijo`는 양쪽 날개를 비운 상태로 정면·왼쪽·후면·오른쪽을 만들어요. `metro`와 `wallace`도 같은 네 방향으로 제작해요. `metro`의 계단은 가로등 사이 입구에서 안쪽으로 내려가요.

| 분리 PNG ID | 조립 위치 |
| --- | --- |
| `FoldedMap` | `Tourist2` 손 |
| `BaguetteInBag` | `Tourist3` 팔 아래 |
| `Phone` | `Tourist4` 손 |
| `PijoSprayCan` | `Pijo` 날개 끝. 청록색 캔에 분홍·노랑 무늬가 들어가요. |

#### 카페 테라스

`terrace` 합본 대신 아래 네 부품을 한 장씩 만들어요. 테이블과 의자는 배치할 때 각각 3개와 6개를 인스턴스로 놓고, 커피잔과 크루아상은 원하는 테이블 위에 배치해요.

| 분리 PNG ID | 부품 |
| --- | --- |
| `BistroChair` | 분홍·크림 격자 무늬 라탄 의자 한 개 |
| `BistroTable` | 상판이 빈 원형 대리석 테이블 한 개 |
| `CoffeeCup` | 커피를 담은 잔과 받침 한 세트 |
| `Croissant` | 접시 없이 크루아상 한 개 |

#### 퐁 드 쉴리

- `Pont_de_Sully`에는 교량 본체, 석재 기둥과 가로등을 포함해요. 상판 양쪽의 금속 난간 칸은 비워요.
- `Pont_de_Sully_Railing`은 타원 무늬가 반복되는 네이비 금속 난간 한 칸이에요. 필요한 만큼 복제해서 양쪽 석재 기둥 사이에 넣어요.

#### 노트르담 대성당

`Cathedrale_Notre_Dame_de_Paris` 합본 대신 아래 부품을 각각 만들어요. 벽과 지붕을 본당 한 칸 너비에 맞춰 반복하고, 버트레스는 양쪽 벽의 지정 위치에 붙여요.

| 분리 PNG ID | 부품과 조립 위치 |
| --- | --- |
| `NotreDame_WestFacade` | 출입구 세 개와 장미창이 있는 서쪽 정면 하부 |
| `NotreDame_BellTower` | 정면 하부 위 양쪽에 하나씩 배치하는 사각 종탑 |
| `NotreDame_NaveBay` | 본당 양옆을 따라 반복하는 벽 한 칸 |
| `NotreDame_FlyingButtress` | 본당과 후진 바깥을 지지하는 아치와 외측 기둥 한 쌍 |
| `NotreDame_NaveRoof` | 본당 벽을 따라 반복하는 박공지붕 한 칸 |
| `NotreDame_Transept` | 본당과 후진 사이에 직각으로 만나는 가로 건물과 지붕 교차부 |
| `NotreDame_Apse` | 트랜셉트 뒤에 연결하는 다각형 후진 |
| `NotreDame_Spire` | 지붕 교차부 위에 올리는 중앙 첨탑 |

### Tripo로 넘길 때 확인
1. 물체가 하나만, 잘린 데 없이 다 보이는지
2. 흰 배경에 바닥·그림자·글자가 없는지
3. `[4 VIEWS]` 4장이 같은 디자인인지 (다르면 정면 한 장만으로 진행)
4. Tripo에서 면 수를 예산 이하로(저폴리), 텍스처 512(소품)·1024(큰 것)
5. GLB → Studio 3D Importer → Model 이름을 id로 → 폴더에 넣기
6. 경찰·관광객·마스코트는 Studio Avatar Setup으로 R15 리그를 씌운 뒤 넣기

---

## 3D — 59개 (한 번에 복사)

```
Create the following 59 images one at a time, in this order, each as a separate image.
Each image is a reference picture that will be converted into a 3D model with Tripo, so show exactly one object, fully visible, on a plain pure white background, with no ground, no shadow and no text.
Keep one consistent chunky cartoon style across all images (brand colors: pink #FF3D7F, yellow #FFD23F, cyan #3FD6E0, navy #1B1E3A, cream #FFF4E0).
Name each image with its id.
For items marked [4 VIEWS], make four images of the identical design: front view, left side view, back view, right side view.
Never show alcohol (no wine, beer, cocktails, bottles or bars), smoking, or gambling (no playing cards, dice, poker chips, slot machines or betting). No real brands, logos, readable signs, real people, flags or real police insignia.

1. Skateboard — A single street skateboard as a chunky stylized cartoon 3D game asset reference: popsicle-shaped maple deck with upturned nose and tail, black grip tape on top, hot pink painted underside with an abstract spray-paint splash graphic, silver aluminum trucks, white urethane wheels. Isolated object centered on a plain pure white background, entire object visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no text, no logos, playful slightly exaggerated cartoon proportions, clean silhouette, chunky stylized cartoon game style with smooth simple surfaces.

2. SprayCan — A single aerosol spray paint can as a chunky stylized cartoon 3D game asset reference: cylindrical metal can with a domed top, hot pink plastic cap removed and a white actuator nozzle visible on top, matte black body with a blank wide color band label (no text), light scuffs and a few paint drips down the side. Isolated object centered on a plain pure white background, entire object visible, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos, clean silhouette, chunky stylized cartoon 3D game asset with smooth simple surfaces and soft hand-painted colors.

3. Cop [4 VIEWS] — A full-body stylized fictional city police officer character for a game, standing in a neutral A-pose with arms slightly away from the body, dark navy blue fitted uniform jacket and trousers, short round flat-topped kepi cap with a thin red band and black visor, black leather boots, white gloves, black belt with a plain pouch, cute chunky cartoon proportions with a slightly big head and short body, simple smooth shapes, no badges, no emblems, no flags, no lettering on the uniform. Isolated on a plain pure white background, entire body visible head to toe with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos.

4. Tourist1 [4 VIEWS] — A full-body stylized tourist character for a game in a neutral A-pose: middle-aged person wearing a beige trench coat, light blue jeans, white sneakers, a striped scarf, a small camera hanging on a strap around the neck, a sun hat. Cute chunky cartoon proportions with a slightly big head and short body, simple smooth shapes, plain clothing with no logos or text. Isolated on a plain pure white background, entire body visible head to toe, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane.

5. Tourist2 [4 VIEWS] — A full-body stylized young backpacker character for a game in a neutral A-pose: teenager or young adult with a bright yellow raincoat, black shorts over leggings, chunky hiking shoes, a large teal backpack, a folded paper map in one hand. Cute chunky cartoon proportions with a slightly big head and short body, simple smooth shapes, plain clothing with no logos or text. Isolated on a plain pure white background, entire body visible head to toe, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane.

6. Tourist3 [4 VIEWS] — A full-body stylized Parisian local character for a game in a neutral A-pose: person in a navy and white striped long-sleeve shirt, black slim trousers, a dark beret, red scarf, carrying a baguette in a paper bag under one arm. Cute chunky cartoon proportions with a slightly big head and short body, simple smooth shapes, plain clothing with no logos or text. Isolated on a plain pure white background, entire body visible head to toe, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane.

7. Tourist4 [4 VIEWS] — A full-body stylized street-art fan character for a game in a neutral A-pose: young adult with a paint-splattered denim jacket, a colorful hoodie underneath, cargo pants, high-top sneakers, headphones around the neck, holding a phone in one hand. Cute chunky cartoon proportions with a slightly big head and short body, simple smooth shapes, plain clothing with no logos or text. Isolated on a plain pure white background, entire body visible head to toe, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane.

8. Pijo [4 VIEWS] — Pijo, the mascot of a graffiti skateboarding game, as a chunky stylized cartoon 3D character reference: a round, cheerful Parisian pigeon street artist with blue-grey feathers and an iridescent green-purple neck, a hot pink (#FF3D7F) beret tilted to one side, a sunny yellow (#FFD23F) scarf, a spray paint can held in one wing, small chunky high-top sneakers, big expressive eyes and a confident grin, standing in a neutral A-pose with wings slightly open. Cute chunky cartoon proportions with a big head and short body, simple smooth shapes, soft hand-painted colors. Isolated on a plain pure white background, entire body visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos.

9. GroundBay — One single 4-meter-wide by 4.7-meter-tall bay of a Parisian Haussmann building ground floor as a chunky stylized cartoon 3D game asset reference: cream limestone pilasters on both sides with horizontal rusticated grooves, a completely flat closed light-grey metal roll-down shop shutter filling the lower 4 meters between the pilasters, a small rectangular mezzanine window above it, a carved limestone cornice band along the top edge. Straight-on front orthographic elevation view, the bay isolated on a plain pure white background, entire bay visible with margin, soft even lighting, no cast shadow, no ground plane, no people, no text, no logos, no signs.

10. FloorBay — One single 4-meter-wide by 3-meter-tall bay of a Parisian Haussmann apartment facade as a chunky stylized cartoon 3D game asset reference: smooth cream limestone wall, one tall French double window in the center with grey-blue painted frames and small glass panes, a low black wrought-iron guardrail across the window, a simple carved stone moulding under the window and a thin stone band along the bottom edge. Straight-on front orthographic elevation view, isolated on a plain pure white background, entire bay visible with margin, soft even lighting, no cast shadow, no ground plane, no text.

11. RoofBay — One single 4-meter-wide section of a Parisian zinc mansard roof as a chunky stylized cartoon 3D game asset reference: very steep blue-grey zinc lower slope with vertical standing seams, one small dormer window with a curved stone surround in the center, a short shallow upper slope on top, a small terracotta chimney pot at the back. Straight-on front orthographic elevation view, isolated on a plain pure white background, entire section visible with margin, soft even lighting, no cast shadow, no ground plane, no text.

12. lamp — A single classic Parisian cast-iron street lamp post as a chunky stylized cartoon 3D game asset reference: dark green ornate fluted column on a decorative square base, slim decorative collar halfway up, one hexagonal glass lantern head with a small dark green crown on top, 19th-century style, about 5 meters tall. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos, clean silhouette, chunky stylized cartoon 3D game asset with smooth simple surfaces and soft hand-painted colors.

13. tree — A single mature London plane tree as found along Paris boulevards, as a chunky stylized cartoon 3D game asset reference: tall straight trunk with mottled grey, olive and cream camouflage-pattern bark, branches starting about 4 meters up, broad rounded canopy made of a few large clumps of maple-like green leaves, suitable for low-poly leaf cards. Isolated on a plain pure white background, entire tree visible with margin, three-quarter front view at eye level, soft even lighting, no cast shadow, no ground plane, no tree grate, no text.

14. bench — A single Parisian public bench as a chunky stylized cartoon 3D game asset reference: dark green cast-iron legs and curved armrests, wooden slat seat and backrest painted dark green, 1.8 meters long. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos, chunky stylized cartoon 3D game asset with smooth simple surfaces and soft hand-painted colors.

15. metro [4 VIEWS] — A single Art Nouveau Paris metro station entrance in the style of Hector Guimard as a chunky stylized cartoon 3D game asset reference: dark green cast-iron balustrade with flowing organic plant-like curves surrounding a rectangular stair opening on three sides, two tall curved lamp stems shaped like plant stalks at the front corners each holding an orange-red glass lamp bud, a horizontal arched sign frame between them with a blank pale yellow panel (no letters), stairs descending into the ground at the back. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos.

16. terrace — A single Parisian cafe terrace set as one chunky stylized cartoon 3D game asset reference: three small round bistro tables with white marble tops, only coffee cups and croissants on them and black cast-iron bases arranged in a row, six woven rattan bistro chairs with red and cream woven seats facing outward toward the viewer, compact arrangement about 4 meters wide. Isolated on a plain pure white background, entire set visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no umbrellas, no text, no logos.

17. bouquiniste — A single closed Parisian bouquiniste bookseller box as a chunky stylized cartoon 3D game asset reference: long rectangular dark green painted wooden box with a slightly sloped closed lid, metal hinges and a padlock on the front, small brackets underneath for mounting on a stone parapet, weathered paint. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no posters.

18. morris — A single Parisian Morris advertising column as a chunky stylized cartoon 3D game asset reference: dark green cylindrical column about 4 meters tall with a decorative base ring, a wide band of blank generic colorful abstract posters (no text) around the middle, a small dark green scalloped canopy and a domed zinc roof with a decorative finial on top. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos.

19. kiosk — A single traditional Parisian newspaper kiosk as a chunky stylized cartoon 3D game asset reference: dark green hexagonal wooden booth with closed slatted shutters, small decorative frieze under the roof, a rounded scalloped dome roof with a crest ornament on top, about 3.6 meters tall. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text, no logos, no newspapers.

20. wallace [4 VIEWS] — A single Wallace drinking fountain from Paris as a chunky stylized cartoon 3D game asset reference: dark green cast iron, an octagonal stepped base, four draped female caryatid figures standing back to back holding up a small dome decorated with dolphins and a pointed top, about 2.7 meters tall. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no water, no text.

21. bike — A single row of four generic city share bicycles docked in a low grey metal docking rack as one chunky stylized cartoon 3D game asset reference: plain grey and silver step-through bikes with front baskets, identical bikes side by side, about 8 meters wide, no brand colors, no logos, no text. Isolated on a plain pure white background, entire set visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane.

22. statue — A single generic bronze statue on a pedestal as a chunky stylized cartoon 3D game asset reference: a 19th-century figure in a long frock coat standing in a thoughtful pose with one hand on the chest, green patina bronze, on a simple square light stone pedestal with a plain moulded top, about 4 meters tall in total. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no plaque text.

23. fountain — A single small round stone plaza fountain as a chunky stylized cartoon 3D game asset reference: low circular light limestone basin about 4 meters wide, a carved central column holding a small upper bowl, simple classical mouldings, no water. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no text.

24. Ledge — A single long rectangular polished grey granite skate ledge block as a chunky stylized cartoon 3D game asset reference: 6 meters long, 1 meter deep, 0.7 meters tall, with a metal angle-iron edge protecting the top front corner, slightly scuffed and waxed edge marks. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no graffiti, no text.

25. Rail — A single flat skate rail as a chunky stylized cartoon 3D game asset reference: a 7-meter-long round steel tube rail about 0.8 meters high supported by three short square posts with flat base plates, dark grey painted metal with worn shiny grind marks on top. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view at eye level, soft even studio lighting, no cast shadow, no ground plane, no text.

26. Kicker — A single small wooden skate kicker ramp as a chunky stylized cartoon 3D game asset reference: a short wedge-shaped launch ramp 2 meters wide and 2.3 meters long rising to 0.7 meters high, smooth plywood riding surface with a steel plate lip at the bottom edge, dark painted side panels. Isolated on a plain pure white background, entire object visible with margin, three-quarter side view at eye level showing the slope profile, soft even studio lighting, no cast shadow, no ground plane, no text.

27. ManualPad — A single low concrete skate manual pad as a chunky stylized cartoon 3D game asset reference: a flat rectangular smooth light grey concrete block 3.3 meters long, 2 meters wide and 0.27 meters tall with steel-edged top corners. Isolated on a plain pure white background, entire object visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no text.

28. Pont_Neuf — The Pont Neuf bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): the oldest stone bridge of Paris, two spans of round semicircular pale limestone arches (seven arches on the longer span and five on the shorter span) meeting at a small island tip in the middle, semicircular half-moon bastions with stone benches projecting above every pier, a row of carved grotesque mask heads (mascarons) under the cornice, solid stone parapets and classic street lamps on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars, no text.

29. Pont_des_Arts — The Pont des Arts pedestrian bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): seven slender dark steel arches resting on narrow stone piers, a flat wooden plank walking deck, simple dark green metal railings with thin vertical bars, a few benches on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no padlocks, no text.

30. Pont_au_Change — The Pont au Change bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a stone road bridge with three wide elliptical pale limestone arches, a carved imperial letter-N monogram inside a laurel wreath above each pier, plain stone parapets and classic lamp posts on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

31. Pont_Notre_Dame — The Pont Notre-Dame road bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a wide central low steel arch flanked by two smaller pale limestone masonry arches, solid stone piers, plain parapet railings and lamp posts on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

32. Pont_d_Arcole — The Pont d'Arcole bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a single long, very low and flat dark iron arch spanning the whole river with an open latticed spandrel, stone abutments at both ends, simple metal railings and lamp posts on the deck, cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

33. Pont_Saint_Michel — The Pont Saint-Michel bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a stone road bridge with three segmental pale limestone arches, a carved imperial letter-N monogram inside a laurel wreath on each pier, plain stone parapets and lamp posts on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

34. Petit_Pont_Cardinal_Lustiger — The Petit-Pont bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a short stone road bridge with a single wide segmental pale limestone arch, plain stone parapets and a pair of lamp posts on the deck, cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

35. Pont_au_Double — The Pont au Double bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a short bridge with a single low cast-iron arch with decorative circles in the spandrels, stone abutments, ornate cast-iron railings and lamp posts, cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

36. Pont_de_l_Archeveche — The Pont de l'Archeveche bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a narrow stone road bridge with three segmental pale limestone arches of slightly different sizes, plain stone parapets and lamp posts on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

37. Pont_Saint_Louis — The Pont Saint-Louis pedestrian bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a single shallow steel arch bridge linking two islands, slim dark grey steel girder deck, simple metal railings and a few lamp posts, stone abutments at both ends, cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people.

38. Pont_Louis_Philippe — The Pont Louis-Philippe bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a stone road bridge with three segmental pale limestone arches, smooth curved spandrels, plain stone parapets and lamp posts on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

39. Pont_Marie — The Pont Marie bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): an old 17th-century stone road bridge with five round arches of slightly different sizes, an empty arched niche carved into each pier, rough weathered pale limestone, plain stone parapets and lamp posts on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

40. Pont_de_Sully — The Pont de Sully bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a long bridge combining low dark cast-iron arches with stone masonry arches and piers, iron railings and lamp posts on the deck, piers cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

41. Pont_de_la_Tournelle — The Pont de la Tournelle bridge in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a single wide asymmetric stone arch in pale limestone, with a tall slender stone pylon rising from the parapet on one side topped by a standing statue of a woman (Sainte Genevieve), plain stone parapets and lamp posts, cut off at the waterline with no water. Isolated on a plain pure white background, entire bridge visible with margin, three-quarter front view from slightly above at river level, soft even studio lighting, no cast shadow, no ground plane, no people, no cars.

42. Cathedrale_Notre_Dame_de_Paris — Notre-Dame de Paris cathedral as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): French Gothic cathedral in pale cream limestone, west facade with two massive square flat-topped bell towers without spires, three deep pointed portals at the base, a row of statues in a gallery above the portals, a large round rose window in the center, long nave with flying buttresses along both sides, steep lead-grey roof, slender lead-covered spire at the crossing, rounded apse at the east end with radiating flying buttresses. Cartoon-simplified ornament, recognizable overall massing and roofline. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no trees, no text.

43. Sainte_Chapelle — Sainte-Chapelle in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a tall narrow French Gothic royal chapel, very tall pointed stained-glass windows filling almost all the walls between slim buttresses with pinnacles, a large rose window on the west facade above a two-level porch, a steep blue-grey slate roof with a decorative ridge crest, a slender gilded spire rising from the middle of the roof. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

44. Palais_de_Justice_de_Paris — The Conciergerie and Palais de Justice in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a long medieval Gothic palace front facing the river with three round stone towers topped by tall conical blue-grey slate roofs, a square clock tower with a large ornate gilded clock at one corner, steep slate roofs with dormers, and a large classical courthouse complex behind with a columned entrance facade and grand staircase. Cartoon-simplified ornament, recognizable overall massing. Isolated on a plain pure white background, entire complex visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

45. Hotel_de_ville — The Hotel de Ville (city hall) of Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a large Neo-Renaissance palace in pale limestone, richly decorated main facade with rows of statues in niches, tall arched windows, a central campanile clock tower with a clock face and an ornate top, corner pavilions with steep blue-grey slate roofs and decorative ridge crests, many dormer windows, empty flagpoles without flags. Cartoon-simplified ornament, recognizable overall massing. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

46. Tour_Saint_Jacques — The Tour Saint-Jacques in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a single freestanding square Flamboyant Gothic bell tower about 52 meters tall in white limestone, tall pointed arched openings, ornate carved pinnacles and gargoyles at the top corners, a stone statue of a pilgrim saint standing on the top platform, a small stair turret on one side. Cartoon-simplified ornament. Isolated on a plain pure white background, entire tower visible with margin, three-quarter front view from slightly below, soft even studio lighting, no cast shadow, no ground plane, no people, no park.

47. Palais_du_Louvre — The Louvre Palace in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a vast French Renaissance and classical royal palace in pale limestone, long wings around large courtyards, a square courtyard with ornate facades, tall corner pavilions with steep blue-grey slate mansard roofs and sculpted pediments, rows of tall windows separated by pilasters, decorative ridge crests and dormers. Cartoon-simplified ornament, recognizable overall massing and roofline, no glass pyramid. Isolated on a plain pure white background, entire palace visible with margin, three-quarter front view from high above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

48. Pyramide_du_Louvre — A large square-based glass and steel pyramid about 21 meters tall as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a diamond-pattern grid of clear glass panes held by thin dark steel frames, square base, sharp apex. Isolated on a plain pure white background, entire structure visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no pools, no people.

49. La_Samaritaine — A large early-20th-century Paris department store building facing the river as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): Art Deco pale stone facade with stepped upper floors and rounded corner towers, tall vertical window bays, combined with an Art Nouveau side facade with a green metal and glass frame and colorful floral enamel panels, no store name, no lettering, no logos. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people.

50. Institut_de_France — The Institut de France in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a French Baroque building in pale limestone with a central chapel crowned by a large lead-grey dome with a small gilded lantern on top, a classical columned portico with a triangular pediment under the dome, two curved concave wings embracing a small square in front, ending in square corner pavilions with slate roofs. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

51. Hotel_de_la_Monnaie — The Hotel de la Monnaie (Paris Mint) as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a long 18th-century neoclassical palace facade in pale limestone facing the river, a projecting central section with a ground-floor arcade, six Ionic columns above and a row of standing statues on the attic, regular rows of tall windows, a flat balustraded roofline with blue-grey slate behind. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

52. Eglise_Saint_Germain_l_Auxerrois — The church of Saint-Germain-l'Auxerrois in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a Gothic parish church in pale limestone with a Flamboyant Gothic porch of five pointed arches across the west front, a large rose window above it, steep slate roofs, pointed side windows with buttresses, and a square Romanesque bell tower rising beside the choir. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

53. Eglise_Saint_Gervais — The church of Saint-Gervais-Saint-Protais in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a tall Gothic church with a classical west facade made of three stacked levels of paired columns (Doric at the bottom, Ionic in the middle, Corinthian on top) and a curved pediment at the top, a tall Gothic nave with flying buttresses and a steep slate roof behind, a square bell tower at the side. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

54. Eglise_Saint_Sulpice — The church of Saint-Sulpice in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a huge classical church in pale limestone, a west facade with a two-storey colonnade (Doric columns below and Ionic columns above), two square towers of slightly different height and finish on either side, a long nave with a slate roof behind. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no fountain, no text.

55. Theatre_du_Chatelet — The Theatre du Chatelet in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a Second Empire theatre building in pale limestone with a ground-floor arcade of tall round arches across the front, a loggia of arched windows with columns on the upper floor, sculpted panels between the arches, a balustrade and steep slate roof with a central raised section. Cartoon-simplified ornament, no lettering. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

56. Theatre_de_la_Ville — The Theatre de la Ville in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a Second Empire theatre in pale limestone with an arcade of round arches on the ground floor across the front, arched upper windows with columns, a decorated attic, a balustrade and a slate roof. Cartoon-simplified ornament, no lettering or banners. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

57. Centre_Georges_Pompidou — A high-tech museum building as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a large rectangular steel frame building with all its structure and service pipes on the outside, big colored pipes in blue, green, yellow and red on the back facade, a transparent tube escalator zigzagging diagonally up the front facade, glass curtain walls behind white steel trusses. Cartoon-simplified. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

58. Hotel_de_Soubise — The Hotel de Soubise in Paris as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): an 18th-century aristocratic townhouse in pale limestone with a large horseshoe-shaped courtyard surrounded by a covered colonnade of paired columns, a main classical facade with a columned central section, a triangular pediment with statues on top, tall windows and a slate roof. Cartoon-simplified ornament. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text.

59. Grands_Depots — A low 19th-century Parisian commercial building as a standalone chunky stylized cartoon 3D architectural model reference (simplified bold shapes, clean bright colors, soft hand-painted textures, no grime): a single-storey pale stone and iron structure with a long row of large arched openings, a glazed iron and glass roof, simple cornice. Cartoon-simplified. Isolated on a plain pure white background, entire building visible with margin, three-quarter front view from slightly above, soft even studio lighting, no cast shadow, no ground plane, no people, no text, no signs.
```

---

## 2D — 48개 (한 번에 복사)

```
Create the following 48 images one at a time, in this order, each as a separate image at the size given.
Keep one consistent playful cartoon style across all images: bold thick dark navy outlines, flat bright colors with soft simple shading (brand colors: pink #FF3D7F, yellow #FFD23F, cyan #3FD6E0, navy #1B1E3A, cream #FFF4E0).
Name each image with its id. Use a transparent background where the item says so.
Never show alcohol (no wine, beer, cocktails, bottles or bars), smoking, or gambling (no playing cards, dice, poker chips, slot machines or betting). No real brands, logos, readable signs, real people, flags or real police insignia.

1. icon (512 × 512) — Square mobile game icon for a graffiti skateboarding game set in Paris: a hot pink spray paint can in the foreground spraying a bright burst of pink, yellow and cyan paint, a skateboard tilted behind it, a silhouette of Parisian zinc rooftops and chimneys at sunset in the background, bold simple cartoon shapes, thick dark navy (#1B1E3A) outlines, flat bright colors, high contrast, readable at small size, centered composition inside a rounded-square safe area, no text, no letters.

2. logo (1024 × 512, 투명 배경) — Graffiti-style game title wordmark reading exactly "PAINT PARIS", chunky rounded cartoon letters in the Luckiest Guy style filled with hot pink (#FF3D7F), a thick dark navy (#1B1E3A) outline and a cream (#FFF4E0) outer outline, glossy cartoon highlights, small sunny yellow (#FFD23F) paint drips falling from the bottom of a few letters, slight playful 3-degree tilt, centered, transparent background, no other text.

3. mascot_sheet (2048 × 1024, 투명 배경) — Character sheet of Pijo, the cartoon mascot of a graffiti skateboarding game set in Paris: a round cheerful pigeon street artist with blue-grey feathers, a hot pink (#FF3D7F) beret, a sunny yellow (#FFD23F) scarf and chunky high-top sneakers. Six poses in a row: waving hello, spraying paint with a spray can, riding a skateboard, giving a thumbs-up wing, holding a big pink heart, startled and running from a whistle. Bold thick dark navy (#1B1E3A) outlines, flat bright cartoon colors with simple soft shading, consistent proportions in every pose, transparent background, no text.

4. mascot_tip (512 × 512, 투명 배경) — Cartoon bust portrait of Pijo, a round cheerful pigeon street artist mascot with blue-grey feathers, a tilted hot pink (#FF3D7F) beret and a sunny yellow (#FFD23F) scarf, pointing up with one wing as if giving a helpful tip, big friendly eyes, bold thick dark navy (#1B1E3A) outlines, flat bright colors with simple soft shading, centered, transparent background, no text.

5. thumb_1 (1920 × 1080) — Wide game promo illustration: a teenage street artist on a skateboard spray-painting a huge colorful mural on the grey metal shop shutters of a cream Haussmann building in Paris at golden hour, zinc mansard roofs above, the Seine and a stone bridge in the background, paint mist glowing in the sunlight, bright playful cartoon 3D game look with thick dark navy outlines and soft cel-shaded lighting, dynamic low camera angle, no text, no logos, no real brands.

6. thumb_2 (1920 × 1080) — Wide game promo illustration: a skateboarder grinding along a stone parapet beside the Seine in Paris while two cartoonish police officers in navy uniforms and kepi caps chase behind, yellow vision cones on the ground, motion blur and speed lines, Notre-Dame towers in the distance, dusk light with pink and blue sky, energetic playful cartoon 3D game look with thick dark navy outlines and soft cel-shaded lighting, no text, no logos, no real police insignia.

7. thumb_3 (1920 × 1080) — Wide game promo illustration: a finished colorful graffiti mural on a Parisian street wall with a crowd of cheerful tourists taking photos, floating pink heart like icons rising from the crowd, the artist on a skateboard proudly holding a spray can, cafe terrace with rattan chairs and coffee cups nearby, warm afternoon light, bright playful cartoon 3D game look with thick dark navy outlines and soft cel-shaded lighting, no text, no logos, no real brands.

8. loading (1920 × 1080) — Wide illustrated loading screen background: top-down stylized map of central Paris along the Seine with the two islands, bridges and the Louvre, painted like a graffiti mural with spray paint textures, drips and splashes in hot pink, yellow, cyan and green over a dark navy background, empty space in the lower third for a progress bar, no text, no letters.

9. ic_spray — Flat white glyph icon of an aerosol spray can tilted 30 degrees with three short spray lines coming from the nozzle, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

10. ic_boost — Flat white glyph icon of a lightning bolt over two speed lines, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

11. ic_tag — Flat white glyph icon of a quick graffiti signature scribble with a star spark at the end, simple thick rounded shapes, centered, transparent background, single color pure white, no readable letters, consistent bold stroke style for a game icon set.

12. ic_color — Flat white glyph icon of a painter's palette with four round paint wells, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

13. ic_undo — Flat white glyph icon of a curved arrow turning back to the left, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

14. ic_precision — Flat white glyph icon of a magnifying glass with a thin crosshair inside the lens, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

15. ic_nozzle_fine — Flat white glyph icon of a spray nozzle cap emitting one very thin straight line, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

16. ic_nozzle_medium — Flat white glyph icon of a spray nozzle cap emitting a medium soft round dot, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

17. ic_nozzle_fat — Flat white glyph icon of a spray nozzle cap emitting a large soft round cloud, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

18. ic_nozzle_ultra — Flat white glyph icon of a wide flat spray nozzle cap emitting a broad horizontal band of mist, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

19. ic_opacity — Flat white glyph icon of a single paint drop half solid and half outlined, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

20. ic_distance — Flat white glyph icon of a small dot and a large soft circle connected by a double-headed arrow, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

21. ic_like — Flat white glyph icon of a bold rounded heart with a small sparkle on its upper right, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

22. ic_heat — Flat white glyph icon of a round flat-topped police kepi cap seen from the front with a small siren light above it, simple thick rounded shapes, centered, transparent background, single color pure white, no badge, no text, consistent bold stroke style for a game icon set.

23. ic_map — Flat white glyph icon of a folded paper map with a location pin, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

24. ic_metro — Flat white glyph icon of an Art Nouveau metro entrance arch with two curved lamp stems, simple thick rounded shapes, centered, transparent background, single color pure white, no letters, consistent bold stroke style for a game icon set.

25. ic_trick — Flat white glyph icon of a skateboard flipping in the air with a curved motion arrow around it, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

26. ic_star — Flat white glyph icon of a bold five-pointed star with a small paint drip at the bottom point, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

27. ic_artwork — Flat white glyph icon of a small framed wall with a spray-painted swirl inside it, simple thick rounded shapes, centered, transparent background, single color pure white, no text, consistent bold stroke style for a game icon set.

28. pin_metro — Small round map marker pin for a game map: dark green circle with a cream Art Nouveau metro arch symbol inside, thin white outline, subtle drop shadow, centered, transparent background, no letters.

29. pin_spot — Small round map marker pin for a game map: hot pink circle with a white skateboard symbol inside, thin white outline, subtle drop shadow, centered, transparent background, no text.

30. pin_art — Small round map marker pin for a game map: sunny yellow circle with a red heart and a tiny spray splash inside, thin white outline, subtle drop shadow, centered, transparent background, no text.

31. pin_me — Small map arrow marker for a game map: bright yellow rounded triangle arrow pointing up with a dark navy outline, subtle glow, centered, transparent background, no text.

32. zone_cite — Round graffiti sticker emblem for a game zone: a stylized Gothic cathedral facade with two square towers drawn with bold spray-paint lines in hot pink and cream on a dark navy circle, drips and splatter around the edge, thick white sticker border, centered, transparent background, no text.

33. zone_stlouis — Round graffiti sticker emblem for a game zone: a small island with a row of elegant old townhouses and a scoop of ice cream on top, bold spray-paint lines in purple and cream on a dark navy circle, drips and splatter around the edge, thick white sticker border, centered, transparent background, no text.

34. zone_louvre — Round graffiti sticker emblem for a game zone: a stylized classical palace pavilion with a mansard roof and a theatre arch, bold spray-paint lines in sunny yellow and cream on a dark navy circle, drips and splatter around the edge, thick white sticker border, centered, transparent background, no text.

35. zone_marais — Round graffiti sticker emblem for a game zone: a stylized city hall clock tower and a narrow medieval street sign post, bold spray-paint lines in cyan and cream on a dark navy circle, drips and splatter around the edge, thick white sticker border, centered, transparent background, no text.

36. zone_germain — Round graffiti sticker emblem for a game zone: a cafe table with a coffee cup and a church tower behind, bold spray-paint lines in lime green and cream on a dark navy circle, drips and splatter around the edge, thick white sticker border, centered, transparent background, no text.

37. zone_latin — Round graffiti sticker emblem for a game zone: a stack of old books and a fountain with a winged figure silhouette, bold spray-paint lines in orange and cream on a dark navy circle, drips and splatter around the edge, thick white sticker border, centered, transparent background, no text.

38. ParisPave — Seamless tileable PBR albedo texture of grey granite cobblestone setts from a Paris riverside quay, rounded rectangular stones in a running bond pattern with dark gaps, subtle color variation from warm grey to blue grey, top-down orthographic view, even flat lighting, no shadows, no perspective, no objects.

39. ParisTrottoir — Seamless tileable PBR albedo texture of a light beige Paris sidewalk surface, fine-grain sandy asphalt with tiny pebbles and faint wear, top-down orthographic view, even flat lighting, no shadows, no perspective, no markings, no objects.

40. ParisAsphalte — Seamless tileable PBR albedo texture of dark grey city road asphalt, fine aggregate grain, subtle tire wear and a few faint patched areas, top-down orthographic view, even flat lighting, no shadows, no perspective, no road markings, no objects.

41. ParisPierre — Seamless tileable PBR albedo texture of cream Paris limestone ashlar masonry, large rectangular blocks in neat horizontal courses with thin pale mortar joints, soft weathering and faint stains, front orthographic view, even flat lighting, no shadows, no perspective, no windows, no objects.

42. ParisZinc — Seamless tileable PBR albedo texture of blue-grey zinc roofing with evenly spaced vertical standing seams, subtle oxidized patina and slight streaks, front orthographic view, even flat lighting, no shadows, no perspective, no objects.

43. ParisMetal — Seamless tileable PBR albedo texture of a light grey corrugated metal roll-down shop shutter, horizontal narrow ribbed slats, faint scratches and dust, front orthographic view, even flat lighting, no shadows, no perspective, no graffiti, no text.

44. poster_1 (1024 × 2048) — Vintage-style fictional circus poster for a game prop, Art Nouveau illustration of an acrobat on a trapeze with swirling ribbons, muted red, cream and teal colors, decorative border, no readable text, no real brand or event names.

45. poster_2 (1024 × 2048) — Vintage-style fictional opera poster for a game prop, elegant illustration of a singer in a flowing gown under a spotlight with stars, deep blue, gold and cream colors, decorative Art Nouveau border, no readable text, no real names.

46. poster_3 (1024 × 2048) — Retro fictional jazz concert poster for a game prop, bold geometric illustration of a saxophone and a double bass with musical notes, orange, black and cream colors, no readable text, no real names.

47. poster_4 (1024 × 2048) — Modern fictional art exhibition poster for a game prop, colorful abstract shapes resembling paint splashes and a stylized eye, pink, yellow and cyan on cream, no readable text, no real names.

48. metro_sign (2048 × 256, 투명 배경) — Long horizontal Art Nouveau sign panel reading exactly "METROPOLITAIN" in flowing organic hand-lettered green letters on a pale yellow background with a thin dark green decorative frame, front orthographic view, flat even lighting, transparent background outside the sign.
```

---

## 목록 (확인용)

### 3D
1. `Skateboard` 스케이트보드
2. `SprayCan` 스프레이 캔
3. `Cop` 경찰 (R15 리그 필요) 🔁
4. `Tourist1` 관광객 – 카메라 든 사람 (R15 리그 필요) 🔁
5. `Tourist2` 관광객 – 배낭 여행자 🔁
6. `Tourist3` 관광객 – 파리지앵 🔁
7. `Tourist4` 관광객 – 예술가 🔁
8. `Pijo` 마스코트 피조 – 3D (선택, 로비 🔁
9. `GroundBay` 1층 상가 칸 4m × 4.7m
10. `FloorBay` 위층 한 층 칸 4m × 3m
11. `RoofBay` 망사르드 지붕 칸 4m × 4m
12. `lamp` 가로등 0.6 × 0.6 × 5m
13. `tree` 플라타너스 8 × 8 × 14m
14. `bench` 벤치 1.8 × 0.6 × 0.8m
15. `metro` 지하철 입구(기마르 양식) 3 × 6 × 3.5m 🔁
16. `terrace` 카페 테라스 세트 4 × 2.5 × 1m
17. `bouquiniste` 부키니스트 상자 2 × 0.75 × 0.8m
18. `morris` 모리스 광고 기둥 1.5 × 1.5 × 4m
19. `kiosk` 신문 가판대 2.6 × 2.6 × 3.6m
20. `wallace` 월리스 분수 0.8 × 0.8 × 2.7m 🔁
21. `bike` 공유 자전거 거치대 8 × 1.5 × 1.1m
22. `statue` 조각상 1.5 × 1.5 × 4m
23. `fountain` 광장 분수 4 × 4 × 2m
24. `Ledge` 화강암 렛지 6 × 1 × 0.7m
25. `Rail` 핸드레일 7m
26. `Kicker` 킥커 램프 2 × 2.3 × 0.7m
27. `ManualPad` 매뉴얼 패드 3.3 × 2 × 0.27m
28. `Pont_Neuf` 퐁뇌프
29. `Pont_des_Arts` 퐁데자르
30. `Pont_au_Change` 퐁오샹주
31. `Pont_Notre_Dame` 퐁노트르담
32. `Pont_d_Arcole` 퐁다르콜
33. `Pont_Saint_Michel` 퐁생미셸
34. `Petit_Pont_Cardinal_Lustiger` 프티퐁
35. `Pont_au_Double` 퐁오두블
36. `Pont_de_l_Archeveche` 퐁드라르슈베셰
37. `Pont_Saint_Louis` 퐁생루이
38. `Pont_Louis_Philippe` 퐁루이필리프
39. `Pont_Marie` 퐁마리
40. `Pont_de_Sully` 퐁드쉴리
41. `Pont_de_la_Tournelle` 퐁드라투르넬
42. `Cathedrale_Notre_Dame_de_Paris` 노트르담 대성당 (몸체
43. `Sainte_Chapelle` 생트샤펠
44. `Palais_de_Justice_de_Paris` 법원
45. `Hotel_de_ville` 파리 시청
46. `Tour_Saint_Jacques` 생자크 탑
47. `Palais_du_Louvre` 루브르 궁 (날개 하나씩 나눠 뽑기 권장)
48. `Pyramide_du_Louvre` 루브르 피라미드 ⚠️ 저작권 확인 후
49. `La_Samaritaine` 사마리텐
50. `Institut_de_France` 프랑스 학사원
51. `Hotel_de_la_Monnaie` 파리 조폐국
52. `Eglise_Saint_Germain_l_Auxerrois` 생제르맹 로세루아 성당
53. `Eglise_Saint_Gervais` 생제르베 성당
54. `Eglise_Saint_Sulpice` 생쉴피스 성당
55. `Theatre_du_Chatelet` 샤틀레 극장
56. `Theatre_de_la_Ville` 테아트르 드 라 빌
57. `Centre_Georges_Pompidou` 퐁피두 센터 ⚠️ 저작권 확인 후
58. `Hotel_de_Soubise` 수비즈 저택
59. `Grands_Depots` 그랑 데포 (사진 확인 필요)

### 2D
1. `icon` 게임 아이콘
2. `logo` 타이틀 로고
3. `mascot_sheet` 마스코트 피조 – 2D 포즈 모음
4. `mascot_tip` 마스코트 피조 – 안내 말풍선용 상반신
5. `thumb_1` 썸네일 – 칠하기
6. `thumb_2` 썸네일 – 추격
7. `thumb_3` 썸네일 – 좋아요
8. `loading` 로딩 화면
9. `ic_spray` 칠하기
10. `ic_boost` 부스트
11. `ic_tag` 태그
12. `ic_color` 색 고르기
13. `ic_undo` 되돌리기
14. `ic_precision` 정밀 모드
15. `ic_nozzle_fine` 가는 노즐
16. `ic_nozzle_medium` 보통 노즐
17. `ic_nozzle_fat` 굵은 노즐
18. `ic_nozzle_ultra` 아주 굵은 노즐
19. `ic_opacity` 농도
20. `ic_distance` 거리(번짐)
21. `ic_like` 좋아요
22. `ic_heat` 수배
23. `ic_map` 지도
24. `ic_metro` 지하철 이동
25. `ic_trick` 기술
26. `ic_star` 점수
27. `ic_artwork` 내 작품
28. `pin_metro` 지하철 입구
29. `pin_spot` 스케이트 스팟
30. `pin_art` 인기 작품
31. `pin_me` 내 위치
32. `zone_cite` 시테섬
33. `zone_stlouis` 생루이섬
34. `zone_louvre` 루브르
35. `zone_marais` 시청
36. `zone_germain` 생제르맹
37. `zone_latin` 라탱 지구
38. `ParisPave` 강변 포석 (Cobblestone)
39. `ParisTrottoir` 보도 (Pavement)
40. `ParisAsphalte` 도로 (Asphalt)
41. `ParisPierre` 석회암 (Limestone)
42. `ParisZinc` 아연 지붕 (Slate)
43. `ParisMetal` 셔터
44. `poster_1` 모리스 기둥 포스터 – 서커스
45. `poster_2` 포스터 – 오페라
46. `poster_3` 포스터 – 재즈
47. `poster_4` 포스터 – 미술관
48. `metro_sign` 지하철 간판
