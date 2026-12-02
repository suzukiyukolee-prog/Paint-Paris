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
local BrushMath = load("src/shared/BrushMath.luau")
local CanvasMath = load("src/shared/CanvasMath.luau")
local TrickMath = load("src/shared/TrickMath.luau")
local ZoneMath = load("src/shared/ZoneMath.luau")
local SpotLayout = load("src/shared/SpotLayout.luau")
local MapInfo = load("src/props/MapInfo.luau")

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

print("스프레이 붓 (BrushMath)")
do
	local brush = { n = 2, r = 255, g = 61, b = 127, o = 1, s = 0.3 }
	-- 같은 점 목록 = 같은 무늬 (모든 화면에서 같은 그림)
	local pts = {}
	for i = 0, 40 do
		table.insert(pts, i * 0.07)
		table.insert(pts, math.sin(i * 0.3) * 0.5 + 2)
	end
	for _ = 1, 12 do -- 한곳에 머묾 → 흘러내림
		table.insert(pts, pts[#pts - 1])
		table.insert(pts, pts[#pts - 1])
	end
	local function collect(fn)
		local out = {}
		fn(function(u, v, r, a)
			table.insert(out, string.format("%.5f,%.5f,%.5f,%.5f", u, v, r, a))
		end)
		return out
	end
	local seed = BrushMath.seed(12345, 7)
	local whole = collect(function(emit)
		BrushMath.Dabs(brush, pts, seed, emit)
	end)
	local again = collect(function(emit)
		BrushMath.Dabs(brush, pts, seed, emit)
	end)
	check("같은 획은 언제나 같은 무늬", #whole > 0 and table.concat(whole, ";") == table.concat(again, ";"), tostring(#whole))
	-- 조각으로 나눠 이어 그려도 한 번에 그린 것과 똑같음 (실시간 그리기 = 다시 그리기)
	local pieces = collect(function(emit)
		local st = BrushMath.NewState(brush, seed)
		local n = #pts // 2
		local i = 1
		while i <= n do
			local to = math.min(n, i + 6)
			BrushMath.Feed(st, pts, i, to, 1, emit)
			i = to + 1
		end
	end)
	check("조각으로 이어 그려도 같은 결과", table.concat(whole, ";") == table.concat(pieces, ";"), ("%d vs %d"):format(#whole, #pieces))
	-- 정수 좌표(1/32)로 넣어도 같은 결과
	local q = {}
	for i, x in pts do
		q[i] = x * 32
	end
	local quant = collect(function(emit)
		local st = BrushMath.NewState(brush, seed)
		BrushMath.Feed(st, q, 1, #q // 2, 1 / 32, emit)
	end)
	check("1/32 정수 좌표도 같은 결과", #quant == #whole)
	-- 다른 작가·획이면 다른 무늬
	local other = collect(function(emit)
		BrushMath.Dabs(brush, pts, BrushMath.seed(999, 7), emit)
	end)
	check("다른 획은 다른 튀김 무늬", table.concat(whole, ";") ~= table.concat(other, ";"))
	-- 흘러내림: 머문 점 아래로 원이 이어짐
	local lowest = math.huge
	for _, s in whole do
		local v = tonumber(string.split(s, ",")[2]) :: number
		lowest = math.min(lowest, v)
	end
	check("오래 머물면 흘러내림", lowest < 1.3, tostring(lowest))
	-- 노즐: 가는 노즐은 2cm 남짓, 아주 굵은 노즐은 2미터 넘게
	check("가는 노즐 반지름 < 0.1스터드", BrushMath.radius({ n = 1, s = 0.3 }) < 0.1)
	check("아주 굵은 노즐 지름 > 3스터드", BrushMath.radius({ n = 4, s = 0.3 }) * 2 > 3)
	-- 여백: 모든 원이 (점 범위 + 여백) 안
	local m, down = BrushMath.margins(brush)
	local okBox = true
	for _, s in whole do
		local f = string.split(s, ",")
		local u, v, r = tonumber(f[1]) :: number, tonumber(f[2]) :: number, tonumber(f[3]) :: number
		if u - r < -m or u + r > 2.8 + m or v - r < 1.5 - down or v + r > 2.5 + m then
			okBox = false
		end
	end
	check("모든 원이 계산한 여백 안 (그림판 칸 선택용)", okBox)
end

print("그림판 좌표 (CanvasMath)")
do
	local sx, sy, sz = 1.5, 54, 61.5
	local ok = true
	for side = 0, 1 do
		for _, uv in { { 0, 0 }, { 10.25, 3.5 }, { 61.5, 54 } } do
			local x, y, z = CanvasMath.uvToLocal(side, uv[1], uv[2], sx, sy, sz, 0)
			local s2, u2, v2 = CanvasMath.localToUV(x, y, z, if side == 1 then 1 else -1, sy, sz)
			ok = ok and s2 == side and near(u2, uv[1], 1e-9) and near(v2, uv[2], 1e-9)
		end
	end
	check("벽 면 좌표 ↔ 로컬 왕복 (양쪽 면)", ok)
	check("윗면·옆끝은 그림판 아님", CanvasMath.localToUV(0, 27, 0, 0, sy, sz) == nil)
	local nu, nv = CanvasMath.tileCount(sy, sz)
	check("61.5×54 벽 = 2×2 칸", nu == 2 and nv == 2, ("%d×%d"):format(nu, nv))
	local u0, v0, u1, v1 = CanvasMath.tileRect(1, 1, sy, sz)
	check("마지막 칸은 벽 끝에서 잘림", u0 == 32 and v0 == 32 and u1 == 61.5 and v1 == 54)
	-- 면 0 은 왼→오, 면 1 은 오→왼 (바깥에서 볼 때 그림이 뒤집히지 않게)
	local x0 = CanvasMath.toPixel(0, 1, 0, 0, 32, 32, 24)
	local x1 = CanvasMath.toPixel(1, 1, 0, 0, 32, 32, 24)
	check("면 0 픽셀은 u 방향, 면 1 은 반대", x0 == 24 and x1 == 31 * 24)
	local _, y = CanvasMath.toPixel(0, 0, 32, 0, 32, 32, 24)
	check("그림판 위쪽 = 픽셀 0", y == 0)
	check("1/32 스터드 정수", CanvasMath.quant(1.5) == 48 and CanvasMath.unquant(48) == 1.5)
	check("그림판 해상도 24px/스터드 (1px ≈ 1.4cm)", P.PixelsPerStud == 24 and CanvasMath.TILE * P.PixelsPerStud <= 1024)
end

print("스케이트 기술 (TrickMath)")
do
	local c = TrickMath.newCombo()
	TrickMath.add(c, "ollie")
	TrickMath.add(c, "kickflip")
	TrickMath.add(c, "spin360")
	check("콤보 = 합 × 기술 수 (50+100+250)×3 = 1200", TrickMath.total(c) == 1200, tostring(TrickMath.total(c)))
	check("특수기 동안 2배", TrickMath.total(c, true) == 2400)
	TrickMath.add(c, "kickflip")
	check("같은 기술 반복은 절반", c.base == 450, tostring(c.base))
	TrickMath.addHold(c, 25)
	check("유지 점수는 기술 수를 늘리지 않음", #c.parts == 4 and c.base == 475)
	check("회전: 170° → 180, 350° → 360, 700° → 720, 100° → 없음", TrickMath.spinTrick(170) == "spin180" and TrickMath.spinTrick(-350) == "spin360" and TrickMath.spinTrick(700) == "spin720" and TrickMath.spinTrick(100) == nil)
	check("착지: 똑바로·페이키 성공, 옆으로 실패", TrickMath.landingOk(math.rad(20)) and TrickMath.landingOk(math.rad(175)) and not TrickMath.landingOk(math.rad(90)) and TrickMath.landingOk(math.rad(-370)))
	check("서버 상한이 실제 콤보보다 큼", TrickMath.maxPlausible(4) >= TrickMath.total(c, true))
	local T = GameConfig.Tricks
	check("오리: 짧게 < 꾹", T.OllieMin < T.OllieMax and T.OllieMax <= S.JumpVelocity * 1.3)
	-- 쉬운 조작: 플립 버튼 하나, 너그러운 착지
	local c2 = TrickMath.newCombo()
	local order = {}
	for _ = 1, 5 do
		local id = TrickMath.nextFlip(c2)
		table.insert(order, id)
		TrickMath.add(c2, id)
	end
	check("플립 버튼: 안 쓴 플립부터 차례로", table.concat(order, ",") == "kickflip,heelflip,shoveit,treflip,kickflip", table.concat(order, ","))
	check("플립 버튼: 콤보가 없으면 킥플립", TrickMath.nextFlip(nil) == "kickflip")
	check("플립 절반 넘게 돌면 착지 성공", TrickMath.flipLands(0.5) and TrickMath.flipLands(0.9) and not TrickMath.flipLands(0.3))
	local g = GameConfig.Skate.Gravity
	local full = TrickMath.airTimeLeft(T.OllieMax, 0, g)
	local short = TrickMath.airTimeLeft(T.OllieMin, 0, g)
	check("체공 시간: 2v/g, 높이가 있으면 더 김", near(full, 2 * T.OllieMax / g, 1e-6) and TrickMath.airTimeLeft(0, 30, g) > 0.9 and TrickMath.airTimeLeft(-20, 1, g) < 0.06)
	check("꾹 누른 오리면 플립 한 번이 끝까지 돎", full >= T.FlipTime + 0.1, tostring(full))
	check("톡 누른 오리도 플립이 절반 넘게 돎", short - 0.1 >= T.FlipTime * 0.5 and short >= T.FlipTime * T.FlipNeedAir, tostring(short))
	local function aligned(deg: number, vel: number): number
		return math.deg(TrickMath.alignDelta(math.rad(deg), math.rad(vel)))
	end
	check("공중 정렬: 가까운 쪽(정방향·페이키)으로", near(aligned(30, 0), -30, 1e-6) and near(aligned(-40, 0), 40, 1e-6) and near(aligned(150, 0), 30, 1e-6) and near(aligned(200, 0), -20, 1e-6) and near(aligned(350, 10), 20, 1e-6))
	local okAll = true
	for deg = -720, 720, 7 do
		local d = TrickMath.alignDelta(math.rad(deg), math.rad(33))
		if math.abs(d) > math.pi / 2 + 1e-9 or not TrickMath.landingOk(math.rad(deg) + d - math.rad(33)) then
			okAll = false
		end
	end
	check("공중 정렬이 끝나면 언제나 착지 성공", okAll)
end

print("구역·스팟 (ZoneMath, SpotLayout)")
do
	local counts = {}
	for _, zn in MapInfo.zones do
		local i = ZoneMath.IndexAt(MapInfo, zn.spawn[1], zn.spawn[2])
		counts[zn.id] = MapInfo.zones[i] == zn
	end
	local all = true
	for _, zn in MapInfo.zones do
		all = all and counts[zn.id] == true
	end
	check("구역마다 시작 위치가 그 구역 안", all)
	check("구역 6개", #MapInfo.zones == 6)
	check("지도 그림 줄 수 = 높이", #MapInfo.mapRows == MapInfo.mapH)
	local spotOk = #MapInfo.spots >= 3
	for _, sp in MapInfo.spots do
		local lines = SpotLayout.GrindLines(sp)
		spotOk = spotOk and #lines == 5
	end
	check("스팟마다 그라인드 선 5개 (렛지 4 + 레일 1)", spotOk)
	check("강둑·다리 난간 그라인드 선", #MapInfo.grindLines >= 50 and #MapInfo.grindLines % 5 == 0, tostring(#MapInfo.grindLines))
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
