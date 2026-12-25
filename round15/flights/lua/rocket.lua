-- Belly flop rocket for ArduCopter (Single frame, Guided mode).
-- Climb on the jet, cut it, lie down on the belly, steer the fall with four flaps, stand up again at SCR_USER1 metres, land on the jet.
local FLIP = param:get('SCR_USER1')      -- height to flip at, m
local TOP  = param:get('SCR_USER2')      -- height to cut the jet at, m
local KT   = param:get('SCR_USER3')      -- jet thrust at full throttle / weight
local FF   = {94, 95, 96, 97}            -- flap servos: right front, left front, right rear, left rear
local MID, GAIN = 55, 30                 -- flap fold: rest angle and how far a full command moves it, deg
local HL = 1.02                          -- height of the body's centre when it stands
local st, t0, home, yaw0, pcmd = 'wait', 0, nil, 0, 0
for i = 1, 4 do SRV_Channels:set_range(FF[i], 1000) end
local function clamp(x, a, b) return math.max(a, math.min(b, x)) end
local function flaps()
  local a = {}
  for i = 1, 4 do a[i] = (SRV_Channels:get_output_scaled(32 + i) or 0) / 4500 end
  local r, p, y = (a[1] - a[3]) / 2, (a[2] - a[4]) / 2, -(a[1] + a[2] + a[3] + a[4]) / 4
  local d = {-p - y + r, -p + y - r, p - y - r, p + y + r}
  for i = 1, 4 do SRV_Channels:set_output_scaled(FF[i], math.floor((clamp(MID + GAIN * d[i], 12, 88) - 10) / 80 * 1000)) end
end
local function go(s) st = s; t0 = millis():tofloat() / 1000; gcs:send_text(5, 'RKT ' .. s) end
local function fly(roll, pitch, thr) vehicle:set_target_angle_and_rate_and_throttle(roll, pitch, yaw0, 0, 0, 0, clamp(thr, 0, 1)) end
local function lean(v, p, kp, kv, lim) return clamp(-(kv * v + kp * p), -lim, lim) end
local function update()
  flaps()
  if not arming:is_armed() then st = 'wait'; return update, 5 end
  local p, v = ahrs:get_relative_position_NED_home(), ahrs:get_velocity_NED(); if not p or not v then return update, 5 end
  local h, up, t = -p:z(), -v:z(), millis():tofloat() / 1000
  if st == 'wait' then if vehicle:get_mode() == 4 then home = p; yaw0 = math.deg(ahrs:get_yaw_rad()); go('climb') end return update, 5 end
  -- velocity and offset along the belly direction (x) and to the right (y); the heading is held, so use it as the frame
  local c, s = math.cos(math.rad(yaw0)), math.sin(math.rad(yaw0))
  local vx, vy, px, py = c * v:x() + s * v:y(), -s * v:x() + c * v:y(), c * p:x() + s * p:y(), -s * p:x() + c * p:y()
  if st == 'climb' then
    local want = math.min(14, 2 + (t - t0) * 7)
    fly(lean(vy, py, 1.5, 3, 8), -lean(vx, px, 1.5, 3, 8), (1 + .35 * (want - up)) / KT)
    if h + up * up / 19.6 > TOP then go('cut') end
  elseif st == 'cut' then
    fly(0, 0, .005); if up < 2.5 then go('belly'); pcmd = 0 end
  elseif st == 'belly' then
    pcmd = math.max(-90, pcmd - .55); fly(0, pcmd, .005)
    if h < FLIP then go('flip'); gcs:send_text(5, string.format('RKT flip at %.1f m, %.1f m/s', h, -up)) end
  elseif st == 'flip' then
    -- stand up, a little past vertical to stop the sideways speed the jet gives while the body turns
    local tilt = math.deg(math.acos(clamp(math.cos(ahrs:get_pitch_rad()) * math.cos(ahrs:get_roll_rad()), -1, 1)))
    fly(0, 14, tilt > 70 and .45 or 1); if tilt < 14 then go('land') end
  elseif st == 'land' then
    local g = math.max(h - .1, .05)                                          -- metres left under the legs
    local want = math.sqrt(.7 ^ 2 + 2 * 3.2 * math.max(g - .3, 0)); if g < .3 then want = .5 end
    local need = up < -want and (up * up - .25) / (2 * g) / 9.81 or 0        -- g needed to stop in the metres left
    local ph, rl = lean(vx, 0, 0, 5, 16), lean(vy, 0, 0, 5, 16)
    fly(rl, -ph, (1 + clamp(up < -want and need or .5 * (-want - up), -.6, 1.2)) / KT / math.cos(math.rad(math.max(math.abs(ph), math.abs(rl)))))
    if g < .06 and math.abs(up) < .5 then go('down') end
  elseif st == 'down' then fly(0, 0, 0); if t - t0 > 1.5 then arming:disarm(); go('wait') end end
  return update, 5
end
return update, 1000
