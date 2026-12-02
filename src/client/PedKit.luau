--[[
	행인 부품 키트 조립 (GTA 식 부품 조합의 실제 조립 부분)

	키트 = Studio 에서 assets/peds/PedKit.fbx 를 불러온 Model (ReplicatedStorage.ParisPedKit).
	안의 MeshPart 이름은 "조각__이름__색칸" (예: UpperTorso__Jacket__top).
	- Load  : 키트를 한 번 읽어 방향·크기·관절 위치를 알아냄
	          (불러올 때 축이나 크기, 좌우가 바뀌어도 되도록 머리·눈·양손 위치로 직접 계산)
	- Build : 차림 하나(부품 목록 + 색)로 사람 한 명을 조립.
	          R15 와 같은 이름의 조각 15개를 Motor6D 로 잇기 때문에 로블록스 기본 R15 애니메이션이 그대로 재생됨.
	          Humanoid 없이 AnimationController 만 써서 가볍고, 몸 중심(HumanoidRootPart)은 고정해 위치만 옮김.
]]
local PedKit = {}

export type Kit = {
	meshes: { [string]: MeshPart },
	offset: { [string]: CFrame }, -- 메시 이름 → 그 조각 기준 위치
	segCF: { [string]: CFrame }, -- 조각 이름 → 키트 공간에서의 관절 틀
	rigName: { [string]: string }, -- 키트 조각 이름 → 조립할 때 쓸 이름 (좌우가 뒤집혀 들어왔으면 맞바꿈)
	joints: { [string]: { p0: string, p1: string } },
	unit: number, -- 키트 좌표 1 이 몇 스터드로 들어왔는지
	feet: number, -- 몸 중심에서 발바닥까지 (키트 크기 그대로일 때)
	ankle: number, -- 발바닥에서 발목 관절까지
	height: number, -- 키 (키트 크기 그대로일 때)
}

local function v3(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

local function swapSide(name: string): string
	if name:sub(1, 4) == "Left" then
		return "Right" .. name:sub(5)
	elseif name:sub(1, 5) == "Right" then
		return "Left" .. name:sub(6)
	end
	return name
end

function PedKit.Load(root: Instance, data): Kit?
	local meshes: { [string]: MeshPart } = {}
	for _, d in root:GetDescendants() do
		if d:IsA("MeshPart") then
			local seg, part, slot = string.match(d.Name, "^(%a+)__(%w+)__(%a+%d*)")
			if seg then
				meshes[seg .. "__" .. part .. "__" .. slot] = d
			end
		end
	end
	local marker = meshes["Root__Marker__none"]
	local head, eyes = meshes["Head__Skin__skin"], meshes["Head__Eyes__black"]
	local lh, rh = meshes["LeftHand__Mitten__skin"], meshes["RightHand__Mitten__skin"]
	if not (marker and head and eyes and lh and rh) then
		warn("[Peds] 부품 키트에 기준 부품(Root__Marker, Head__Skin, Head__Eyes, 양손)이 없어 쓸 수 없습니다")
		return nil
	end

	-- 키트가 들어온 방향·크기 알아내기 (Blender 기준: x 오른쪽, y 뒤, z 위)
	local refs = data.refs
	local rRoot = v3(refs.root)
	local a1 = rh.Position - lh.Position
	local m1 = v3(refs.rightHand) - v3(refs.leftHand)
	local unit = a1.Magnitude / m1.Magnitude
	local ex = a1.Unit
	local a2 = head.Position - marker.Position
	local a3 = eyes.Position - head.Position
	local front = (a3 - ex * a3:Dot(ex)).Unit
	local ez = a2 - ex * a2:Dot(ex)
	ez = (ez - front * ez:Dot(front)).Unit
	local ey = -(front - ez * front:Dot(ez)).Unit
	-- 거의 축에 맞게 들어왔으면 축에 딱 맞춤 (기준 부품의 중심이 살짝 치우쳐 생기는 1~2도 기울기 제거)
	local function snap(v: Vector3): Vector3
		local ax, ay, az = math.abs(v.X), math.abs(v.Y), math.abs(v.Z)
		if ax > 0.99 then
			return Vector3.new(math.sign(v.X), 0, 0)
		elseif ay > 0.99 then
			return Vector3.new(0, math.sign(v.Y), 0)
		elseif az > 0.99 then
			return Vector3.new(0, 0, math.sign(v.Z))
		end
		return v
	end
	ex, ey, ez = snap(ex), snap(ey), snap(ez)
	local origin = marker.Position
	local function toActual(p: Vector3): Vector3
		local d = p - rRoot
		return origin + (ex * d.X + ey * d.Y + ez * d.Z) * unit
	end

	-- 캐릭터 틀: 위 = ez, 뒤 = ey, 오른쪽 = 위 × 뒤
	local right = ez:Cross(ey)
	local mirrored = right:Dot(ex) < 0
	local function frame(p: Vector3): CFrame
		return CFrame.fromMatrix(p, right, ez, ey)
	end

	local segCF: { [string]: CFrame } = { HumanoidRootPart = frame(origin) }
	local rigName: { [string]: string } = { HumanoidRootPart = "HumanoidRootPart" }
	local joints = {}
	for name, j in data.joints do
		segCF[j.p1] = frame(toActual(v3(j.pos)))
		rigName[j.p1] = if mirrored then swapSide(j.p1) else j.p1
		joints[if mirrored then swapSide(name) else name] = { p0 = j.p0, p1 = j.p1 }
	end

	local offset: { [string]: CFrame } = {}
	for name, m in meshes do
		local seg = string.match(name, "^(%a+)__")
		if seg and segCF[seg] then
			offset[name] = segCF[seg]:ToObjectSpace(m.CFrame)
		end
	end

	return {
		meshes = meshes,
		offset = offset,
		segCF = segCF,
		rigName = rigName,
		joints = joints,
		unit = unit,
		feet = rRoot.Z * unit,
		ankle = data.joints.LeftAnkle.pos[3] * unit,
		height = data.height * 1.03 * unit,
	}
end

local function quiet(p: BasePart, group: string)
	p.Anchored = false
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.Massless = true
	p.CollisionGroup = group
end

--[[
	look = { parts = { 메시 이름 … }, colors = { 색칸 = Color3 }, headScale = 머리 배율 }
	scale = 키트 크기에 곱할 배율. 돌려주는 값: 모델, 몸 중심에서 발바닥까지 거리(스터드)
]]
function PedKit.Build(kit: Kit, look, scale: number, group: string): (Model, number)
	local model = Instance.new("Model")
	model.Name = "Ped"

	local segPart: { [string]: BasePart } = {}
	for seg, cf in kit.segCF do
		local p = Instance.new("Part")
		p.Name = kit.rigName[seg]
		p.Size = Vector3.new(0.2, 0.2, 0.2)
		p.Transparency = 1
		p.CFrame = cf
		p.CastShadow = false
		quiet(p, group)
		p.Parent = model
		segPart[seg] = p
	end
	local hrp = segPart.HumanoidRootPart
	hrp.Anchored = true
	model.PrimaryPart = hrp

	for name, j in kit.joints do
		local p0, p1 = segPart[j.p0], segPart[j.p1]
		local m = Instance.new("Motor6D")
		m.Name = name
		m.Part0 = p0
		m.Part1 = p1
		m.C0 = kit.segCF[j.p0]:ToObjectSpace(kit.segCF[j.p1])
		m.Parent = p1
	end

	local hs = look.headScale or 1
	for _, name in look.parts do
		local src = kit.meshes[name]
		local off = kit.offset[name]
		if src and off then
			local seg, slot = string.match(name, "^(%a+)__%w+__(%a+%d*)")
			local m = src:Clone()
			quiet(m, group)
			m.Material = Enum.Material.SmoothPlastic
			m.CastShadow = seg == "UpperTorso" or seg == "LowerTorso" or seg == "Head" -- 그림자는 큰 덩어리만
			local color = look.colors[slot]
			if color then
				m.Color = color
			end
			if seg == "Head" and hs ~= 1 then
				-- 머리는 목을 중심으로 키움 (아이는 머리가 상대적으로 큼)
				m.Size = m.Size * hs
				off = CFrame.new(off.Position * hs) * off.Rotation
			end
			m.CFrame = kit.segCF[seg] * off
			local w = Instance.new("Weld")
			w.Part0 = segPart[seg]
			w.Part1 = m
			w.C0 = off
			w.Parent = m
			m.Parent = model
		end
	end

	local controller = Instance.new("AnimationController")
	Instance.new("Animator").Parent = controller
	controller.Parent = model

	model:ScaleTo(scale)
	model:SetAttribute("AnkleHeight", kit.ankle * scale)
	return model, kit.feet * scale
end

return PedKit
