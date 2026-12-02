-- 게임 서버: 플레이어 상태(점수·수배·체포), 칠하기·경찰 서비스 연결
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local StarterPlayer = game:GetService("StarterPlayer")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("ParisShared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local HeatModel = require(Shared:WaitForChild("HeatModel"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local PaintService = require(script.Parent:WaitForChild("PaintService"))
local CopService = require(script.Parent:WaitForChild("CopService"))

local S, C = GameConfig.Skate, GameConfig.Cops

-- 원본 물리: 중력 22 m/s², 점프 7.2 m/s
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
	walls: number,
	waterT: number,
}
local states: { [Player]: State } = {}
local byUserId: { [number]: State } = {}

local function setAttrs(st: State)
	local p = st.player
	p:SetAttribute("Score", st.score)
	p:SetAttribute("Walls", st.walls)
	local ls = p:FindFirstChild("leaderstats")
	if ls then
		(ls :: any).Score.Value = st.score;
		(ls :: any).Walls.Value = st.walls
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
	toast = toast,
	toastUser = function(userId: number, text: string)
		local st = byUserId[userId]
		if st then
			toast(st.player, text)
		end
	end,
	wallsChanged = function(userId: number, delta: number)
		local st = byUserId[userId]
		if st then
			st.walls = math.max(0, st.walls + delta)
			setAttrs(st)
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

PaintService.Init(map, Remotes, hooks)
CopService.Init(map, roadPoints, hooks)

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

local function addSkateboard(char: Model)
	local root = char:WaitForChild("HumanoidRootPart") :: BasePart
	local hum = char:WaitForChild("Humanoid") :: Humanoid
	local boardCf = root.CFrame * CFrame.new(0, -(hum.HipHeight + root.Size.Y / 2) + 0.15, 0)
	if attachAsset("Skateboard", root, boardCf, 4.2, char) then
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
	board.CFrame = root.CFrame * CFrame.new(0, -(hum.HipHeight + root.Size.Y / 2) + 0.15, 0)
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = board
	weld.Parent = board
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
	local score = Instance.new("IntValue")
	score.Name = "Score"
	score.Parent = ls
	local walls = Instance.new("IntValue")
	walls.Name = "Walls"
	walls.Parent = ls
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
		walls = 0,
		waterT = 0,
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
	PaintService.Forget(player)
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
		-- 센강에 빠짐 → 잠시 뒤 근처 도로로 (원본에는 없는 파리 맵 전용 처리)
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
