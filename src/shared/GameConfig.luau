--[[
	게임 수치. 원본 웹 게임의 값(미터 단위)을 그대로 쓰고 M(=3)을 곱해 스터드로 바꿉니다.
	괄호 안 주석이 원본 값입니다.
]]
local M = 3 -- 1m = 3스터드

return {
	M = M,

	Skate = {
		MaxSpeed = 13 * M, -- (13 m/s)
		BoostSpeed = 22 * M, -- (22 m/s)
		SprayMaxSpeed = 7 * M, -- 칠하는 중 최고속도 (7 m/s)
		Accel = 15 * M, -- (15 m/s²)
		BoostAccel = 30 * M, -- (30 m/s²)
		Brake = 28 * M, -- 앞으로 가다 S (28 m/s²)
		ReverseAccel = 8 * M, -- 멈춘 뒤 S (8 m/s²)
		ReverseMax = 4 * M, -- 후진 최고 (4 m/s)
		CoastDamping = 0.7, -- 손 떼면 초당 감속 비율 (0.7)
		OverSpeedDecel = 24 * M, -- 최고속도 넘었을 때 줄어드는 속도 (24 m/s²)
		BoostDrain = 0.32, -- 부스트 게이지 초당 소모 (0.32)
		BoostRegen = 0.11, -- 초당 회복 (0.11)
		TurnRate = 2.7, -- 회전 (2.7 rad/s)
		TurnSpeedLoss = 0.055, -- 빠를수록 덜 돎 (속도 m/s × 0.055, 최대 22 m/s 기준)
		TurnSmoothing = 10,
		JumpVelocity = 7.2 * M, -- (7.2 m/s)
		Gravity = 22 * M, -- (22 m/s²) → workspace.Gravity
	},

	Camera = {
		Back = 6.5 * M, -- 뒤 거리 (6.5m + 속도비율×2.5m)
		BackSpeed = 2.5 * M,
		Up = 3.3 * M, -- 높이 (3.3m + 속도비율×0.6m)
		UpSpeed = 0.6 * M,
		Fov = 65, -- 시야각 (65° + 속도비율×12°)
		FovSpeed = 12,
	},

	Paint = {
		Reach = 5.2 * M, -- 칠할 수 있는 거리 (5.2m). 모든 벽·높이 OK, 손이 닿아야 함
		-- 스프레이 v2 (그림판)
		PixelsPerStud = 24, -- 그림판 해상도 (1픽셀 ≈ 1.4cm)
		PixelsPerStudMobile = 12,
		CanvasDistance = 180, -- 이 거리 안의 그림만 그림판으로 그림
		CanvasHide = 240,
		MaxCanvases = 48, -- 동시에 만드는 그림판 수 (메모리)
		MaxCanvasesMobile = 16,
		CanvasOffset = 0.2, -- 벽 면에서 띄우는 거리 (창 0.12·셔터 0.1 앞, 층 띠·처마·발코니 뒤)
		CanvasFlipX = false, -- 그림이 좌우로 뒤집혀 보이면 true
		PointRate = 600, -- 서버: 초당 받는 점 수
		MaxSegNumbers = 240, -- 한 번에 보내는 숫자 수 (점 120개)
		MaxStrokeNumbers = 12000, -- 획 하나 최대 (점 6,000개)
		MaxStrokesPerSide = 3000, -- 벽 한 면 최대 획 수
		MaxPointsPerSide = 250000,
		UndoWindow = 90, -- 이 초 안에 그린 내 획만 되돌리기
		SendInterval = 0.05,
		DefaultNozzle = 2,
		DefaultSpread = 0.3,
		ArtCenterHeight = 6,
		TagCooldown = 3, -- F 태그 (3초)
		TagNoiseRadius = 20 * M, -- 태그 소리 들리는 거리 (20m)
		TagSearchTime = 6, -- (6초)
		TagHeight = { 1.7 * M * 0.75, 1.7 * M * 1.5, 1.7 * M * 2.25 }, -- 글자 높이 (1.7m × 굵기 단계 × 0.75)
		TagWords = { "WOW", "YO!", "ZAP", "NEON", "LUV", "KAPOW", "CITY", "FLY", "POP!", "GLOW", "PARIS", "OUI!" },
		Palette = {
			Color3.fromRGB(255, 61, 127),
			Color3.fromRGB(255, 210, 63),
			Color3.fromRGB(63, 214, 224),
			Color3.fromRGB(124, 240, 107),
			Color3.fromRGB(166, 107, 255),
			Color3.fromRGB(255, 138, 61),
			Color3.fromRGB(255, 244, 224), -- 크림(흰색 역할)
			Color3.fromRGB(27, 30, 58), -- 남색(검은색 역할)
		},
	},

	-- 작품·좋아요
	Art = {
		MinArea = 6, -- 이 넓이(스터드²) 이상이어야 작품
		AreaFull = 60, -- 품질 계산: 이 넓이면 크기 만점
		ColorsFull = 5, -- 색 5가지면 색 만점
		StrokesFull = 40,
		LikeDistance = 80, -- 좋아요 누를 수 있는 거리
		PlayerLikeScore = 150, -- 플레이어 좋아요 한 번
		TourLikeScore = 40, -- 관광객 좋아요 한 번
		TourTick = 6, -- 관광객 반응 확인 간격(초)
		TourBaseChance = 0.08, -- 품질 1.0 작품이 한 번 확인 때 좋아요 받을 확률
		TourSoftCap = 8, -- 관광객 좋아요가 이만큼 쌓이면 확률 절반
		TourLikeCap = 60,
	},

	-- 스케이트 기술 (TrickMath 와 함께)
	Tricks = {
		OllieMin = 5.2 * M * 0.85, -- 짧게 누른 오리 점프 속도
		OllieMax = 7.2 * M * 1.25, -- 꾹 눌렀다 뗀 오리
		ChargeTime = 0.4,
		AirSpinRate = 9, -- 공중 A/D 회전 (rad/s)
		FlipTime = 0.42, -- 플립 한 번 걸리는 시간
		GrindSnap = 2.8, -- 이 거리 안 난간으로 붙음
		GrindMinSpeed = 18,
		GrindFriction = 2, -- 초당 감속
		BalanceDrift = 1.6, -- 균형이 흔들리는 세기
		BalanceFix = 3.2, -- A/D 로 바로잡는 세기
		WallrideTime = 0.9,
		SpecialFull = 6000, -- 이만큼 확정하면 특수기 게이지 가득
		SpecialTime = 10, -- 특수기 동안 기술 점수 2배
		BailTime = 1.3,
		BankRateLimit = 400000, -- 서버: 1분에 받는 기술 점수 상한
	},

	Travel = {
		MetroRange = 20, -- 지하철 입구 이 거리 안에서 G 로 이동
	},

	Facade = {
		Show = 220, -- 이 거리 안 건물 벽에 창·발코니·셔터·지붕을 붙임 (내 화면에만)
		ShowMobile = 140,
	},

	-- 효과음. 비어 있으면 소리 없음. Creator Store 에서 고른 소리 ID("rbxassetid://123…")를 넣으세요.
	-- rbxasset://sounds/… 는 로블록스에 기본으로 들어 있는 소리예요.
	Sounds = {
		Spray = "", -- 스프레이 쉭 소리 (반복)
		Siren = "", -- 추격 사이렌 (반복)
		Spotted = "rbxasset://sounds/volume_slider.ogg",
		Claim = "rbxasset://sounds/volume_slider.ogg",
		Escape = "rbxasset://sounds/volume_slider.ogg",
		Bust = "rbxasset://sounds/ouch.ogg",
		Splash = "rbxasset://sounds/impact_water.mp3",
		Land = "rbxasset://sounds/action_jump_land.mp3",
	},

	Minimap = {
		Size = 170, -- 화면 픽셀
		Range = 450, -- 가운데에서 가장자리까지 스터드
	},

	Cops = {
		ViewRange = 24 * M, -- 시야 (24m)
		ViewHalfAngle = 0.85, -- 좌우 각도 (0.85 rad ≈ 49°)
		ViewNear = 2.5 * M, -- 이 안이면 뒤도 보임 (2.5m)
		HeatLoudGain = 0.32, -- 시야 안에서 칠할 때 초당 수배 (+0.32, 최대 5)
		HeatMax = 5,
		CoolDelay = 5, -- 안 보인 지 5초 지나면
		HeatDecay = 0.38, -- 초당 수배 감소 (0.38)
		EscapeBonus = 250, -- 따돌리면 최고 단계 × 250점
		ChaseSpeed = 9.6 * M, -- 추격 (9.6 + 0.7×수배 m/s)
		ChasePerHeat = 0.7 * M,
		SearchSpeed = 6.5 * M, -- (6.5 m/s)
		ReturnSpeed = 4 * M, -- (4 m/s)
		PatrolSpeed = 3 * M, -- (3 m/s)
		LostTime = 1.2, -- 놓친 뒤 1.2초면 수색으로
		SearchTime = 7,
		SearchRetry = 5,
		SpawnSearchTime = 8,
		WanderRadius = 7 * M,
		WanderEvery = 1.6,
		BustDistance = 1.25 * M + 0.5, -- (1.25m) + 몸 두께 보정
		BustJumpClear = 1.4 * M, -- 이만큼 떠 있으면 못 잡음 (1.4m)
		BustFine = 0.3, -- 벌금 30%
		BustTime = 2.4,
		RadioHeat = 2, -- 수배 2 이상이면 무전
		RadioRange = 45 * M, -- (45m)
		RadioSearchTime = 7,
		BaseCount = 5, -- 경찰 수 5 + 2×수배, 최대 15
		PerHeat = 2,
		MaxCount = 15,
		SpawnInterval = 2.5,
		SpawnMinDist = 45 * M, -- 플레이어에게서 45m 밖에서 생성
		SpawnMaxDist = 160 * M, -- 맵이 넓어서 추가: 너무 먼 곳에는 생성하지 않음
		RelocateDist = 250 * M, -- 모든 플레이어에게서 이보다 멀면 근처로 옮김
		TickRate = 10, -- 서버 경찰 판단 초당 횟수
	},
	-- 거리 행인 (각자 화면에만 있는 군중. 서버는 섞어 만든 몸만 준비)
	Peds = {
		Count = 34, -- 내 주변에 유지할 사람 수 (PC)
		CountMobile = 16,
		ZoneDensity = { cite = 1.2, louvre = 1.15, marais = 1.0, germain = 0.95, latin = 1.0, stlouis = 0.7 },
		SpawnMin = 70, -- 이보다 가까이에는 생기지 않음
		SpawnMax = 200,
		SpawnVisibleMin = 150, -- 화면에 보이는 곳이면 이보다 멀어야 생김
		Despawn = 250,
		StayShare = 0.28, -- 벤치에 앉거나 구경하며 머무는 사람 비율
		PairChance = 0.24, -- 둘이 나란히 걷는 일행
		WalkSpeed = 2.2 * M, -- 평균 걷는 속도 (사람마다 ±20%)
		AnimRefSpeed = 13, -- 기본 걷기 애니메이션이 발 미끄러짐 없이 맞는 속도(스터드/초)
		TurnRate = 6, -- 몸 돌리는 빠르기 (rad/s)
		KeepRight = { 0.6, 1.7 }, -- 진행 방향 오른쪽으로 붙는 거리(마주 오는 사람과 자연히 비켜 감)
		AvoidRadius = 5, -- 나(플레이어)를 피해 비켜 가는 거리
		LodFar = 110, -- 이보다 멀면 위치 갱신을 3프레임에 한 번
		WatchRange = 70, -- 관광객 좋아요가 뜨면 이 안의 행인이 멈춰서 환호
		WatchTime = 3.2,
		KitAssetId = 94281152432071, -- 부품 키트 에셋(assets/peds/PedKit.fbx 를 올린 Model). ReplicatedStorage.ParisPedKit 이 없으면 서버가 불러옴. 0 = 불러오지 않음
		KitHeight = 5.3, -- 부품 키트로 만든 성인 남자의 키(스터드). 체형마다 여기에 배율을 곱함
		ShowPlaceholders = false, -- 키트도 차림 원본도 없을 때 임시 블록 인형을 보일지 (움직임 시험용)
		PoolSize = 40, -- 서버가 섞어 만드는 서로 다른 사람 수
		PoolSizeMobileUse = 24,
		-- 차림 원본(선택): 로블록스 사용자 번호·저장된 아웃핏 번호. 이 아바타들의 머리·윗옷·바지·신발·소품을 서로 섞음.
		-- 폴더 방식(ServerStorage/ParisAssets/Peds 에 아바타 모델 넣기)은 docs/PEDS.md 참고
		OutfitUserIds = {},
		OutfitIds = {},
		HatChance = 0.55, -- 모자·안경을 쓰는 비율
		ExtraChance = 0.45, -- 가방·목도리 같은 소품을 걸치는 비율
		Anim = { -- 로블록스 기본 R15 애니메이션
			walk = 507777826,
			idle = 507766388,
			sit = 2506281703,
			cheer = 507770677,
			wave = 507770239,
			point = 507770453,
		},
	},
}
