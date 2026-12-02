--[[
	스프레이 도구 화면: 색(팔레트 8 + 내 색), 색 고르기(P), 노즐, 번짐, 농도, 되돌리기, 정밀 모드,
	바라보는 작품 카드(작가·좋아요 수·L 좋아요), 안내 문구
]]
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local SprayTools = {}

function SprayTools.Start(GameConfig, BrushMath, SprayClient, Skate, UiKit)
	local P = GameConfig.Paint
	local C = UiKit.C
	local gui = UiKit.screen("ParisSprayTools", 5)
	local mobile = UiKit.isMobile()

	------------------------------------------------------------ 아래 도구 막대
	local bar, holder = UiKit.sticker(gui, "Toolbar", C.cream, 0)
	holder.AnchorPoint = Vector2.new(0.5, 1)
	holder.Position = UDim2.new(0.5, 0, 1, -14)
	holder.Size = UDim2.fromOffset(950, 64)
	if mobile then
		local s = Instance.new("UIScale")
		s.Scale = 0.7
		s.Parent = holder
		holder.Position = UDim2.new(0.5, -60, 1, -8)
	end
	UiKit.pad(bar, 8)
	UiKit.list(bar, true, 8, Enum.HorizontalAlignment.Center)

	local function sep(order: number)
		local f = Instance.new("Frame")
		f.Size = UDim2.fromOffset(3, 40)
		f.BackgroundColor3 = C.navy
		f.BackgroundTransparency = 0.6
		f.BorderSizePixel = 0
		f.LayoutOrder = order
		f.Parent = bar
	end

	-- 정밀 모드 버튼
	local precBtn = UiKit.button(bar, "정밀", C.cyan, function()
		SprayClient.TogglePrecision()
	end)
	precBtn.Size = UDim2.fromOffset(62, 44)
	precBtn.LayoutOrder = 1
	local precIcon = UiKit.glyph(precBtn, "ic_precision", C.navy, 0.75)
	sep(2)

	-- 색
	local swatches = {}
	local function swatch(i: number, color: Color3)
		local b = Instance.new("TextButton")
		b.Text = ""
		b.AutoButtonColor = false
		b.Size = UDim2.fromOffset(34, 34)
		b.BackgroundColor3 = color
		b.LayoutOrder = 10 + i
		b.Parent = bar
		UiKit.round(b)
		local st = UiKit.stroke(b, 3)
		local key = UiKit.label(b, if i == 9 then "+" else tostring(i), 12, UiKit.BODY, C.navy)
		key.AnchorPoint = Vector2.new(1, 1)
		key.Position = UDim2.new(1, 4, 1, 4)
		UiKit.textStroke(key, 2, C.cream)
		b.Activated:Connect(function()
			if i == 9 and SprayClient.colorIndex == 9 then
				SprayTools.TogglePicker()
			end
			SprayClient.colorIndex = i
		end)
		swatches[i] = { button = b, stroke = st }
	end
	for i, c in P.Palette do
		swatch(i, c)
	end
	swatch(9, SprayClient.custom)
	sep(30)

	-- 노즐 (점 크기로 표시)
	local nozzles = {}
	for i, nz in BrushMath.Nozzles do
		local b = Instance.new("TextButton")
		b.Text = ""
		b.Size = UDim2.fromOffset(36, 36)
		b.BackgroundColor3 = C.white
		b.LayoutOrder = 40 + i
		b.Parent = bar
		UiKit.corner(b, 10)
		local st = UiKit.stroke(b, 2)
		local d = Instance.new("Frame")
		d.AnchorPoint = Vector2.new(0.5, 0.5)
		d.Position = UDim2.fromScale(0.5, 0.5)
		local px = ({ 4, 9, 16, 26 })[i]
		d.Size = UDim2.fromOffset(px, px)
		d.BackgroundColor3 = C.navy
		d.Parent = b
		UiKit.round(d)
		-- 노즐 아이콘이 있으면 점 대신 아이콘 (지금 색으로 칠함)
		local icon = UiKit.glyph(b, "ic_nozzle_" .. nz.id, C.navy, 0.8)
		if icon then
			d.Visible = false
		end
		b.Activated:Connect(function()
			SprayClient.SetNozzle(i)
		end)
		nozzles[i] = { button = b, stroke = st, dot = d, icon = icon, name = nz.name }
	end
	sep(50)

	-- 번짐·농도 (− 값 +)
	local function stepper(order: number, title: string, iconId: string, get: () -> number, set: (number) -> ())
		local f = Instance.new("Frame")
		f.BackgroundTransparency = 1
		f.Size = UDim2.fromOffset(92, 48)
		f.LayoutOrder = order
		f.Parent = bar
		local t = UiKit.label(f, title, 12, UiKit.BODY, C.navy)
		t.Position = UDim2.fromOffset(0, -2)
		UiKit.leadIcon(t, iconId, 14)
		local minus = UiKit.button(f, "−", C.yellow, function()
			set(get() - 0.1)
		end)
		minus.Size = UDim2.fromOffset(24, 24)
		minus.Position = UDim2.fromOffset(0, 20)
		local value = UiKit.label(f, "", 15, UiKit.BODY, C.navy)
		value.AutomaticSize = Enum.AutomaticSize.None
		value.Size = UDim2.fromOffset(40, 24)
		value.Position = UDim2.fromOffset(26, 20)
		local plus = UiKit.button(f, "+", C.yellow, function()
			set(get() + 0.1)
		end)
		plus.Size = UDim2.fromOffset(24, 24)
		plus.Position = UDim2.fromOffset(68, 20)
		return value
	end
	local spreadValue = stepper(60, "번짐 [ ]", "ic_distance", function()
		return SprayClient.spread
	end, function(v)
		SprayClient.spread = math.clamp(v, 0, 1)
	end)
	local opacityValue = stepper(61, "농도 - =", "ic_opacity", function()
		return SprayClient.opacity
	end, function(v)
		SprayClient.opacity = math.clamp(v, 0.1, 1)
	end)
	sep(70)
	local undo = UiKit.button(bar, "↶", C.orange, function()
		SprayClient.Undo()
	end)
	undo.Size = UDim2.fromOffset(44, 44)
	undo.TextSize = 24
	undo.LayoutOrder = 71
	UiKit.glyph(undo, "ic_undo", C.navy, 0.7)

	------------------------------------------------------------ 색 고르기 (채도·명도 네모 + 색상 막대)
	local picker, pickerHolder = UiKit.sticker(gui, "Picker", C.cream, -2)
	pickerHolder.AnchorPoint = Vector2.new(0.5, 1)
	pickerHolder.Position = UDim2.new(0.5, 120, 1, -96)
	pickerHolder.Size = UDim2.fromOffset(276, 236)
	pickerHolder.Visible = false
	UiKit.pad(picker, 12)
	local title = UiKit.label(picker, "내 색 만들기", 18, UiKit.BODY, C.navy)
	title.Position = UDim2.fromOffset(0, -2)
	UiKit.leadIcon(title, "ic_color", 18)
	local h, s, v = SprayClient.custom:ToHSV()
	local sv = Instance.new("TextButton")
	sv.Text = ""
	sv.AutoButtonColor = false
	sv.Size = UDim2.fromOffset(180, 170)
	sv.Position = UDim2.fromOffset(0, 26)
	sv.BackgroundColor3 = C.white
	sv.Parent = picker
	UiKit.corner(sv, 8)
	local svGrad = Instance.new("UIGradient")
	svGrad.Parent = sv
	local dark = Instance.new("Frame")
	dark.Size = UDim2.fromScale(1, 1)
	dark.BackgroundColor3 = Color3.new(0, 0, 0)
	dark.BorderSizePixel = 0
	dark.Parent = sv
	UiKit.corner(dark, 8)
	local darkGrad = Instance.new("UIGradient")
	darkGrad.Rotation = 90
	darkGrad.Transparency = NumberSequence.new(1, 0)
	darkGrad.Parent = dark
	UiKit.stroke(sv, 3)
	local svKnob = Instance.new("Frame")
	svKnob.AnchorPoint = Vector2.new(0.5, 0.5)
	svKnob.Size = UDim2.fromOffset(14, 14)
	svKnob.BackgroundTransparency = 1
	svKnob.ZIndex = 3
	svKnob.Parent = sv
	UiKit.round(svKnob)
	UiKit.stroke(svKnob, 3, C.white)
	local hue = Instance.new("TextButton")
	hue.Text = ""
	hue.AutoButtonColor = false
	hue.Size = UDim2.fromOffset(28, 170)
	hue.Position = UDim2.fromOffset(190, 26)
	hue.BackgroundColor3 = C.white
	hue.Parent = picker
	UiKit.corner(hue, 8)
	UiKit.stroke(hue, 3)
	local hueGrad = Instance.new("UIGradient")
	hueGrad.Rotation = 90
	local kps = {}
	for i = 0, 6 do
		table.insert(kps, ColorSequenceKeypoint.new(i / 6, Color3.fromHSV(i / 6 % 1, 1, 1)))
	end
	hueGrad.Color = ColorSequence.new(kps)
	hueGrad.Parent = hue
	local hueKnob = Instance.new("Frame")
	hueKnob.AnchorPoint = Vector2.new(0.5, 0.5)
	hueKnob.Size = UDim2.new(1, 8, 0, 6)
	hueKnob.Position = UDim2.fromScale(0.5, 0)
	hueKnob.BackgroundColor3 = C.white
	hueKnob.Parent = hue
	UiKit.stroke(hueKnob, 2)
	local preview = Instance.new("Frame")
	preview.Size = UDim2.fromOffset(28, 28)
	preview.Position = UDim2.fromOffset(226, 26)
	preview.Parent = picker
	UiKit.round(preview)
	UiKit.stroke(preview, 3)

	local function applyHSV()
		SprayClient.custom = Color3.fromHSV(h, s, v)
		SprayClient.colorIndex = 9
		svGrad.Color = ColorSequence.new(C.white, Color3.fromHSV(h, 1, 1))
		svKnob.Position = UDim2.fromScale(s, 1 - v)
		hueKnob.Position = UDim2.fromScale(0.5, h)
		preview.BackgroundColor3 = SprayClient.custom
		swatches[9].button.BackgroundColor3 = SprayClient.custom
	end
	applyHSV()
	SprayClient.colorIndex = 1

	local dragging: string? = nil
	local function updateDrag(pos: Vector2)
		if dragging == "sv" then
			local rel = (pos - sv.AbsolutePosition) / sv.AbsoluteSize
			s = math.clamp(rel.X, 0, 1)
			v = 1 - math.clamp(rel.Y, 0, 1)
			applyHSV()
		elseif dragging == "hue" then
			h = math.clamp((pos.Y - hue.AbsolutePosition.Y) / hue.AbsoluteSize.Y, 0, 0.999)
			applyHSV()
		end
	end
	local function inputPos(input: InputObject): Vector2
		-- 화면 GUI 좌표 (IgnoreGuiInset = true 이므로 입력 위치 그대로)
		return Vector2.new(input.Position.X, input.Position.Y)
	end
	for name, b in { sv = sv, hue = hue } do
		b.InputBegan:Connect(function(input)
			if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
				dragging = name
				updateDrag(inputPos(input))
			end
		end)
	end
	UserInputService.InputChanged:Connect(function(input)
		if dragging and (input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch) then
			updateDrag(inputPos(input))
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			dragging = nil
		end
	end)

	function SprayTools.TogglePicker()
		pickerHolder.Visible = not pickerHolder.Visible
		if pickerHolder.Visible then
			UiKit.pop(pickerHolder, 0.6)
		end
	end
	SprayClient.TogglePicker = SprayTools.TogglePicker

	------------------------------------------------------------ 작품 카드 · 안내
	local card, cardHolder = UiKit.sticker(gui, "ArtCard", C.cream, 1.5)
	cardHolder.AnchorPoint = Vector2.new(0.5, 1)
	cardHolder.Position = UDim2.new(0.5, 0, 1, -100)
	cardHolder.Size = UDim2.fromOffset(300, 58)
	cardHolder.Visible = false
	UiKit.pad(card, 8)
	local artist = UiKit.label(card, "", 18, UiKit.BODY, C.navy)
	artist.Position = UDim2.fromOffset(4, 0)
	local likes = UiKit.label(card, "", 22, UiKit.TITLE, C.pink)
	local likePrefix = if UiKit.leadIcon(likes, "ic_like", 20) then "" else "♥ "
	local artPrefix = if UiKit.leadIcon(artist, "ic_artwork", 18) then "" else "🎨 "
	likes.AnchorPoint = Vector2.new(1, 0)
	likes.Position = UDim2.new(1, -4, 0, -2)
	UiKit.textStroke(likes, 2)
	local action = UiKit.label(card, "", 13, UiKit.BODY, C.navy)
	action.Position = UDim2.fromOffset(4, 22)
	local lastKey = nil
	if mobile then
		cardHolder.Position = UDim2.new(0.5, 0, 0, 120)
	end

	local hint = UiKit.label(gui, "", 22, UiKit.BODY, C.cream)
	hint.AnchorPoint = Vector2.new(0.5, 1)
	hint.Position = UDim2.new(0.5, 0, 1, -170)
	UiKit.textStroke(hint, 3)
	local precHelp = UiKit.label(gui, "정밀 모드 · 휠 확대 · WASD 이동 · T/우클릭 나가기", 16, UiKit.BODY, C.cream)
	precHelp.AnchorPoint = Vector2.new(0.5, 0)
	precHelp.Position = UDim2.new(0.5, 0, 0, 70)
	UiKit.textStroke(precHelp, 2.5)

	------------------------------------------------------------ 매 프레임 표시
	RunService.RenderStepped:Connect(function()
		gui.Enabled = Skate.enabled
		for i, sw in swatches do
			local on = i == SprayClient.colorIndex
			sw.stroke.Thickness = if on then 5 else 3
			sw.stroke.Color = if on then C.pink else C.navy
			sw.button.Size = if on then UDim2.fromOffset(40, 40) else UDim2.fromOffset(34, 34)
		end
		for i, nz in nozzles do
			local on = i == SprayClient.nozzle
			nz.button.BackgroundColor3 = if on then C.yellow else C.white
			nz.stroke.Thickness = if on then 4 else 2
			nz.dot.BackgroundColor3 = SprayClient.CurrentColor()
			if nz.icon then
				nz.icon.ImageColor3 = if on then C.navy else SprayClient.CurrentColor()
			end
		end
		spreadValue.Text = ("%d%%"):format(math.floor(SprayClient.spread * 100 + 0.5))
		opacityValue.Text = ("%d%%"):format(math.floor(SprayClient.opacity * 100 + 0.5))
		precBtn.BackgroundColor3 = if SprayClient.precision then C.pink else C.cyan
		precBtn.Text = if SprayClient.precision then "나가기" elseif precIcon then "" else "정밀"
		if precIcon then
			precIcon.Visible = not SprayClient.precision
		end
		precHelp.Visible = SprayClient.precision
		hint.Text = SprayClient.hint

		local look = SprayClient.lookArt
		if look then
			local info = look.info
			cardHolder.Visible = true
			if look.key ~= lastKey then
				UiKit.pop(cardHolder, 0.7)
			end
			artist.Text = artPrefix .. (if info.artistName ~= "" then ("%s의 작품"):format(info.artistName) else "거리 작품")
			likes.Text = likePrefix .. UiKit.comma(info.likes or 0)
			action.Text = if look.mine then "내 작품 — 지나가는 사람들이 좋아요를 눌러 줘" elseif look.liked then "좋아요 보냄 ✓" elseif mobile then "♥ 버튼으로 좋아요" else "[L] 좋아요 보내기"
		else
			cardHolder.Visible = false
		end
		lastKey = look and look.key
	end)
end

return SprayTools
