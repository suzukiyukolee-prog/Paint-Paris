--[[
	벽 그림판 좌표 (서버·클라이언트 공용, 로블록스 객체 없이 계산)
	벽 파트 로컬: X = 두께(면 0 = -X 쪽, 면 1 = +X 쪽), Y = 높이, Z = 길이
	그림 좌표 u = 길이 방향(0 ~ Size.Z), v = 높이(0 ~ Size.Y). 단위 스터드.
	스트로크 점은 1/32 스터드 정수로 주고받음.
	그림판은 벽 한 면을 TILE 스터드 칸으로 나눠 칸마다 하나씩 만듦 (멀리 있으면 안 만듦).
]]
local CanvasMath = {}

CanvasMath.TILE = 32 -- 스터드
CanvasMath.Q = 32 -- 1스터드 = 32 단위

function CanvasMath.localToUV(_px: number, py: number, pz: number, normalX: number, sizeY: number, sizeZ: number)
	if math.abs(normalX) < 0.7 then
		return nil
	end
	local side = if normalX > 0 then 1 else 0
	return side, pz + sizeZ / 2, py + sizeY / 2
end

function CanvasMath.uvToLocal(side: number, u: number, v: number, sizeX: number, sizeY: number, sizeZ: number, out: number)
	local x = (if side == 1 then 1 else -1) * (sizeX / 2 + out)
	return x, v - sizeY / 2, u - sizeZ / 2
end

function CanvasMath.quant(x: number): number
	return math.floor(x * CanvasMath.Q + 0.5)
end

function CanvasMath.unquant(q: number): number
	return q / CanvasMath.Q
end

-- 벽 한 면의 칸 수
function CanvasMath.tileCount(sizeY: number, sizeZ: number): (number, number)
	return math.max(1, math.ceil(sizeZ / CanvasMath.TILE)), math.max(1, math.ceil(sizeY / CanvasMath.TILE))
end

-- 칸 (tu, tv)의 범위 [u0,u1] × [v0,v1]
function CanvasMath.tileRect(tu: number, tv: number, sizeY: number, sizeZ: number): (number, number, number, number)
	local T = CanvasMath.TILE
	local u0, v0 = tu * T, tv * T
	return u0, v0, math.min(sizeZ, u0 + T), math.min(sizeY, v0 + T)
end

--[[
	그림판 픽셀 좌표. SurfaceGui 앞면(Front)은 바깥에서 봤을 때 바로 읽히게 그려지므로,
	면 1(+X)은 u가 커질수록 왼쪽, 면 0(-X)은 오른쪽으로 감 (flipX 로 반대로 바꿀 수 있음)
]]
function CanvasMath.toPixel(side: number, u: number, v: number, u0: number, u1: number, v1: number, pps: number, flipX: boolean?): (number, number)
	local rightToLeft = side == 1
	if flipX then
		rightToLeft = not rightToLeft
	end
	local x = if rightToLeft then (u1 - u) * pps else (u - u0) * pps
	return x, (v1 - v) * pps
end

return CanvasMath
