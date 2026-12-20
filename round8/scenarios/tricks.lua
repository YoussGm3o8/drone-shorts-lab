-- Scripted copter tricks in GUIDED.
-- A sim recreation of the idea in Andy Piper's "Copter Scripted Acrobatics" talk (ArduPilot DevCon 2026):
-- a Lua script takes the rate loops for a moment, throws the copter through the trick, and gives control back.
-- SCR_USER1 picks the trick: 1 roll flip, 2 front flip, 3 double roll, 4 loop (needs forward speed), 5 back flip
-- The script writes 0 back to SCR_USER1 and says "trick done" when the copter is level again.

local TRICK = Parameter('SCR_USER1')
local GUIDED = 4

local state = 'idle'
local t0, last, ang, kind, yaw0 = 0, 0, 0, 0, 0

local SPEC = {
  [1] = {axis = 'roll',  rate =  900, turns = 1, boost = 0.30, thr = 0.22},
  [2] = {axis = 'pitch', rate = -850, turns = 1, boost = 0.30, thr = 0.22},
  [3] = {axis = 'roll',  rate = -1000, turns = 2, boost = 0.42, thr = 0.24},
  [4] = {axis = 'pitch', rate =  150, turns = 1, boost = 0.0,  thr = 0.42},
  [5] = {axis = 'pitch', rate =  850, turns = 1, boost = 0.30, thr = 0.22},
}

local function now() return millis():tofloat() * 0.001 end

function update()
  local t = now()
  if not arming:is_armed() or vehicle:get_mode() ~= GUIDED then
    state = 'idle'
    return update, 10
  end
  if state == 'idle' then
    kind = math.floor(TRICK:get() + 0.5)
    if SPEC[kind] then
      state = 'boost'; t0 = t; last = t; ang = 0
      yaw0 = math.deg(ahrs:get_yaw_rad())
      gcs:send_text(6, string.format('trick %d start', kind))
    end
    return update, 10
  end
  local s = SPEC[kind]
  local dt = t - last; last = t
  local g = ahrs:get_gyro()
  if state == 'boost' then
    -- short punch up so there is height to spare while upside down
    vehicle:set_target_angle_and_climbrate(0, 0, yaw0, 6.0, false, 0)
    if t - t0 >= s.boost then state = 'spin'; t0 = t end
  elseif state == 'spin' then
    local w = (s.axis == 'roll') and g:x() or g:y()
    ang = ang + math.abs(math.deg(w)) * dt
    local target = 360 * s.turns
    local left = target - ang
    -- slow the last part so the stop lands near level, the attitude loop takes the rest
    local r = s.rate
    if left < 90 and math.abs(r) > 300 then r = r * math.max(0.35, left / 90) end
    if s.axis == 'roll' then
      vehicle:set_target_rate_and_throttle(r, 0, 0, s.thr)
    else
      vehicle:set_target_rate_and_throttle(0, r, 0, s.thr)
    end
    if left <= (math.abs(s.rate) > 300 and 25 or 8) then state = 'recover'; t0 = t end
    if t - t0 > 4.0 then state = 'recover'; t0 = t end
  elseif state == 'recover' then
    vehicle:set_target_angle_and_climbrate(0, 0, yaw0, 0, false, 0)
    if t - t0 > 0.6 then
      TRICK:set(0)
      gcs:send_text(6, string.format('trick %d done %.0f deg', kind, ang))
      state = 'idle'
    end
  end
  return update, 5
end

gcs:send_text(6, 'tricks.lua loaded')
return update, 100
