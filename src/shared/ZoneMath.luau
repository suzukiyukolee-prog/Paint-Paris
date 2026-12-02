-- 구역 찾기 (MapInfo.zoneGrid: 64스터드 칸마다 글자 하나, 'a' = 1번 구역)
local ZoneMath = {}

function ZoneMath.IndexAt(info, x: number, z: number): number
	local cell = info.zoneCell
	local hx = info.halfX or info.zoneNX * cell / 2 -- 격자 원점 = (-halfX, -halfZ)
	local hz = info.halfZ or info.zoneNZ * cell / 2
	local ix = math.floor((x + hx) / cell)
	local iz = math.floor((z + hz) / cell)
	ix = math.clamp(ix, 0, info.zoneNX - 1)
	iz = math.clamp(iz, 0, info.zoneNZ - 1)
	local k = iz * info.zoneNX + ix + 1
	return string.byte(info.zoneGrid, k) - 96
end

function ZoneMath.ZoneAt(info, x: number, z: number)
	return info.zones[ZoneMath.IndexAt(info, x, z)]
end

return ZoneMath
