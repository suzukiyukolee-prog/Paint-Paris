--[[
	클라이언트 칠하기: 조준, 스프레이 입력, 서버 전송, 칠한 자국 그리기.
	칠한 자국은 이 화면에만 만드는 얇은 원판 파트이고, 가까운 벽(350스터드)만 그립니다.
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local PaintClient = {
	color = 1,
	size = 2,
	aim = nil :: any,
	hint = "",
	sprayHeld = false, -- 모바일/패드 버튼
	tagReadyAt = 0,
}

function PaintClient.Start(GameConfig, PaintMath, Remotes, Skate, toast: (string) -> ())
	local P = GameConfig.Paint
	local CELL = P.Cell
	local player = Players.LocalPlayer
	local camera = Workspace.CurrentCamera
	local map = Workspace:WaitForChild("ParisMap")

	local paintFolder = Instance.new("Folder")
	paintFolder.Name = "PaintLocal"
	paintFolder.Parent = Workspace

	------------------------------------------------------------ 벽 찾기 (스트리밍 대응)
	local partById: { [number]: BasePart } = {}
	local function index(d: Instance)
		if d:IsA("BasePart") then
			local id = d:GetAttribute("WallId")
			if typeof(id) == "number" then
				partById[id] = d
			end
		end
	end
	for _, d in map:GetDescendants() do
		index(d)
	end
	map.DescendantAdded:Connect(index)
	local lastRescan = 0
	local function getPart(id: number): BasePart?
		local p = partById[id]
		if p and p.Parent then
			return p
		end
		partById[id] = nil
		if os.clock() - lastRescan > 2 then
			lastRescan = os.clock()
			for _, d in map:GetDescendants() do
				index(d)
			end
			return partById[id]
		end
		return nil
	end

	------------------------------------------------------------ 칠 상태 + 그리기
	type WallView = { cells: { [number]: number }, tags: { any }, folder: Folder?, discs: { [number]: BasePart }, seq: number }
	local walls: { [number]: WallView } = {}
	local function view(id: number): WallView
		local w = walls[id]
		if not w then
			w = { cells = {}, tags = {}, folder = nil, discs = {}, seq = 0 }
			walls[id] = w
		end
		return w
	end

	local function makeDisc(w: WallView, part: BasePart, key: number, color: number)
		local side, row, col = PaintMath.unkey(key)
		w.seq += 1
		local out = 0.16 + (w.seq % 16) * 0.004 -- 1층 셔터(바깥 0.1) 앞
		local x, y, z = PaintMath.cellToLocal(side, col, row, part.Size.X, part.Size.Y, part.Size.Z, CELL, out)
		local cf = part.CFrame
		local normal = cf.RightVector * (if side == 1 then 1 else -1)
		local d = Instance.new("Part")
		d.Shape = Enum.PartType.Cylinder
		d.Size = Vector3.new(0.05, CELL * 1.45, CELL * 1.45)
		d.CFrame = CFrame.fromMatrix(cf:PointToWorldSpace(Vector3.new(x, y, z)), normal, cf.UpVector)
		d.Anchored = true
		d.CanCollide = false
		d.CanQuery = false
		d.CanTouch = false
		d.CastShadow = false
		d.Material = Enum.Material.SmoothPlastic
		d.Color = P.Palette[color] or P.Palette[1]
		d.Parent = w.folder
		w.discs[key] = d
	end

	local function makeTag(w: WallView, part: BasePart, tag)
		local x, y, z = PaintMath.cellToLocal(tag.side, tag.col, tag.row, part.Size.X, part.Size.Y, part.Size.Z, CELL, 0.24)
		local cf = part.CFrame
		local normal = cf.RightVector * (if tag.side == 1 then 1 else -1)
		local pos = cf:PointToWorldSpace(Vector3.new(x, y, z))
		local width = tag.height * 0.62 * #tag.word * 1.15
		local board = Instance.new("Part")
		board.Name = "Tag"
		board.Size = Vector3.new(width, tag.height, 0.05)
		-- 앞면(LookVector 쪽)이 벽 바깥을 보게
		board.CFrame = CFrame.lookAt(pos, pos + normal) * CFrame.Angles(0, 0, tag.rot)
		board.Transparency = 1
		board.Anchored = true
		board.CanCollide = false
		board.CanQuery = false
		board.CanTouch = false
		board.CastShadow = false
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 20
		gui.LightInfluence = 1
		gui.Parent = board
		local label = Instance.new("TextLabel")
		label.Size = UDim2.fromScale(1, 1)
		label.BackgroundTransparency = 1
		label.Font = Enum.Font.PermanentMarker
		label.TextScaled = true
		label.Text = tag.word
		label.TextColor3 = P.Palette[tag.color] or P.Palette[1]
		label.Parent = gui
		local stroke = Instance.new("UIStroke")
		stroke.Thickness = 4
		stroke.Color = if tag.color == 7 then Color3.fromRGB(27, 21, 48) else Color3.new(1, 1, 1)
		stroke.Parent = label
		board.Parent = w.folder
	end

	local function render(id: number, w: WallView, part: BasePart)
		local f = Instance.new("Folder")
		f.Name = "Wall_" .. id
		w.folder = f
		w.discs = {}
		for key, color in w.cells do
			makeDisc(w, part, key, color)
		end
		for _, tag in w.tags do
			makeTag(w, part, tag)
		end
		f.Parent = paintFolder
	end

	local function unrender(w: WallView)
		if w.folder then
			w.folder:Destroy()
		end
		w.folder = nil
		w.discs = {}
	end

	local function applyCells(id: number, flat: { number })
		local w = view(id)
		local part = if w.folder then getPart(id) else nil
		for i = 1, #flat - 1, 2 do
			local key, color = flat[i], flat[i + 1]
			w.cells[key] = color
			if w.folder and part then
				local d = w.discs[key]
				if d then
					d.Color = P.Palette[color] or P.Palette[1]
				else
					makeDisc(w, part, key, color)
				end
			end
		end
	end

	local function applyTag(id: number, tag)
		local w = view(id)
		table.insert(w.tags, tag)
		if #w.tags > 6 then
			table.remove(w.tags, 1)
			if w.folder then
				unrender(w) -- 오래된 태그 지우려면 다시 그림
			end
		end
		local part = getPart(id)
		if w.folder and part then
			makeTag(w, part, tag)
		end
	end

	-- 벽 주인 (미니맵: 내가 점령한 벽 표시)
	local owners: { [number]: { uid: number, color: number } } = {}
	PaintClient.owners = owners
	function PaintClient.WallPosition(id: number): Vector3?
		local p = getPart(id)
		return p and p.Position
	end

	Remotes.PaintCells.OnClientEvent:Connect(applyCells)
	Remotes.TagStamp.OnClientEvent:Connect(applyTag)
	Remotes.WallOwner.OnClientEvent:Connect(function(id, uid, color)
		owners[id] = { uid = uid, color = color }
	end)
	Remotes.Snapshot.OnClientEvent:Connect(function(batch)
		for _, entry in batch do
			local id, flat, tags, owner, ownerColor = entry[1], entry[2], entry[3], entry[4], entry[5]
			applyCells(id, flat)
			for _, tag in tags do
				applyTag(id, tag)
			end
			if owner and owner ~= 0 then
				owners[id] = { uid = owner, color = ownerColor }
			end
		end
	end)

	------------------------------------------------------------ 물감 흘러내림 (원본: 0.45초 넘게 한곳에 뿌리면, 내 화면에만)
	local drips = {}
	local DRIP_MAX = 150
	local function addDrip(part: BasePart, side: number, col: number, row: number, color: number, radius: number)
		local x, y, z = PaintMath.cellToLocal(side, col, row, part.Size.X, part.Size.Y, part.Size.Z, CELL, 0.2)
		local cf = part.CFrame
		local normal = cf.RightVector * (if side == 1 then 1 else -1)
		local jitter = (math.random() - 0.5) * CELL * radius * 0.8
		local top = cf:PointToWorldSpace(Vector3.new(x, y - CELL * radius * 0.4, z + jitter))
		local d = Instance.new("Part")
		d.Size = Vector3.new(0.04, 0.05, 0.06 + math.random() * 0.1)
		d.CFrame = CFrame.fromMatrix(top, normal, cf.UpVector)
		d.Color = P.Palette[color] or P.Palette[1]
		d.Material = Enum.Material.SmoothPlastic
		d.Anchored = true
		d.CanCollide = false
		d.CanQuery = false
		d.CanTouch = false
		d.CastShadow = false
		d.Parent = paintFolder
		local floorY = cf.Position.Y - part.Size.Y / 2 + 0.2
		local maxLen = math.min((0.75 + math.random() * 2.1) * 3, top.Y - floorY) -- 원본 18~68px = 0.75~2.8m
		if maxLen < 0.3 then
			d:Destroy()
			return
		end
		table.insert(drips, { part = d, top = top, len = 0.05, max = maxLen, normal = normal, up = cf.UpVector })
		if #drips > DRIP_MAX then
			local old = table.remove(drips, 1)
			old.part:Destroy()
		end
	end
	RunService.Heartbeat:Connect(function(dt)
		for _, dr in drips do
			if dr.len < dr.max then
				dr.len = math.min(dr.max, dr.len + dt * 3.5) -- 원본 28px/s ≈ 1.17 m/s
				local p = dr.part
				p.Size = Vector3.new(p.Size.X, dr.len, p.Size.Z)
				p.CFrame = CFrame.fromMatrix(dr.top - Vector3.new(0, dr.len / 2, 0), dr.normal, dr.up)
			end
		end
	end)
	local holdT, holdKey = 0, nil
	Remotes.ClientReady:FireServer()

	-- 가까운 벽만 그리기 (0.5초마다)
	task.spawn(function()
		while true do
			task.wait(0.5)
			local cam = camera.CFrame.Position
			for id, w in walls do
				local part = getPart(id)
				if not part then
					if w.folder then
						unrender(w)
					end
					continue
				end
				local lp = part.CFrame:PointToObjectSpace(cam)
				local h = part.Size / 2
				local clamped = Vector3.new(math.clamp(lp.X, -h.X, h.X), math.clamp(lp.Y, -h.Y, h.Y), math.clamp(lp.Z, -h.Z, h.Z))
				local dist = (lp - clamped).Magnitude
				if not w.folder and dist < P.RenderDistance and (next(w.cells) or #w.tags > 0) then
					render(id, w, part)
				elseif w.folder and dist > P.RenderHide then
					unrender(w)
				end
			end
		end
	end)

	------------------------------------------------------------ 스프레이 효과 (내 화면만)
	local hitAtt = Instance.new("Attachment")
	hitAtt.Name = "SprayHit"
	hitAtt.Parent = Workspace.Terrain
	local mist = Instance.new("ParticleEmitter")
	mist.Rate = 70
	mist.Lifetime = NumberRange.new(0.15, 0.35)
	mist.Speed = NumberRange.new(1, 3)
	mist.SpreadAngle = Vector2.new(60, 60)
	mist.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0) })
	mist.Transparency = NumberSequence.new(0.3, 1)
	mist.LightEmission = 0.2
	mist.Enabled = false
	mist.Parent = hitAtt
	local beam = Instance.new("Beam")
	beam.FaceCamera = true
	beam.Width0 = 0.12
	beam.Width1 = 1.2
	beam.Segments = 1
	beam.Transparency = NumberSequence.new(0.35, 0.75)
	beam.LightEmission = 0.3
	beam.Enabled = false
	beam.Attachment1 = hitAtt
	beam.Parent = paintFolder
	local function handAttachment(): Attachment?
		local char = player.Character
		local hand = char and (char:FindFirstChild("RightHand") or char:FindFirstChild("Right Arm"))
		if not hand then
			return nil
		end
		local att = hand:FindFirstChild("SprayNozzle") :: Attachment?
		if not att then
			att = Instance.new("Attachment")
			att.Name = "SprayNozzle"
			att.Parent = hand
		end
		return att
	end

	------------------------------------------------------------ 입력
	local mouseDown = false
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			mouseDown = true
		elseif input.KeyCode == Enum.KeyCode.Q then
			PaintClient.size = math.max(1, PaintClient.size - 1)
		elseif input.KeyCode == Enum.KeyCode.E then
			PaintClient.size = math.min(#P.BrushRadius, PaintClient.size + 1)
		elseif input.KeyCode == Enum.KeyCode.F then
			PaintClient.Tag()
		else
			local digits = {
				[Enum.KeyCode.One] = 1, [Enum.KeyCode.Two] = 2, [Enum.KeyCode.Three] = 3, [Enum.KeyCode.Four] = 4,
				[Enum.KeyCode.Five] = 5, [Enum.KeyCode.Six] = 6, [Enum.KeyCode.Seven] = 7, [Enum.KeyCode.Eight] = 8,
			}
			local n = digits[input.KeyCode]
			if n then
				PaintClient.color = n
			end
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			mouseDown = false
		end
	end)
	UserInputService.InputChanged:Connect(function(input, processed)
		if not processed and input.UserInputType == Enum.UserInputType.MouseWheel then
			local n = #P.Palette
			PaintClient.color = (PaintClient.color - 1 - math.sign(input.Position.Z)) % n + 1
		end
	end)

	function PaintClient.CycleColor()
		PaintClient.color = PaintClient.color % #P.Palette + 1
	end

	function PaintClient.Tag()
		if player:GetAttribute("Busted") then
			return
		end
		local aim = PaintClient.aim
		if os.clock() < PaintClient.tagReadyAt then
			toast("스프레이 흔드는 중…")
		elseif aim and aim.inRange then
			PaintClient.tagReadyAt = os.clock() + P.TagCooldown
			Remotes.TagRequest:FireServer(aim.id, aim.side, aim.col, aim.row, PaintClient.color, PaintClient.size)
		else
			toast("벽에 붙어서 써!")
		end
	end

	------------------------------------------------------------ 조준·칠하기 (매 프레임)
	local rayParams = RaycastParams.new()
	rayParams.FilterType = Enum.RaycastFilterType.Exclude
	local pending: { number } = {}
	local pendingWall: number? = nil
	local lastSend = 0
	local last: { id: number, side: number, col: number, row: number }? = nil
	local lastSentAt = 0

	local function flush()
		if pendingWall and #pending > 0 then
			Remotes.PaintRequest:FireServer(pendingWall, pending, PaintClient.color, PaintClient.size)
		end
		pending = {}
		pendingWall = nil
		lastSend = os.clock()
	end

	RunService.RenderStepped:Connect(function(dt: number)
		local char = player.Character
		local root = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
		PaintClient.aim = nil
		PaintClient.hint = ""
		if not root then
			return
		end
		local cops = Workspace:FindFirstChild("ParisCops")
		rayParams.FilterDescendantsInstances = if cops then { char, paintFolder, cops } else { char, paintFolder }
		local screen: Vector2
		if UserInputService.MouseEnabled then
			screen = UserInputService:GetMouseLocation()
		else
			screen = camera.ViewportSize / 2 -- 모바일: 화면 가운데 조준
		end
		local ray = camera:ViewportPointToRay(screen.X, screen.Y)
		local hit = Workspace:Raycast(ray.Origin, ray.Direction * 250, rayParams)
		if hit and typeof(hit.Instance:GetAttribute("WallId")) == "number" then
			local part = hit.Instance :: BasePart
			local lp = part.CFrame:PointToObjectSpace(hit.Position)
			local ln = part.CFrame:VectorToObjectSpace(hit.Normal)
			local side, col, row = PaintMath.localToCell(lp.X, lp.Y, lp.Z, ln.X, part.Size.Y, part.Size.Z, CELL)
			if side then
				local cols, rows = PaintMath.dims(part.Size.Y, part.Size.Z, CELL, P.PaintHeight)
				col = math.clamp(col, 0, cols - 1)
				local dist = (hit.Position - root.Position).Magnitude
				local tooHigh = row >= rows
				PaintClient.aim = {
					part = part,
					id = part:GetAttribute("WallId"),
					side = side,
					col = col,
					row = math.clamp(row, 0, rows - 1),
					cols = cols,
					rows = rows,
					pos = hit.Position,
					inRange = dist <= P.Reach and not tooHigh and row >= 0,
				}
				if dist > P.Reach then
					PaintClient.hint = "벽에 더 가까이!"
				elseif tooHigh then
					PaintClient.hint = "더 낮은 곳에 칠해!"
				end
			end
		end

		local aim = PaintClient.aim
		local spraying = (mouseDown or PaintClient.sprayHeld) and aim ~= nil and aim.inRange and not player:GetAttribute("Busted")
		Skate.spraying = spraying
		local nozzle = handAttachment()
		beam.Enabled = spraying and nozzle ~= nil
		mist.Enabled = spraying
		if spraying then
			local col3 = P.Palette[PaintClient.color]
			beam.Attachment0 = nozzle
			beam.Color = ColorSequence.new(col3)
			beam.Width1 = CELL * P.BrushRadius[PaintClient.size] * 1.4
			mist.Color = ColorSequence.new(col3)
			hitAtt.WorldPosition = aim.pos

			if pendingWall and pendingWall ~= aim.id then
				flush()
			end
			pendingWall = aim.id
			-- 이전 프레임 점과 이어서 빈틈 없이
			local centers
			if last and last.id == aim.id and last.side == aim.side then
				if last.col ~= aim.col or last.row ~= aim.row or os.clock() - lastSentAt > 0.25 then
					centers = PaintMath.stroke(last.col, last.row, aim.col, aim.row, P.BrushRadius[PaintClient.size] * 0.7)
				else
					centers = {}
				end
			else
				centers = { aim.col, aim.row }
			end
			local predicted = {}
			local brush = {}
			for i = 1, #centers - 1, 2 do
				if #pending < 120 then
					table.insert(pending, aim.side)
					table.insert(pending, centers[i])
					table.insert(pending, centers[i + 1])
					lastSentAt = os.clock()
				end
				-- 내 화면에 먼저 그림 (서버 확인은 곧 같은 색으로 옴)
				table.clear(brush)
				PaintMath.brush(centers[i], centers[i + 1], P.BrushRadius[PaintClient.size], aim.cols, aim.rows, brush)
				for j = 1, #brush - 1, 2 do
					table.insert(predicted, PaintMath.key(aim.side, brush[j + 1], brush[j]))
					table.insert(predicted, PaintClient.color)
				end
			end
			if #predicted > 0 then
				local w = view(aim.id)
				if not w.folder then
					local part = getPart(aim.id)
					if part then
						render(aim.id, w, part)
					end
				end
				applyCells(aim.id, predicted)
			end
			-- 한곳에 오래 뿌리면 흘러내림
			local key = aim.id * 10000000 + PaintMath.key(aim.side, aim.row, aim.col)
			if key == holdKey then
				holdT += dt
			else
				holdKey, holdT = key, 0
			end
			if holdT > 0.45 and math.random() < dt * 3 then
				addDrip(aim.part, aim.side, aim.col, aim.row, PaintClient.color, P.BrushRadius[PaintClient.size])
			end
			last = { id = aim.id, side = aim.side, col = aim.col, row = aim.row }
		else
			last = nil
			holdT, holdKey = 0, nil
		end
		if pendingWall and (os.clock() - lastSend > P.SendInterval or not spraying) then
			flush()
		end
	end)
end

return PaintClient
