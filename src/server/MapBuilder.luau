--[[
	파리 회색 박스 맵 빌더.
	data = { meta, blocks, heroes, river, terrain, slots } (src/data 모듈들)
	env  = { workspace, terrain, assets(Folder|nil), yield(function|nil) }
	로블록스 서버 / Studio 명령줄 / Lune 테스트에서 모두 같은 코드로 동작하도록
	서비스 접근은 env 로만 받습니다.
]]
local MapBuilder = {}

local THICK = 1.5 -- 벽 두께
local QUAY_THICK = 3
local PARAPET_H = 3 -- 1m
local DECK_THICK = 3

local UP = Vector3.new(0, 1, 0)

-- dir 방향을 보는 CFrame (정면 = dir, RightVector = dir × 위).
-- CFrame.lookAt 대신 씀: Lune 0.10.4 의 lookAt 은 정확히 -Z 를 볼 때 반대로 뒤집혀서
-- Lune 으로 미리 만든 맵(tools/prebuild_map.luau)의 벽 방향이 틀어졌어요.
local function faceAlong(pos: Vector3, dir: Vector3): CFrame
	local look = dir.Unit
	local right = look:Cross(UP)
	if right.Magnitude < 1e-6 then
		right = Vector3.new(1, 0, 0)
	end
	right = right.Unit
	return CFrame.fromMatrix(pos, right, right:Cross(look))
end
MapBuilder.faceAlong = faceAlong

local function hash01(x: number, z: number): number
	local n = math.floor(x * 7.13 + z * 3.71)
	n = (n * 1103515245 + 12345) % 2147483648
	return n / 2147483648
end

type Ctx = {
	cfg: any,
	tiles: { [string]: Model },
	root: Model,
	groups: { [string]: Model },
	count: number,
	yield: (() -> ())?,
	lastYield: number,
}

local function maybeYield(ctx: Ctx)
	if ctx.yield and os.clock() - ctx.lastYield > 0.25 then
		ctx.yield()
		ctx.lastYield = os.clock()
	end
end

local function tileFor(ctx: Ctx, x: number, z: number): Model
	local size = ctx.cfg.TileSize
	local key = math.floor(x / size) .. "_" .. math.floor(z / size)
	local tile = ctx.tiles[key]
	if not tile then
		tile = Instance.new("Model")
		tile.Name = "Tile_" .. key
		pcall(function()
			-- 스트리밍 켜진 경우: 멀리 있는 타일을 가벼운 대체 메시로 표시
			(tile :: any).LevelOfDetail = Enum.ModelLevelOfDetail.StreamingMesh
		end)
		tile.Parent = ctx.groups.City
		ctx.tiles[key] = tile
	end
	return tile
end

local function group(ctx: Ctx, name: string): Model
	local g = ctx.groups[name]
	if not g then
		g = Instance.new("Model")
		g.Name = name
		g.Parent = ctx.root
		ctx.groups[name] = g
	end
	return g
end

local function finishPart(ctx: Ctx, p: BasePart, color: Color3, material: Enum.Material, parent: Instance, shadow: boolean)
	p.Anchored = true
	p.CanTouch = false
	p.CastShadow = shadow
	p.Color = color
	p.Material = material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	ctx.count += 1
	maybeYield(ctx)
end

-- 선분 (ax,az)→(bx,bz) 를 따라 세운 벽. y0~y1, 두께 t, 양 끝을 t/2 늘려 모서리를 닫음
local function wall(ctx: Ctx, ax: number, az: number, bx: number, bz: number, y0: number, y1: number, t: number, color: Color3, material: Enum.Material, parent: Instance?, shadow: boolean?): BasePart?
	local dx, dz = bx - ax, bz - az
	local len = math.sqrt(dx * dx + dz * dz)
	if len < 0.05 or y1 - y0 < 0.05 then
		return nil
	end
	local mid = Vector3.new((ax + bx) / 2, (y0 + y1) / 2, (az + bz) / 2)
	local p = Instance.new("Part")
	p.Size = Vector3.new(t, y1 - y0, len + t)
	p.CFrame = faceAlong(mid, Vector3.new(dx, 0, dz))
	finishPart(ctx, p, color, material, parent or tileFor(ctx, mid.X, mid.Z), shadow ~= false)
	return p
end

-- 삼각형 하나를 쐐기 2개로 (잘 알려진 EgoMoose 방식). 두께는 삼각형 면 기준 양쪽으로 t/2
local function triangle(ctx: Ctx, a: Vector3, b: Vector3, c: Vector3, t: number, color: Color3, material: Enum.Material, parent: Instance)
	local ab, ac, bc = b - a, c - a, c - b
	local abd, acd, bcd = ab:Dot(ab), ac:Dot(ac), bc:Dot(bc)
	if abd > acd and abd > bcd then
		c, a = a, c
	elseif acd > bcd and acd > abd then
		a, b = b, a
	end
	ab, ac, bc = b - a, c - a, c - b
	local n = ac:Cross(ab)
	if n.Magnitude < 1e-4 or bc.Magnitude < 1e-4 then
		return
	end
	local right = n.Unit
	local up = bc:Cross(right).Unit
	local back = bc.Unit
	local height = math.abs(ab:Dot(up))
	if height < 0.02 then
		return
	end
	local w1 = Instance.new("WedgePart")
	w1.Size = Vector3.new(t, height, math.abs(ab:Dot(back)))
	w1.CFrame = CFrame.fromMatrix((a + b) / 2, right, up, back)
	finishPart(ctx, w1, color, material, parent, false)
	local w2 = Instance.new("WedgePart")
	w2.Size = Vector3.new(t, height, math.abs(ac:Dot(back)))
	w2.CFrame = CFrame.fromMatrix((a + c) / 2, -right, up, -back)
	finishPart(ctx, w2, color, material, parent, false)
end

-- 평평한 다각형(지붕·다리 상판): flat = {x,z,...}, tris = 1부터 시작하는 꼭짓점 번호
local function flatPolygon(ctx: Ctx, flat: { number }, tris: { number }, topY: number, t: number, color: Color3, material: Enum.Material, parent: Instance)
	local y = topY - t / 2
	for i = 1, #tris - 2, 3 do
		local i1, i2, i3 = tris[i], tris[i + 1], tris[i + 2]
		local a = Vector3.new(flat[i1 * 2 - 1], y, flat[i1 * 2])
		local b = Vector3.new(flat[i2 * 2 - 1], y, flat[i2 * 2])
		local c = Vector3.new(flat[i3 * 2 - 1], y, flat[i3 * 2])
		triangle(ctx, a, b, c, t, color, material, parent)
	end
end

-------------------------------------------------------------------------- 지형
local function buildTerrain(ctx: Ctx, data, terrain)
	local meta = data.meta
	local cfg = ctx.cfg
	local lv = meta.levels
	for name, color in cfg.TerrainColors do
		pcall(function()
			terrain:SetMaterialColor((Enum.Material :: any)[name], color)
		end)
	end
	pcall(function()
		terrain.WaterColor = cfg.Water.Color
		terrain.WaterTransparency = cfg.Water.Transparency
		terrain.WaterReflectance = cfg.Water.Reflectance
		terrain.WaterWaveSize = cfg.Water.WaveSize
		terrain.WaterWaveSpeed = cfg.Water.WaveSpeed
		terrain.Decoration = false -- 풀잎 장식 끄기 (성능)
	end)

	local function fill(x0: number, z0: number, x1: number, z1: number, y0: number, y1: number, mat: Enum.Material)
		terrain:FillBlock(
			CFrame.new((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
			Vector3.new(x1 - x0, y1 - y0, z1 - z0),
			mat
		)
		maybeYield(ctx)
	end

	-- 바닥 전체 = 보도 (윗면 y=0). 큰 영역은 나눠서 채움
	local cell = meta.cell
	local hx = math.ceil(meta.halfX / cell) * cell + cell * 8
	local hz = math.ceil(meta.halfZ / cell) * cell + cell * 8
	local step = 512
	local x = -hx
	while x < hx do
		local z = -hz
		while z < hz do
			fill(x, z, math.min(x + step, hx), math.min(z + step, hz), -8, 0, Enum.Material.Pavement)
			z += step
		end
		x += step
	end

	for _, r in data.terrain do
		local kind, x0, z0, x1, z1 = r[1], r[2], r[3], r[4], r[5]
		if kind == 4 then
			fill(x0, z0, x1, z1, -4, 0, Enum.Material.Asphalt)
		elseif kind == 3 then
			fill(x0, z0, x1, z1, -4, 0, Enum.Material.Grass)
		elseif kind == 1 then -- 아래 강변 산책로
			fill(x0, z0, x1, z1, -8, 0, Enum.Material.Air)
			fill(x0, z0, x1, z1, lv.bottom, lv.berge, Enum.Material.Cobblestone)
		elseif kind == 2 then -- 센강 물
			fill(x0, z0, x1, z1, -8, 0, Enum.Material.Air)
			fill(x0, z0, x1, z1, lv.bottom - 4, lv.bottom, Enum.Material.Mud)
			fill(x0, z0, x1, z1, lv.bottom, lv.water, Enum.Material.Water)
		end
	end
end

-------------------------------------------------------------------------- 건물
local function buildBlocks(ctx: Ctx, data)
	local cfg = ctx.cfg
	local facades = cfg.Colors.Facades
	local roofsAll = cfg.Roofs == "all"
	for _, chunk in data.blocks do
		for _, b in chunk do
			local w = b.w
			for i = 1, #w - 4, 5 do
				local ax, az, bx, bz, h = w[i], w[i + 1], w[i + 2], w[i + 3], w[i + 4]
				local color = facades[1 + math.floor(hash01(ax, az) * #facades) % #facades]
				local p = wall(ctx, ax, az, bx, bz, 0, h, THICK, color, Enum.Material.Limestone)
				if p then
					-- 나중에 외벽 모듈(오스만 양식 등)로 바꿀 자리 표시
					p:SetAttribute("Facade", true)
					p:SetAttribute("Paintable", true)
				end
			end
			if roofsAll and b.t and #b.t >= 3 then
				local cx, cz = b.r[1], b.r[2]
				flatPolygon(ctx, b.r, b.t, b.h, 1, cfg.Colors.Roof, Enum.Material.Slate, tileFor(ctx, cx, cz))
			end
		end
	end
end

local function inSlot(s, x: number, z: number): boolean
	local c, sn = math.cos(s.yaw), math.sin(s.yaw)
	local dx, dz = x - s.x, z - s.z
	local u = dx * c - dz * sn
	local v = dx * sn + dz * c
	return math.abs(u) <= s.sx / 2 * 1.02 + 1 and math.abs(v) <= s.sz / 2 * 1.02 + 1
end

-- 이 랜드마크 조각이 에셋으로 교체된 슬롯에 속하는지.
-- 이름 있는 건물은 같은 이름의 슬롯만, 이름 없는 조각(탑 등)은 자기를 감싸는 슬롯 중 하나라도 교체되면 생략
local function isReplaced(data, b, replaced: { [string]: boolean }): boolean
	if b.n then
		for _, s in data.slots do
			if s.name == b.n then
				return replaced[s.id] == true
			end
		end
		return false
	end
	for _, s in data.slots do
		if replaced[s.id] and inSlot(s, b.r[1], b.r[2]) then
			return true
		end
	end
	return false
end

local function buildHeroes(ctx: Ctx, data, replaced: { [string]: boolean })
	local cfg = ctx.cfg
	local parent = group(ctx, "Landmarks")
	local roofs = cfg.Roofs ~= "none"
	for _, b in data.heroes do
		-- 에셋으로 교체된 랜드마크 자리면 회색 박스 생략
		if not isReplaced(data, b, replaced) then
			local y0 = b.m or 0
			local w = b.w
			for i = 1, #w - 4, 5 do
				local p = wall(ctx, w[i], w[i + 1], w[i + 2], w[i + 3], y0, w[i + 4], THICK, cfg.Colors.Landmark, Enum.Material.Limestone, parent)
				if p then
					p:SetAttribute("Paintable", true)
				end
			end
			if roofs and #b.t >= 3 then
				flatPolygon(ctx, b.r, b.t, b.h, 1, cfg.Colors.Roof, Enum.Material.Slate, parent)
			end
		end
	end
end

-------------------------------------------------------------------------- 강·다리
local function buildRiver(ctx: Ctx, data, replacedBridges: { [string]: boolean })
	local cfg = ctx.cfg
	local lv = data.meta.levels
	local river = data.river
	local quay = group(ctx, "Quays")
	for _, q in river.quayWalls do
		local p = wall(ctx, q[1], q[2], q[3], q[4], lv.berge, 0, QUAY_THICK, cfg.Colors.Quay, Enum.Material.Limestone, quay)
		if p then
			p:SetAttribute("QuayWall", true)
			p:SetAttribute("Paintable", true)
		end
	end
	for _, q in river.parapets do
		local p = wall(ctx, q[1], q[2], q[3], q[4], 0, PARAPET_H, 1.5, cfg.Colors.Quay, Enum.Material.Limestone, quay, false)
		if p then
			p:SetAttribute("Paintable", true)
		end
	end
	local bridges = group(ctx, "Bridges")
	-- 에셋으로 바뀐 다리: 상판·난간은 보이지 않는 발판으로 남겨서 그대로 걸어 다님
	local hidden = Instance.new("Model")
	hidden.Name = "BridgeColliders"
	hidden.Parent = bridges
	local function bridgeParent(n: string?): Instance
		return if n and replacedBridges[n] then hidden else bridges
	end
	for _, bp in river.bridgeParapets or {} do
		local q = bp.p
		local p = wall(ctx, q[1], q[2], q[3], q[4], 0, PARAPET_H, 1.5, cfg.Colors.Quay, Enum.Material.Limestone, bridgeParent(bp.n), false)
		if p and not (bp.n and replacedBridges[bp.n]) then
			p:SetAttribute("Paintable", true)
		end
	end
	for _, r in river.ramps do
		local top = Vector3.new(r.a[1], 0, r.a[2])
		local bottom = Vector3.new(r.b[1], lv.berge, r.b[2])
		local p = Instance.new("Part")
		p.Size = Vector3.new(10, 1, (bottom - top).Magnitude)
		p.CFrame = faceAlong((top + bottom) / 2, bottom - top) * CFrame.new(0, -0.5, 0)
		finishPart(ctx, p, cfg.Colors.Ramp, Enum.Material.Cobblestone, quay, false)
	end

	for _, d in river.decks do
		local ax, az, bx, bz = d.p[1], d.p[2], d.p[3], d.p[4]
		local dx, dz = bx - ax, bz - az
		local len = math.sqrt(dx * dx + dz * dz)
		if len > 0.1 then
			local mid = Vector3.new((ax + bx) / 2, -DECK_THICK / 2, (az + bz) / 2)
			local p = Instance.new("Part")
			p.Size = Vector3.new(d.w, DECK_THICK, len + 2)
			p.CFrame = faceAlong(mid, Vector3.new(dx, 0, dz))
			finishPart(ctx, p, cfg.Colors.Bridge, Enum.Material.Limestone, bridgeParent(d.n), true)
		end
	end
	for _, s in river.shapes do
		-- 다리 윤곽(구멍 포함 가능): 꼭짓점을 이어 붙인 평면 배열로
		local flat = {}
		for _, ring in s.r do
			for _, v in ring do
				table.insert(flat, v)
			end
		end
		flatPolygon(ctx, flat, s.t, 0, DECK_THICK, cfg.Colors.Bridge, Enum.Material.Limestone, bridgeParent(s.n))
	end
	for _, d in hidden:GetDescendants() do
		if d:IsA("BasePart") then
			d.Transparency = 1
			d.CastShadow = false
		end
	end
end

-------------------------------------------------------------------------- 스케이트 스팟 (렛지·레일·킥커·매뉴얼 패드)
local SPOT_LOOK = {
	ledge = { Color3.fromRGB(150, 150, 158), Enum.Material.Granite },
	rail = { Color3.fromRGB(60, 64, 72), Enum.Material.Metal },
	post = { Color3.fromRGB(60, 64, 72), Enum.Material.Metal },
	pad = { Color3.fromRGB(196, 192, 184), Enum.Material.Concrete },
	kicker = { Color3.fromRGB(176, 130, 86), Enum.Material.WoodPlanks },
}
local function buildSpots(ctx: Ctx, data, SpotLayout)
	if not (SpotLayout and data.mapInfo and data.mapInfo.spots) then
		return
	end
	local parent = group(ctx, "SkateSpots")
	for _, spot in data.mapInfo.spots do
		local m = Instance.new("Model")
		m.Name = spot.id
		m:SetAttribute("SpotName", spot.ko)
		m.Parent = parent
		for _, e in SpotLayout.Elements(spot) do
			local look = SPOT_LOOK[e.kind] or SPOT_LOOK.ledge
			local p = Instance.new("Part")
			p.Name = e.kind
			if e.kind == "kicker" then
				local a = Vector3.new(e.ax, e.ay, e.az)
				local b = Vector3.new(e.bx, e.by, e.bz)
				p.Size = Vector3.new(e.w, 1, (b - a).Magnitude)
				p.CFrame = faceAlong((a + b) / 2, b - a) * CFrame.new(0, -0.5, 0)
				-- 높은 쪽 뒤판 (틈 막기)
				local back = Instance.new("Part")
				back.Name = "kickerBack"
				back.Size = Vector3.new(e.w, e.by, 0.6)
				back.CFrame = faceAlong(Vector3.new(e.bx, e.by / 2, e.bz), b - a) * CFrame.new(0, 0, -0.3)
				finishPart(ctx, back, look[1], look[2], m, true)
			else
				if e.kind == "ledge" then
					-- 그림판 규칙(로컬 X = 두께, Z = 길이)에 맞게 90도 돌려 세움 → 긴 옆면 두 곳에 그림
					p.Size = Vector3.new(e.sz, e.sy, e.sx)
					p.CFrame = CFrame.new(e.cx, e.cy, e.cz) * CFrame.Angles(0, math.pi / 2, 0)
					p:SetAttribute("Paintable", true)
				else
					p.Size = Vector3.new(e.sx, e.sy, e.sz)
					p.CFrame = CFrame.new(e.cx, e.cy, e.cz)
				end
			end
			p:SetAttribute("SpotPart", e.kind)
			finishPart(ctx, p, look[1], look[2], m, true)
		end
	end
end

-------------------------------------------------------------------------- 랜드마크·다리 슬롯 (Tripo 에셋)
-- 에셋 모델을 슬롯 바닥 넓이에 맞춰 크기·방향을 정하고, 바닥(또는 baseY)에 놓음
local function fitToSlot(src: Model, s, baseY: number, parent: Instance, fit: any?)
	local model = src:Clone()
	local yawOffset = model:GetAttribute("YawOffset")
	local yOff = model:GetAttribute("YOffset")
	if fit then
		-- 코드로 지은 랜드마크(tools/blender): 슬롯 좌표계로 만들어져 있어 크기·방향·위치를 그대로 맞춤.
		-- fit.sizeX = 모델 테두리 상자의 X 크기(스터드), fit.ox/oz = 슬롯 가운데에서 본 상자 중심
		local _, size0 = model:GetBoundingBox()
		-- 불러오는 과정에서 가로·세로 축이 바뀌어 들어온 경우(테두리 상자 비율로 알아냄)는 90도 돌려 맞춤
		local turned = false
		if fit.sizeZ and fit.sizeZ > 0 and math.abs(fit.sizeX - fit.sizeZ) > 0.08 * math.max(fit.sizeX, fit.sizeZ) then
			turned = (size0.X >= size0.Z) ~= (fit.sizeX >= fit.sizeZ)
		end
		model:ScaleTo(model:GetScale() * fit.sizeX / (if turned then size0.Z else size0.X))
		local bcf0, bsize0 = model:GetBoundingBox()
		local delta0 = model:GetPivot():ToObjectSpace(bcf0)
		local target0 = CFrame.new(s.x, 0, s.z)
			* CFrame.Angles(0, s.yaw, 0)
			* CFrame.new(fit.ox, baseY + bsize0.Y / 2 + (if typeof(yOff) == "number" then yOff else 0), fit.oz)
			* CFrame.Angles(0, (if typeof(yawOffset) == "number" then math.rad(yawOffset) else 0) + (if turned then math.pi / 2 else 0), 0)
		model:PivotTo(target0 * delta0:Inverse())
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = true
			elseif d:IsA("Script") or d:IsA("LocalScript") then
				d:Destroy()
			end
		end
		model.Parent = parent
		return model
	end
	-- 에셋의 가장 긴 수평 변을 슬롯의 긴 변에 맞춰 크기 조절
	local _, size = model:GetBoundingBox()
	local fitScale = math.min(math.max(s.sx, s.sz) / math.max(size.X, size.Z), math.min(s.sx, s.sz) / math.min(size.X, size.Z))
	local scaleMul = model:GetAttribute("ScaleMultiplier")
	if typeof(scaleMul) == "number" then
		fitScale *= scaleMul
	end
	model:ScaleTo(model:GetScale() * fitScale)
	local yaw = s.yaw + (if typeof(yawOffset) == "number" then math.rad(yawOffset) else 0)
	-- 슬롯 긴 변 방향과 에셋 긴 변 방향 맞추기
	local _, size2 = model:GetBoundingBox()
	if (size2.X >= size2.Z) ~= (s.sx >= s.sz) then
		yaw += math.pi / 2
	end
	local yOffset = model:GetAttribute("YOffset")
	local bcf, bsize = model:GetBoundingBox()
	local delta = model:GetPivot():ToObjectSpace(bcf)
	local target = CFrame.new(s.x, baseY + bsize.Y / 2 + (if typeof(yOffset) == "number" then yOffset else 0), s.z) * CFrame.Angles(0, yaw, 0)
	model:PivotTo(target * delta:Inverse())
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
		elseif d:IsA("Script") or d:IsA("LocalScript") then
			d:Destroy()
		end
	end
	model.Parent = parent
	return model
end

-- 다리 에셋: 바닥(물 높이)부터 세움. 실제 비율이면 상판이 거리 높이(0) 근처에 옴. 어긋나면 YOffset 속성으로
local function placeBridgeAssets(ctx: Ctx, data, assets: Instance?): { [string]: boolean }
	local replaced = {}
	local slotsFolder = ctx.root:FindFirstChild("Slots")
	for _, s in data.river.bridgeSlots or {} do
		local marker = Instance.new("Part")
		marker.Name = s.id
		marker.Size = Vector3.new(s.sx, 1, s.sz)
		marker.CFrame = CFrame.new(s.x, 0.5, s.z) * CFrame.Angles(0, s.yaw, 0)
		marker.Transparency = 1
		marker.CanCollide = false
		marker.CanQuery = false
		marker.CanTouch = false
		marker.Anchored = true
		marker:SetAttribute("BridgeName", s.name)
		marker.Parent = slotsFolder
		local src = assets and assets:FindFirstChild(s.id)
		if src and src:IsA("Model") then
			local m = fitToSlot(src, s, data.meta.levels.water, group(ctx, "Bridges"))
			for _, d in m:GetDescendants() do
				if d:IsA("BasePart") then
					d.CanCollide = false -- 걷는 면은 숨긴 회색 발판이 맡음
				end
			end
			replaced[s.name] = true
		end
	end
	return replaced
end

local function placeAssets(ctx: Ctx, data, assets: Instance?): { [string]: boolean }
	local replaced = {}
	local slotsFolder = Instance.new("Folder")
	slotsFolder.Name = "Slots"
	slotsFolder.Parent = ctx.root
	for _, s in data.slots do
		-- 슬롯 표시 (보이지 않는 기준점). 에셋 배치 위치를 Studio에서 확인할 때 사용
		local marker = Instance.new("Part")
		marker.Name = s.id
		marker.Size = Vector3.new(s.sx, 1, s.sz)
		marker.CFrame = CFrame.new(s.x, 0.5, s.z) * CFrame.Angles(0, s.yaw, 0)
		marker.Transparency = 1
		marker.CanCollide = false
		marker.CanQuery = false
		marker.CanTouch = false
		marker.Anchored = true
		marker:SetAttribute("LandmarkName", s.name)
		marker:SetAttribute("TargetHeight", s.h)
		marker.Parent = slotsFolder

		local src = assets and assets:FindFirstChild(s.id)
		if src and src:IsA("Model") then
			fitToSlot(src, s, 0, group(ctx, "Landmarks"), data.fit and data.fit[s.id])
			replaced[s.id] = true
		end
	end
	return replaced
end

-------------------------------------------------------------------------- 진입점
function MapBuilder.Build(data, env, cfg)
	local started = os.clock()
	local root = Instance.new("Model")
	root.Name = "ParisMap"
	root:SetAttribute("Attribution", data.meta.attribution)
	root:SetAttribute("DataVersion", data.meta.version)

	local ctx: Ctx = {
		cfg = cfg,
		tiles = {},
		root = root,
		groups = {},
		count = 0,
		yield = env.yield,
		lastYield = os.clock(),
	}
	group(ctx, "City")

	if env.terrain then
		buildTerrain(ctx, data, env.terrain)
	end
	local replaced = placeAssets(ctx, data, env.assets)
	buildBlocks(ctx, data)
	buildHeroes(ctx, data, replaced)
	buildRiver(ctx, data, placeBridgeAssets(ctx, data, env.assets))
	buildSpots(ctx, data, env.SpotLayout)

	-- 시작 지점 (퐁뇌프)
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "PontNeufSpawn"
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.CFrame = CFrame.new(data.meta.spawn[1], 0.5, data.meta.spawn[2])
	spawn.Anchored = true
	spawn.CanCollide = false
	spawn.Transparency = 1
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Parent = root

	-- 지도 가장자리 보이지 않는 벽
	local edge = group(ctx, "Boundary")
	local hx, hz = data.meta.halfX, data.meta.halfZ
	for _, e in { { -hx, -hz, hx, -hz }, { hx, -hz, hx, hz }, { hx, hz, -hx, hz }, { -hx, hz, -hx, -hz } } do
		-- 로블록스 파트 한 변 최대 2048 → 1000스터드 이하 조각으로 나눔
		local len = math.sqrt((e[3] - e[1]) ^ 2 + (e[4] - e[2]) ^ 2)
		local n = math.ceil(len / 1000)
		for i = 0, n - 1 do
			local t0, t1 = i / n, (i + 1) / n
			local p = wall(
				ctx,
				e[1] + (e[3] - e[1]) * t0, e[2] + (e[4] - e[2]) * t0,
				e[1] + (e[3] - e[1]) * t1, e[2] + (e[4] - e[2]) * t1,
				-60, 200, 4, Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, edge, false
			)
			if p then
				p.Transparency = 1
				p.CanQuery = false
			end
		end
	end

	root.Parent = env.workspace
	return {
		parts = ctx.count,
		tiles = (function()
			local n = 0
			for _ in ctx.tiles do
				n += 1
			end
			return n
		end)(),
		replaced = replaced,
		seconds = os.clock() - started,
	}
end

-- 지형만 짓기 (미리 만든 맵 파트를 쓸 때)
function MapBuilder.BuildTerrain(data, terrain, cfg, yield: (() -> ())?)
	local ctx: Ctx = {
		cfg = cfg,
		tiles = {},
		root = Instance.new("Model"),
		groups = {},
		count = 0,
		yield = yield,
		lastYield = os.clock(),
	}
	buildTerrain(ctx, data, terrain)
end

MapBuilder._isReplaced = isReplaced -- 테스트용

return MapBuilder
