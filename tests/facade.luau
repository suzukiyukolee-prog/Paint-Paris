-- 건물 외벽 디테일 계산 + 벽 바깥 방향(+X) 검사 (Lune)
-- 실행: lune run tests/facade.luau   (저장소 맨 위 폴더에서)
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local function load(path: string)
	return luau.load(fs.readFile(path), { debugName = path, environment = { Color3 = roblox.Color3 }, injectGlobals = true })()
end
local FacadeKit = load("src/shared/FacadeKit.luau")
local GameConfig = load("src/shared/GameConfig.luau")
local Meta = load("src/data/Meta.luau")
local River = load("src/data/River.luau")

local passed, failed = 0, 0
local function check(name: string, ok: boolean, detail: string?)
	if ok then
		passed += 1
		print("  통과  " .. name)
	else
		failed += 1
		print("  실패  " .. name .. (if detail then " — " .. detail else ""))
	end
end

print("외벽 조각")
do
	local T = 1.5
	local len, h = 61.5, 57 -- 20m 조각, 19m 건물
	local pieces = FacadeKit.Pieces(len, h, T)
	local kinds, inside, front = {}, true, true
	for _, p in pieces do
		kinds[p[1]] = (kinds[p[1]] or 0) + 1
		if math.abs(p[4]) + p[7] / 2 > (len - T) / 2 + 0.01 then
			inside = false
		end
		if p[1] ~= "mansard" and p[2] - p[5] / 2 < T / 2 - 0.01 then
			front = false -- 벽 안으로 파고듦
		end
	end
	check(("조각 %d개 (20개 이하)"):format(#pieces), #pieces > 0 and #pieces <= 20)
	check("모든 조각이 벽 길이 안", inside)
	check("장식은 벽 바깥 면(+X) 앞에 붙음", front)
	local _, floors = FacadeKit.Bays(len, h, T)
	check(("창 칸 = 4m 칸 수 (%d)"):format(kinds.glass or 0), kinds.glass == math.floor((len - T) / FacadeKit.Bay))
	check(("위층 %d개 (19m 건물 → 4~5층)"):format(floors), floors >= 4 and floors <= 5)
	check("발코니 2줄 (2층·꼭대기층)", kinds.rail == 2 and kinds.slab == 2)
	local shutterTop, corniceBottom, mansardTop = 0, math.huge, 0
	for _, p in pieces do
		local bottomY = p[3] - p[6] / 2 + h / 2
		local topY = p[3] + p[6] / 2 + h / 2
		if p[1] == "shutter" then
			shutterTop = topY
		elseif p[1] == "cornice" then
			corniceBottom = math.min(corniceBottom, bottomY)
		elseif p[1] == "mansard" then
			mansardTop = p[3] + h / 2 + FacadeKit.Mansard / 2
		end
	end
	-- 그림판(벽 면 + CanvasOffset)이 창·셔터보다 앞에 있어야 그림이 가려지지 않음
	local canvasOut = T / 2 + GameConfig.Paint.CanvasOffset
	local flatFront, flatKinds = 0, { glass = true, shutter = true, frame = true }
	for _, p in pieces do
		if flatKinds[p[1]] then
			flatFront = math.max(flatFront, p[2] + p[5] / 2)
		end
	end
	check(("창·셔터 앞면 %.2f < 그림판 %.2f"):format(flatFront, canvasOut), flatFront > 0 and flatFront < canvasOut)
	check("셔터는 1층에만", shutterTop > 0 and shutterTop < h / 2)
	local _ = corniceBottom
	check(("망사르드 지붕 꼭대기 = 벽 높이 + 4m (%.1f)"):format(mansardTop), math.abs(mansardTop - (h + FacadeKit.Mansard)) < 0.01)
	check("너무 짧은 벽은 장식 없음", #FacadeKit.Pieces(6, 40, T) == 0)
end

print("벽 바깥 방향 (+X = 거리 쪽)")
do
	-- 변환기가 실제 외곽선으로 잰 값 (tools/convert.mjs wallCheck)
	check(("건물 벽 +X = 바깥 비율 %.2f%%"):format((Meta.wallOutward or 0) * 100), (Meta.wallOutward or 0) > 0.98)

	local water = 0
	for _, q in River.quayWalls do
		local ax, az, bx, bz = q[1], q[2], q[3], q[4]
		local L = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		if L > 0 then
			water += 1
		end
	end
	check(("강둑 벽 %d개"):format(water), water > 0)
end

print(("\n결과: 통과 %d, 실패 %d"):format(passed, failed))
if failed > 0 then
	error("실패한 검사가 있음")
end
