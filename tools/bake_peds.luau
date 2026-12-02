-- 행인이 걸을 인도 그래프와 머무는 자리(벤치·구경)를 미리 계산해 src/props/PedPaths.luau 에 저장 (Lune)
-- 실행: lune run tools/bake_peds.luau   (저장소 맨 위 폴더에서. 지도 데이터를 다시 만든 뒤에도 실행)
--[[
	방법 (GTA 의 보행 노드와 같은 생각: 길찾기를 게임 중에 하지 않고 미리 구워 둠)
	1. 도로 중심선을 양옆으로 밀어 인도 줄을 만든다. 8스터드마다 점을 찍고,
	   건물 안·벽 근처·물 위(다리 제외)·소품 자리·큰길 아스팔트 위인 점은 버린다.
	   자리가 없으면 조금 안쪽/바깥쪽 후보를 차례로 써 본다(좁은 골목은 길 가장자리).
	2. 살아남은 점이 이어진 구간 = 줄(lane). 꼭짓점을 줄여 저장.
	3. 줄 끝에서 가까운 다른 줄로 가는 연결(link)을 만든다(벽·물을 가로지르지 않을 때만).
	   교차로의 횡단과 모퉁이 돌기가 여기서 생긴다.
	4. 서로 이어진 덩어리가 너무 작으면 버린다(행인이 짧은 구간만 왔다 갔다 하지 않게).
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")

local function load(path: string)
	return luau.load(fs.readFile(path), { debugName = path })()
end

local Meta = load("src/data/Meta.luau")
local Roads = load("src/data/Roads.luau")
local River = load("src/data/River.luau")
local Terrain = load("src/data/Terrain.luau")
local Heroes = load("src/data/Heroes.luau")
local PropData = load("src/props/PropData.luau")

local HALF_X, HALF_Z = Meta.halfX, Meta.halfZ
local STEP = 8 -- 점 간격
local CLEAR = 2.6 -- 벽에서 떨어질 거리
local EDGE = 24 -- 지도 가장자리 여유
local LINK_R = 80 -- 줄 끝에서 연결을 찾는 거리
local MIN_COMPONENT = 600 -- 이보다 짧은 외딴 덩어리는 버림(스터드)

-- ---------- 벽(건물·강둑·난간) ----------
local WCELL = 32
local wallCells: { [number]: { number } } = {}
local segs: { number } = {} -- ax,az,bx,bz 반복
local function cellKey(cx: number, cz: number): number
	return (cx + 4096) * 8192 + (cz + 4096)
end
local function addWall(ax: number, az: number, bx: number, bz: number): number
	local id = #segs // 4
	table.insert(segs, ax)
	table.insert(segs, az)
	table.insert(segs, bx)
	table.insert(segs, bz)
	local pad = CLEAR + 1
	for cx = math.floor((math.min(ax, bx) - pad) / WCELL), math.floor((math.max(ax, bx) + pad) / WCELL) do
		for cz = math.floor((math.min(az, bz) - pad) / WCELL), math.floor((math.max(az, bz) + pad) / WCELL) do
			local k = cellKey(cx, cz)
			local c = wallCells[k]
			if not c then
				c = {}
				wallCells[k] = c
			end
			table.insert(c, id)
		end
	end
	return id
end

-- 건물(닫힌 윤곽): 안쪽 판정용으로 건물별 벽 목록과 경계 상자를 따로 둠
type Building = { x0: number, z0: number, x1: number, z1: number, w: { number } }
local BCELL = 128
local buildingCells: { [number]: { Building } } = {}
local buildingCount = 0
local function addBuilding(w: { number })
	local b: Building = { x0 = math.huge, z0 = math.huge, x1 = -math.huge, z1 = -math.huge, w = {} }
	for k = 1, #w - 4, 5 do
		local ax, az, bx, bz = w[k], w[k + 1], w[k + 2], w[k + 3]
		addWall(ax, az, bx, bz)
		table.insert(b.w, ax)
		table.insert(b.w, az)
		table.insert(b.w, bx)
		table.insert(b.w, bz)
		b.x0 = math.min(b.x0, ax, bx)
		b.x1 = math.max(b.x1, ax, bx)
		b.z0 = math.min(b.z0, az, bz)
		b.z1 = math.max(b.z1, az, bz)
	end
	if #b.w == 0 then
		return
	end
	buildingCount += 1
	for cx = math.floor(b.x0 / BCELL), math.floor(b.x1 / BCELL) do
		for cz = math.floor(b.z0 / BCELL), math.floor(b.z1 / BCELL) do
			local k = cellKey(cx, cz)
			local c = buildingCells[k]
			if not c then
				c = {}
				buildingCells[k] = c
			end
			table.insert(c, b)
		end
	end
end
for i = 1, Meta.blockChunks do
	for _, b in load(("src/data/Blocks%d.luau"):format(i)) do
		addBuilding(b.w)
	end
end
for _, h in Heroes do
	if not h.m then -- 공중에서 시작하는 부분(탑 윗단 등)은 땅에 벽이 없음
		addBuilding(h.w)
	end
end
for _, list in { River.quayWalls, River.parapets } do
	for _, q in list do
		addWall(q[1], q[2], q[3], q[4])
	end
end
for _, q in River.bridgeParapets do
	addWall(q.p[1], q.p[2], q.p[3], q.p[4])
end

local function distToSeg(px: number, pz: number, ax: number, az: number, bx: number, bz: number): number
	local dx, dz = bx - ax, bz - az
	local l = dx * dx + dz * dz
	local t = if l > 0 then math.clamp(((px - ax) * dx + (pz - az) * dz) / l, 0, 1) else 0
	local qx, qz = ax + t * dx - px, az + t * dz - pz
	return math.sqrt(qx * qx + qz * qz)
end

local function nearWall(px: number, pz: number): boolean
	local c = wallCells[cellKey(math.floor(px / WCELL), math.floor(pz / WCELL))]
	if c then
		for _, id in c do
			local o = id * 4
			if distToSeg(px, pz, segs[o + 1], segs[o + 2], segs[o + 3], segs[o + 4]) < CLEAR then
				return true
			end
		end
	end
	return false
end

local function insideBuilding(px: number, pz: number): boolean
	local c = buildingCells[cellKey(math.floor(px / BCELL), math.floor(pz / BCELL))]
	if not c then
		return false
	end
	for _, b in c do
		if px >= b.x0 and px <= b.x1 and pz >= b.z0 and pz <= b.z1 then
			local w = b.w
			local odd = false
			for k = 1, #w - 3, 4 do
				local az, bz = w[k + 1], w[k + 3]
				if (az > pz) ~= (bz > pz) then
					local x = w[k] + (pz - az) / (bz - az) * (w[k + 2] - w[k])
					if x > px then
						odd = not odd
					end
				end
			end
			if odd then
				return true
			end
		end
	end
	return false
end

local function segsCross(ax, az, bx, bz, cx, cz, dx, dz): boolean
	local d1 = (bx - ax) * (cz - az) - (bz - az) * (cx - ax)
	local d2 = (bx - ax) * (dz - az) - (bz - az) * (dx - ax)
	local d3 = (dx - cx) * (az - cz) - (dz - cz) * (ax - cx)
	local d4 = (dx - cx) * (bz - cz) - (dz - cz) * (bx - cx)
	return (d1 > 0) ~= (d2 > 0) and (d3 > 0) ~= (d4 > 0)
end

-- 선분 a→b 가 벽을 가로지르는가
local function crossesWall(ax: number, az: number, bx: number, bz: number): boolean
	local seen: { [number]: boolean } = {}
	for cx = math.floor(math.min(ax, bx) / WCELL), math.floor(math.max(ax, bx) / WCELL) do
		for cz = math.floor(math.min(az, bz) / WCELL), math.floor(math.max(az, bz) / WCELL) do
			local c = wallCells[cellKey(cx, cz)]
			if c then
				for _, id in c do
					if not seen[id] then
						seen[id] = true
						local o = id * 4
						if segsCross(ax, az, bx, bz, segs[o + 1], segs[o + 2], segs[o + 3], segs[o + 4]) then
							return true
						end
					end
				end
			end
		end
	end
	return false
end

-- ---------- 물·다리 ----------
local GCELL = Meta.cell
local GNX = math.ceil(HALF_X * 2 / GCELL) + 2
local GNZ = math.ceil(HALF_Z * 2 / GCELL) + 2
local GX0 = math.floor(-HALF_X / GCELL) - 1
local GZ0 = math.floor(-HALF_Z / GCELL) - 1
local water = buffer.create(GNX * GNZ)
for _, t in Terrain do
	if t[1] == 1 or t[1] == 2 then
		for iz = math.floor(t[3] / GCELL) - GZ0, math.ceil(t[5] / GCELL) - 1 - GZ0 do
			for ix = math.floor(t[2] / GCELL) - GX0, math.ceil(t[4] / GCELL) - 1 - GX0 do
				if ix >= 0 and ix < GNX and iz >= 0 and iz < GNZ then
					buffer.writeu8(water, iz * GNX + ix, 1)
				end
			end
		end
	end
end
local function isWater(px: number, pz: number): boolean
	local ix, iz = math.floor(px / GCELL) - GX0, math.floor(pz / GCELL) - GZ0
	if ix < 0 or ix >= GNX or iz < 0 or iz >= GNZ then
		return true
	end
	return buffer.readu8(water, iz * GNX + ix) == 1
end

local function inRings(px: number, pz: number, rings: { { number } }): boolean
	local odd = false
	for _, r in rings do
		local n = #r // 2
		for i = 0, n - 1 do
			local j = (i + 1) % n
			local ax, az, bx, bz = r[i * 2 + 1], r[i * 2 + 2], r[j * 2 + 1], r[j * 2 + 2]
			if (az > pz) ~= (bz > pz) and ax + (pz - az) / (bz - az) * (bx - ax) > px then
				odd = not odd
			end
		end
	end
	return odd
end
local DECK_PAD = 3 -- 다리 가장자리에서 떨어질 거리
local function onDeck(px: number, pz: number): boolean
	for _, d in River.decks do
		if distToSeg(px, pz, d.p[1], d.p[2], d.p[3], d.p[4]) < d.w / 2 - DECK_PAD then
			return true
		end
	end
	for _, s in River.shapes do
		if
			inRings(px + DECK_PAD, pz, s.r)
			and inRings(px - DECK_PAD, pz, s.r)
			and inRings(px, pz + DECK_PAD, s.r)
			and inRings(px, pz - DECK_PAD, s.r)
		then
			return true
		end
	end
	return false
end
-- 물 위가 아니거나 다리 위
local function dryGround(px: number, pz: number): boolean
	-- 가장자리 반 칸까지 물이 아니어야 강둑 끝에서 떨어지지 않음
	if isWater(px, pz) or isWater(px + 2, pz) or isWater(px - 2, pz) or isWater(px, pz + 2) or isWater(px, pz - 2) then
		return onDeck(px, pz)
	end
	return true
end

-- ---------- 소품(가로등·나무·벤치 등)은 피해서 걷기 ----------
local PROP_R = { lamp = 2, tree = 2.6, bench = 4, metro = 11, morris = 3.5, wallace = 2.5, kiosk = 6, terrace = 7, bike = 6, statue = 5, fountain = 7 }
local PCELL = 16
local propCells: { [number]: { number } } = {}
for kind, r in PROP_R do
	local arr = PropData[kind]
	if arr then
		for i = 1, #arr - 2, 3 do
			local x, z = arr[i], arr[i + 1]
			for cx = math.floor((x - r) / PCELL), math.floor((x + r) / PCELL) do
				for cz = math.floor((z - r) / PCELL), math.floor((z + r) / PCELL) do
					local k = cellKey(cx, cz)
					local c = propCells[k]
					if not c then
						c = {}
						propCells[k] = c
					end
					table.insert(c, x)
					table.insert(c, z)
					table.insert(c, r)
				end
			end
		end
	end
end
local function nearProp(px: number, pz: number): boolean
	local c = propCells[cellKey(math.floor(px / PCELL), math.floor(pz / PCELL))]
	if c then
		for i = 1, #c - 2, 3 do
			local dx, dz = c[i] - px, c[i + 1] - pz
			if dx * dx + dz * dz < c[i + 2] * c[i + 2] then
				return true
			end
		end
	end
	return false
end

-- ---------- 큰길 아스팔트 (k=1,2): 다른 길의 인도 줄이 그 위를 따라가지 않게 ----------
local RCELL = 64
local roadCells: { [number]: { number } } = {}
for ri, r in Roads do
	if r.k <= 2 then
		for i = 1, #r.p - 3, 2 do
			local ax, az, bx, bz = r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3]
			local pad = r.w / 2
			for cx = math.floor((math.min(ax, bx) - pad) / RCELL), math.floor((math.max(ax, bx) + pad) / RCELL) do
				for cz = math.floor((math.min(az, bz) - pad) / RCELL), math.floor((math.max(az, bz) + pad) / RCELL) do
					local k = cellKey(cx, cz)
					local c = roadCells[k]
					if not c then
						c = {}
						roadCells[k] = c
					end
					table.insert(c, ri)
					table.insert(c, i)
				end
			end
		end
	end
end
local function onBigRoad(px: number, pz: number, exceptRoad: number): boolean
	local c = roadCells[cellKey(math.floor(px / RCELL), math.floor(pz / RCELL))]
	if c then
		for j = 1, #c - 1, 2 do
			if c[j] ~= exceptRoad then
				local r = Roads[c[j]]
				local i = c[j + 1]
				if distToSeg(px, pz, r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3]) < r.w / 2 - 1 then
					return true
				end
			end
		end
	end
	return false
end

local function walkable(px: number, pz: number): boolean
	return math.abs(px) < HALF_X - EDGE
		and math.abs(pz) < HALF_Z - EDGE
		and not nearWall(px, pz)
		and not nearProp(px, pz)
		and dryGround(px, pz)
		and not insideBuilding(px, pz)
end

-- 선분 전체가 걸을 수 있는 땅인가 (연결·줄 조각 검사)
local function clearLine(ax: number, az: number, bx: number, bz: number, checkProps: boolean): boolean
	if crossesWall(ax, az, bx, bz) then
		return false
	end
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local n = math.max(1, math.ceil(len / 3))
	for i = 1, n - 1 do
		local t = i / n
		local x, z = ax + (bx - ax) * t, az + (bz - az) * t
		if nearWall(x, z) or not dryGround(x, z) or (checkProps and nearProp(x, z)) then
			return false
		end
	end
	return true
end

-- ---------- 1. 줄 만들기 ----------
type Lane = { number } -- x,z 반복
local lanes: { Lane } = {}
local rawSamples, keptSamples = 0, 0

local function simplify(pts: { number }): { number }
	-- 더글러스-포이커 (허용 오차 0.7스터드): 검사한 점에서 거의 벗어나지 않음
	local n = #pts // 2
	local keep = table.create(n, false)
	keep[1], keep[n] = true, true
	local stack = { 1, n }
	while #stack > 0 do
		local b = table.remove(stack) :: number
		local a = table.remove(stack) :: number
		local worst, wi = 0.7, 0
		for i = a + 1, b - 1 do
			local d = distToSeg(pts[i * 2 - 1], pts[i * 2], pts[a * 2 - 1], pts[a * 2], pts[b * 2 - 1], pts[b * 2])
			if d > worst then
				worst, wi = d, i
			end
		end
		-- 너무 긴 직선은 중간에 점을 남겨 연결 후보가 되게 함
		if wi == 0 and b - a > 12 then
			wi = (a + b) // 2
		end
		if wi > 0 then
			keep[wi] = true
			table.insert(stack, a)
			table.insert(stack, wi)
			table.insert(stack, wi)
			table.insert(stack, b)
		end
	end
	local out = {}
	for i = 1, n do
		if keep[i] then
			table.insert(out, pts[i * 2 - 1])
			table.insert(out, pts[i * 2])
		end
	end
	return out
end

local function flushRun(run: { number })
	if #run >= 6 then
		local len = 0
		for i = 1, #run - 3, 2 do
			len += math.sqrt((run[i + 2] - run[i]) ^ 2 + (run[i + 3] - run[i + 1]) ^ 2)
		end
		if len >= 20 then
			table.insert(lanes, simplify(run))
		end
	end
end

for ri, r in Roads do
	local half = r.w / 2
	-- 길 중심에서 옆으로 떨어질 거리 후보 (앞쪽이 우선)
	local cands: { number }
	if r.k == 4 then
		cands = { math.max(2, half * 0.5), math.max(2, half * 0.75), math.max(2, half * 0.25), half + 3 }
	elseif r.k == 3 then
		cands = { half + 4, half + 6, half + 2, half - 1, half - 4, half - 7 }
	else
		cands = { half + 4, half + 6, half + 8, half + 2 }
	end
	for side = -1, 1, 2 do
		local run: { number } = {}
		local lastOff: number? = nil
		local carry = 0
		for i = 1, #r.p - 3, 2 do
			local ax, az, bx, bz = r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3]
			local dx, dz = bx - ax, bz - az
			local len = math.sqrt(dx * dx + dz * dz)
			if len > 0.01 then
				local ux, uz = dx / len, dz / len
				local nx, nz = -uz * side, ux * side
				local s = carry
				while s <= len do
					rawSamples += 1
					local cx, cz = ax + ux * s, az + uz * s
					local found: number? = nil
					local order = cands
					if lastOff then
						order = { lastOff }
						for _, c in cands do
							if c ~= lastOff then
								table.insert(order, c)
							end
						end
					end
					for _, off in order do
						if off >= 1.5 then
							local px, pz = cx + nx * off, cz + nz * off
							if
								not onBigRoad(px, pz, ri)
								and walkable(px, pz)
								-- 길 중심에서 이 점까지 벽이 없어야 함(벽 너머 안뜰 등 제외)
								and not crossesWall(cx, cz, px, pz)
							then
								found = off
								break
							end
						end
					end
					if found then
						local px, pz = cx + nx * found, cz + nz * found
						local m = #run
						if m >= 2 then
							local qx, qz = run[m - 1], run[m]
							local gap = math.sqrt((px - qx) ^ 2 + (pz - qz) ^ 2)
							if gap > STEP * 2.5 or not clearLine(qx, qz, px, pz, false) then
								flushRun(run)
								run = {}
							elseif gap < 1.5 then
								px = nil :: any -- 모퉁이 안쪽에서 겹친 점은 건너뜀
							end
						end
						if px then
							table.insert(run, px)
							table.insert(run, pz)
							keptSamples += 1
						end
						lastOff = found
					else
						flushRun(run)
						run = {}
						lastOff = nil
					end
					s += STEP
				end
				carry = s - len
			end
		end
		flushRun(run)
	end
end

-- ---------- 2. 노드·간선 ----------
local nodeX: { number }, nodeZ: { number } = {}, {}
local laneStart: { number }, laneCount: { number } = {}, {}
local nodeLane: { number } = {}
for li, lane in lanes do
	laneStart[li] = #nodeX + 1
	laneCount[li] = #lane // 2
	for i = 1, #lane - 1, 2 do
		table.insert(nodeX, lane[i])
		table.insert(nodeZ, lane[i + 1])
		table.insert(nodeLane, li)
	end
end
local N = #nodeX

local NCELL = 64
local nodeCells: { [number]: { number } } = {}
for i = 1, N do
	local k = cellKey(math.floor(nodeX[i] / NCELL), math.floor(nodeZ[i] / NCELL))
	local c = nodeCells[k]
	if not c then
		c = {}
		nodeCells[k] = c
	end
	table.insert(c, i)
end

-- ---------- 3. 연결: 줄 끝 → 가까운 다른 줄의 점 ----------
local links: { number } = {}
local linked: { [number]: boolean } = {}
local function addLink(a: number, b: number)
	local k = math.min(a, b) * 1048576 + math.max(a, b)
	if not linked[k] then
		linked[k] = true
		table.insert(links, a)
		table.insert(links, b)
	end
end
for li = 1, #lanes do
	for _, e in { laneStart[li], laneStart[li] + laneCount[li] - 1 } do
		local ex, ez = nodeX[e], nodeZ[e]
		-- 줄마다 가장 가까운 점 하나씩
		local bestPerLane: { [number]: { d: number, n: number } } = {}
		local rc = math.ceil(LINK_R / NCELL)
		local ecx, ecz = math.floor(ex / NCELL), math.floor(ez / NCELL)
		for cx = ecx - rc, ecx + rc do
			for cz = ecz - rc, ecz + rc do
				local c = nodeCells[cellKey(cx, cz)]
				if c then
					for _, n in c do
						local l2 = nodeLane[n]
						if l2 ~= li then
							local d = math.sqrt((nodeX[n] - ex) ^ 2 + (nodeZ[n] - ez) ^ 2)
							if d < LINK_R and (not bestPerLane[l2] or d < bestPerLane[l2].d) then
								bestPerLane[l2] = { d = d, n = n }
							end
						end
					end
				end
			end
		end
		local cand = {}
		for _, b in bestPerLane do
			table.insert(cand, b)
		end
		table.sort(cand, function(a, b)
			return a.d < b.d
		end)
		local made = 0
		for _, c in cand do
			if made >= 4 then
				break
			end
			if clearLine(ex, ez, nodeX[c.n], nodeZ[c.n], true) then
				addLink(e, c.n)
				made += 1
			end
		end
	end
end

-- ---------- 4. 작은 외딴 덩어리 버리기 ----------
local parent = table.create(N, 0)
for i = 1, N do
	parent[i] = i
end
local function find(a: number): number
	while parent[a] ~= a do
		parent[a] = parent[parent[a]]
		a = parent[a]
	end
	return a
end
for li = 1, #lanes do
	for i = laneStart[li], laneStart[li] + laneCount[li] - 2 do
		parent[find(i)] = find(i + 1)
	end
end
for i = 1, #links - 1, 2 do
	parent[find(links[i])] = find(links[i + 1])
end
local compLen: { [number]: number } = {}
local function edgeLen(a: number, b: number): number
	return math.sqrt((nodeX[a] - nodeX[b]) ^ 2 + (nodeZ[a] - nodeZ[b]) ^ 2)
end
for li = 1, #lanes do
	for i = laneStart[li], laneStart[li] + laneCount[li] - 2 do
		local c = find(i)
		compLen[c] = (compLen[c] or 0) + edgeLen(i, i + 1)
	end
end
local keepLane = {}
local remap = table.create(N, 0)
local outNodes: { number } = {}
local outLanes: { number } = {}
local total, dropped, components = 0, 0, 0
for _, l in compLen do
	if l >= MIN_COMPONENT then
		components += 1
	end
end
for li = 1, #lanes do
	local c = find(laneStart[li])
	if (compLen[c] or 0) >= MIN_COMPONENT then
		keepLane[li] = true
		table.insert(outLanes, #outNodes // 2 + 1)
		table.insert(outLanes, laneCount[li])
		for i = laneStart[li], laneStart[li] + laneCount[li] - 1 do
			table.insert(outNodes, math.round(nodeX[i] * 10) / 10)
			table.insert(outNodes, math.round(nodeZ[i] * 10) / 10)
			remap[i] = #outNodes // 2
			if i > laneStart[li] then
				total += edgeLen(i - 1, i)
			end
		end
	else
		dropped += 1
	end
end
local outLinks: { number } = {}
for i = 1, #links - 1, 2 do
	local a, b = remap[links[i]], remap[links[i + 1]]
	if a > 0 and b > 0 then
		table.insert(outLinks, a)
		table.insert(outLinks, b)
	end
end

-- ---------- 머무는 자리 ----------
-- {x, z, yaw, 종류}  종류 1=벤치에 앉기  2=서서 구경(부키니스트·동상·분수·키오스크·모리스 기둥)  3=테라스 옆에서 수다
-- yaw: 행인이 보는 방향. 로블록스 LookVector = (-sin yaw, -cos yaw)
local spots: { number } = {}
local spotCount = { 0, 0, 0 }
local function r2(v: number): number
	return math.round(v * 100) / 100
end
local function addSpot(x: number, z: number, yaw: number, kind: number)
	table.insert(spots, math.round(x * 10) / 10)
	table.insert(spots, math.round(z * 10) / 10)
	table.insert(spots, r2(yaw))
	table.insert(spots, kind)
	spotCount[kind] += 1
end
do
	local arr = PropData.bench or {}
	for i = 1, #arr - 2, 3 do
		local x, z, yaw = arr[i], arr[i + 1], arr[i + 2]
		if math.abs(x) < HALF_X - EDGE and math.abs(z) < HALF_Z - EDGE and dryGround(x, z) and not insideBuilding(x, z) then
			addSpot(x, z, yaw, 1) -- 벤치 정면 = 앉은 사람이 보는 방향
		end
	end
	-- 소품 정면 쪽에 서서 소품을 바라봄
	local LOOK = { bouquiniste = 5, statue = 9, fountain = 11, kiosk = 8, morris = 6 }
	for kind, dist in LOOK do
		local list = PropData[kind] or {}
		for i = 1, #list - 2, 3 do
			local x, z, yaw = list[i], list[i + 1], list[i + 2]
			local fx, fz = -math.sin(yaw), -math.cos(yaw)
			local px, pz = x + fx * dist, z + fz * dist
			if walkable(px, pz) and not crossesWall(x + fx * 1.5, z + fz * 1.5, px, pz) and not onBigRoad(px, pz, 0) then
				addSpot(px, pz, yaw + math.pi, 2)
			end
		end
	end
	local ter = PropData.terrace or {}
	for i = 1, #ter - 2, 3 do
		local x, z, yaw = ter[i], ter[i + 1], ter[i + 2]
		local fx, fz = -math.sin(yaw), -math.cos(yaw)
		local px, pz = x + fx * 9, z + fz * 9
		if walkable(px, pz) and not onBigRoad(px, pz, 0) then
			addSpot(px, pz, yaw + math.pi / 2, 3)
		end
	end
end

-- ---------- 저장 ----------
local function list(t: { number }): string
	local parts = table.create(#t)
	for i, v in t do
		parts[i] = tostring(v)
	end
	return "{" .. table.concat(parts, ",") .. "}"
end
local outText = "-- 자동 생성 파일 (tools/bake_peds.luau). 직접 고치지 마세요.\n"
	.. "-- 지도 데이터 © OpenStreetMap contributors, ODbL 1.0\n"
	.. "-- 행인 보행 그래프: nodes={x,z,...}  lanes={첫 노드 번호, 노드 수, ...}(줄 안에서는 이웃 노드끼리 이어짐)\n"
	.. "-- links={노드 a, 노드 b, ...}(횡단·모퉁이)  spots={x,z,yaw,종류,...} 1=벤치 2=구경 3=수다\n"
	.. ("return {stamp=%q,nodes=%s,\nlanes=%s,\nlinks=%s,\nspots=%s}\n"):format(Meta.stamp, list(outNodes), list(outLanes), list(outLinks), list(spots))
fs.writeFile("src/props/PedPaths.luau", outText)

print(("벽 조각 %d, 건물 %d"):format(#segs // 4, buildingCount))
print(("점 후보 %d → 통과 %d (%.0f%%)"):format(rawSamples, keptSamples, keptSamples / rawSamples * 100))
print(("줄 %d (버린 줄 %d), 노드 %d, 연결 %d, 덩어리 %d"):format(#outLanes // 2, dropped, #outNodes // 2, #outLinks // 2, components))
print(("총 길이 %.0f 스터드 (도로 중심선 양쪽의 %.0f%%)"):format(total, total / (196832 * 2) * 100))
print(("머무는 자리: 벤치 %d, 구경 %d, 수다 %d"):format(spotCount[1], spotCount[2], spotCount[3]))
print(("src/props/PedPaths.luau %.0f KB"):format(#outText / 1024))
