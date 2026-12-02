# Paint Paris 브랜드 (요약)

전체 브랜드 북(색·글꼴 토큰, UI 규칙, 3D 카툰 규칙, 말투)은 **"Paint Paris" 디자인 시스템**에 있습니다:
https://claude.ai/artifact/AYgzVJBDnLsTERwTt5XZZ4 (비공개, 소유자만 열림)

코드·에셋 작업 때 바로 쓰는 값만 여기 둡니다.

## 한 줄
센강을 달리고, 파리를 칠해. 장난스러운 카툰 그래피티 스케이트 게임.

## 색 (로블록스 `Color3.fromRGB`)

| 이름 | HEX | RGB | 쓰는 곳 |
|---|---|---|---|
| spray-pink | #FF3D7F | 255, 61, 127 | 브랜드 대표, 주요 버튼, 스티커 그림자 |
| sun-yellow | #FFD23F | 255, 210, 63 | 점수·보상, 토스트 큰 글씨 |
| seine-cyan | #3FD6E0 | 63, 214, 224 | 속도·부스트·콤보 |
| leaf-green | #7CF06B | 124, 240, 107 | 좋아요·성공 |
| violet | #A66BFF | 166, 107, 255 | 팔레트, 생루이섬 |
| tangerine | #FF8A3D | 255, 138, 61 | 팔레트, 라탱 지구, 경찰 수색 |
| night-navy | #1B1E3A | 27, 30, 58 | 외곽선, HUD 패널, 본문 글자(밝은 바탕) |
| navy-raised | #2A2F55 | 42, 47, 85 | 게이지 홈, 비활성 버튼 |
| cream | #FFF4E0 | 255, 244, 224 | 밝은 바탕, 패널 위 글자, 스티커 테두리 |
| zinc | #6E7B8B | 110, 123, 139 | 월드 중간색 (글자 X) |
| siren-red | #E63946 | 230, 57, 70 | 위험·추격만 |
| siren-blue | #2E5EAA | 46, 94, 170 | 사이렌 교대색 (글자 X) |

## 글꼴 (로블록스)
- 큰 글씨: `Enum.Font.LuckiestGuy` (로고, BUSTED!, 구역 이름, 점수·기술 팝업) + night-navy 외곽선 4px, 2~4° 기울기
- UI: `Enum.Font.FredokaOne`
- 한글은 로블록스 기본 한글 서체로 자동 대체 → 큰 한글 제목은 짧게

## UI
- 스티커 패널: night-navy 바탕, cream 외곽선 3px, 모서리 14px, 분홍 그림자 4px 어긋남(흐림 없음), ±1.5° 기울기
- 버튼: spray-pink 채움 + night-navy 글씨·외곽선, 누르면 2px 내려감
- 토스트: LuckiestGuy sun-yellow + navy 외곽선, 40%→112%→100% 튀어나오고 2.2초 뒤 위로 사라짐
- 추격: 화면 가장자리 siren-red ↔ siren-blue 0.25초 교대

## 3D 카툰
- 굵고 단순한 덩어리, 매끈한 면, 손칠 단색, 사람은 큰 머리·짧은 몸, 경찰은 우스꽝스럽게
- 조명: ClockTime 15.5 전후, Atmosphere 옅게, ColorCorrection 채도 +0.15·대비 +0.05
- 프롬프트: [PROMPTS.md](PROMPTS.md) (전부 카툰 꼬리말로 통일됨)

## 마스코트
피조(Pijo): 핑크 베레모·노란 스카프·하이탑 운동화의 파리 비둘기 그래피티 화가. 로딩·시작 화면·안내 말풍선에만, 플레이 중 HUD에는 넣지 않음.
