--[[
	서버 칠하기: 칠할 수 있는 벽 등록, 요청 검증, 점수·점령, 모두에게 알림.
	칠한 자국(원판)은 서버에 만들지 않습니다. 각 클라이언트가 가까운 벽만 그립니다.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("ParisShared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local PaintMath = require(Shared:WaitForChild("PaintMath"))

local P = GameConfig.Paint
local CELL = P.Cell

type Wall = {
	id: number,
	part: BasePart,
	cols: number,
	rows: number,
	cells: { [number]: number }, -- key → 칠한 사람 userId
	colors: { [number]: number }, -- key → 색 번호
	counts: { [number]: number }, -- userId → 칸 수
	owner: number?,
	ownerColor: number?,
	tags: { any },
}

local PaintService = {}
local walls: { [number]: Wall } = {}
local wallCount = 0
local hooks
local remotes
local buckets: { [Player]: { tokens: number, t: number, tagAt: number } } = {}

local function bucket(player: Player)
	local b = buckets[player]
	if not b then
		b = { tokens = P.RateLimit, t = os.clock(), tagAt = -999 }
		buckets[player] = b
	end
	local now = os.clock()
	b.tokens = math.min(P.RateLimit, b.tokens + (now - b.t) * P.RateLimit)
	b.t = now
	return b
end

local function cellWorld(w: Wall, side: number, col: number, row: number): Vector3
	local p = w.part
	local x, y, z = PaintMath.cellToLocal(side, col, row, p.Size.X, p.Size.Y, p.Size.Z, CELL)
	return p.CFrame:PointToWorldSpace(Vector3.new(x, y, z))
end

local function inReach(player: Player, w: Wall, side: number, col: number, row: number): boolean
	local char = player.Character
	local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return false
	end
	-- 네트워크 지연 여유 8스터드
	return (cellWorld(w, side, col, row) - root.Position).Magnitude <= P.Reach + 8
end

local function setCell(w: Wall, uid: number, key: number, color: number, changes: { number }): number
	local prev = w.cells[key]
	local gained = 0
	if prev ~= uid then
		gained = P.CellScore -- 새 칸이거나 남의 칸을 덮음
		if prev then
			w.counts[prev] = math.max(0, (w.counts[prev] or 1) - 1)
		end
		w.counts[uid] = (w.counts[uid] or 0) + 1
		w.cells[key] = uid
	elseif w.colors[key] == color then
		return 0
	end
	w.colors[key] = color
	table.insert(changes, key)
	table.insert(changes, color)
	return gained
end

local function checkOwner(w: Wall, player: Player, color: number)
	local uid = player.UserId
	local mine = w.counts[uid] or 0
	if mine < P.ClaimCells or w.owner == uid then
		return
	end
	if w.owner and (w.counts[w.owner] or 0) >= mine then
		return -- 아직 기존 주인이 더 많이 칠함
	end
	local old = w.owner
	w.owner = uid
	w.ownerColor = color
	hooks.wallsChanged(uid, 1)
	if old then
		hooks.wallsChanged(old, -1)
		hooks.toastUser(old, "벽을 빼앗겼어!")
	end
	hooks.addScore(player, P.ClaimScore)
	hooks.toast(player, if old then ("벽 탈환! +%d"):format(P.ClaimScore) else ("벽 점령! +%d"):format(P.ClaimScore))
	remotes.WallOwner:FireAllClients(w.id, uid, color)
end

local function validColor(c): boolean
	return typeof(c) == "number" and c == math.floor(c) and c >= 1 and c <= #P.Palette
end
local function validSize(s): boolean
	return typeof(s) == "number" and s == math.floor(s) and s >= 1 and s <= #P.BrushRadius
end
local function validInt(v, lo: number, hi: number): boolean
	return typeof(v) == "number" and v == v and v == math.floor(v) and v >= lo and v <= hi
end

local function onPaint(player: Player, wallId, pts, color, size)
	if not (validInt(wallId, 1, wallCount) and typeof(pts) == "table" and validColor(color) and validSize(size)) then
		return
	end
	if hooks.isBusted(player) then
		return
	end
	local w = walls[wallId]
	local b = bucket(player)
	local n = math.min(#pts // 3, 40)
	if n <= 0 or b.tokens < 1 then
		return
	end
	local changes, score = {}, 0
	local radius = P.BrushRadius[size]
	local covered = {}
	local accepted = false
	for i = 0, n - 1 do
		if b.tokens < 1 then
			break
		end
		local side, col, row = pts[i * 3 + 1], pts[i * 3 + 2], pts[i * 3 + 3]
		if validInt(side, 0, 1) and validInt(col, 0, w.cols - 1) and validInt(row, 0, w.rows - 1) and inReach(player, w, side, col, row) then
			b.tokens -= 1
			accepted = true
			table.clear(covered)
			PaintMath.brush(col, row, radius, w.cols, w.rows, covered)
			for j = 1, #covered, 2 do
				score += setCell(w, player.UserId, PaintMath.key(side, covered[j + 1], covered[j]), color, changes)
			end
		end
	end
	if accepted then
		hooks.markLoud(player, 0.35) -- 칠하는 동안은 "시끄러움" → 경찰 시야에 걸리면 수배
	end
	if #changes > 0 then
		remotes.PaintCells:FireAllClients(wallId, changes)
		if score > 0 then
			hooks.addScore(player, score)
		end
		checkOwner(w, player, color)
	end
end

local function onTag(player: Player, wallId, side, col, row, color, size)
	if not (validInt(wallId, 1, wallCount) and validInt(side, 0, 1) and validColor(color) and validSize(size)) then
		return
	end
	if hooks.isBusted(player) then
		return
	end
	local w = walls[wallId]
	if not (validInt(col, 0, w.cols - 1) and validInt(row, 0, w.rows - 1)) then
		return
	end
	local b = bucket(player)
	local now = os.clock()
	if now - b.tagAt < P.TagCooldown - 0.2 or not inReach(player, w, side, col, row) then
		return
	end
	b.tagAt = now
	local word = P.TagWords[math.random(1, #P.TagWords)]
	local height = math.min(P.TagHeight[size], w.rows * CELL * 0.9)
	local tag = {
		side = side,
		col = col,
		row = row,
		word = word,
		color = color,
		height = height,
		rot = (math.random() - 0.5) * 0.3,
	}
	table.insert(w.tags, tag)
	if #w.tags > 6 then
		table.remove(w.tags, 1)
	end
	local changes, score = {}, 0
	local rect = PaintMath.tagRect(col, row, word, height, CELL, w.cols, w.rows)
	for j = 1, #rect, 2 do
		score += setCell(w, player.UserId, PaintMath.key(side, rect[j + 1], rect[j]), color, changes)
	end
	remotes.TagStamp:FireAllClients(wallId, tag)
	if #changes > 0 then
		remotes.PaintCells:FireAllClients(wallId, changes)
	end
	if score > 0 then
		hooks.addScore(player, score)
	end
	checkOwner(w, player, color)
	hooks.markLoud(player, 0.8)
	hooks.noise(player, P.TagNoiseRadius, P.TagSearchTime)
end

-- 접속한 플레이어에게 현재 상태를 200벽씩 나눠 보냄
local function sendSnapshot(player: Player)
	local batch = {}
	local function flush()
		if #batch > 0 then
			remotes.Snapshot:FireClient(player, batch)
			batch = {}
		end
	end
	for id, w in walls do
		if next(w.colors) or #w.tags > 0 then
			local flat = {}
			for key, color in w.colors do
				table.insert(flat, key)
				table.insert(flat, color)
			end
			table.insert(batch, { id, flat, w.tags, w.owner or 0, w.ownerColor or 0 })
			if #batch >= 200 then
				flush()
			end
		end
	end
	flush()
end

function PaintService.Init(mapRoot: Instance, remoteTable, hookTable)
	remotes = remoteTable
	hooks = hookTable
	for _, d in mapRoot:GetDescendants() do
		if d:IsA("BasePart") and (d:GetAttribute("Facade") or d:GetAttribute("QuayWall")) then
			local cols, rows = PaintMath.dims(d.Size.Y, d.Size.Z, CELL, P.PaintHeight)
			if cols > 0 and rows > 0 then
				wallCount += 1
				d:SetAttribute("WallId", wallCount)
				walls[wallCount] = {
					id = wallCount,
					part = d,
					cols = cols,
					rows = rows,
					cells = {},
					colors = {},
					counts = {},
					owner = nil,
					ownerColor = nil,
					tags = {},
				}
			end
		end
	end
	workspace:SetAttribute("PaintWallCount", wallCount)
	remotes.PaintRequest.OnServerEvent:Connect(onPaint)
	remotes.TagRequest.OnServerEvent:Connect(onTag)
	remotes.ClientReady.OnServerEvent:Connect(sendSnapshot)
	return wallCount
end

function PaintService.Forget(player: Player)
	buckets[player] = nil
end

return PaintService
