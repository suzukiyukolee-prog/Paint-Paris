--[[
	경찰 (원본 updateCops 상태 기계): patrol → chase → search → return(patrol)
	- 시야: 24m, 좌우 0.85rad, 건물에 가리면 못 봄
	- 칠하는 중(시끄러움)이거나 이미 수배 중일 때만 반응
	- 시야가 막힌 곳으로 갈 때는 PathfindingService
]]
local Players = game:GetService("Players")
local PathfindingService = game:GetService("PathfindingService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("ParisShared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local HeatModel = require(Shared:WaitForChild("HeatModel"))

local C = GameConfig.Cops

local CopService = {}

type Cop = {
	model: Model,
	hum: Humanoid,
	root: BasePart,
	cone: { BasePart },
	mark: TextLabel?,
	runTrack: AnimationTrack?,
	state: string, -- "patrol" | "chase" | "search" | "return"
	targetPlayer: Player?,
	target: Vector3?,
	lostT: number,
	searchT: number,
	wanderT: number,
	stuckT: number,
	lastPos: Vector3,
	path: { PathWaypoint }?,
	wp: number,
	pathGoal: Vector3?,
	pathAt: number,
	pathBusy: boolean,
	shownState: string?,
	waterT: number,
}

local cops: { Cop } = {}
local folder: Folder
local mapRoot: Instance
local roadPts: { number } = {}
local template: Model?
local hooks
local spawnT = 0

local losParams = RaycastParams.new()
losParams.FilterType = Enum.RaycastFilterType.Include

local STATE_COLOR = {
	patrol = Color3.fromRGB(255, 224, 102),
	["return"] = Color3.fromRGB(255, 224, 102),
	search = Color3.fromRGB(255, 154, 61),
	chase = Color3.fromRGB(255, 61, 90),
}

---------------------------------------------------------------- 도로 점
local function roadPoint(i: number): Vector3
	return Vector3.new(roadPts[i * 2 - 1], 0, roadPts[i * 2])
end
local function roadCount(): number
	return #roadPts // 2
end
local function randomRoadNear(center: Vector3, minD: number, maxD: number): Vector3?
	for _ = 1, 40 do
		local p = roadPoint(math.random(1, roadCount()))
		local d = (Vector3.new(p.X, 0, p.Z) - Vector3.new(center.X, 0, center.Z)).Magnitude
		if d >= minD and d <= maxD then
			return p
		end
	end
	return nil
end

---------------------------------------------------------------- 모양
local function triangle(a: Vector3, b: Vector3, c: Vector3, t: number, parent: Instance, out: { BasePart })
	local ab, ac, bc = b - a, c - a, c - b
	local abd, acd, bcd = ab:Dot(ab), ac:Dot(ac), bc:Dot(bc)
	if abd > acd and abd > bcd then
		c, a = a, c
	elseif acd > bcd and acd > abd then
		a, b = b, a
	end
	ab, ac, bc = b - a, c - a, c - b
	local n = ac:Cross(ab)
	if n.Magnitude < 1e-4 then
		return
	end
	local right = n.Unit
	local up = bc:Cross(right).Unit
	local back = bc.Unit
	local height = math.abs(ab:Dot(up))
	for _, pair in { { (a + b) / 2, right, back, math.abs(ab:Dot(back)) }, { (a + c) / 2, -right, -back, math.abs(ac:Dot(back)) } } do
		local w = Instance.new("WedgePart")
		w.Name = "ViewCone"
		w.Size = Vector3.new(t, height, pair[4])
		w.CFrame = CFrame.fromMatrix(pair[1], pair[2], up, pair[3])
		w.Anchored = false
		w.CanCollide = false
		w.CanQuery = false
		w.CanTouch = false
		w.CastShadow = false
		w.Massless = true
		w.Material = Enum.Material.SmoothPlastic
		w.Transparency = 0.78
		w.Color = STATE_COLOR.patrol
		w.Parent = parent
		table.insert(out, w)
	end
end

local function customCop(): Model?
	-- ServerStorage.ParisAssets.Cop: Humanoid + HumanoidRootPart 가 있는 R15 모델 (Tripo → Studio Avatar Setup)
	local assets = ServerStorage:FindFirstChild("ParisAssets")
	local m = assets and assets:FindFirstChild("Cop")
	if m and m:IsA("Model") and m:FindFirstChildOfClass("Humanoid") and m:FindFirstChild("HumanoidRootPart") then
		local c = m:Clone()
		for _, d in c:GetDescendants() do
			if d:IsA("Script") or d:IsA("LocalScript") then
				d:Destroy()
			elseif d:IsA("BasePart") then
				d.Anchored = false
			end
		end
		return c
	end
	return nil
end

local function buildTemplate(): Model
	local custom = customCop()
	local desc = Instance.new("HumanoidDescription")
	local navy = Color3.fromRGB(28, 38, 74)
	local skin = Color3.fromRGB(226, 186, 150)
	desc.HeadColor = skin
	desc.LeftArmColor = navy
	desc.RightArmColor = navy
	desc.TorsoColor = navy
	desc.LeftLegColor = Color3.fromRGB(22, 28, 52)
	desc.RightLegColor = Color3.fromRGB(22, 28, 52)
	local ok, model = true, custom
	if not custom then
		ok, model = pcall(function()
			return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
		end)
	end
	if not ok or not model then
		-- 대체: 상자 경찰 (원본 웹 게임처럼 단순한 몸)
		model = Instance.new("Model")
		local root = Instance.new("Part")
		root.Name = "HumanoidRootPart"
		root.Size = Vector3.new(2, 2, 1)
		root.Transparency = 1
		root.Parent = model
		local torso = Instance.new("Part")
		torso.Name = "Torso"
		torso.Size = Vector3.new(2, 3.6, 1.2)
		torso.Color = navy
		torso.CFrame = root.CFrame * CFrame.new(0, -0.4, 0)
		torso.Parent = model
		local head = Instance.new("Part")
		head.Name = "Head"
		head.Size = Vector3.new(1.2, 1.2, 1.2)
		head.Color = skin
		head.CFrame = root.CFrame * CFrame.new(0, 2, 0)
		head.Parent = model
		for _, p in { torso, head } do
			local wc = Instance.new("WeldConstraint")
			wc.Part0 = root
			wc.Part1 = p
			wc.Parent = p
		end
		local hum = Instance.new("Humanoid")
		hum.HipHeight = 2.2
		hum.Parent = model
		model.PrimaryPart = root
	end
	model.Name = "Cop"
	local head = (model:FindFirstChild("Head") or model:FindFirstChild("HumanoidRootPart")) :: BasePart
	-- 프랑스 경찰 모자(케피) 느낌
	local kepi = Instance.new("Part")
	kepi.Name = "Kepi"
	kepi.Shape = Enum.PartType.Cylinder
	kepi.Size = Vector3.new(0.7, 1.25, 1.25)
	kepi.Color = Color3.fromRGB(22, 30, 62)
	kepi.CFrame = head.CFrame * CFrame.new(0, head.Size.Y / 2 + 0.3, 0) * CFrame.Angles(0, 0, math.pi / 2)
	kepi.CanCollide = false
	kepi.CanQuery = false
	kepi.Massless = true
	kepi.Parent = if custom then nil else model -- 에셋 경찰은 모자를 따로 씌우지 않음
	local band = kepi:Clone()
	band.Name = "KepiBand"
	band.Size = Vector3.new(0.18, 1.3, 1.3)
	band.Color = Color3.fromRGB(200, 30, 45)
	band.CFrame = head.CFrame * CFrame.new(0, head.Size.Y / 2 + 0.05, 0) * CFrame.Angles(0, 0, math.pi / 2)
	band.Parent = if custom then nil else model
	for _, p in { kepi, band } do
		local wc = Instance.new("WeldConstraint")
		wc.Part0 = head
		wc.Part1 = p
		wc.Parent = p
	end
	-- 머리 위 "!" "?"
	local bb = Instance.new("BillboardGui")
	bb.Name = "Mark"
	bb.Size = UDim2.fromOffset(40, 40)
	bb.StudsOffset = Vector3.new(0, 3, 0)
	bb.AlwaysOnTop = true
	bb.MaxDistance = 250
	local label = Instance.new("TextLabel")
	label.Name = "Text"
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.TextColor3 = Color3.fromRGB(255, 61, 90)
	label.TextStrokeTransparency = 0
	label.Text = ""
	label.Parent = bb
	bb.Parent = head
	bb.Enabled = false
	local hum = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	hum.BreakJointsOnDeath = false
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanTouch = false
		end
	end
	return model
end

local function spawnCop(pos: Vector3, state: string, target: Vector3?, searchT: number?)
	if not template then
		template = buildTemplate()
	end
	local model = (template :: Model):Clone()
	local hum = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	hum:SetStateEnabled(Enum.HumanoidStateType.Dead, false)
	hum:SetStateEnabled(Enum.HumanoidStateType.Climbing, false)
	local yaw = math.random() * math.pi * 2
	local feet = hum.HipHeight + root.Size.Y / 2
	model:PivotTo(CFrame.new(pos + Vector3.new(0, feet + 0.2, 0)) * CFrame.Angles(0, yaw, 0))

	-- 바닥 시야 부채꼴 (4조각 부채 = 쐐기 8개), 몸에 용접
	local cone = {}
	local rc = root.CFrame
	local apex = rc.Position - Vector3.new(0, feet - 0.25, 0)
	local f = Vector3.new(rc.LookVector.X, 0, rc.LookVector.Z).Unit
	local r = Vector3.new(rc.RightVector.X, 0, rc.RightVector.Z).Unit
	local segs = 4
	local pts = {}
	for i = 0, segs do
		local a = -C.ViewHalfAngle + 2 * C.ViewHalfAngle * i / segs
		table.insert(pts, apex + (f * math.cos(a) + r * math.sin(a)) * C.ViewRange)
	end
	for i = 1, segs do
		triangle(apex, pts[i], pts[i + 1], 0.1, model, cone)
	end
	for _, w in cone do
		local wc = Instance.new("WeldConstraint")
		wc.Part0 = root
		wc.Part1 = w
		wc.Parent = w
	end

	model.Parent = folder
	pcall(function()
		root:SetNetworkOwner(nil)
	end)

	local animator = hum:FindFirstChildOfClass("Animator")
	if not animator then
		animator = Instance.new("Animator")
		animator.Parent = hum
	end
	local runTrack
	if hum.RigType == Enum.HumanoidRigType.R15 then
		local anim = Instance.new("Animation")
		anim.AnimationId = "rbxassetid://507767714" -- 로블록스 기본 R15 달리기
		local ok, track = pcall(function()
			return (animator :: Animator):LoadAnimation(anim)
		end)
		if ok then
			runTrack = track
			track.Looped = true
		end
	end

	local head = model:FindFirstChild("Head")
	local mark = head and head:FindFirstChild("Mark")
	local cop: Cop = {
		model = model,
		hum = hum,
		root = root,
		cone = cone,
		mark = mark and mark:FindFirstChild("Text") :: TextLabel,
		runTrack = runTrack,
		state = state,
		targetPlayer = nil,
		target = target,
		lostT = 0,
		searchT = searchT or 0,
		wanderT = 0,
		stuckT = 0,
		lastPos = root.Position,
		path = nil,
		wp = 1,
		pathGoal = nil,
		pathAt = 0,
		pathBusy = false,
		shownState = nil,
		waterT = 0,
	}
	table.insert(cops, cop)
	return cop
end

local function removeCop(i: number)
	local cop = table.remove(cops, i)
	if cop then
		cop.model:Destroy()
	end
end

---------------------------------------------------------------- 감각·이동
local function canSee(cop: Cop, pos: Vector3): boolean
	local from = cop.root.Position + Vector3.new(0, 1.5, 0)
	local d = pos - from
	local flat = Vector3.new(d.X, 0, d.Z)
	local dist = flat.Magnitude
	if dist > C.ViewRange then
		return false
	end
	if dist > C.ViewNear then
		local lv = cop.root.CFrame.LookVector
		local f = Vector3.new(lv.X, 0, lv.Z)
		if f.Magnitude < 1e-3 then
			return false
		end
		local cosA = f.Unit:Dot(flat.Unit)
		if cosA < math.cos(C.ViewHalfAngle) then
			return false
		end
	end
	return Workspace:Raycast(from, d, losParams) == nil
end

local function clearLine(from: Vector3, to: Vector3): boolean
	local o = from + Vector3.new(0, 0.5, 0)
	local dir = Vector3.new(to.X, o.Y, to.Z) - o
	if dir.Magnitude < 1 then
		return true
	end
	return Workspace:Spherecast(o, 1.6, dir, losParams) == nil
end

local agentParams = {
	AgentRadius = 2,
	AgentHeight = 5,
	AgentCanJump = false,
	WaypointSpacing = 12,
	Costs = { Water = math.huge },
}

local function requestPath(cop: Cop, goal: Vector3)
	if cop.pathBusy then
		return
	end
	cop.pathBusy = true
	cop.pathGoal = goal
	cop.pathAt = os.clock()
	local from = cop.root.Position
	task.spawn(function()
		local path = PathfindingService:CreatePath(agentParams)
		local ok = pcall(function()
			path:ComputeAsync(from, goal)
		end)
		if ok and path.Status == Enum.PathStatus.Success then
			cop.path = path:GetWaypoints()
			cop.wp = math.min(2, #cop.path)
		else
			cop.path = nil
		end
		cop.pathBusy = false
	end)
end

local function navigate(cop: Cop, goal: Vector3, speed: number, direct: boolean?)
	cop.hum.WalkSpeed = speed
	local pos = cop.root.Position
	local flat = Vector3.new(goal.X - pos.X, 0, goal.Z - pos.Z)
	if flat.Magnitude < 2 then
		cop.hum:Move(Vector3.zero)
		return
	end
	if direct or clearLine(pos, goal) then
		cop.path = nil
		cop.hum:MoveTo(goal)
		return
	end
	local stale = not cop.pathGoal or (cop.pathGoal - goal).Magnitude > 20 or os.clock() - cop.pathAt > 3
	if (not cop.path or stale) and not cop.pathBusy then
		requestPath(cop, goal)
	end
	local path = cop.path
	if path and cop.wp <= #path then
		local wp = path[cop.wp].Position
		if Vector3.new(wp.X - pos.X, 0, wp.Z - pos.Z).Magnitude < 4 then
			cop.wp += 1
		end
		if cop.wp <= #path then
			cop.hum:MoveTo(path[cop.wp].Position)
			return
		end
	end
	cop.hum:MoveTo(goal)
end

local function setVisual(cop: Cop)
	if cop.shownState == cop.state then
		return
	end
	cop.shownState = cop.state
	local color = STATE_COLOR[cop.state] or STATE_COLOR.patrol
	for _, w in cop.cone do
		w.Color = color
		w.Transparency = if cop.state == "chase" then 0.7 else 0.78
	end
	cop.model:SetAttribute("State", cop.state)
	if cop.mark then
		local gui = cop.mark.Parent :: BillboardGui
		gui.Enabled = cop.state == "chase" or cop.state == "search"
		cop.mark.Text = if cop.state == "chase" then "!" else "?"
		cop.mark.TextColor3 = color
	end
end

---------------------------------------------------------------- 공개 함수
function CopService.Init(root: Instance, points: { number }, hookTable)
	mapRoot = root
	roadPts = points
	hooks = hookTable
	folder = Instance.new("Folder")
	folder.Name = "ParisCops"
	folder.Parent = Workspace
	losParams.FilterDescendantsInstances = { mapRoot }
end

-- 이 플레이어를 쫓던 경찰은 순찰로 (체포·따돌림 후)
function CopService.Forget(player: Player)
	for _, cop in cops do
		if cop.targetPlayer == player or cop.state == "search" then
			cop.state = "return"
			cop.targetPlayer = nil
			cop.target = nil
		end
	end
end

-- 소리(태그): 근처 경찰이 와서 수색
function CopService.Noise(pos: Vector3, radius: number, searchTime: number)
	for _, cop in cops do
		if cop.state ~= "chase" and (cop.root.Position - pos).Magnitude < radius then
			cop.state = "search"
			cop.target = pos
			cop.searchT = searchTime
		end
	end
end

-- HUD 상태 문구용: "chase" | "search" | "cooling" | "quiet"
function CopService.StatusFor(player: Player, heat: number): string
	local searching = false
	for _, cop in cops do
		if cop.state == "chase" and cop.targetPlayer == player then
			return "chase"
		elseif cop.state == "search" then
			searching = true
		end
	end
	if heat > 0 then
		return if searching then "search" else "cooling"
	end
	return "quiet"
end

function CopService.Count(): number
	return #cops
end

-- 체포 후 다시 나타날 곳: 근처 도로 점 중 경찰에게서 가장 먼 곳
function CopService.SafeSpot(near: Vector3): Vector3
	local best, bestD = nil, -1
	for _ = 1, 40 do
		local p = randomRoadNear(near, 0, 260 * 3) or roadPoint(math.random(1, roadCount()))
		local d = math.huge
		for _, cop in cops do
			d = math.min(d, (cop.root.Position - p).Magnitude)
		end
		if d > bestD then
			best, bestD = p, d
		end
	end
	return best or near
end

-- states: { [Player] = { heat, peak, lastSeen, lastKnown, loudUntil, busted, root } }
function CopService.Step(dt: number, now: number, states)
	local seenAny = {}

	for i = #cops, 1, -1 do
		local cop = cops[i]
		if not cop.model.Parent or not cop.root.Parent then
			table.remove(cops, i)
			continue
		end
		local pos = cop.root.Position

		-- 강에 빠진 경찰은 근처 도로로
		if pos.Y < -18 then
			cop.waterT += dt
			if cop.waterT > 2.5 then
				local p = randomRoadNear(pos, 0, 200) or roadPoint(math.random(1, roadCount()))
				cop.model:PivotTo(CFrame.new(p + Vector3.new(0, 5, 0)))
				cop.waterT = 0
				cop.path = nil
				cop.state = "return"
			end
		else
			cop.waterT = 0
		end

		-- 보기
		local seesTarget = false
		for player, st in states do
			if st.root and not st.busted then
				local ppos = st.root.Position
				local loud = now < st.loudUntil
				if HeatModel.cares(st, loud) and canSee(cop, ppos) then
					if HeatModel.seen(st, loud, dt, now, C) then
						hooks.toast(player, "경찰에게 발각!")
					end
					st.lastKnown = ppos
					seenAny[player] = true
					if cop.state ~= "chase" or cop.targetPlayer == nil then
						cop.state = "chase"
						cop.targetPlayer = player
					end
					if cop.targetPlayer == player then
						seesTarget = true
						cop.lostT = 0
					end
				end
			end
		end

		-- 상태별 행동
		if cop.state == "chase" then
			local player = cop.targetPlayer
			local st = player and states[player]
			if not st or not st.root or st.busted then
				cop.state = "return"
				cop.targetPlayer = nil
			else
				local speed = HeatModel.chaseSpeed(st.heat, C)
				local goal = st.lastKnown or st.root.Position
				if seesTarget then
					goal = st.root.Position
				else
					cop.lostT += dt
					if cop.lostT > C.LostTime then
						cop.state = "search"
						cop.target = st.lastKnown
						cop.searchT = C.SearchTime
					end
				end
				navigate(cop, goal, speed, seesTarget)
				local d = st.root.Position - pos
				if seesTarget and Vector3.new(d.X, 0, d.Z).Magnitude < C.BustDistance and math.abs(d.Y) < C.BustJumpClear then
					hooks.bust(player)
				end
			end
		elseif cop.state == "search" then
			local goal = cop.target or pos
			if (Vector3.new(goal.X - pos.X, 0, goal.Z - pos.Z)).Magnitude < 4 then
				cop.wanderT -= dt
				if cop.wanderT <= 0 then
					cop.target = goal + Vector3.new((math.random() * 2 - 1) * C.WanderRadius, 0, (math.random() * 2 - 1) * C.WanderRadius)
					cop.wanderT = C.WanderEvery
				end
			end
			navigate(cop, cop.target or pos, C.SearchSpeed)
			cop.searchT -= dt
			if cop.searchT <= 0 then
				-- 아직 수배 중인 사람이 있으면 마지막 위치로 다시
				local hot
				for _, st in states do
					if st.heat > 0 and st.lastKnown and (not hot or st.heat > hot.heat) then
						hot = st
					end
				end
				if hot then
					cop.target = hot.lastKnown
					cop.searchT = C.SearchRetry
				else
					cop.state = "return"
					cop.target = nil
				end
			end
		else
			-- 순찰/복귀: 근처 도로 점을 차례로
			if not cop.target or (Vector3.new(cop.target.X - pos.X, 0, cop.target.Z - pos.Z)).Magnitude < 8 then
				cop.target = randomRoadNear(pos, 40, 240) or roadPoint(math.random(1, roadCount()))
				if cop.state == "return" then
					cop.state = "patrol"
				end
			end
			navigate(cop, cop.target :: Vector3, if cop.state == "return" then C.ReturnSpeed else C.PatrolSpeed)
		end

		-- 끼임: 0.5초 넘게 거의 못 움직이면 경로 다시
		local moved = (Vector3.new(pos.X, 0, pos.Z) - Vector3.new(cop.lastPos.X, 0, cop.lastPos.Z)).Magnitude
		if moved < cop.hum.WalkSpeed * dt * 0.3 then
			cop.stuckT += dt
			if cop.stuckT > 1.5 then
				cop.path = nil
				cop.pathGoal = nil
				cop.stuckT = 0
				if cop.state == "patrol" or cop.state == "return" then
					cop.target = nil
				end
			end
		else
			cop.stuckT = 0
		end
		cop.lastPos = pos

		if cop.runTrack then
			if moved > 0.05 then
				if not cop.runTrack.IsPlaying then
					cop.runTrack:Play(0.2)
				end
				cop.runTrack:AdjustSpeed(math.clamp(cop.hum.WalkSpeed / 16, 0.4, 2.5))
			elseif cop.runTrack.IsPlaying then
				cop.runTrack:Stop(0.2)
			end
		end
		setVisual(cop)
	end

	-- 무전: 수배 2 이상이 보이면 근처 순찰 경찰 합류
	for player in seenAny do
		local st = states[player]
		if st.heat >= C.RadioHeat and st.lastKnown then
			for _, cop in cops do
				if (cop.state == "patrol" or cop.state == "return") and (cop.root.Position - st.lastKnown).Magnitude < C.RadioRange then
					cop.state = "search"
					cop.target = st.lastKnown
					cop.searchT = C.RadioSearchTime
				end
			end
		end
	end

	-- 인원 조절
	local maxHeat, hottest = 0, nil
	local alive = {}
	for _, st in states do
		if st.root then
			table.insert(alive, st.root.Position)
			if st.heat > maxHeat then
				maxHeat, hottest = st.heat, st
			end
		end
	end
	if #alive == 0 then
		return
	end
	local want = HeatModel.wantedCops(maxHeat, C)
	spawnT -= dt
	if spawnT <= 0 and #cops < want then
		spawnT = C.SpawnInterval
		local center = alive[math.random(1, #alive)]
		for _ = 1, 20 do
			local p = randomRoadNear(center, C.SpawnMinDist, C.SpawnMaxDist)
			if p then
				local okFar = true
				for _, a in alive do
					if (a - p).Magnitude < C.SpawnMinDist then
						okFar = false
						break
					end
				end
				if okFar then
					if hottest and hottest.lastKnown then
						spawnCop(p, "search", hottest.lastKnown, C.SpawnSearchTime)
					else
						spawnCop(p, "return")
					end
					break
				end
			end
		end
	end
	-- 넘치거나 너무 멀리 있는 순찰 경찰 정리
	for i = #cops, 1, -1 do
		local cop = cops[i]
		if cop.state == "patrol" then
			local near = math.huge
			for _, a in alive do
				near = math.min(near, (a - cop.root.Position).Magnitude)
			end
			if #cops > want and near > C.SpawnMinDist * 2 then
				removeCop(i)
			elseif near > C.RelocateDist then
				local p = randomRoadNear(alive[math.random(1, #alive)], C.SpawnMinDist, C.SpawnMaxDist)
				if p then
					cop.model:PivotTo(CFrame.new(p + Vector3.new(0, 5, 0)) * CFrame.Angles(0, math.random() * 6.28, 0))
					cop.target = nil
					cop.path = nil
				end
			end
		end
	end
end

return CopService
