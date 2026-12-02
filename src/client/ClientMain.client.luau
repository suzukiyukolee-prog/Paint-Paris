-- 클라이언트 시작: 스케이트·칠하기·HUD 연결, 모바일/패드 버튼
local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("ParisShared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local SkateMath = require(Shared:WaitForChild("SkateMath"))
local PaintMath = require(Shared:WaitForChild("PaintMath"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local Skate = require(script.Parent:WaitForChild("Skate"))
local PaintClient = require(script.Parent:WaitForChild("PaintClient"))
local Hud = require(script.Parent:WaitForChild("Hud"))

-- 맵이 생길 때까지 기다림 (서버가 짓는 중일 수 있음)
Workspace:WaitForChild("ParisMap")

Skate.Start(GameConfig, SkateMath)
Hud.Start(GameConfig, Skate, PaintClient)
Remotes.Toast.OnClientEvent:Connect(Hud.Toast)
Remotes.Busted.OnClientEvent:Connect(Hud.Busted)
task.spawn(PaintClient.Start, GameConfig, PaintMath, Remotes, Skate, Hud.Toast)

-- 거리 소품 (이 화면에서 가까운 것만)
local PropClient = require(script.Parent:WaitForChild("PropClient"))
local PropPlaceholders = require(script.Parent:WaitForChild("PropPlaceholders"))
local PropCatalog = require(Shared:WaitForChild("PropCatalog"))
local PropData = require(ReplicatedStorage:WaitForChild("ParisPropData"):WaitForChild("PropData"))
task.spawn(PropClient.Start, PropCatalog, PropPlaceholders, PropData)

-- 건물 외벽 디테일 (이 화면에서 가까운 벽만)
local FacadeClient = require(script.Parent:WaitForChild("FacadeClient"))
local FacadeKit = require(Shared:WaitForChild("FacadeKit"))
task.spawn(FacadeClient.Start, FacadeKit, GameConfig.Facade)

-- 효과음
local SoundFx = require(script.Parent:WaitForChild("SoundFx"))
task.spawn(SoundFx.Start, GameConfig, Skate, Remotes)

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
		if inputState == Enum.UserInputState.Begin then
			fn()
		end
		return Enum.ContextActionResult.Sink
	end
end

ContextActionService:BindAction("ParisSpray", hold(function(v)
	PaintClient.sprayHeld = v
end), true, Enum.KeyCode.ButtonR2)
ContextActionService:BindAction("ParisBoost", hold(function(v)
	Skate.boostHeld = v
end), true, Enum.KeyCode.ButtonL2)
ContextActionService:BindAction("ParisTag", tap(function()
	PaintClient.Tag()
end), true, Enum.KeyCode.ButtonX)
ContextActionService:BindAction("ParisColor", tap(function()
	PaintClient.CycleColor()
end), true, Enum.KeyCode.ButtonY)

ContextActionService:SetTitle("ParisSpray", "칠하기")
ContextActionService:SetTitle("ParisBoost", "부스트")
ContextActionService:SetTitle("ParisTag", "태그")
ContextActionService:SetTitle("ParisColor", "색")
ContextActionService:SetPosition("ParisSpray", UDim2.new(1, -95, 1, -170))
ContextActionService:SetPosition("ParisBoost", UDim2.new(1, -170, 1, -95))
ContextActionService:SetPosition("ParisTag", UDim2.new(1, -170, 1, -170))
ContextActionService:SetPosition("ParisColor", UDim2.new(1, -95, 1, -245))
