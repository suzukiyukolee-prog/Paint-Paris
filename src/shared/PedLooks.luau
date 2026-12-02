--[[
	행인 착장 조합기 (GTA 식: 몸은 몇 개뿐, 옷·머리·소품·색을 섞어 수천 명처럼 보이게)
	- make(seed, zoneId)  : 씨앗 하나로 한 사람의 모습 전체를 정함 (같은 씨앗 = 같은 사람)
	- partColors(look)    : R15 몸 15조각의 색 (윗옷·바지·신발·맨살을 조각 색으로 표현)
	- addons(look, dims)  : 머리카락·모자·스카프·가방·코트 자락 같은 덧붙이는 조각 목록
	                        dims = 몸 조각 크기표 { Head = Vector3, UpperTorso = …, … }
	아무 색이나 뽑지 않고 "차림(outfit)"마다 어울리는 색 묶음에서 뽑아 파리 거리처럼 보이게 합니다.
	브랜드 규칙: 굵고 단순한 덩어리·단색. 술·담배·상표 없음.
]]
local PedLooks = {}

local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

-- ---------- 색 ----------
local SKIN = { rgb(255, 224, 196), rgb(244, 204, 170), rgb(226, 178, 138), rgb(198, 144, 104), rgb(150, 102, 72), rgb(104, 70, 50) }
local HAIR = { rgb(28, 24, 24), rgb(58, 40, 30), rgb(92, 62, 40), rgb(134, 88, 52), rgb(206, 170, 104), rgb(176, 84, 44), rgb(168, 168, 172), rgb(232, 230, 226) }
local HAIR_W = { 22, 22, 18, 12, 12, 5, 6, 3 }
local DYED = { rgb(255, 61, 127), rgb(63, 214, 224), rgb(166, 107, 255) } -- 예술가만 가끔

local C = {
	navy = rgb(32, 44, 84),
	black = rgb(34, 34, 40),
	charcoal = rgb(70, 72, 82),
	grey = rgb(150, 156, 166),
	white = rgb(246, 244, 238),
	cream = rgb(238, 228, 206),
	beige = rgb(212, 188, 148),
	camel = rgb(190, 148, 100),
	brown = rgb(110, 76, 52),
	denim = rgb(70, 104, 152),
	lightDenim = rgb(132, 166, 204),
	olive = rgb(100, 112, 72),
	burgundy = rgb(126, 38, 56),
	red = rgb(216, 54, 62),
	mustard = rgb(228, 176, 52),
	yellow = rgb(255, 210, 63),
	teal = rgb(44, 150, 150),
	sky = rgb(120, 190, 232),
	pink = rgb(255, 120, 164),
	green = rgb(88, 170, 96),
	violet = rgb(150, 110, 220),
	tangerine = rgb(255, 138, 61),
	khaki = rgb(176, 160, 116),
	paper = rgb(232, 214, 176),
	crust = rgb(214, 160, 88),
}
PedLooks.Colors = C

local NEUTRAL_DARK = { C.navy, C.black, C.charcoal, C.brown }
local NEUTRAL_LIGHT = { C.white, C.cream, C.beige, C.grey }
local COAT = { C.beige, C.camel, C.navy, C.black, C.charcoal, C.olive, C.burgundy }
local JEANS = { C.denim, C.lightDenim, C.navy, C.black }
local SLACKS = { C.navy, C.black, C.charcoal, C.brown, C.khaki, C.beige }
local ACCENT = { C.red, C.mustard, C.teal, C.sky, C.pink, C.green, C.violet, C.tangerine, C.burgundy }
local BRIGHT = { C.red, C.yellow, C.teal, C.sky, C.pink, C.green, C.violet, C.tangerine, C.white }
local SHOES = { C.black, C.brown, C.white, C.charcoal, C.camel }
local SNEAKERS = { C.white, C.white, C.red, C.black, C.yellow, C.teal }

-- ---------- 난수 (씨앗 고정, 어느 기기에서나 같은 결과) ----------
local function rng(seed: number): () -> number
	local s = (math.floor(seed) % 2147483646) + 1
	return function(): number
		s = (s * 48271) % 2147483647
		return (s - 1) / 2147483646
	end
end
local function pick<T>(r: () -> number, list: { T }): T
	return list[math.min(#list, math.floor(r() * #list) + 1)]
end
local function weighted(r: () -> number, weights: { number }): number
	local sum = 0
	for _, w in weights do
		sum += w
	end
	local x = r() * sum
	for i, w in weights do
		x -= w
		if x < 0 then
			return i
		end
	end
	return #weights
end
local function chance(r: () -> number, p: number): boolean
	return r() < p
end

-- ---------- 사람 종류와 구역별 비율 ----------
-- 순서: 파리지앵, 관광객, 예술가, 학생
PedLooks.Personas = { "local", "tourist", "artist", "student" }
local ZONE_MIX: { [string]: { number } } = {
	cite = { 25, 55, 8, 12 }, -- 노트르담: 관광객이 많음
	stlouis = { 55, 25, 8, 12 },
	louvre = { 28, 50, 10, 12 },
	marais = { 40, 18, 30, 12 }, -- 마레: 힙한 사람
	germain = { 60, 15, 12, 13 }, -- 생제르맹: 멋쟁이 파리지앵
	latin = { 30, 18, 12, 40 }, -- 라탱 지구: 학생
}
local DEFAULT_MIX = { 40, 30, 15, 15 }

-- 몸 종류 (서버가 만드는 기본 몸과 같은 순서): 1 보통, 2 날씬, 3 듬직, 4 작은 키(아이·청소년)
PedLooks.Bodies = {
	{ height = 1.0, width = 1.0, head = 1.12, depth = 1.0 },
	{ height = 1.04, width = 0.86, head = 1.08, depth = 0.9 },
	{ height = 0.98, width = 1.16, head = 1.1, depth = 1.12 },
	{ height = 0.78, width = 0.86, head = 1.22, depth = 0.9 },
}

export type Look = {
	seed: number,
	persona: string,
	outfit: string,
	body: number,
	scale: number,
	speed: number, -- 걷는 속도 배율 (0.8 ~ 1.25)
	skin: Color3,
	hair: string, -- short | bob | long | bun | pony | curly | none
	hairColor: Color3,
	sleeve: string, -- long | short
	top: Color3,
	bottomKind: string, -- long | shorts | skirt
	bottom: Color3,
	legs: Color3, -- 반바지·치마 아래로 보이는 다리(맨살 또는 스타킹)
	shoes: Color3,
	coat: Color3?, -- 긴 코트 자락
	dress: boolean, -- 윗옷 색이 치마까지 이어짐
	stripes: Color3?, -- 줄무늬(마리니에르)
	panel: Color3?, -- 재킷 안에 보이는 셔츠
	hat: string?, -- beret | cap | sunhat | beanie
	hatColor: Color3?,
	scarf: Color3?,
	bag: string?, -- backpack | tote | cross
	bagColor: Color3?,
	item: string?, -- baguette | camera | headphones
	glasses: string?, -- sun | clear
	shirtKey: string?, -- 옷 텍스처 이름 (GameConfig.Peds.Shirts 에 번호가 있으면 사용)
	pantsKey: string?,
}

local function hairFor(r: () -> number, persona: string): (string, Color3)
	local styles = { "short", "short", "bob", "long", "bun", "pony", "curly", "none" }
	local weights = { 26, 10, 16, 16, 9, 9, 10, 4 }
	local style = styles[weighted(r, weights)]
	local color = HAIR[weighted(r, HAIR_W)]
	if persona == "artist" and chance(r, 0.25) then
		color = pick(r, DYED)
	end
	return style, color
end

-- 차림: 사람 종류별 목록. 각 함수가 look 을 채움
type Outfit = { name: string, w: number, fn: (l: Look, r: () -> number) -> () }
local OUTFITS: { [string]: { Outfit } } = {
	["local"] = {
		{
			name = "trench", -- 트렌치코트 + 어두운 바지 + 스카프
			w = 24,
			fn = function(l, r)
				l.coat = pick(r, COAT)
				l.top = l.coat :: Color3
				l.panel = pick(r, NEUTRAL_LIGHT)
				l.bottom = pick(r, SLACKS)
				l.shoes = pick(r, SHOES)
				if chance(r, 0.6) then
					l.scarf = pick(r, ACCENT)
				end
				if chance(r, 0.3) then
					l.bag, l.bagColor = "tote", pick(r, { C.brown, C.black, C.camel, C.cream })
				end
				l.shirtKey, l.pantsKey = "trench", "slacks"
			end,
		},
		{
			name = "mariniere", -- 줄무늬 티 + 베레모 + 바게트
			w = 22,
			fn = function(l, r)
				local dark = chance(r, 0.3)
				l.top = if dark then C.navy else C.cream
				l.stripes = if dark then C.cream else pick(r, { C.navy, C.navy, C.red, C.black })
				l.bottom = pick(r, { C.black, C.navy, C.denim, C.charcoal })
				l.shoes = pick(r, { C.black, C.white, C.red })
				if chance(r, 0.55) then
					l.hat, l.hatColor = "beret", pick(r, { C.black, C.red, C.navy, C.burgundy })
				end
				if chance(r, 0.45) then
					l.scarf = C.red
				end
				if chance(r, 0.4) then
					l.item = "baguette"
				end
				l.shirtKey, l.pantsKey = "stripe", "slacks"
			end,
		},
		{
			name = "blazer", -- 재킷 + 셔츠 + 슬랙스
			w = 20,
			fn = function(l, r)
				l.top = pick(r, { C.navy, C.black, C.charcoal, C.camel, C.burgundy, C.olive })
				l.panel = pick(r, { C.white, C.cream, C.sky })
				l.bottom = pick(r, SLACKS)
				l.shoes = pick(r, { C.black, C.brown, C.camel })
				if chance(r, 0.25) then
					l.glasses = "clear"
				end
				if chance(r, 0.3) then
					l.bag, l.bagColor = "cross", pick(r, { C.brown, C.black })
				end
				l.shirtKey, l.pantsKey = "blazer", "slacks"
			end,
		},
		{
			name = "knit", -- 니트 + 청바지
			w = 18,
			fn = function(l, r)
				l.top = pick(r, { C.cream, C.mustard, C.burgundy, C.olive, C.navy, C.grey, C.teal, C.camel })
				l.bottom = pick(r, JEANS)
				l.shoes = pick(r, SHOES)
				if chance(r, 0.35) then
					l.scarf = pick(r, ACCENT)
				end
				if chance(r, 0.3) then
					l.bag, l.bagColor = "tote", pick(r, { C.cream, C.brown, C.black })
				end
				if chance(r, 0.15) then
					l.item = "baguette"
				end
				l.shirtKey, l.pantsKey = "knit", "jeans"
			end,
		},
		{
			name = "dress", -- 원피스 + 스타킹
			w = 16,
			fn = function(l, r)
				l.top = pick(r, { C.black, C.navy, C.burgundy, C.red, C.olive, C.mustard, C.teal })
				l.dress = true
				l.bottomKind = "skirt"
				l.bottom = l.top
				l.sleeve = if chance(r, 0.5) then "short" else "long"
				l.legs = if chance(r, 0.55) then C.black else l.skin
				l.shoes = pick(r, { C.black, C.red, C.brown, C.white })
				if chance(r, 0.4) then
					l.hat, l.hatColor = "beret", pick(r, { C.black, C.red, C.cream })
				end
				if chance(r, 0.5) then
					l.bag, l.bagColor = "cross", pick(r, { C.black, C.brown, C.red })
				end
				l.shirtKey, l.pantsKey = "dress", nil
			end,
		},
	},
	tourist = {
		{
			name = "tee", -- 밝은 반팔 + 반바지/청바지 + 모자 + 카메라
			w = 40,
			fn = function(l, r)
				l.top = pick(r, BRIGHT)
				l.sleeve = "short"
				if chance(r, 0.5) then
					l.bottomKind = "shorts"
					l.bottom = pick(r, { C.khaki, C.navy, C.denim, C.beige, C.black })
				else
					l.bottom = pick(r, JEANS)
				end
				l.shoes = pick(r, SNEAKERS)
				if chance(r, 0.6) then
					l.hat = if chance(r, 0.5) then "cap" else "sunhat"
					l.hatColor = if l.hat == "cap" then pick(r, BRIGHT) else pick(r, { C.cream, C.beige, C.white })
				end
				if chance(r, 0.5) then
					l.item = "camera"
				end
				if chance(r, 0.5) then
					l.bag, l.bagColor = "backpack", pick(r, { C.teal, C.red, C.navy, C.tangerine, C.olive })
				end
				if chance(r, 0.3) then
					l.glasses = "sun"
				end
				l.shirtKey, l.pantsKey = "tee", if l.bottomKind == "shorts" then "shorts" else "jeans"
			end,
		},
		{
			name = "raincoat", -- 노란 비옷 + 큰 배낭
			w = 22,
			fn = function(l, r)
				l.coat = pick(r, { C.yellow, C.yellow, C.red, C.sky, C.teal })
				l.top = l.coat :: Color3
				l.bottom = pick(r, { C.black, C.navy, C.charcoal })
				l.shoes = pick(r, { C.brown, C.black, C.olive })
				l.bag, l.bagColor = "backpack", pick(r, { C.teal, C.navy, C.tangerine, C.olive })
				if chance(r, 0.35) then
					l.hat, l.hatColor = "beanie", pick(r, ACCENT)
				end
				l.shirtKey, l.pantsKey = "trench", "slacks"
			end,
		},
		{
			name = "trenchTourist", -- 베이지 코트 + 청바지 + 줄무늬 스카프 + 카메라
			w = 22,
			fn = function(l, r)
				l.coat = pick(r, { C.beige, C.camel, C.cream })
				l.top = l.coat :: Color3
				l.panel = pick(r, NEUTRAL_LIGHT)
				l.bottom = pick(r, { C.lightDenim, C.denim })
				l.shoes = C.white
				l.scarf = pick(r, ACCENT)
				l.item = "camera"
				if chance(r, 0.5) then
					l.hat, l.hatColor = "sunhat", pick(r, { C.cream, C.beige })
				end
				l.shirtKey, l.pantsKey = "trench", "jeans"
			end,
		},
		{
			name = "polo", -- 폴로 + 면바지 + 크로스백
			w = 16,
			fn = function(l, r)
				l.top = pick(r, { C.white, C.sky, C.pink, C.green, C.navy, C.red })
				l.sleeve = "short"
				l.bottom = pick(r, { C.khaki, C.beige, C.navy })
				l.shoes = pick(r, { C.white, C.brown, C.camel })
				l.bag, l.bagColor = "cross", pick(r, { C.brown, C.black, C.navy })
				if chance(r, 0.4) then
					l.glasses = "sun"
				end
				if chance(r, 0.4) then
					l.hat, l.hatColor = "cap", pick(r, { C.white, C.navy, C.red })
				end
				l.shirtKey, l.pantsKey = "tee", "slacks"
			end,
		},
	},
	artist = {
		{
			name = "denimJacket", -- 청재킷 + 색 후드 + 헤드폰
			w = 40,
			fn = function(l, r)
				l.top = pick(r, { C.denim, C.lightDenim, C.black })
				l.panel = pick(r, BRIGHT)
				l.bottom = pick(r, { C.olive, C.black, C.khaki, C.charcoal })
				l.shoes = pick(r, SNEAKERS)
				if chance(r, 0.6) then
					l.item = "headphones"
				end
				if chance(r, 0.45) then
					l.hat, l.hatColor = "beanie", pick(r, ACCENT)
				end
				if chance(r, 0.3) then
					l.bag, l.bagColor = "tote", pick(r, { C.cream, C.pink, C.yellow })
				end
				l.shirtKey, l.pantsKey = "blazer", "jeans"
			end,
		},
		{
			name = "allBlack", -- 검정 일색 + 포인트 하나
			w = 30,
			fn = function(l, r)
				l.top = C.black
				l.bottom = pick(r, { C.black, C.charcoal })
				l.shoes = pick(r, { C.black, C.white, C.red })
				l.scarf = if chance(r, 0.5) then pick(r, ACCENT) else nil
				if chance(r, 0.5) then
					l.hat, l.hatColor = if chance(r, 0.5) then "beret" else "beanie", pick(r, { C.black, C.red, C.pink, C.mustard })
				end
				if chance(r, 0.4) then
					l.glasses = if chance(r, 0.5) then "sun" else "clear"
				end
				if chance(r, 0.4) then
					l.bag, l.bagColor = "tote", pick(r, { C.cream, C.white, C.pink })
				end
				l.shirtKey, l.pantsKey = "knit", "slacks"
			end,
		},
		{
			name = "colorBlock", -- 색 대비 큰 윗옷 + 치마/반바지
			w = 30,
			fn = function(l, r)
				l.top = pick(r, { C.pink, C.yellow, C.teal, C.violet, C.tangerine, C.green })
				if chance(r, 0.5) then
					l.bottomKind = "skirt"
					l.bottom = pick(r, { C.black, C.denim, C.violet, C.mustard })
					l.legs = if chance(r, 0.6) then C.black else l.skin
				else
					l.bottom = pick(r, { C.lightDenim, C.black, C.white })
				end
				l.shoes = pick(r, SNEAKERS)
				if chance(r, 0.5) then
					l.item = "headphones"
				end
				if chance(r, 0.4) then
					l.bag, l.bagColor = "backpack", pick(r, { C.black, C.pink, C.yellow })
				end
				l.shirtKey, l.pantsKey = "hoodie", if l.bottomKind == "skirt" then nil else "jeans"
			end,
		},
	},
	student = {
		{
			name = "hoodie", -- 후드티 + 청바지 + 배낭
			w = 45,
			fn = function(l, r)
				l.top = pick(r, { C.grey, C.navy, C.burgundy, C.olive, C.mustard, C.sky, C.black, C.cream })
				l.bottom = pick(r, JEANS)
				l.shoes = pick(r, SNEAKERS)
				if chance(r, 0.75) then
					l.bag, l.bagColor = "backpack", pick(r, { C.navy, C.black, C.red, C.teal, C.mustard, C.olive })
				end
				if chance(r, 0.3) then
					l.item = "headphones"
				end
				if chance(r, 0.25) then
					l.glasses = "clear"
				end
				if chance(r, 0.2) then
					l.hat, l.hatColor = "beanie", pick(r, ACCENT)
				end
				l.shirtKey, l.pantsKey = "hoodie", "jeans"
			end,
		},
		{
			name = "stripeStudent", -- 줄무늬 티 + 반바지/치마
			w = 25,
			fn = function(l, r)
				l.top = C.white
				l.stripes = pick(r, { C.navy, C.red, C.green, C.black })
				l.sleeve = if chance(r, 0.5) then "short" else "long"
				if chance(r, 0.4) then
					l.bottomKind = if chance(r, 0.5) then "skirt" else "shorts"
					l.bottom = pick(r, { C.denim, C.navy, C.black, C.khaki })
				else
					l.bottom = pick(r, JEANS)
				end
				l.shoes = pick(r, SNEAKERS)
				if chance(r, 0.6) then
					l.bag, l.bagColor = "backpack", pick(r, { C.red, C.navy, C.mustard, C.teal })
				end
				l.shirtKey, l.pantsKey = "stripe", if l.bottomKind == "long" then "jeans" elseif l.bottomKind == "shorts" then "shorts" else nil
			end,
		},
		{
			name = "puffer", -- 짧은 점퍼 + 슬랙스 + 목도리
			w = 30,
			fn = function(l, r)
				l.top = pick(r, { C.olive, C.navy, C.black, C.burgundy, C.mustard, C.teal })
				l.panel = pick(r, NEUTRAL_LIGHT)
				l.bottom = pick(r, { C.black, C.charcoal, C.khaki, C.denim })
				l.shoes = pick(r, SNEAKERS)
				if chance(r, 0.5) then
					l.scarf = pick(r, ACCENT)
				end
				if chance(r, 0.5) then
					l.bag, l.bagColor = "tote", pick(r, { C.cream, C.black, C.navy })
				end
				if chance(r, 0.2) then
					l.item = "baguette"
				end
				l.shirtKey, l.pantsKey = "blazer", "slacks"
			end,
		},
	},
}
PedLooks.Outfits = OUTFITS
local _ = NEUTRAL_DARK

function PedLooks.make(seed: number, zoneId: string?): Look
	local r = rng(seed * 7919 + 13)
	local mix = (zoneId and ZONE_MIX[zoneId]) or DEFAULT_MIX
	local persona = PedLooks.Personas[weighted(r, mix)]
	local skin = pick(r, SKIN)
	local hair, hairColor = hairFor(r, persona)
	-- 몸: 보통 45 · 날씬 25 · 듬직 20 · 작은 키 10 (학생은 작은 키가 더 흔함)
	local body = weighted(r, if persona == "student" then { 35, 30, 10, 25 } else { 45, 25, 20, 10 })
	local l: Look = {
		seed = seed,
		persona = persona,
		outfit = "",
		body = body,
		scale = 0.95 + r() * 0.11,
		speed = 0.82 + r() * 0.4,
		skin = skin,
		hair = hair,
		hairColor = hairColor,
		sleeve = "long",
		top = C.white,
		bottomKind = "long",
		bottom = C.navy,
		legs = skin,
		shoes = C.black,
		dress = false,
	}
	local list = OUTFITS[persona]
	local weights = {}
	for i, o in list do
		weights[i] = o.w
	end
	local o = list[weighted(r, weights)]
	l.outfit = o.name
	o.fn(l, r)
	-- 모자 아래 머리 모양 정리: 챙 있는 모자·비니는 부푼 머리와 겹치지 않게
	if l.hat and (l.hair == "curly" or l.hair == "bun") then
		l.hair = "short"
	end
	if l.hair == "none" and not l.hat and chance(r, 0.5) then
		l.glasses = l.glasses or "clear"
	end
	return l
end

-- R15 몸 조각 색
function PedLooks.partColors(l: Look): { [string]: Color3 }
	local lowerArm = if l.sleeve == "long" then l.top else l.skin
	local upperLeg = l.bottom
	local lowerLeg = l.bottom
	if l.bottomKind == "shorts" then
		lowerLeg = l.legs
	elseif l.bottomKind == "skirt" then
		upperLeg, lowerLeg = l.legs, l.legs
	end
	return {
		Head = l.skin,
		UpperTorso = l.top,
		LowerTorso = if l.dress or l.coat then l.top else l.bottom,
		LeftUpperArm = l.top,
		RightUpperArm = l.top,
		LeftLowerArm = lowerArm,
		RightLowerArm = lowerArm,
		LeftHand = l.skin,
		RightHand = l.skin,
		LeftUpperLeg = upperLeg,
		RightUpperLeg = upperLeg,
		LeftLowerLeg = lowerLeg,
		RightLowerLeg = lowerLeg,
		LeftFoot = l.shoes,
		RightFoot = l.shoes,
	}
end

export type Addon = {
	host: string, -- 붙일 몸 조각 이름
	shape: string, -- block | sphere | cyl (cyl 은 세로축 원기둥: size = 지름, 높이, 지름)
	size: Vector3,
	cf: CFrame, -- 몸 조각 기준 위치 (-Z 가 정면)
	color: Color3,
	name: string,
}

local function darker(c: Color3, k: number): Color3
	return Color3.new(c.R * k, c.G * k, c.B * k)
end

-- 덧붙이는 조각들. dims 에 없는 몸 조각에 붙는 것은 건너뜀
function PedLooks.addons(l: Look, dims: { [string]: Vector3 }): { Addon }
	local out: { Addon } = {}
	local function add(name: string, host: string, shape: string, size: Vector3, cf: CFrame, color: Color3)
		if dims[host] then
			table.insert(out, { name = name, host = host, shape = shape, size = size, cf = cf, color = color })
		end
	end
	local h = dims.Head or Vector3.new(1.2, 1.2, 1.2)
	local t = dims.UpperTorso or Vector3.new(2, 1.6, 1)
	local lt = dims.LowerTorso or Vector3.new(2, 0.4, 1)
	local ul = dims.LeftUpperLeg or Vector3.new(1, 1.2, 1)
	local la = dims.RightLowerArm or Vector3.new(1, 1.05, 1)
	local V, CF = Vector3.new, CFrame.new

	-- 머리카락
	local hc = l.hairColor
	local hatLow = l.hat == "cap" or l.hat == "sunhat" or l.hat == "beanie"
	if l.hair ~= "none" then
		if l.hair == "curly" then
			add("Hair", "Head", "sphere", V(h.X * 1.36, h.Y * 1.08, h.Z * 1.32), CF(0, h.Y * 0.28, h.Z * 0.1), hc)
		elseif not hatLow then
			add("Hair", "Head", "sphere", V(h.X * 1.16, h.Y * 0.8, h.Z * 1.16), CF(0, h.Y * 0.27, h.Z * 0.08), hc)
		end
		if l.hair == "bob" or l.hair == "long" then
			add("HairSides", "Head", "sphere", V(h.X * 1.22, h.Y * 0.98, h.Z * 0.98), CF(0, -h.Y * 0.06, h.Z * 0.15), hc)
		elseif hatLow then
			-- 모자 아래로 보이는 뒷머리
			add("HairBack", "Head", "sphere", V(h.X * 1.08, h.Y * 0.6, h.Z * 0.8), CF(0, -h.Y * 0.05, h.Z * 0.2), hc)
		end
		if l.hair == "long" then
			add("HairLong", "Head", "block", V(h.X * 0.96, h.Y * 0.95, h.Z * 0.3), CF(0, -h.Y * 0.6, h.Z * 0.44), hc)
		elseif l.hair == "bun" then
			add("HairBun", "Head", "sphere", V(h.X * 0.46, h.Y * 0.42, h.Z * 0.46), CF(0, h.Y * 0.64, h.Z * 0.2), hc)
		elseif l.hair == "pony" then
			add("HairPony", "Head", "sphere", V(h.X * 0.32, h.Y * 0.8, h.Z * 0.32), CF(0, -h.Y * 0.12, h.Z * 0.66) * CFrame.Angles(math.rad(-18), 0, 0), hc)
		end
	end

	-- 모자
	local hatC = l.hatColor or C.black
	if l.hat == "beret" then
		add("Beret", "Head", "sphere", V(h.X * 1.3, h.Y * 0.34, h.Z * 1.28), CF(h.X * 0.1, h.Y * 0.54, h.Z * 0.04) * CFrame.Angles(0, 0, math.rad(-12)), hatC)
		add("BeretStalk", "Head", "cyl", V(h.X * 0.07, h.Y * 0.12, h.X * 0.07), CF(h.X * 0.14, h.Y * 0.74, h.Z * 0.04), hatC)
	elseif l.hat == "cap" then
		add("Cap", "Head", "sphere", V(h.X * 1.12, h.Y * 0.68, h.Z * 1.14), CF(0, h.Y * 0.3, h.Z * 0.03), hatC)
		add("CapBrim", "Head", "block", V(h.X * 0.84, h.Y * 0.06, h.Z * 0.5), CF(0, h.Y * 0.3, -h.Z * 0.66), darker(hatC, 0.82))
	elseif l.hat == "sunhat" then
		add("HatBrim", "Head", "cyl", V(h.X * 1.95, h.Y * 0.06, h.X * 1.95), CF(0, h.Y * 0.38, 0), hatC)
		add("HatTop", "Head", "sphere", V(h.X * 1.12, h.Y * 0.62, h.Z * 1.12), CF(0, h.Y * 0.42, 0), hatC)
		add("HatBand", "Head", "cyl", V(h.X * 1.14, h.Y * 0.1, h.X * 1.14), CF(0, h.Y * 0.46, 0), darker(hatC, 0.6))
	elseif l.hat == "beanie" then
		add("Beanie", "Head", "sphere", V(h.X * 1.14, h.Y * 0.8, h.Z * 1.16), CF(0, h.Y * 0.3, h.Z * 0.04), hatC)
		add("BeanieFold", "Head", "cyl", V(h.X * 1.17, h.Y * 0.16, h.X * 1.17), CF(0, h.Y * 0.2, h.Z * 0.04), darker(hatC, 0.85))
	end

	-- 안경
	if l.glasses then
		local gc = if l.glasses == "sun" then C.black else C.charcoal
		local gh = if l.glasses == "sun" then h.Y * 0.17 else h.Y * 0.05
		add("Glasses", "Head", "block", V(h.X * 0.9, gh, 0.07), CF(0, h.Y * 0.1, -h.Z * 0.5 - 0.02), gc)
	end

	-- 윗옷 무늬
	if l.stripes then
		for i, y in { 0.34, 0.12, -0.1, -0.32 } do
			add("Stripe" .. i, "UpperTorso", "block", V(t.X * 1.02, t.Y * 0.09, t.Z * 1.04), CF(0, t.Y * y, 0), l.stripes)
		end
	end
	if l.panel then
		add("ShirtPanel", "UpperTorso", "block", V(t.X * 0.3, t.Y * 0.74, 0.08), CF(0, t.Y * 0.11, -t.Z * 0.5), l.panel)
		add("Collar", "UpperTorso", "block", V(t.X * 0.5, t.Y * 0.1, t.Z * 0.6), CF(0, t.Y * 0.5, -t.Z * 0.16), l.panel)
	end

	-- 코트 자락·치마
	if l.coat then
		local len = ul.Y * 0.95
		add("CoatTail", "LowerTorso", "block", V(lt.X * 1.08, len, lt.Z * 1.22), CF(0, -lt.Y * 0.5 - len * 0.5 + 0.08, 0), l.coat)
		add("Belt", "LowerTorso", "block", V(lt.X * 1.1, lt.Y * 0.45, lt.Z * 1.25), CF(0, lt.Y * 0.2, 0), darker(l.coat, 0.72))
	elseif l.bottomKind == "skirt" then
		local len = ul.Y * 0.8
		add("Skirt", "LowerTorso", "block", V(lt.X * 1.12, len, lt.Z * 1.28), CF(0, -lt.Y * 0.5 - len * 0.5 + 0.08, 0), l.bottom)
	end

	-- 목도리
	if l.scarf then
		add("Scarf", "UpperTorso", "sphere", V(t.X * 0.66, t.Y * 0.3, t.Z * 1.12), CF(0, t.Y * 0.5 + 0.02, 0), l.scarf)
		add("ScarfTail", "UpperTorso", "block", V(t.X * 0.2, t.Y * 0.55, 0.14), CF(t.X * 0.16, t.Y * 0.2, -t.Z * 0.5 - 0.07), l.scarf)
	end

	-- 가방
	local bc = l.bagColor or C.brown
	if l.bag == "backpack" then
		add("Backpack", "UpperTorso", "block", V(t.X * 0.74, t.Y * 0.86, t.Z * 0.5), CF(0, -t.Y * 0.04, t.Z * 0.75), bc)
		add("BackpackPocket", "UpperTorso", "block", V(t.X * 0.5, t.Y * 0.36, t.Z * 0.14), CF(0, -t.Y * 0.2, t.Z * 1.04), darker(bc, 0.8))
		for i, x in { -0.3, 0.3 } do
			add("Strap" .. i, "UpperTorso", "block", V(t.X * 0.1, t.Y * 0.9, 0.06), CF(t.X * x, t.Y * 0.05, -t.Z * 0.5 - 0.03), darker(bc, 0.8))
		end
	elseif l.bag == "tote" then
		add("Tote", "LowerTorso", "block", V(0.22, t.Y * 0.62, lt.Z * 0.95), CF(lt.X * 0.5 + 0.2, -t.Y * 0.2, 0), bc)
		add("ToteStrap", "UpperTorso", "block", V(0.07, t.Y * 1.0, t.Z * 0.3), CF(t.X * 0.5 + 0.06, -t.Y * 0.05, 0), darker(bc, 0.8))
	elseif l.bag == "cross" then
		add("Bag", "LowerTorso", "block", V(0.3, t.Y * 0.4, lt.Z * 0.7), CF(-lt.X * 0.5 - 0.17, -0.05, 0), bc)
		local ang = math.atan2(t.X, t.Y)
		local len = math.sqrt(t.X * t.X + t.Y * t.Y) * 0.98
		add("BagStrapF", "UpperTorso", "block", V(0.12, len, 0.06), CF(0, 0, -t.Z * 0.5 - 0.03) * CFrame.Angles(0, 0, -ang), darker(bc, 0.8))
		add("BagStrapB", "UpperTorso", "block", V(0.12, len, 0.06), CF(0, 0, t.Z * 0.5 + 0.03) * CFrame.Angles(0, 0, -ang), darker(bc, 0.8))
	end

	-- 들고 다니는 것
	if l.item == "baguette" then
		local base = CF(-la.X * 0.5 - 0.02, la.Y * 0.1, -0.25) * CFrame.Angles(math.rad(28), 0, 0)
		add("Baguette", "RightLowerArm", "sphere", V(0.34, 0.34, 3.0), base, C.crust)
		add("BaguetteBag", "RightLowerArm", "block", V(0.42, 0.42, 1.35), base * CF(0, 0, 0.6), C.paper)
	elseif l.item == "camera" then
		add("Camera", "UpperTorso", "block", V(0.56, 0.38, 0.26), CF(0, -t.Y * 0.14, -t.Z * 0.5 - 0.14), C.charcoal)
		add("CameraLens", "UpperTorso", "sphere", V(0.26, 0.26, 0.24), CF(0, -t.Y * 0.14, -t.Z * 0.5 - 0.3), C.black)
		local ang = math.atan2(t.X * 0.24, t.Y * 0.62)
		for i, s in { -1, 1 } do
			add("CameraStrap" .. i, "UpperTorso", "block", V(0.06, t.Y * 0.66, 0.05), CF(s * t.X * 0.12, t.Y * 0.2, -t.Z * 0.5 - 0.03) * CFrame.Angles(0, 0, s * ang), C.black)
		end
	elseif l.item == "headphones" then
		add("Headband", "UpperTorso", "sphere", V(t.X * 0.6, t.Y * 0.16, t.Z * 1.1), CF(0, t.Y * 0.5 + 0.04, t.Z * 0.05), C.black)
		for i, s in { -1, 1 } do
			add("EarCup" .. i, "UpperTorso", "sphere", V(0.2, 0.42, 0.42), CF(s * t.X * 0.27, t.Y * 0.5 + 0.02, -t.Z * 0.42), if i == 1 then C.pink else C.pink)
		end
	end

	return out
end

return PedLooks
