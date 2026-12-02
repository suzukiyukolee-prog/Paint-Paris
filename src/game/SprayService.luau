--[[
	서버 스프레이 v2: 획(스트로크) 단위로 받고, 확인하고, 다른 사람에게 전함.
	- 벽 한 면(wallId, side) = 작품 하나. 가장 많이 그린 사람이 작가.
	- 늦게 온 사람은 가까운 벽에 대해 WallSync 를 요청 → 그 면의 획 전부를 받음.
	- 좋아요: 플레이어(Like) + 관광객(서버가 작품 품질을 보고 가끔 줌). 좋아요 점수는 작가들에게 그린 양만큼 나눔.
	그리는 픽셀은 서버에 없음. 각 화면이 같은 획으로 같은 그림을 그림(BrushMath 가 결정적).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("ParisShared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local BrushMath = require(Shared:WaitForChild("BrushMath"))
local CanvasMath = require(Shared:WaitForChild("CanvasMath"))

local P = GameConfig.Paint
local A = GameConfig.Art
local Q = CanvasMath.Q

type Stroke = { a: number, c: number, b: any, p: { number }, t: number, area: number, ink: number }
type Side = {
	strokes: { Stroke },
	byKey: { [string]: Stroke },
	points: number,
	area: number,
	inkBy: { [number]: number },
	colors: { [number]: boolean },
	colorCount: number,
	finePoints: number,
	likes: number,
	likedBy: { [number]: boolean },
	tourLikes: number,
	artist: number?,
	tags: { any },
}
type Wall = { id: number, part: BasePart, sides: { [number]: Side } }

local SprayService = {}
local walls: { [number]: Wall } = {}
local wallCount = 0
local remotes, hooks
local buckets: { [Player]: { tokens: number, t: number, tagAt: number } } = {}

local function newSide(): Side
	return {
		strokes = {},
		byKey = {},
		points = 0,
		area = 0,
		inkBy = {},
		colors = {},
		colorCount = 0,
		finePoints = 0,
		likes = 0,
		likedBy = {},
		tourLikes = 0,
		artist = nil,
		tags = {},
	}
end

local function sideOf(w: Wall, side: number): Side
	local s = w.sides[side]
	if not s then
		s = newSide()
		w.sides[side] = s
	end
	return s
end

local function bucket(player: Player)
	local b = buckets[player]
	if not b then
		b = { tokens = P.PointRate, t = os.clock(), tagAt = -999 }
		buckets[player] = b
	end
	local now = os.clock()
	b.tokens = math.min(P.PointRate, b.tokens + (now - b.t) * P.PointRate)
	b.t = now
	return b
end

local function isInt(v, lo: number, hi: number): boolean
	return typeof(v) == "number" and v == v and v == math.floor(v) and v >= lo and v <= hi
end
local function isNum(v, lo: number, hi: number): boolean
	return typeof(v) == "number" and v == v and v >= lo and v <= hi
end

local function validBrush(b): boolean
	return typeof(b) == "table"
		and isInt(b.n, 1, #BrushMath.Nozzles)
		and isInt(b.r, 0, 255)
		and isInt(b.g, 0, 255)
		and isInt(b.b, 0, 255)
		and isNum(b.o, 0.05, 1)
		and isNum(b.s, 0, 1)
end

-- 그림 좌표(스터드) → 월드 위치
local function uvWorld(w: Wall, side: number, u: number, v: number): Vector3
	local part = w.part
	local x, y, z = CanvasMath.uvToLocal(side, u, v, part.Size.X, part.Size.Y, part.Size.Z, 0)
	return part.CFrame:PointToWorldSpace(Vector3.new(x, y, z))
end

local function rootOf(player: Player): BasePart?
	local c = player.Character
	return c and c:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function inReach(player: Player, w: Wall, side: number, u: number, v: number): boolean
	local r = rootOf(player)
	if not r then
		return false
	end
	-- 지연 여유 10스터드
	return (uvWorld(w, side, u, v) - r.Position).Magnitude <= P.Reach + 10
end

local function userName(uid: number): string
	local p = Players:GetPlayerByUserId(uid)
	return if p then p.DisplayName else "누군가"
end

local function artInfo(w: Wall, side: number, s: Side)
	local part = w.part
	local x, _, z = CanvasMath.uvToLocal(side, part.Size.Z / 2, 0, part.Size.X, part.Size.Y, part.Size.Z, 2)
	local p = part.CFrame:PointToWorldSpace(Vector3.new(x, 0, z))
	return {
		x = math.floor(p.X),
		z = math.floor(p.Z),
		artist = s.artist or 0,
		artistName = if s.artist then userName(s.artist) else "",
		likes = s.likes,
		area = math.floor(s.area),
	}
end

local function broadcastInfo(w: Wall, side: number, s: Side)
	remotes.ArtUpdate:FireAllClients(w.id, side, artInfo(w, side, s))
end

local function recomputeArtist(w: Wall, side: number, s: Side)
	local best, bestInk = nil, 0
	for uid, ink in s.inkBy do
		if ink > bestInk then
			best, bestInk = uid, ink
		end
	end
	if best ~= s.artist then
		s.artist = best
		broadcastInfo(w, side, s)
	end
end

-- 작품 품질 0~1 (관광객 반응 확률에 씀): 크기·색 수·세밀함·획 수
function SprayService.Quality(s): number
	local detail = if s.points > 0 then s.finePoints / s.points else 0
	return 0.4 * math.min(1, s.area / A.AreaFull)
		+ 0.25 * math.min(1, s.colorCount / A.ColorsFull)
		+ 0.2 * math.min(1, detail * 3)
		+ 0.15 * math.min(1, #s.strokes / A.StrokesFull)
end

-- 좋아요 점수를 그린 양만큼 작가들에게 나눔 (15% 넘게 그린 사람만)
local function payLikes(s: Side, value: number)
	local total = 0
	for _, ink in s.inkBy do
		total += ink
	end
	if total <= 0 then
		return
	end
	local eligible, eligibleInk = {}, 0
	for uid, ink in s.inkBy do
		if ink / total >= 0.15 then
			eligible[uid] = ink
			eligibleInk += ink
		end
	end
	for uid, ink in eligible do
		hooks.addScoreUser(uid, math.floor(value * ink / eligibleInk + 0.5))
		hooks.likesChanged(uid, 1)
	end
end

local function strokeStats(stroke: Stroke)
	local r = BrushMath.radius(stroke.b)
	local p = stroke.p
	local len = 0
	for i = 3, #p - 1, 2 do
		local du, dv = (p[i] - p[i - 2]) / Q, (p[i + 1] - p[i - 1]) / Q
		len += math.sqrt(du * du + dv * dv)
	end
	local area = (len + r) * 2 * r
	return area, area * (stroke.b.o or 1)
end

local function onSeg(player: Player, wallId, side, cid, brush, pts)
	if not (isInt(wallId, 1, wallCount) and isInt(side, 0, 1) and isInt(cid, 1, 2 ^ 31) and typeof(pts) == "table") then
		return
	end
	if hooks.isBusted(player) then
		return
	end
	local n = #pts
	if n < 2 or n % 2 ~= 0 or n > P.MaxSegNumbers then
		return
	end
	local w = walls[wallId]
	local part = w.part
	local maxU, maxV = part.Size.Z * Q, part.Size.Y * Q
	for i = 1, n, 2 do
		if not (isInt(pts[i], -Q, maxU + Q) and isInt(pts[i + 1], -Q, maxV + Q)) then
			return
		end
	end
	local b = bucket(player)
	if b.tokens < n / 2 then
		return
	end
	if not inReach(player, w, side, pts[1] / Q, pts[2] / Q) or not inReach(player, w, side, pts[n - 1] / Q, pts[n] / Q) then
		return
	end
	local s = sideOf(w, side)
	local uid = player.UserId
	local key = uid .. "_" .. cid
	local stroke = s.byKey[key]
	if not stroke then
		if not validBrush(brush) then
			return
		end
		if #s.strokes >= P.MaxStrokesPerSide or s.points >= P.MaxPointsPerSide then
			hooks.toast(player, "이 벽은 꽉 찼어! 다른 벽에 그려 봐")
			return
		end
		stroke = { a = uid, c = cid, b = { n = brush.n, r = brush.r, g = brush.g, b = brush.b, o = brush.o, s = brush.s }, p = {}, t = os.clock(), area = 0, ink = 0 }
		s.byKey[key] = stroke
		table.insert(s.strokes, stroke)
		local ck = (brush.r // 32) * 64 + (brush.g // 32) * 8 + brush.b // 32
		if not s.colors[ck] then
			s.colors[ck] = true
			s.colorCount += 1
		end
	elseif #stroke.p >= P.MaxStrokeNumbers then
		return
	end
	b.tokens -= n / 2
	table.move(pts, 1, n, #stroke.p + 1, stroke.p)
	s.points += n / 2
	if stroke.b.n == 1 then
		s.finePoints += n / 2
	end
	-- 넓이·잉크 다시 계산 (획 단위)
	local area, ink = strokeStats(stroke)
	s.area += area - stroke.area
	s.inkBy[uid] = (s.inkBy[uid] or 0) + ink - stroke.ink
	stroke.area, stroke.ink = area, ink
	recomputeArtist(w, side, s)
	hooks.markLoud(player, 0.35)
	-- 다른 사람에게 (본인은 이미 그렸음)
	local first = #stroke.p == n
	for _, other in Players:GetPlayers() do
		if other ~= player then
			remotes.StrokeCast:FireClient(other, wallId, side, uid, cid, if first then stroke.b else nil, pts)
		end
	end
end

local function onUndo(player: Player, wallId, side)
	if not (isInt(wallId, 1, wallCount) and isInt(side, 0, 1)) then
		return
	end
	local w = walls[wallId]
	local s = w.sides[side]
	if not s then
		return
	end
	local uid = player.UserId
	for i = #s.strokes, 1, -1 do
		local st = s.strokes[i]
		if st.a == uid then
			if os.clock() - st.t > P.UndoWindow then
				hooks.toast(player, "너무 오래된 획은 못 지워")
				return
			end
			table.remove(s.strokes, i)
			s.byKey[uid .. "_" .. st.c] = nil
			s.points -= #st.p / 2
			if st.b.n == 1 then
				s.finePoints -= #st.p / 2
			end
			s.area -= st.area
			s.inkBy[uid] = math.max(0, (s.inkBy[uid] or 0) - st.ink)
			recomputeArtist(w, side, s)
			remotes.StrokeRemove:FireAllClients(wallId, side, uid, st.c)
			return
		end
	end
end

-- 벽 한 면의 획 전부 보내기 (조각으로 나눠서)
local function onSync(player: Player, wallId, side)
	if not (isInt(wallId, 1, wallCount) and isInt(side, 0, 1)) then
		return
	end
	local w = walls[wallId]
	local s = w.sides[side]
	if not s then
		remotes.WallStrokes:FireClient(player, wallId, side, {}, true, nil, {})
		return
	end
	local batch, size = {}, 0
	for _, st in s.strokes do
		table.insert(batch, { a = st.a, c = st.c, b = st.b, p = st.p })
		size += #st.p
		if #batch >= 60 or size > 40000 then
			remotes.WallStrokes:FireClient(player, wallId, side, batch, false)
			batch, size = {}, 0
		end
	end
	remotes.WallStrokes:FireClient(player, wallId, side, batch, true, artInfo(w, side, s), s.tags)
end

-- 작품이 있는 면 목록 (들어올 때 한 번): 클라이언트는 이 중 가까운 면만 획을 받아 감
local function onIndex(player: Player)
	local list = {}
	for id, w in walls do
		for side, s in w.sides do
			if #s.strokes > 0 or #s.tags > 0 then
				table.insert(list, { id, side, artInfo(w, side, s) })
			end
		end
	end
	remotes.ArtIndex:FireClient(player, list)
end

local function onLike(player: Player, wallId, side)
	if not (isInt(wallId, 1, wallCount) and isInt(side, 0, 1)) then
		return
	end
	local w = walls[wallId]
	local s = w.sides[side]
	if not s or s.area < A.MinArea then
		return
	end
	local uid = player.UserId
	if (s.inkBy[uid] or 0) > 0 and s.artist == uid then
		hooks.toast(player, "내 작품엔 좋아요를 못 눌러")
		return
	end
	if s.likedBy[uid] then
		return
	end
	local r = rootOf(player)
	if not r or (r.Position - w.part.Position).Magnitude > A.LikeDistance + w.part.Size.Z / 2 then
		return
	end
	s.likedBy[uid] = true
	s.likes += 1
	payLikes(s, A.PlayerLikeScore)
	broadcastInfo(w, side, s)
	local x, y, z = CanvasMath.uvToLocal(side, w.part.Size.Z / 2, math.min(w.part.Size.Y, P.ArtCenterHeight), w.part.Size.X, w.part.Size.Y, w.part.Size.Z, 1)
	remotes.LikeFx:FireAllClients(wallId, side, "player", w.part.CFrame:PointToWorldSpace(Vector3.new(x, y, z)), player.DisplayName)
	if s.artist then
		hooks.toastUser(s.artist, ("♥ %s님이 네 그림을 좋아해! +%d"):format(player.DisplayName, A.PlayerLikeScore))
	end
end

local function onTag(player: Player, wallId, side, u, v, brush, size)
	if not (isInt(wallId, 1, wallCount) and isInt(side, 0, 1) and isNum(u, -1, 4000) and isNum(v, -1, 4000) and validBrush(brush) and isInt(size, 1, 3)) then
		return
	end
	if hooks.isBusted(player) then
		return
	end
	local w = walls[wallId]
	local b = bucket(player)
	local now = os.clock()
	if now - b.tagAt < P.TagCooldown - 0.2 or not inReach(player, w, side, u, v) then
		return
	end
	b.tagAt = now
	local s = sideOf(w, side)
	local height = math.min(P.TagHeight[size], w.part.Size.Y * 0.9)
	local word = P.TagWords[math.random(1, #P.TagWords)]
	local tag = { u = u, v = v, word = word, r = brush.r, g = brush.g, b = brush.b, height = height, rot = (math.random() - 0.5) * 0.3 }
	table.insert(s.tags, tag)
	if #s.tags > 8 then
		table.remove(s.tags, 1)
	end
	local area = height * height * 0.62 * #word
	s.area += area
	s.inkBy[player.UserId] = (s.inkBy[player.UserId] or 0) + area
	recomputeArtist(w, side, s)
	remotes.TagStamp:FireAllClients(wallId, side, tag)
	hooks.markLoud(player, 0.8)
	hooks.noise(player, P.TagNoiseRadius, P.TagSearchTime)
end

-- 관광객 반응 (몇 초마다): 품질이 좋을수록, 아직 좋아요가 적을수록 자주
local function tourists()
	for id, w in walls do
		for side, s in w.sides do
			if s.artist and s.area >= A.MinArea and s.tourLikes < A.TourLikeCap and Players:GetPlayerByUserId(s.artist) then
				local q = SprayService.Quality(s)
				local p = q * A.TourBaseChance / (1 + s.tourLikes / A.TourSoftCap)
				if math.random() < p then
					s.tourLikes += 1
					s.likes += 1
					payLikes(s, A.TourLikeScore)
					broadcastInfo(w, side, s)
					local x, y, z = CanvasMath.uvToLocal(side, w.part.Size.Z / 2, 0, w.part.Size.X, w.part.Size.Y, w.part.Size.Z, 4)
					remotes.LikeFx:FireAllClients(id, side, "tourist", w.part.CFrame:PointToWorldSpace(Vector3.new(x, y, z)), "")
					hooks.toastUser(s.artist, ("♥ 관광객이 네 그림을 좋아해! +%d"):format(A.TourLikeScore))
				end
			end
		end
	end
end

function SprayService.Init(mapRoot: Instance, remoteTable, hookTable)
	remotes = remoteTable
	hooks = hookTable
	for _, d in mapRoot:GetDescendants() do
		if d:IsA("BasePart") and d:GetAttribute("Paintable") then
			wallCount += 1
			d:SetAttribute("WallId", wallCount)
			walls[wallCount] = { id = wallCount, part = d, sides = {} }
		end
	end
	workspace:SetAttribute("PaintWallCount", wallCount)
	remotes.StrokeSeg.OnServerEvent:Connect(onSeg)
	remotes.StrokeUndo.OnServerEvent:Connect(onUndo)
	remotes.WallSync.OnServerEvent:Connect(onSync)
	remotes.ArtIndex.OnServerEvent:Connect(onIndex)
	remotes.Like.OnServerEvent:Connect(onLike)
	remotes.TagRequest.OnServerEvent:Connect(onTag)
	task.spawn(function()
		while true do
			task.wait(A.TourTick)
			tourists()
		end
	end)
	return wallCount
end

function SprayService.Forget(player: Player)
	buckets[player] = nil
end

return SprayService
