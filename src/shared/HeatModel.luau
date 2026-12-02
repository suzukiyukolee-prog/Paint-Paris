--[[
	수배(heat) 계산 (원본 updateCops 공식 그대로)
	st: { heat, peak, lastSeen }
]]
local HeatModel = {}

-- 경찰 한 명이 이 플레이어를 봤을 때. 반환: 새로 발각됐으면 true
function HeatModel.seen(st, loud: boolean, dt: number, now: number, C): boolean
	local spotted = false
	if st.heat <= 0 then
		st.heat = 1
		spotted = true
	end
	if loud then
		st.heat = math.min(C.HeatMax, st.heat + dt * C.HeatLoudGain)
	end
	st.lastSeen = now
	return spotted
end

-- 수배 대상인지 (칠하는 중이거나 이미 수배 중일 때만 경찰이 반응)
function HeatModel.cares(st, loud: boolean): boolean
	return loud or st.heat > 0
end

-- 매 틱 식히기. 반환: 완전히 따돌렸으면 보너스 점수, 아니면 nil
function HeatModel.cool(st, dt: number, now: number, C): number?
	if st.heat <= 0 then
		return nil
	end
	st.peak = math.max(st.peak, st.heat)
	if now - st.lastSeen > C.CoolDelay then
		st.heat -= dt * C.HeatDecay
		if st.heat <= 0 then
			st.heat = 0
			local bonus = math.floor(st.peak + 0.5) * C.EscapeBonus
			st.peak = 0
			return bonus
		end
	end
	return nil
end

-- 원하는 경찰 수
function HeatModel.wantedCops(maxHeat: number, C): number
	return math.min(C.MaxCount, C.BaseCount + math.floor(maxHeat) * C.PerHeat)
end

function HeatModel.chaseSpeed(heat: number, C): number
	return C.ChaseSpeed + heat * C.ChasePerHeat
end

return HeatModel
