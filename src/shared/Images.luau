--[[
	2D 이미지 ID 한곳 모음 (docs/PROMPTS.md 2D 48개, docs/ASSET_LIST.md G~J)
	"rbxassetid://123…" 또는 숫자만 넣으면 돼요. 비어 있으면 지금 모양(글자·이모지·회색 박스) 그대로.

	ID 얻기: Studio → 보기(View) → Asset Manager → Bulk Import 로 PNG 를 한꺼번에 올림
	        → 이미지 오른쪽 클릭 → Copy Asset ID → 아래 이름 옆에 붙여 넣기.
	코드 수정 없이 넣는 방법: ReplicatedStorage 에 Folder "ParisImageAssets" 를 만들고 아래 이름으로
	        StringValue(Value=ID) 나 Decal/Texture(Texture=ID) 를 넣어도 돼요. 이 표보다 폴더가 먼저예요.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Images = {}

Images.Ids = {
	-- 브랜딩 (게임 안에서 쓰는 것)
	logo = "", -- 시작 화면 타이틀 (1024×512 투명)
	loading = "", -- 로딩 화면 배경 (1920×1080)
	mascot_sheet = "", -- 피조 포즈 6개 가로 한 줄 (2048×1024 투명): 시작 화면·BUSTED
	mascot_tip = "", -- 피조 상반신 (512×512 투명): 도움말·환영 알림
	-- icon, thumb_1~3 은 게임 페이지(Creator Hub)에 올리는 이미지라 코드에서 쓰지 않아요.

	-- HUD·버튼 아이콘 (흰색 글리프, 코드가 색을 입힘)
	ic_spray = "",
	ic_boost = "",
	ic_tag = "",
	ic_color = "",
	ic_undo = "",
	ic_precision = "",
	ic_nozzle_fine = "",
	ic_nozzle_medium = "",
	ic_nozzle_fat = "",
	ic_nozzle_ultra = "",
	ic_opacity = "",
	ic_distance = "",
	ic_like = "",
	ic_heat = "",
	ic_map = "",
	ic_metro = "",
	ic_trick = "",
	ic_star = "",
	ic_artwork = "",

	-- 지도 핀
	pin_metro = "",
	pin_spot = "",
	pin_art = "",
	pin_me = "",

	-- 구역 엠블럼 (MapInfo.zones 의 id 와 짝)
	zone_cite = "",
	zone_stlouis = "",
	zone_louvre = "",
	zone_marais = "",
	zone_germain = "",
	zone_latin = "",

	-- 재질 텍스처 → MaterialService 에 MaterialVariant 를 자동으로 만들어 씌움 (MapConfig.MaterialVariants)
	ParisPave = "",
	ParisTrottoir = "",
	ParisAsphalte = "",
	ParisPierre = "",
	ParisZinc = "",
	ParisMetal = "",

	-- 소품
	poster_1 = "", -- 모리스 기둥 포스터 (1024×2048)
	poster_2 = "",
	poster_3 = "",
	poster_4 = "",
	metro_sign = "", -- 지하철 간판 (2048×256)
}

-- 마스코트 시트 포즈 순서 (가로 6칸)
Images.MascotPoses = { wave = 1, spray = 2, skate = 3, thumbs = 4, heart = 5, startled = 6 }
Images.MascotSheetSize = Vector2.new(2048, 1024)

local function normalize(v: any): string?
	if type(v) == "number" then
		v = tostring(v)
	end
	if type(v) ~= "string" or v == "" then
		return nil
	end
	if string.match(v, "^%d+$") then
		return "rbxassetid://" .. v
	end
	return v
end

local function fromFolder(id: string): string?
	local folder = ReplicatedStorage:FindFirstChild("ParisImageAssets")
	local o = folder and folder:FindFirstChild(id)
	if not o then
		return nil
	end
	if o:IsA("StringValue") then
		return normalize(o.Value)
	elseif o:IsA("IntValue") or o:IsA("NumberValue") then
		return normalize(o.Value)
	elseif o:IsA("Decal") then -- Texture 도 Decal 을 상속
		return normalize(o.Texture)
	elseif o:IsA("ImageLabel") or o:IsA("ImageButton") then
		return normalize(o.Image)
	end
	return normalize(o:GetAttribute("Id"))
end

-- 이미지 주소. 없으면 nil
function Images.get(id: string): string?
	return fromFolder(id) or normalize(Images.Ids[id])
end

function Images.has(id: string): boolean
	return Images.get(id) ~= nil
end

return Images
