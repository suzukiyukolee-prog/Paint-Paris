-- 거리 소품 데이터·규격·회색 박스 모양 검사 (Lune)
-- 실행: lune run tests/props.luau   (저장소 맨 위 폴더에서)
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local env = {
	Vector3 = roblox.Vector3,
	CFrame = roblox.CFrame,
	Color3 = roblox.Color3,
	Instance = roblox.Instance,
	Enum = roblox.Enum,
	UDim2 = roblox.UDim2,
}
local function load(path: string)
	return luau.load(fs.readFile(path), { debugName = path, environment = env, injectGlobals = true })()
end

local Catalog = load("src/shared/PropCatalog.luau")
local Placeholders = load("src/client/PropPlaceholders.luau")
local Data = load("src/props/PropData.luau")
local Meta = load("src/data/Meta.luau")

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

print("규격표")
for kind, spec in Catalog do
	local ok = type(spec.name) == "string" and spec.height > 0 and spec.tris > 0 and spec.texture <= 1024 and #spec.real == 3
	check(kind .. ": 규격 칸이 모두 있음", ok)
	check(kind .. ": 게임 높이 = 실제 높이 × 3", math.abs(spec.height - spec.real[3] * 3) < 1e-6)
end

print("회색 박스 모양")
local partsPer = {}
for kind, spec in Catalog do
	local m = Placeholders.Build(kind, spec)
	if not m then
		check(kind .. ": 모양 만들기", false, "없음")
		continue
	end
	local n, top, bottom, bad = 0, -math.huge, math.huge, 0
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") then
			n += 1
			local s, p = d.Size, d.CFrame.Position
			if s.X <= 0 or s.Y <= 0 or s.Z <= 0 then
				bad += 1
			end
			-- 원기둥은 축(X)이 세로로 돌려져 있음 → 세로 길이 = Size.X
			local h = if d.ClassName == "Part" and d.Shape == roblox.Enum.PartType.Cylinder then s.X else s.Y
			top = math.max(top, p.Y + h / 2)
			bottom = math.min(bottom, p.Y - h / 2)
			if d.CanCollide or d.CanQuery then
				bad += 1
			end
		end
	end
	partsPer[kind] = n
	check(("%s: 파트 %d개 (6개 이하)"):format(kind, n), n >= 1 and n <= 6)
	check(kind .. ": 크기·충돌 설정 정상 (충돌은 상자 하나만)", bad == 0, tostring(bad))
	check(("%s: 바닥에서 시작 (%.2f)"):format(kind, bottom), bottom > -0.2)
	check(("%s: 높이가 규격과 비슷 (%.1f / %.1f)"):format(kind, top, spec.height), math.abs(top - spec.height) <= spec.height * 0.3 + 0.5)
end

print("배치 데이터")
local total = 0
local hx, hz = Meta.halfX, Meta.halfZ
for kind, arr in Data do
	check(kind .. ": 규격표에 있음", Catalog[kind] ~= nil)
	local bad = 0
	for i = 1, #arr - 2, 3 do
		local x, z, yaw = arr[i], arr[i + 1], arr[i + 2]
		if math.abs(x) > hx or math.abs(z) > hz or yaw ~= yaw or math.abs(yaw) > 3.2 then
			bad += 1
		end
	end
	check(("%s: %d개, 지도 밖·잘못된 방향 0"):format(kind, #arr // 3), #arr % 3 == 0 and bad == 0, tostring(bad))
	total += #arr // 3
end
print(("  소품 합계 %d개"):format(total))

-- 가장 붐비는 곳: 반지름 320스터드 안 소품 수 → 동시에 생기는 파트 수
do
	local pts = {}
	for kind, arr in Data do
		for i = 1, #arr - 2, 3 do
			table.insert(pts, { arr[i], arr[i + 1], partsPer[kind] or 1 })
		end
	end
	local worst, worstParts = 0, 0
	for s = 1, #pts, 37 do -- 표본 위치
		local cx, cz = pts[s][1], pts[s][2]
		local n, parts = 0, 0
		for _, p in pts do
			local dx, dz = p[1] - cx, p[2] - cz
			if dx * dx + dz * dz < 320 * 320 then
				n += 1
				parts += p[3] + 1 -- +1 충돌 상자
			end
		end
		if parts > worstParts then
			worst, worstParts = n, parts
		end
	end
	print(("  가장 붐비는 곳: 소품 %d개 = 파트 약 %d개 (내 화면에만)"):format(worst, worstParts))
	check("가장 붐비는 곳도 화면 파트 3,000개 이하", worstParts <= 3000, tostring(worstParts))
end

print(("\n결과: 통과 %d, 실패 %d"):format(passed, failed))
if failed > 0 then
	error("실패한 검사가 있음")
end
