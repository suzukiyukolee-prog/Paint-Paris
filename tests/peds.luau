-- 행인: 인도 그래프·차림 섞기·임시 착장 검사 (Lune)
-- 실행: lune run tests/peds.luau   (저장소 맨 위 폴더에서)
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local Vector3 = roblox.Vector3
local env = { Vector3 = Vector3, CFrame = roblox.CFrame, Color3 = roblox.Color3 }
local function load(path: string)
	return luau.load(fs.readFile(path), { debugName = path, environment = env, injectGlobals = true })()
end

local Meta = load("src/data/Meta.luau")
local Paths = load("src/props/PedPaths.luau")
local PedMix = load("src/shared/PedMix.luau")
local PedLooks = load("src/shared/PedLooks.luau")
local GameConfig = load("src/shared/GameConfig.luau")
local MapInfo = load("src/props/MapInfo.luau")

local passed, failed = 0, 0
local function check(name: string, ok: boolean, detail: string?)
	if ok then
		passed += 1
		print("  통과  " .. name)
	else
		failed += 1
		print("  실패  " .. name .. (if detail then " — " .. detail else ""))
	end
end

print("인도 그래프 (tools/bake_peds.luau 결과)")
do
	check("지도 데이터와 같은 판(stamp)으로 구움", Paths.stamp == Meta.stamp, tostring(Paths.stamp) .. " vs " .. tostring(Meta.stamp))
	local nodes = Paths.nodes
	local N = #nodes // 2
	check("노드 3,000개 이상", N >= 3000, tostring(N))
	local inside = true
	for i = 1, #nodes - 1, 2 do
		if math.abs(nodes[i]) > Meta.halfX - 20 or math.abs(nodes[i + 1]) > Meta.halfZ - 20 then
			inside = false
		end
	end
	check("모든 노드가 지도 안쪽", inside)

	-- 건물 벽을 가로지르는 줄이 없어야 함
	local walls = {}
	local CELL = 64
	local cells: { [number]: { number } } = {}
	local function key(cx, cz)
		return (cx + 4096) * 8192 + (cz + 4096)
	end
	for c = 1, Meta.blockChunks do
		for _, b in load(("src/data/Blocks%d.luau"):format(c)) do
			for k = 1, #b.w - 4, 5 do
				local id = #walls // 4
				for j = 0, 3 do
					table.insert(walls, b.w[k + j])
				end
				local ax, az, bx, bz = b.w[k], b.w[k + 1], b.w[k + 2], b.w[k + 3]
				for cx = math.floor(math.min(ax, bx) / CELL), math.floor(math.max(ax, bx) / CELL) do
					for cz = math.floor(math.min(az, bz) / CELL), math.floor(math.max(az, bz) / CELL) do
						cells[key(cx, cz)] = cells[key(cx, cz)] or {}
						table.insert(cells[key(cx, cz)], id)
					end
				end
			end
		end
	end
	local function cross(ax, az, bx, bz, cx, cz, dx, dz)
		local d1 = (bx - ax) * (cz - az) - (bz - az) * (cx - ax)
		local d2 = (bx - ax) * (dz - az) - (bz - az) * (dx - ax)
		local d3 = (dx - cx) * (az - cz) - (dz - cz) * (ax - cx)
		local d4 = (dx - cx) * (bz - cz) - (dz - cz) * (bx - cx)
		return (d1 > 0) ~= (d2 > 0) and (d3 > 0) ~= (d4 > 0)
	end
	local function hitsWall(a: number, b: number): boolean
		local ax, az, bx, bz = nodes[a * 2 - 1], nodes[a * 2], nodes[b * 2 - 1], nodes[b * 2]
		for cx = math.floor(math.min(ax, bx) / CELL), math.floor(math.max(ax, bx) / CELL) do
			for cz = math.floor(math.min(az, bz) / CELL), math.floor(math.max(az, bz) / CELL) do
				for _, id in cells[key(cx, cz)] or {} do
					local o = id * 4
					if cross(ax, az, bx, bz, walls[o + 1], walls[o + 2], walls[o + 3], walls[o + 4]) then
						return true
					end
				end
			end
		end
		return false
	end
	local bad, edges, total = 0, 0, 0
	local adjCount = table.create(N, 0)
	local rangeOk = true
	for li = 1, #Paths.lanes - 1, 2 do
		local s, c = Paths.lanes[li], Paths.lanes[li + 1]
		if s < 1 or s + c - 1 > N or c < 2 then
			rangeOk = false
		end
		for i = s, s + c - 2 do
			edges += 1
			adjCount[i] += 1
			adjCount[i + 1] += 1
			total += math.sqrt((nodes[i * 2 + 1] - nodes[i * 2 - 1]) ^ 2 + (nodes[i * 2 + 2] - nodes[i * 2]) ^ 2)
			if hitsWall(i, i + 1) then
				bad += 1
			end
		end
	end
	check("줄 번호가 노드 범위 안", rangeOk)
	check("건물 벽을 뚫는 줄 조각 0개", bad == 0, ("%d / %d"):format(bad, edges))
	check("인도 총 길이 20만 스터드 이상", total > 200000, ("%.0f"):format(total))
	local badLink, longLink = 0, 0
	for i = 1, #Paths.links - 1, 2 do
		local a, b = Paths.links[i], Paths.links[i + 1]
		if a < 1 or a > N or b < 1 or b > N or a == b then
			rangeOk = false
		else
			adjCount[a] += 1
			adjCount[b] += 1
			if hitsWall(a, b) then
				badLink += 1
			end
			if math.sqrt((nodes[a * 2 - 1] - nodes[b * 2 - 1]) ^ 2 + (nodes[a * 2] - nodes[b * 2]) ^ 2) > 81 then
				longLink += 1
			end
		end
	end
	check("연결이 벽을 뚫지 않고 80스터드 이내", rangeOk and badLink == 0 and longLink == 0, ("벽 %d, 긴 것 %d"):format(badLink, longLink))
	local dead = 0
	for i = 1, N do
		if adjCount[i] <= 1 then
			dead += 1
		end
	end
	check("막다른 노드가 전체의 12% 이하", dead / N <= 0.12, ("%d / %d"):format(dead, N))
	check("머무는 자리 300곳 이상, 4개씩 묶임", #Paths.spots % 4 == 0 and #Paths.spots / 4 >= 300, tostring(#Paths.spots / 4))
	local kinds = true
	for i = 4, #Paths.spots, 4 do
		if Paths.spots[i] < 1 or Paths.spots[i] > 3 then
			kinds = false
		end
	end
	check("머무는 자리 종류는 1~3", kinds)
end

print("차림 섞기 (PedMix)")
do
	local function f(top, bottom, dress, hair, shoes, head, extra)
		return { top = top, bottom = bottom, dress = dress, hair = hair, shoes = shoes, head = head, extra = extra }
	end
	local flags = {
		f(true, true, false, true, true, true, false),
		f(true, true, false, true, true, false, true),
		f(false, true, true, true, true, false, false), -- 원피스
		f(true, false, false, false, false, false, false), -- 윗옷만 있는 원본
		f(true, true, false, true, true, true, true),
	}
	local a, b = PedMix.choose(42, flags, 0.5, 0.5), PedMix.choose(42, flags, 0.5, 0.5)
	check("같은 씨앗 = 같은 조합", PedMix.key(a) == PedMix.key(b))
	local keys, count = {}, 0
	local naked, dressSplit, badSlot = 0, 0, 0
	for seed = 1, 400 do
		local c = PedMix.choose(seed, flags, 0.5, 0.5)
		if not keys[PedMix.key(c)] then
			keys[PedMix.key(c)] = true
			count += 1
		end
		if c.top == 0 or c.bottom == 0 then
			naked += 1
		end
		if flags[c.top].dress and c.bottom ~= c.top then
			dressSplit += 1
		end
		if c.bottom ~= c.top and (flags[c.bottom].dress or not flags[c.bottom].bottom) then
			badSlot += 1
		end
		if (c.hair > 0 and not flags[c.hair].hair) or (c.head > 0 and not flags[c.head].head) or (c.extra > 0 and not flags[c.extra].extra) then
			badSlot += 1
		end
	end
	check("원본 5명으로 서로 다른 조합 100가지 이상", count >= 100, tostring(count))
	check("윗옷·아래옷이 빈 사람 없음", naked == 0, tostring(naked))
	check("원피스는 위아래가 같은 원본", dressSplit == 0, tostring(dressSplit))
	check("없는 부품을 고르지 않음", badSlot == 0, tostring(badSlot))
	local one = PedMix.choose(1, { f(true, true, false, true, true, true, true) }, 1, 1)
	check("원본이 1명이어도 동작", one.body == 1 and one.top == 1 and one.bottom == 1)
end

print("임시 착장 (PedLooks) · 설정")
do
	local l1, l2 = PedLooks.make(7, "marais"), PedLooks.make(7, "marais")
	check("같은 씨앗 = 같은 사람", l1.outfit == l2.outfit and l1.top == l2.top and l1.hair == l2.hair and l1.scale == l2.scale)
	local dims = { Head = Vector3.new(1.2, 1.2, 1.2), UpperTorso = Vector3.new(2, 1.6, 1), LowerTorso = Vector3.new(2, 0.4, 1), LeftUpperLeg = Vector3.new(1, 1.2, 1), RightLowerArm = Vector3.new(1, 1.05, 1) }
	local outfits, okParts, okAddons, students = {}, true, true, 0
	for seed = 1, 600 do
		local l = PedLooks.make(seed, "latin")
		outfits[l.outfit] = true
		if l.persona == "student" then
			students += 1
		end
		local n = 0
		for _ in PedLooks.partColors(l) do
			n += 1
		end
		if n ~= 15 or l.body < 1 or l.body > #PedLooks.Bodies or l.scale < 0.9 or l.scale > 1.1 then
			okParts = false
		end
		for _, a in PedLooks.addons(l, dims) do
			if not dims[a.host] or a.size.X <= 0 or a.size.Y <= 0 or a.size.Z <= 0 or a.size.Magnitude > 6 then
				okAddons = false
			end
		end
	end
	local nOutfits = 0
	for _ in outfits do
		nOutfits += 1
	end
	check("몸 15조각 색, 체형·크기 범위", okParts)
	check("덧조각은 있는 몸 조각에만 붙고 크기가 정상", okAddons)
	check("차림 12종 이상이 실제로 나옴", nOutfits >= 12, tostring(nOutfits))
	check("라탱 지구는 학생이 가장 많음(30% 이상)", students / 600 > 0.3, ("%.0f%%"):format(students / 6))
	local P = GameConfig.Peds
	check("생성 거리 < 사라지는 거리", P.SpawnMin < P.SpawnMax and P.SpawnMax < P.Despawn)
	local zonesOk = true
	for _, z in MapInfo.zones do
		if not P.ZoneDensity[z.id] then
			zonesOk = false
		end
	end
	check("모든 구역에 인구 밀도 값이 있음", zonesOk)
end

print("부품 키트 차림 표 (PedKitLooks ↔ assets/peds/manifest.json)")
do
	local serde = require("@lune/serde")
	local K = load("src/shared/PedKitLooks.luau")
	local manifest = serde.decode("json", fs.readFile("assets/peds/manifest.json"))
	local inKit = {}
	local maxTris = 0
	for _, p in manifest.parts do
		inKit[p.name] = p.tris
		maxTris = math.max(maxTris, p.tris)
	end
	local missing = 0
	for _, n in K.names do
		if not inKit[n] then
			missing += 1
		end
	end
	check("차림 표의 부품이 모두 키트에 있음", missing == 0, tostring(missing))
	check("메시 하나가 삼각형 2만 개 이하 (로블록스 올리기 한도)", maxTris <= 20000, tostring(maxTris))
	local nJ = 0
	for _ in K.joints do
		nJ += 1
	end
	check("관절 15개 (R15 와 같은 이름)", nJ == 15 and K.joints.Neck.p1 == "Head" and K.joints.LeftShoulder.p0 == "UpperTorso")
	local personas, okLooks, heavy, naked, sumTris = {}, true, 0, 0, 0
	for _, l in K.looks do
		personas[l[1]] = (personas[l[1]] or 0) + 1
		if not K.bodies[l[3]] or l[4] < 0.9 or l[4] > 1.1 then
			okLooks = false
		end
		local tris, top, bottom, shoes, hair = 0, false, false, false, false
		for _, id in l[5] do
			local name = K.names[id]
			if not name then
				okLooks = false
				continue
			end
			tris += inKit[name] or 0
			local seg, part, slot = string.match(name, "^(%a+)__(%w+)__(%a+%d*)$")
			if not seg or not l[6][slot] then
				okLooks = false -- 색이 정해지지 않은 색칸
			end
			if seg == "UpperTorso" and slot == "top" then
				top = true
			end
			if seg == "LowerTorso" and (slot == "bottom" or slot == "top") then
				bottom = true
			end
			if seg == "LeftFoot" then
				shoes = true
			end
			if string.find(part, "^Hair") then
				hair = true
			end
		end
		sumTris += tris
		if tris > 30000 then
			heavy += 1
		end
		if not (top and bottom and shoes and hair) then
			naked += 1
		end
	end
	check("차림 400가지 이상", #K.looks >= 400, tostring(#K.looks))
	check("모든 차림: 체형·크기 정상, 쓰는 색칸마다 색이 있음", okLooks)
	check("윗옷·아래옷·신발·머리카락이 빠진 사람 없음", naked == 0, tostring(naked))
	check("한 사람 삼각형 3만 개 이하", heavy == 0, ("%d명 초과, 평균 %.0f"):format(heavy, sumTris / #K.looks))
	check("네 종류(파리지앵·관광객·예술가·학생) 모두 30가지 이상", (personas["local"] or 0) >= 30 and (personas.tourist or 0) >= 30 and (personas.artist or 0) >= 30 and (personas.student or 0) >= 30)
	local r = K.refs
	check("기준점: 오른손이 +x, 눈이 머리 앞(-y), 머리가 몸 중심 위", r.rightHand[1] > 0.2 and r.leftHand[1] < -0.2 and r.eyes[2] < r.head[2] - 0.1 and r.head[3] > r.root[3] + 0.5)
end

print(("\n%d 통과, %d 실패"):format(passed, failed))
if failed > 0 then
	error("행인 검사 실패")
end
