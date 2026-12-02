--[[
	스프레이 붓 계산 (서버·클라이언트 공용, 결정적: 같은 스트로크는 모든 화면에서 같은 무늬)
	brush = { n = 노즐 번호(1~4), r, g, b = 색(0~255), o = 농도(0.05~1), s = 번짐(0~1) }
	점은 그림 좌표 u, v (스터드, 또는 scale 을 곱하면 스터드가 되는 정수).
	칠할 원을 emit(u, v, radius, alpha) 로 넘김 — 위치·반지름 스터드, alpha 0~1.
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

-- 점 사이 간격 (스터드): 반지름의 18%, 최소 1/40 스터드
function BrushMath.spacing(brush): number
	return math.max(0.025, BrushMath.radius(brush) * 0.18)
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

-- 부드러운 원 한 번(덧칠할수록 진해짐): 바깥 → 안쪽 4겹
local RINGS = { { 1.0, 0.07 }, { 0.78, 0.11 }, { 0.55, 0.17 }, { 0.32, 0.28 } }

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
		count = 0,
	}
end

local function dab(st: State, u: number, v: number, emit)
	st.count += 1
	local r, o, rand = st.r, st.o, st.rand
	for _, ring in RINGS do
		emit(u, v, r * ring[1], o * ring[2])
	end
	-- 주변에 튀는 미세 입자 (번짐이 클수록 많이, 멀리)
	local n = math.floor(1 + st.spread * 5)
	for _ = 1, n do
		local a = rand() * math.pi * 2
		local d = r * (0.9 + rand() * (0.4 + st.spread * 1.2))
		local pr = r * (0.05 + rand() * 0.09)
		emit(u + math.cos(a) * d, v + math.sin(a) * d, pr, o * (0.25 + rand() * 0.25))
	end
end

--[[
	점 목록 pts 의 from 번째 ~ to 번째 점을 이어서 칠함 (점 번호 1부터, 배열은 u1, v1, u2, v2, ...).
	scale: 배열 값에 곱할 수 (정수 좌표면 1/32). from 은 st.n + 1 이어야 함.
]]
function BrushMath.Feed(st: State, pts: { number }, from: number, to: number, scale: number, emit: (number, number, number, number) -> ())
	local r, step, rand = st.r, st.step, st.rand
	for i = from, to do
		local u, v = pts[i * 2 - 1] * scale, pts[i * 2] * scale
		if st.n == 0 then
			dab(st, u, v, emit)
		else
			local pu, pv = st.pu, st.pv
			local du, dv = u - pu, v - pv
			local len = math.sqrt(du * du + dv * dv)
			if len < r * 0.3 then
				st.dwell += 1
			else
				st.dwell = 0
			end
			local t = step - st.carry
			while t <= len do
				dab(st, pu + du * t / len, pv + dv * t / len, emit)
				t += step
			end
			st.carry = len - (t - step)
			-- 한곳에 오래 머물면 흘러내림 (결정적: 같은 점 목록이면 같은 모양)
			if st.dwell == 8 then
				local o = st.o
				local dripLen = r * (2 + rand() * 6) + 0.3
				local dr = math.max(0.02, r * 0.18)
				local du2 = (rand() - 0.5) * r * 0.6
				local k = 0
				local dd = math.max(0.02, dr * 0.8)
				while k <= dripLen do
					emit(u + du2, v - r * 0.3 - k, dr * (1 - 0.3 * k / dripLen), o * 0.5)
					k += dd
				end
				emit(u + du2, v - r * 0.3 - dripLen, dr * 1.3, o * 0.6)
			end
		end
		st.pu, st.pv = u, v
		st.n += 1
	end
end

-- 한 번에 전부 (pts 는 스터드)
function BrushMath.Dabs(brush, pts: { number }, seed: number, emit: (number, number, number, number) -> ()): number
	local st = BrushMath.NewState(brush, seed)
	BrushMath.Feed(st, pts, 1, #pts // 2, 1, emit)
	return st.count
end

return BrushMath
