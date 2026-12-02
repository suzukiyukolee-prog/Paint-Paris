--[[
	스프레이 v2 (내 화면): 벽 그림판 + 진짜 스프레이 붓 + 정밀 모드 + 좋아요
	- 벽 한 면을 32스터드 칸으로 나눠, 그림이 있는 가까운 칸만 EditableImage 그림판을 만듦
	- 획(점 목록)을 서버와 주고받고, BrushMath 로 모든 화면에서 같은 무늬를 그림
	- 정밀 모드(T / 우클릭): 벽 정면으로 카메라를 붙이고 마우스로 세밀하게 그림 (휠 확대, WASD 이동)
	조작: 좌클릭 뿌리기 · Q/E·휠 노즐 · 1~8 색 · P 색 고르기 · [ ] 번짐 · - = 농도 · Backspace/Ctrl+Z 되돌리기 · F 태그 · L 좋아요
]]
local AssetService = game:GetService("AssetService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local SprayClient = {
	colorIndex = 1, -- 1~8 팔레트, 9 = 내가 고른 색
	custom = Color3.fromRGB(120, 200, 255),
	nozzle = 2,
	spread = 0.3,
	opacity = 1,
	aim = nil :: any,
	hint = "",
	sprayHeld = false, -- 모바일/패드
	spraying = false,
	precision = false,
	lookArt = nil :: any, -- 바라보는 작품 { id, side, info, mine, liked }
	arts = {} :: { [number]: any }, -- key = wallId*2+side → info (지도용)
	tagReadyAt = 0,
	toast = function(_: string) end,
	onLikeFx = nil :: ((string, Vector3, string) -> ())?,
	fallback = false, -- EditableImage 를 못 쓰면 단순 점 그리기
}

function SprayClient.Start(GameConfig, BrushMath, CanvasMath, Remotes, Skate, UiKit)
	local P, A = GameConfig.Paint, GameConfig.Art
	local Q = CanvasMath.Q
	local INV_Q = 1 / Q
	local TILE = CanvasMath.TILE
	local C = UiKit.C
	local player = Players.LocalPlayer
	local camera = Workspace.CurrentCamera
	local map = Workspace:WaitForChild("ParisMap")
	local mobile = UiKit.isMobile()
	local PPS = if mobile then P.PixelsPerStudMobile else P.PixelsPerStud
	local MAX_CANVAS = if mobile then P.MaxCanvasesMobile else P.MaxCanvases
	local BUDGET = if mobile then 0.0025 else 0.004 -- 프레임당 다시 그리기 시간
	local FLIP = P.CanvasFlipX == true
	local myId = player.UserId

	local folder = Instance.new("Folder")
	folder.Name = "SprayLocal"
	folder.Parent = Workspace

	------------------------------------------------------------ 벽 찾기 (스트리밍 대응)
	local partById: { [number]: BasePart } = {}
	local function index(d: Instance)
		if d:IsA("BasePart") then
			local id = d:GetAttribute("WallId")
			if typeof(id) == "number" then
				partById[id] = d
			end
		end
	end
	for _, d in map:GetDescendants() do
		index(d)
	end
	map.DescendantAdded:Connect(index)
	local function getPart(id: number): BasePart?
		local p = partById[id]
		if p and p.Parent then
			return p
		end
		partById[id] = nil
		return nil
	end
	local function boxDist(part: BasePart, pos: Vector3): number
		local lp = part.CFrame:PointToObjectSpace(pos)
		local h = part.Size / 2
		local c = Vector3.new(math.clamp(lp.X, -h.X, h.X), math.clamp(lp.Y, -h.Y, h.Y), math.clamp(lp.Z, -h.Z, h.Z))
		return (lp - c).Magnitude
	end
	local function uvWorld(part: BasePart, side: number, u: number, v: number, out: number): Vector3
		local x, y, z = CanvasMath.uvToLocal(side, u, v, part.Size.X, part.Size.Y, part.Size.Z, out)
		return part.CFrame:PointToWorldSpace(Vector3.new(x, y, z))
	end
	local function sideNormal(part: BasePart, side: number): Vector3
		return part.CFrame.RightVector * (if side == 1 then 1 else -1)
	end

	------------------------------------------------------------ 데이터
	type Stroke = {
		a: number,
		c: number,
		b: any,
		p: { number },
		color: Color3,
		r: number,
		seed: number,
		live: any?,
		minU: number,
		maxU: number,
		minV: number,
		maxV: number,
		removed: boolean?,
	}
	type Tile = {
		key: number,
		u0: number,
		v0: number,
		u1: number,
		v1: number,
		part: BasePart,
		img: any?,
		frames: Frame?,
		frameCount: number,
		job: thread?,
		dead: boolean?,
	}
	type Side = {
		key: number,
		id: number,
		side: number,
		strokes: { Stroke },
		byKey: { [string]: Stroke },
		tags: { any },
		info: any?,
		synced: string, -- "no" | "pending" | "yes"
		pendingAt: number?,
		incoming: { any }?,
		tiles: { [number]: Tile },
		used: { [number]: boolean }, -- 그림이 있는 칸
		tagFolder: Folder?,
		sizeY: number,
		sizeZ: number,
	}
	local sides: { [number]: Side } = {}
	local arts = SprayClient.arts
	local liked: { [number]: boolean } = {}
	local canvasCount = 0
	local jobs: { Tile } = {}

	local function sideKey(id: number, side: number): number
		return id * 2 + side
	end
	local function getSide(id: number, side: number, part: BasePart?): Side
		local k = sideKey(id, side)
		local sd = sides[k]
		if not sd then
			sd = {
				key = k,
				id = id,
				side = side,
				strokes = {},
				byKey = {},
				tags = {},
				info = arts[k],
				synced = "no",
				incoming = nil,
				tiles = {},
				used = {},
				tagFolder = nil,
				sizeY = if part then part.Size.Y else 0,
				sizeZ = if part then part.Size.Z else 0,
			}
			sides[k] = sd
		end
		if part then
			sd.sizeY, sd.sizeZ = part.Size.Y, part.Size.Z
		end
		return sd
	end

	local function brushColor(b): Color3
		return Color3.fromRGB(b.r, b.g, b.b)
	end

	local function newStroke(a: number, c: number, b, p: { number }?): Stroke
		local st: Stroke = {
			a = a,
			c = c,
			b = b,
			p = p or {},
			color = brushColor(b),
			r = BrushMath.radius(b),
			seed = BrushMath.seed(a, c),
			live = nil,
			minU = math.huge,
			maxU = -math.huge,
			minV = math.huge,
			maxV = -math.huge,
		}
		return st
	end

	-- 점 from..to 를 범위에 넣고, 그림이 있는 칸 표시
	local function grow(sd: Side, st: Stroke, from: number, to: number)
		local p = st.p
		local m, down = BrushMath.margins(st.b)
		local u0, u1, v0, v1 = math.huge, -math.huge, math.huge, -math.huge
		for i = from, to do
			local u, v = p[i * 2 - 1] * INV_Q, p[i * 2] * INV_Q
			if u < u0 then
				u0 = u
			end
			if u > u1 then
				u1 = u
			end
			if v < v0 then
				v0 = v
			end
			if v > v1 then
				v1 = v
			end
		end
		if u0 > u1 then
			return
		end
		u0, u1, v0, v1 = u0 - m, u1 + m, v0 - math.max(m, down), v1 + m
		st.minU, st.maxU = math.min(st.minU, u0), math.max(st.maxU, u1)
		st.minV, st.maxV = math.min(st.minV, v0), math.max(st.maxV, v1)
		local nu, nv = CanvasMath.tileCount(sd.sizeY, sd.sizeZ)
		for tu = math.max(0, math.floor(u0 / TILE)), math.min(nu - 1, math.floor(u1 / TILE)) do
			for tv = math.max(0, math.floor(v0 / TILE)), math.min(nv - 1, math.floor(v1 / TILE)) do
				sd.used[tu * 1000 + tv] = true
			end
		end
	end

	local function overlaps(st: Stroke, t: Tile): boolean
		return st.maxU >= t.u0 and st.minU <= t.u1 and st.maxV >= t.v0 and st.minV <= t.v1
	end

	------------------------------------------------------------ 그림판에 원 찍기
	local V2 = Vector2.new
	-- BlendSourceOver: 투명한 그림판 위에 덧칠할수록 진해짐 (AlphaBlend 는 투명 픽셀의 색까지 섞어서 물감이 흐려짐)
	local ALPHA = Enum.ImageCombineType.BlendSourceOver
	-- 분사 도장 그림: 색·진하기마다 한 장씩 만들어 두고 돌려 씀 (가장 오래 안 쓴 것부터 버림)
	local STAMP = 64
	local STAMP_MAX = 28
	local stampAlpha: { number }? = nil
	local stamps: { [number]: { img: EditableImage, used: number } } = {}
	local stampCount = 0
	local stampClock = 0
	local softOK = true -- DrawImageTransformed 를 못 쓰는 환경이면 원 겹치기로 대신
	local function getStamp(color: Color3, alpha: number): EditableImage?
		local q = math.clamp(math.floor(alpha * 40 + 0.5), 1, 40)
		local cr, cg, cb = math.floor(color.R * 255 + 0.5), math.floor(color.G * 255 + 0.5), math.floor(color.B * 255 + 0.5)
		local key = ((cr * 256 + cg) * 256 + cb) * 64 + q
		stampClock += 1
		local s = stamps[key]
		if s then
			s.used = stampClock
			return s.img
		end
		stampAlpha = stampAlpha or BrushMath.StampAlpha(STAMP)
		local ok, img = pcall(function()
			local e = AssetService:CreateEditableImage({ Size = Vector2.new(STAMP, STAMP) })
			local buf = buffer.create(STAMP * STAMP * 4)
			local sa = stampAlpha :: { number }
			for i = 0, STAMP * STAMP - 1 do
				buffer.writeu8(buf, i * 4, cr)
				buffer.writeu8(buf, i * 4 + 1, cg)
				buffer.writeu8(buf, i * 4 + 2, cb)
				buffer.writeu8(buf, i * 4 + 3, math.floor(math.min(1, sa[i + 1] * q / 40) * 255 + 0.5))
			end
			e:WritePixelsBuffer(Vector2.zero, Vector2.new(STAMP, STAMP), buf)
			return e
		end)
		if not ok or not img then
			return nil
		end
		if stampCount >= STAMP_MAX then
			local oldKey, oldUsed = nil, math.huge
			for k, v in stamps do
				if v.used < oldUsed then
					oldKey, oldUsed = k, v.used
				end
			end
			if oldKey then
				stamps[oldKey].img:Destroy()
				stamps[oldKey] = nil
				stampCount -= 1
			end
		end
		stamps[key] = { img = img, used = stampClock }
		stampCount += 1
		return img
	end
	local STAMP_OPTS = { CombineType = ALPHA }
	-- 도장을 못 쓸 때: 바깥 → 안쪽 원 6겹으로 비슷하게
	local RINGS = { { 1.25, 0.1 }, { 1.05, 0.14 }, { 0.88, 0.2 }, { 0.72, 0.26 }, { 0.55, 0.32 }, { 0.36, 0.4 } }

	local function drawOn(side: number, t: Tile, u: number, v: number, rad: number, alpha: number, color: Color3, soft: boolean, rot: number)
		local reach = if soft then rad * BrushMath.StampExtent else rad
		if u + reach < t.u0 or u - reach > t.u1 or v + reach < t.v0 or v - reach > t.v1 then
			return
		end
		if t.img then
			local x, y = CanvasMath.toPixel(side, u, v, t.u0, t.u1, t.v1, PPS, FLIP)
			if soft then
				local d = reach * 2 * PPS -- 도장 한 변(픽셀)
				local stamp = if softOK then getStamp(color, alpha) else nil
				if stamp then
					local k = d / STAMP
					local ok = pcall(t.img.DrawImageTransformed, t.img, V2(x, y), V2(k, k), rot, stamp, STAMP_OPTS)
					if ok then
						return
					end
					softOK = false
					warn("[Spray] 부드러운 분사를 쓸 수 없어 원 겹치기로 그립니다")
				end
				for _, ring in RINGS do
					local rp = rad * ring[1] * PPS
					if rp >= 0.5 then
						t.img:DrawCircle(V2(x, y), math.max(1, math.floor(rp + 0.5)), color, 1 - alpha * ring[2], ALPHA)
					end
				end
				return
			end
			local rp = rad * PPS
			if rp < 0.7 then
				alpha *= (rp / 0.7) ^ 2
				rp = 0.7
			end
			if alpha > 0.003 then
				t.img:DrawCircle(V2(x, y), math.max(1, math.floor(rp + 0.5)), color, 1 - alpha, ALPHA)
			end
		elseif t.frames and soft and t.frameCount < 2500 then
			-- 대체 그리기: 붓 한 번에 동그라미 하나
			t.frameCount += 1
			local x, y = CanvasMath.toPixel(side, u, v, t.u0, t.u1, t.v1, PPS, FLIP)
			local f = Instance.new("Frame")
			f.BorderSizePixel = 0
			f.AnchorPoint = Vector2.new(0.5, 0.5)
			f.Position = UDim2.fromOffset(x, y)
			local d = math.max(2, rad * 2 * PPS)
			f.Size = UDim2.fromOffset(d, d)
			f.BackgroundColor3 = color
			f.BackgroundTransparency = 1 - math.min(1, alpha * 2)
			UiKit.round(f)
			f.Parent = t.frames
		end
	end

	local function sideEmitter(sd: Side, st: Stroke)
		local side, color = sd.side, st.color
		return function(u: number, v: number, rad: number, alpha: number, soft: boolean, rot: number)
			for _, t in sd.tiles do
				if not t.dead then
					drawOn(side, t, u, v, rad, alpha, color, soft, rot)
				end
			end
		end
	end
	local function noop(_: number, _: number, _: number, _: number, _: boolean, _: number) end

	-- 새 점(from..to)을 이어 그림 (지금 있는 칸 전부에)
	local function feedLive(sd: Side, st: Stroke, from: number, to: number)
		if not st.live then
			st.live = BrushMath.NewState(st.b, st.seed)
			if from > 1 then
				BrushMath.Feed(st.live, st.p, 1, from - 1, INV_Q, noop)
			end
		end
		local live = st.live
		if live.n + 1 ~= from then
			-- 빠진 점이 있으면 앞부분은 안 그리고 상태만 맞춤
			if live.n + 1 < from then
				BrushMath.Feed(live, st.p, live.n + 1, from - 1, INV_Q, noop)
			else
				from = live.n + 1
			end
		end
		if from <= to then
			BrushMath.Feed(live, st.p, from, to, INV_Q, sideEmitter(sd, st))
		end
	end

	------------------------------------------------------------ 칸(그림판) 만들기·지우기·다시 그리기
	local deadline = 0
	local function startReplay(sd: Side, t: Tile)
		local snap = {}
		for _, st in sd.strokes do
			if overlaps(st, t) then
				table.insert(snap, { st, #st.p // 2 })
			end
		end
		if t.img then
			t.img:DrawRectangle(Vector2.zero, t.img.Size, Color3.new(0, 0, 0), 1, Enum.ImageCombineType.Overwrite)
		elseif t.frames then
			t.frames:ClearAllChildren()
			t.frameCount = 0
		end
		if #snap == 0 then
			t.job = nil
			return
		end
		local side = sd.side
		local job
		job = coroutine.create(function()
			local n = 0
			for _, e in snap do
				local st, count = e[1], e[2]
				if st.removed or t.dead or t.job ~= job then
					continue
				end
				local color = st.color
				local state = BrushMath.NewState(st.b, st.seed)
				BrushMath.Feed(state, st.p, 1, count, INV_Q, function(u, v, rad, alpha, soft, rot)
					drawOn(side, t, u, v, rad, alpha, color, soft, rot)
					n += 1
					if n % 48 == 0 and os.clock() > deadline then
						coroutine.yield()
					end
				end)
			end
			if t.job == job then
				t.job = nil
			end
		end)
		t.job = job
		table.insert(jobs, t)
	end

	local function destroyTile(sd: Side, t: Tile)
		t.dead = true
		t.job = nil
		if t.img then
			pcall(function()
				t.img:Destroy()
			end)
		end
		t.part:Destroy()
		sd.tiles[t.key] = nil
		canvasCount -= 1
	end

	local function createTile(sd: Side, part: BasePart, key: number): Tile?
		local tu, tv = key // 1000, key % 1000
		local u0, v0, u1, v1 = CanvasMath.tileRect(tu, tv, part.Size.Y, part.Size.Z)
		if u1 - u0 < 0.1 or v1 - v0 < 0.1 then
			return nil
		end
		local w = math.max(1, math.floor((u1 - u0) * PPS + 0.5))
		local h = math.max(1, math.floor((v1 - v0) * PPS + 0.5))
		local n = sideNormal(part, sd.side)
		local pos = uvWorld(part, sd.side, (u0 + u1) / 2, (v0 + v1) / 2, P.CanvasOffset)
		local up = Vector3.yAxis
		local cp = Instance.new("Part")
		cp.Name = "Canvas"
		cp.Size = Vector3.new(u1 - u0, v1 - v0, 0.05)
		cp.CFrame = CFrame.fromMatrix(pos, up:Cross(-n), up, -n)
		cp.Transparency = 1
		cp.Anchored = true
		cp.CanCollide = false
		cp.CanQuery = false
		cp.CanTouch = false
		cp.CastShadow = false
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
		gui.CanvasSize = Vector2.new(w, h)
		gui.LightInfluence = 0.55 -- 그늘에서도 물감 색이 살아 보이게
		gui.MaxDistance = P.CanvasHide + 40
		gui.ClipsDescendants = true
		gui.Parent = cp
		local t: Tile = { key = key, u0 = u0, v0 = v0, u1 = u1, v1 = v1, part = cp, img = nil, frames = nil, frameCount = 0, job = nil }
		if not SprayClient.fallback then
			local ok, img = pcall(function()
				return AssetService:CreateEditableImage({ Size = Vector2.new(w, h) })
			end)
			if ok and img then
				local label = Instance.new("ImageLabel")
				label.Size = UDim2.fromScale(1, 1)
				label.BackgroundTransparency = 1
				label.ImageContent = Content.fromObject(img)
				label.Parent = gui
				t.img = img
			elseif canvasCount == 0 then
				-- 처음부터 실패 = 이 기기/게임에서 못 씀 → 대체 그리기
				SprayClient.fallback = true
				warn("[Spray] EditableImage 를 만들 수 없어 단순 그리기로 바꿉니다:", img)
			else
				-- 메모리 한도: 이번엔 포기
				cp:Destroy()
				return nil
			end
		end
		if not t.img then
			local f = Instance.new("Frame")
			f.BackgroundTransparency = 1
			f.Size = UDim2.fromScale(1, 1)
			f.Parent = gui
			t.frames = f
		end
		cp.Parent = folder
		sd.tiles[key] = t
		canvasCount += 1
		startReplay(sd, t)
		return t
	end

	-- 다시 그리기 일 처리 (시간 나눠서)
	RunService.Heartbeat:Connect(function()
		if #jobs == 0 then
			return
		end
		deadline = os.clock() + BUDGET
		local i = 1
		while i <= #jobs do
			local t = jobs[i]
			local job = t.job
			if t.dead or not job or coroutine.status(job) == "dead" then
				table.remove(jobs, i)
			else
				local ok, err = coroutine.resume(job)
				if not ok then
					warn("[Spray] 그리기 오류:", err)
					t.job = nil
				end
				if os.clock() > deadline then
					break
				end
				if t.job ~= job or coroutine.status(job) == "dead" then
					table.remove(jobs, i)
				else
					i += 1
				end
			end
		end
	end)

	-- 지금 그리는 범위에 칸이 없으면 바로 만듦 (가까이 있을 때)
	local function ensureTiles(sd: Side, part: BasePart, st: Stroke)
		local nu, nv = CanvasMath.tileCount(part.Size.Y, part.Size.Z)
		for tu = math.max(0, math.floor(st.minU / TILE)), math.min(nu - 1, math.floor(st.maxU / TILE)) do
			for tv = math.max(0, math.floor(st.minV / TILE)), math.min(nv - 1, math.floor(st.maxV / TILE)) do
				local key = tu * 1000 + tv
				if not sd.tiles[key] and canvasCount < MAX_CANVAS + 4 then
					createTile(sd, part, key)
				end
			end
		end
	end

	------------------------------------------------------------ 태그 (큰 글자, 그림판 위)
	local function makeTag(sd: Side, part: BasePart, tag)
		if not sd.tagFolder then
			local f = Instance.new("Folder")
			f.Name = "Tags_" .. sd.key
			f.Parent = folder
			sd.tagFolder = f
		end
		local pos = uvWorld(part, sd.side, tag.u, tag.v, P.CanvasOffset + 0.04)
		local n = sideNormal(part, sd.side)
		local width = tag.height * 0.62 * #tag.word * 1.15
		local board = Instance.new("Part")
		board.Name = "Tag"
		board.Size = Vector3.new(width, tag.height, 0.05)
		board.CFrame = CFrame.lookAt(pos, pos + n) * CFrame.Angles(0, 0, tag.rot or 0)
		board.Transparency = 1
		board.Anchored = true
		board.CanCollide = false
		board.CanQuery = false
		board.CanTouch = false
		board.CastShadow = false
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 20
		gui.LightInfluence = 0.55 -- 그늘에서도 물감 색이 살아 보이게
		gui.Parent = board
		local label = Instance.new("TextLabel")
		label.Size = UDim2.fromScale(1, 1)
		label.BackgroundTransparency = 1
		label.Font = Enum.Font.PermanentMarker
		label.TextScaled = true
		label.Text = tag.word
		local col = Color3.fromRGB(tag.r or 255, tag.g or 61, tag.b or 127)
		label.TextColor3 = col
		label.Parent = gui
		local s = Instance.new("UIStroke")
		s.Thickness = 4
		local h, sat, val = col:ToHSV()
		local _ = h
		s.Color = if val > 0.6 and sat < 0.3 then C.navy else C.cream
		s.Parent = label
		board.Parent = sd.tagFolder
	end

	------------------------------------------------------------ 면 불러오기·내리기
	local function unload(sd: Side)
		for _, t in sd.tiles do
			destroyTile(sd, t)
		end
		if sd.tagFolder then
			sd.tagFolder:Destroy()
			sd.tagFolder = nil
		end
		sides[sd.key] = nil
	end

	local function rebuildUsed(sd: Side)
		sd.used = {}
		for _, st in sd.strokes do
			st.minU, st.maxU, st.minV, st.maxV = math.huge, -math.huge, math.huge, -math.huge
			grow(sd, st, 1, #st.p // 2)
		end
	end

	Remotes.WallStrokes.OnClientEvent:Connect(function(id, side, batch, done, info, tags)
		local sd = sides[sideKey(id, side)]
		if not sd or sd.synced ~= "pending" then
			return
		end
		sd.incoming = sd.incoming or {}
		for _, s in batch do
			table.insert(sd.incoming :: { any }, s)
		end
		if not done then
			return
		end
		-- 내가 방금 그린 획(서버 목록보다 길거나 없는 것)은 내 것을 남김
		local list: { Stroke } = {}
		local byKey: { [string]: Stroke } = {}
		for _, s in sd.incoming :: { any } do
			local st = newStroke(s.a, s.c, s.b, s.p)
			local k = s.a .. "_" .. s.c
			local mine = sd.byKey[k]
			if mine and s.a == myId and #mine.p >= #st.p then
				st = mine
			end
			table.insert(list, st)
			byKey[k] = st
		end
		for k, st in sd.byKey do
			if st.a == myId and not byKey[k] then
				table.insert(list, st)
				byKey[k] = st
			end
		end
		sd.incoming = nil
		sd.strokes, sd.byKey = list, byKey
		sd.tags = tags or {}
		if info then
			sd.info = info
			arts[sd.key] = info
		end
		sd.synced = "yes"
		rebuildUsed(sd)
		for _, t in sd.tiles do
			startReplay(sd, t)
		end
		local part = getPart(id)
		if part then
			if sd.tagFolder then
				sd.tagFolder:ClearAllChildren()
			end
			for _, tag in sd.tags do
				makeTag(sd, part, tag)
			end
		end
	end)

	Remotes.StrokeCast.OnClientEvent:Connect(function(id, side, a, c, b, pts)
		local sd = sides[sideKey(id, side)]
		if not sd or sd.synced ~= "yes" then
			return
		end
		local k = a .. "_" .. c
		local st = sd.byKey[k]
		if not st then
			if not b then
				return -- 처음 조각을 놓침: 다음 동기화 때 받음
			end
			st = newStroke(a, c, b)
			sd.byKey[k] = st
			table.insert(sd.strokes, st)
		end
		local from = #st.p // 2 + 1
		table.move(pts, 1, #pts, #st.p + 1, st.p)
		local to = #st.p // 2
		grow(sd, st, from, to)
		local part = getPart(id)
		if part and boxDist(part, camera.CFrame.Position) < P.CanvasDistance then
			ensureTiles(sd, part, st)
		end
		feedLive(sd, st, from, to)
	end)

	Remotes.StrokeRemove.OnClientEvent:Connect(function(id, side, a, c)
		local sd = sides[sideKey(id, side)]
		if not sd or sd.synced ~= "yes" then
			return
		end
		local k = a .. "_" .. c
		local st = sd.byKey[k]
		if not st then
			return
		end
		st.removed = true
		sd.byKey[k] = nil
		local i = table.find(sd.strokes, st)
		if i then
			table.remove(sd.strokes, i)
		end
		for _, t in sd.tiles do
			if overlaps(st, t) then
				startReplay(sd, t)
			end
		end
	end)

	Remotes.TagStamp.OnClientEvent:Connect(function(id, side, tag)
		local sd = sides[sideKey(id, side)]
		if not sd or sd.synced ~= "yes" then
			return
		end
		table.insert(sd.tags, tag)
		if #sd.tags > 8 then
			table.remove(sd.tags, 1)
			if sd.tagFolder then
				sd.tagFolder:ClearAllChildren()
				local part = getPart(id)
				if part then
					for _, t in sd.tags do
						makeTag(sd, part, t)
					end
				end
			end
			return
		end
		local part = getPart(id)
		if part then
			makeTag(sd, part, tag)
		end
	end)

	Remotes.ArtUpdate.OnClientEvent:Connect(function(id, side, info)
		local k = sideKey(id, side)
		arts[k] = info
		local sd = sides[k]
		if sd then
			sd.info = info
		end
	end)
	Remotes.ArtIndex.OnClientEvent:Connect(function(list)
		for _, e in list do
			arts[sideKey(e[1], e[2])] = e[3]
		end
	end)
	Remotes.ArtIndex:FireServer()

	------------------------------------------------------------ 가까운 면 동기화 + 칸 관리 (0.3초마다)
	task.spawn(function()
		while true do
			task.wait(0.3)
			local cam = camera.CFrame.Position
			local pendingCount = 0
			for _, sd in sides do
				if sd.synced == "pending" then
					if os.clock() - (sd.pendingAt or 0) > 8 then
						sd.synced = "no"
					else
						pendingCount += 1
					end
				end
			end
			-- 1) 작품 있는 면 중 가까운 것 받아 오기
			for k, _ in arts do
				local sd = sides[k]
				if (not sd or sd.synced == "no") and pendingCount < 4 then
					local id, side = k // 2, k % 2
					local part = getPart(id)
					if part and boxDist(part, cam) < P.CanvasDistance then
						sd = getSide(id, side, part)
						sd.synced = "pending"
						sd.pendingAt = os.clock()
						sd.incoming = nil
						pendingCount += 1
						Remotes.WallSync:FireServer(id, side)
					end
				end
			end
			-- 2) 칸: 멀면 지우고, 가까운데 없으면 만들 후보
			local cands = {}
			local live = {}
			for _, sd in sides do
				local part = getPart(sd.id)
				if not part then
					if sd.synced == "yes" and not (SprayClient.current and SprayClient.current.sd == sd) then
						unload(sd)
					end
					continue
				end
				local d = boxDist(part, cam)
				if d > P.CanvasHide + 80 and not (SprayClient.current and SprayClient.current.sd == sd) then
					unload(sd)
					continue
				end
				if sd.synced ~= "yes" then
					continue
				end
				for key in sd.used do
					local t = sd.tiles[key]
					local tu, tv = key // 1000, key % 1000
					local u0, v0, u1, v1 = CanvasMath.tileRect(tu, tv, part.Size.Y, part.Size.Z)
					local center = uvWorld(part, sd.side, (u0 + u1) / 2, (v0 + v1) / 2, 0)
					local td = math.max(0, (center - cam).Magnitude - TILE * 0.7)
					if t then
						if td > P.CanvasHide then
							destroyTile(sd, t)
						else
							table.insert(live, { sd, t, td })
						end
					elseif td < P.CanvasDistance then
						table.insert(cands, { sd, part, key, td })
					end
				end
			end
			table.sort(cands, function(x, y)
				return x[4] < y[4]
			end)
			table.sort(live, function(x, y)
				return x[3] > y[3]
			end)
			local made = 0
			for _, cnd in cands do
				if made >= 3 then
					break
				end
				if canvasCount >= MAX_CANVAS then
					-- 가장 먼 칸이 훨씬 멀면 바꿈
					local far = live[1]
					if far and far[3] > cnd[4] + 30 then
						table.remove(live, 1)
						destroyTile(far[1], far[2])
					else
						break
					end
				end
				if createTile(cnd[1], cnd[2], cnd[3]) then
					made += 1
				end
			end
		end
	end)

	------------------------------------------------------------ 붓
	local function currentColor(): Color3
		if SprayClient.colorIndex == 9 then
			return SprayClient.custom
		end
		return P.Palette[SprayClient.colorIndex] or P.Palette[1]
	end
	SprayClient.CurrentColor = currentColor
	local function currentBrush()
		local c = currentColor()
		return {
			n = SprayClient.nozzle,
			r = math.floor(c.R * 255 + 0.5),
			g = math.floor(c.G * 255 + 0.5),
			b = math.floor(c.B * 255 + 0.5),
			o = math.floor(SprayClient.opacity * 100 + 0.5) / 100,
			s = math.floor(SprayClient.spread * 100 + 0.5) / 100,
		}
	end
	SprayClient.CurrentBrush = currentBrush

	------------------------------------------------------------ 효과 (빔·안개·붓 커서)
	local hitAtt = Instance.new("Attachment")
	hitAtt.Name = "SprayHit"
	hitAtt.Parent = Workspace.Terrain
	local mist = Instance.new("ParticleEmitter")
	mist.Rate = 60
	mist.Lifetime = NumberRange.new(0.15, 0.4)
	mist.Speed = NumberRange.new(0.5, 2.5)
	mist.SpreadAngle = Vector2.new(70, 70)
	mist.Transparency = NumberSequence.new(0.45, 1)
	mist.LightEmission = 0.15
	mist.Enabled = false
	mist.Parent = hitAtt
	local beam = Instance.new("Beam")
	beam.FaceCamera = true
	beam.Width0 = 0.08
	beam.Segments = 1
	beam.Transparency = NumberSequence.new(0.55, 0.85)
	beam.LightEmission = 0.2
	beam.Enabled = false
	beam.Attachment1 = hitAtt
	beam.Parent = folder

	local cursor = Instance.new("Part")
	cursor.Name = "BrushCursor"
	cursor.Size = Vector3.new(1, 1, 0.05)
	cursor.Transparency = 1
	cursor.Anchored = true
	cursor.CanCollide = false
	cursor.CanQuery = false
	cursor.CanTouch = false
	cursor.CastShadow = false
	cursor.Parent = folder
	local cursorGui = Instance.new("SurfaceGui")
	cursorGui.Face = Enum.NormalId.Front
	cursorGui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	cursorGui.CanvasSize = Vector2.new(200, 200)
	cursorGui.LightInfluence = 0
	cursorGui.AlwaysOnTop = true
	cursorGui.Parent = cursor
	local ring = Instance.new("Frame")
	ring.Size = UDim2.fromScale(1, 1)
	ring.BackgroundTransparency = 1
	ring.Parent = cursorGui
	UiKit.round(ring)
	local ringStroke = UiKit.stroke(ring, 3, C.cream)
	local dot = Instance.new("Frame")
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.Position = UDim2.fromScale(0.5, 0.5)
	dot.Size = UDim2.fromOffset(10, 10)
	dot.Parent = ring
	UiKit.round(dot)
	UiKit.stroke(dot, 2, C.navy)

	local function handAttachment(): Attachment?
		local char = player.Character
		local hand = char and (char:FindFirstChild("RightHand") or char:FindFirstChild("Right Arm"))
		if not hand then
			return nil
		end
		local att = hand:FindFirstChild("SprayNozzle") :: Attachment?
		if not att then
			att = Instance.new("Attachment")
			att.Name = "SprayNozzle"
			att.Parent = hand
		end
		return att
	end

	------------------------------------------------------------ 정밀 모드
	local prec = { id = 0, side = 0, u = 0, v = 0, dist = 9, fov = 45 }
	local precControls = nil
	pcall(function()
		precControls = require(player:WaitForChild("PlayerScripts"):WaitForChild("PlayerModule") :: ModuleScript):GetControls()
	end)
	local function exitPrecision()
		if not SprayClient.precision then
			return
		end
		SprayClient.precision = false
		Skate.lockMove = false
		Skate.cameraOverride = nil
	end
	local function precCamera(dt: number): CFrame
		local part = getPart(prec.id)
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not part or not root or player:GetAttribute("Busted") then
			task.defer(exitPrecision)
			return camera.CFrame
		end
		-- 이동 (WASD/스틱): 벽을 따라 화면 기준
		local mv = if precControls then precControls:GetMoveVector() else Vector3.zero
		local speed = prec.dist * 0.9
		local dirU = if prec.side == 0 then 1 else -1
		if FLIP then
			dirU = -dirU
		end
		prec.u += mv.X * speed * dt * dirU
		prec.v += -mv.Z * speed * dt
		-- 손 닿는 범위 안으로
		local lp = part.CFrame:PointToObjectSpace(root.Position)
		local ru, rv = lp.Z + part.Size.Z / 2, lp.Y + part.Size.Y / 2
		local reach = math.max(2, math.sqrt(math.max(0, P.Reach ^ 2 - lp.X ^ 2)) * 0.92)
		local du, dv = prec.u - ru, prec.v - rv
		local d = math.sqrt(du * du + dv * dv)
		if d > reach then
			prec.u, prec.v = ru + du / d * reach, rv + dv / d * reach
		end
		prec.u = math.clamp(prec.u, 0, part.Size.Z)
		prec.v = math.clamp(prec.v, 0, part.Size.Y)
		local target = uvWorld(part, prec.side, prec.u, prec.v, 0)
		local n = sideNormal(part, prec.side)
		camera.FieldOfView += (prec.fov - camera.FieldOfView) * math.min(1, dt * 8)
		return CFrame.lookAt(target + n * prec.dist, target)
	end
	local function enterPrecision()
		local aim = SprayClient.aim
		if not aim then
			SprayClient.toast("벽을 보고 눌러! (정밀 모드)")
			return
		end
		if aim.dist > P.Reach * 1.6 then
			SprayClient.toast("벽에 더 가까이 가서 정밀 모드!")
			return
		end
		prec.id, prec.side, prec.u, prec.v = aim.id, aim.side, aim.u, aim.v
		prec.dist = 9
		SprayClient.precision = true
		Skate.lockMove = true
		Skate.cameraOverride = precCamera
	end
	function SprayClient.TogglePrecision()
		if SprayClient.precision then
			exitPrecision()
		else
			enterPrecision()
		end
	end
	SprayClient.ExitPrecision = exitPrecision

	------------------------------------------------------------ 획 만들기·보내기
	local cidBase = (os.time() % 1000000) * 1000
	local cidN = 0
	type Cur = { sd: Side, st: Stroke, sent: number, firstSent: boolean, lastAdd: number }
	local cur: Cur? = nil
	SprayClient.current = nil
	local lastMine: { id: number, side: number }? = nil
	local lastSend = 0

	local function flush(force: boolean)
		local c = cur
		if not c then
			return
		end
		local n = #c.st.p // 2
		if c.sent >= n then
			return
		end
		if not force and os.clock() - lastSend < P.SendInterval then
			return
		end
		lastSend = os.clock()
		while c.sent < n do
			local to = math.min(n, c.sent + P.MaxSegNumbers // 2)
			local pts = table.move(c.st.p, c.sent * 2 + 1, to * 2, 1, {})
			Remotes.StrokeSeg:FireServer(c.sd.id, c.sd.side, c.st.c, if c.firstSent then nil else c.st.b, pts)
			c.firstSent = true
			c.sent = to
		end
	end
	local function endStroke()
		if cur then
			flush(true)
			cur = nil
			SprayClient.current = nil
		end
	end

	local function addPoint(aim)
		local part = aim.part :: BasePart
		local sd = getSide(aim.id, aim.side, part)
		if sd.synced == "no" and not arts[sd.key] then
			sd.synced = "yes" -- 빈 벽: 받을 것 없음
		end
		local qu, qv = CanvasMath.quant(aim.u), CanvasMath.quant(aim.v)
		local c = cur
		if c and (c.sd ~= sd or #c.st.p >= P.MaxStrokeNumbers - 2) then
			endStroke()
			c = nil
		end
		if not c then
			cidN += 1
			local st = newStroke(myId, cidBase + cidN, currentBrush())
			table.insert(sd.strokes, st)
			sd.byKey[myId .. "_" .. st.c] = st
			c = { sd = sd, st = st, sent = 0, firstSent = false, lastAdd = 0 }
			cur = c
			SprayClient.current = c
			lastMine = { id = aim.id, side = aim.side }
		end
		local st = c.st
		local p = st.p
		local n = #p
		local now = os.clock()
		if n >= 2 then
			local same = p[n - 1] == qu and p[n] == qv
			local moved = math.abs(p[n - 1] - qu) + math.abs(p[n] - qv)
			if same or moved < 1 then
				if now - c.lastAdd < 1 / 30 then
					return -- 가만히 있을 땐 초당 30점까지만 (흘러내림 판정용)
				end
				qu, qv = p[n - 1], p[n]
			end
		end
		c.lastAdd = now
		p[n + 1] = qu
		p[n + 2] = qv
		local idx = n // 2 + 1
		grow(sd, st, idx, idx)
		ensureTiles(sd, part, st)
		feedLive(sd, st, idx, idx)
	end

	function SprayClient.Undo()
		endStroke()
		if lastMine then
			Remotes.StrokeUndo:FireServer(lastMine.id, lastMine.side)
		end
	end

	function SprayClient.Tag()
		if player:GetAttribute("Busted") then
			return
		end
		local aim = SprayClient.aim
		if os.clock() < SprayClient.tagReadyAt then
			SprayClient.toast("스프레이 흔드는 중…")
		elseif aim and aim.inRange then
			SprayClient.tagReadyAt = os.clock() + P.TagCooldown
			local size = math.clamp(SprayClient.nozzle - 1, 1, 3)
			Remotes.TagRequest:FireServer(aim.id, aim.side, aim.u, aim.v, currentBrush(), size)
		else
			SprayClient.toast("벽에 붙어서 써!")
		end
	end

	function SprayClient.Like()
		local look = SprayClient.lookArt
		if not look then
			SprayClient.toast("좋아하는 그림을 바라보고 L!")
			return
		end
		if look.mine then
			SprayClient.toast("내 작품엔 좋아요를 못 눌러")
			return
		end
		if liked[look.key] then
			SprayClient.toast("이미 좋아요를 눌렀어")
			return
		end
		liked[look.key] = true
		Remotes.Like:FireServer(look.id, look.side)
	end

	function SprayClient.CycleColor()
		SprayClient.colorIndex = SprayClient.colorIndex % #P.Palette + 1
	end
	function SprayClient.SetNozzle(n: number)
		SprayClient.nozzle = math.clamp(n, 1, #BrushMath.Nozzles)
	end

	------------------------------------------------------------ 좋아요 효과 (하트)
	Remotes.LikeFx.OnClientEvent:Connect(function(_, _, kind, pos, name)
		if typeof(pos) ~= "Vector3" or (pos - camera.CFrame.Position).Magnitude > 400 then
			return
		end
		local anchor = Instance.new("Part")
		anchor.Transparency = 1
		anchor.Anchored = true
		anchor.CanCollide = false
		anchor.CanQuery = false
		anchor.CanTouch = false
		anchor.Size = Vector3.one * 0.2
		anchor.Position = pos
		anchor.Parent = folder
		local bb = Instance.new("BillboardGui")
		bb.Size = UDim2.fromOffset(160, 70)
		bb.AlwaysOnTop = true
		bb.MaxDistance = 400
		bb.Parent = anchor
		local heart = UiKit.label(bb, "♥", 44, UiKit.TITLE, if kind == "tourist" then C.yellow else C.pink)
		heart.AutomaticSize = Enum.AutomaticSize.None
		heart.Size = UDim2.new(1, 0, 0, 44)
		UiKit.textStroke(heart, 3)
		local who = UiKit.label(bb, if kind == "tourist" then "관광객" else tostring(name), 16, UiKit.BODY, C.cream)
		who.AutomaticSize = Enum.AutomaticSize.None
		who.Size = UDim2.new(1, 0, 0, 20)
		who.Position = UDim2.fromOffset(0, 44)
		UiKit.textStroke(who, 2)
		UiKit.pop(heart, 0.2)
		UiKit.tween(anchor, 1.6, { Position = pos + Vector3.new(0, 6, 0) })
		task.delay(1.1, function()
			UiKit.tween(heart, 0.5, { TextTransparency = 1 })
			UiKit.tween(who, 0.5, { TextTransparency = 1 })
		end)
		task.delay(1.7, anchor.Destroy, anchor)
		if SprayClient.onLikeFx then
			SprayClient.onLikeFx(kind, pos, tostring(name))
		end
	end)

	------------------------------------------------------------ 입력
	local mouseDown = false
	local rmbAt = 0
	local digits = {
		[Enum.KeyCode.One] = 1,
		[Enum.KeyCode.Two] = 2,
		[Enum.KeyCode.Three] = 3,
		[Enum.KeyCode.Four] = 4,
		[Enum.KeyCode.Five] = 5,
		[Enum.KeyCode.Six] = 6,
		[Enum.KeyCode.Seven] = 7,
		[Enum.KeyCode.Eight] = 8,
		[Enum.KeyCode.Nine] = 9,
	}
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or not Skate.enabled then
			return
		end
		local kc = input.KeyCode
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			mouseDown = true
		elseif input.UserInputType == Enum.UserInputType.MouseButton2 then
			rmbAt = os.clock()
		elseif kc == Enum.KeyCode.T then
			SprayClient.TogglePrecision()
		elseif kc == Enum.KeyCode.Q then
			SprayClient.SetNozzle(SprayClient.nozzle - 1)
		elseif kc == Enum.KeyCode.E then
			SprayClient.SetNozzle(SprayClient.nozzle + 1)
		elseif kc == Enum.KeyCode.LeftBracket then
			SprayClient.spread = math.max(0, SprayClient.spread - 0.1)
		elseif kc == Enum.KeyCode.RightBracket then
			SprayClient.spread = math.min(1, SprayClient.spread + 0.1)
		elseif kc == Enum.KeyCode.Minus then
			SprayClient.opacity = math.max(0.1, SprayClient.opacity - 0.1)
		elseif kc == Enum.KeyCode.Equals then
			SprayClient.opacity = math.min(1, SprayClient.opacity + 0.1)
		elseif kc == Enum.KeyCode.Backspace or (kc == Enum.KeyCode.Z and UserInputService:IsKeyDown(Enum.KeyCode.LeftControl)) then
			SprayClient.Undo()
		elseif kc == Enum.KeyCode.F then
			SprayClient.Tag()
		elseif kc == Enum.KeyCode.L then
			SprayClient.Like()
		elseif kc == Enum.KeyCode.P then
			if SprayClient.TogglePicker then
				SprayClient.TogglePicker()
			end
		elseif digits[kc] then
			SprayClient.colorIndex = digits[kc]
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			mouseDown = false
		elseif input.UserInputType == Enum.UserInputType.MouseButton2 then
			if os.clock() - rmbAt < 0.35 and Skate.enabled then
				SprayClient.TogglePrecision()
			end
		end
	end)
	UserInputService.InputChanged:Connect(function(input, processed)
		if processed or input.UserInputType ~= Enum.UserInputType.MouseWheel or not Skate.enabled then
			return
		end
		local z = input.Position.Z
		if SprayClient.precision then
			prec.dist = math.clamp(prec.dist * (1 - 0.14 * z), 2.5, 26)
		else
			SprayClient.SetNozzle(SprayClient.nozzle + (if z > 0 then 1 else -1))
		end
	end)
	-- 터치: 정밀 모드에서는 손가락 위치에 그림
	local touchPos: Vector2? = nil
	UserInputService.TouchStarted:Connect(function(t, processed)
		if not processed and SprayClient.precision then
			touchPos = Vector2.new(t.Position.X, t.Position.Y)
		end
	end)
	UserInputService.TouchMoved:Connect(function(t)
		if touchPos then
			touchPos = Vector2.new(t.Position.X, t.Position.Y)
		end
	end)
	UserInputService.TouchEnded:Connect(function()
		touchPos = nil
	end)

	------------------------------------------------------------ 조준·칠하기 (매 프레임)
	local rayParams = RaycastParams.new()
	rayParams.FilterType = Enum.RaycastFilterType.Exclude
	local wasSpraying = false

	RunService.RenderStepped:Connect(function()
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
		SprayClient.aim = nil
		SprayClient.lookArt = nil
		SprayClient.hint = ""
		if not root or not Skate.enabled then
			beam.Enabled, mist.Enabled = false, false
			cursorGui.Enabled = false
			Skate.spraying = false
			return
		end
		local cops = Workspace:FindFirstChild("ParisCops")
		rayParams.FilterDescendantsInstances = if cops then { char, folder, cops } else { char, folder }
		local screen: Vector2
		if touchPos then
			screen = touchPos :: Vector2
		elseif UserInputService.MouseEnabled then
			screen = UserInputService:GetMouseLocation()
		else
			screen = camera.ViewportSize / 2
		end
		local ray = camera:ViewportPointToRay(screen.X, screen.Y)
		local hit = Workspace:Raycast(ray.Origin, ray.Direction * 250, rayParams)
		local aim = nil
		if hit and typeof(hit.Instance:GetAttribute("WallId")) == "number" then
			local part = hit.Instance :: BasePart
			local lp = part.CFrame:PointToObjectSpace(hit.Position)
			local ln = part.CFrame:VectorToObjectSpace(hit.Normal)
			local side, u, v = CanvasMath.localToUV(lp.X, lp.Y, lp.Z, ln.X, part.Size.Y, part.Size.Z)
			if side then
				local dist = (hit.Position - root.Position).Magnitude
				local id = part:GetAttribute("WallId") :: number
				aim = {
					part = part,
					id = id,
					side = side,
					u = math.clamp(u, 0, part.Size.Z),
					v = math.clamp(v, 0, part.Size.Y),
					pos = hit.Position,
					normal = hit.Normal,
					dist = dist,
					inRange = dist <= P.Reach,
				}
				if dist > P.Reach then
					SprayClient.hint = "벽에 더 가까이!"
				end
				-- 바라보는 작품
				local k = sideKey(id, side)
				local info = arts[k]
				if info and (info.area or 0) >= A.MinArea and dist <= A.LikeDistance then
					SprayClient.lookArt = {
						key = k,
						id = id,
						side = side,
						info = info,
						mine = info.artist == myId,
						liked = liked[k] == true,
					}
				end
			end
		end
		SprayClient.aim = aim

		local busted = player:GetAttribute("Busted") == true
		local held = mouseDown or SprayClient.sprayHeld or (touchPos ~= nil and SprayClient.precision)
		local spraying = held and aim ~= nil and aim.inRange and not busted
		SprayClient.spraying = spraying
		Skate.spraying = spraying
		local brushR = BrushMath.radius(currentBrush())
		local col = currentColor()

		-- 붓 커서
		if aim and (aim.inRange or SprayClient.precision) then
			local n = aim.normal
			local p = aim.pos + n * (P.CanvasOffset + 0.08)
			local d = math.max(0.25, brushR * 2)
			cursor.Size = Vector3.new(d, d, 0.05)
			cursor.CFrame = CFrame.lookAt(p, p + n)
			cursorGui.Enabled = true
			ringStroke.Color = if aim.inRange then col else C.red
			dot.BackgroundColor3 = col
			dot.Visible = d < 3
		else
			cursorGui.Enabled = false
		end

		local nozzle = handAttachment()
		beam.Enabled = spraying and nozzle ~= nil
		mist.Enabled = spraying
		if spraying then
			beam.Attachment0 = nozzle
			beam.Color = ColorSequence.new(col)
			beam.Width1 = math.max(0.15, brushR * 2.2)
			mist.Color = ColorSequence.new(col)
			mist.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, math.max(0.08, brushR * 0.8)), NumberSequenceKeypoint.new(1, 0) })
			hitAtt.WorldPosition = aim.pos
			addPoint(aim)
		elseif wasSpraying then
			endStroke()
		end
		wasSpraying = spraying
		flush(false)
	end)
end

return SprayClient
