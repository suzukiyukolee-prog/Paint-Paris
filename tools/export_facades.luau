-- 외벽 디테일을 로블록스와 같은 CFrame 계산으로 뽑아 data/facades.json 에 저장 (3D 미리보기 확인용)
-- 실행: lune run tools/export_facades.luau   (저장소 맨 위 폴더에서)
-- 시작 지점(퐁뇌프)과 노트르담 주변 500스터드 안의 벽만 (파일 크기 때문)
local roblox = require("@lune/roblox")
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local serde = require("@lune/serde")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local function load(path: string)
	return luau.load(fs.readFile(path), { debugName = path, environment = { Color3 = roblox.Color3 }, injectGlobals = true })()
end
local FacadeKit = load("src/shared/FacadeKit.luau")
local MapBuilder = luau.load(fs.readFile("src/server/MapBuilder.luau"), { debugName = "MapBuilder", environment = { Vector3 = Vector3, CFrame = CFrame, Color3 = roblox.Color3, Instance = roblox.Instance, Enum = roblox.Enum }, injectGlobals = true })()
local Meta = load("src/data/Meta.luau")
local Slots = load("src/data/Slots.luau")

local centers = { { Meta.spawn[1], Meta.spawn[2] } }
for _, s in Slots do
	if s.id == "Cathedrale_Notre_Dame_de_Paris" then
		table.insert(centers, { s.x, s.z })
	end
end
local R = 500
local THICK = 1.5

local out = {}
local walls = 0
for i = 1, Meta.blockChunks do
	for _, b in load(("src/data/Blocks%d.luau"):format(i)) do
		local w = b.w
		for k = 1, #w - 4, 5 do
			local ax, az, bx, bz, h = w[k], w[k + 1], w[k + 2], w[k + 3], w[k + 4]
			local mx, mz = (ax + bx) / 2, (az + bz) / 2
			local near = false
			for _, c in centers do
				if (mx - c[1]) ^ 2 + (mz - c[2]) ^ 2 < R * R then
					near = true
				end
			end
			local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
			if near and len > 0.05 then
				walls += 1
				-- MapBuilder.wall 과 같은 계산
				local mid = Vector3.new(mx, h / 2, mz)
				local cf = MapBuilder.faceAlong(mid, Vector3.new(bx - ax, 0, bz - az))
				for _, pc in FacadeKit.Pieces(len + THICK, h, THICK) do
					local pcf = cf * CFrame.new(pc[2], pc[3], pc[4]) * CFrame.Angles(0, 0, pc[8])
					local c = { pcf:GetComponents() }
					local q = {}
					for j = 1, #c do
						q[j] = math.floor(c[j] * 1000 + 0.5) / 1000
					end
					table.insert(out, { pc[1], q, { pc[5], pc[6], pc[7] } })
				end
			end
		end
	end
end
fs.writeFile("data/facades.json", serde.encode("json", out))
print(("외벽 디테일: 벽 %d개, 조각 %d개 → data/facades.json"):format(walls, #out))
