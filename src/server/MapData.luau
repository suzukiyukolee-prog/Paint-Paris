-- ServerStorage.ParisMapData 의 자동 생성 모듈들(+ 공용 MapInfo)을 한데 모아 돌려줍니다.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local folder = ServerStorage:WaitForChild("ParisMapData")
local meta = require(folder:WaitForChild("Meta"))

local blocks = {}
for i = 1, meta.blockChunks do
	table.insert(blocks, require(folder:WaitForChild("Blocks" .. i)))
end

return {
	meta = meta,
	blocks = blocks,
	heroes = require(folder:WaitForChild("Heroes")),
	river = require(folder:WaitForChild("River")),
	terrain = require(folder:WaitForChild("Terrain")),
	slots = require(folder:WaitForChild("Slots")),
	mapInfo = require(ReplicatedStorage:WaitForChild("ParisPropData"):WaitForChild("MapInfo")),
}
