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

-- 안내: 지금 할 수 있는 조작만 한 줄로 + 조작표(H)
local Guide = require(script.Parent:WaitForChild("Guide"))
task.spawn(Guide.Start, GameConfig, Skate, SprayClient, MapUI, UiKit)

-- 상호작용(E): 눈앞에 있는 것 하나를 알아서 고름 — 남의 그림이면 좋아요, 지하철 입구면 타기
local function interact()
	local look = SprayClient.lookArt
	if look and not look.mine and not look.liked then
		SprayClient.Like()
	elseif MapUI.nearMetro and MapUI.Metro then
		MapUI.Metro()
	elseif look then
		SprayClient.Like() -- 왜 안 되는지 알려 줌 (내 작품·이미 누름)
	else
		Hud.Toast("다른 사람 그림이나 지하철 입구 앞에서 눌러 봐")
	end
end

-- 키보드·모바일 터치 버튼·게임패드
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

--[[
	{ 이름, 글자, 동작, 터치 버튼 자리(없으면 버튼 없이 패드·키만), 키들… }
	터치 버튼은 꼭 필요한 것만: 점프·부스트·지도는 늘, 플립·♥·지하철은 쓸 수 있을 때만 보임.
	그리기는 벽을 손가락으로 직접 문지르고, 색·굵기·되돌리기·정밀은 아래 도구 막대에 있음.
]]
local buttons = {
	{ "ParisJump", "점프", hold(function(v)
		if Skate.JumpInput then
			Skate.JumpInput(v)
		end
	end), UDim2.new(1, -95, 1, -95), Enum.KeyCode.ButtonA },
	{ "ParisBoost", "부스트", hold(function(v)
		Skate.boostHeld = v
	end), UDim2.new(1, -170, 1, -95), Enum.KeyCode.ButtonL2 },
	{ "ParisFlip", "플립", tap(function()
		if Skate.trickInput then
			Skate.trickInput(nil)
		end
	end), UDim2.new(1, -95, 1, -170), Enum.KeyCode.ButtonB },
	{ "ParisInteract", "♥", tap(interact), UDim2.new(1, -170, 1, -170), Enum.KeyCode.E, Enum.KeyCode.ButtonX },
	{ "ParisMapBtn", "지도", tap(function()
		MapUI.Toggle()
	end), UDim2.new(1, -95, 1, -245), Enum.KeyCode.ButtonSelect },
	{ "ParisSpray", "뿌리기", hold(function(v)
		SprayClient.sprayHeld = v
	end), nil, Enum.KeyCode.ButtonR2 },
	{ "ParisPrecision", "정밀", tap(function()
		SprayClient.TogglePrecision()
	end), nil, Enum.KeyCode.ButtonY },
	{ "ParisUndo", "↶", tap(function()
		SprayClient.Undo()
	end), nil, Enum.KeyCode.DPadLeft },
	{ "ParisColor", "색", tap(function()
		SprayClient.CycleColor()
	end), nil, Enum.KeyCode.DPadUp },
}
for _, b in buttons do
	ContextActionService:BindAction(b[1], b[3], b[4] ~= nil, table.unpack(b, 5))
	if b[4] then
		ContextActionService:SetTitle(b[1], b[2])
		ContextActionService:SetPosition(b[1], b[4])
	end
end

-- 터치 버튼: 지금 쓸 수 있는 것만 보이게 (PC·패드에서는 버튼이 없어서 아무 일도 안 함)
task.spawn(function()
	while true do
		task.wait(0.1)
		local on = Skate.enabled and not SprayClient.precision
		local look = SprayClient.lookArt
		local canLike = look ~= nil and not look.mine and not look.liked
		local show = {
			ParisJump = on,
			ParisBoost = on,
			ParisMapBtn = Skate.enabled,
			ParisFlip = on and (Skate.mode == "air" or Skate.mode == "grind"),
			ParisInteract = on and (canLike or MapUI.nearMetro == true),
		}
		for name, visible in show do
			local btn = ContextActionService:GetButton(name)
			if btn then
				btn.Visible = visible
			end
		end
		if ContextActionService:GetButton("ParisInteract") then
			ContextActionService:SetTitle("ParisInteract", if canLike then "♥" else "🚇")
		end
	end
end)
