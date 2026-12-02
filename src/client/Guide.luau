--[[
	조작 안내 — 외울 필요 없이, 지금 할 수 있는 것만 화면 아래 한 줄로 보여 줌
	- 처음: 달리기 → 점프 → 부스트 → 그리기 순서로 하나씩 알려 주고, 해 보면 사라짐
	- 상황별: 공중(플립·회전) · 난간(균형) · 벽 앞(그리기·정밀) · 남의 그림(좋아요) · 지하철 입구
	- H / "?" 버튼: 전체 조작표
]]
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Guide = {}

-- 안내 한 줄 = 조각들. { 키 이름들…, 설명 } — 키가 없으면 글만.
type Chip = { string }

function Guide.Start(GameConfig, Skate, SprayClient, MapUI, UiKit)
	local C = UiKit.C
	local P = GameConfig.Paint
	local mobile = UiKit.isMobile()
	local gui = UiKit.screen("ParisGuide", 6)
	local player = game:GetService("Players").LocalPlayer

	------------------------------------------------------------ 키 모양
	local function keycap(parent: Instance, text: string, size: number, order: number): TextLabel
		local k = UiKit.label(parent, text, size, UiKit.BODY, C.navy)
		k.BackgroundTransparency = 0
		k.BackgroundColor3 = C.cream
		k.LayoutOrder = order
		UiKit.corner(k, 7)
		UiKit.stroke(k, 2.5)
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft = UDim.new(0, 8)
		pad.PaddingRight = UDim.new(0, 8)
		pad.PaddingTop = UDim.new(0, 3)
		pad.PaddingBottom = UDim.new(0, 3)
		pad.Parent = k
		return k
	end

	------------------------------------------------------------ 아래 한 줄 안내
	local line = Instance.new("Frame")
	line.Name = "Line"
	line.BackgroundTransparency = 1
	line.AnchorPoint = Vector2.new(0.5, 1)
	line.Position = if mobile then UDim2.new(0.5, -60, 1, -62) else UDim2.new(0.5, 0, 1, -170)
	line.AutomaticSize = Enum.AutomaticSize.XY
	line.Parent = gui
	UiKit.list(line, true, if mobile then 6 else 8, Enum.HorizontalAlignment.Center)
	local textSize = if mobile then 15 else 20
	local shownKey = ""
	local function show(key: string, chips: { Chip })
		if key == shownKey then
			return
		end
		shownKey = key
		for _, c in line:GetChildren() do
			if c:IsA("GuiObject") then
				c:Destroy()
			end
		end
		local order = 0
		for i, chip in chips do
			if i > 1 then
				order += 1
				local gap = Instance.new("Frame")
				gap.BackgroundTransparency = 1
				gap.Size = UDim2.fromOffset(if mobile then 6 else 12, 1)
				gap.LayoutOrder = order
				gap.Parent = line
			end
			for j = 1, #chip - 1 do
				order += 1
				keycap(line, chip[j], textSize - 3, order)
			end
			order += 1
			local t = UiKit.label(line, chip[#chip], textSize, UiKit.BODY, C.cream)
			t.LayoutOrder = order
			UiKit.textStroke(t, 3)
		end
		if #chips > 0 then
			UiKit.pop(line, 0.85)
		end
	end

	------------------------------------------------------------ 전체 조작표 (H / ? 버튼)
	local sections
	if mobile then
		sections = {
			{ "🛹 타기", C.cyan, {
				{ "조이스틱", "달리기 · 방향" },
				{ "점프", "누르면 바로 점프 (길게 = 높이)" },
				{ "플립", "공중에서 누르면 기술" },
				{ "부스트", "더 빠르게 (공중에선 그랩)" },
				{ "좌우", "공중: 회전 · 난간: 균형" },
			} },
			{ "🎨 그리기", C.yellow, {
				{ "손가락", "벽을 문지르면 그려져" },
				{ "정밀", "벽을 크게 보고 그리기" },
				{ "● ● ●", "아래 막대에서 색 · 굵기" },
				{ "↶", "방금 그린 획 되돌리기" },
			} },
			{ "✨ 그 밖에", C.pink, {
				{ "♥", "남의 그림 앞에서 좋아요" },
				{ "🚇", "지하철 입구에서 다른 구역으로" },
				{ "지도", "전체 지도" },
			} },
		}
	else
		sections = {
			{ "🛹 타기", C.cyan, {
				{ "W", "S", "달리기 · 브레이크" },
				{ "A", "D", "방향 (공중: 회전 · 난간: 균형)" },
				{ "Space", "점프 — 공중에서 한 번 더 = 플립" },
				{ "Shift", "부스트 (공중에선 그랩)" },
				{ "Ctrl", "매뉴얼 (앞바퀴 들고 버티기)" },
			} },
			{ "🎨 그리기", C.yellow, {
				{ "좌클릭", "누른 채 움직이면 스프레이" },
				{ "우클릭", "정밀 모드 (벽을 크게 보고 그리기)" },
				{ "휠", "굵기" },
				{ "1", "~", "8", "색" },
				{ "Ctrl", "Z", "방금 그린 획 되돌리기" },
				{ "F", "태그 (큰 글자 한 방, 경찰이 들어!)" },
			} },
			{ "✨ 그 밖에", C.pink, {
				{ "E", "좋아요 · 지하철 타기 (앞에 있는 것)" },
				{ "M", "전체 지도" },
				{ "H", "이 조작표 열기 · 닫기" },
			} },
		}
	end
	local panel, panelHolder = UiKit.sticker(gui, "Help", C.cream, -1)
	panelHolder.AnchorPoint = Vector2.new(0.5, 0.5)
	panelHolder.Position = UDim2.fromScale(0.5, 0.48)
	panelHolder.Size = UDim2.fromOffset(980, if mobile then 300 else 370)
	panelHolder.Visible = false
	panelHolder.ZIndex = 10
	if mobile then
		local sc = Instance.new("UIScale")
		sc.Scale = 0.66
		sc.Parent = panelHolder
	end
	UiKit.pad(panel, 16)
	local title = UiKit.label(panel, "조작표", 30, UiKit.TITLE, C.navy)
	title.Position = UDim2.fromOffset(4, -4)
	local close = UiKit.button(panel, "✕", C.orange, nil)
	close.AnchorPoint = Vector2.new(1, 0)
	close.Position = UDim2.new(1, 0, 0, -4)
	close.Size = UDim2.fromOffset(36, 36)
	local cols = Instance.new("Frame")
	cols.BackgroundTransparency = 1
	cols.Position = UDim2.fromOffset(0, 44)
	cols.Size = UDim2.new(1, 0, 1, if mobile then -44 else -72)
	cols.Parent = panel
	local colLayout = UiKit.list(cols, true, 14, Enum.HorizontalAlignment.Center)
	colLayout.VerticalAlignment = Enum.VerticalAlignment.Top
	for i, sec in sections do
		local col = Instance.new("Frame")
		col.BackgroundColor3 = sec[2]
		col.BackgroundTransparency = 0.55
		col.Size = UDim2.new(1 / 3, -10, 1, 0)
		col.LayoutOrder = i
		col.Parent = cols
		UiKit.corner(col, 12)
		UiKit.pad(col, 10)
		local l = UiKit.list(col, false, 9)
		l.VerticalAlignment = Enum.VerticalAlignment.Top
		local head = UiKit.label(col, sec[1], 22, UiKit.BODY, C.navy)
		head.LayoutOrder = 0
		for r, row in sec[3] do
			local f = Instance.new("Frame")
			f.BackgroundTransparency = 1
			f.AutomaticSize = Enum.AutomaticSize.XY
			f.LayoutOrder = r
			f.Parent = col
			UiKit.list(f, true, 5)
			for j = 1, #row - 1 do
				if row[j] == "~" then
					UiKit.label(f, "~", 15, UiKit.BODY, C.navy).LayoutOrder = j
				else
					keycap(f, row[j], 15, j)
				end
			end
			local d = UiKit.label(f, " " .. row[#row], 15, UiKit.BODY, C.navy)
			d.LayoutOrder = #row
		end
	end
	if not mobile then
		local more = UiKit.label(panel, "더 세밀하게:  Z X C V 플립 직접 고르기  ·  P 내 색 만들기  ·  [ ] 번짐  ·  - = 농도  ·  Q 다음 굵기", 13, UiKit.BODY, C.navy)
		more.AnchorPoint = Vector2.new(0.5, 1)
		more.Position = UDim2.new(0.5, 0, 1, 2)
		more.TextTransparency = 0.25
	end

	local helpBtn = UiKit.button(gui, if mobile then "?" else "?  조작표 [H]", C.yellow, nil)
	helpBtn.AnchorPoint = Vector2.new(0, 1)
	helpBtn.Position = if mobile then UDim2.new(0, 208, 1, -200) else UDim2.new(0, 220, 1, -96)
	helpBtn.Size = UDim2.fromOffset(if mobile then 40 else 132, 40)
	helpBtn.TextSize = if mobile then 22 else 15

	function Guide.Toggle()
		panelHolder.Visible = not panelHolder.Visible
		if panelHolder.Visible then
			UiKit.pop(panelHolder, if mobile then 0.5 else 0.8)
		end
	end
	helpBtn.Activated:Connect(Guide.Toggle)
	close.Activated:Connect(Guide.Toggle)
	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and Skate.enabled and input.KeyCode == Enum.KeyCode.H then
			Guide.Toggle()
		end
	end)

	------------------------------------------------------------ 지금 상황에 맞는 안내 고르기
	local function pick(): (string, { Chip })
		if player:GetAttribute("Busted") or panelHolder.Visible or MapUI.open then
			return "", {}
		end
		if MapUI.PickingMetro and MapUI.PickingMetro() then
			return "", {}
		end
		if SprayClient.precision then
			if mobile then
				return "prec", { { "손가락으로 그리기" }, { "조이스틱", "벽 따라 이동" }, { "나가기", "돌아가기" } }
			end
			return "prec", { { "좌클릭", "그리기" }, { "휠", "확대" }, { "W", "A", "S", "D", "벽 따라 이동" }, { "우클릭", "나가기" } }
		end
		local mode = Skate.mode
		if mode == "grind" then
			if mobile then
				return "grind", { { "조이스틱 좌우", "균형" }, { "점프", "뛰어내리기" } }
			end
			return "grind", { { "A", "D", "균형" }, { "Space", "뛰어내리기" } }
		elseif mode == "manual" then
			return "manual", if mobile then { { "조이스틱 좌우", "균형" } } else { { "A", "D", "균형" }, { "Ctrl", "떼면 착지" } }
		elseif mode == "air" then
			if Skate.did.flip then
				return "", {}
			end
			if mobile then
				return "air", { { "플립", "기술!" }, { "조이스틱 좌우", "회전" } }
			end
			return "air", { { "Space", "한 번 더 = 플립!" }, { "A", "D", "회전" } }
		elseif mode ~= "ground" then
			return "", {}
		end
		-- 눈앞에 있는 것
		local look = SprayClient.lookArt
		if look and not look.mine and not look.liked then
			return "like", { { if mobile then "♥" else "E", "좋아요 보내기" } }
		end
		if MapUI.nearMetro then
			return "metro", { { if mobile then "🚇" else "E", "지하철 타기" } }
		end
		local aim = SprayClient.aim
		if aim and aim.inRange then
			if SprayClient.spraying then
				return "", {}
			end
			if not SprayClient.painted then
				return "paint", if mobile then { { "벽을 손가락으로 문질러 봐!" } } else { { "좌클릭", "누른 채 움직이면 그려져!" } }
			end
			if mobile then
				return "", {}
			end
			return "wall", { { "좌클릭", "그리기" }, { "우클릭", "크게 보고 그리기" }, { "휠", "굵기" } }
		elseif aim and aim.dist <= P.Reach * 2.2 then
			return "closer", { { "벽에 더 가까이!" } }
		end
		-- 처음 배우는 순서
		local did = Skate.did
		if not did.move then
			return "move", if mobile then { { "왼쪽 조이스틱", "달리기" } } else { { "W", "달리기" }, { "A", "D", "방향" }, { "S", "브레이크" } }
		elseif not did.jump then
			return "jump", { { if mobile then "점프" else "Space", "점프! (길게 누르면 더 높이)" } }
		elseif not did.boost then
			return "boost", { { if mobile then "부스트" else "Shift", "달리면서 누르면 부스트" } }
		elseif not SprayClient.painted then
			return "findwall", { { "🎨 아무 벽에나 다가가 봐 — 그림을 그릴 수 있어" } }
		end
		return "", {}
	end

	-- 깜빡이지 않게: 같은 안내가 잠깐(0.15초) 이어져야 바꿈
	local wantKey, wantSince = "", 0
	RunService.RenderStepped:Connect(function()
		gui.Enabled = Skate.enabled
		if not Skate.enabled then
			return
		end
		local key, chips = pick()
		local now = os.clock()
		if key ~= wantKey then
			wantKey, wantSince = key, now
		end
		if key == shownKey or now - wantSince >= 0.15 then
			show(key, chips)
		end
	end)
end

return Guide
