-- 화면 표시: 점수·점령, 수배, 팔레트·굵기·부스트, 조준점, 안내, 알림, 체포 화면
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local NAVY = Color3.fromRGB(24, 30, 58)
local CREAM = Color3.fromRGB(250, 244, 232)
local RED = Color3.fromRGB(230, 57, 70)
local BLUE = Color3.fromRGB(46, 94, 170)

local Hud = {}

local function corner(parent: Instance, r: number)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r)
	c.Parent = parent
end
local function label(parent: Instance, text: string, size: number, font: Enum.Font?): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Text = text
	t.TextSize = size
	t.Font = font or Enum.Font.GothamBold
	t.TextColor3 = CREAM
	t.TextXAlignment = Enum.TextXAlignment.Left
	t.AutomaticSize = Enum.AutomaticSize.XY
	t.Parent = parent
	return t
end
local function panel(parent: Instance, name: string): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.BackgroundColor3 = NAVY
	f.BackgroundTransparency = 0.15
	f.AutomaticSize = Enum.AutomaticSize.XY
	corner(f, 12)
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0, 10)
	pad.PaddingBottom = UDim.new(0, 10)
	pad.PaddingLeft = UDim.new(0, 14)
	pad.PaddingRight = UDim.new(0, 14)
	pad.Parent = f
	local list = Instance.new("UIListLayout")
	list.Padding = UDim.new(0, 6)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = f
	-- 삼색 테두리 (파랑·하양·빨강)
	local stripe = Instance.new("UIStroke")
	stripe.Name = "Tricolore"
	stripe.Thickness = 2
	stripe.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stripe.Color = Color3.new(1, 1, 1)
	stripe.Parent = f
	local grad = Instance.new("UIGradient")
	grad.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, BLUE),
		ColorSequenceKeypoint.new(0.33, BLUE),
		ColorSequenceKeypoint.new(0.34, Color3.new(1, 1, 1)),
		ColorSequenceKeypoint.new(0.66, Color3.new(1, 1, 1)),
		ColorSequenceKeypoint.new(0.67, RED),
		ColorSequenceKeypoint.new(1, RED),
	})
	grad.Parent = stripe
	f.Parent = parent
	return f
end

function Hud.Start(GameConfig, Skate, PaintClient)
	local player = Players.LocalPlayer
	local P = GameConfig.Paint
	local gui = Instance.new("ScreenGui")
	gui.Name = "ParisHud"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = player:WaitForChild("PlayerGui")

	-- 왼쪽 위: 점수·점령
	local left = panel(gui, "Score")
	left.Position = UDim2.new(0, 16, 0, 56)
	local title = label(left, "PAINT PARIS", 13)
	title.TextColor3 = Color3.fromRGB(255, 210, 63)
	title.LayoutOrder = 1
	local score = label(left, "0점", 30, Enum.Font.FredokaOne)
	score.LayoutOrder = 2
	local barBack = Instance.new("Frame")
	barBack.Size = UDim2.fromOffset(200, 8)
	barBack.BackgroundColor3 = Color3.fromRGB(70, 76, 110)
	barBack.BorderSizePixel = 0
	barBack.LayoutOrder = 3
	corner(barBack, 4)
	barBack.Parent = left
	local bar = Instance.new("Frame")
	bar.Size = UDim2.fromScale(0, 1)
	bar.BackgroundColor3 = Color3.fromRGB(255, 61, 127)
	bar.BorderSizePixel = 0
	corner(bar, 4)
	bar.Parent = barBack
	local claim = label(left, "점령한 벽 0 / 0", 14, Enum.Font.Gotham)
	claim.LayoutOrder = 4

	-- 오른쪽 위: 수배
	local right = panel(gui, "Heat")
	right.AnchorPoint = Vector2.new(1, 0)
	right.Position = UDim2.new(1, -16, 0, 56)
	local heatTitle = label(right, "수배", 13)
	heatTitle.LayoutOrder = 1
	local pipsRow = Instance.new("Frame")
	pipsRow.BackgroundTransparency = 1
	pipsRow.Size = UDim2.fromOffset(5 * 30, 32)
	pipsRow.LayoutOrder = 2
	pipsRow.Parent = right
	local pipLayout = Instance.new("UIListLayout")
	pipLayout.FillDirection = Enum.FillDirection.Horizontal
	pipLayout.Padding = UDim.new(0, 6)
	pipLayout.Parent = pipsRow
	local pips = {}
	for i = 1, 5 do
		local b = Instance.new("Frame")
		b.Size = UDim2.fromOffset(24, 32)
		b.BackgroundColor3 = Color3.fromRGB(60, 66, 100)
		b.ClipsDescendants = true
		corner(b, 6)
		local stroke = Instance.new("UIStroke")
		stroke.Color = CREAM
		stroke.Thickness = 1.5
		stroke.Parent = b
		local fill = Instance.new("Frame")
		fill.AnchorPoint = Vector2.new(0, 1)
		fill.Position = UDim2.fromScale(0, 1)
		fill.Size = UDim2.fromScale(1, 0)
		fill.BackgroundColor3 = RED
		fill.BorderSizePixel = 0
		fill.Parent = b
		b.Parent = pipsRow
		pips[i] = fill
	end
	local copState = label(right, "조용한 거리", 15)
	copState.LayoutOrder = 3

	-- 아래 가운데: 팔레트·굵기·부스트
	local dock = panel(gui, "Dock")
	dock.AnchorPoint = Vector2.new(0.5, 1)
	dock.Position = UDim2.new(0.5, 0, 1, -16)
	local palRow = Instance.new("Frame")
	palRow.BackgroundTransparency = 1
	palRow.Size = UDim2.fromOffset(#P.Palette * 36, 46)
	palRow.LayoutOrder = 1
	palRow.Parent = dock
	local palLayout = Instance.new("UIListLayout")
	palLayout.FillDirection = Enum.FillDirection.Horizontal
	palLayout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	palLayout.Padding = UDim.new(0, 6)
	palLayout.Parent = palRow
	local swatches = {}
	for i, c in P.Palette do
		local s = Instance.new("TextButton")
		s.Size = UDim2.fromOffset(30, 36)
		s.BackgroundColor3 = c
		s.Text = tostring(i)
		s.TextSize = 12
		s.Font = Enum.Font.GothamBold
		s.TextColor3 = if i == 7 or i == 2 then NAVY else CREAM
		s.AutoButtonColor = false
		corner(s, 6)
		local stroke = Instance.new("UIStroke")
		stroke.Color = CREAM
		stroke.Thickness = 0
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.Parent = s
		s.Activated:Connect(function()
			PaintClient.color = i
		end)
		s.Parent = palRow
		swatches[i] = s
	end
	local info = label(dock, "", 13, Enum.Font.Gotham)
	info.LayoutOrder = 2
	local boostBack = Instance.new("Frame")
	boostBack.Size = UDim2.fromOffset(#P.Palette * 36, 6)
	boostBack.BackgroundColor3 = Color3.fromRGB(70, 76, 110)
	boostBack.BorderSizePixel = 0
	boostBack.LayoutOrder = 3
	corner(boostBack, 3)
	boostBack.Parent = dock
	local boostFill = Instance.new("Frame")
	boostFill.Size = UDim2.fromScale(1, 1)
	boostFill.BackgroundColor3 = Color3.fromRGB(63, 214, 224)
	boostFill.BorderSizePixel = 0
	corner(boostFill, 3)
	boostFill.Parent = boostBack

	-- 안내 문구 (벽에 더 가까이!)
	local hint = label(gui, "", 20, Enum.Font.FredokaOne)
	hint.AnchorPoint = Vector2.new(0.5, 1)
	hint.Position = UDim2.new(0.5, 0, 1, -150)
	hint.TextXAlignment = Enum.TextXAlignment.Center
	hint.TextStrokeTransparency = 0.4

	-- 조작 안내
	local help = label(gui, "WASD 이동 · Shift 부스트 · Space 점프 · 클릭 칠하기 · 1-8/휠 색 · Q/E 굵기 · F 태그", 12, Enum.Font.Gotham)
	help.AnchorPoint = Vector2.new(1, 1)
	help.Position = UDim2.new(1, -16, 1, -12)
	help.TextTransparency = 0.25
	help.TextStrokeTransparency = 0.6
	help.Visible = UserInputService.KeyboardEnabled

	-- 조준점
	local cross = Instance.new("Frame")
	cross.Size = UDim2.fromOffset(26, 26)
	cross.AnchorPoint = Vector2.new(0.5, 0.5)
	cross.BackgroundTransparency = 1
	cross.Parent = gui
	local ring = Instance.new("UIStroke")
	ring.Thickness = 3
	ring.Parent = cross
	corner(cross, 13)
	local dot = Instance.new("Frame")
	dot.Size = UDim2.fromOffset(4, 4)
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.Position = UDim2.fromScale(0.5, 0.5)
	dot.BackgroundColor3 = CREAM
	corner(dot, 2)
	dot.Parent = cross
	if UserInputService.MouseEnabled then
		UserInputService.MouseIconEnabled = false
	end

	-- 알림
	local toasts = Instance.new("Frame")
	toasts.BackgroundTransparency = 1
	toasts.AnchorPoint = Vector2.new(0.5, 0)
	toasts.Position = UDim2.new(0.5, 0, 0, 60)
	toasts.Size = UDim2.fromOffset(400, 200)
	toasts.Parent = gui
	local tl = Instance.new("UIListLayout")
	tl.HorizontalAlignment = Enum.HorizontalAlignment.Center
	tl.Padding = UDim.new(0, 6)
	tl.Parent = toasts
	function Hud.Toast(text: string)
		local t = Instance.new("TextLabel")
		t.AutomaticSize = Enum.AutomaticSize.XY
		t.BackgroundColor3 = NAVY
		t.BackgroundTransparency = 0.1
		t.TextColor3 = CREAM
		t.Font = Enum.Font.FredokaOne
		t.TextSize = 20
		t.Text = text
		corner(t, 10)
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft = UDim.new(0, 12)
		pad.PaddingRight = UDim.new(0, 12)
		pad.PaddingTop = UDim.new(0, 6)
		pad.PaddingBottom = UDim.new(0, 6)
		pad.Parent = t
		t.Parent = toasts
		local items = {}
		for _, c in toasts:GetChildren() do
			if c:IsA("TextLabel") then
				table.insert(items, c)
			end
		end
		if #items > 3 then
			items[1]:Destroy()
		end
		task.delay(2.2, function()
			t:Destroy()
		end)
	end

	-- 체포 화면
	local busted = Instance.new("Frame")
	busted.Size = UDim2.fromScale(1, 1)
	busted.BackgroundColor3 = Color3.new(0, 0, 0)
	busted.BackgroundTransparency = 0.45
	busted.Visible = false
	busted.ZIndex = 10
	busted.Parent = gui
	local bTitle = label(busted, "체포!", 64, Enum.Font.FredokaOne)
	bTitle.AnchorPoint = Vector2.new(0.5, 0.5)
	bTitle.Position = UDim2.fromScale(0.5, 0.42)
	bTitle.TextColor3 = RED
	bTitle.TextStrokeTransparency = 0
	bTitle.ZIndex = 11
	local bText = label(busted, "", 22, Enum.Font.GothamBold)
	bText.AnchorPoint = Vector2.new(0.5, 0.5)
	bText.Position = UDim2.fromScale(0.5, 0.52)
	bText.ZIndex = 11
	function Hud.Busted(lost: number)
		bText.Text = if lost > 0 then ("벌금 −%s점"):format(tostring(lost)) else "첫 경고야. 다음엔 조심해!"
		busted.Visible = true
		task.delay(GameConfig.Cops.BustTime, function()
			busted.Visible = false
		end)
	end

	-- 왼쪽 아래: 미니맵 (북쪽이 위, 가운데가 나). 경찰은 상태별 색, 내가 점령한 벽은 분홍 점
	local MM = GameConfig.Minimap
	local mm = Instance.new("Frame")
	mm.Name = "Minimap"
	if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then
		-- 모바일은 왼쪽 아래가 조이스틱 자리라 점수판 아래로
		mm.AnchorPoint = Vector2.new(0, 0)
		mm.Position = UDim2.new(0, 16, 0, 200)
		mm.Size = UDim2.fromOffset(MM.Size * 0.7, MM.Size * 0.7)
	else
		mm.AnchorPoint = Vector2.new(0, 1)
		mm.Position = UDim2.new(0, 16, 1, -16)
	end
	if mm.Size.X.Offset == 0 then
		mm.Size = UDim2.fromOffset(MM.Size, MM.Size)
	end
	mm.BackgroundColor3 = NAVY
	mm.BackgroundTransparency = 0.2
	mm.ClipsDescendants = true
	corner(mm, MM.Size // 2)
	local mmStroke = Instance.new("UIStroke")
	mmStroke.Thickness = 2
	mmStroke.Color = CREAM
	mmStroke.Parent = mm
	mm.Parent = gui
	local north = label(mm, "N", 11)
	north.AnchorPoint = Vector2.new(0.5, 0)
	north.Position = UDim2.new(0.5, 0, 0, 3)
	north.TextTransparency = 0.3
	local me = label(mm, "▲", 16)
	me.AnchorPoint = Vector2.new(0.5, 0.5)
	me.Position = UDim2.fromScale(0.5, 0.5)
	me.TextColor3 = Color3.fromRGB(255, 210, 63)
	me.ZIndex = 3
	local dotPool = {}
	local function mmDot(i: number): Frame
		local d = dotPool[i]
		if not d then
			d = Instance.new("Frame")
			d.AnchorPoint = Vector2.new(0.5, 0.5)
			d.BorderSizePixel = 0
			corner(d, 4)
			d.Parent = mm
			dotPool[i] = d
		end
		d.Visible = true
		return d
	end
	local COP_COLOR = {
		patrol = Color3.fromRGB(255, 224, 102),
		["return"] = Color3.fromRGB(255, 224, 102),
		search = Color3.fromRGB(255, 154, 61),
		chase = Color3.fromRGB(255, 61, 90),
	}
	local function updateMinimap()
		local root = Skate.root
		for _, d in dotPool do
			d.Visible = false
		end
		if not (root and root.Parent) then
			return
		end
		local center = root.Position
		local half = math.max(20, mm.AbsoluteSize.X / 2)
		local scale = half / MM.Range
		local n = 0
		local function place(pos: Vector3, size: number, color: Color3, z: number)
			local dx, dz = (pos.X - center.X) * scale, (pos.Z - center.Z) * scale
			if dx * dx + dz * dz > (half - 4) ^ 2 then
				return
			end
			n += 1
			local d = mmDot(n)
			d.Size = UDim2.fromOffset(size, size)
			d.Position = UDim2.new(0.5, dx, 0.5, dz)
			d.BackgroundColor3 = color
			d.ZIndex = z
		end
		-- 내가 점령한 벽
		local myId = player.UserId
		local shown = 0
		for id, o in PaintClient.owners or {} do
			if o.uid == myId and shown < 60 then
				local p = PaintClient.WallPosition and PaintClient.WallPosition(id)
				if p then
					place(p, 5, P.Palette[o.color] or P.Palette[1], 1)
					shown += 1
				end
			end
		end
		-- 경찰
		local cops = Workspace:FindFirstChild("ParisCops")
		if cops then
			for _, cop in cops:GetChildren() do
				local r = cop:FindFirstChild("HumanoidRootPart")
				if r then
					local st = cop:GetAttribute("State") or "patrol"
					place(r.Position, if st == "chase" then 8 else 6, COP_COLOR[st] or COP_COLOR.patrol, 2)
				end
			end
		end
		me.Rotation = math.deg(-Skate.state.heading)
	end
	task.spawn(function()
		while gui.Parent do
			pcall(updateMinimap)
			task.wait(0.1)
		end
	end)

	local STATUS = {
		chase = "추격 중! 시야를 끊어",
		search = "수색 중… 숨어 있어",
		cooling = "수배 해제 중…",
		quiet = "조용한 거리",
	}
	local SIZE_NAMES = { "가늘게", "보통", "굵게" }
	local flash = 0

	RunService.RenderStepped:Connect(function(dt)
		local s = player:GetAttribute("Score") or 0
		score.Text = ("%s점"):format(tostring(s))
		local walls = player:GetAttribute("Walls") or 0
		local total = Workspace:GetAttribute("PaintWallCount") or 0
		claim.Text = ("점령한 벽 %d / %d"):format(walls, total)
		bar.Size = UDim2.fromScale(if total > 0 then math.clamp(walls / total, 0, 1) else 0, 1)

		local heat = player:GetAttribute("Heat") or 0
		local status = player:GetAttribute("CopState") or "quiet"
		flash += dt
		for i = 1, 5 do
			pips[i].Size = UDim2.fromScale(1, math.clamp(heat - (i - 1), 0, 1))
			pips[i].BackgroundColor3 = if status == "chase" and flash % 0.35 < 0.175 then Color3.fromRGB(63, 214, 224) else RED
		end
		copState.Text = STATUS[status] or STATUS.quiet

		for i, sw in swatches do
			local on = i == PaintClient.color
			sw.Size = if on then UDim2.fromOffset(30, 44) else UDim2.fromOffset(30, 36)
			local stroke = sw:FindFirstChildOfClass("UIStroke")
			if stroke then
				stroke.Thickness = if on then 3 else 0
			end
		end
		info.Text = ("굵기 %s (Q/E) · 부스트"):format(SIZE_NAMES[PaintClient.size] or "")
		boostFill.Size = UDim2.fromScale(Skate.state.boost, 1)
		boostFill.BackgroundColor3 = if Skate.boosting then Color3.fromRGB(255, 210, 63) else Color3.fromRGB(63, 214, 224)

		hint.Text = PaintClient.hint
		local aim = PaintClient.aim
		local pos = if UserInputService.MouseEnabled then UserInputService:GetMouseLocation() else Workspace.CurrentCamera.ViewportSize / 2
		cross.Position = UDim2.fromOffset(pos.X, pos.Y)
		ring.Color = if aim and aim.inRange then P.Palette[PaintClient.color] elseif aim then RED else CREAM
		ring.Transparency = if aim then 0 else 0.4
	end)
end

return Hud
