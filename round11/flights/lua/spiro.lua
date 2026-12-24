-- Adds a small fast circle to whatever AUTO is flying, with the position offsets of ArduPilot 4.7 (AP_Scripting poscontrol:set_posvelaccel_offset).
-- The offsets are Randy Mackay's (dev conference 2024). RC7 high turns it on.
local AMP, PER = 9.0, 0.0     -- m; PER is set below from the mission circle
local T0, k = nil, 0
function update()
  local on = rc:get_aux_cached(300) == 2 and vehicle:get_mode() == 3
  local now = millis():tofloat() / 1000
  if not on then T0 = nil; k = 0; return update, 20 end
  if not T0 then T0 = now; gcs:send_text(5, 'Offset on: 9 m circle') end
  local t = now - T0; k = math.min(1, t / 4); local w = 2 * math.pi / 7.5; local a = w * t; local A = AMP * k; local dA = k < 1 and AMP / 4 or 0
  local p, v, c = Vector3f(), Vector3f(), Vector3f()
  p:x(A * math.cos(a)); p:y(-A * math.sin(a)); v:x(-A * w * math.sin(a) + dA * math.cos(a)); v:y(-A * w * math.cos(a) - dA * math.sin(a)); c:x(-A * w * w * math.cos(a)); c:y(A * w * w * math.sin(a))
  poscontrol:set_posvelaccel_offset(p, v, c)
  return update, 20
end
return update, 1000
