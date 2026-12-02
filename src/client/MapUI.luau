--[[
	지도: 오른쪽 위 둥근 미니맵(카메라 방향으로 회전) + M 전체 지도 + 구역 배너 + 지하철 이동(G)
	지도 그림은 MapInfo.mapRows(8스터드 = 1픽셀) 를 EditableImage 로 한 번 그림. 못 쓰면 단색 바탕.
]]
local AssetService = game:GetService("AssetService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local MapUI = {
	open = false,
	zone = nil :: any,
	nearMetro = false,
}

-- 지도 색 (카툰 톤)
local PIX = {
	[0] = { 239, 227, 200 }, -- 광장·인도
	[1] = { 252, 246, 233 }, -- 도로
	[2] = { 143, 220, 120 }, -- 공원
	[3] = { 73, 192, 230 }, -- 강물
	[4] = { 214, 193, 154 }, -- 강변 산책로
	[5] = { 199, 178, 145 }, -- 건물
	[6] = { 255, 159, 191 }, -- 랜드마크
}

local function hex(s: string): Color3
	return Color3.fromHex(s)
end

function MapUI.Start(GameConfig, MapInfo, ZoneMath, PropData, Remotes, Skate, SprayClient, UiKit)
	local C = UiKit.C
	local player = Players.LocalPlayer
	local camera = Workspace.CurrentCamera
	local mobile = UiKit.isMobile()
	local MW, MH, SCALE = MapInfo.mapW, MapInfo.mapH, MapInfo.mapScale
	local HX, HZ = MapInfo.halfX or MW * SCALE / 2, MapInfo.halfZ or MH * SCALE / 2
	local function toMap(x: number, z: number): (number, number)
		return (x + HX) / SCALE, (z + HZ) / SCALE
	end

	------------------------------------------------------------ 지도 그림 만들기
	local mapContent = nil
	local ok, img = pcall(function()
		return AssetService:CreateEditableImage({ Size = Vector2.new(MW, MH) })
	end)
	if ok and img then
		local buf = buffer.create(MW * MH * 4)
		-- 구역 색을 살짝 섞음
		local zoneCols = {}
		for i, z in MapInfo.zones do
			local c = hex(z.color)
			zoneCols[i] = { c.R * 255, c.G * 255, c.B * 255 }
		end
		for py = 0, MH - 1 do
			local row = MapInfo.mapRows[py + 1]
			local px = 0
			local i = 1
			local len = #row
			local z = -HZ + (py + 0.5) * SCALE
			while i <= len do
				local v = string.byte(row, i) - 65
				local j = i + 1
				while j <= len do
					local b = string.byte(row, j)
					if b >= 65 and b <= 90 then
						break
					end
					j += 1
				end
				local n = tonumber(string.sub(row, i + 1, j - 1), 36) or 1
				local base = PIX[v] or PIX[0]
				for k = px, math.min(MW - 1, px + n - 1) do
					local r, g, b = base[1], base[2], base[3]
					if v ~= 3 and v ~= 4 then
						local zi = ZoneMath.IndexAt(MapInfo, -HX + (k + 0.5) * SCALE, z)
						local zc = zoneCols[zi]
						if zc then
							r, g, b = r * 0.82 + zc[1] * 0.18, g * 0.82 + zc[2] * 0.18, b * 0.82 + zc[3] * 0.18
						end
					end
					local o = (py * MW + k) * 4
					buffer.writeu8(buf, o, math.floor(r))
					buffer.writeu8(buf, o + 1, math.floor(g))
					buffer.writeu8(buf, o + 2, math.floor(b))
					buffer.writeu8(buf, o + 3, 255)
				end
				px += n
				i = j
			end
			if py % 60 == 0 then
				task.wait()
			end
		end
		img:WritePixelsBuffer(Vector2.zero, Vector2.new(MW, MH), buf)
		mapContent = Content.fromObject(img)
	else
		warn("[Map] EditableImage 를 쓸 수 없어 단색 지도로 표시합니다:", img)
	end
	local function mapImage(parent: Instance): GuiObject
		if mapContent then
			local l = Instance.new("ImageLabel")
			l.BackgroundTransparency = 1
			l.ImageContent = mapContent
			l.ResampleMode = Enum.ResamplerMode.Default
			l.Parent = parent
			return l
		end
		local f = Instance.new("Frame")
		f.BackgroundColor3 = Color3.fromRGB(239, 227, 200)
		f.BorderSizePixel = 0
		f.Parent = parent
		return f
	end

	------------------------------------------------------------ 표시 자료
	local metros: { Vector3 } = {}
	do
		local m = PropData.metro or {}
		for i = 1, #m - 2, 3 do
			table.insert(metros, Vector3.new(m[i], 0, m[i + 1]))
		end
	end

	local function dotIcon(parent: Instance, text: string, bg: Color3, size: number): TextLabel
		local d = Instance.new("TextLabel")
		d.AnchorPoint = Vector2.new(0.5, 0.5)
		d.Size = UDim2.fromOffset(size, size)
		d.BackgroundColor3 = bg
		d.Text = text
		d.Font = UiKit.BODY
		d.TextSize = math.floor(size * 0.7)
		d.TextColor3 = C.navy
		d.Parent = parent
		UiKit.round(d)
		UiKit.stroke(d, 2)
		return d
	end

	-- 지도 핀 이미지 (pin_metro·pin_spot·pin_art). 있으면 동그라미·글자 대신 핀 그림, 없으면 원래 점
	local function applyPin(d: TextLabel, pinId: string?, bg: Color3, text: string)
		local src = pinId and UiKit.Images.get(pinId)
		local img = d:FindFirstChild("Pin") :: ImageLabel?
		local st = d:FindFirstChildOfClass("UIStroke")
		if src then
			if not img then
				img = Instance.new("ImageLabel")
				img.Name = "Pin"
				img.BackgroundTransparency = 1
				img.ScaleType = Enum.ScaleType.Fit
				img.Size = UDim2.fromScale(1.3, 1.3)
				img.AnchorPoint = Vector2.new(0.5, 0.5)
				img.Position = UDim2.fromScale(0.5, 0.5)
				img.Parent = d
			end
			img.Image = src
			img.Visible = true
			d.BackgroundTransparency = 1
			d.Text = ""
		else
			if img then
				img.Visible = false
			end
			d.BackgroundTransparency = 0
			d.BackgroundColor3 = bg
			d.Text = text
		end
		if st then
			st.Enabled = src == nil
		end
	end
	local function pinDot(parent: Instance, pinId: string, text: string, bg: Color3, size: number): TextLabel
		local d = dotIcon(parent, text, bg, size)
		applyPin(d, pinId, bg, text)
		return d
	end

	-- 구역 엠블럼 (zone_<id>)
	local function zoneEmblem(parent: Instance, zoneId: string, px: number): ImageLabel?
		return UiKit.image(parent, "zone_" .. zoneId, UDim2.fromOffset(px, px))
	end

	------------------------------------------------------------ 미니맵
	local gui = UiKit.screen("ParisMap", 4)
	local S = GameConfig.Minimap.Size
	local RANGE = GameConfig.Minimap.Range
	local holder = Instance.new("Frame")
	holder.Name = "Minimap"
	holder.AnchorPoint = Vector2.new(1, 0)
	holder.Position = UDim2.new(1, -16, 0, 16)
	holder.Size = UDim2.fromOffset(S, S)
	holder.BackgroundTransparency = 1
	holder.Parent = gui
	local shadow = Instance.new("Frame")
	shadow.Size = UDim2.fromScale(1, 1)
	shadow.Position = UDim2.fromOffset(4, 5)
	shadow.BackgroundColor3 = C.navy
	shadow.Parent = holder
	UiKit.round(shadow)
	local clip = Instance.new("CanvasGroup")
	clip.Size = UDim2.fromScale(1, 1)
	clip.BackgroundColor3 = Color3.fromRGB(73, 192, 230)
	clip.Parent = holder
	UiKit.round(clip)
	local pivot = Instance.new("Frame")
	pivot.Size = UDim2.fromScale(1, 1)
	pivot.BackgroundTransparency = 1
	pivot.Parent = clip
	local k = S / 2 / RANGE * SCALE -- 지도 1픽셀 → 화면 픽셀
	local mini = mapImage(pivot)
	mini.Size = UDim2.fromOffset(MW * k, MH * k)
	local miniDots = Instance.new("Frame")
	miniDots.BackgroundTransparency = 1
	miniDots.Size = UDim2.fromOffset(MW * k, MH * k)
	miniDots.Parent = pivot
	local ringFrame = Instance.new("Frame")
	ringFrame.Size = UDim2.fromScale(1, 1)
	ringFrame.BackgroundTransparency = 1
	ringFrame.Parent = holder
	UiKit.round(ringFrame)
	UiKit.stroke(ringFrame, 4)
	local me = UiKit.label(holder, "▲", 22, UiKit.TITLE, C.pink)
	me.AnchorPoint = Vector2.new(0.5, 0.5)
	me.Position = UDim2.fromScale(0.5, 0.5)
	UiKit.textStroke(me, 2.5)
	UiKit.glyph(me, "pin_me", C.white, 1, 26)
	local north = dotIcon(holder, "N", C.yellow, 22)
	local zoneTag = UiKit.label(holder, "", 15, UiKit.BODY, C.cream)
	zoneTag.AnchorPoint = Vector2.new(0.5, 0)
	zoneTag.Position = UDim2.new(0.5, 0, 1, 8)
	UiKit.textStroke(zoneTag, 2.5)
	local mHint = UiKit.label(holder, if mobile then "" else "[M] 지도", 12, UiKit.BODY, C.cream)
	mHint.AnchorPoint = Vector2.new(0.5, 0)
	mHint.Position = UDim2.new(0.5, 0, 1, 28)
	UiKit.textStroke(mHint, 2)
	if not mobile then
		UiKit.leadIcon(mHint, "ic_map", 14)
	end
	if mobile then
		local sc = Instance.new("UIScale")
		sc.Scale = 0.7
		sc.Parent = holder
	end

	-- 미니맵 위 점 (매번 다시 만들지 않고 모아 둠)
	local pool: { TextLabel } = {}
	local used = 0
	local function poolDot(text: string, bg: Color3, size: number, mx: number, my: number, pinId: string?)
		used += 1
		local d = pool[used]
		if not d then
			d = dotIcon(miniDots, "", bg, size)
			pool[used] = d
		end
		d.Visible = true
		applyPin(d, pinId, bg, text)
		d.Size = UDim2.fromOffset(size, size)
		d.TextSize = math.floor(size * 0.7)
		d.Position = UDim2.fromOffset(mx * k, my * k)
	end

	------------------------------------------------------------ 전체 지도 (M)
	local big, bigHolder = UiKit.sticker(gui, "BigMap", C.cream, -1)
	bigHolder.AnchorPoint = Vector2.new(0.5, 0.5)
	bigHolder.Position = UDim2.fromScale(0.5, 0.5)
	bigHolder.Visible = false
	UiKit.pad(big, 12)
	local bigTitle = UiKit.label(big, "PAINT PARIS 지도", 26, UiKit.TITLE, C.pink)
	UiKit.textStroke(bigTitle, 2.5)
	UiKit.leadIcon(bigTitle, "ic_map", 26)
	local legend = UiKit.label(big, "🚇 지하철  🛹 스케이트 스팟  ♥ 인기 작품  ● 경찰  ▲ 나", 14, UiKit.BODY, C.navy)
	legend.AnchorPoint = Vector2.new(1, 0)
	legend.Position = UDim2.new(1, 0, 0, 8)
	local bigMapFrame = Instance.new("Frame")
	bigMapFrame.Position = UDim2.fromOffset(0, 40)
	bigMapFrame.BackgroundColor3 = Color3.fromRGB(73, 192, 230)
	bigMapFrame.ClipsDescendants = true
	bigMapFrame.Parent = big
	UiKit.corner(bigMapFrame, 10)
	UiKit.stroke(bigMapFrame, 3)
	local bigImg = mapImage(bigMapFrame)
	bigImg.Size = UDim2.fromScale(1, 1)
	local bigDots = Instance.new("Frame")
	bigDots.BackgroundTransparency = 1
	bigDots.Size = UDim2.fromScale(1, 1)
	bigDots.Parent = bigMapFrame
	local closeBtn = UiKit.button(big, "닫기 (M)", C.yellow, function()
		MapUI.Toggle()
	end)
	closeBtn.AnchorPoint = Vector2.new(1, 1)
	closeBtn.Position = UDim2.fromScale(1, 1)
	closeBtn.Size = UDim2.fromOffset(110, 36)

	local staticDone = false
	local dynamic = Instance.new("Folder")
	dynamic.Parent = bigDots
	local function scalePos(x: number, z: number): UDim2
		local mx, my = toMap(x, z)
		return UDim2.fromScale(mx / MW, my / MH)
	end
	local function buildStatic()
		if staticDone then
			return
		end
		staticDone = true
		for _, zn in MapInfo.zones do
			local face, h = UiKit.sticker(bigDots, "Zone_" .. zn.id, hex(zn.color), (#zn.id % 5) - 2)
			h.AnchorPoint = Vector2.new(0.5, 0.5)
			h.Position = scalePos(zn.center[1], zn.center[2])
			h.Size = UDim2.fromOffset(120, 44)
			local t = UiKit.label(face, zn.ko, 16, UiKit.BODY, C.navy)
			t.AnchorPoint = Vector2.new(0.5, 0)
			t.Position = UDim2.new(0.5, 0, 0, 3)
			local t2 = UiKit.label(face, zn.name, 10, UiKit.BODY, C.navy)
			t2.AnchorPoint = Vector2.new(0.5, 0)
			t2.Position = UDim2.new(0.5, 0, 0, 24)
			h.ZIndex = 3
			local em = zoneEmblem(h, zn.id, 52)
			if em then
				em.AnchorPoint = Vector2.new(0.5, 1)
				em.Position = UDim2.new(0.5, 0, 0, 6)
				em.ZIndex = 4
			end
		end
		for _, mp in metros do
			local d = pinDot(bigDots, "pin_metro", "M", C.yellow, 16)
			d.Position = scalePos(mp.X, mp.Z)
		end
		for _, sp in MapInfo.spots or {} do
			local d = pinDot(bigDots, "pin_spot", "🛹", C.cyan, 24)
			d.Position = scalePos(sp.x, sp.z)
		end
	end
	local function refreshBig()
		dynamic:ClearAllChildren()
		-- 인기 작품 상위 15
		local list = {}
		for _, info in SprayClient.arts do
			if (info.likes or 0) > 0 and info.x then
				table.insert(list, info)
			end
		end
		table.sort(list, function(a, b)
			return a.likes > b.likes
		end)
		for i = 1, math.min(15, #list) do
			local info = list[i]
			local d = pinDot(dynamic, "pin_art", "♥", C.pink, 22)
			d.Position = scalePos(info.x, info.z)
			local n = UiKit.label(d, tostring(info.likes), 11, UiKit.BODY, C.cream)
			n.AnchorPoint = Vector2.new(0.5, 0)
			n.Position = UDim2.fromScale(0.5, 1)
			UiKit.textStroke(n, 2)
		end
		local cops = Workspace:FindFirstChild("ParisCops")
		if cops then
			for _, cop in cops:GetChildren() do
				local r = cop:FindFirstChild("HumanoidRootPart") :: BasePart?
				if r then
					local d = dotIcon(dynamic, "", C.red, 10)
					d.Position = scalePos(r.Position.X, r.Position.Z)
				end
			end
		end
		for _, p in Players:GetPlayers() do
			local r = p.Character and p.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if r then
				if p == player then
					local a = UiKit.label(dynamic, "▲", 22, UiKit.TITLE, C.pink)
					UiKit.glyph(a, "pin_me", C.white, 1, 26)
					a.AnchorPoint = Vector2.new(0.5, 0.5)
					a.Position = scalePos(r.Position.X, r.Position.Z)
					local lv = camera.CFrame.LookVector
					a.Rotation = math.deg(math.atan2(lv.Z, lv.X)) + 90
					UiKit.textStroke(a, 2.5)
				else
					local d = dotIcon(dynamic, "", C.green, 12)
					d.Position = scalePos(r.Position.X, r.Position.Z)
				end
			end
		end
	end

	local function layoutBig()
		local vp = camera.ViewportSize
		local w = math.min(vp.X * 0.86, (vp.Y * 0.82 - 90) * MW / MH)
		local h = w * MH / MW
		bigHolder.Size = UDim2.fromOffset(w + 24, h + 24 + 40 + 44)
		bigMapFrame.Size = UDim2.fromOffset(w, h)
	end

	function MapUI.Toggle()
		MapUI.open = not MapUI.open
		bigHolder.Visible = MapUI.open
		if MapUI.open then
			buildStatic()
			layoutBig()
			refreshBig()
			UiKit.pop(bigHolder, 0.8)
		end
	end

	------------------------------------------------------------ 구역 배너
	local banner, bannerHolder = UiKit.sticker(gui, "ZoneBanner", C.yellow, -3)
	bannerHolder.AnchorPoint = Vector2.new(0.5, 0)
	bannerHolder.Size = UDim2.fromOffset(380, 84)
	bannerHolder.Position = UDim2.new(0.5, 0, 0, -120)
	local bannerKo = UiKit.label(banner, "", 34, UiKit.TITLE, C.navy)
	bannerKo.AnchorPoint = Vector2.new(0.5, 0)
	bannerKo.Position = UDim2.new(0.5, 0, 0, 6)
	local bannerFr = UiKit.label(banner, "", 16, UiKit.BODY, C.navy)
	bannerFr.AnchorPoint = Vector2.new(0.5, 0)
	bannerFr.Position = UDim2.new(0.5, 0, 0, 50)
	local bannerEmblem = Instance.new("ImageLabel")
	bannerEmblem.BackgroundTransparency = 1
	bannerEmblem.ScaleType = Enum.ScaleType.Fit
	bannerEmblem.AnchorPoint = Vector2.new(0.5, 0.5)
	bannerEmblem.Position = UDim2.new(0, 0, 0.5, 0)
	bannerEmblem.Size = UDim2.fromOffset(96, 96)
	bannerEmblem.Rotation = -8
	bannerEmblem.ZIndex = 3
	bannerEmblem.Visible = false
	bannerEmblem.Parent = bannerHolder
	local bannerSeq = 0
	local function showBanner(zn)
		bannerSeq += 1
		local my = bannerSeq
		banner.BackgroundColor3 = hex(zn.color)
		bannerKo.Text = zn.ko
		bannerFr.Text = zn.name
		local em = UiKit.Images.get("zone_" .. zn.id)
		bannerEmblem.Visible = em ~= nil
		bannerEmblem.Image = em or ""
		bannerHolder.Position = UDim2.new(0.5, 0, 0, -120)
		UiKit.tween(bannerHolder, 0.45, { Position = UDim2.new(0.5, 0, 0, 90) }, Enum.EasingStyle.Back)
		task.delay(2.6, function()
			if bannerSeq == my then
				UiKit.tween(bannerHolder, 0.35, { Position = UDim2.new(0.5, 0, 0, -120) })
			end
		end)
	end

	------------------------------------------------------------ 지하철 (G)
	local metroIcon = UiKit.Images.has("ic_metro")
	local metroEmoji = if metroIcon then "" else "🚇 "
	local metroPrompt = UiKit.label(gui, metroEmoji .. (if mobile then "지하철 버튼으로 이동" else "[G] 지하철 타기"), 20, UiKit.BODY, C.cream)
	UiKit.leadIcon(metroPrompt, "ic_metro", 22)
	metroPrompt.AnchorPoint = Vector2.new(0.5, 1)
	metroPrompt.Position = UDim2.new(0.5, 0, 1, -200)
	metroPrompt.Visible = false
	UiKit.textStroke(metroPrompt, 3)
	local picker, pickerHolder = UiKit.sticker(gui, "MetroPicker", C.cream, 1)
	pickerHolder.AnchorPoint = Vector2.new(0.5, 0.5)
	pickerHolder.Position = UDim2.fromScale(0.5, 0.5)
	pickerHolder.Size = UDim2.fromOffset(340, 74 + #MapInfo.zones * 52)
	pickerHolder.Visible = false
	UiKit.pad(picker, 14)
	UiKit.list(picker, false, 8, Enum.HorizontalAlignment.Center)
	local pt = UiKit.label(picker, metroEmoji .. "어디로 갈까?", 24, UiKit.TITLE, C.navy)
	UiKit.leadIcon(pt, "ic_metro", 24)
	pt.LayoutOrder = 0
	local zoneButtons = {}
	for i, zn in MapInfo.zones do
		local b = UiKit.button(picker, ("%s  ·  %s"):format(zn.ko, zn.name), hex(zn.color), function()
			pickerHolder.Visible = false
			Remotes.Travel:FireServer(i)
		end)
		b.Size = UDim2.fromOffset(300, 44)
		b.LayoutOrder = i
		zoneButtons[i] = b
		local em = zoneEmblem(b, zn.id, 40)
		if em then
			em.AnchorPoint = Vector2.new(0, 0.5)
			em.Position = UDim2.new(0, 2, 0.5, 0)
		end
	end
	local cancel = UiKit.button(picker, "취소", C.white, function()
		pickerHolder.Visible = false
	end)
	cancel.Size = UDim2.fromOffset(120, 34)
	cancel.LayoutOrder = 99

	function MapUI.Metro()
		if not MapUI.nearMetro then
			SprayClient.toast("지하철 입구(M 표시) 가까이에서 탈 수 있어")
			return
		end
		if (player:GetAttribute("Heat") or 0) > 0 then
			SprayClient.toast("경찰이 지켜보고 있어! 먼저 따돌려")
			return
		end
		pickerHolder.Visible = not pickerHolder.Visible
		if pickerHolder.Visible then
			local cur = MapUI.zone and MapUI.zone.id
			for i, zn in MapInfo.zones do
				zoneButtons[i].Text = (if zn.id == cur then "📍 " else "") .. ("%s  ·  %s"):format(zn.ko, zn.name)
			end
			UiKit.pop(pickerHolder, 0.7)
		end
	end

	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or not Skate.enabled then
			return
		end
		if input.KeyCode == Enum.KeyCode.M then
			MapUI.Toggle()
		elseif input.KeyCode == Enum.KeyCode.G then
			MapUI.Metro()
		end
	end)

	------------------------------------------------------------ 갱신
	local acc, bigAcc = 0, 0
	RunService.RenderStepped:Connect(function(dt)
		gui.Enabled = Skate.enabled
		local r = Skate.root
		if not (r and r.Parent) then
			return
		end
		local pos = r.Position
		local mx, my = toMap(pos.X, pos.Z)
		mini.Position = UDim2.fromOffset(S / 2 - mx * k, S / 2 - my * k)
		miniDots.Position = mini.Position
		local lv = camera.CFrame.LookVector
		local rot = -90 - math.deg(math.atan2(lv.Z, lv.X))
		pivot.Rotation = rot
		-- 북쪽 표시: 지도 위쪽(-Z)이 화면에서 어디인지
		local a = math.rad(rot - 90)
		north.Position = UDim2.fromOffset(S / 2 + math.cos(a) * (S / 2 - 4), S / 2 + math.sin(a) * (S / 2 - 4))

		acc += dt
		if acc > 0.25 then
			acc = 0
			used = 0
			local range2 = (RANGE * 1.5) ^ 2
			local function near(x: number, z: number): boolean
				return (x - pos.X) ^ 2 + (z - pos.Z) ^ 2 < range2
			end
			MapUI.nearMetro = false
			for _, mp in metros do
				if near(mp.X, mp.Z) then
					local qx, qy = toMap(mp.X, mp.Z)
					poolDot("M", C.yellow, 14, qx, qy, "pin_metro")
					if (Vector3.new(pos.X, 0, pos.Z) - mp).Magnitude <= GameConfig.Travel.MetroRange then
						MapUI.nearMetro = true
					end
				end
			end
			for _, sp in MapInfo.spots or {} do
				if near(sp.x, sp.z) then
					local qx, qy = toMap(sp.x, sp.z)
					poolDot("🛹", C.cyan, 18, qx, qy, "pin_spot")
				end
			end
			for _, info in SprayClient.arts do
				if info.x and (info.likes or 0) > 0 and near(info.x, info.z) then
					local qx, qy = toMap(info.x, info.z)
					poolDot("♥", C.pink, 14, qx, qy, "pin_art")
				end
			end
			local cops = Workspace:FindFirstChild("ParisCops")
			if cops then
				for _, cop in cops:GetChildren() do
					local cr = cop:FindFirstChild("HumanoidRootPart") :: BasePart?
					if cr and near(cr.Position.X, cr.Position.Z) then
						local qx, qy = toMap(cr.Position.X, cr.Position.Z)
						local chasing = cop:GetAttribute("State") == "chase"
						poolDot("", if chasing then C.red else Color3.fromRGB(80, 110, 255), if chasing then 12 else 9, qx, qy)
					end
				end
			end
			for _, p in Players:GetPlayers() do
				local pr = p ~= player and p.Character and p.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
				if pr and near(pr.Position.X, pr.Position.Z) then
					local qx, qy = toMap(pr.Position.X, pr.Position.Z)
					poolDot("", C.green, 10, qx, qy)
				end
			end
			for i = used + 1, #pool do
				pool[i].Visible = false
			end
			metroPrompt.Visible = MapUI.nearMetro and not pickerHolder.Visible

			-- 구역 바뀜
			local zn = ZoneMath.ZoneAt(MapInfo, pos.X, pos.Z)
			if zn and zn ~= MapUI.zone and pos.Y > -12 then
				MapUI.zone = zn
				zoneTag.Text = zn.ko
				showBanner(zn)
			end
		end
		if MapUI.open then
			bigAcc += dt
			if bigAcc > 0.4 then
				bigAcc = 0
				refreshBig()
			end
		end
	end)
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(function()
		if MapUI.open then
			layoutBig()
		end
	end)
end

return MapUI
