-- 서버가 만들고 클라이언트는 기다려서 받는 RemoteEvent 모음
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local NAMES = {
	"PaintRequest", -- 클라 → 서버: 칠하기 (wallId, {side,col,row,...}, color, size)
	"TagRequest", -- 클라 → 서버: 태그 (wallId, side, col, row, color, size)
	"ClientReady", -- 클라 → 서버: 준비됨 → 현재 칠 상태 받기
	"PaintCells", -- 서버 → 모두: (wallId, {key,color,...})
	"TagStamp", -- 서버 → 모두: (wallId, tag)
	"Snapshot", -- 서버 → 한 명: 접속 시 현재 상태 묶음
	"WallOwner", -- 서버 → 모두: (wallId, userId, color)
	"Toast", -- 서버 → 한 명: 알림 문구
	"Busted", -- 서버 → 한 명: 체포 (벌금)
}

local Remotes = {}
if RunService:IsServer() then
	local folder = ReplicatedStorage:FindFirstChild("ParisRemotes")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "ParisRemotes"
	end
	for _, name in NAMES do
		local e = folder:FindFirstChild(name)
		if not e then
			e = Instance.new("RemoteEvent")
			e.Name = name
			e.Parent = folder
		end
		Remotes[name] = e
	end
	folder.Parent = ReplicatedStorage
else
	local folder = ReplicatedStorage:WaitForChild("ParisRemotes")
	for _, name in NAMES do
		Remotes[name] = folder:WaitForChild(name)
	end
end

return Remotes :: { [string]: RemoteEvent }
