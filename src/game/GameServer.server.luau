-- 게임 서버: 플레이어 상태(점수·좋아요·기술·수배·체포), 스프레이·경찰 서비스, 지하철 이동
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local StarterPlayer = game:GetService("StarterPlayer")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("ParisShared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local HeatModel = require(Shared:WaitForChild("HeatModel"))
local TrickMath = require(Shared:WaitForChild("TrickMath"))
local ZoneMath = require(Shared:WaitForChild("ZoneMath"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local SprayService = require(script.Parent:WaitForChild("SprayService"))
local CopService = require(script.Parent:WaitForChild("CopService"))

local PropDataFolder = ReplicatedStorage:WaitForChild("ParisPropData")
local MapInfo = require(PropDataFolder:WaitForChild("MapInfo"))
local PropData = require(PropDataFolder:WaitForChild("PropData"))

local S, C, T = GameConfig.Skate, GameConfig.Cops, GameConfig.Tricks

-- 원본 물리: 중력 22 m/s². 점프(오리)는 클라이언트 스케이트가 직접 줌
Workspace.Gravity = S.Gravity
StarterPlayer.CharacterUseJumpPower = true
StarterPlayer.CharacterJumpPower = S.JumpVelocity
StarterPlayer.EnableMouseLockOption = false -- Shift = 부스트

-- 맵이 다 지어질 때까지 기다림 (BuildMap 이 끝에 한 번에 붙임)
local map = Workspace:WaitForChild("ParisMap")
local roadPoints = require(ServerStorage:WaitForChild("ParisMapData"):WaitForChild("RoadPoints"))

type State = {
	player: Player,
	heat: number,
	peak: number,
	lastSeen: number,
	lastKnown: Vector3?,
	loudUntil: number,
	busted: boolean,
	root: BasePart?,
	score: number,
	likes: number,
	style: number,
	waterT: number,
	bankWindow: { t: number, sum: number },
}
local states: { [Player]: State } = {}
local byUserId: { [number]: State } = {}

local function setAttrs(st: State)
	local p = st.player
	p:SetAttribute("Score", st.score)
	p:SetAttribute("Likes", st.likes)
	p:SetAttribute("Style", st.style)
	local ls = p:FindFirstChild("leaderstats")
	if ls then
		local sc = ls:FindFirstChild("Score") :: IntValue?
		local lk = ls:FindFirstChild("Likes") :: IntValue?
		if sc then
			sc.Value = st.score
		end
		if lk then
			lk.Value = st.likes
		end
	end
end

local function toast(player: Player, text: string)
	Remotes.Toast:FireClient(player, text)
end

local function addScore(player: Player, n: number)
	local st = states[player]
	if st then
		st.score = math.max(0, st.score + n)
		setAttrs(st)
	end
end

local function bust(player: Player)
	local st = states[player]
	if not st or st.busted or not st.root then
		return
	end
	st.busted = true
	player:SetAttribute("Busted", true)
	local lost = math.floor(st.score * C.BustFine)
	st.score -= lost
	setAttrs(st)
	Remotes.Busted:FireClient(player, lost)
	local root = st.root :: BasePart
	root.Anchored = true
	CopService.Forget(player)
	task.delay(C.BustTime, function()
		if states[player] ~= st then
			return
		end
		local spot = CopService.SafeSpot(root.Position)
		local char = player.Character
		if char and root.Parent then
			char:PivotTo(CFrame.new(spot + Vector3.new(0, 4, 0)))
			root.Anchored = false
		end
		st.heat, st.peak, st.lastKnown = 0, 0, nil
		st.busted = false
		player:SetAttribute("Busted", false)
	end)
end

local hooks = {
	addScore = addScore,
	addScoreUser = function(userId: number, n: number)
		local st = byUserId[userId]
		if st then
			addScore(st.player, n)
		end
	end,
	likesChanged = function(userId: number, delta: number)
		local st = byUserId[userId]
		if st then
			st.likes = math.max(0, st.likes + delta)
			setAttrs(st)
		end
	end,
	toast = toast,
	toastUser = function(userId: number, text: string)
		local st = byUserId[userId]
		if st then
			toast(st.player, text)
		end
	end,
	markLoud = function(player: Player, seconds: number)
		local st = states[player]
		if st then
			st.loudUntil = math.max(st.loudUntil, os.clock() + seconds)
		end
	end,
	noise = function(player: Player, radius: number, searchTime: number)
		local st = states[player]
		if st and st.root then
			CopService.Noise(st.root.Position, radius, searchTime)
		end
	end,
	isBusted = function(player: Player): boolean
		local st = states[player]
		return st == nil or st.busted
	end,
	bust = bust,
}

-- 이미 구워 저장한 맵에는 이름 없는 "랜드마크" 건물 벽에 외벽 디테일 표시가 없음 → 여기서 붙여 줌
-- (새로 굽는 맵은 MapBuilder 가 처음부터 표시함)
do
	local landmarks = map:FindFirstChild("Landmarks")
	local okSlots, slots = pcall(function()
		return require(ServerStorage.ParisMapData:WaitForChild("Slots"))
	end)
	if landmarks and okSlots then
		local function inAnySlot(x: number, z: number): boolean
			for _, s in slots do
				local c, sn = math.cos(s.yaw), math.sin(s.yaw)
				local dx, dz = x - s.x, z - s.z
				local u, v = dx * c - dz * sn, dx * sn + dz * c
				if math.abs(u) <= s.sx / 2 * 1.05 + 6 and math.abs(v) <= s.sz / 2 * 1.05 + 6 then
					return true
				end
			end
			return false
		end
		local tagged = 0
		for _, d in landmarks:GetDescendants() do
			if d:IsA("BasePart") and d:GetAttribute("Paintable") and not d:GetAttribute("Facade") then
				local size, pos = d.Size, d.Position
				-- 땅에서 시작하는 벽만 (지붕·탑 윗단 제외)
				if size.X <= 2 and size.Y > 6 and math.abs(pos.Y - size.Y / 2) < 0.5 and not inAnySlot(pos.X, pos.Z) then
					d:SetAttribute("Facade", true)
					tagged += 1
				end
			end
		end
		if tagged > 0 then
			print(("[ParisMap] 외벽 디테일 대상에 건물 벽 %d개 추가"):format(tagged))
		end
	end
end

SprayService.Init(map, Remotes, hooks)
CopService.Init(map, roadPoints, hooks)

-- 거리 행인: 서버는 섞어 만든 몸만 준비하고, 움직임은 각자 화면에서
local PedRigService = require(script.Parent:WaitForChild("PedRigService"))
task.spawn(PedRigService.Start, GameConfig.Peds, require(Shared:WaitForChild("PedMix")), require(Shared:WaitForChild("PedLooks")))

---------------------------------------------------------------- 스케이트 기술 점수 (클라이언트가 착지 때 확정해서 보냄)
Remotes.StyleBank.OnServerEvent:Connect(function(player: Player, points, trickCount)
	local st = states[player]
	if not st or st.busted then
		return
	end
	if typeof(points) ~= "number" or typeof(trickCount) ~= "number" or points ~= points or points <= 0 then
		return
	end
	points = math.floor(math.min(points, TrickMath.maxPlausible(trickCount)))
	local now = os.clock()
	if now - st.bankWindow.t > 60 then
		st.bankWindow.t, st.bankWindow.sum = now, 0
	end
	if st.bankWindow.sum + points > T.BankRateLimit then
		return
	end
	st.bankWindow.sum += points
	st.style += points
	addScore(player, points)
end)

---------------------------------------------------------------- 지하철로 구역 이동
local metros: { Vector3 } = {}
do
	local m = PropData.metro or {}
	for i = 1, #m - 2, 3 do
		table.insert(metros, Vector3.new(m[i], 0, m[i + 1]))
	end
end
Remotes.Travel.OnServerEvent:Connect(function(player: Player, zoneIndex)
	local st = states[player]
	if not st or not st.root or st.busted then
		return
	end
	local zone = typeof(zoneIndex) == "number" and MapInfo.zones[zoneIndex]
	if not zone then
		return
	end
	if st.heat > 0 then
		toast(player, "경찰이 지켜보고 있어! 먼저 따돌려")
		return
	end
	local pos = st.root.Position
	local near = false
	for _, mp in metros do
		if (Vector3.new(pos.X, 0, pos.Z) - mp).Magnitude <= GameConfig.Travel.MetroRange + 6 then
			near = true
			break
		end
	end
	if not near then
		return
	end
	-- 그 구역 지하철 입구 중 구역 중심에 가까운 곳으로 (돌아갈 때도 바로 탈 수 있게)
	local target = Vector3.new(zone.spawn[1], 0, zone.spawn[2])
	local best, bestD = nil, math.huge
	for _, mp in metros do
		if ZoneMath.IndexAt(MapInfo, mp.X, mp.Z) == zoneIndex then
			local d = (mp - Vector3.new(zone.center[1], 0, zone.center[2])).Magnitude
			if d < bestD then
				best, bestD = mp, d
			end
		end
	end
	if best then
		target = best + Vector3.new(6, 0, 6)
	end
	local char = player.Character
	if char then
		char:PivotTo(CFrame.new(target.X, 5, target.Z))
		toast(player, ("🚇 %s 도착!"):format(zone.ko))
	end
end)

---------------------------------------------------------------- 플레이어
-- ServerStorage.ParisAssets 의 모델을 크기 맞춰 part0 에 용접 (없으면 nil)
local function attachAsset(name: string, part0: BasePart, cf: CFrame, longSide: number, parent: Instance): Model?
	local assets = ServerStorage:FindFirstChild("ParisAssets")
	local src = assets and assets:FindFirstChild(name)
	if not (src and src:IsA("Model")) then
		return nil
	end
	local m = src:Clone()
	local _, size = m:GetBoundingBox()
	local long = math.max(size.X, size.Y, size.Z)
	if long > 0.01 then
		m:ScaleTo(m:GetScale() * longSide / long)
	end
	local bcf = m:GetBoundingBox()
	m:PivotTo(cf * m:GetPivot():ToObjectSpace(bcf):Inverse())
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = false
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Massless = true
			local w = Instance.new("WeldConstraint")
			w.Part0 = part0
			w.Part1 = d
			w.Parent = d
		elseif d:IsA("Script") or d:IsA("LocalScript") then
			d:Destroy()
		end
	end
	m.Parent = parent
	return m
end

local function addSprayCan(char: Model)
	local hand = (char:WaitForChild("RightHand", 5) or char:FindFirstChild("Right Arm")) :: BasePart?
	if not hand then
		return
	end
	local cf = hand.CFrame * CFrame.new(0, -hand.Size.Y / 2 - 0.4, -0.2)
	if attachAsset("SprayCan", hand, cf, 1.4, char) then
		return
	end
	local can = Instance.new("Part")
	can.Name = "SprayCan"
	can.Shape = Enum.PartType.Cylinder
	can.Size = Vector3.new(1.3, 0.55, 0.55)
	can.CFrame = cf * CFrame.Angles(0, 0, math.pi / 2)
	can.Color = Color3.fromRGB(255, 61, 127)
	can.Material = Enum.Material.Metal
	can.CanCollide = false
	can.CanQuery = false
	can.CanTouch = false
	can.Massless = true
	local w = Instance.new("WeldConstraint")
	w.Part0 = hand
	w.Part1 = can
	w.Parent = can
	can.Parent = char
end

-- 보드: 보이지 않는 BoardRoot 를 Weld(C0 바꿀 수 있음)로 몸에 붙이고, 보드 모양은 BoardRoot 에 고정.
-- 클라이언트가 BoardWeld.C0 를 돌려 킥플립 등을 보여 줌.
local function addSkateboard(char: Model)
	local root = char:WaitForChild("HumanoidRootPart") :: BasePart
	local hum = char:WaitForChild("Humanoid") :: Humanoid
	local offset = CFrame.new(0, -(hum.HipHeight + root.Size.Y / 2) + 0.15, 0)
	local boardRoot = Instance.new("Part")
	boardRoot.Name = "BoardRoot"
	boardRoot.Size = Vector3.new(0.2, 0.2, 0.2)
	boardRoot.Transparency = 1
	boardRoot.CanCollide = false
	boardRoot.CanQuery = false
	boardRoot.CanTouch = false
	boardRoot.Massless = true
	boardRoot.CFrame = root.CFrame * offset
	boardRoot.Parent = char
	local weld = Instance.new("Weld")
	weld.Name = "BoardWeld"
	weld.Part0 = root
	weld.Part1 = boardRoot
	weld.C0 = offset
	weld.Parent = boardRoot
	if attachAsset("Skateboard", boardRoot, boardRoot.CFrame, 4.2, char) then
		return
	end
	local board = Instance.new("Part")
	board.Name = "Skateboard"
	board.Size = Vector3.new(1.3, 0.25, 4.2)
	board.Color = Color3.fromRGB(255, 61, 127)
	board.Material = Enum.Material.SmoothPlastic
	board.CanCollide = false
	board.CanQuery = false
	board.CanTouch = false
	board.Massless = true
	board.CFrame = boardRoot.CFrame
	local wc = Instance.new("WeldConstraint")
	wc.Part0 = boardRoot
	wc.Part1 = board
	wc.Parent = board
	board.Parent = char
end

local function onCharacter(player: Player, char: Model)
	local st = states[player]
	if not st then
		return
	end
	st.root = char:WaitForChild("HumanoidRootPart") :: BasePart
	st.heat, st.peak, st.lastKnown, st.busted = 0, 0, nil, false
	player:SetAttribute("Busted", false)
	addSkateboard(char)
	addSprayCan(char)
end

local function onPlayer(player: Player)
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	for _, n in { "Score", "Likes" } do
		local v = Instance.new("IntValue")
		v.Name = n
		v.Parent = ls
	end
	ls.Parent = player

	local st: State = {
		player = player,
		heat = 0,
		peak = 0,
		lastSeen = -99,
		lastKnown = nil,
		loudUntil = 0,
		busted = false,
		root = nil,
		score = 0,
		likes = 0,
		style = 0,
		waterT = 0,
		bankWindow = { t = 0, sum = 0 },
	}
	states[player] = st
	byUserId[player.UserId] = st
	setAttrs(st)
	player:SetAttribute("Heat", 0)
	player:SetAttribute("CopState", "quiet")
	player.CharacterAdded:Connect(function(char)
		onCharacter(player, char)
	end)
	if player.Character then
		task.spawn(onCharacter, player, player.Character)
	end
end

Players.PlayerAdded:Connect(onPlayer)
for _, p in Players:GetPlayers() do
	task.spawn(onPlayer, p)
end
Players.PlayerRemoving:Connect(function(player)
	local st = states[player]
	states[player] = nil
	if st then
		byUserId[player.UserId] = nil
	end
	SprayService.Forget(player)
	CopService.Forget(player)
end)

---------------------------------------------------------------- 루프 (초당 10번)
local TICK = 1 / C.TickRate
local lastHeat: { [Player]: number } = {}
while true do
	task.wait(TICK)
	local now = os.clock()
	for _, st in states do
		if st.root and not st.root.Parent then
			st.root = nil
		end
	end

	CopService.Step(TICK, now, states)

	for player, st in states do
		-- 수배 식히기
		local bonus = HeatModel.cool(st, TICK, now, C)
		if bonus then
			if bonus > 0 then
				addScore(player, bonus)
				toast(player, ("따돌렸다! +%d"):format(bonus))
			end
			CopService.Forget(player)
		end
		-- 센강에 빠짐 → 잠시 뒤 근처 도로로
		local root = st.root
		if root and not st.busted then
			if root.Position.Y < -18 then
				st.waterT += TICK
				if st.waterT > 3 then
					st.waterT = 0
					local spot = CopService.SafeSpot(root.Position)
					if player.Character then
						player.Character:PivotTo(CFrame.new(spot + Vector3.new(0, 4, 0)))
					end
					toast(player, "센강에서 건져 줬어!")
				end
			else
				st.waterT = 0
			end
		end
		-- 상태 표시용 속성 (바뀔 때만)
		local h = math.floor(st.heat * 100 + 0.5) / 100
		if lastHeat[player] ~= h then
			lastHeat[player] = h
			player:SetAttribute("Heat", h)
		end
		local status = CopService.StatusFor(player, st.heat)
		if player:GetAttribute("CopState") ~= status then
			player:SetAttribute("CopState", status)
		end
	end
end
