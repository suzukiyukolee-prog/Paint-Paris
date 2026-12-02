-- 게임 계산이 원본 웹 게임 공식과 같은 값을 내는지 검사 (Lune)
-- 실행: lune run tests/game_logic.luau   (저장소 맨 위 폴더에서)
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local env = { Color3 = roblox.Color3, Vector3 = roblox.Vector3 }
local function load(path: string)
	return luau.load(fs.readFile(path), { debugName = path, environment = env, injectGlobals = true })()
end

local GameConfig = load("src/shared/GameConfig.luau")
local SkateMath = load("src/shared/SkateMath.luau")
local HeatModel = load("src/shared/HeatModel.luau")
local PaintMath = load("src/shared/PaintMath.luau")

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
local function near(a: number, b: number, eps: number): boolean
	return math.abs(a - b) <= eps
end

local M = GameConfig.M
local S, C, P = GameConfig.Skate, GameConfig.Cops, GameConfig.Paint
local DT = 1 / 60

print("스케이트 (원본 updatePlayer)")
do
	local st = { speed = 0, heading = 0, turn = 0, boost = 1 }
	local t = 0
	while st.speed < S.MaxSpeed - 1e-6 and t < 5 do
		SkateMath.step(st, { throttle = 1, turn = 0, boost = false, spraying = false }, DT, S)
		t += DT
	end
	-- 원본: 15 m/s² 로 13 m/s 까지 = 0.867초
	check("W로 최고속도 13 m/s 도달 시간 ≈ 0.87초", near(t, 13 / 15, 2 * DT), ("%.3f초"):format(t))
	check("최고속도 = 13 m/s × 3 = 39 스터드/초", near(st.speed, 39, 1e-6), tostring(st.speed))

	for _ = 1, 60 do
		SkateMath.step(st, { throttle = 0, turn = 0, boost = false, spraying = false }, DT, S)
	end
	-- 원본: 매 프레임 speed *= 1 - 0.7·dt
	local expected = 39 * (1 - 0.7 * DT) ^ 60
	check("손 떼고 1초 감속 = 39 × (1−0.7/60)^60", near(st.speed, expected, 1e-6), ("%.3f vs %.3f"):format(st.speed, expected))

	local b = { speed = 0, heading = 0, turn = 0, boost = 1 }
	local boostingAll = true
	for _ = 1, 120 do
		boostingAll = SkateMath.step(b, { throttle = 1, turn = 0, boost = true, spraying = false }, DT, S) and boostingAll
	end
	-- 원본 특성: 부스트 가속 30 > 초과 감속 24 라서 22 m/s 를 넘어 초당 +6 m/s 씩 계속 빨라짐
	-- 2초 부스트: 22 m/s 도달(0.733초) 뒤 1.267초 × 6 = 29.6 m/s = 88.8 스터드
	local expectedBoost = (22 + 6 * (2 - 22 / 30)) * M
	check("Shift 부스트 2초 = 원본 공식 29.6 m/s (88.8)", near(b.speed, expectedBoost, 0.05), ("%.2f vs %.2f"):format(b.speed, expectedBoost))
	check("부스트 2초 사용 후 게이지 1 − 0.64 = 0.36", near(b.boost, 0.36, 1e-6), tostring(b.boost))
	check("2초 내내 부스트 유지", boostingAll)

	local sp = { speed = 60, heading = 0, turn = 0, boost = 1 }
	for _ = 1, 120 do
		SkateMath.step(sp, { throttle = 1, turn = 0, boost = false, spraying = true }, DT, S)
	end
	check("칠하는 중 최고속도 7 m/s = 21", near(sp.speed, 21, 1e-6), tostring(sp.speed))

	local tr = { speed = 0, heading = 0, turn = 1, boost = 1 }
	SkateMath.step(tr, { throttle = 0, turn = 1, boost = false, spraying = false }, DT, S)
	check("정지 상태 회전 2.7 rad/s", near(-tr.heading, 2.7 * DT, 1e-9), tostring(tr.heading))
	local fx, fz = SkateMath.forward(0)
	check("heading 0 = 정면 −Z (로블록스 기본 방향)", near(fx, 0, 1e-9) and near(fz, -1, 1e-9))
	local rx = SkateMath.forward(-0.5)
	check("오른쪽으로 돌면 +X 쪽을 봄", rx > 0)

	local rev = { speed = 0, heading = 0, turn = 0, boost = 1 }
	for _ = 1, 240 do
		SkateMath.step(rev, { throttle = -1, turn = 0, boost = false, spraying = false }, DT, S)
	end
	check("후진 최고 4 m/s = −12", near(rev.speed, -12, 1e-6), tostring(rev.speed))
end

print("수배 (원본 updateCops)")
do
	local st = { heat = 0, peak = 0, lastSeen = -99 }
	local now = 0
	local spotted = HeatModel.seen(st, true, 0.1, now, C)
	check("처음 들키면 수배 1 + 발각 알림", spotted and near(st.heat, 1 + 0.032, 1e-9), tostring(st.heat))
	for _ = 2, 100 do
		now += 0.1
		HeatModel.seen(st, true, 0.1, now, C)
	end
	-- 경찰 1명이 10초 동안 칠하는 걸 봄: 1 + 0.32 × 10
	check("10초 들키며 칠하면 수배 4.2", near(st.heat, 4.2, 1e-6), tostring(st.heat))
	check("안 칠하면 새로 수배되지 않음", not HeatModel.cares({ heat = 0 }, false))
	check("이미 수배 중이면 안 칠해도 반응", HeatModel.cares({ heat = 0.5 }, false))

	local bonus, escapedAt = nil, nil
	local t0 = now
	while not bonus and now < t0 + 60 do
		now += 0.1
		bonus = HeatModel.cool(st, 0.1, now, C)
		if bonus then
			escapedAt = now - t0
		end
	end
	-- 5초 기다린 뒤 초당 0.38 감소: 5 + 4.2/0.38 ≈ 16.05초
	check("따돌리기까지 ≈ 16초", escapedAt ~= nil and near(escapedAt, 5 + 4.2 / 0.38, 0.25), tostring(escapedAt))
	check("따돌림 보너스 = 반올림(4.2) × 250 = 1000", bonus == 1000, tostring(bonus))

	local capped = { heat = 4.99, peak = 0, lastSeen = 0 }
	for _ = 1, 50 do
		HeatModel.seen(capped, true, 0.1, 0, C)
	end
	check("수배 최대 5", capped.heat == 5)
	check("경찰 수: 수배 0 → 5명, 3 → 11명, 5 → 15명", HeatModel.wantedCops(0, C) == 5 and HeatModel.wantedCops(3.7, C) == 11 and HeatModel.wantedCops(5, C) == 15)
	check("추격 속도 수배 2 = (9.6 + 1.4) m/s = 33", near(HeatModel.chaseSpeed(2, C), 33, 1e-9))
	check("체포 거리 1.25m(+몸 두께)", near(C.BustDistance, 1.25 * M + 0.5, 1e-9))
	check("경찰 시야 24m = 72 스터드", C.ViewRange == 72)
end

print("칠하기 계산")
do
	local function count(r)
		return #PaintMath.brush(50, 50, r, 200, 200) // 2
	end
	check("가는 붓 1칸", count(P.BrushRadius[1]) == 1, tostring(count(P.BrushRadius[1])))
	check("보통 붓 5칸", count(P.BrushRadius[2]) == 5, tostring(count(P.BrushRadius[2])))
	check("굵은 붓 21칸", count(P.BrushRadius[3]) == 21, tostring(count(P.BrushRadius[3])))
	check("벽 가장자리에서 잘림", #PaintMath.brush(0, 0, P.BrushRadius[3], 200, 200) // 2 < 21)

	local okKeys = true
	for _, v in { { 0, 0, 0 }, { 1, 9, 398 }, { 0, 3, 17 }, { 1, 0, 999 } } do
		local side, row, col = PaintMath.unkey(PaintMath.key(v[1], v[2], v[3]))
		okKeys = okKeys and side == v[1] and row == v[2] and col == v[3]
	end
	check("칸 번호 ↔ 키 왕복", okKeys)

	-- 칸 중심 → 로컬 → 다시 칸: 같은 칸이어야 (양쪽 면)
	local okRound = true
	local sx, sy, sz = 1.5, 54, 61.5
	for side = 0, 1 do
		for _, cr in { { 0, 0 }, { 5, 3 }, { 39, 9 } } do
			local x, y, z = PaintMath.cellToLocal(side, cr[1], cr[2], sx, sy, sz, P.Cell, 0)
			local s2, c2, r2 = PaintMath.localToCell(x, y, z, if side == 1 then 1 else -1, sy, sz, P.Cell)
			okRound = okRound and s2 == side and c2 == cr[1] and r2 == cr[2]
		end
	end
	check("칸 중심 좌표 ↔ 칸 왕복 (양쪽 면)", okRound)
	check("윗면·옆끝은 칠 불가", PaintMath.localToCell(0, 27, 0, 0, sy, sz, P.Cell) == nil)
	local cols, rows = PaintMath.dims(54, 61.5, P.Cell, P.PaintHeight)
	check("건물 벽: 처마 아래 13.5스터드까지만 9줄", rows == 9 and cols == 41, ("%d×%d"):format(cols, rows))

	local okStroke = true
	local pts = PaintMath.stroke(0, 0, 20, 7, 1)
	local pc, pr = 0, 0
	for i = 1, #pts, 2 do
		if math.abs(pts[i] - pc) > 1 or math.abs(pts[i + 1] - pr) > 1 then
			okStroke = false
		end
		pc, pr = pts[i], pts[i + 1]
	end
	check("빠르게 그어도 칸 사이 빈틈 없음", okStroke and pc == 20 and pr == 7)
	local rect = PaintMath.tagRect(10, 4, "KAPOW", P.TagHeight[2], P.Cell, 41, 10)
	check("태그 글자 칸이 벽 안에만", #rect > 0 and (function()
		for i = 1, #rect, 2 do
			if rect[i] < 0 or rect[i] >= 41 or rect[i + 1] < 0 or rect[i + 1] >= 10 then
				return false
			end
		end
		return true
	end)())
	check("점령 20칸 · 칸당 5점 · 점령 300점", P.ClaimCells == 20 and P.CellScore == 5 and P.ClaimScore == 300)
end

print("스크립트 문법")
for _, dir in { "src/shared", "src/game", "src/client", "src/server" } do
	for _, name in fs.readDir(dir) do
		if name:match("%.luau$") then
			local ok, err = pcall(luau.compile, fs.readFile(dir .. "/" .. name))
			check(dir .. "/" .. name, ok, if ok then nil else tostring(err))
		end
	end
end

print(("\n결과: 통과 %d, 실패 %d"):format(passed, failed))
if failed > 0 then
	error("실패한 검사가 있음")
end
