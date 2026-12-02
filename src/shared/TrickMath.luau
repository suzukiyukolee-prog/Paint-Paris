--[[
	스케이트 기술 점수·콤보 (클라이언트 기술 판정과 서버 점수 확인이 같은 표를 씀)
	콤보: 기술을 이어 붙이면 (기본 점수 합) × (기술 수) — 같은 기술을 반복하면 반씩 줄어듦.
	착지하면 점수 확정, 넘어지면 콤보 전부 사라짐.
]]
local TrickMath = {}

TrickMath.Tricks = {
	ollie = { name = "OLLIE", points = 50 },
	kickflip = { name = "KICKFLIP", points = 100, key = "Z", spin = { 1, 0 } },
	heelflip = { name = "HEELFLIP", points = 100, key = "X", spin = { -1, 0 } },
	shoveit = { name = "POP SHOVE-IT", points = 100, key = "C", spin = { 0, 1 } },
	treflip = { name = "360 FLIP", points = 250, key = "V", spin = { 1, 2 } },
	grab = { name = "INDY GRAB", points = 60 }, -- 0.25초마다
	grind = { name = "50-50 GRIND", points = 60 }, -- 시작 + 0.25초마다 25
	boardslide = { name = "BOARDSLIDE", points = 120 },
	nosegrind = { name = "NOSEGRIND", points = 140 },
	manual = { name = "MANUAL", points = 40 }, -- 시작 + 0.25초마다 20
	wallride = { name = "WALLRIDE", points = 150 },
	spin180 = { name = "180", points = 100 },
	spin360 = { name = "360", points = 250 },
	spin540 = { name = "540", points = 500 },
	spin720 = { name = "720", points = 900 },
}

-- 공중 회전량(도) → 회전 기술 이름 (90도 여유)
function TrickMath.spinTrick(degrees: number): string?
	local d = math.abs(degrees)
	if d >= 630 then
		return "spin720"
	elseif d >= 450 then
		return "spin540"
	elseif d >= 270 then
		return "spin360"
	elseif d >= 135 then
		return "spin180"
	end
	return nil
end

function TrickMath.newCombo()
	return { parts = {}, base = 0, counts = {}, names = {} }
end

-- 콤보에 기술 하나 더하기 (extra: 유지 기술의 추가 점수)
function TrickMath.add(combo, trickId: string, extraPoints: number?)
	local t = TrickMath.Tricks[trickId]
	if not t then
		return 0
	end
	local n = combo.counts[trickId] or 0
	combo.counts[trickId] = n + 1
	local value = math.floor((extraPoints or t.points) * (0.5 ^ n))
	combo.base += value
	if not extraPoints then
		table.insert(combo.parts, trickId)
		table.insert(combo.names, t.name)
	end
	return value
end

-- 유지 기술(그랩·그라인드·매뉴얼) 시간 점수: 반복 감소 없이 더함
function TrickMath.addHold(combo, points: number)
	combo.base += points
end

function TrickMath.multiplier(combo): number
	return math.max(1, #combo.parts)
end

function TrickMath.total(combo, special: boolean?): number
	return combo.base * TrickMath.multiplier(combo) * (if special then 2 else 1)
end

-- 서버 확인용 상한: 한 콤보 최대 점수 (기술 수 × 2,000 × 배수)
function TrickMath.maxPlausible(trickCount: number): number
	local n = math.clamp(trickCount, 1, 60)
	return n * 2000 * n * 2
end

-- 착지 판정: 진행 방향과 보드 방향 차이(라디안)가 이 안이면 성공 (뒤로 착지 = 페이키도 성공)
function TrickMath.landingOk(angleDiff: number): boolean
	local a = math.abs((angleDiff + math.pi) % (2 * math.pi) - math.pi)
	return a < math.rad(50) or a > math.rad(130)
end

-- 플립 버튼 하나(Space·모바일 플립)로 쓸 때: 이번 콤보에서 가장 덜 쓴 플립을 고름 (같은 기술 반복은 점수가 반씩 줄어서)
TrickMath.FlipOrder = { "kickflip", "heelflip", "shoveit", "treflip" }
function TrickMath.nextFlip(combo): string
	local best, bestN = TrickMath.FlipOrder[1], math.huge
	for _, id in TrickMath.FlipOrder do
		local n = if combo then combo.counts[id] or 0 else 0
		if n < bestN then
			best, bestN = id, n
		end
	end
	return best
end

-- 플립이 이만큼(0~1) 돌았으면 착지 성공으로 봐줌
function TrickMath.flipLands(progress: number): boolean
	return progress >= 0.5
end

-- 지금 높이·세로 속도에서 땅에 닿기까지 남은 시간 (vy: 위쪽 +, height: 발밑 여유)
function TrickMath.airTimeLeft(vy: number, height: number, gravity: number): number
	if gravity <= 0 then
		return math.huge
	end
	return (vy + math.sqrt(vy * vy + 2 * gravity * math.max(0, height))) / gravity
end

-- 공중에서 방향키를 떼면 보드를 진행 방향(또는 반대 = 페이키) 중 가까운 쪽으로 돌려 줄 각도 (라디안, 부호 있음)
function TrickMath.alignDelta(heading: number, velYaw: number): number
	local d = (velYaw - heading + math.pi) % (2 * math.pi) - math.pi -- -π ~ π
	if d > math.pi / 2 then
		d -= math.pi
	elseif d < -math.pi / 2 then
		d += math.pi
	end
	return d
end

return TrickMath
