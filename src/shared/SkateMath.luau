--[[
	스케이트 물리 한 프레임 (원본 updatePlayer 공식 그대로, 단위만 스터드)
	state: { speed, heading, turn, boost }   heading: 라디안, 정면 = (-sin h, 0, -cos h)
	input: { throttle (-1~1), turn (-1~1, 오른쪽 +), boost (bool), spraying (bool) }
	반환: boosting(bool)
]]
local SkateMath = {}

function SkateMath.step(state, input, dt: number, C): boolean
	local up = input.throttle > 0.1
	local down = input.throttle < -0.1
	local boosting = input.boost and up and state.boost > 0.02

	state.turn += (input.turn - state.turn) * math.min(1, dt * C.TurnSmoothing)
	local speedM = math.abs(state.speed) / 3 -- 원본 공식은 m/s 기준
	-- 오른쪽(+)으로 돌면 위에서 볼 때 시계 방향 = heading 감소
	state.heading -= state.turn * (C.TurnRate - math.min(speedM, 22) * C.TurnSpeedLoss) * dt

	local max = if boosting then C.BoostSpeed else C.MaxSpeed
	if input.spraying then
		max = math.min(max, C.SprayMaxSpeed)
	end
	if up then
		state.speed += (if boosting then C.BoostAccel else C.Accel) * dt
	elseif down then
		state.speed -= (if state.speed > 0 then C.Brake else C.ReverseAccel) * dt
	else
		state.speed *= 1 - C.CoastDamping * dt
	end
	state.speed = math.max(-C.ReverseMax, state.speed)
	if state.speed > max then
		state.speed = math.max(max, state.speed - C.OverSpeedDecel * dt)
	end

	if boosting then
		state.boost = math.max(0, state.boost - dt * C.BoostDrain)
	else
		state.boost = math.min(1, state.boost + dt * C.BoostRegen)
	end
	return boosting
end

function SkateMath.forward(heading: number): (number, number)
	return -math.sin(heading), -math.cos(heading)
end

return SkateMath
