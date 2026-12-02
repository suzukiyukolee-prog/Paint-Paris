# 거리 행인 (군중)

파리 시민·관광객이 인도를 걸어 다니고, 벤치에 앉고, 부키니스트를 구경합니다.
GTA 와 같은 방식입니다: **사람을 한 명씩 만들지 않고, 잘 만든 부품(머리·윗옷·아래옷·신발·소품)을 섞습니다.**

## 사람 모양: 부품 키트 (기본)

경찰 참고 모델과 같은 치비 카툰 화풍으로 Blender 에서 만든 부품 172개입니다(`assets/peds/`).
몸은 R15 와 같은 15조각, 그 위에 머리 13종·수염 3종·모자 9종·옷·가방·소품을 얹고, 부품마다 색칸(피부·머리·윗옷·아래옷·신발 …)에 색을 입힙니다.
미리 만들어 둔 차림 480가지(`src/shared/PedKitLooks.luau`)에서 구역 성격에 맞게 뽑습니다. 미리보기: [peds_kit_preview.png](peds_kit_preview.png)

### 게임에 들어가는 방법
키트는 로블록스에 Model 에셋으로 올려 두었고(에셋 번호는 `GameConfig.Peds.KitAssetId`), 서버가 시작할 때 자동으로 불러와 `ReplicatedStorage/ParisPedKit` 에 넣습니다.
출력 창에 `[Peds] 부품 키트(ParisPedKit, 메시 173개)로 행인을 만듭니다` 가 뜨면 된 것입니다.

**불러오기가 실패할 때** (`[Peds] 부품 키트 에셋 … 을(를) 불러오지 못함`): 이 장소의 주인 계정이 그 에셋을 쓸 수 없는 경우입니다. 에셋은 API 키를 만든 계정 소유로 올라가므로, 장소 주인이 다른 계정이면 아래 중 하나를 하세요.
- Studio 명령 모음에서 한 번 넣고 저장: `game:GetObjects("rbxassetid://에셋번호")[1].Parent = game.ReplicatedStorage` 뒤 이름을 `ParisPedKit` 으로
- 또는 **파일 → 3D 가져오기**로 `assets/peds/PedKit.fbx` 를 직접 가져와 이름을 `ParisPedKit` 으로 바꿔 ReplicatedStorage 에 넣기
장소에 `ParisPedKit` 이 이미 있으면 서버는 에셋을 불러오지 않고 그것을 씁니다.

- 메시 이름(`조각__이름__색칸`, 예: `UpperTorso__Jacket__top`)은 바꾸지 마세요. 코드가 이 이름으로 부품을 찾습니다(뒤에 `.001` 이 붙는 것은 괜찮습니다).
- 올라간 에셋은 내려받아 검사했습니다: 부품 172개 전부 이름·위치·크기가 맞고, 크기는 100배·좌우는 뒤집혀 들어옵니다. 코드가 머리·눈·양손 위치로 방향과 크기를 계산해 바로잡습니다.
- 키는 `GameConfig.Peds.KitHeight`(성인 남자 기준 5.3스터드)로 맞춥니다.
- 한 사람은 삼각형 평균 약 1만 7천 개(가장 무거운 차림 2만 3천 개), 메시 하나는 최대 2,800개 안팎입니다.
- 지금은 체형마다 **키와 머리 크기**만 다릅니다. 몸 너비 차이(덩치 큰 사람·마른 사람)는 아직 게임에 반영하지 않았습니다.

키트가 없으면 행인이 나오지 않습니다. 움직임만 시험하려면 `GameConfig.Peds.ShowPlaceholders = true` 로 임시 블록 인형을 켤 수 있습니다.

### 부품·차림을 고치거나 늘릴 때
```
pip install bpy
python3 tools/peds_blender/build_kit.py --preview docs/peds_kit_preview.png        # 24명 렌더로 확인
python3 tools/peds_blender/build_kit.py --out assets/peds --looks src/shared/PedKitLooks.luau
lune run tests/peds.luau
ROBLOX_USER_ID=<키 주인 번호> tools/peds_blender/upload_kit.sh   # 다시 올리고, 나온 assetId 를 GameConfig.Peds.KitAssetId 에
```

## 다른 방법: 로블록스 아바타를 섞어 쓰기

키트 대신 마켓플레이스 의상을 입힌 아바타를 원본으로 쓸 수도 있습니다(키트가 있으면 키트가 우선).
원본 12~20명을 권합니다.

## 동작
- **내 주변에만**: 각자 화면에서 70~200스터드 밖(화면에 안 보이는 곳 우선)에 생기고 250스터드 넘게 멀어지면 사라집니다. PC 34명, 모바일 16명. 서버 부하 없음.
- **길찾기 없음**: 미리 구운 인도 그래프(`src/props/PedPaths.luau`)를 따라 걷고 갈림길에서 무작위로 고릅니다. 건물·강·가로수·가로등을 피한 길입니다.
- **물리 없음**: 몸 중심을 고정하고 위치만 옮깁니다. 플레이어와 부딪히지 않고, 다가가면 옆으로 비켜섭니다.
- 사람마다 걷는 속도가 다르고, 오른쪽 통행이라 마주 오는 사람과 자연히 엇갈립니다. 24%는 둘이 나란히 걷습니다.
- 28%는 머무는 사람: 벤치에 앉기, 부키니스트·동상·분수·키오스크 구경, 카페 테라스 옆 수다.
- 관광객 좋아요가 뜨면 근처 행인이 그 벽을 돌아보며 환호합니다.
- 구역마다 인구가 다릅니다(노트르담·루브르는 붐비고 생루이섬은 한산).

각자 화면에서 만들기 때문에 **플레이어마다 보이는 행인이 다릅니다.** 배경용이라 게임 판정에는 쓰지 않습니다.

## 수치
전부 `src/shared/GameConfig.luau` 의 `Peds` 에 있습니다(인원, 생성·삭제 거리, 속도, 비율, 애니메이션 번호).

## 지도를 다시 만들었을 때
```
lune run tools/bake_peds.luau
lune run tests/peds.luau
```
