--[[
	스케이트 스팟 배치 (서버 맵 빌더와 클라이언트 그라인드 선이 같은 계산을 씀)
	spot = { x, z, s } (s = 빈자리 크기 비율 0.4~1)
	반환: 기물 목록. 상자는 { kind, cx, cy, cz, sx, sy, sz },
	      경사판(킥커)은 { kind = "kicker", ax, ay, az, bx, by, bz, w }
	      그라인드 선: { x1, y, z1, x2, z2 } 목록 (기물 윗면)
]]
local SpotLayout = {}

function SpotLayout.Elements(spot)
	local s = math.clamp(spot.s or 1, 0.4, 1)
	local x, z = spot.x, spot.z
	local list = {}
	local function box(kind, cx, cy, cz, sx, sy, sz)
		table.insert(list, { kind = kind, cx = x + cx, cy = cy, cz = z + cz, sx = sx, sy = sy, sz = sz })
	end
	-- 렛지 두 개 (긴 화강암 블록)
	box("ledge", -14 * s, 1.2, -10 * s, 24 * s, 2.4, 3)
	box("ledge", 12 * s, 0.9, 10 * s, 18 * s, 1.8, 3)
	-- 플랫 레일 + 기둥
	local railL = 20 * s
	box("rail", 0, 2.7, 0, railL, 0.4, 0.4)
	box("post", -railL / 2 + 1, 1.25, 0, 0.4, 2.5, 0.4)
	box("post", railL / 2 - 1, 1.25, 0, 0.4, 2.5, 0.4)
	-- 매뉴얼 패드
	box("pad", 0, 0.4, -18 * s, 10 * s, 0.8, 6)
	-- 킥커 두 개 (서로 마주 보게)
	table.insert(list, { kind = "kicker", ax = x - 22 * s, ay = 0, az = z + 16 * s, bx = x - 22 * s + 7, by = 2.2, bz = z + 16 * s, w = 6 })
	table.insert(list, { kind = "kicker", ax = x + 22 * s, ay = 0, az = z - 6 * s, bx = x + 22 * s - 7, by = 2.2, bz = z - 6 * s, w = 6 })
	return list
end

-- 그라인드할 수 있는 선 (렛지 앞뒤 윗모서리, 레일 윗면)
function SpotLayout.GrindLines(spot)
	local lines = {}
	for _, e in SpotLayout.Elements(spot) do
		if e.kind == "ledge" then
			local top = e.cy + e.sy / 2
			for _, dz in { -e.sz / 2 + 0.2, e.sz / 2 - 0.2 } do
				table.insert(lines, { e.cx - e.sx / 2, top, e.cz + dz, e.cx + e.sx / 2, e.cz + dz })
			end
		elseif e.kind == "rail" then
			table.insert(lines, { e.cx - e.sx / 2, e.cy + e.sy / 2, e.cz, e.cx + e.sx / 2, e.cz })
		end
	end
	return lines
end

return SpotLayout
