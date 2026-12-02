--[[
	행인 차림 섞기 (GTA 의 부품 조합과 같은 방식)
	원본 아바타 N명을 슬롯(몸·머리·윗옷·아래옷·신발·모자·소품)으로 나눠 서로 다른 원본에서 하나씩 고릅니다.
	N명이면 최대 N^5 가지 넘는 조합이 나옵니다. 여기는 "어느 원본에서 무엇을 가져올지"만 정하는 순수 계산입니다.

	flags[i] = 원본 i 의 특징 { top = 윗옷 있음, bottom = 아래옷 있음, dress = 원피스·치마, hair, shoes, head, extra }
	규칙
	- 윗옷이 없는 원본에서는 윗옷을 고르지 않음(맨몸 방지). 아래옷도 같음.
	- 원피스 원본을 윗옷으로 고르면 아래옷도 같은 원본(위아래가 한 벌).
	- 원피스 원본의 아래옷만 따로 가져오지 않음(윗옷과 어긋남).
]]
local PedMix = {}

export type Flags = { top: boolean, bottom: boolean, dress: boolean, hair: boolean, shoes: boolean, head: boolean, extra: boolean }
export type Choice = { body: number, hair: number, top: number, bottom: number, shoes: number, head: number, extra: number }

local function rng(seed: number): () -> number
	local s = (math.floor(seed) % 2147483646) + 1
	return function(): number
		s = (s * 48271) % 2147483647
		return (s - 1) / 2147483646
	end
end

local function pickWhere(r: () -> number, flags: { Flags }, ok: (Flags) -> boolean): number
	local list = {}
	for i, f in flags do
		if ok(f) then
			table.insert(list, i)
		end
	end
	if #list == 0 then
		return 0
	end
	return list[math.min(#list, math.floor(r() * #list) + 1)]
end

-- 0 = 그 슬롯은 비움
function PedMix.choose(seed: number, flags: { Flags }, hatChance: number, extraChance: number): Choice
	local r = rng(seed * 104729 + 7)
	local n = #flags
	local body = math.min(n, math.floor(r() * n) + 1)
	local top = pickWhere(r, flags, function(f)
		return f.top or f.dress
	end)
	local bottom
	if top > 0 and flags[top].dress then
		bottom = top
	else
		bottom = pickWhere(r, flags, function(f)
			return f.bottom and not f.dress
		end)
		if bottom == 0 then
			bottom = top -- 따로 고를 아래옷이 없으면 윗옷 원본의 것을 그대로
		end
	end
	local hair = pickWhere(r, flags, function(f)
		return f.hair
	end)
	local shoes = pickWhere(r, flags, function(f)
		return f.shoes
	end)
	local head = 0
	if r() < hatChance then
		head = pickWhere(r, flags, function(f)
			return f.head
		end)
	end
	local extra = 0
	if r() < extraChance then
		extra = pickWhere(r, flags, function(f)
			return f.extra
		end)
	end
	return { body = body, hair = hair, top = top, bottom = bottom, shoes = shoes, head = head, extra = extra }
end

-- 같은 조합이 두 번 나오지 않게 구분하는 열쇠
function PedMix.key(c: Choice): string
	return ("%d/%d/%d/%d/%d/%d/%d"):format(c.body, c.hair, c.top, c.bottom, c.shoes, c.head, c.extra)
end

-- 악세서리 종류(Enum.AccessoryType 이름) → 슬롯
PedMix.SlotOfType = {
	Hair = "hair",
	TShirt = "top",
	Shirt = "top",
	Sweater = "top",
	Jacket = "top",
	Pants = "bottom",
	Shorts = "bottom",
	DressSkirt = "bottom",
	LeftShoe = "shoes",
	RightShoe = "shoes",
	Hat = "head",
	Face = "head",
	Neck = "extra",
	Shoulder = "extra",
	Front = "extra",
	Back = "extra",
	Waist = "extra",
	Eyebrow = "body",
	Eyelash = "body",
}

return PedMix
