--[[
	바닥 높이 재기 (행인·소품 공용).
	맵은 대부분 높이 0 이지만, 다리나 에셋으로 바꾼 곳은 바닥이 더 높거나 굽어 있습니다.
	위에서 아래로 한 번 쏴서 지형·맵 파트의 윗면을 찾고, 아무것도 없으면 0 을 돌려줍니다.
]]
local Workspace = game:GetService("Workspace")

local Ground = {}

local TOP = 16 -- 이 높이에서 아래로 (처마·발코니보다 낮게)
local DEPTH = 24

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.IgnoreWater = true
local map: Instance? = nil

local function refresh()
	map = Workspace:FindFirstChild("ParisMap")
	local list: { Instance } = { Workspace.Terrain }
	if map then
		table.insert(list, map)
	end
	params.FilterDescendantsInstances = list
end

-- 돌려주는 값: 바닥 높이, 실제로 바닥을 찾았는지
function Ground.At(x: number, z: number): (number, boolean)
	if not map or not (map :: Instance).Parent then
		refresh()
	end
	local hit = Workspace:Raycast(Vector3.new(x, TOP, z), Vector3.new(0, -DEPTH, 0), params)
	if hit and hit.Position.Y < TOP - 1 then
		return hit.Position.Y, true
	end
	return 0, false
end

return Ground
