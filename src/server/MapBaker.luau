--[[
	Studio에서 맵을 한 번 "구워" 장소 파일에 저장할 때 씁니다. (권장)
	Studio 상단 보기 → 명령 모음(Command Bar)에 아래 한 줄을 붙여넣고 실행:

		require(game.ServerScriptService.ParisMap.MapBaker).Bake()

	주의: 기존 workspace.ParisMap 을 지우고, 지형(Terrain)을 모두 지운 뒤 다시 만듭니다.
	다 끝나면 장소를 저장(Ctrl+S)하세요. 그다음부터는 서버 시작 시 다시 짓지 않습니다.
]]
local MapBaker = {}

function MapBaker.Bake(options: { keepTerrain: boolean? }?)
	local Workspace = game:GetService("Workspace")
	local ServerStorage = game:GetService("ServerStorage")
	local MapBuilder = require(script.Parent.MapBuilder)
	local MapConfig = require(script.Parent.MapConfig)
	local data = require(script.Parent.MapData)

	local old = Workspace:FindFirstChild("ParisMap")
	if old then
		old:Destroy()
	end
	if not (options and options.keepTerrain) then
		Workspace.Terrain:Clear()
	end
	-- 큰 맵을 위해 스트리밍 켜기 (Studio 편집 모드에서만 바꿀 수 있음)
	pcall(function()
		Workspace.StreamingEnabled = true
	end)

	print("[ParisMap] 굽는 중… (수십 초 걸릴 수 있어요)")
	local result = MapBuilder.Build(data, {
		workspace = Workspace,
		terrain = Workspace.Terrain,
		assets = ServerStorage:FindFirstChild("ParisAssets"),
		SpotLayout = require(game:GetService("ReplicatedStorage"):WaitForChild("ParisShared"):WaitForChild("SpotLayout")),
		yield = function()
			task.wait()
		end,
	}, MapConfig)
	print(("[ParisMap] 완료: 파트 %d개, 타일 %d개, %.1f초. 이제 장소를 저장하세요."):format(result.parts, result.tiles, result.seconds))
	return result
end

return MapBaker
