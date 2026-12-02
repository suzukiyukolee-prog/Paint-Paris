-- 서버 시작: 맵이 구워져 있지 않으면 지금 짓고, 다 지은 뒤 캐릭터를 내보냅니다.
local Workspace = game:GetService("Workspace")
local Players = game:GetService("Players")
local ServerStorage = game:GetService("ServerStorage")
local StarterPlayer = game:GetService("StarterPlayer")
local Lighting = game:GetService("Lighting")

local MapConfig = require(script.Parent.MapConfig)

-- 카메라가 지붕 위로 올라가지 않게 (지붕 생략 최적화와 짝)
StarterPlayer.CameraMaxZoomDistance = MapConfig.CameraMaxZoom
Players.PlayerAdded:Connect(function(player)
	player.CameraMaxZoomDistance = MapConfig.CameraMaxZoom
end)

-- 파리 오후 분위기 (가벼운 설정만)
Lighting.ClockTime = 16.2
Lighting.GeographicLatitude = 48.86
if not Lighting:FindFirstChildOfClass("Atmosphere") then
	local atmo = Instance.new("Atmosphere")
	atmo.Density = 0.3
	atmo.Offset = 0.1
	atmo.Haze = 1.2
	atmo.Color = Color3.fromRGB(214, 200, 182)
	atmo.Decay = Color3.fromRGB(120, 110, 100)
	atmo.Parent = Lighting
end

if Workspace:FindFirstChild("ParisMap") or not MapConfig.BuildOnServerStart then
	return
end

-- 맵을 짓는 동안 캐릭터가 허공에 떨어지지 않도록 잠시 멈춤
Players.CharacterAutoLoads = false

local MapBuilder = require(script.Parent.MapBuilder)
local data = require(script.Parent.MapData)
local result = MapBuilder.Build(data, {
	workspace = Workspace,
	terrain = Workspace.Terrain,
	assets = ServerStorage:FindFirstChild("ParisAssets"),
	yield = function()
		task.wait()
	end,
}, MapConfig)
print(("[ParisMap] 서버 시작 시 생성: 파트 %d개, %.1f초. Studio에서 MapBaker로 구워두면 이 시간이 없어집니다."):format(result.parts, result.seconds))

Players.CharacterAutoLoads = true
for _, player in Players:GetPlayers() do
	if not player.Character then
		task.spawn(player.LoadCharacter, player)
	end
end
