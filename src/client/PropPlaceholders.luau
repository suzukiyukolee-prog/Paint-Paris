--[[
	에셋이 아직 없을 때 쓰는 회색 박스 소품 모양. 1~6개 파트.
	모두 바닥 가운데가 원점(0,0,0), 정면은 -Z(로블록스 LookVector), 단위 스터드.
]]
-- 2D 이미지 (metro_sign, poster_1~4). 게임 밖(테스트)에서는 없음으로 처리
local Images: any = nil
local function image(id: string): string?
	if Images == nil then
		local ok, m = pcall(function()
			return require((game :: any):GetService("ReplicatedStorage"):WaitForChild("ParisShared"):WaitForChild("Images"))
		end)
		Images = if ok then m else false
	end
	return Images and Images.get(id) or nil
end

local Placeholders = {}

local GREEN = Color3.fromRGB(38, 66, 52) -- 파리 거리 시설물의 짙은 초록
local STONE = Color3.fromRGB(205, 196, 176)
local WOOD = Color3.fromRGB(122, 86, 58)
local BRONZE = Color3.fromRGB(70, 92, 78)
local GLASS = Color3.fromRGB(255, 228, 170)

local function add(model: Model, shape: string, size: Vector3, cf: CFrame, color: Color3, opts: { [string]: any }?)
	local p: BasePart
	if shape == "wedge" then
		p = Instance.new("WedgePart")
	else
		p = Instance.new("Part")
		if shape == "cyl" then
			p.Shape = Enum.PartType.Cylinder
		elseif shape == "ball" then
			p.Shape = Enum.PartType.Ball
		end
	end
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = (opts and opts.material) or Enum.Material.SmoothPlastic
	p.Anchored = true
	p.CanCollide = false -- 충돌은 PropCatalog.collider 상자 하나로만
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = not (opts and opts.noShadow)
	if opts and opts.transparency then
		p.Transparency = opts.transparency
	end
	p.Parent = model
	return p
end

local UP = CFrame.Angles(0, 0, math.pi / 2) -- 원기둥 축(X)을 세로로

local BUILD = {
	lamp = function(m, h)
		add(m, "cyl", Vector3.new(1.2, 1.1, 1.1), CFrame.new(0, 0.6, 0) * UP, GREEN)
		add(m, "cyl", Vector3.new(h - 2, 0.45, 0.45), CFrame.new(0, (h - 2) / 2, 0) * UP, GREEN)
		add(m, "block", Vector3.new(1.1, 1.8, 1.1), CFrame.new(0, h - 1.1, 0), GLASS, { material = Enum.Material.Neon, noShadow = true })
		add(m, "block", Vector3.new(1.4, 0.3, 1.4), CFrame.new(0, h - 0.05, 0), GREEN)
	end,
	tree = function(m, h)
		local trunk = h * 0.45
		add(m, "cyl", Vector3.new(trunk, 1.3, 1.3), CFrame.new(0, trunk / 2, 0) * UP, Color3.fromRGB(150, 140, 110), { material = Enum.Material.Wood })
		add(m, "ball", Vector3.new(h * 0.55, h * 0.55, h * 0.55), CFrame.new(0, h * 0.62, 0), Color3.fromRGB(96, 132, 70), { material = Enum.Material.Grass })
		add(m, "ball", Vector3.new(h * 0.38, h * 0.38, h * 0.38), CFrame.new(h * 0.12, h * 0.82, h * 0.05), Color3.fromRGB(108, 146, 78), { material = Enum.Material.Grass })
	end,
	bench = function(m, h)
		add(m, "block", Vector3.new(5.4, 0.3, 1.5), CFrame.new(0, h * 0.55, 0), WOOD, { noShadow = true })
		add(m, "block", Vector3.new(5.4, 1.1, 0.25), CFrame.new(0, h * 0.85, 0.7), WOOD, { noShadow = true })
		add(m, "block", Vector3.new(0.3, h * 0.55, 1.4), CFrame.new(-2.4, h * 0.27, 0), GREEN, { noShadow = true })
		add(m, "block", Vector3.new(0.3, h * 0.55, 1.4), CFrame.new(2.4, h * 0.27, 0), GREEN, { noShadow = true })
	end,
	metro = function(m, h)
		add(m, "block", Vector3.new(8, 0.05, 16), CFrame.new(0, 0.03, 1), Color3.fromRGB(30, 30, 34), { noShadow = true }) -- 계단 구멍 느낌
		add(m, "block", Vector3.new(0.3, 3.3, 17), CFrame.new(-4.4, 1.65, 1), GREEN)
		add(m, "block", Vector3.new(0.3, 3.3, 17), CFrame.new(4.4, 1.65, 1), GREEN)
		add(m, "cyl", Vector3.new(h, 0.4, 0.4), CFrame.new(-4.4, h / 2, -7.5) * UP, GREEN)
		add(m, "cyl", Vector3.new(h, 0.4, 0.4), CFrame.new(4.4, h / 2, -7.5) * UP, GREEN)
		local sign = add(m, "block", Vector3.new(9.2, 1.4, 0.3), CFrame.new(0, h - 1.2, -7.5), Color3.fromRGB(226, 214, 160))
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 30
		gui.LightInfluence = 1
		local signImg = image("metro_sign")
		if signImg then
			local i = Instance.new("ImageLabel")
			i.Size = UDim2.fromScale(1, 1)
			i.BackgroundTransparency = 1
			i.ScaleType = Enum.ScaleType.Stretch
			i.Image = signImg
			i.Parent = gui
		else
			local t = Instance.new("TextLabel")
			t.Size = UDim2.fromScale(1, 1)
			t.BackgroundTransparency = 1
			t.TextScaled = true
			t.Font = Enum.Font.Fondamento
			t.TextColor3 = GREEN
			t.Text = "METROPOLITAIN"
			t.Parent = gui
		end
		gui.Parent = sign
	end,
	morris = function(m, h)
		add(m, "cyl", Vector3.new(h * 0.78, 4.2, 4.2), CFrame.new(0, h * 0.39, 0) * UP, Color3.fromRGB(214, 200, 168))
		add(m, "cyl", Vector3.new(0.4, 4.6, 4.6), CFrame.new(0, h * 0.8, 0) * UP, GREEN)
		add(m, "ball", Vector3.new(4.4, 3, 4.4), CFrame.new(0, h * 0.85, 0), GREEN)
		add(m, "ball", Vector3.new(0.8, 0.8, 0.8), CFrame.new(0, h - 0.4, 0), GREEN)
		-- 포스터 (poster_1~4 중 있는 것) 앞뒤 두 장
		local posters = {}
		for n = 1, 4 do
			local src = image("poster_" .. n)
			if src then
				table.insert(posters, src)
			end
		end
		if #posters > 0 then
			local ph = h * 0.5
			local first = math.random(#posters)
			for side = 0, 1 do
				local board = add(
					m,
					"block",
					Vector3.new(ph / 2, ph, 0.1),
					CFrame.Angles(0, math.pi * side, 0) * CFrame.new(0, h * 0.4, -2.12),
					Color3.fromRGB(214, 200, 168),
					{ noShadow = true }
				)
				local d = Instance.new("Decal")
				d.Face = Enum.NormalId.Front
				d.Texture = posters[(first + side - 1) % #posters + 1]
				d.Parent = board
			end
		end
	end,
	wallace = function(m, h)
		add(m, "cyl", Vector3.new(h * 0.3, 2.2, 2.2), CFrame.new(0, h * 0.15, 0) * UP, GREEN)
		add(m, "cyl", Vector3.new(h * 0.45, 1.2, 1.2), CFrame.new(0, h * 0.52, 0) * UP, GREEN)
		add(m, "ball", Vector3.new(2.4, 1.6, 2.4), CFrame.new(0, h * 0.82, 0), GREEN)
	end,
	kiosk = function(m, h)
		add(m, "block", Vector3.new(7.6, h * 0.75, 7.6), CFrame.new(0, h * 0.375, 0), GREEN)
		add(m, "block", Vector3.new(5.6, h * 0.3, 0.2), CFrame.new(0, h * 0.45, -3.85), Color3.fromRGB(240, 232, 210), { noShadow = true })
		add(m, "ball", Vector3.new(8.6, h * 0.45, 8.6), CFrame.new(0, h * 0.8, 0), GREEN)
	end,
	terrace = function(m, h)
		for i = -1, 1 do
			local x = i * 4
			add(m, "cyl", Vector3.new(0.1, 2.2, 2.2), CFrame.new(x, h * 0.75, 0) * UP, Color3.fromRGB(70, 70, 74), { noShadow = true })
			add(m, "block", Vector3.new(1.4, h * 0.6, 1.4), CFrame.new(x - 1.4, h * 0.3, 1.2), Color3.fromRGB(176, 140, 92), { noShadow = true })
		end
	end,
	bike = function(m, h)
		add(m, "block", Vector3.new(24, 0.3, 0.6), CFrame.new(0, 0.6, 0.8), Color3.fromRGB(120, 124, 130), { noShadow = true })
		for i = -1.5, 1.5 do
			add(m, "block", Vector3.new(0.4, h, 5), CFrame.new(i * 5, h / 2, -0.8), Color3.fromRGB(150, 160, 150), { noShadow = true })
		end
	end,
	statue = function(m, h)
		add(m, "block", Vector3.new(4.5, h * 0.45, 4.5), CFrame.new(0, h * 0.225, 0), STONE)
		add(m, "block", Vector3.new(1.6, h * 0.5, 1.1), CFrame.new(0, h * 0.7, 0), BRONZE, { material = Enum.Material.Metal })
		add(m, "ball", Vector3.new(1, 1, 1), CFrame.new(0, h * 0.97, 0), BRONZE, { material = Enum.Material.Metal })
	end,
	fountain = function(m, h)
		add(m, "cyl", Vector3.new(h * 0.35, 12, 12), CFrame.new(0, h * 0.175, 0) * UP, STONE)
		add(m, "cyl", Vector3.new(0.1, 11, 11), CFrame.new(0, h * 0.33, 0) * UP, Color3.fromRGB(80, 140, 170), { transparency = 0.3, noShadow = true })
		add(m, "cyl", Vector3.new(h, 1.6, 1.6), CFrame.new(0, h / 2, 0) * UP, STONE)
	end,
	bouquiniste = function(m, h)
		add(m, "block", Vector3.new(6, h * 0.8, 2.2), CFrame.new(0, h * 0.4, 0), GREEN, { noShadow = true })
		add(m, "wedge", Vector3.new(6, h * 0.25, 2.2), CFrame.new(0, h * 0.92, 0), GREEN, { noShadow = true })
	end,
}

-- 소품 회색 박스 모델 (WorldPivot = 바닥 가운데)
function Placeholders.Build(kind: string, spec): Model?
	local build = BUILD[kind]
	if not build then
		return nil
	end
	local m = Instance.new("Model")
	m.Name = kind
	build(m, spec.height)
	m.WorldPivot = CFrame.new()
	return m
end

Placeholders.Kinds = BUILD

return Placeholders
