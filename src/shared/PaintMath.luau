--[[
	칠하기 계산 (서버·클라이언트 공용, 로블록스 객체 없이 동작 → Lune 테스트 가능)
	벽 파트 기준 좌표: 로컬 X = 두께(양쪽 면), Y = 높이, Z = 길이
	면(side): 0 = 로컬 -X 쪽 면, 1 = 로컬 +X 쪽 면
	칸 번호: col = 길이 방향(0부터), row = 아래에서 위로(0부터)
]]
local PaintMath = {}

function PaintMath.key(side: number, row: number, col: number): number
	return side * 1000000 + row * 1000 + col
end

function PaintMath.unkey(k: number): (number, number, number)
	local side = k // 1000000
	local rest = k % 1000000
	return side, rest // 1000, rest % 1000
end

-- 벽 크기(X,Y,Z)로 칠할 수 있는 칸 수
function PaintMath.dims(sizeY: number, sizeZ: number, cell: number, paintHeight: number): (number, number)
	local cols = math.floor(sizeZ / cell)
	local rows = math.floor(math.min(sizeY, paintHeight) / cell)
	return math.min(cols, 999), math.min(rows, 999)
end

-- 벽 로컬 좌표(px, py, pz)와 로컬 법선 X 성분 → side, col, row (면이 아니면 nil)
function PaintMath.localToCell(_px: number, py: number, pz: number, normalX: number, sizeY: number, sizeZ: number, cell: number)
	if math.abs(normalX) < 0.7 then
		return nil
	end
	local side = if normalX > 0 then 1 else 0
	local col = math.floor((pz + sizeZ / 2) / cell)
	local row = math.floor((py + sizeY / 2) / cell)
	return side, col, row
end

-- 칸 중심의 벽 로컬 좌표
function PaintMath.cellToLocal(side: number, col: number, row: number, sizeX: number, sizeY: number, sizeZ: number, cell: number, out: number?)
	local x = (if side == 1 then 1 else -1) * (sizeX / 2 + (out or 0))
	return x, -sizeY / 2 + (row + 0.5) * cell, -sizeZ / 2 + (col + 0.5) * cell
end

-- 원형 붓이 덮는 칸들. 결과: { col, row, col, row, ... }
function PaintMath.brush(col: number, row: number, radius: number, cols: number, rows: number, out: { number }?): { number }
	local result = out or {}
	local r = math.ceil(radius)
	local r2 = radius * radius
	for dr = -r, r do
		for dc = -r, r do
			if dr * dr + dc * dc <= r2 then
				local c, w = col + dc, row + dr
				if c >= 0 and c < cols and w >= 0 and w < rows then
					table.insert(result, c)
					table.insert(result, w)
				end
			end
		end
	end
	return result
end

-- 두 칸 사이를 빈틈없이 잇는 중심점들 (마지막 점 포함, 첫 점 제외). 결과: { col, row, ... }
function PaintMath.stroke(c0: number, r0: number, c1: number, r1: number, step: number): { number }
	local result = {}
	local dc, dr = c1 - c0, r1 - r0
	local dist = math.sqrt(dc * dc + dr * dr)
	local n = math.max(1, math.min(30, math.ceil(dist / math.max(step, 0.5))))
	for i = 1, n do
		table.insert(result, math.floor(c0 + dc * i / n + 0.5))
		table.insert(result, math.floor(r0 + dr * i / n + 0.5))
	end
	return result
end

-- 태그 글자가 덮는 사각형 칸 (가운데 col,row 기준)
function PaintMath.tagRect(col: number, row: number, word: string, heightStuds: number, cell: number, cols: number, rows: number): { number }
	local result = {}
	local halfW = math.ceil(heightStuds * 0.62 * #word / cell / 2)
	local halfH = math.ceil(heightStuds / cell / 2)
	for w = row - halfH, row + halfH do
		for c = col - halfW, col + halfW do
			if c >= 0 and c < cols and w >= 0 and w < rows then
				table.insert(result, c)
				table.insert(result, w)
			end
		end
	end
	return result
end

return PaintMath
