-- 서버 시작: 맵이 구워져 있지 않으면 지금 짓고, 다 지은 뒤 캐릭터를 내보냅니다.
-- 빠른 길: ServerStorage.ParisPrebuilt.ParisMap(미리 만든 건물·다리 파트, tools/prebuild_map.luau)을
--         복제하고 지형만 짓습니다. 랜드마크 에셋(ServerStorage.ParisAssets)이 있으면 전부 새로 짓습니다.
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

-- 2D 텍스처 교체: MaterialService 안에 아래 이름의 MaterialVariant 가 있으면 그 재질 전체(지형 포함)에 씌움
local MaterialService = game:GetService("MaterialService")
for material, variant in MapConfig.MaterialVariants do
	local v = MaterialService:FindFirstChild(variant, true)
	if v and v:IsA("MaterialVariant") then
		pcall(function()
			MaterialService:SetBaseMaterialOverride((Enum.Material :: any)[material], variant)
		end)
	end
end

-- 지형 재질 색도 매번 다시 맞춤 (맵을 구워 저장한 플레이스는 아래에서 바로 끝나서 예전 진한 색이 남으므로)
for name, color in MapConfig.TerrainColors do
	pcall(function()
		Workspace.Terrain:SetMaterialColor((Enum.Material :: any)[name], color)
	end)
end

if Workspace:FindFirstChild("ParisMap") or not MapConfig.BuildOnServerStart then
	return
end

-- 맵을 짓는 동안 캐릭터가 허공에 떨어지지 않도록 잠시 멈춤
Players.CharacterAutoLoads = false

local MapBuilder = require(script.Parent.MapBuilder)
local data = require(script.Parent.MapData)
local started = os.clock()
local yield = function()
	task.wait()
end

local assets = ServerStorage:FindFirstChild("ParisAssets")

-- 올려 둔 랜드마크 에셋 불러오기 (MapConfig.LandmarkAssetIds)
do
	local InsertService = game:GetService("InsertService")
	local loaded, failed = 0, 0
	for id, assetId in MapConfig.LandmarkAssetIds or {} do
		if typeof(assetId) == "number" and assetId ~= 0 and not (assets and assets:FindFirstChild(id)) then
			local ok, result = pcall(function()
				return InsertService:LoadAsset(assetId)
			end)
			if ok and result then
				if not assets then
					assets = Instance.new("Folder")
					assets.Name = "ParisAssets"
					assets.Parent = ServerStorage
				end
				-- 불러온 것은 Model 한 겹에 싸여 있음. 그 안에 Model 이 하나뿐이면 그것을, 아니면 통째로 씀
				local kids = result:GetChildren()
				local model: Instance = if #kids == 1 and kids[1]:IsA("Model") then kids[1] else result
				model.Name = id
				model.Parent = assets
				loaded += 1
			else
				failed += 1
				warn(("[ParisMap] 랜드마크 에셋 %s(%s)을(를) 불러오지 못함: %s"):format(id, tostring(assetId), tostring(result)))
			end
		end
	end
	if loaded + failed > 0 then
		print(("[ParisMap] 랜드마크 에셋 %d개 불러옴, %d개 실패"):format(loaded, failed))
	end
end
local hasLandmarkAssets = assets ~= nil and #assets:GetChildren() > 0
local prebuiltFolder = ServerStorage:FindFirstChild("ParisPrebuilt")
local prebuilt = prebuiltFolder and prebuiltFolder:FindFirstChild("ParisMap")
local prebuiltOk = prebuilt ~= nil
	and prebuilt:GetAttribute("DataVersion") == data.meta.version
	and prebuilt:GetAttribute("DataStamp") == data.meta.stamp
	and prebuilt:GetAttribute("SpotStamp") == data.mapInfo.spotStamp
local SpotLayout = require(game:GetService("ReplicatedStorage"):WaitForChild("ParisShared"):WaitForChild("SpotLayout"))

if prebuiltOk and not hasLandmarkAssets then
	MapBuilder.BuildTerrain(data, Workspace.Terrain, MapConfig, yield)
	local map = (prebuilt :: Model):Clone()
	map.Parent = Workspace
	print(("[ParisMap] 미리 만든 맵 + 지형: %.1f초"):format(os.clock() - started))
else
	if prebuilt and not prebuiltOk then
		warn("[ParisMap] 미리 만든 맵이 데이터와 달라서 새로 지어요. (lune run tools/prebuild_map.luau)")
	end
	local result = MapBuilder.Build(data, {
		workspace = Workspace,
		terrain = Workspace.Terrain,
		assets = assets,
		yield = yield,
		SpotLayout = SpotLayout,
	}, MapConfig)
	print(("[ParisMap] 서버 시작 시 생성: 파트 %d개, %.1f초."):format(result.parts, result.seconds))
end

Players.CharacterAutoLoads = true
for _, player in Players:GetPlayers() do
	if not player.Character then
		task.spawn(player.LoadCharacter, player)
	end
end
