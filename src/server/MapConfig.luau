-- 파리 맵 빌더 설정. 성능과 모양을 여기서 조절합니다.
return {
	-- 지붕: "none" = 지붕 없음(가장 가벼움), "landmarks" = 랜드마크만, "all" = 모든 블록
	-- 게임 카메라는 지붕보다 낮게 제한되므로 "landmarks"로도 거리에서는 차이가 없습니다.
	Roofs = "landmarks",

	-- 파트를 이 크기(스터드)의 타일 모델로 묶습니다. 스트리밍/원거리 표시 단위.
	TileSize = 512,

	-- 카메라 최대 줌 거리 (지붕 위로 올라가 빈 블록 안이 보이지 않게)
	CameraMaxZoom = 40,

	-- 서버가 시작할 때 workspace.ParisMap 이 없으면 자동으로 짓기
	-- (Studio에서 한 번 구워서 저장해 두면 다음부터는 건너뜁니다)
	BuildOnServerStart = true,

	-- 2D 텍스처 교체 (docs/ASSET_LIST.md): MaterialService 에 이 이름의 MaterialVariant 를 만들면 자동 적용
	MaterialVariants = {
		Cobblestone = "ParisPave", -- 센강 아래 강변 포석
		Pavement = "ParisTrottoir", -- 보도
		Asphalt = "ParisAsphalte", -- 도로
		Limestone = "ParisPierre", -- 건물·강둑·다리 석회암
		Slate = "ParisZinc", -- 아연 지붕
		Metal = "ParisMetal", -- 1층 셔터·발코니 주철
	},

	Colors = {
		Facades = {
			Color3.fromRGB(233, 223, 201),
			Color3.fromRGB(227, 213, 186),
			Color3.fromRGB(239, 230, 210),
			Color3.fromRGB(221, 208, 182),
		},
		Landmark = Color3.fromRGB(201, 182, 140),
		Roof = Color3.fromRGB(110, 123, 139), -- 아연 지붕 회청색
		Quay = Color3.fromRGB(205, 196, 176),
		Bridge = Color3.fromRGB(214, 204, 182),
		Ramp = Color3.fromRGB(170, 160, 145),
	},

	TerrainColors = {
		-- 사진 텍스처(MaterialVariant)를 쓰는 재질은 이 색이 텍스처에 곱해지므로 흰색에 가깝게 둠 (진하면 사진이 검게 보임)
		Pavement = Color3.fromRGB(245, 245, 245), -- 보도
		Asphalt = Color3.fromRGB(235, 235, 235), -- 도로
		Cobblestone = Color3.fromRGB(240, 240, 240), -- 강변 산책로 포석
		Grass = Color3.fromRGB(112, 150, 82),
		Mud = Color3.fromRGB(70, 66, 58),
	},

	Water = {
		Color = Color3.fromRGB(62, 96, 98),
		Transparency = 0.35,
		Reflectance = 0.45,
		WaveSize = 0.05,
		WaveSpeed = 4,
	},
}
