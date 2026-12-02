-- 클라이언트 시작: 스케이트·스프레이·지도·HUD 연결, 모바일/패드 버튼
local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("ParisShared")
local PropFolder = ReplicatedStorage:WaitForChild("ParisPropData")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local SkateMath = require(Shared:WaitForChild("SkateMath"))
local TrickMath = require(Shared:WaitForChild("TrickMath"))
local BrushMath = require(Shared:WaitForChild("BrushMath"))
local CanvasMath = require(Shared:WaitForChild("CanvasMath"))
local ZoneMath = require(Shared:WaitForChild("ZoneMath"))
local SpotLayout = require(Shared:WaitForChild("SpotLayout"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local MapInfo = require(PropFolder:WaitForChild("MapInfo"))
local PropData = require(PropFolder:WaitForChild("PropData"))

local UiKit = require(script.Parent:WaitForChild("UiKit"))
local Skate = require(script.Parent:WaitForChild("Skate"))
local SprayClient = require(script.Parent:WaitForChild("SprayClient"))
local SprayTools = require(script.Parent:WaitForChild("SprayTools"))
local MapUI = require(script.Parent:WaitForChild("MapUI"))
local Hud = require(script.Parent:WaitForChild("Hud"))

-- 맵이 생길 때까지 기다림 (서버가 짓는 중일 수 있음)
Workspace:WaitForChild("ParisMap")

Skate.Start(GameConfig, SkateMath, TrickMath, MapInfo, SpotLayout, PropData, Remotes)
Hud.Start(GameConfig, Skate, SprayClient, MapInfo, UiKit)
Remotes.Toast.OnClientEvent:Connect(Hud.Toast)
Remotes.Busted.OnClientEvent:Connect(function(lost)
	if SprayClient.ExitPrecision then
		SprayClient.ExitPrecision()
	end
	Hud.Busted(lost)
end)
task.spawn(function()
	SprayClient.Start(GameConfig, BrushMath, CanvasMath, Remotes, Skate, UiKit)
	SprayTools.Start(GameConfig, BrushMath, SprayClient, Skate, UiKit)
end)
task.spawn(MapUI.Start, GameConfig, MapInfo, ZoneMath, PropData, Remotes, Skate, SprayClient, UiKit)

-- 거리 소품 (이 화면에서 가까운 것만)
local PropClient = require(script.Parent:WaitForChild("PropClient"))
local PropPlaceholders = require(script.Parent:WaitForChild("PropPlaceholders"))
local PropCatalog = require(Shared:WaitForChild("PropCatalog"))
task.spawn(PropClient.Start, PropCatalog, PropPlaceholders, PropData)

-- 건물 외벽 디테일 (이 화면에서 가까운 벽만)
local FacadeClient = require(script.Parent:WaitForChild("FacadeClient"))
local FacadeKit = require(Shared:WaitForChild("FacadeKit"))
task.spawn(FacadeClient.Start, FacadeKit, GameConfig.Facade)

-- 효과음
local SoundFx = require(script.Parent:WaitForChild("SoundFx"))
task.spawn(SoundFx.Start, GameConfig, Skate, Remotes, SprayClient)

-- 모바일 터치 버튼 / 게임패드
local function hold(setter: (boolean) -> ())
	return function(_, inputState: Enum.UserInputState)
		if inputState == Enum.UserInputState.Begin then
			setter(true)
		elseif inputState == Enum.UserInputState.End or inputState == Enum.UserInputState.Cancel then
			setter(false)
		end
		return Enum.ContextActionResult.Sink
	end
end
local function tap(fn: () -> ())
	return function(_, inputState: Enum.UserInputState)
		if inputState == Enum.UserInputState.Begin and Skate.enabled then
			fn()
		end
		return Enum.ContextActionResult.Sink
	end
end

local buttons = {
	{ "ParisSpray", "뿌리기", hold(function(v)
		SprayClient.sprayHeld = v
	end), Enum.KeyCode.ButtonR2, UDim2.new(1, -95, 1, -170) },
	{ "ParisOllie", "오리", hold(function(v)
		Skate.MobileOllie(v)
	end), Enum.KeyCode.ButtonA, UDim2.new(1, -95, 1, -95) },
	{ "ParisBoost", "부스트", hold(function(v)
		Skate.boostHeld = v
	end), Enum.KeyCode.ButtonL2, UDim2.new(1, -170, 1, -95) },
	{ "ParisFlip", "플립", tap(function()
		if Skate.trickInput then
			Skate.trickInput("kickflip")
		end
	end), Enum.KeyCode.ButtonB, UDim2.new(1, -245, 1, -95) },
	{ "ParisPrecision", "정밀", tap(function()
		SprayClient.TogglePrecision()
	end), Enum.KeyCode.ButtonY, UDim2.new(1, -170, 1, -170) },
	{ "ParisLike", "♥", tap(function()
		SprayClient.Like()
	end), Enum.KeyCode.ButtonX, UDim2.new(1, -245, 1, -170) },
	{ "ParisUndo", "↶", tap(function()
		SprayClient.Undo()
	end), Enum.KeyCode.DPadLeft, UDim2.new(1, -95, 1, -245) },
	{ "ParisColor", "색", tap(function()
		SprayClient.CycleColor()
	end), Enum.KeyCode.DPadUp, UDim2.new(1, -170, 1, -245) },
	{ "ParisMapBtn", "지도", tap(function()
		MapUI.Toggle()
	end), Enum.KeyCode.ButtonSelect, UDim2.new(1, -245, 1, -245) },
	{ "ParisMetro", "🚇", tap(function()
		MapUI.Metro()
	end), Enum.KeyCode.DPadDown, UDim2.new(1, -320, 1, -170) },
	{ "ParisTag", "태그", tap(function()
		if SprayClient.Tag then
			SprayClient.Tag()
		end
	end), Enum.KeyCode.DPadRight, UDim2.new(1, -320, 1, -245) },
}
-- 버튼 아이콘 (src/shared/Images.luau). 아이콘이 있으면 글자 대신 그림
local BUTTON_ICONS = {
	ParisSpray = "ic_spray",
	ParisBoost = "ic_boost",
	ParisFlip = "ic_trick",
	ParisPrecision = "ic_precision",
	ParisLike = "ic_like",
	ParisUndo = "ic_undo",
	ParisColor = "ic_color",
	ParisMapBtn = "ic_map",
	ParisMetro = "ic_metro",
	ParisTag = "ic_tag",
}
for _, b in buttons do
	ContextActionService:BindAction(b[1], b[3], true, b[4])
	ContextActionService:SetPosition(b[1], b[5])
	local img = BUTTON_ICONS[b[1]] and UiKit.Images.get(BUTTON_ICONS[b[1]])
	if img then
		ContextActionService:SetImage(b[1], img)
	else
		ContextActionService:SetTitle(b[1], b[2])
	end
end
