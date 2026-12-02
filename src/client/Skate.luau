--[[
	스케이트 조작 + 추적 카메라 (원본처럼 A/D 회전, W 가속, S 브레이크, Shift 부스트, Space 점프)
	키보드·패드·모바일 조이스틱 입력은 로블록스 기본 ControlModule 에서 읽고,
	실제 이동은 매 프레임 Humanoid:Move 로 덮어씁니다.
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Skate = {
	state = { speed = 0, heading = 0, turn = 0, boost = 1 },
	boosting = false,
	spraying = false, -- PaintClient 가 켬 (칠하는 중엔 최고속도 7 m/s)
	boostHeld = false, -- 모바일/패드 부스트 버튼
	root = nil :: BasePart?,
	enabled = false, -- 시작 화면에서 "시작하기"를 누르면 켜짐
	cameraOverride = nil :: ((number) -> CFrame)?, -- 시작 전 카메라 (GameFlow)
	shake = 0, -- 화면 흔들림 세기 (원본: 벽에 세게 부딪히면 0.35m)
	onImpact = nil :: ((number) -> ())?,
}

function Skate.Start(GameConfig, SkateMath)
	local player = Players.LocalPlayer
	local S, CAM = GameConfig.Skate, GameConfig.Camera
	local controls = require(player:WaitForChild("PlayerScripts"):WaitForChild("PlayerModule") :: ModuleScript):GetControls()
	local camera = Workspace.CurrentCamera
	local state = Skate.state

	local hum: Humanoid?, root: BasePart?, align: AlignOrientation?
	local camPos: Vector3? = nil
	local camParams = RaycastParams.new()
	camParams.FilterType = Enum.RaycastFilterType.Exclude

	local function onCharacter(char: Model)
		hum = char:WaitForChild("Humanoid") :: Humanoid
		root = char:WaitForChild("HumanoidRootPart") :: BasePart
		Skate.root = root
		local h = hum :: Humanoid
		local r = root :: BasePart
		h.AutoRotate = false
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
		camParams.FilterDescendantsInstances = { char }
		-- 카메라가 경찰 몸에 걸려 확 당겨지지 않게
		local cops = Workspace:WaitForChild("ParisCops", 10)
		if cops then
			camParams.FilterDescendantsInstances = { char, cops }
		end
	end
	-- 부스트 꼬리 (내 화면, 보드 양 끝에서 빛 줄기)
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
	RunService.Heartbeat:Connect(function()
		if trail then
			trail.Enabled = Skate.boosting
		end
	end)
	player.CharacterAdded:Connect(function(char)
		task.spawn(addTrail, char)
	end)
	if player.Character then
		task.spawn(addTrail, player.Character)
	end

	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		task.spawn(onCharacter, player.Character)
	end

	-- 기본 조작 스크립트(Input 단계) 다음에 실행해서 이동을 덮어씀
	RunService:BindToRenderStep("ParisSkate", Enum.RenderPriority.Input.Value + 1, function(dt: number)
		local h, r, a = hum, root, align
		if not (h and r and a and r.Parent) then
			return
		end
		dt = math.min(dt, 0.1)
		if not Skate.enabled then
			state.speed = 0
			h.WalkSpeed = 0
			h:Move(Vector3.zero, false)
			return
		end
		local busted = player:GetAttribute("Busted") == true
		local mv = controls:GetMoveVector()
		local shift = UserInputService:IsKeyDown(Enum.KeyCode.LeftShift) or UserInputService:IsKeyDown(Enum.KeyCode.RightShift)
		local input = {
			throttle = if busted then 0 else -mv.Z,
			turn = if busted then 0 else mv.X,
			boost = shift or Skate.boostHeld,
			spraying = Skate.spraying,
		}
		Skate.boosting = SkateMath.step(state, input, dt, S)
		if busted then
			state.speed = 0
		end

		-- 벽에 부딪히면 실제 속도만큼으로 줄임 (원본: 벽 법선 방향 속도 제거)
		local v = r.AssemblyLinearVelocity
		local actual = Vector3.new(v.X, 0, v.Z).Magnitude
		if h.FloorMaterial ~= Enum.Material.Air and math.abs(state.speed) > actual + 10 then
			local before = math.abs(state.speed)
			state.speed = math.sign(state.speed) * (actual + 10)
			-- 원본: 벽에 9 m/s 넘게 박으면 화면 흔들림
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

	-- 추적 카메라: 속도가 빠를수록 뒤로 빠지고 시야각이 넓어짐
	RunService:BindToRenderStep("ParisCamera", Enum.RenderPriority.Camera.Value + 1, function(dt: number)
		local r = root
		if not (r and r.Parent) then
			return
		end
		camera.CameraType = Enum.CameraType.Scriptable
		if not Skate.enabled and Skate.cameraOverride then
			camera.CFrame = Skate.cameraOverride(dt)
			camera.FieldOfView = 60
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
