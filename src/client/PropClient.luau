--[[
	거리 소품 표시 (이 화면에만). 서버에는 소품 파트가 하나도 없습니다.
	- 카메라 근처(약 320스터드) 칸의 소품만 만들고, 멀어지면 지웁니다.
	- ReplicatedStorage.ParisPropAssets 안에 종류 이름(lamp, tree, …)의 Model 이 있으면
	  그 에셋을 PropCatalog.height 에 맞춰 크기 조절해서 쓰고, 없으면 회색 박스 모양을 씁니다.
	- 충돌은 소품마다 보이지 않는 상자 하나(PropCatalog.collider). 내 캐릭터만 부딪힙니다.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Ground = require(script.Parent:WaitForChild("Ground"))

local PropClient = {}

local CELL = 96
local SHOW = 320
local HIDE = 420
local PER_FRAME = 40

local function prepareAsset(src: Model, kind: string, spec): Model
	local model = src:Clone()
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.CastShadow = spec.shadow
		elseif d:IsA("Script") or d:IsA("LocalScript") then
			d:Destroy() -- 에셋 안 스크립트는 실행하지 않음
		end
	end
	local _, size = model:GetBoundingBox()
	local target = model:GetAttribute("TargetHeight")
	target = if typeof(target) == "number" then target else spec.height
	local mul = model:GetAttribute("ScaleMultiplier")
	mul = if typeof(mul) == "number" then mul else 1
	if size.Y > 0.01 then
		model:ScaleTo(model:GetScale() * target / size.Y * mul)
	end
	local bcf, bsize = model:GetBoundingBox()
	local yaw = model:GetAttribute("YawOffset")
	yaw = if typeof(yaw) == "number" then math.rad(yaw) else 0
	model.WorldPivot = CFrame.new(bcf.Position - Vector3.new(0, bsize.Y / 2, 0)) * CFrame.Angles(0, yaw, 0)
	model.Name = kind
	return model
end

function PropClient.Start(catalog, placeholders, data)
	local folder = Instance.new("Folder")
	folder.Name = "PropsLocal"
	folder.Parent = Workspace
	local assets = ReplicatedStorage:FindFirstChild("ParisPropAssets")

	-- 종류별 원본 모델 (에셋 → 없으면 회색 박스) + 충돌 상자
	local templates: { [string]: Model | false } = {}
	local function template(kind: string): Model?
		local t = templates[kind]
		if t ~= nil then
			return t or nil
		end
		local spec = catalog[kind]
		local model: Model? = nil
		if spec then
			local src = assets and assets:FindFirstChild(kind)
			if src and src:IsA("Model") then
				local ok, result = pcall(prepareAsset, src, kind, spec)
				if ok then
					model = result
				else
					warn(("[Props] %s 에셋 준비 실패, 회색 박스로 대신: %s"):format(kind, tostring(result)))
				end
			end
			if not model then
				model = placeholders.Build(kind, spec)
			end
			if model and spec.collider then
				local c = spec.collider
				local box = Instance.new("Part")
				box.Name = "Collider"
				box.Size = Vector3.new(c[1], c[2], c[3])
				box.CFrame = model.WorldPivot * CFrame.new(0, c[2] / 2, 0)
				box.Anchored = true
				box.Transparency = 1
				box.CanCollide = true
				box.CanQuery = false
				box.CanTouch = false
				box.CastShadow = false
				box.Parent = model
			end
		end
		templates[kind] = model or false
		return model
	end

	-- 칸(96스터드)별로 묶기
	type Item = { kind: string, x: number, z: number, yaw: number, y: number }
	local buckets: { [string]: { Item } } = {}
	local centers: { [string]: Vector3 } = {}
	local total = 0
	for kind, arr in data do
		local spec = catalog[kind]
		if spec then
			for i = 1, #arr - 2, 3 do
				local x, z = arr[i], arr[i + 1]
				local cx, cz = math.floor(x / CELL), math.floor(z / CELL)
				local key = cx .. "," .. cz
				local b = buckets[key]
				if not b then
					b = {}
					buckets[key] = b
					centers[key] = Vector3.new((cx + 0.5) * CELL, 0, (cz + 0.5) * CELL)
				end
				table.insert(b, { kind = kind, x = x, z = z, yaw = arr[i + 2], y = spec.baseY })
				total += 1
			end
		end
	end
	PropClient.Total = total

	local live: { [string]: Folder } = {}
	local queue: { string } = {}
	local queued: { [string]: boolean } = {}
	PropClient.LiveCount = 0

	local function spawnBucket(key: string)
		local f = Instance.new("Folder")
		f.Name = key
		local pending = {}
		for _, it in buckets[key] do
			local t = template(it.kind)
			if t then
				local m = t:Clone()
				-- 땅에 놓는 소품(baseY 0)은 실제 바닥 높이에 맞춤 (다리·에셋 바닥에서 묻히지 않게)
				local gy, found = 0, true
				if it.y == 0 then
					gy, found = Ground.At(it.x, it.z)
				end
				m:PivotTo(CFrame.new(it.x, it.y + gy, it.z) * CFrame.Angles(0, it.yaw, 0))
				m.Parent = f
				PropClient.LiveCount += 1
				if not found then
					table.insert(pending, { m = m, it = it }) -- 바닥이 아직 안 불러와졌으면 나중에 다시
				end
			end
		end
		f.Parent = folder
		live[key] = f
		if #pending > 0 then
			task.delay(3, function()
				for _, e in pending do
					if e.m.Parent then
						local gy, found = Ground.At(e.it.x, e.it.z)
						if found and math.abs(gy) > 0.05 then
							e.m:PivotTo(CFrame.new(e.it.x, e.it.y + gy, e.it.z) * CFrame.Angles(0, e.it.yaw, 0))
						end
					end
				end
			end)
		end
	end

	-- 0.4초마다 가까운 칸 확인
	task.spawn(function()
		while true do
			local cam = Workspace.CurrentCamera.CFrame.Position
			local flat = Vector3.new(cam.X, 0, cam.Z)
			local r = math.ceil(SHOW / CELL)
			local ccx, ccz = math.floor(cam.X / CELL), math.floor(cam.Z / CELL)
			for i = -r, r do
				for j = -r, r do
					local key = (ccx + i) .. "," .. (ccz + j)
					if buckets[key] and not live[key] and not queued[key] and (centers[key] - flat).Magnitude < SHOW then
						queued[key] = true
						table.insert(queue, key)
					end
				end
			end
			for key, f in live do
				if (centers[key] - flat).Magnitude > HIDE then
					PropClient.LiveCount -= #buckets[key]
					f:Destroy()
					live[key] = nil
				end
			end
			task.wait(0.4)
		end
	end)

	-- 한 프레임에 너무 많이 만들지 않게 나눠서
	RunService.Heartbeat:Connect(function()
		local made = 0
		while #queue > 0 and made < PER_FRAME do
			local key = table.remove(queue, 1)
			queued[key] = nil
			if not live[key] then
				spawnBucket(key)
				made += #buckets[key]
			end
		end
	end)
end

return PropClient
