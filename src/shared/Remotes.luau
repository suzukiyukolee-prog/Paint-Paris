-- 서버가 만들고 클라이언트는 기다려서 받는 RemoteEvent 모음
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local NAMES = {
	-- 스프레이 v2
	"StrokeSeg", -- 클라 → 서버: (wallId, side, strokeId, brush|nil, {u,v,...} 1/32스터드)
	"StrokeCast", -- 서버 → 다른 사람: (wallId, side, authorId, strokeId, brush|nil, pts)
	"StrokeUndo", -- 클라 → 서버: (wallId, side) 내 마지막 획 지우기
	"StrokeRemove", -- 서버 → 모두: (wallId, side, authorId, strokeId)
	"WallSync", -- 클라 → 서버: (wallId, side) 이 면의 획 전부 주세요
	"WallStrokes", -- 서버 → 한 명: (wallId, side, strokes, done, info?, tags?)
	"ArtIndex", -- 클라 → 서버: () / 서버 → 한 명: ({ {wallId, side, info}, ... }) 작품 있는 면 전부
	"ArtUpdate", -- 서버 → 모두: (wallId, side, {x, z, artist, artistName, likes, area})
	"Like", -- 클라 → 서버: (wallId, side)
	"LikeFx", -- 서버 → 모두: (wallId, side, "player"|"tourist", 위치, 이름)
	"TagRequest", -- 클라 → 서버: (wallId, side, u, v, brush, size)
	"TagStamp", -- 서버 → 모두: (wallId, side, tag)
	-- 스케이트·이동
	"StyleBank", -- 클라 → 서버: (콤보 점수, 기술 수) 착지 때
	"Travel", -- 클라 → 서버: (구역 번호) 지하철
	-- 알림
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
