-- Lune으로 로블록스 없이 맵 빌더를 끝까지 실행해 검사합니다.
-- 실행: lune run tests/build_map.luau   (저장소 맨 위 폴더에서)
local roblox = require("@lune/roblox")
local fs = require("@lune/fs")
local luau = require("@lune/luau")

local function loadModule(path: string, env: { [string]: any }?)
	local source = fs.readFile(path)
	local fn = luau.load(source, { debugName = path, environment = env or {}, injectGlobals = true })
	return fn()
end

local game = roblox.Instance.new("DataModel")
local workspace = game:GetService("Workspace")

-- 로블록스 전역 흉내 (빌더 코드가 그대로 돌도록)
local env = {
	Vector3 = roblox.Vector3,
	CFrame = roblox.CFrame,
	Color3 = roblox.Color3,
	Instance = roblox.Instance,
	Enum = roblox.Enum,
	typeof = roblox.typeof or typeof,
}

-- 지형은 Lune에서 만들 수 없으므로 호출만 기록
local fillCalls, fillVolume = 0, 0
local badFill = 0
local terrainStub = {}
function terrainStub:FillBlock(cf, size, mat)
	fillCalls += 1
	fillVolume += size.X * size.Y * size.Z
	if size.X <= 0 or size.Y <= 0 or size.Z <= 0 then
		badFill += 1
	end
end
function terrainStub:SetMaterialColor() end

local data = {
	meta = loadModule("src/data/Meta.luau"),
	heroes = loadModule("src/data/Heroes.luau"),
	river = loadModule("src/data/River.luau"),
	terrain = loadModule("src/data/Terrain.luau"),
	slots = loadModule("src/data/Slots.luau"),
	mapInfo = loadModule("src/props/MapInfo.luau"),
	blocks = {},
}
for i = 1, data.meta.blockChunks do
	table.insert(data.blocks, loadModule(("src/data/Blocks%d.luau"):format(i)))
end

local MapConfig = loadModule("src/server/MapConfig.luau", env)
local MapBuilder = loadModule("src/server/MapBuilder.luau", env)

local SpotLayout = loadModule("src/shared/SpotLayout.luau")
local result = MapBuilder.Build(data, { workspace = workspace, terrain = terrainStub, SpotLayout = SpotLayout }, MapConfig)

-- 검사
local map = workspace:FindFirstChild("ParisMap")
assert(map, "ParisMap 이 workspace 에 없음")
local parts, nan, tiny, huge, unanchored = 0, 0, 0, 0, 0
local byClass = {}
local function isNaN(v: number)
	return v ~= v or v == math.huge or v == -math.huge
end
for _, d in map:GetDescendants() do
	if d:IsA("BasePart") then
		parts += 1
		byClass[d.ClassName] = (byClass[d.ClassName] or 0) + 1
		local p, s = d.CFrame.Position, d.Size
		local lv = d.CFrame.LookVector
		if isNaN(p.X) or isNaN(p.Y) or isNaN(p.Z) or isNaN(s.X) or isNaN(s.Y) or isNaN(s.Z) or isNaN(lv.X) or isNaN(lv.Y) or isNaN(lv.Z) then
			nan += 1
		end
		if s.X < 0.001 or s.Y < 0.001 or s.Z < 0.001 then
			tiny += 1
		end
		if s.X > 2048 or s.Y > 2048 or s.Z > 2048 then
			huge += 1
		end
		if not d.Anchored then
			unanchored += 1
		end
	end
end

print(("파트 %d개 (빌더 집계 %d), 타일 %d개"):format(parts, result.parts, result.tiles))
for k, v in byClass do
	print(("  %s: %d"):format(k, v))
end
print(("지형 FillBlock 호출 %d회"):format(fillCalls))
print(("문제: NaN %d, 너무 작은 크기 %d, 2048 초과 크기 %d, 고정 안 됨 %d, 잘못된 지형 %d"):format(nan, tiny, huge, unanchored, badFill))

local spawn = map:FindFirstChild("PontNeufSpawn")
assert(spawn, "시작 지점 없음")
print(("시작 지점: %.1f, %.1f"):format(spawn.CFrame.Position.X, spawn.CFrame.Position.Z))

-- 시작 지점 바로 아래가 다리 상판인지 (물에 빠지지 않는지)
local onBridge = false
for _, d in map.Bridges:GetDescendants() do
	if d:IsA("BasePart") then
		local rel = d.CFrame:PointToObjectSpace(spawn.CFrame.Position - roblox.Vector3.new(0, 1, 0))
		if math.abs(rel.X) <= d.Size.X / 2 + 0.5 and math.abs(rel.Z) <= d.Size.Z / 2 + 0.5 and math.abs(rel.Y) <= d.Size.Y / 2 + 2 then
			onBridge = true
			break
		end
	end
end
print("시작 지점 아래 다리 상판:", onBridge)

assert(nan == 0, "NaN 좌표 파트가 있음")
assert(tiny == 0, "크기가 너무 작은 파트가 있음")
assert(huge == 0, "로블록스 최대 크기(2048)를 넘는 파트가 있음")
assert(unanchored == 0, "고정되지 않은 파트가 있음")
assert(badFill == 0, "크기가 0 이하인 지형 채우기가 있음")

-- 슬롯 교체 판정: 겹친 슬롯(법원 안 생트샤펠, 루브르 안 피라미드)이 서로 간섭하지 않는지
do
	local function heroNamed(name)
		for _, b in data.heroes do
			if b.n == name then
				return b
			end
		end
		error("랜드마크 없음: " .. name)
	end
	local chapelle = heroNamed("Sainte-Chapelle")
	local pyramide = heroNamed("Pyramide du Louvre")
	local isRep = MapBuilder._isReplaced
	assert(isRep(data, chapelle, { Palais_de_Justice_de_Paris = true }) == false, "법원 교체가 생트샤펠을 지우면 안 됨")
	assert(isRep(data, chapelle, { Sainte_Chapelle = true }) == true, "생트샤펠 교체 시 회색 박스 생략")
	assert(isRep(data, pyramide, { Palais_du_Louvre = true }) == false, "루브르 교체가 피라미드를 지우면 안 됨")
	local unnamedInNotreDame = 0
	for _, b in data.heroes do
		if not b.n and isRep(data, b, { Cathedrale_Notre_Dame_de_Paris = true }) then
			unnamedInNotreDame += 1
		end
	end
	print("노트르담 교체 시 함께 빠지는 이름 없는 탑·파트:", unnamedInNotreDame)
	print("슬롯 교체 판정 검사 통과")
end

-- 만들어진 벽 파트의 방향: RightVector(+X) = 데이터의 (-dz, dx) 여야 외벽 장식·칠하기 면이 맞음
-- (Lune 0.10.4 CFrame.lookAt 이 -Z 방향에서 뒤집히던 문제 재발 방지)
do
	local function walk(model, fn)
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and (d:GetAttribute("Facade") or d:GetAttribute("QuayWall")) then
				fn(d)
			end
		end
	end
	local bad, total, axisAligned = 0, 0, 0
	walk(map, function(p)
		total += 1
		local look, right = p.CFrame.LookVector, p.CFrame.RightVector
		-- 정면이 수평이고 오른쪽 = 정면 × 위
		local want = look:Cross(roblox.Vector3.new(0, 1, 0))
		if math.abs(look.Y) > 1e-3 or (right - want.Unit).Magnitude > 1e-3 then
			bad += 1
		end
		if math.abs(look.X) < 1e-6 or math.abs(look.Z) < 1e-6 then
			axisAligned += 1
		end
	end)
	print(("벽 방향: %d개 중 틀림 %d (남북·동서로 딱 맞는 벽 %d개 포함)"):format(total, bad, axisAligned))
	assert(bad == 0, "벽 방향이 틀린 파트가 있음")
end

-- 미리 만든 맵(src/prebuilt/ParisMap.rbxm)이 지금 데이터와 같은지
do
	local ok, models = pcall(roblox.deserializeModel, fs.readFile("src/prebuilt/ParisMap.rbxm"))
	local pre = ok and models[1]
	assert(pre, "src/prebuilt/ParisMap.rbxm 없음 → lune run tools/prebuild_map.luau")
	local prebuiltParts = 0
	for _, d in pre:GetDescendants() do
		if d:IsA("BasePart") then
			prebuiltParts += 1
		end
	end
	print(("미리 만든 맵: 지문 %s (데이터 %s), 파트 %d (지금 빌드 %d)"):format(tostring(pre:GetAttribute("DataStamp")), data.meta.stamp, prebuiltParts, parts))
	assert(pre:GetAttribute("DataStamp") == data.meta.stamp, "미리 만든 맵이 오래됨 → lune run tools/prebuild_map.luau")
	assert(pre:GetAttribute("SpotStamp") == data.mapInfo.spotStamp, "미리 만든 맵의 스케이트 스팟이 오래됨 → lune run tools/prebuild_map.luau")
	assert(prebuiltParts == parts, "미리 만든 맵 파트 수가 다름 → lune run tools/prebuild_map.luau")
end

-- 지형 없이 파트만 담은 모델 파일 (Studio에 끌어다 놓고 모양 확인용)
fs.writeFile("out/ParisMap_parts.rbxm", roblox.serializeModel({ map }))
print("저장: out/ParisMap_parts.rbxm")
print("모든 검사 통과")
