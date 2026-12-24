-- Acro box: fly ACRO inside a fence, get turned round at the wall, get the sticks back.
-- Idea: Andy Piper's acro fencing (ArduPilot dev conference 2025). This script is my own, written for a video, tested in SITL only.
-- Needs FENCE_ENABLE=1, FENCE_ACTION=0 (report only), a circle fence and FENCE_ALT_MIN / FENCE_ALT_MAX.
local ACRO, GUIDED = 1, 4
local R, TOP, FLOOR = Parameter('FENCE_RADIUS'), Parameter('FENCE_ALT_MAX'), Parameter('FENCE_ALT_MIN')
local REACT, BRAKE, BRAKE_Z, BACK, SPD = 0.75, 5.5, 3.6, 7.0, 8.0   -- s, m/s/s, m inside the wall before the sticks come back, m/s homeward
local saves, saving, t0 = 0, false, 0
local function room()                       -- distance to the nearest wall, now and where it can stop, and the way in
  local p, v = ahrs:get_relative_position_NED_home(), ahrs:get_velocity_NED()
  if not p or not v then return end
  local function wall(x, y, z) return math.min(R:get() - math.sqrt(x * x + y * y), TOP:get() - z, z - FLOOR:get()) end
  local x, y, z = p:x(), p:y(), -p:z(); local k = REACT + math.sqrt(v:x() ^ 2 + v:y() ^ 2) / 2 / BRAKE; local kz = REACT + math.abs(v:z()) / 2 / BRAKE_Z   -- seconds of flight at this speed that a full stop costs
  return wall(x, y, z), wall(x + v:x() * k, y + v:y() * k, z - v:z() * kz), x, y, z
end
function update()
  local now, ahead, x, y, z = room()
  if not now or not arming:is_armed() then return update, 100 end
  if not saving and vehicle:get_mode() == ACRO and ahead < 0 then
    saves = saves + 1; saving, t0 = true, millis():tofloat()
    vehicle:set_mode(GUIDED); gcs:send_text(4, string.format('Wall! Save %d', saves))
  end
  if saving then
    if vehicle:get_mode() ~= GUIDED then saving = false; return update, 20 end   -- the pilot took another mode
    local mid = (TOP:get() + FLOOR:get()) / 2
    local d = math.max(1, math.sqrt(x * x + y * y + (z - mid) ^ 2)); local v = Vector3f()
    v:x(-x / d * SPD); v:y(-y / d * SPD); v:z((z - mid) / d * SPD); vehicle:set_target_velocity_NED(v)
    if now > BACK and ahead > BACK then saving = false; vehicle:set_mode(ACRO); gcs:send_text(5, string.format('Sticks are yours (%.1f s)', (millis():tofloat() - t0) / 1000)) end
  end
  return update, 20
end
gcs:send_text(6, 'Acro box ready'); return update, 1000
