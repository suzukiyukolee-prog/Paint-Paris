--[[
	브랜드 UI 조각 (docs/BRAND.md): 크림 바탕 + 남색 굵은 외곽선 + 살짝 기운 스티커, 통통 튀는 등장
	제목 LuckiestGuy · 본문 FredokaOne (한글은 로블록스 기본 글꼴로 자동 대체)
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Images = require(ReplicatedStorage:WaitForChild("ParisShared"):WaitForChild("Images"))

local UiKit = {}
UiKit.Images = Images

UiKit.C = {
	pink = Color3.fromRGB(255, 61, 127),
	yellow = Color3.fromRGB(255, 210, 63),
	cyan = Color3.fromRGB(63, 214, 224),
	green = Color3.fromRGB(124, 240, 107),
	violet = Color3.fromRGB(166, 107, 255),
	orange = Color3.fromRGB(255, 138, 61),
	cream = Color3.fromRGB(255, 244, 224),
	navy = Color3.fromRGB(27, 30, 58),
	red = Color3.fromRGB(255, 70, 70),
	white = Color3.new(1, 1, 1),
}
UiKit.TITLE = Enum.Font.LuckiestGuy
UiKit.BODY = Enum.Font.FredokaOne

function UiKit.screen(name: string, order: number?): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = name
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.DisplayOrder = order or 0
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	return gui
end

function UiKit.corner(parent: Instance, r: number?): UICorner
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, r or 14)
	c.Parent = parent
	return c
end

function UiKit.round(parent: Instance): UICorner
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(1, 0)
	c.Parent = parent
	return c
end

function UiKit.stroke(parent: Instance, thickness: number?, color: Color3?): UIStroke
	local s = Instance.new("UIStroke")
	s.Thickness = thickness or 3
	s.Color = color or UiKit.C.navy
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.LineJoinMode = Enum.LineJoinMode.Round
	s.Parent = parent
	return s
end

-- 글자 외곽선 (카툰 느낌)
function UiKit.textStroke(label: TextLabel | TextButton, thickness: number?, color: Color3?)
	local s = Instance.new("UIStroke")
	s.Thickness = thickness or 2.5
	s.Color = color or UiKit.C.navy
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	s.LineJoinMode = Enum.LineJoinMode.Round
	s.Parent = label
	return s
end

function UiKit.label(parent: Instance, text: string, size: number, font: Enum.Font?, color: Color3?): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Text = text
	t.TextSize = size
	t.Font = font or UiKit.BODY
	t.TextColor3 = color or UiKit.C.navy
	t.AutomaticSize = Enum.AutomaticSize.XY
	t.Size = UDim2.new()
	t.Parent = parent
	return t
end

--[[ 스티커 패널: 뒤에 남색 그림자 + 앞판(크림). 반환: 앞판(내용을 여기에 넣음), 바깥 틀 ]]
function UiKit.sticker(parent: Instance, name: string, bg: Color3?, rotation: number?): (Frame, Frame)
	local holder = Instance.new("Frame")
	holder.Name = name
	holder.BackgroundTransparency = 1
	holder.Rotation = rotation or 0
	holder.Parent = parent
	local shadow = Instance.new("Frame")
	shadow.Name = "Shadow"
	shadow.BackgroundColor3 = UiKit.C.navy
	shadow.BorderSizePixel = 0
	shadow.Size = UDim2.fromScale(1, 1)
	shadow.Position = UDim2.fromOffset(4, 5)
	shadow.Parent = holder
	UiKit.corner(shadow, 16)
	local face = Instance.new("Frame")
	face.Name = "Face"
	face.BackgroundColor3 = bg or UiKit.C.cream
	face.BorderSizePixel = 0
	face.Size = UDim2.fromScale(1, 1)
	face.Parent = holder
	UiKit.corner(face, 16)
	UiKit.stroke(face, 3)
	return face, holder
end

function UiKit.button(parent: Instance, text: string, bg: Color3?, onClick: (() -> ())?): TextButton
	local b = Instance.new("TextButton")
	b.AutoButtonColor = true
	b.BackgroundColor3 = bg or UiKit.C.yellow
	b.BorderSizePixel = 0
	b.Text = text
	b.Font = UiKit.BODY
	b.TextSize = 18
	b.TextColor3 = UiKit.C.navy
	b.Parent = parent
	UiKit.corner(b, 12)
	UiKit.stroke(b, 3)
	if onClick then
		b.Activated:Connect(onClick)
	end
	return b
end

function UiKit.pad(parent: Instance, px: number)
	local p = Instance.new("UIPadding")
	p.PaddingLeft = UDim.new(0, px)
	p.PaddingRight = UDim.new(0, px)
	p.PaddingTop = UDim.new(0, px)
	p.PaddingBottom = UDim.new(0, px)
	p.Parent = parent
	return p
end

function UiKit.list(parent: Instance, horizontal: boolean, gap: number?, align: Enum.HorizontalAlignment?): UIListLayout
	local l = Instance.new("UIListLayout")
	l.FillDirection = if horizontal then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
	l.Padding = UDim.new(0, gap or 6)
	l.SortOrder = Enum.SortOrder.LayoutOrder
	l.VerticalAlignment = Enum.VerticalAlignment.Center
	l.HorizontalAlignment = align or Enum.HorizontalAlignment.Left
	l.Parent = parent
	return l
end

-- 통통 튀며 나타나기 (UIScale 사용)
function UiKit.pop(obj: GuiObject, from: number?)
	local s = obj:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
	s.Parent = obj
	s.Scale = from or 0.4
	TweenService:Create(s, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

function UiKit.tween(obj: Instance, t: number, props, style: Enum.EasingStyle?)
	local tw = TweenService:Create(obj, TweenInfo.new(t, style or Enum.EasingStyle.Quad, Enum.EasingDirection.Out), props)
	tw:Play()
	return tw
end

-- 숫자 3자리 쉼표
function UiKit.comma(n: number): string
	local s = tostring(math.floor(n))
	local neg = string.sub(s, 1, 1) == "-"
	if neg then
		s = string.sub(s, 2)
	end
	local out = string.reverse((string.gsub(string.reverse(s), "(%d%d%d)", "%1,")))
	if string.sub(out, 1, 1) == "," then
		out = string.sub(out, 2)
	end
	return (if neg then "-" else "") .. out
end

------------------------------------------------------------ 2D 이미지 (src/shared/Images.luau). ID 가 없으면 nil → 원래 글자 모양 유지

function UiKit.image(parent: Instance, id: string, size: UDim2?, color: Color3?): ImageLabel?
	local src = Images.get(id)
	if not src then
		return nil
	end
	local i = Instance.new("ImageLabel")
	i.Name = "Img_" .. id
	i.BackgroundTransparency = 1
	i.Image = src
	i.ScaleType = Enum.ScaleType.Fit
	i.Size = size or UDim2.fromScale(1, 1)
	i.ImageColor3 = color or Color3.new(1, 1, 1)
	i.Parent = parent
	return i
end

--[[ 글자 대신 가운데 아이콘. px 를 주면 그 크기 정사각형으로 고정(AutomaticSize 끔).
     아이콘이 있으면 글자를 비우고 ImageLabel 을 돌려줌 ]]
function UiKit.glyph(obj: TextLabel | TextButton, id: string, color: Color3?, scale: number?, px: number?): ImageLabel?
	local sc = scale or 0.72
	local i = UiKit.image(obj, id, UDim2.fromScale(sc, sc), color or UiKit.C.navy)
	if not i then
		return nil
	end
	i.AnchorPoint = Vector2.new(0.5, 0.5)
	i.Position = UDim2.fromScale(0.5, 0.5)
	obj.Text = ""
	if px then
		obj.AutomaticSize = Enum.AutomaticSize.None
		obj.Size = UDim2.fromOffset(px, px)
	end
	return i
end

--[[ 글자 왼쪽에 작은 아이콘을 붙임 (글자 앞 이모지는 부르는 쪽에서 지움). 붙였으면 아이콘 반환 ]]
function UiKit.leadIcon(label: TextLabel | TextButton, id: string, px: number, color: Color3?): ImageLabel?
	local i = UiKit.image(label, id, UDim2.fromOffset(px, px), color or label.TextColor3)
	if not i then
		return nil
	end
	i.AnchorPoint = Vector2.new(0, 0.5)
	local pad = label:FindFirstChildOfClass("UIPadding") or Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, pad.PaddingLeft.Offset + px + 4)
	pad.Parent = label
	-- UIPadding 은 자식 위치에도 적용되므로 늘린 만큼 왼쪽으로 되돌림
	i.Position = UDim2.new(0, -(px + 4), 0.5, 0)
	return i
end

-- 마스코트 피조: mascot_sheet 의 한 포즈(가로 6칸). 시트가 없으면 mascot_tip, 그것도 없으면 nil
function UiKit.mascot(parent: Instance, pose: string, px: number): ImageLabel?
	local sheet = Images.get("mascot_sheet")
	if sheet then
		local n = Images.MascotPoses[pose] or 1
		local W = Images.MascotSheetSize
		local cell = Vector2.new(W.X / 6, W.Y)
		local i = Instance.new("ImageLabel")
		i.Name = "Mascot"
		i.BackgroundTransparency = 1
		i.Image = sheet
		i.ImageRectOffset = Vector2.new(cell.X * (n - 1), 0)
		i.ImageRectSize = cell
		i.ScaleType = Enum.ScaleType.Fit
		i.Size = UDim2.fromOffset(px * cell.X / cell.Y, px)
		i.Parent = parent
		return i
	end
	local i = UiKit.image(parent, "mascot_tip", UDim2.fromOffset(px, px))
	if i then
		i.Name = "Mascot"
	end
	return i
end

UiKit.isMobile = function(): boolean
	local UIS = game:GetService("UserInputService")
	return UIS.TouchEnabled and not UIS.KeyboardEnabled
end

return UiKit
