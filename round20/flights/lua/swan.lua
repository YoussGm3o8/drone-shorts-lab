-- Dance partner for ArduRover: slides a four thruster boat along a routine while the bow keeps pointing where the routine says.
-- Reads show.txt (north east yaw speeds, 20 a second). Works out push and turn itself and takes over the four thruster outputs, ArduRover keeps the rest.
local M, IZ, TH, ARM = 30, 2.4, 35, .30
local X = { {1, -1, -1}, {1, -1, 1}, {1, 1, -1}, {1, 1, 1} }
local S, t0, ix, iy, tl = {}, nil, 0, 0, 0
local f = io.open('scripts/show.txt', 'r')
local function cl(x, a, b) return math.max(a, math.min(b, x)) end
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end; while a < -math.pi do a = a + 2 * math.pi end; return a end
local function update()
  if f then for _ = 1, 10 do local l = f:read('*l'); if not l then f:close(); f = nil; gcs:send_text(6, 'show lines ' .. #S); break end; local r = {}; for x in string.gmatch(l, '%S+') do r[#r + 1] = tonumber(x) end; if #r >= 6 then S[#S + 1] = r end end; return update, 20 end
  local go = param:get('SCR_USER2'); if not go or go < .5 or not arming:is_armed() or #S < 2 then t0 = nil; return update, 20 end
  local now = millis():tofloat() * .001; if not t0 then t0 = now + go - 1 end          -- SCR_USER2 = 1 + the wait before the first move, s
  local dt = cl(now - tl, .005, .05); tl = now; local k = cl((now - t0) * 20 + 1, 1, #S - .001); local i = math.floor(k); local u = k - i; local a, b = S[i], S[math.min(#S, i + 1)]
  local function g(n) return a[n] + (b[n] - a[n]) * u end
  local p, v, y, w = ahrs:get_relative_position_NED_origin(), ahrs:get_velocity_NED(), ahrs:get_yaw_rad(), ahrs:get_gyro(); if not p or not v then return update, 20 end
  local en, ee = g(1) - S[1][1] - p:x(), g(2) - S[1][2] - p:y()   -- the autopilot counts from where it woke up, its own start mark
 ; local s = math.sqrt(v:x() ^ 2 + v:y() ^ 2); ix = cl(ix + en * dt * 6, -12, 12); iy = cl(iy + ee * dt * 6, -12, 12)
  local c = math.min(#S, i + 1); local an, ae = (S[c][4] - S[i][4]) * 20, (S[c][5] - S[i][5]) * 20
  local fn = M * (an + 7 * en + 5 * (g(4) - v:x())) + (26 * s + 9) * g(4) + ix; local fe = M * (ae + 7 * ee + 5 * (g(5) - v:y())) + (26 * s + 9) * g(5) + iy
  local r = g(6); local q = IZ * (22 * wrap(g(3) - y) + 9 * (r - w:z())) + 1.6 * r * math.abs(r) + 1.6 * r
  local cy, sy = math.cos(y), math.sin(y); local fx, fy = cy * fn + sy * fe, -sy * fn + cy * fe
  for j = 1, 4 do local m = X[j]; local F = (fx * m[1] + fy * m[3]) / (4 * .7071) + q * m[2] / (4 * 1.414 * ARM); local n = cl(F / TH, -1, 1); n = (n < 0 and -1 or 1) * math.abs(n) ^ (1 / 1.3)
    SRV_Channels:set_output_pwm_chan_timeout(j - 1, math.floor(1500 + 400 * n + .5), 200) end
  return update, 10
end
return update, 500
