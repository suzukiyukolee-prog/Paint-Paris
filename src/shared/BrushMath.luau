--[[
	스프레이 붓 계산 (서버·클라이언트 공용, 결정적: 같은 스트로크는 모든 화면에서 같은 무늬)
	brush = { n = 노즐 번호(1~4), r, g, b = 색(0~255), o = 농도(0.05~1), s = 번짐(0~1) }
	점은 그림 좌표 u, v (스터드, 또는 scale 을 곱하면 스터드가 되는 정수).
	칠할 것을 emit(u, v, radius, alpha, soft, rot) 로 넘김 — 위치·반지름 스터드, alpha 0~1.
	soft = true 면 부드러운 분사 도장, false 면 또렷한 점(튄 방울·흘러내림).
	이어 그리기: State 를 만들어 두고 새 점이 올 때마다 Feed → 처음부터 한 번에 그린 것과 똑같은 결과.
]]
local BrushMath = {}

-- 노즐: 핵심 반지름(스터드)
BrushMath.Nozzles = {
	{ id = "fine", name = "가는 노즐", radius = 0.05 },
	{ id = "medium", name = "보통 노즐", radius = 0.22 },
	{ id = "fat", name = "굵은 노즐", radius = 0.6 },
	{ id = "ultra", name = "아주 굵은 노즐", radius = 1.6 },
}

function BrushMath.radius(brush): number
	local nz = BrushMath.Nozzles[brush.n] or BrushMath.Nozzles[2]
	return nz.radius * (0.7 + (brush.s or 0.3) * 1.6)
end

-- 점 사이 간격 (스터드): 반지름의 16%, 최소 1/50 스터드
function BrushMath.spacing(brush): number
	return math.max(0.02, BrushMath.radius(brush) * 0.16)
end

-- 이 붓이 점 밖으로 칠할 수 있는 거리 (튀는 입자) / 아래로 (흘러내림)
function BrushMath.margins(brush): (number, number)
	local r = BrushMath.radius(brush)
	return r * 2.8 + 0.05, r * 9.7 + 0.45
end

-- 32비트 xorshift (결정적 난수)
local function rng(seed: number)
	local x = bit32.bxor(seed, 0x9E3779B9)
	if x == 0 then
		x = 0x1234567
	end
	return function(): number
		x = bit32.bxor(x, bit32.lshift(x, 13))
		x = bit32.bxor(x, bit32.rshift(x, 17))
		x = bit32.bxor(x, bit32.lshift(x, 5))
		return x / 4294967296
	end
end
BrushMath.rng = rng

function BrushMath.seed(authorId: number, strokeId: number): number
	return bit32.band(authorId * 2654435761 + strokeId * 40503, 0xFFFFFFFF)
end

--[[
	분사 도장(stamp): 진짜 스프레이처럼 가운데가 진하고 가장자리로 갈수록 옅어지며, 끝은 고운 알갱이로 흩어짐.
	딱딱한 원을 겹치던 옛 방식(과녁 무늬가 보임) 대신, 이 알파 그림 한 장을 조금씩 돌려 가며 겹쳐 찍습니다.
	StampExtent: 도장 그림 한 변의 절반이 붓 반지름의 몇 배인지.
]]
BrushMath.StampExtent = 1.7

local function hash2(x: number, y: number, k: number): number
	local h = bit32.bxor(x * 374761393 + y * 668265263, k * 2246822519)
	h = bit32.bxor(h, bit32.rshift(h, 13)) * 1274126177
	h = bit32.bxor(h, bit32.rshift(h, 16))
	return bit32.band(h, 0xFFFFFF) / 0x1000000
end

-- 도장 알파(0~1) 배열, size × size, 행 우선
function BrushMath.StampAlpha(size: number): { number }
	local out = table.create(size * size, 0)
	local half = size / 2
	local ext = BrushMath.StampExtent
	for py = 0, size - 1 do
		for px = 0, size - 1 do
			local dx, dy = (px + 0.5 - half) / half, (py + 0.5 - half) / half
			local x = math.sqrt(dx * dx + dy * dy) * ext -- 붓 반지름 단위 거리
			local a = 0
			if x < ext then
				local f = math.exp(-((x / 0.74) ^ 2.3)) -- 가운데 진하고 부드럽게 옅어짐
				local n = hash2(px, py, 1)
				if x < 0.7 then
					a = f * (0.9 + 0.2 * n) -- 가운데: 고운 결
				else
					-- 가장자리: 안개가 알갱이로 바뀜 (점점 성기게)
					local grit = math.clamp((x - 0.7) / 0.6, 0, 1)
					local dotted = if n > 0.45 + grit * 0.35 then 1.9 else 0.25
					a = f * ((1 - grit) * (0.9 + 0.2 * n) + grit * dotted)
				end
				-- 바깥에 드문드문 날린 알갱이
				if x > 0.95 and hash2(px, py, 2) > 0.988 - (ext - x) * 0.012 then
					a = math.max(a, 0.5 * (1 - (x - 0.95) / (ext - 0.95)) ^ 0.6)
				end
				-- 도장 그림 가장자리에서 완전히 사라지게
				a *= math.clamp((ext - x) / 0.15, 0, 1)
			end
			out[py * size + px + 1] = math.clamp(a, 0, 1)
		end
	end
	return out
end

-- 도장 한 번의 진하기(농도 100% 기준). 겹쳐 지나가면 선 가운데는 거의 꽉 참
local FLOW = 0.4
-- 가만히 대고 있을 때(초당 30점): 물감이 쌓이다가 흘러내림
local DWELL_BUILD = 20 -- 이 점 수까지는 제자리에 덧뿌림
local DRIP_AT = { 24, 58 } -- 0.8초, 1.9초 머물면 한 줄씩 흘러내림

export type State = {
	r: number,
	step: number,
	o: number,
	spread: number,
	rand: () -> number,
	n: number, -- 지금까지 받은 점 수
	pu: number,
	pv: number,
	carry: number,
	dwell: number,
	au: number, -- 머묾 기준점
	av: number,
	count: number,
}

function BrushMath.NewState(brush, seed: number): State
	return {
		r = BrushMath.radius(brush),
		step = BrushMath.spacing(brush),
		o = math.clamp(brush.o or 1, 0.05, 1),
		spread = math.clamp(brush.s or 0.3, 0, 1),
		rand = rng(seed),
		n = 0,
		pu = 0,
		pv = 0,
		carry = 0,
		dwell = 0,
		au = 0,
		av = 0,
		count = 0,
	}
end

-- emit(u, v, 반지름, 알파, soft, 회전각(도))
--   soft = true  : 분사 도장 (반지름 = 붓 반지름, 실제 그림은 StampExtent 배까지 퍼짐)
--   soft = false : 또렷한 점 (튄 방울·흘러내림)
local function dab(st: State, u: number, v: number, emit, flow: number)
	st.count += 1
	local r, o, rand = st.r, st.o, st.rand
	emit(u, v, r, o * flow, true, rand() * 360)
	-- 가끔 멀리 튀는 방울 (번짐이 클수록 자주, 멀리)
	if rand() < 0.1 + st.spread * 0.25 then
		local a = rand() * math.pi * 2
		local d = r * (1.25 + rand() * (0.5 + st.spread * 0.95))
		local pr = math.min(0.07, r * (0.03 + rand() * 0.06))
		emit(u + math.cos(a) * d, v + math.sin(a) * d, pr, o * (0.55 + rand() * 0.35), false, 0)
	end
end

-- 흘러내림: 가늘고, 아래로 갈수록 더 가늘어지며, 살짝 휘고, 끝에 작은 방울
local function drip(st: State, u: number, v: number, emit)
	local r, o, rand = st.r, st.o, st.rand
	local len = r * (1.6 + rand() * 4.2) + 0.2
	local w = math.max(0.022, r * (0.085 + rand() * 0.05))
	local x0 = u + (rand() - 0.5) * r * 0.9
	local phase, freq = rand() * 6.28, 1.2 + rand() * 1.6
	local sway = w * (0.25 + rand() * 0.35)
	local k = 0
	local dd = w * 0.55
	local y0 = v - r * 0.2
	while k <= len do
		local t = k / len
		local wr = w * (1 - 0.5 * t)
		emit(x0 + math.sin(phase + t * freq * 3) * sway * t, y0 - k, wr, o * 0.92, false, 0)
		k += dd
	end
	emit(x0 + math.sin(phase + freq * 3) * sway, y0 - len, w * 0.78, o * 0.95, false, 0)
end

--[[
	점 목록 pts 의 from 번째 ~ to 번째 점을 이어서 칠함 (점 번호 1부터, 배열은 u1, v1, u2, v2, ...).
	scale: 배열 값에 곱할 수 (정수 좌표면 1/32). from 은 st.n + 1 이어야 함.
]]
function BrushMath.Feed(st: State, pts: { number }, from: number, to: number, scale: number, emit: (number, number, number, number, boolean, number) -> ())
	local r, step, rand = st.r, st.step, st.rand
	for i = from, to do
		local u, v = pts[i * 2 - 1] * scale, pts[i * 2] * scale
		if st.n == 0 then
			st.au, st.av = u, v
			dab(st, u, v, emit, FLOW)
		else
			local pu, pv = st.pu, st.pv
			local du, dv = u - pu, v - pv
			local len = math.sqrt(du * du + dv * dv)
			-- 머묾 판정: 한 점에서 반지름의 30% 안에 계속 있을 때만 (천천히 긋는 것은 머묾이 아님)
			local ou, ov = u - st.au, v - st.av
			if ou * ou + ov * ov < (r * 0.3) ^ 2 then
				st.dwell += 1
			else
				st.dwell = 0
				st.au, st.av = u, v
			end
			local t = step - st.carry
			while t <= len do
				dab(st, pu + du * t / len, pv + dv * t / len, emit, FLOW)
				t += step
			end
			st.carry = len - (t - step)
			-- 한곳에 머묾: 물감이 조금씩 쌓임 → 더 머물면 흘러내림 (결정적: 같은 점 목록이면 같은 모양)
			local dw = st.dwell
			if dw > 0 then
				if dw <= DWELL_BUILD and dw % 2 == 0 then
					local a = rand() * math.pi * 2
					local d = r * 0.12 * rand()
					dab(st, u + math.cos(a) * d, v + math.sin(a) * d, emit, FLOW * 0.55)
				end
				if dw == DRIP_AT[1] or dw == DRIP_AT[2] then
					drip(st, u, v, emit)
				end
			end
		end
		st.pu, st.pv = u, v
		st.n += 1
	end
end

-- 한 번에 전부 (pts 는 스터드)
function BrushMath.Dabs(brush, pts: { number }, seed: number, emit: (number, number, number, number, boolean, number) -> ()): number
	local st = BrushMath.NewState(brush, seed)
	BrushMath.Feed(st, pts, 1, #pts // 2, 1, emit)
	return st.count
end

return BrushMath
