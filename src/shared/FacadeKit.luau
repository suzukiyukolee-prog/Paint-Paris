--[[
	오스만 건물 외벽 디테일 (서버·클라이언트 공용 계산, 로블록스 객체 없이 동작 → Lune 테스트 가능)
	벽 파트 기준: 로컬 X = 두께(+X = 바깥, 길이 방향 Z), Y = 높이. 단위 스터드 (1m = 3)

	Pieces(length, height, thick) → { {kind, cx, cy, cz, sx, sy, sz, tilt}, ... }
	  cx, cy, cz : 벽 중심 기준 로컬 위치,  sx, sy, sz : 크기,  tilt : 로컬 Z축 회전(라디안)
]]
local M = 3

local FacadeKit = {
	Bay = 4 * M, -- 창 한 칸 폭 (4m)
	Ground = 4.7 * M, -- 1층(+메자닌 일부) 높이
	Floor = 3 * M, -- 위층 한 층
	Mansard = 4 * M, -- 지붕 높이
	MansardAngle = math.rad(70), -- 망사르드 아래쪽 경사(가파른 면)
	ShutterTop = 12, -- 셔터 윗변 (칠하는 높이 15 안)
}

-- 외벽 디테일 조각 목록. 길이·높이가 너무 작으면 빈 목록
function FacadeKit.Pieces(length: number, height: number, thick: number)
	local out = {}
	local L = length - thick -- 벽 파트는 모서리를 닫으려고 양 끝을 두께/2씩 늘려 둠
	if L < FacadeKit.Bay * 0.75 or height < 9 then
		return out
	end
	local face = thick / 2
	local function add(kind, cx, cy, cz, sx, sy, sz, tilt)
		table.insert(out, { kind, cx, cy, cz, sx, sy, sz, tilt or 0 })
	end
	local base = -height / 2 -- 벽 바닥 (로컬 Y)

	-- 1층: 금속 셔터(칠하는 면 바로 뒤) + 처마 띠
	add("shutter", face + 0.05, base + 0.4 + (FacadeKit.ShutterTop - 0.4) / 2, 0, 0.1, FacadeKit.ShutterTop - 0.4, L - 1.2)
	add("cornice", face + 0.4, base + FacadeKit.Ground, 0, 0.8, 1, L) -- 칠하는 높이(13.5) 바로 위

	-- 위층: 창 줄(칸마다 세로 유리) + 층 띠 + 발코니(2층·꼭대기층)
	local upperTop = height - 1.2
	local upperBottom = FacadeKit.Ground + 0.6
	local floors = math.floor((upperTop - upperBottom) / FacadeKit.Floor)
	if floors >= 1 then
		local bays = math.max(1, math.floor(L / FacadeKit.Bay))
		local span = bays * FacadeKit.Bay
		local glassH = floors * FacadeKit.Floor - 1.4
		for i = 0, bays - 1 do
			local z = -span / 2 + (i + 0.5) * FacadeKit.Bay
			add("glass", face + 0.06, base + upperBottom + glassH / 2 + 0.4, z, 0.12, glassH, FacadeKit.Bay * 0.42)
		end
		for f = 1, floors - 1 do
			add("band", face + 0.2, base + upperBottom + f * FacadeKit.Floor, 0, 0.4, 0.9, L)
		end
		local balconyFloors = { 1 }
		if floors >= 4 then
			table.insert(balconyFloors, floors)
		end
		for _, f in balconyFloors do
			local y = base + upperBottom + (f - 1) * FacadeKit.Floor
			add("slab", face + 0.9, y + 0.2, 0, 1.8, 0.4, L - 0.6)
			add("rail", face + 1.7, y + 1.5, 0, 0.15, 2.4, L - 0.6)
		end
		add("cornice", face + 0.5, base + height - 0.6, 0, 1, 1.2, L)
	end

	-- 지붕: 바깥 윗변에서 안쪽으로 기울어진 망사르드 판 (지붕이 없는 블록 윗부분을 가려 줌)
	local a = FacadeKit.MansardAngle
	local slope = FacadeKit.Mansard / math.sin(a)
	local tilt = math.pi / 2 - a -- 로컬 Y축을 안쪽(-X)으로 눕힘
	add("mansard", face - math.cos(a) * slope / 2, base + height + FacadeKit.Mansard / 2, 0, 0.6, slope, L, tilt)
	return out
end

-- 모듈 에셋용: 칸(bay) 위치 목록 { z, floorCount }
function FacadeKit.Bays(length: number, height: number, thick: number)
	local L = length - thick
	local bays = math.max(0, math.floor(L / FacadeKit.Bay))
	local floors = math.max(0, math.floor((height - 1.2 - FacadeKit.Ground - 0.6) / FacadeKit.Floor))
	local zs = {}
	local span = bays * FacadeKit.Bay
	for i = 0, bays - 1 do
		table.insert(zs, -span / 2 + (i + 0.5) * FacadeKit.Bay)
	end
	return zs, floors
end

return FacadeKit
