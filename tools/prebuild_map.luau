-- 건물·다리·강둑 파트를 미리 만들어 src/prebuilt/ParisMap.rbxm 로 저장합니다 (지형 제외).
-- 접속기는 열 때마다 장소 파일을 새로 만들어서, 이게 없으면 플레이할 때마다 파트 1만 개를 지어야 해요.
-- 실행: lune run tools/prebuild_map.luau   (저장소 맨 위 폴더에서, node tools/convert.mjs 다음에)
local roblox = require("@lune/roblox")
local fs = require("@lune/fs")
local luau = require("@lune/luau")

local env = {
	Vector3 = roblox.Vector3,
	CFrame = roblox.CFrame,
	Color3 = roblox.Color3,
	Instance = roblox.Instance,
	Enum = roblox.Enum,
	typeof = roblox.typeof or typeof,
}
local function load(path: string, e)
	return luau.load(fs.readFile(path), { debugName = path, environment = e or {}, injectGlobals = true })()
end

local data = {
	meta = load("src/data/Meta.luau"),
	heroes = load("src/data/Heroes.luau"),
	river = load("src/data/River.luau"),
	terrain = {},
	slots = load("src/data/Slots.luau"),
	mapInfo = load("src/props/MapInfo.luau"),
	blocks = {},
}
for i = 1, data.meta.blockChunks do
	table.insert(data.blocks, load(("src/data/Blocks%d.luau"):format(i)))
end

local game = roblox.Instance.new("DataModel")
local workspace = game:GetService("Workspace")
local MapConfig = load("src/server/MapConfig.luau", env)
local MapBuilder = load("src/server/MapBuilder.luau", env)
local SpotLayout = load("src/shared/SpotLayout.luau")
local result = MapBuilder.Build(data, { workspace = workspace, SpotLayout = SpotLayout }, MapConfig)

local map = workspace:FindFirstChild("ParisMap")
map:SetAttribute("DataStamp", data.meta.stamp)
map:SetAttribute("SpotStamp", data.mapInfo.spotStamp)
map:SetAttribute("Prebuilt", true)
fs.writeDir("src/prebuilt")
fs.writeFile("src/prebuilt/ParisMap.rbxm", roblox.serializeModel({ map }))
print(("미리 만든 맵: 파트 %d개, 데이터 지문 %s → src/prebuilt/ParisMap.rbxm"):format(result.parts, data.meta.stamp))
