--[[
	효과음 (내 화면에서만). 서버 이벤트를 따로 만들지 않고 화면 상태 변화로 알아냅니다.
	- 발각: CopState 가 추격으로 바뀔 때 / 좋아요: Likes 가 늘 때 / 따돌림: 수배가 0이 되고 점수가 오를 때
	- 체포: Busted 신호 / 강에 빠짐: 몸이 강물 높이 아래로 / 착지: 큰 점프 뒤
	- 스프레이·사이렌은 GameConfig.Sounds 에 소리 ID 를 넣으면 반복 재생 (사이렌은 가까운 추격 경찰일수록 크게)
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local SoundFx = {}

function SoundFx.Start(GameConfig, Skate, Remotes, SprayClient)
	local player = Players.LocalPlayer
	local cfg = GameConfig.Sounds
	local folder = Instance.new("Folder")
	folder.Name = "ParisSounds"
	folder.Parent = SoundService

	local function make(name: string, looped: boolean): Sound?
		local id = cfg[name]
		if not id or id == "" then
			return nil
		end
		local s = Instance.new("Sound")
		s.Name = name
		s.SoundId = id
		s.Looped = looped
		s.Volume = 0.5
		s.Parent = folder
		return s
	end
	local one = {}
	for _, n in { "Spotted", "Claim", "Escape", "Bust", "Splash", "Land" } do
		one[n] = make(n, false)
	end
	local spray = make("Spray", true)
	local siren = make("Siren", true)

	local function play(name: string, speed: number?, volume: number?)
		local s = one[name]
		if s then
			s.PlaybackSpeed = speed or 1
			s.Volume = volume or 0.5
			s.TimePosition = 0
			s:Play()
		end
	end
	SoundFx.Play = play

	Remotes.Busted.OnClientEvent:Connect(function()
		play("Bust", 1, 0.7)
	end)

	local lastLikes = player:GetAttribute("Likes") or 0
	local lastScore = player:GetAttribute("Score") or 0
	local lastHeat = player:GetAttribute("Heat") or 0
	local lastState = player:GetAttribute("CopState") or "quiet"
	local wasInWater, airborneSince = false, nil

	player:GetAttributeChangedSignal("Likes"):Connect(function()
		local n = player:GetAttribute("Likes") or 0
		if n > lastLikes then
			play("Claim", 1.5, 0.6) -- 높은 "띵" (내 그림에 좋아요)
			task.delay(0.09, play, "Claim", 2, 0.5)
		end
		lastLikes = n
	end)
	-- 기술 확정 / 넘어짐
	local prevBank, prevBail = Skate.onBank, Skate.onBail
	Skate.onBank = function(points, names)
		if prevBank then
			prevBank(points, names)
		end
		if points > 0 then
			play("Claim", 1.2, 0.45)
		end
	end
	Skate.onBail = function()
		if prevBail then
			prevBail()
		end
		play("Bust", 1.3, 0.5)
	end
	local _ = SprayClient
	player:GetAttributeChangedSignal("CopState"):Connect(function()
		local st = player:GetAttribute("CopState") or "quiet"
		if st == "chase" and lastState ~= "chase" then
			play("Spotted", 0.6, 0.7) -- 낮은 "뚝"
		end
		lastState = st
	end)
	player:GetAttributeChangedSignal("Heat"):Connect(function()
		local h = player:GetAttribute("Heat") or 0
		local s = player:GetAttribute("Score") or 0
		if lastHeat > 0 and h <= 0 and s >= lastScore then
			play("Escape", 1.2, 0.6)
			task.delay(0.12, play, "Escape", 1.8, 0.6)
		end
		lastHeat, lastScore = h, s
	end)

	RunService.Heartbeat:Connect(function()
		local root = Skate.root
		if not (root and root.Parent) then
			return
		end
		local y = root.Position.Y
		local inWater = y < -18
		if inWater and not wasInWater then
			play("Splash", 1, 0.8)
		end
		wasInWater = inWater
		local vy = root.AssemblyLinearVelocity.Y
		if vy < -20 then
			airborneSince = airborneSince or os.clock()
		elseif airborneSince and math.abs(vy) < 2 then
			if os.clock() - airborneSince > 0.25 then
				play("Land", 1, 0.5)
			end
			airborneSince = nil
		end

		if spray then
			if Skate.spraying and not spray.IsPlaying then
				spray:Play()
			elseif not Skate.spraying and spray.IsPlaying then
				spray:Stop()
			end
		end
		if siren then
			local nearest = math.huge
			local cops = Workspace:FindFirstChild("ParisCops")
			if cops and player:GetAttribute("CopState") == "chase" then
				for _, cop in cops:GetChildren() do
					local r = cop:FindFirstChild("HumanoidRootPart")
					if r and cop:GetAttribute("State") == "chase" then
						nearest = math.min(nearest, (r.Position - root.Position).Magnitude)
					end
				end
			end
			local vol = if nearest < math.huge then math.clamp(1 - nearest / 180, 0.1, 0.8) else 0
			if vol > 0 and not siren.IsPlaying then
				siren:Play()
			elseif vol == 0 and siren.IsPlaying then
				siren:Stop()
			end
			siren.Volume = vol
		end
	end)
end

return SoundFx
