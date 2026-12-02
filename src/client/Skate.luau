--[[
	스케이트: 이동(원본 공식) + 기술 + 추적 카메라
	땅: W 가속 · S 브레이크 · A/D 방향 · Shift 부스트 · Ctrl 매뉴얼(균형 A/D)
	오리: Space 를 누르는 즉시 점프 (길게 누르면 높이, 톡 누르면 낮게)
	공중: Space 한 번 더 = 플립 (누를 때마다 안 쓴 플립으로) · A/D 회전(180·360·540·720) · Shift 그랩
	      Z 킥플립 · X 힐플립 · C 팝 쇼빗 · V 360 플립 으로 직접 고를 수도 있음
	그라인드: 난간·벤치·레일·렛지 위로 떨어지면 자동으로 붙음, A/D 로 균형, Space 로 뛰어내림, Z·X 로 기술 바꾸기
	월라이드: 공중에서 빠르게 벽에 닿으면 잠깐 벽을 탐
	착지: 방향키를 떼면 보드가 알아서 진행 방향으로 돌아옴. 플립은 절반 넘게 돌았으면 성공.
	      회전 중(A/D 누른 채)에 비뚤게 닿거나 플립이 절반도 안 돌았으면 넘어짐 → 콤보 사라짐
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Skate = {
	state = { speed = 0, heading = 0, turn = 0, boost = 1 },
	boosting = false,
	spraying = false, -- 스프레이 중엔 최고속도 7 m/s
	boostHeld = false, -- 모바일/패드 부스트 버튼
	root = nil :: BasePart?,
	enabled = false, -- 시작 화면에서 "시작하기"를 누르면 켜짐
	lockMove = false, -- 정밀 모드 등에서 이동 멈춤
	cameraOverride = nil :: ((number) -> CFrame)?, -- 다른 카메라(시작 화면·정밀 모드)
	shake = 0,
	-- 기술 상태 (HUD 가 읽음)
	mode = "ground", -- ground | air | grind | manual | wallride | bail
	combo = nil :: any, -- TrickMath 콤보
	comboText = "",
	comboPoints = 0,
	balance = 0, -- -1 ~ 1 (그라인드·매뉴얼)
	special = 0, -- 0 ~ 1
	specialUntil = 0,
	onBank = nil :: ((number, string) -> ())?, -- (점수, 이름) 확정 때
	onBail = nil :: (() -> ())?,
	onImpact = nil :: ((number) -> ())?,
	trickInput = nil :: ((string?) -> ())?, -- 기술 버튼 (id 없으면 상황에 맞는 기술)
	JumpInput = nil :: ((boolean) -> ())?, -- 점프 버튼 (누름/뗌)
	did = {} :: { [string]: boolean }, -- 한 번이라도 해 본 동작 (안내가 읽음): move, jump, boost, flip
}

function Skate.Start(GameConfig, SkateMath, TrickMath, MapInfo, SpotLayout, PropData, Remotes)
	local player = Players.LocalPlayer
	local S, CAM, T = GameConfig.Skate, GameConfig.Camera, GameConfig.Tricks
	local controls = require(player:WaitForChild("PlayerScripts"):WaitForChild("PlayerModule") :: ModuleScript):GetControls()
	local camera = Workspace.CurrentCamera
	local state = Skate.state

	------------------------------------------------------------------ 그라인드 선 (강둑·다리 난간 + 스팟 + 벤치)
	type Line = { ax: number, az: number, bx: number, bz: number, y: number, len: number, dx: number, dz: number }
	local lines: { Line } = {}
	local function addLine(ax, az, bx, bz, y)
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		if len > 2 then
			table.insert(lines, { ax = ax, az = az, bx = bx, bz = bz, y = y, len = len, dx = (bx - ax) / len, dz = (bz - az) / len })
		end
	end
	local g = MapInfo.grindLines or {}
	for i = 1, #g - 4, 5 do
		addLine(g[i], g[i + 1], g[i + 2], g[i + 3], g[i + 4])
	end
	for _, spot in MapInfo.spots or {} do
		for _, l in SpotLayout.GrindLines(spot) do
			addLine(l[1], l[3], l[4], l[5], l[2])
		end
	end
	local benches = PropData.bench or {}
	for i = 1, #benches - 2, 3 do
		local x, z, yaw = benches[i], benches[i + 1], benches[i + 2]
		local cx, cz = math.cos(yaw) * 2.5, -math.sin(yaw) * 2.5
		addLine(x - cx, z - cz, x + cx, z + cz, 1.45)
	end
	-- 64스터드 칸으로 묶기
	local LB = 64
	local lineBuckets: { [string]: { number } } = {}
	for i, l in lines do
		local x0, x1 = math.min(l.ax, l.bx) - 4, math.max(l.ax, l.bx) + 4
		local z0, z1 = math.min(l.az, l.bz) - 4, math.max(l.az, l.bz) + 4
		for gx = math.floor(x0 / LB), math.floor(x1 / LB) do
			for gz = math.floor(z0 / LB), math.floor(z1 / LB) do
				local k = gx .. "," .. gz
				lineBuckets[k] = lineBuckets[k] or {}
				table.insert(lineBuckets[k], i)
			end
		end
	end
	local function nearestLine(pos: Vector3): (Line?, number, number)
		local best, bestD, bestT = nil, math.huge, 0
		for _, i in lineBuckets[math.floor(pos.X / LB) .. "," .. math.floor(pos.Z / LB)] or {} do
			local l = lines[i]
			local t = math.clamp(((pos.X - l.ax) * l.dx + (pos.Z - l.az) * l.dz) / l.len, 0, 1)
			local px, pz = l.ax + (l.bx - l.ax) * t, l.az + (l.bz - l.az) * t
			local d = math.sqrt((pos.X - px) ^ 2 + (pos.Z - pz) ^ 2)
			if d < bestD then
				best, bestD, bestT = l, d, t
			end
		end
		return best, bestD, bestT
	end

	------------------------------------------------------------------ 캐릭터
	local hum: Humanoid?, root: BasePart?, align: AlignOrientation?
	local boardWeld: Weld?
	local boardBase: CFrame = CFrame.new()
	local feetOffset = 3
	local camPos: Vector3? = nil
	local camParams = RaycastParams.new()
	camParams.FilterType = Enum.RaycastFilterType.Exclude
	local wallParams = RaycastParams.new()
	wallParams.FilterType = Enum.RaycastFilterType.Include

	local function onCharacter(char: Model)
		hum = char:WaitForChild("Humanoid") :: Humanoid
		root = char:WaitForChild("HumanoidRootPart") :: BasePart
		Skate.root = root
		local h = hum :: Humanoid
		local r = root :: BasePart
		h.AutoRotate = false
		h:SetStateEnabled(Enum.HumanoidStateType.Jumping, false) -- 점프는 오리가 직접
		feetOffset = h.HipHeight + r.Size.Y / 2
		local att = Instance.new("Attachment")
		att.Name = "SkateAlign"
		att.Parent = r
		local a = Instance.new("AlignOrientation")
		a.Mode = Enum.OrientationAlignmentMode.OneAttachment
		a.Attachment0 = att
		a.RigidityEnabled = true
		a.Parent = r
		align = a
		local lv = r.CFrame.LookVector
		state.heading = math.atan2(-lv.X, -lv.Z)
		state.speed = 0
		state.turn = 0
		camPos = nil
		Skate.mode = "ground"
		Skate.combo = nil
		camParams.FilterDescendantsInstances = { char }
		local map = Workspace:FindFirstChild("ParisMap")
		if map then
			wallParams.FilterDescendantsInstances = { map }
		end
		task.spawn(function()
			local br = char:WaitForChild("BoardRoot", 10)
			local w = br and br:WaitForChild("BoardWeld", 5)
			if w and w:IsA("Weld") then
				boardWeld = w
				boardBase = w.C0
			end
		end)
		local cops = Workspace:WaitForChild("ParisCops", 10)
		if cops then
			camParams.FilterDescendantsInstances = { char, cops }
		end
	end

	-- 부스트 꼬리
	local trail: Trail? = nil
	local function addTrail(char: Model)
		trail = nil
		local board = char:WaitForChild("Skateboard", 10)
		local part = board and (if board:IsA("BasePart") then board else board:FindFirstChildWhichIsA("BasePart", true))
		if not part then
			return
		end
		local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
		a0.Position = Vector3.new(-0.6, 0.2, 1.8)
		a1.Position = Vector3.new(0.6, 0.2, 1.8)
		a0.Parent = part
		a1.Parent = part
		local t = Instance.new("Trail")
		t.Attachment0 = a0
		t.Attachment1 = a1
		t.Lifetime = 0.35
		t.LightEmission = 0.6
		t.Color = ColorSequence.new(Color3.fromRGB(63, 214, 224), Color3.fromRGB(255, 61, 127))
		t.Transparency = NumberSequence.new(0.2, 1)
		t.Enabled = false
		t.Parent = part
		trail = t
	end
	player.CharacterAdded:Connect(function(char)
		task.spawn(addTrail, char)
		onCharacter(char)
	end)
	if player.Character then
		task.spawn(addTrail, player.Character)
		task.spawn(onCharacter, player.Character)
	end

	------------------------------------------------------------------ 콤보
	local function comboRefresh()
		local c = Skate.combo
		if not c then
			Skate.comboText, Skate.comboPoints = "", 0
			return
		end
		Skate.comboText = table.concat(c.names, " + ")
		Skate.comboPoints = TrickMath.total(c, os.clock() < Skate.specialUntil)
	end
	local function addTrick(id: string)
		Skate.combo = Skate.combo or TrickMath.newCombo()
		TrickMath.add(Skate.combo, id)
		comboRefresh()
	end
	local function addHold(points: number)
		if Skate.combo then
			TrickMath.addHold(Skate.combo, points)
			comboRefresh()
		end
	end
	local function bank()
		local c = Skate.combo
		Skate.combo = nil
		if not c or #c.parts == 0 then
			comboRefresh()
			return
		end
		local total = TrickMath.total(c, os.clock() < Skate.specialUntil)
		Remotes.StyleBank:FireServer(total, #c.parts)
		if Skate.onBank then
			Skate.onBank(total, table.concat(c.names, " + "))
		end
		Skate.special = math.min(1, Skate.special + total / T.SpecialFull)
		if Skate.special >= 1 then
			Skate.special = 0
			Skate.specialUntil = os.clock() + T.SpecialTime
			if Skate.onBank then
				Skate.onBank(0, "SPECIAL! 기술 점수 ×2")
			end
		end
		comboRefresh()
	end

	------------------------------------------------------------------ 기술 상태
	local air = { spin = 0, flip = nil :: string?, flipT = 0, grabT = 0, holdAcc = 0 }
	local grind = { line = nil :: Line?, t = 0, dir = 1, speed = 0, kind = "grind", acc = 0 }
	local wallride = { normal = Vector3.zero, t = 0 }
	local manualAcc = 0
	local pendingTrick: string? = nil
	local pendingAt = 0
	local jumpHeld = false
	local jumpCut = false -- 이번 점프에서 일찍 떼면 낮게 뛰도록 줄일 수 있는지
	local lastGroundedAt = 0

	local function setBoard(cf: CFrame)
		if boardWeld then
			boardWeld.C0 = boardBase * cf
		end
	end

	local function bail(reason: string)
		local h = hum
		if not h then
			return
		end
		Skate.mode = "bail"
		Skate.combo = nil
		comboRefresh()
		state.speed = 0
		h.PlatformStand = true
		setBoard(CFrame.new())
		if Skate.onBail then
			Skate.onBail()
		end
		task.delay(T.BailTime, function()
			if h.Parent then
				h.PlatformStand = false
				h:ChangeState(Enum.HumanoidStateType.GettingUp)
			end
			if Skate.mode == "bail" then
				Skate.mode = "ground"
			end
		end)
		local _ = reason
	end

	local function ollie(fromMode: string)
		local h, r = hum, root
		if not (h and r) then
			return
		end
		local power = T.OllieMax
		local v = r.AssemblyLinearVelocity
		local fx, fz = SkateMath.forward(state.heading)
		local horiz = if fromMode == "grind" then Vector3.new(grind.line.dx, 0, grind.line.dz) * grind.dir * grind.speed else Vector3.new(v.X, 0, v.Z)
		if fromMode == "wallride" then
			horiz += wallride.normal * 20
		end
		if horiz.Magnitude < 1 then
			horiz = Vector3.new(fx, 0, fz) * math.abs(state.speed)
		end
		h:ChangeState(Enum.HumanoidStateType.Freefall)
		r.AssemblyLinearVelocity = horiz + Vector3.new(0, power, 0)
		Skate.mode = "air"
		air.spin, air.flip, air.flipT, air.grabT, air.holdAcc = 0, nil, 0, 0, 0
		if fromMode == "ground" or fromMode == "manual" then
			addTrick("ollie")
		end
		jumpCut = true
		lastGroundedAt = 0
		Skate.did.jump = true
	end

	-- 땅에 닿기 전에 끝낼 수 없는 플립은 시작하지 않음
	local function flipFits(): boolean
		local r = root
		if not r then
			return false
		end
		local hit = Workspace:Raycast(r.Position, Vector3.new(0, -300, 0), camParams)
		if not hit then
			return true
		end
		local left = TrickMath.airTimeLeft(r.AssemblyLinearVelocity.Y, hit.Distance - feetOffset, Workspace.Gravity)
		return left >= T.FlipTime * T.FlipNeedAir
	end

	local function startFlip(id: string?)
		if air.flip or Skate.mode ~= "air" or not flipFits() then
			return
		end
		local flip = id or TrickMath.nextFlip(Skate.combo)
		air.flip, air.flipT = flip, T.FlipTime
		addTrick(flip)
		Skate.did.flip = true
	end

	local function tryGrind(r: BasePart, v: Vector3): boolean
		if v.Y > 2 then
			return false
		end
		local feet = r.Position - Vector3.new(0, feetOffset, 0)
		local line, d, t = nearestLine(feet)
		if not line or d > T.GrindSnap then
			return false
		end
		local dy = feet.Y - line.y
		if dy < -1.2 or dy > 2.6 then
			return false
		end
		local along = v.X * line.dx + v.Z * line.dz
		grind.line, grind.t = line, t
		grind.dir = if along >= 0 then 1 else -1
		grind.speed = math.max(T.GrindMinSpeed, math.abs(along), Vector3.new(v.X, 0, v.Z).Magnitude * 0.8)
		grind.kind, grind.acc = "grind", 0
		Skate.balance = (math.random() - 0.5) * 0.3
		Skate.mode = "grind"
		if hum then
			hum:ChangeState(Enum.HumanoidStateType.Physics)
		end
		-- 공중에서 넘어온 회전·플립 정리
		local spinId = TrickMath.spinTrick(math.deg(air.spin))
		if spinId then
			addTrick(spinId)
		end
		air.flip, air.flipT = nil, 0
		setBoard(CFrame.new())
		addTrick("grind")
		return true
	end

	local function endGrind(jump: boolean)
		local h, r = hum, root
		Skate.mode = "air"
		air.spin, air.flip, air.flipT, air.grabT = 0, nil, 0, 0
		if h and r then
			h:ChangeState(Enum.HumanoidStateType.Freefall)
			if jump then
				ollie("grind")
			else
				local l = grind.line :: Line
				r.AssemblyLinearVelocity = Vector3.new(l.dx, 0, l.dz) * grind.dir * grind.speed + Vector3.new(0, 4, 0)
			end
		end
		grind.line = nil
	end

	------------------------------------------------------------------ 입력 (기술 키)
	local trickKeys = {
		[Enum.KeyCode.Z] = "kickflip",
		[Enum.KeyCode.X] = "heelflip",
		[Enum.KeyCode.C] = "shoveit",
		[Enum.KeyCode.V] = "treflip",
	}
	local GRIND_KINDS = { "boardslide", "nosegrind" }
	local function trickPressed(id: string?)
		if Skate.mode == "air" then
			startFlip(id)
		elseif Skate.mode == "grind" then
			local switchTo: string? = nil
			if id == nil then
				switchTo = if grind.kind == "boardslide" then "nosegrind" else "boardslide"
			elseif id == "kickflip" then
				switchTo = GRIND_KINDS[1]
			elseif id == "heelflip" then
				switchTo = GRIND_KINDS[2]
			end
			if switchTo and grind.kind ~= switchTo then
				grind.kind = switchTo
				addTrick(switchTo)
			end
		elseif id then
			pendingTrick, pendingAt = id, os.clock() -- 바로 이어서 점프하면 플립으로
		end
	end
	Skate.trickInput = trickPressed

	-- 점프 버튼: 누르는 즉시 뜀. 공중에서 또 누르면 플립. 올라가는 중에 떼면 낮게.
	local function jumpInput(down: boolean)
		local h, r = hum, root
		if not down then
			jumpHeld = false
			if jumpCut and Skate.mode == "air" and r then
				local v = r.AssemblyLinearVelocity
				if v.Y > T.OllieMin then
					r.AssemblyLinearVelocity = Vector3.new(v.X, T.OllieMin, v.Z)
				end
			end
			jumpCut = false
			return
		end
		if not (h and r) or not Skate.enabled or Skate.lockMove or Skate.mode == "bail" then
			return
		end
		jumpHeld = true
		if Skate.mode == "grind" then
			endGrind(true)
		elseif Skate.mode == "wallride" then
			ollie("wallride")
		elseif Skate.mode == "air" then
			startFlip(nil)
		elseif h.FloorMaterial ~= Enum.Material.Air or os.clock() - lastGroundedAt < T.CoyoteTime then
			ollie(Skate.mode)
			if pendingTrick and os.clock() - pendingAt < T.PendingTrickTime then
				task.delay(0.08, startFlip, pendingTrick)
			end
			pendingTrick = nil
		end
	end
	Skate.JumpInput = jumpInput

	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or not Skate.enabled or Skate.lockMove then
			return
		end
		if input.KeyCode == Enum.KeyCode.Space then
			jumpInput(true)
		elseif trickKeys[input.KeyCode] then
			-- Ctrl+Z 는 되돌리기라서 기술로 치지 않음
			if UserInputService:IsKeyDown(Enum.KeyCode.LeftControl) and input.KeyCode == Enum.KeyCode.Z then
				return
			end
			trickPressed(trickKeys[input.KeyCode])
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.KeyCode == Enum.KeyCode.Space and jumpHeld then
			jumpInput(false)
		end
	end)

	------------------------------------------------------------------ 매 프레임 이동·기술
	RunService:BindToRenderStep("ParisSkate", Enum.RenderPriority.Input.Value + 1, function(dt: number)
		local h, r, a = hum, root, align
		if not (h and r and a and r.Parent) then
			return
		end
		dt = math.min(dt, 0.1)
		if trail then
			trail.Enabled = Skate.boosting
		end
		if not Skate.enabled or Skate.lockMove then
			state.speed = 0
			h.WalkSpeed = 0
			h:Move(Vector3.zero, false)
			return
		end
		local now = os.clock()
		local busted = player:GetAttribute("Busted") == true
		local mv = controls:GetMoveVector()
		local shift = UserInputService:IsKeyDown(Enum.KeyCode.LeftShift) or UserInputService:IsKeyDown(Enum.KeyCode.RightShift) or Skate.boostHeld
		local ctrl = UserInputService:IsKeyDown(Enum.KeyCode.LeftControl) or UserInputService:IsKeyDown(Enum.KeyCode.RightControl)
		local turnIn = if busted then 0 else mv.X

		if Skate.mode == "bail" then
			h:Move(Vector3.zero, false)
			return
		end

		local v = r.AssemblyLinearVelocity
		local grounded = h.FloorMaterial ~= Enum.Material.Air
		if grounded and (Skate.mode == "ground" or Skate.mode == "manual") then
			lastGroundedAt = now
		end

		-------------------------------------------------- 그라인드
		if Skate.mode == "grind" then
			local l = grind.line :: Line
			grind.speed = math.max(T.GrindMinSpeed * 0.6, grind.speed - T.GrindFriction * dt)
			grind.t += grind.dir * grind.speed * dt / l.len
			-- 균형
			Skate.balance += ((math.random() - 0.5) * T.BalanceDrift + Skate.balance * 1.4) * dt - turnIn * T.BalanceFix * dt
			if math.abs(Skate.balance) > 1 then
				h:ChangeState(Enum.HumanoidStateType.Freefall)
				grind.line = nil
				bail("balance")
				return
			end
			grind.acc += dt
			while grind.acc >= 0.25 do
				grind.acc -= 0.25
				addHold(25)
			end
			if grind.t < 0 or grind.t > 1 then
				endGrind(false)
			else
				local px, pz = l.ax + (l.bx - l.ax) * grind.t, l.az + (l.bz - l.az) * grind.t
				local dirx, dirz = l.dx * grind.dir, l.dz * grind.dir
				local yaw = math.atan2(-dirx, -dirz)
				if grind.kind == "boardslide" then
					yaw += math.pi / 2
				end
				state.heading = yaw
				r.CFrame = CFrame.new(px, l.y + feetOffset, pz) * CFrame.Angles(0, yaw, 0)
				r.AssemblyLinearVelocity = Vector3.new(dirx, 0, dirz) * grind.speed
				a.CFrame = CFrame.Angles(0, yaw, 0)
				setBoard(CFrame.Angles(0, 0, Skate.balance * 0.4))
			end
			return
		end

		-------------------------------------------------- 월라이드
		if Skate.mode == "wallride" then
			wallride.t -= dt
			local tangent = Vector3.new(v.X, 0, v.Z)
			r.AssemblyLinearVelocity = Vector3.new(tangent.X, math.max(v.Y, -2), tangent.Z)
			if wallride.t <= 0 then
				Skate.mode = "air"
			end
			return
		end

		-------------------------------------------------- 공중
		if Skate.mode == "air" then
			if grounded and v.Y <= 1 then
				-- 착지
				local landed = true
				if air.flip and not TrickMath.flipLands(1 - math.max(0, air.flipT) / T.FlipTime) then
					landed = false
				end
				air.flip = nil
				jumpCut = false
				local vh = Vector3.new(v.X, 0, v.Z)
				if landed and vh.Magnitude > 6 then
					local velYaw = math.atan2(-vh.X, -vh.Z)
					landed = TrickMath.landingOk(state.heading - velYaw)
				end
				setBoard(CFrame.new())
				if not landed then
					bail("landing")
					return
				end
				local spinId = TrickMath.spinTrick(math.deg(air.spin))
				if spinId then
					addTrick(spinId)
				end
				-- 착지 방향으로 진행 정렬 (페이키면 그대로)
				if vh.Magnitude > 6 then
					local velYaw = math.atan2(-vh.X, -vh.Z)
					local diff = math.abs((state.heading - velYaw + math.pi) % (2 * math.pi) - math.pi)
					state.speed = vh.Magnitude * (if diff > math.pi / 2 then -1 else 1)
				end
				if ctrl then
					Skate.mode = "manual"
					Skate.balance = 0
					addTrick("manual")
				else
					Skate.mode = "ground"
					bank()
				end
			else
				-- 공중 회전. 방향키를 떼면 보드가 진행 방향(가까운 쪽)으로 알아서 돌아옴 → 착지가 쉬움
				local spinRate = turnIn * T.AirSpinRate
				local vflat = Vector3.new(v.X, 0, v.Z)
				if math.abs(turnIn) < 0.1 and vflat.Magnitude > 6 then
					local want = TrickMath.alignDelta(state.heading, math.atan2(-vflat.X, -vflat.Z))
					spinRate = -math.clamp(want / dt, -T.AirAlignRate, T.AirAlignRate)
				end
				state.heading -= spinRate * dt
				air.spin += spinRate * dt
				a.CFrame = CFrame.Angles(0, state.heading, 0)
				-- 플립 보드 돌리기
				if air.flip then
					air.flipT -= dt
					local k = 1 - math.max(0, air.flipT) / T.FlipTime
					local spec = TrickMath.Tricks[air.flip].spin
					setBoard(CFrame.Angles(0, spec[2] * math.pi * k, spec[1] * 2 * math.pi * k))
					if air.flipT <= 0 then
						air.flip = nil
						setBoard(CFrame.new())
					end
				end
				-- 그랩
				if shift then
					if air.grabT == 0 then
						addTrick("grab")
					end
					air.grabT += dt
					air.holdAcc += dt
					while air.holdAcc >= 0.25 do
						air.holdAcc -= 0.25
						addHold(30)
					end
					if not air.flip then
						setBoard(CFrame.Angles(0.35, 0, 0))
					end
				end
				-- 그라인드 붙기
				if tryGrind(r, v) then
					return
				end
				-- 월라이드: 옆 벽
				local vh = Vector3.new(v.X, 0, v.Z)
				if vh.Magnitude > 25 and not air.flip then
					for _, side in { 1, -1 } do
						local rv = r.CFrame.RightVector * side
						local hit = Workspace:Raycast(r.Position, rv * 2.6, wallParams)
						if hit and math.abs(hit.Normal.Y) < 0.3 then
							Skate.mode = "wallride"
							wallride.normal = hit.Normal
							wallride.t = T.WallrideTime
							addTrick("wallride")
							break
						end
					end
				end
				-- 휴머노이드 공중 제어가 속도를 죽이지 않게: 지금 수평 속도 그대로 계속 움직임
				if vh.Magnitude > 1 then
					h.WalkSpeed = vh.Magnitude
					h:Move(vh.Unit, false)
				else
					h:Move(Vector3.zero, false)
				end
				return
			end
		end

		-------------------------------------------------- 땅에서 떨어짐 (경사 끝·계단 등)
		if (Skate.mode == "ground" or Skate.mode == "manual") and not grounded and v.Y < -8 then
			Skate.mode = "air"
			air.spin, air.flip, air.flipT, air.grabT = 0, nil, 0, 0
		end

		-------------------------------------------------- 매뉴얼
		if Skate.mode == "manual" then
			Skate.balance += ((math.random() - 0.5) * T.BalanceDrift * 0.8 + Skate.balance * 1.2) * dt - turnIn * T.BalanceFix * 0.6 * dt
			manualAcc += dt
			while manualAcc >= 0.25 do
				manualAcc -= 0.25
				addHold(20)
			end
			setBoard(CFrame.Angles(0.25 + Skate.balance * 0.15, 0, 0))
			if math.abs(Skate.balance) > 1 then
				bail("manual")
				return
			end
			if not ctrl then
				Skate.mode = "ground"
				setBoard(CFrame.new())
				bank()
			end
			turnIn *= 0.3
		elseif Skate.mode == "ground" and ctrl and math.abs(state.speed) > 10 and grounded then
			Skate.mode = "manual"
			Skate.balance = 0
			manualAcc = 0
			addTrick("manual")
		end

		-------------------------------------------------- 땅 이동 (원본 공식)
		local input = {
			throttle = if busted then 0 else -mv.Z,
			turn = turnIn,
			boost = shift,
			spraying = Skate.spraying,
		}
		Skate.boosting = SkateMath.step(state, input, dt, S)
		if math.abs(state.speed) > S.MaxSpeed * 0.5 then
			Skate.did.move = true
		end
		if Skate.boosting then
			Skate.did.boost = true
		end
		if busted then
			state.speed = 0
		end
		local actual = Vector3.new(v.X, 0, v.Z).Magnitude
		if grounded and math.abs(state.speed) > actual + 10 then
			local before = math.abs(state.speed)
			state.speed = math.sign(state.speed) * (actual + 10)
			if before - math.abs(state.speed) > 9 * 3 then
				Skate.shake = 0.35 * 3
				if Skate.onImpact then
					Skate.onImpact(before)
				end
			end
		end
		local fx, fz = SkateMath.forward(state.heading)
		a.CFrame = CFrame.Angles(0, state.heading, 0)
		h.WalkSpeed = math.abs(state.speed)
		if math.abs(state.speed) > 0.3 then
			h:Move(Vector3.new(fx, 0, fz) * math.sign(state.speed), false)
		else
			h:Move(Vector3.zero, false)
		end
	end)

	------------------------------------------------------------------ 추적 카메라
	RunService:BindToRenderStep("ParisCamera", Enum.RenderPriority.Camera.Value + 1, function(dt: number)
		camera.CameraType = Enum.CameraType.Scriptable
		if Skate.cameraOverride then
			camera.CFrame = Skate.cameraOverride(dt)
			return
		end
		local r = root
		if not (r and r.Parent) then
			return
		end
		local fx, fz = SkateMath.forward(state.heading)
		local f = Vector3.new(fx, 0, fz)
		local speedK = math.clamp(math.abs(state.speed) / S.BoostSpeed, 0, 1)
		local desired = r.Position - f * (CAM.Back + speedK * CAM.BackSpeed) + Vector3.new(0, CAM.Up + speedK * CAM.UpSpeed, 0)
		if camPos then
			camPos = (camPos :: Vector3):Lerp(desired, 1 - math.exp(-dt * 8))
		else
			camPos = desired
		end
		local head = r.Position + Vector3.new(0, 3, 0)
		local dir = (camPos :: Vector3) - head
		local pos = camPos :: Vector3
		if dir.Magnitude > 0.1 then
			local hit = Workspace:Raycast(head, dir, camParams)
			if hit then
				pos = head + dir.Unit * math.max(1.5, hit.Distance - 1)
			end
		end
		if Skate.shake > 0 then
			local s = Skate.shake
			pos += Vector3.new((math.random() - 0.5) * s, (math.random() - 0.5) * s, 0)
			Skate.shake = math.max(0, s - dt * 1.5 * 3)
		end
		camera.CFrame = CFrame.lookAt(pos, head + f * 10)
		local fov = CAM.Fov + speedK * CAM.FovSpeed
		camera.FieldOfView += (fov - camera.FieldOfView) * math.min(1, dt * 4)
	end)
end

return Skate
