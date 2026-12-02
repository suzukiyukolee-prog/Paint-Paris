--[[
	행인 몸 준비 (서버). 움직임은 전부 클라이언트(PedClient)가 하고, 서버는 "서로 다른 사람" 묶음만 만들어 둡니다.

	차림 원본 (있는 것을 모두 모음)
	1. ServerStorage/ParisAssets/Peds 폴더
	   - HumanoidDescription            → 섞는 원본
	   - 아바타 Model (Humanoid 안에 HumanoidDescription 이 있는 것, 예: Studio 아바타 탭으로 불러온 캐릭터) → 섞는 원본
	   - 그 밖의 R15 Model (Tripo 로 만든 캐릭터 등) → 섞지 않고 그 모습 그대로 한 사람
	2. GameConfig.Peds.OutfitUserIds / OutfitIds → 그 사용자의 아바타 / 저장된 아웃핏을 섞는 원본으로

	원본이 2개 이상이면 머리·윗옷·아래옷·신발·모자·소품을 서로 다른 원본에서 골라(PedMix) PoolSize 명을 만듭니다.
	원본이 하나도 없으면 임시 블록 인형용 빈 몸 4개를 만들고, 색과 소품은 클라이언트가 PedLooks 로 입힙니다.
	결과: ReplicatedStorage/ParisPedRigs (속성 Mode = "mixed" | "fixed" | "blank", FeetOffset = 발바닥에서 몸 중심까지)
]]
local InsertService = game:GetService("InsertService")
local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local PedRigService = {}

local GROUP = "ParisPeds"

local function prepare(model: Model, mode: string): boolean
	local hum = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart")
	if not hum or not root or not root:IsA("BasePart") then
		return false
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = false
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.Massless = true
			d.CollisionGroup = GROUP
		elseif d:IsA("LuaSourceContainer") then
			d:Destroy() -- 애니메이션은 클라이언트가 직접 틀어 줌
		end
	end
	root.Anchored = true -- 물리 없이 클라이언트가 위치를 직접 옮김
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	hum.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	hum.BreakJointsOnDeath = false
	hum.RequiresNeck = false
	if not hum:FindFirstChildOfClass("Animator") then
		Instance.new("Animator").Parent = hum
	end
	model.PrimaryPart = root
	model:SetAttribute("Mode", mode)
	model:SetAttribute("FeetOffset", hum.HipHeight + root.Size.Y / 2)
	return true
end

type Slots = {
	desc: HumanoidDescription,
	acc: { [string]: { any } }, -- 슬롯 → 악세서리 목록
	shirt: number,
	tshirt: number,
	pants: number,
}

local function slotsOf(desc: HumanoidDescription, slotOfType: { [string]: string }): Slots
	local s: Slots = { desc = desc, acc = {}, shirt = desc.Shirt, tshirt = desc.GraphicTShirt, pants = desc.Pants }
	local ok, list = pcall(function()
		return desc:GetAccessories(true)
	end)
	if ok and typeof(list) == "table" then
		for _, a in list do
			local typeName = if typeof(a.AccessoryType) == "EnumItem" then a.AccessoryType.Name else tostring(a.AccessoryType)
			local slot = slotOfType[typeName] or "extra"
			s.acc[slot] = s.acc[slot] or {}
			table.insert(s.acc[slot], a)
		end
	end
	return s
end

local function has(s: Slots, slot: string): boolean
	return s.acc[slot] ~= nil and #s.acc[slot] > 0
end

local function isDress(s: Slots): boolean
	for _, a in s.acc.bottom or {} do
		if typeof(a.AccessoryType) == "EnumItem" and a.AccessoryType == Enum.AccessoryType.DressSkirt then
			return true
		end
	end
	return false
end

local function collectSources(cfg, slotOfType): ({ Slots }, { Model })
	local sources: { Slots } = {}
	local fixed: { Model } = {}
	local assets = ServerStorage:FindFirstChild("ParisAssets")
	local folder = assets and assets:FindFirstChild("Peds")
	if folder then
		for _, c in folder:GetChildren() do
			if c:IsA("HumanoidDescription") then
				table.insert(sources, slotsOf(c, slotOfType))
			elseif c:IsA("Model") then
				local hum = c:FindFirstChildOfClass("Humanoid")
				local desc = hum and hum:FindFirstChildOfClass("HumanoidDescription")
				if desc then
					table.insert(sources, slotsOf(desc, slotOfType))
				elseif hum and c:FindFirstChild("HumanoidRootPart") then
					table.insert(fixed, c)
				else
					warn(("[Peds] %s: Humanoid·HumanoidRootPart 가 없어 건너뜀"):format(c.Name))
				end
			end
		end
	end
	local function fetch(kind: string, id: number)
		local ok, desc = pcall(function()
			if kind == "user" then
				return Players:GetHumanoidDescriptionFromUserId(id)
			end
			return Players:GetHumanoidDescriptionFromOutfitId(id)
		end)
		if ok and desc then
			table.insert(sources, slotsOf(desc, slotOfType))
		else
			warn(("[Peds] %s %d 차림을 못 불러옴: %s"):format(kind, id, tostring(desc)))
		end
	end
	for _, id in cfg.OutfitUserIds do
		fetch("user", id)
	end
	for _, id in cfg.OutfitIds do
		fetch("outfit", id)
	end
	return sources, fixed
end

function PedRigService.Start(cfg, PedMix, PedLooks)
	pcall(function()
		PhysicsService:RegisterCollisionGroup(GROUP)
	end)
	pcall(function()
		PhysicsService:CollisionGroupSetCollidable(GROUP, "Default", false)
		PhysicsService:CollisionGroupSetCollidable(GROUP, GROUP, false)
	end)

	local out = Instance.new("Folder")
	out.Name = "ParisPedRigs"
	out.Parent = ReplicatedStorage

	local made = 0
	local function publish(model: Model, mode: string, name: string)
		if prepare(model, mode) then
			made += 1
			model.Name = name
			model.Parent = out
		else
			model:Destroy()
		end
	end

	local sources, fixed = collectSources(cfg, PedMix.SlotOfType)
	for i, m in fixed do
		publish(m:Clone(), "fixed", "Fixed" .. i)
	end

	-- 부품 키트: 장소에 이미 들어 있으면 그것을, 없으면 올려 둔 에셋을 불러옴
	local kitRoot = ReplicatedStorage:FindFirstChild("ParisPedKit")
	if not kitRoot and (cfg.KitAssetId or 0) ~= 0 then
		local ok, loaded = pcall(function()
			return InsertService:LoadAsset(cfg.KitAssetId)
		end)
		if ok and loaded then
			loaded.Name = "ParisPedKit"
			for _, d in loaded:GetDescendants() do
				if d:IsA("BasePart") then
					d.Anchored = true
					d.CanCollide = false
					d.CanTouch = false
					d.CanQuery = false
				elseif d:IsA("LuaSourceContainer") then
					d:Destroy()
				end
			end
			loaded.Parent = ReplicatedStorage
			kitRoot = loaded
		else
			warn(("[Peds] 부품 키트 에셋 %d 을(를) 불러오지 못함: %s — 이 장소의 주인이 그 에셋을 쓸 수 있어야 합니다 (docs/PEDS.md)"):format(cfg.KitAssetId, tostring(loaded)))
		end
	end
	if kitRoot then
		-- 사람은 각자 화면에서 키트로 조립함 (서버가 만들 몸 없음)
		local n = 0
		for _, d in kitRoot:GetDescendants() do
			if d:IsA("MeshPart") then
				n += 1
			end
		end
		print(("[Peds] 부품 키트(ParisPedKit, 메시 %d개)로 행인을 만듭니다"):format(n))
		out:SetAttribute("KitParts", n)
		out:SetAttribute("Ready", true)
		return
	end
	if #sources == 0 and #fixed == 0 and not cfg.ShowPlaceholders then
		print("[Peds] 부품 키트·차림 원본이 없어 행인을 내보내지 않습니다 (docs/PEDS.md)")
		out:SetAttribute("Ready", true)
		return
	end

	if #sources == 0 then
		if #fixed == 0 then
			-- 임시: 빈 R15 몸 (체형 4종). 색·머리·소품은 클라이언트가 입힘
			for i, b in PedLooks.Bodies do
				local desc = Instance.new("HumanoidDescription")
				desc.HeightScale = b.height
				desc.WidthScale = b.width
				desc.DepthScale = b.depth
				desc.HeadScale = b.head
				local ok, model = pcall(function()
					return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
				end)
				if ok and model then
					model:SetAttribute("Body", i)
					publish(model, "blank", "Blank" .. i)
				else
					warn("[Peds] 기본 몸을 만들지 못함: " .. tostring(model))
				end
			end
			print(("[Peds] 차림 원본이 없어 임시 블록 인형 %d종으로 시작 (docs/PEDS.md)"):format(made))
		else
			print(("[Peds] 고정 캐릭터 %d명"):format(made))
		end
		out:SetAttribute("Ready", true)
		return
	end

	local flags = {}
	for i, s in sources do
		flags[i] = {
			top = s.shirt ~= 0 or s.tshirt ~= 0 or has(s, "top"),
			bottom = s.pants ~= 0 or has(s, "bottom"),
			dress = isDress(s),
			hair = has(s, "hair"),
			shoes = has(s, "shoes"),
			head = has(s, "head"),
			extra = has(s, "extra"),
		}
	end

	-- 원본을 하나씩 섞어 만들기 (만드는 동안 게임은 계속 진행)
	task.spawn(function()
		local seen: { [string]: boolean } = {}
		local seed = 0
		local target = cfg.PoolSize
		while made < target and seed < target * 6 do
			seed += 1
			local c = PedMix.choose(seed, flags, cfg.HatChance, cfg.ExtraChance)
			local key = PedMix.key(c)
			if not seen[key] then
				seen[key] = true
				local body = sources[c.body]
				local desc = body.desc:Clone()
				local topSrc, bottomSrc = sources[c.top], sources[c.bottom]
				desc.Shirt = if topSrc then topSrc.shirt else 0
				desc.GraphicTShirt = if topSrc then topSrc.tshirt else 0
				desc.Pants = if bottomSrc then bottomSrc.pants else 0
				local acc = {}
				local function take(src: Slots?, slot: string)
					if src and src.acc[slot] then
						for _, a in src.acc[slot] do
							table.insert(acc, a)
						end
					end
				end
				take(body, "body")
				take(sources[c.hair], "hair")
				take(topSrc, "top")
				take(bottomSrc, "bottom")
				take(sources[c.shoes], "shoes")
				take(sources[c.head], "head")
				take(sources[c.extra], "extra")
				pcall(function()
					desc:SetAccessories(acc, true)
				end)
				local ok, model = pcall(function()
					return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
				end)
				if ok and model then
					publish(model, "mixed", "Mix" .. seed)
				else
					warn("[Peds] 섞은 차림을 만들지 못함: " .. tostring(model))
				end
				if made >= 6 then
					out:SetAttribute("Ready", true) -- 몇 명만 있어도 거리에 내보내기 시작
				end
				task.wait(0.25)
			end
		end
		out:SetAttribute("Ready", true)
		print(("[Peds] 차림 원본 %d개를 섞어 행인 %d명 준비"):format(#sources, made))
	end)
end

return PedRigService
