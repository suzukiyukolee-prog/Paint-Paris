--[[
	건물 외벽 디테일 (이 화면에만, 카메라 근처 벽만): 1층 셔터·창·층 띠·발코니·망사르드 지붕.
	- 서버 맵 파트는 그대로 두고, 바깥 면(+X)에 얇은 장식 파트를 덧붙입니다. 모두 CanQuery=false 라 칠하기 조준에 걸리지 않아요.
	- ReplicatedStorage.ParisFacadeAssets 에 GroundBay·FloorBay·RoofBay 모델이 모두 있으면 회색 박스 대신
	  그 모듈을 칸(4m)마다 이어 붙입니다 (docs/ASSETS.md 4장).
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local FacadeClient = { LiveWalls = 0, LiveParts = 0 }

local CELL = 96
local PER_FRAME = 6 -- 한 프레임에 꾸미는 벽 수

local LOOK = {
	shutter = { Color3.fromRGB(176, 180, 184), Enum.Material.Metal },
	cornice = { Color3.fromRGB(226, 214, 190), Enum.Material.Limestone },
	glass = { Color3.fromRGB(46, 56, 70), Enum.Material.Glass },
	band = { Color3.fromRGB(230, 220, 198), Enum.Material.Limestone },
	slab = { Color3.fromRGB(220, 208, 184), Enum.Material.Limestone },
	rail = { Color3.fromRGB(28, 30, 32), Enum.Material.Metal },
	mansard = { Color3.fromRGB(110, 123, 139), Enum.Material.Slate },
}

local function prepModule(src: Instance?): Model?
	if not (src and src:IsA("Model")) then
		return nil
	end
	local m = src:Clone()
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
		elseif d:IsA("Script") or d:IsA("LocalScript") then
			d:Destroy()
		end
	end
	return m
end

function FacadeClient.Start(FacadeKit, settings)
	local map = Workspace:WaitForChild("ParisMap")
	local folder = Instance.new("Folder")
	folder.Name = "FacadeLocal"
	folder.Parent = Workspace

	local mobile = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	local SHOW = if mobile then settings.ShowMobile else settings.Show
	local HIDE = SHOW + 80

	-- 모듈 에셋 (세 개가 다 있어야 씀)
	local assets = ReplicatedStorage:FindFirstChild("ParisFacadeAssets")
	local modules = nil
	if assets then
		local g, f, r = prepModule(assets:FindFirstChild("GroundBay")), prepModule(assets:FindFirstChild("FloorBay")), prepModule(assets:FindFirstChild("RoofBay"))
		if g and f and r then
			modules = { g = g, f = f, r = r }
		end
	end

	-- 벽 목록 (칸별)
	local buckets: { [string]: { BasePart } } = {}
	local centers: { [string]: Vector3 } = {}
	local known: { [BasePart]: boolean } = {}
	local index
	local watching: { [BasePart]: boolean } = {}
	index = function(d: Instance)
		-- 표시가 나중에 붙는 벽(서버가 시작하면서 표시)도 놓치지 않게 지켜봄
		if d:IsA("BasePart") and not d:GetAttribute("Facade") and not watching[d] and d.Parent and d.Parent.Name == "Landmarks" then
			watching[d] = true
			d:GetAttributeChangedSignal("Facade"):Once(function()
				index(d)
			end)
		end
		if d:IsA("BasePart") and d:GetAttribute("Facade") and not known[d] then
			known[d] = true
			local p = d.Position
			local cx, cz = math.floor(p.X / CELL), math.floor(p.Z / CELL)
			local key = cx .. "," .. cz
			if not buckets[key] then
				buckets[key] = {}
				centers[key] = Vector3.new((cx + 0.5) * CELL, 0, (cz + 0.5) * CELL)
			end
			table.insert(buckets[key], d)
		end
	end
	for _, d in map:GetDescendants() do
		index(d)
	end
	map.DescendantAdded:Connect(index)

	local function placeModule(parent: Instance, src: Model, cf: CFrame, width: number, _height: number)
		local m = src:Clone()
		local _, size = m:GetBoundingBox()
		if size.X > 0.01 then
			m:ScaleTo(m:GetScale() * width / size.X)
		end
		local bcf, bsize = m:GetBoundingBox()
		local pivotOffset = m:GetPivot():ToObjectSpace(bcf)
		-- 모듈 바닥 가운데를 cf 위치에, 정면(-Z)이 벽 바깥(+X)을 보게
		local target = cf * CFrame.new(0, bsize.Y / 2, 0)
		m:PivotTo(target * pivotOffset:Inverse())
		m.Parent = parent
		return bsize.Y
	end

	local function decorate(wall: BasePart): Folder
		local f = Instance.new("Folder")
		local s, cf = wall.Size, wall.CFrame
		local n = 0
		if modules then
			-- 칸마다: 1층 → 위층 반복 → 지붕
			local zs, floors = FacadeKit.Bays(s.Z, s.Y, s.X)
			local out = cf * CFrame.new(s.X / 2, -s.Y / 2, 0) * CFrame.Angles(0, -math.pi / 2, 0) -- 정면(-Z) = 벽 +X
			for _, z in zs do
				local base = out * CFrame.new(-z, 0, 0)
				local y = placeModule(f, modules.g, base, FacadeKit.Bay, FacadeKit.Ground)
				for _ = 1, floors do
					y += placeModule(f, modules.f, base * CFrame.new(0, y, 0), FacadeKit.Bay, FacadeKit.Floor)
				end
				placeModule(f, modules.r, base * CFrame.new(0, s.Y, 0), FacadeKit.Bay, FacadeKit.Mansard)
				n += 2 + floors
			end
		else
			for _, pc in FacadeKit.Pieces(s.Z, s.Y, s.X) do
				local kind = pc[1]
				local look = LOOK[kind]
				local p = Instance.new("Part")
				p.Size = Vector3.new(pc[5], pc[6], pc[7])
				p.CFrame = cf * CFrame.new(pc[2], pc[3], pc[4]) * CFrame.Angles(0, 0, pc[8])
				p.Color = look[1]
				p.Material = look[2]
				p.Anchored = true
				p.CanCollide = kind == "mansard" -- 지붕판만 막음 (점프로 올라가도 안 빠지게)
				p.CanQuery = false
				p.CanTouch = false
				p.CastShadow = kind == "slab" or kind == "mansard" or kind == "cornice"
				if kind == "glass" then
					p.Reflectance = 0.15
				end
				p.Parent = f
				n += 1
			end
		end
		f:SetAttribute("Parts", n)
		f.Parent = folder
		return f
	end

	local live: { [BasePart]: Folder } = {}
	local queue: { BasePart } = {}
	local queued: { [BasePart]: boolean } = {}

	task.spawn(function()
		while true do
			local cam = Workspace.CurrentCamera.CFrame.Position
			local flat = Vector3.new(cam.X, 0, cam.Z)
			local r = math.ceil(SHOW / CELL) + 1
			local ccx, ccz = math.floor(cam.X / CELL), math.floor(cam.Z / CELL)
			for i = -r, r do
				for j = -r, r do
					local key = (ccx + i) .. "," .. (ccz + j)
					local list = buckets[key]
					if list and (centers[key] - flat).Magnitude < SHOW + CELL then
						for _, wall in list do
							if not live[wall] and not queued[wall] and wall.Parent then
								local wp = wall.Position
								if (Vector3.new(wp.X, 0, wp.Z) - flat).Magnitude < SHOW then
									queued[wall] = true
									table.insert(queue, wall)
								end
							end
						end
					end
				end
			end
			for wall, f in live do
				local wp = wall.Position
				if not wall.Parent or (Vector3.new(wp.X, 0, wp.Z) - flat).Magnitude > HIDE then
					FacadeClient.LiveParts -= (f:GetAttribute("Parts") or 0)
					FacadeClient.LiveWalls -= 1
					f:Destroy()
					live[wall] = nil
				end
			end
			-- 가까운 벽부터
			table.sort(queue, function(a, b)
				return (a.Position - cam).Magnitude < (b.Position - cam).Magnitude
			end)
			task.wait(0.5)
		end
	end)

	RunService.Heartbeat:Connect(function()
		local made = 0
		while #queue > 0 and made < PER_FRAME do
			local wall = table.remove(queue, 1)
			queued[wall] = nil
			if wall.Parent and not live[wall] then
				local f = decorate(wall)
				live[wall] = f
				FacadeClient.LiveWalls += 1
				FacadeClient.LiveParts += (f:GetAttribute("Parts") or 0)
				made += 1
			end
		end
	end)
end

return FacadeClient
