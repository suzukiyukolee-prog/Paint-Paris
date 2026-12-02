--[[
	브랜드 UI 조각 (docs/BRAND.md): 크림 바탕 + 남색 굵은 외곽선 + 살짝 기운 스티커, 통통 튀는 등장
	제목 LuckiestGuy · 본문 FredokaOne (한글은 로블록스 기본 글꼴로 자동 대체)
]]
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local UiKit = {}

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

UiKit.isMobile = function(): boolean
	local UIS = game:GetService("UserInputService")
	return UIS.TouchEnabled and not UIS.KeyboardEnabled
end

return UiKit
