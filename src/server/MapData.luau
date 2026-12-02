-- ServerStorage.ParisMapData 의 자동 생성 모듈들(+ 공용 MapInfo)을 한데 모아 돌려줍니다.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local folder = ServerStorage:WaitForChild("ParisMapData")
local meta = require(folder:WaitForChild("Meta"))

local blocks = {}
for i = 1, meta.blockChunks do
	table.insert(blocks, require(folder:WaitForChild("Blocks" .. i)))
end

local fitModule = folder:FindFirstChild("LandmarkFit")

return {
	fit = if fitModule then require(fitModule) else nil, -- 코드로 지은 랜드마크의 배치 값 (없어도 됨)
	meta = meta,
	blocks = blocks,
	heroes = require(folder:WaitForChild("Heroes")),
	river = require(folder:WaitForChild("River")),
	terrain = require(folder:WaitForChild("Terrain")),
	slots = require(folder:WaitForChild("Slots")),
	mapInfo = require(ReplicatedStorage:WaitForChild("ParisPropData"):WaitForChild("MapInfo")),
}
