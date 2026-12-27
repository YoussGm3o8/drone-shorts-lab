-- Round and round behind a windy ridge: a tilted circle, half in the wind and half out of it. RDG_GO 1 starts it.
local K = 114; assert(param:add_table(K, 'RDG_', 10))
local function P(i, n, d) assert(param:add_param(K, i, n, d)); return Parameter('RDG_' .. n) end
local GO, N0, D0, RAD, TLT, NG = P(1,'GO',0), P(2,'N',45), P(3,'D',4), P(4,'R',35), P(5,'TILT',24), P(6,'NZ',30); local E0 = P(7,'E',0)
local lap, last = 0, nil
function update()
  if GO:get() < 1 or not arming:is_armed() then return update, 20 end
  if not vehicle:nav_scripting_enable(vehicle:get_mode()) then return update, 20 end
  local p, v = ahrs:get_relative_position_NED_origin(), ahrs:get_velocity_NED(); if not p or not v then return update, 5 end
  if not last and v:length() < 30 then vehicle:set_target_throttle_rate_rpy(0,0,0,0); return update, 5 end
  NZ = NG:get(); KR = 5; RMAX = 200
  local t = math.rad(TLT:get()); local R = RAD:get(); local c, s = math.cos(t), math.sin(t)
  local x, y, z = p:x() - N0:get(), p:y() - E0:get(), p:z() - D0:get()
  local b = x * c + z * s; local o = -x * s + z * c; local a = y          -- along the slope, off the slope, sideways
  local vb = v:x() * c + v:z() * s; local vo = -v:x() * s + v:z() * c; local va = v:y()
  local r = math.max(1, math.sqrt(a * a + b * b)); local ra, rb = a / r, b / r; local vr = va * ra + vb * rb; local V2 = va * va + vb * vb
  local w = clamp(math.sqrt(V2) / R * 1.1, .8, 2.2)
  local ar = -V2 / r - w * w * (r - R) - 1.6 * w * vr; local ao = -w * w * o - 1.6 * w * vo
  local aa, ab = ar * ra, ar * rb
  acc(ab * c - ao * s, aa, ab * s + ao * c)
  if last and last < 0 and a >= 0 and b > 0 then lap = lap + 1; say(string.format('lap %d %.1f', lap, math.sqrt(V2))) end; last = a
  return update, 5
end
return update, 500
