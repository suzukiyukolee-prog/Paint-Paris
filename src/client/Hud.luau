--[[
	HUD (브랜드: 카툰 스티커) — 점수·좋아요·스타일, 수배 별, 기술 콤보·균형·특수기 게이지,
	알림, +점수 팝업, 사이렌 테두리, BUSTED, 시작 화면
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Hud = {}

function Hud.Start(GameConfig, Skate, SprayClient, MapInfo, UiKit)
	local C = UiKit.C
	local player = Players.LocalPlayer
	local camera = Workspace.CurrentCamera
	local mobile = UiKit.isMobile()
	local gui = UiKit.screen("ParisHud", 3)

	------------------------------------------------------------ 왼쪽 위: 점수판
	local board, boardHolder = UiKit.sticker(gui, "Score", C.cream, -2)
	boardHolder.Position = UDim2.fromOffset(18, 18)
	boardHolder.Size = UDim2.fromOffset(250, 118)
	UiKit.pad(board, 10)
	local scoreText = UiKit.label(board, "0", 40, UiKit.TITLE, C.pink)
	UiKit.textStroke(scoreText, 3)
	UiKit.leadIcon(scoreText, "ic_star", 30, C.yellow)
	local scoreUnit = UiKit.label(board, "점", 18, UiKit.BODY, C.navy)
	scoreUnit.AnchorPoint = Vector2.new(1, 0)
	scoreUnit.Position = UDim2.new(1, 0, 0, 14)
	local likesText = UiKit.label(board, "♥ 0", 20, UiKit.BODY, C.pink)
	likesText.Position = UDim2.fromOffset(0, 50)
	local likePrefix = if UiKit.leadIcon(likesText, "ic_like", 20) then "" else "♥ "
	local styleText = UiKit.label(board, "🛹 0", 20, UiKit.BODY, C.navy)
	styleText.Position = UDim2.fromOffset(110, 50)
	local stylePrefix = if UiKit.leadIcon(styleText, "ic_trick", 20) then "" else "🛹 "
	-- 수배 표시 (ic_heat 경찰 모자, 없으면 ★)
	local stars = {}
	local starImgs = {}
	for i = 1, 5 do
		local s = UiKit.label(board, "★", 22, UiKit.TITLE, C.navy)
		s.Position = UDim2.fromOffset((i - 1) * 26, 74)
		s.TextTransparency = 0.75
		stars[i] = s
		starImgs[i] = UiKit.glyph(s, "ic_heat", C.navy, 1, 24)
	end
	local status = UiKit.label(board, "", 13, UiKit.BODY, C.navy)
	status.Position = UDim2.fromOffset(136, 80)
	if mobile then
		local sc = Instance.new("UIScale")
		sc.Scale = 0.72
		sc.Parent = boardHolder
	end

	-- +점수 팝업
	local function popScore(delta: number)
		local t = UiKit.label(gui, "+" .. UiKit.comma(delta), 30, UiKit.TITLE, C.yellow)
		t.Position = UDim2.fromOffset(160 + math.random(-20, 20), 40)
		t.Rotation = math.random(-8, 8)
		UiKit.textStroke(t, 3)
		UiKit.pop(t, 0.3)
		UiKit.tween(t, 1.1, { Position = t.Position - UDim2.fromOffset(0, 50), TextTransparency = 1 })
		task.delay(1.2, t.Destroy, t)
	end

	local shown = player:GetAttribute("Score") or 0
	local lastScore = shown
	player:GetAttributeChangedSignal("Score"):Connect(function()
		local s = player:GetAttribute("Score") or 0
		if s > lastScore then
			popScore(s - lastScore)
			UiKit.pop(boardHolder, 0.92)
		end
		lastScore = s
	end)

	------------------------------------------------------------ 알림 (스티커가 톡 튀어나옴)
	local toasts = Instance.new("Frame")
	toasts.BackgroundTransparency = 1
	toasts.AnchorPoint = Vector2.new(0.5, 0)
	toasts.Position = UDim2.new(0.5, 0, 0, 190)
	toasts.Size = UDim2.fromOffset(520, 220)
	toasts.Parent = gui
	UiKit.list(toasts, false, 8, Enum.HorizontalAlignment.Center).VerticalAlignment = Enum.VerticalAlignment.Top
	local toastN = 0
	function Hud.Toast(text: string)
		toastN += 1
		local holder = Instance.new("Frame")
		holder.BackgroundTransparency = 1
		holder.AutomaticSize = Enum.AutomaticSize.XY
		holder.LayoutOrder = toastN
		holder.Parent = toasts
		local t = UiKit.label(holder, text, 20, UiKit.BODY, C.navy)
		t.BackgroundTransparency = 0
		t.BackgroundColor3 = if string.find(text, "♥") then C.pink elseif toastN % 2 == 0 then C.yellow else C.cream
		t.Rotation = (toastN % 3 - 1) * 1.5
		UiKit.corner(t, 12)
		UiKit.stroke(t, 3)
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft = UDim.new(0, 14)
		pad.PaddingRight = UDim.new(0, 14)
		pad.PaddingTop = UDim.new(0, 6)
		pad.PaddingBottom = UDim.new(0, 6)
		pad.Parent = t
		UiKit.pop(t, 0.5)
		local items = {}
		for _, c in toasts:GetChildren() do
			if c:IsA("Frame") then
				table.insert(items, c)
			end
		end
		table.sort(items, function(a, b)
			return a.LayoutOrder < b.LayoutOrder
		end)
		while #items > 3 do
			table.remove(items, 1):Destroy()
		end
		task.delay(2.6, function()
			if holder.Parent then
				UiKit.tween(t, 0.25, { TextTransparency = 1, BackgroundTransparency = 1 })
				task.delay(0.26, holder.Destroy, holder)
			end
		end)
	end
	SprayClient.toast = Hud.Toast

	------------------------------------------------------------ 기술 콤보 (화면 위 가운데)
	local combo = Instance.new("Frame")
	combo.BackgroundTransparency = 1
	combo.AnchorPoint = Vector2.new(0.5, 0)
	combo.Position = UDim2.new(0.5, 0, 0, 120)
	combo.Size = UDim2.fromOffset(700, 90)
	combo.Parent = gui
	local comboPts = UiKit.label(combo, "", 38, UiKit.TITLE, C.yellow)
	comboPts.AnchorPoint = Vector2.new(0.5, 0)
	comboPts.Position = UDim2.fromScale(0.5, 0)
	UiKit.textStroke(comboPts, 3)
	local comboNames = UiKit.label(combo, "", 18, UiKit.BODY, C.cream)
	comboNames.AnchorPoint = Vector2.new(0.5, 0)
	comboNames.Position = UDim2.new(0.5, 0, 0, 44)
	comboNames.TextWrapped = true
	UiKit.textStroke(comboNames, 2.5)
	local lastComboPts = 0

	-- 확정 / 넘어짐 표시
	local function bigWord(text: string, color: Color3, size: number?)
		local t = UiKit.label(gui, text, size or 46, UiKit.TITLE, color)
		t.AnchorPoint = Vector2.new(0.5, 0.5)
		t.Position = UDim2.fromScale(0.5, 0.34)
		t.Rotation = math.random(-6, 6)
		UiKit.textStroke(t, 4)
		UiKit.pop(t, 0.3)
		task.delay(0.9, function()
			UiKit.tween(t, 0.4, { TextTransparency = 1, Position = UDim2.fromScale(0.5, 0.29) })
		end)
		task.delay(1.4, t.Destroy, t)
	end
	Skate.onBank = function(points: number, names: string)
		if points <= 0 then
			bigWord(names, C.pink, 34)
			return
		end
		bigWord("+" .. UiKit.comma(points), C.yellow)
	end
	Skate.onBail = function()
		bigWord("BAIL!", C.red)
	end

	-- 균형 막대 (그라인드·매뉴얼)
	local balance = Instance.new("Frame")
	balance.AnchorPoint = Vector2.new(0.5, 0.5)
	balance.Position = UDim2.fromScale(0.5, 0.62)
	balance.Size = UDim2.fromOffset(240, 18)
	balance.BackgroundColor3 = C.cream
	balance.Parent = gui
	UiKit.round(balance)
	UiKit.stroke(balance, 3)
	local safe = Instance.new("Frame")
	safe.AnchorPoint = Vector2.new(0.5, 0)
	safe.Position = UDim2.fromScale(0.5, 0)
	safe.Size = UDim2.fromScale(0.5, 1)
	safe.BackgroundColor3 = C.green
	safe.Parent = balance
	UiKit.round(safe)
	local needle = Instance.new("Frame")
	needle.AnchorPoint = Vector2.new(0.5, 0.5)
	needle.Size = UDim2.fromOffset(8, 28)
	needle.BackgroundColor3 = C.pink
	needle.Parent = balance
	UiKit.corner(needle, 4)
	UiKit.stroke(needle, 2)
	local balanceHint = UiKit.label(balance, "A/D 균형", 13, UiKit.BODY, C.cream)
	balanceHint.AnchorPoint = Vector2.new(0.5, 0)
	balanceHint.Position = UDim2.new(0.5, 0, 1, 6)
	UiKit.textStroke(balanceHint, 2)

	-- 오리 힘 (Space 누르는 동안)
	local charge = Instance.new("Frame")
	charge.AnchorPoint = Vector2.new(0.5, 0.5)
	charge.Position = UDim2.fromScale(0.5, 0.68)
	charge.Size = UDim2.fromOffset(120, 10)
	charge.BackgroundColor3 = C.navy
	charge.Parent = gui
	UiKit.round(charge)
	local chargeFill = Instance.new("Frame")
	chargeFill.Size = UDim2.fromScale(0, 1)
	chargeFill.BackgroundColor3 = C.cyan
	chargeFill.Parent = charge
	UiKit.round(chargeFill)

	-- 특수기 게이지 (왼쪽 아래)
	local special, specialHolder = UiKit.sticker(gui, "Special", C.cream, 0)
	specialHolder.AnchorPoint = Vector2.new(0, 1)
	specialHolder.Position = UDim2.new(0, 18, 1, -96)
	specialHolder.Size = UDim2.fromOffset(190, 40)
	UiKit.pad(special, 6)
	local spTitle = UiKit.label(special, "SPECIAL", 14, UiKit.TITLE, C.navy)
	spTitle.Position = UDim2.fromOffset(2, 0)
	local spIcon = UiKit.image(specialHolder, "ic_boost", UDim2.fromOffset(30, 30), C.violet)
	if spIcon then
		spIcon.AnchorPoint = Vector2.new(0.5, 0.5)
		spIcon.Position = UDim2.fromScale(0, 0.1)
		spIcon.Rotation = -10
		spIcon.ZIndex = 3
	end
	local spBar = Instance.new("Frame")
	spBar.Position = UDim2.fromOffset(78, 4)
	spBar.Size = UDim2.new(1, -80, 0, 16)
	spBar.BackgroundColor3 = C.white
	spBar.Parent = special
	UiKit.round(spBar)
	UiKit.stroke(spBar, 2)
	local spFill = Instance.new("Frame")
	spFill.Size = UDim2.fromScale(0, 1)
	spFill.BackgroundColor3 = C.violet
	spFill.Parent = spBar
	UiKit.round(spFill)
	if mobile then
		specialHolder.Position = UDim2.new(0, 10, 1, -200)
	end

	------------------------------------------------------------ 사이렌 테두리 (추격 중)
	local vignette = Instance.new("Frame")
	vignette.Size = UDim2.fromScale(1, 1)
	vignette.BackgroundTransparency = 1
	vignette.Parent = gui
	local edges = {}
	for i, spec in { { 0, 0, 1, 0.08, 90 }, { 0, 0.92, 1, 0.08, -90 }, { 0, 0, 0.06, 1, 0 }, { 0.94, 0, 0.06, 1, 180 } } do
		local e = Instance.new("Frame")
		e.Position = UDim2.fromScale(spec[1], spec[2])
		e.Size = UDim2.fromScale(spec[3], spec[4])
		e.BorderSizePixel = 0
		e.BackgroundColor3 = C.red
		e.Parent = vignette
		local g = Instance.new("UIGradient")
		g.Rotation = spec[5]
		g.Transparency = NumberSequence.new(0.35, 1)
		g.Parent = e
		edges[i] = e
	end

	------------------------------------------------------------ BUSTED
	local busted = Instance.new("Frame")
	busted.Size = UDim2.fromScale(1, 1)
	busted.BackgroundColor3 = C.navy
	busted.BackgroundTransparency = 0.35
	busted.Visible = false
	busted.ZIndex = 20
	busted.Parent = gui
	local bFace, bHolder = UiKit.sticker(busted, "Card", C.yellow, -7)
	bHolder.AnchorPoint = Vector2.new(0.5, 0.5)
	bHolder.Position = UDim2.fromScale(0.5, 0.45)
	bHolder.Size = UDim2.fromOffset(420, 170)
	bHolder.ZIndex = 21
	local bTitle = UiKit.label(bFace, "BUSTED!", 72, UiKit.TITLE, C.red)
	bTitle.AnchorPoint = Vector2.new(0.5, 0)
	bTitle.Position = UDim2.new(0.5, 0, 0, 8)
	UiKit.textStroke(bTitle, 4)
	local bText = UiKit.label(bFace, "", 22, UiKit.BODY, C.navy)
	bText.AnchorPoint = Vector2.new(0.5, 0)
	bText.Position = UDim2.new(0.5, 0, 0, 104)
	local bMascot = UiKit.mascot(busted, "startled", 190)
	if bMascot then
		bMascot.AnchorPoint = Vector2.new(0, 0.5)
		bMascot.Position = UDim2.new(0.5, 200, 0.45, 0)
		bMascot.ZIndex = 22
	end
	function Hud.Busted(lost: number)
		bText.Text = if lost > 0 then ("체포! 벌금 −%s점"):format(UiKit.comma(lost)) else "체포! 첫 경고야, 다음엔 조심해"
		busted.Visible = true
		UiKit.pop(bHolder, 0.3)
		task.delay(GameConfig.Cops.BustTime, function()
			busted.Visible = false
		end)
	end

	------------------------------------------------------------ 도움말 (H)
	local helpLines = {
		"WASD 이동 · Shift 부스트 · Space 꾹 → 떼면 오리 · 공중 A/D 회전 · Z X C V 플립 · Shift 그랩 · Ctrl 매뉴얼",
		"좌클릭 스프레이 · T/우클릭 정밀 모드 · Q/E 노즐 · 1-8 색 · P 내 색 · [ ] 번짐 · - = 농도 · Backspace 되돌리기",
		"L 좋아요 · F 태그 · M 지도 · G 지하철 · H 도움말 숨기기",
	}
	local help = UiKit.label(gui, table.concat(helpLines, "\n"), 13, UiKit.BODY, C.cream)
	help.AnchorPoint = Vector2.new(0, 1)
	help.Position = UDim2.new(0, 18, 1, -150)
	help.TextXAlignment = Enum.TextXAlignment.Left
	UiKit.textStroke(help, 2)
	help.Visible = not mobile
	local helpMascot = UiKit.image(help, "mascot_tip", UDim2.fromOffset(84, 84))
	if helpMascot then
		helpMascot.AnchorPoint = Vector2.new(0, 1)
		helpMascot.Position = UDim2.new(0, 0, 0, -4)
	end
	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and input.KeyCode == Enum.KeyCode.H then
			help.Visible = not help.Visible
		end
	end)

	------------------------------------------------------------ 시작 화면
	local start = Instance.new("Frame")
	start.Size = UDim2.fromScale(1, 1)
	start.BackgroundTransparency = 1
	start.ZIndex = 30
	start.Parent = gui
	local shade = Instance.new("Frame")
	shade.Size = UDim2.fromScale(1, 1)
	shade.BackgroundColor3 = C.navy
	shade.BackgroundTransparency = 0.45
	shade.Parent = start
	local sg = Instance.new("UIGradient")
	sg.Rotation = 90
	sg.Transparency = NumberSequence.new(0.6, 0)
	sg.Parent = shade
	local logo: GuiObject
	local logoImg = UiKit.image(start, "logo", UDim2.fromOffset(if mobile then 340 else 620, if mobile then 170 else 310))
	if logoImg then
		logo = logoImg
		logo.Position = UDim2.fromScale(0.5, 0.2)
	else
		local logoText = UiKit.label(start, "PAINT PARIS", if mobile then 64 else 104, UiKit.TITLE, C.pink)
		logoText.Rotation = -4
		UiKit.textStroke(logoText, 7)
		logo = logoText
		logo.Position = UDim2.fromScale(0.5, 0.24)
	end
	logo.AnchorPoint = Vector2.new(0.5, 0.5)
	local startMascot = UiKit.mascot(start, "wave", if mobile then 150 else 260)
	if startMascot then
		startMascot.AnchorPoint = Vector2.new(0, 1)
		startMascot.Position = UDim2.new(0, 24, 1, -10)
		task.delay(0.5, UiKit.pop, startMascot, 0.4)
	end
	local sub = UiKit.label(start, "파리 거리에 그리고, 타고, 사랑받아라", if mobile then 18 else 26, UiKit.BODY, C.cream)
	sub.AnchorPoint = Vector2.new(0.5, 0.5)
	sub.Position = UDim2.fromScale(0.5, 0.36)
	UiKit.textStroke(sub, 3)
	local cards = Instance.new("Frame")
	cards.BackgroundTransparency = 1
	cards.AnchorPoint = Vector2.new(0.5, 0.5)
	cards.Position = UDim2.fromScale(0.5, 0.56)
	cards.Size = UDim2.fromOffset(if mobile then 560 else 900, 170)
	cards.Parent = start
	UiKit.list(cards, true, 18, Enum.HorizontalAlignment.Center)
	local cardSpec = {
		{ "🎨 그리기", "벽 어디든 스프레이로 그림을 그려.\n가는 선부터 큰 면까지, T 로 정밀 모드", C.yellow, "ic_spray" },
		{ "♥ 좋아요", "지나가는 사람들이 내 그림에 좋아요를 누르면\n큰 점수! 남의 그림엔 L 로 좋아요", C.pink, "ic_like" },
		{ "🛹 스케이트", "오리·플립·그라인드·매뉴얼을 이어서\n콤보를 쌓고 착지해서 점수 확정", C.cyan, "ic_trick" },
		{ "🚨 경찰", "보이는 데서 그리면 수배! 시야를 끊고\n따돌리면 보너스, 잡히면 벌금", C.orange, "ic_heat" },
	}
	for i, spec in cardSpec do
		local face, h = UiKit.sticker(cards, "Card" .. i, spec[3], (i % 2 == 0) and 2 or -2)
		h.Size = UDim2.fromOffset(if mobile then 128 else 205, if mobile then 150 else 160)
		h.LayoutOrder = i
		UiKit.pad(face, 10)
		local t = UiKit.label(face, spec[1], if mobile then 18 else 24, UiKit.BODY, C.navy)
		t.Position = UDim2.fromOffset(0, 0)
		if UiKit.leadIcon(t, spec[4], if mobile then 18 else 24) then
			t.Text = string.match(spec[1], "%s(.+)$") or spec[1] -- 앞 이모지 지움
		end
		local d = UiKit.label(face, spec[2], if mobile then 11 else 14, UiKit.BODY, C.navy)
		d.AutomaticSize = Enum.AutomaticSize.Y
		d.Size = UDim2.fromScale(1, 0)
		d.TextWrapped = true
		d.TextXAlignment = Enum.TextXAlignment.Left
		d.Position = UDim2.fromOffset(0, 36)
		task.delay(0.1 * i, UiKit.pop, h, 0.4)
	end
	local go = UiKit.button(start, "시작하기", C.yellow, nil)
	go.AnchorPoint = Vector2.new(0.5, 0.5)
	go.Position = UDim2.fromScale(0.5, 0.8)
	go.Size = UDim2.fromOffset(260, 70)
	go.Font = UiKit.TITLE
	go.TextSize = 36
	local goStroke = go:FindFirstChildOfClass("UIStroke")
	if goStroke then
		goStroke.Thickness = 4
	end
	local tip = UiKit.label(start, if mobile then "" else "Enter / Space 로도 시작", 14, UiKit.BODY, C.cream)
	tip.AnchorPoint = Vector2.new(0.5, 0)
	tip.Position = UDim2.new(0.5, 0, 0.8, 44)
	UiKit.textStroke(tip, 2)

	-- 시작 화면 뒤 카메라: 노트르담 앞 광장 주변을 천천히 돎
	local orbitCenter = Vector3.new(0, 30, 300)
	for _, sp in MapInfo.spots or {} do
		if sp.id == "parvis_notre_dame" then
			orbitCenter = Vector3.new(sp.x + 120, 40, sp.z)
		end
	end
	local orbitT = 0
	Skate.cameraOverride = function(dt: number): CFrame
		orbitT += dt * 0.06
		local pos = orbitCenter + Vector3.new(math.cos(orbitT) * 260, 70, math.sin(orbitT) * 260)
		camera.FieldOfView = 60
		return CFrame.lookAt(pos, orbitCenter)
	end
	local started = false
	local function begin()
		if started then
			return
		end
		started = true
		Skate.cameraOverride = nil
		Skate.enabled = true
		UiKit.tween(shade, 0.3, { BackgroundTransparency = 1 })
		UiKit.tween(logo, 0.3, { [if logo:IsA("ImageLabel") then "ImageTransparency" else "TextTransparency"] = 1, Position = UDim2.fromScale(0.5, 0.1) })
		task.delay(0.32, function()
			start.Visible = false
		end)
		Hud.Toast("파리에 온 걸 환영해! 벽을 찾아 첫 그림을 그려 봐 🎨")
	end
	go.Activated:Connect(begin)
	UserInputService.InputBegan:Connect(function(input)
		if not started and (input.KeyCode == Enum.KeyCode.Return or input.KeyCode == Enum.KeyCode.Space) then
			begin()
		end
	end)

	------------------------------------------------------------ 매 프레임
	local STATUS = {
		chase = "🚨 추격 중!",
		search = "👀 수색 중…",
		cooling = "수배 해제 중",
		quiet = "",
	}
	local t = 0
	RunService.RenderStepped:Connect(function(dt)
		t += dt
		local hudOn = Skate.enabled
		boardHolder.Visible = hudOn
		specialHolder.Visible = hudOn
		combo.Visible = hudOn

		-- 점수 올라가는 효과
		local target = player:GetAttribute("Score") or 0
		shown += (target - shown) * math.min(1, dt * 8)
		if math.abs(target - shown) < 1 then
			shown = target
		end
		scoreText.Text = UiKit.comma(shown)
		likesText.Text = likePrefix .. UiKit.comma(player:GetAttribute("Likes") or 0)
		styleText.Text = stylePrefix .. UiKit.comma(player:GetAttribute("Style") or 0)

		local heat = player:GetAttribute("Heat") or 0
		local st = player:GetAttribute("CopState") or "quiet"
		local blink = st == "chase" and t % 0.4 < 0.2
		for i = 1, 5 do
			local on = heat >= i - 0.5
			local col = if on then (if blink then C.cyan else C.red) else C.navy
			local img = starImgs[i]
			if img then
				img.ImageTransparency = if on then 0 else 0.75
				img.ImageColor3 = col
			else
				stars[i].TextTransparency = if on then 0 else 0.75
				stars[i].TextColor3 = col
			end
		end
		status.Text = STATUS[st] or ""
		local siren = st == "chase" and hudOn
		for i, e in edges do
			e.Visible = siren
			if siren then
				local phase = (t * 2.5) % 1 < 0.5
				e.BackgroundColor3 = if (i % 2 == 0) == phase then C.red else Color3.fromRGB(60, 90, 255)
			end
		end

		-- 콤보
		local pts = Skate.comboPoints
		if Skate.combo and pts > 0 then
			comboPts.Text = UiKit.comma(pts) .. (if os.clock() < Skate.specialUntil then "  ×2" else "")
			comboNames.Text = Skate.comboText
			if pts ~= lastComboPts then
				UiKit.pop(comboPts, 0.85)
			end
		else
			comboPts.Text = ""
			comboNames.Text = ""
		end
		lastComboPts = pts
		local balancing = Skate.mode == "grind" or Skate.mode == "manual"
		balance.Visible = balancing and hudOn
		if balancing then
			needle.Position = UDim2.fromScale(0.5 + math.clamp(Skate.balance, -1, 1) * 0.5, 0.5)
			needle.BackgroundColor3 = if math.abs(Skate.balance) > 0.5 then C.red else C.pink
		end
		charge.Visible = hudOn and Skate.charge > 0.02
		chargeFill.Size = UDim2.fromScale(Skate.charge, 1)
		local specialOn = os.clock() < Skate.specialUntil
		spFill.Size = UDim2.fromScale(if specialOn then (Skate.specialUntil - os.clock()) / GameConfig.Tricks.SpecialTime else Skate.special, 1)
		spFill.BackgroundColor3 = if specialOn then (if t % 0.3 < 0.15 then C.pink else C.yellow) else C.violet
	end)
end

return Hud
