-- Steer a thrown paper plane into a bin. Aim: kill the turn rate of the line from the plane to the bin (proportional navigation).
local K = 116; assert(param:add_table(K, 'PAP_', 8))
local function P(i, n, d) assert(param:add_param(K, i, n, d)); return Parameter('PAP_' .. n) end
local GO, TN, TE, TD, GAIN = P(1,'GO',0), P(2,'N',130), P(3,'E',0), P(4,'D',70), P(5,'GAIN',4)
local t0
function update()
  if GO:get() < 1 or not arming:is_armed() then return update, 10 end
  if not vehicle:nav_scripting_enable(vehicle:get_mode()) then return update, 10 end
  local p, v = ahrs:get_relative_position_NED_origin(), ahrs:get_velocity_NED(); if not p or not v then return update, 5 end
  NZ = 4; KR = 5; RMAX = 200; KY = 0; PG = 3
  if not t0 and v:length() < 5 then vehicle:set_target_throttle_rate_rpy(0,0,0,0); return update, 5 end
  t0 = t0 or millis():tofloat()
  local r = v3(TN:get() - p:x(), TE:get() - p:y(), TD:get() - p:z()); local R2 = math.max(r:dot(r), 1); local V = v:length()
  local w = r:cross(v); w = v3(w:x() / R2, w:y() / R2, w:z() / R2)              -- how fast the line to the bin turns
  local a = v:cross(w); local off = r:dot(v) / math.sqrt(R2) / math.max(V, 1); local g = GAIN:get() * (1 + 4 * clamp((.80 - off) / .5, 0, 1)); acc(clamp(a:x() * g, -20, 20), clamp(a:y() * g, -20, 20), clamp(a:z() * g, -14, 6), 1.0)
  return update, 5
end
return update, 500
