--[[
	거리 행인 (이 화면에만 있는 군중). GTA 가 쓰는 방식을 그대로 옮겼습니다.
	- 내 주변에만 존재: 화면 밖·먼 곳에서 생기고 멀어지면 사라짐 (도시 전체에는 아무도 없음)
	- 길찾기 없음: 미리 구운 인도 그래프(PedPaths)를 따라 걷고, 갈림길에서 무작위로 고름
	- 물리 없음: 몸 중심을 고정하고 매 프레임 위치만 직접 옮김. 걷기는 애니메이션만 재생
	- 몸은 서버가 섞어 둔 묶음(ReplicatedStorage.ParisPedRigs)을 복제해 돌려 씀
	자연스러움: 사람마다 속도·보폭이 다름, 오른쪽 통행으로 서로 비켜 감, 모퉁이를 부드럽게 돎,
	벤치에 앉은 사람·구경하는 사람·수다 떠는 둘, 나란히 걷는 일행, 내가 다가가면 비켜섬,
	관광객 좋아요가 뜨면 근처 사람이 돌아보며 환호.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Ground = require(script.Parent:WaitForChild("Ground"))

local PedClient = {}
PedClient.Count = 0

local CELL = 64

type Ped = {
	rig: Model,
	root: BasePart,
	template: Instance,
	animator: Animator?,
	tracks: { [string]: AnimationTrack },
	anim: string?,
	feet: number,
	speed: number,
	state: string, -- walk | stay | follow
	a: number,
	b: number,
	t: number,
	len: number,
	off: number,
	x: number,
	z: number,
	y: number, -- 바닥에서 몸 중심까지
	gy: number, -- 지금 서 있는 바닥 높이 (부드럽게 따라감)
	gyTarget: number,
	gyAt: number,
	lf: BasePart?, -- 발목 조각 (키트로 만든 사람만): 실제 발 높이를 재서 땅에 맞춤
	rf: BasePart?,
	ankle: number,
	fix: number, -- 발이 땅에 닿도록 더하는 높이
	sitting: boolean,
	yaw: number,
	pause: number,
	leader: Ped?,
	spot: number?,
	watchUntil: number,
	watchYaw: number,
	gestureAt: number,
	slot: number,
	acc: number,
	dead: boolean,
}

local function key(cx: number, cz: number): number
	return (cx + 4096) * 8192 + (cz + 4096)
end

local function angleStep(from: number, to: number, maxStep: number): number
	local d = (to - from + math.pi) % (2 * math.pi) - math.pi
	return from + math.clamp(d, -maxStep, maxStep)
end

-- 진행 방향 (dx, dz) 를 보게 하는 각도. 로블록스 LookVector = (-sin yaw, -cos yaw)
local function yawOf(dx: number, dz: number): number
	return math.atan2(-dx, -dz)
end

function PedClient.Start(cfg, paths, PedLooks, MapInfo, ZoneMath, mobile: boolean, remotes, PedKit, kitData)
	-- 부품 키트(ReplicatedStorage.ParisPedKit)가 있으면 그것으로 사람을 조립하고, 없으면 서버가 준비한 몸을 씀
	local kit = nil
	local rigFolder = ReplicatedStorage:WaitForChild("ParisPedRigs")
	if not rigFolder:GetAttribute("Ready") then
		rigFolder:GetAttributeChangedSignal("Ready"):Wait()
	end
	local kitRoot = nil
	local expected = rigFolder:GetAttribute("KitParts")
	if typeof(expected) == "number" and expected > 0 then
		-- 서버가 키트를 준비했음: 부품이 다 넘어올 때까지 잠깐 기다림
		kitRoot = ReplicatedStorage:WaitForChild("ParisPedKit", 30)
		local waited = 0
		while kitRoot and waited < 30 do
			local n = 0
			for _, d in kitRoot:GetDescendants() do
				if d:IsA("MeshPart") then
					n += 1
				end
			end
			if n >= expected then
				break
			end
			waited += task.wait(0.25)
		end
	end
	if kitRoot and PedKit and kitData then
		local ok, result = pcall(PedKit.Load, kitRoot, kitData)
		if ok then
			kit = result
		else
			warn("[Peds] 부품 키트를 읽지 못함: " .. tostring(result))
		end
	end
	PedClient.Mode = if kit then "kit" else "rigs"

	-- 키트 차림 표를 사람 종류별로 묶음
	local looksByPersona: { [string]: { number } } = {}
	local lookInUse: { [number]: number } = {}
	local kitToken = Instance.new("Folder") -- 키트로 만든 사람의 "원본" 자리 표시
	if kit then
		for i, l in kitData.looks do
			looksByPersona[l[1]] = looksByPersona[l[1]] or {}
			table.insert(looksByPersona[l[1]], i)
		end
	end
	local function pickKitLook(x: number, z: number): number
		local zone = ZoneMath.ZoneAt(MapInfo, x, z)
		local mix = (zone and PedLooks.ZoneMix[zone.id]) or PedLooks.DefaultMix
		local total = 0
		for _, w in mix do
			total += w
		end
		local r = math.random() * total
		local persona = PedLooks.Personas[#PedLooks.Personas]
		for i, w in mix do
			r -= w
			if r < 0 then
				persona = PedLooks.Personas[i]
				break
			end
		end
		local list = looksByPersona[persona] or looksByPersona["local"]
		local best = list[math.random(#list)]
		-- 지금 거리에 있는 사람과 같은 차림은 되도록 피함
		for _ = 1, 6 do
			if (lookInUse[best] or 0) == 0 then
				break
			end
			best = list[math.random(#list)]
		end
		return best
	end
	local rigLook: { [Model]: number } = {}
	local function buildFromKit(x: number, z: number): (Model, number, number)
		local idx = pickKitLook(x, z)
		local l = kitData.looks[idx]
		local body = kitData.bodies[l[3]] or { h = 1, w = 1, head = 1 }
		local parts = table.create(#l[5])
		for i, id in l[5] do
			parts[i] = kitData.names[id]
		end
		local colors = {}
		for slot, packed in l[6] do
			colors[slot] = Color3.fromRGB(packed // 65536, (packed // 256) % 256, packed % 256)
		end
		local scale = cfg.KitHeight / kit.height * body.h * l[4]
		local rig, feet = PedKit.Build(kit, { parts = parts, colors = colors, headScale = body.head }, scale, "ParisPeds")
		rig:SetAttribute("FeetOffset", feet)
		lookInUse[idx] = (lookInUse[idx] or 0) + 1
		rigLook[rig] = idx
		return rig, body.h, 0.86 + math.random() * 0.3 + (1 - body.h) * 0.2
	end

	local folder = Instance.new("Folder")
	folder.Name = "PedsLocal"
	folder.Parent = Workspace

	-- ---------- 인도 그래프 ----------
	local nodes = paths.nodes
	local N = #nodes // 2
	local adj: { { number } } = table.create(N)
	for i = 1, N do
		adj[i] = {}
	end
	local edgeCells: { [number]: { number } } = {} -- 칸 → 줄 간선(앞 노드 번호) 목록
	for li = 1, #paths.lanes - 1, 2 do
		local s, c = paths.lanes[li], paths.lanes[li + 1]
		for i = s, s + c - 2 do
			table.insert(adj[i], i + 1)
			table.insert(adj[i + 1], i)
			local ax, az, bx, bz = nodes[i * 2 - 1], nodes[i * 2], nodes[i * 2 + 1], nodes[i * 2 + 2]
			local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
			local steps = math.max(1, math.ceil(len / (CELL / 2)))
			local last = -1
			for k = 0, steps do
				local t = k / steps
				local ck = key(math.floor((ax + (bx - ax) * t) / CELL), math.floor((az + (bz - az) * t) / CELL))
				if ck ~= last then
					last = ck
					local cell = edgeCells[ck]
					if not cell then
						cell = {}
						edgeCells[ck] = cell
					end
					table.insert(cell, i)
				end
			end
		end
	end
	for i = 1, #paths.links - 1, 2 do
		local a, b = paths.links[i], paths.links[i + 1]
		table.insert(adj[a], b)
		table.insert(adj[b], a)
	end
	local spots = paths.spots
	local spotCells: { [number]: { number } } = {}
	local spotBusy: { [number]: boolean } = {}
	for i = 1, #spots - 3, 4 do
		local ck = key(math.floor(spots[i] / CELL), math.floor(spots[i + 1] / CELL))
		local cell = spotCells[ck]
		if not cell then
			cell = {}
			spotCells[ck] = cell
		end
		table.insert(cell, i)
	end

	-- ---------- 몸 돌려 쓰기 ----------
	local free: { [Instance]: { Model } } = {}
	local inUse: { [Instance]: number } = {}
	local animObjects: { [string]: Animation } = {}
	for name, id in cfg.Anim do
		local a = Instance.new("Animation")
		a.AnimationId = "rbxassetid://" .. id
		animObjects[name] = a
	end

	local function pickTemplate(): Model?
		local list = rigFolder:GetChildren()
		if #list == 0 then
			return nil
		end
		-- 지금 가장 덜 나와 있는 사람 중에서 고름 (쌍둥이가 되도록 안 생기게)
		local low = math.huge
		for _, t in list do
			low = math.min(low, inUse[t :: Model] or 0)
		end
		local cands = {}
		for _, t in list do
			if (inUse[t :: Model] or 0) == low then
				table.insert(cands, t)
			end
		end
		return cands[math.random(#cands)] :: Model
	end

	local function dress(rig: Model, look)
		-- 임시 블록 인형: 몸 조각 색 + 머리카락·모자·가방 같은 덧조각
		local old = rig:FindFirstChild("Addons")
		if old then
			old:Destroy()
		end
		rig:ScaleTo(1)
		local dims: { [string]: Vector3 } = {}
		for name, color in PedLooks.partColors(look) do
			local p = rig:FindFirstChild(name)
			if p and p:IsA("BasePart") then
				p.Color = color
				p.Material = Enum.Material.SmoothPlastic
				dims[name] = p.Size
			end
		end
		local head = rig:FindFirstChild("Head")
		if head and not head:FindFirstChildOfClass("Decal") and not head:FindFirstChildOfClass("FaceControls") then
			local face = Instance.new("Decal")
			face.Name = "face"
			face.Texture = "rbxasset://textures/face.png"
			face.Face = Enum.NormalId.Front
			face.Parent = head
		end
		local addons = Instance.new("Folder")
		addons.Name = "Addons"
		for _, a in PedLooks.addons(look, dims) do
			local host = rig:FindFirstChild(a.host) :: BasePart
			local p = Instance.new("Part")
			p.Name = a.name
			local c0 = a.cf
			if a.shape == "cyl" then
				p.Shape = Enum.PartType.Cylinder
				p.Size = Vector3.new(a.size.Y, a.size.X, a.size.Z)
				c0 = c0 * CFrame.Angles(0, 0, math.pi / 2)
			else
				p.Size = a.size
				if a.shape == "sphere" then
					local mesh = Instance.new("SpecialMesh")
					mesh.MeshType = Enum.MeshType.Sphere
					mesh.Parent = p
				end
			end
			p.Color = a.color
			p.Material = Enum.Material.SmoothPlastic
			p.TopSurface = Enum.SurfaceType.Smooth
			p.BottomSurface = Enum.SurfaceType.Smooth
			p.CanCollide = false
			p.CanTouch = false
			p.CanQuery = false
			p.Massless = true
			p.CastShadow = false
			p.CollisionGroup = host.CollisionGroup
			local w = Instance.new("Weld")
			w.Part0 = host
			w.Part1 = p
			w.C0 = c0
			w.Parent = p
			p.Parent = addons
		end
		addons.Parent = rig
	end

	local seedCounter = math.random(1, 1e6)

	local function acquire(x: number, z: number): (Model?, Instance?, number, number)
		if kit then
			local ok, rig, bodyScale, speedMul = pcall(buildFromKit, x, z)
			if not ok then
				warn("[Peds] 조립 실패: " .. tostring(rig))
				return nil, nil, 1, 1
			end
			return rig, kitToken, bodyScale, speedMul
		end
		local template = pickTemplate()
		if not template then
			return nil, nil, 1, 1
		end
		local pool = free[template]
		local rig: Model
		if pool and #pool > 0 then
			rig = table.remove(pool) :: Model
		else
			rig = template:Clone()
			local hum = rig:FindFirstChildOfClass("Humanoid")
			if hum then
				pcall(function()
					(hum :: any).EvaluateStateMachine = false -- 상태 계산을 꺼서 가볍게
				end)
			end
		end
		inUse[template] = (inUse[template] or 0) + 1
		seedCounter += 1
		local scale, speedMul = 0.96 + math.random() * 0.09, 0.82 + math.random() * 0.4
		if template:GetAttribute("Mode") == "blank" then
			local zone = ZoneMath.ZoneAt(MapInfo, x, z)
			local look
			-- 체형이 이 몸과 맞는 차림이 나올 때까지 씨앗을 넘김
			for _ = 1, 12 do
				look = PedLooks.make(seedCounter, zone and zone.id)
				if look.body == template:GetAttribute("Body") then
					break
				end
				seedCounter += 1
			end
			dress(rig, look)
			scale, speedMul = look.scale, look.speed
		end
		rig:ScaleTo(scale)
		return rig, template, scale, speedMul
	end

	local peds: { Ped } = {}
	local rigTracks: { [Model]: { [string]: AnimationTrack } } = {}
	local slotCounter = 0

	local function play(p: Ped, name: string, speed: number?)
		if not p.animator then
			return
		end
		local track = p.tracks[name]
		if not track then
			local ok, t = pcall(function()
				return (p.animator :: Animator):LoadAnimation(animObjects[name])
			end)
			if not ok then
				return
			end
			track = t
			p.tracks[name] = track
		end
		if p.anim ~= name then
			if p.anim and p.tracks[p.anim] then
				p.tracks[p.anim]:Stop(0.25)
			end
			track.Looped = name == "walk" or name == "idle" or name == "sit"
			track:Play(0.25)
			if name == "walk" then
				track.TimePosition = math.random() * math.max(0.1, track.Length) -- 발이 다 같이 맞지 않게
			end
			p.anim = name
		end
		if speed then
			track:AdjustSpeed(speed)
		end
	end

	local function newPed(rig: Model, template: Instance, scale: number, x: number, z: number, yaw: number): Ped
		slotCounter += 1
		rigTracks[rig] = rigTracks[rig] or {} -- 돌려 쓰는 몸은 불러 둔 애니메이션도 그대로 씀
		local animator = rig:FindFirstChildWhichIsA("Animator", true)
		local root = rig.PrimaryPart or rig:FindFirstChild("HumanoidRootPart") :: BasePart
		local feet = rig:GetAttribute("FeetOffset") or (template:GetAttribute("FeetOffset") or 3) * scale
		local p: Ped = {
			rig = rig,
			root = root :: BasePart,
			template = template,
			animator = animator :: Animator?,
			tracks = rigTracks[rig],
			anim = nil,
			feet = feet,
			speed = cfg.WalkSpeed,
			state = "walk",
			a = 0,
			b = 0,
			t = 0,
			len = 1,
			off = 0,
			x = x,
			z = z,
			y = feet,
			gy = Ground.At(x, z),
			gyTarget = 0,
			gyAt = 0,
			lf = rig:FindFirstChild("LeftFoot") :: BasePart?,
			rf = rig:FindFirstChild("RightFoot") :: BasePart?,
			ankle = rig:GetAttribute("AnkleHeight") or 0,
			fix = 0,
			sitting = false,
			yaw = yaw,
			pause = 0,
			leader = nil,
			spot = nil,
			watchUntil = 0,
			watchYaw = 0,
			gestureAt = os.clock() + 4 + math.random() * 10,
			slot = slotCounter,
			acc = 0,
			dead = false,
		}
		p.gyTarget = p.gy
		root.CFrame = CFrame.new(x, p.gy + p.y, z) * CFrame.Angles(0, yaw, 0)
		rig.Parent = folder
		table.insert(peds, p)
		PedClient.Count = #peds
		return p
	end

	local function release(p: Ped)
		if p.dead then
			return
		end
		p.dead = true
		for _, t in p.tracks do
			t:Stop(0)
		end
		if p.spot then
			spotBusy[p.spot] = nil
		end
		p.rig.Parent = nil
		local idx = rigLook[p.rig]
		if idx then
			lookInUse[idx] = math.max(0, (lookInUse[idx] or 1) - 1)
			rigLook[p.rig] = nil
		end
		inUse[p.template] = math.max(0, (inUse[p.template] or 1) - 1)
		if p.template.Parent == rigFolder then
			free[p.template] = free[p.template] or {}
			table.insert(free[p.template], p.rig)
		else
			rigTracks[p.rig] = nil
			p.rig:Destroy()
		end
	end

	local function setEdge(p: Ped, a: number, b: number)
		p.a, p.b, p.t = a, b, 0
		p.len = math.max(0.01, math.sqrt((nodes[b * 2 - 1] - nodes[a * 2 - 1]) ^ 2 + (nodes[b * 2] - nodes[a * 2]) ^ 2))
	end

	-- 갈림길: 가던 줄을 계속 가는 쪽이 4배 더 흔함. 막다른 곳이면 잠깐 서 있다가 돌아섬
	local function nextEdge(p: Ped)
		local a, b = p.a, p.b
		local list = adj[b]
		local total = 0
		for _, n in list do
			if n ~= a then
				total += if math.abs(n - b) == 1 then 4 else 1
			end
		end
		if total == 0 then
			p.pause = 1 + math.random() * 2
			setEdge(p, b, a)
			return
		end
		local r = math.random() * total
		for _, n in list do
			if n ~= a then
				r -= if math.abs(n - b) == 1 then 4 else 1
				if r <= 0 then
					setEdge(p, b, n)
					return
				end
			end
		end
		setEdge(p, b, a)
	end

	-- ---------- 생성 ----------
	local camera = Workspace.CurrentCamera
	local startedAt = os.clock()

	local function hiddenEnough(x: number, z: number, dist: number): boolean
		if os.clock() - startedAt < 4 then
			return dist > 35 -- 처음에는 거리를 바로 채움
		end
		if dist >= cfg.SpawnVisibleMin then
			return true
		end
		local v, onScreen = camera:WorldToViewportPoint(Vector3.new(x, 3, z))
		return not (onScreen and v.Z > 0)
	end

	local function spawnWalker(px: number, pz: number, allowPair: boolean): boolean
		local ang = math.random() * math.pi * 2
		local dist = cfg.SpawnMin + math.random() * (cfg.SpawnMax - cfg.SpawnMin)
		local sx, sz = px + math.cos(ang) * dist, pz + math.sin(ang) * dist
		local cell = edgeCells[key(math.floor(sx / CELL), math.floor(sz / CELL))]
		if not cell then
			return false
		end
		local i = cell[math.random(#cell)]
		local a, b = i, i + 1
		if math.random() < 0.5 then
			a, b = b, a
		end
		local t = math.random()
		local x = nodes[a * 2 - 1] + (nodes[b * 2 - 1] - nodes[a * 2 - 1]) * t
		local z = nodes[a * 2] + (nodes[b * 2] - nodes[a * 2]) * t
		local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
		if d < cfg.SpawnMin or d > cfg.Despawn - 20 or not hiddenEnough(x, z, d) then
			return false
		end
		local rig, template, scale, speedMul = acquire(x, z)
		if not rig or not template then
			return false
		end
		local yaw = yawOf(nodes[b * 2 - 1] - nodes[a * 2 - 1], nodes[b * 2] - nodes[a * 2])
		local p = newPed(rig, template, scale, x, z, yaw)
		setEdge(p, a, b)
		p.t = t * p.len
		p.speed = cfg.WalkSpeed * speedMul
		p.off = cfg.KeepRight[1] + math.random() * (cfg.KeepRight[2] - cfg.KeepRight[1])
		if allowPair and math.random() < cfg.PairChance then
			local rig2, template2, scale2 = acquire(x, z)
			if rig2 and template2 then
				local f = newPed(rig2, template2, scale2, x, z, yaw)
				f.state = "follow"
				f.leader = p
				f.speed = p.speed
				p.off = cfg.KeepRight[1] -- 둘이 걸을 때는 안쪽 사람이 줄에 더 붙음
			end
		end
		return true
	end

	local function spawnStayer(px: number, pz: number): boolean
		local ang = math.random() * math.pi * 2
		local dist = cfg.SpawnMin + math.random() * (cfg.SpawnMax - cfg.SpawnMin)
		local cell = spotCells[key(math.floor((px + math.cos(ang) * dist) / CELL), math.floor((pz + math.sin(ang) * dist) / CELL))]
		if not cell then
			return false
		end
		local i = cell[math.random(#cell)]
		if spotBusy[i] then
			return false
		end
		local x, z, yaw, kind = spots[i], spots[i + 1], spots[i + 2], spots[i + 3]
		local d = math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
		if d < cfg.SpawnMin * 0.6 or d > cfg.Despawn - 20 or not hiddenEnough(x, z, d) then
			return false
		end
		local rig, template, scale = acquire(x, z)
		if not rig or not template then
			return false
		end
		spotBusy[i] = true
		if kind == 1 then
			-- 벤치: 좌우 한쪽에 앉음
			local side = if math.random() < 0.5 then -1.3 else 1.3
			x += math.cos(yaw) * side
			z += -math.sin(yaw) * side
		end
		local p = newPed(rig, template, scale, x, z, yaw)
		p.state = "stay"
		p.spot = i
		if kind == 1 then
			p.y = p.feet - 0.3 * scale
			p.sitting = true
			p.gy = Ground.At(x, z)
			p.gyTarget = p.gy
			p.root.CFrame = CFrame.new(x, p.gy + p.y, z) * CFrame.Angles(0, yaw, 0)
			play(p, "sit")
		else
			play(p, "idle")
		end
		if kind == 3 then
			-- 수다: 마주 보는 한 사람 더
			local rig2, template2, scale2 = acquire(x, z)
			if rig2 and template2 then
				local fx, fz = -math.sin(yaw), -math.cos(yaw)
				local q = newPed(rig2, template2, scale2, x + fx * 3.2, z + fz * 3.2, yaw + math.pi)
				q.state = "stay"
				play(q, "idle")
			end
		end
		return true
	end

	-- ---------- 관광객 좋아요 → 근처 행인이 돌아보며 환호 ----------
	if remotes and remotes.LikeFx then
		remotes.LikeFx.OnClientEvent:Connect(function(_, _, kind, pos)
			if kind ~= "tourist" or typeof(pos) ~= "Vector3" then
				return
			end
			local best: Ped?, bestD = nil, cfg.WatchRange
			for _, p in peds do
				if p.state == "walk" and p.watchUntil < os.clock() then
					local d = math.sqrt((p.x - pos.X) ^ 2 + (p.z - pos.Z) ^ 2)
					if d < bestD then
						best, bestD = p, d
					end
				end
			end
			if best then
				best.watchUntil = os.clock() + cfg.WatchTime
				best.watchYaw = yawOf(pos.X - best.x, pos.Z - best.z)
				play(best, if math.random() < 0.6 then "cheer" else "point")
			end
		end)
	end

	-- ---------- 인원 맞추기 (0.2초마다) ----------
	local baseCount = if mobile then cfg.CountMobile else cfg.Count
	task.spawn(function()
		while true do
			local cam = camera.CFrame.Position
			local zone = ZoneMath.ZoneAt(MapInfo, cam.X, cam.Z)
			local target = math.floor(baseCount * ((zone and cfg.ZoneDensity[zone.id]) or 1) + 0.5)
			local tries = if os.clock() - startedAt < 4 then 24 else 6
			while #peds < target and tries > 0 do
				tries -= 1
				if math.random() < cfg.StayShare then
					spawnStayer(cam.X, cam.Z)
				else
					spawnWalker(cam.X, cam.Z, #peds + 1 < target)
				end
			end
			task.wait(0.2)
		end
	end)

	-- ---------- 매 프레임 이동 ----------
	local frame = 0
	RunService.Heartbeat:Connect(function(dt: number)
		frame += 1
		dt = math.min(dt, 0.1)
		local now = os.clock()
		local cam = camera.CFrame.Position
		local char = game:GetService("Players").LocalPlayer.Character
		local me = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
		local mx, mz = if me then me.Position.X else cam.X, if me then me.Position.Z else cam.Z

		for i = #peds, 1, -1 do
			local p = peds[i]
			local dcam = math.sqrt((p.x - cam.X) ^ 2 + (p.z - cam.Z) ^ 2)
			if dcam > cfg.Despawn or (p.leader and p.leader.dead) then
				release(p)
				table.remove(peds, i)
				continue
			end
			if p.state == "stay" then
				if now >= p.gyAt then
					p.gyAt = now + 1
					local g = Ground.At(p.x, p.z)
					local moved = math.abs(g - p.gy) > 0.05
					p.gy = g
					-- 서 있는 사람: 실제 발 높이를 재서 땅에 맞춤
					if p.lf and p.rf and not p.sitting and p.ankle > 0 then
						local err = (p.gy + p.ankle) - math.min(p.lf.Position.Y, p.rf.Position.Y)
						if math.abs(err) > 0.05 then
							p.fix = math.clamp(p.fix + err, -2, 8)
							moved = true
						end
					end
					if moved then
						p.root.CFrame = CFrame.new(p.x, p.gy + p.y + p.fix, p.z) * CFrame.Angles(0, p.yaw, 0)
					end
				end
				-- 머무는 사람: 가끔 손짓
				if now > p.gestureAt and p.anim == "idle" then
					p.gestureAt = now + 7 + math.random() * 12
					play(p, if math.random() < 0.5 then "wave" else "point")
					task.delay(2.2, function()
						if not p.dead and p.state == "stay" then
							play(p, "idle")
						end
					end)
				end
				continue
			end
			-- 멀리 있는 사람은 3프레임에 한 번만 계산
			p.acc += dt
			if dcam > cfg.LodFar and (frame + p.slot) % 3 ~= 0 then
				continue
			end
			local step = p.acc
			p.acc = 0

			local ix, iz, wantYaw, moving
			if p.state == "follow" and p.leader then
				local l = p.leader
				local fx, fz = -math.sin(l.yaw), -math.cos(l.yaw)
				local rx, rz = -fz, fx
				ix, iz = l.x + rx * 2.5 - fx * 0.5, l.z + rz * 2.5 - fz * 0.5
				wantYaw = l.yaw
				moving = l.anim == "walk"
				p.watchUntil = l.watchUntil
				p.watchYaw = l.watchYaw
			else
				local watching = now < p.watchUntil
				if p.pause > 0 then
					p.pause -= step
				elseif not watching then
					p.t += p.speed * step
					local guard = 0
					while p.t >= p.len and guard < 4 do
						guard += 1
						local over = p.t - p.len
						nextEdge(p)
						if p.pause > 0 then
							break
						end
						p.t = over
					end
				end
				local ax, az = nodes[p.a * 2 - 1], nodes[p.a * 2]
				local dx, dz = (nodes[p.b * 2 - 1] - ax) / p.len, (nodes[p.b * 2] - az) / p.len
				local k = math.min(p.t, p.len)
				-- 진행 방향 오른쪽 = (-dz, dx)
				ix, iz = ax + dx * k - dz * p.off, az + dz * k + dx * p.off
				wantYaw = yawOf(dx, dz)
				moving = p.pause <= 0 and not watching
			end

			-- 나(플레이어)와 겹치지 않게 옆으로 비켜 감
			local ox, oz = ix - mx, iz - mz
			local od = math.sqrt(ox * ox + oz * oz)
			if od < cfg.AvoidRadius and od > 0.01 then
				local push = (cfg.AvoidRadius - od) * 0.9
				ix += ox / od * push
				iz += oz / od * push
			end

			-- 목표 지점을 조금 빠른 걸음으로 따라감 → 모퉁이가 둥글어짐
			local ex, ez = ix - p.x, iz - p.z
			local ed = math.sqrt(ex * ex + ez * ez)
			local maxMove = p.speed * 1.7 * step
			if ed > 12 then
				p.x, p.z = ix, iz -- 크게 어긋났으면 바로 맞춤
			elseif ed > maxMove then
				p.x += ex / ed * maxMove
				p.z += ez / ed * maxMove
			else
				p.x, p.z = ix, iz
			end

			if now < p.watchUntil then
				wantYaw = p.watchYaw
			end
			p.yaw = angleStep(p.yaw, wantYaw, cfg.TurnRate * step)

			if now >= p.watchUntil then
				if moving then
					play(p, "walk", p.speed / cfg.AnimRefSpeed)
				else
					play(p, "idle")
				end
			end

			-- 몸 중심 하나만 옮기면 팔다리는 관절로 따라옴
			-- 바닥 높이: 0.3초마다 다시 재고 부드럽게 따라감 (다리·경사·에셋 바닥)
			if now >= p.gyAt then
				p.gyAt = now + 0.3
				p.gyTarget = Ground.At(p.x, p.z)
			end
			p.gy += (p.gyTarget - p.gy) * math.min(1, step * 10)
			-- 디딘 발(더 낮은 쪽 발목)이 땅 위 발목 높이에 오도록 몸 높이를 조금씩 바로잡음.
			-- 애니메이션이 몸통을 얼마나 내리고 올리든 발이 땅에 닿게 됨
			if p.lf and p.rf and p.ankle > 0 then
				local err = (p.gy + p.ankle) - math.min(p.lf.Position.Y, p.rf.Position.Y)
				p.fix = math.clamp(p.fix + err * math.min(1, step * 8), -2, 8)
			end
			p.root.CFrame = CFrame.new(p.x, p.gy + p.y + p.fix, p.z) * CFrame.Angles(0, p.yaw, 0)
		end
		PedClient.Count = #peds
	end)
end

return PedClient
