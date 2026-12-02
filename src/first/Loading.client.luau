--[[
	로딩 화면 (ReplicatedFirst): 남색 바탕 + loading 그림 + logo, 맵·HUD 가 준비되면 사라짐
	이미지 ID 는 src/shared/Images.luau 의 loading / logo. 없으면 글자 로고만.
]]
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local NAVY = Color3.fromRGB(27, 30, 58)
local PINK = Color3.fromRGB(255, 61, 127)
local CREAM = Color3.fromRGB(255, 244, 224)

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

local gui = Instance.new("ScreenGui")
gui.Name = "ParisLoading"
gui.IgnoreGuiInset = true
gui.ResetOnSpawn = false
gui.DisplayOrder = 100
gui.Parent = playerGui
ReplicatedFirst:RemoveDefaultLoadingScreen()

local bg = Instance.new("ImageLabel")
bg.Size = UDim2.fromScale(1, 1)
bg.BackgroundColor3 = NAVY
bg.BorderSizePixel = 0
bg.ScaleType = Enum.ScaleType.Crop
bg.Parent = gui

local title = Instance.new("TextLabel")
title.AnchorPoint = Vector2.new(0.5, 0.5)
title.Position = UDim2.fromScale(0.5, 0.4)
title.Size = UDim2.fromScale(0.8, 0.18)
title.BackgroundTransparency = 1
title.Font = Enum.Font.LuckiestGuy
title.TextScaled = true
title.TextColor3 = PINK
title.Text = "PAINT PARIS"
title.Rotation = -4
title.Parent = gui
local ts = Instance.new("UIStroke")
ts.Thickness = 6
ts.Color = NAVY
ts.Parent = title

local logo = Instance.new("ImageLabel")
logo.AnchorPoint = Vector2.new(0.5, 0.5)
logo.Position = UDim2.fromScale(0.5, 0.4)
logo.Size = UDim2.fromScale(0.55, 0.38)
logo.BackgroundTransparency = 1
logo.ScaleType = Enum.ScaleType.Fit
logo.Visible = false
logo.Parent = gui

-- 아래 1/3 진행 막대 (loading 그림이 비워 둔 자리)
local bar = Instance.new("Frame")
bar.AnchorPoint = Vector2.new(0.5, 0.5)
bar.Position = UDim2.fromScale(0.5, 0.8)
bar.Size = UDim2.new(0.4, 0, 0, 22)
bar.BackgroundColor3 = CREAM
bar.Parent = gui
Instance.new("UICorner", bar).CornerRadius = UDim.new(1, 0)
local bs = Instance.new("UIStroke")
bs.Thickness = 3
bs.Color = NAVY
bs.Parent = bar
local fill = Instance.new("Frame")
fill.Size = UDim2.fromScale(0, 1)
fill.BackgroundColor3 = PINK
fill.Parent = bar
Instance.new("UICorner", fill).CornerRadius = UDim.new(1, 0)
local tip = Instance.new("TextLabel")
tip.AnchorPoint = Vector2.new(0.5, 0)
tip.Position = UDim2.new(0.5, 0, 0.8, 22)
tip.Size = UDim2.fromOffset(400, 30)
tip.BackgroundTransparency = 1
tip.Font = Enum.Font.FredokaOne
tip.TextSize = 18
tip.TextColor3 = CREAM
tip.Text = "파리로 가는 중…"
tip.Parent = gui

local function setFill(a: number)
	TweenService:Create(fill, TweenInfo.new(0.4), { Size = UDim2.fromScale(a, 1) }):Play()
end

-- 이미지 (공유 모듈이 내려오면)
task.spawn(function()
	local shared = ReplicatedStorage:WaitForChild("ParisShared", 30)
	local mod = shared and shared:WaitForChild("Images", 10)
	if not mod then
		return
	end
	local ok, Images = pcall(require, mod)
	if not ok then
		return
	end
	local back = Images.get("loading")
	if back then
		bg.Image = back
	end
	local l = Images.get("logo")
	if l then
		logo.Image = l
		logo.Visible = true
		title.Visible = false
	end
end)

setFill(0.2)
if not game:IsLoaded() then
	game.Loaded:Wait()
end
setFill(0.5)
Workspace:WaitForChild("ParisMap", 120)
setFill(0.85)
playerGui:WaitForChild("ParisHud", 60) -- 시작 화면이 생기면 넘김
setFill(1)
task.wait(0.4)
local info = TweenInfo.new(0.5)
for _, o in gui:GetDescendants() do
	if o:IsA("ImageLabel") then
		TweenService:Create(o, info, { ImageTransparency = 1, BackgroundTransparency = 1 }):Play()
	elseif o:IsA("TextLabel") then
		TweenService:Create(o, info, { TextTransparency = 1 }):Play()
	elseif o:IsA("Frame") then
		TweenService:Create(o, info, { BackgroundTransparency = 1 }):Play()
	elseif o:IsA("UIStroke") then
		TweenService:Create(o, info, { Transparency = 1 }):Play()
	end
end
task.wait(0.55)
gui:Destroy()
