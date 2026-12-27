-- Hydrofoil autopilot for a jet hydroplane, runs next to ArduRover (which does the rudder, the jet and the mission).
-- Holds the hull a set height above the water and the nose level with three moving foils. Lidar for height, ArduPilot's own attitude and gyros for the rest.
local HULL  = param:get('SCR_USER1')      -- hull height to hold, m
local SPAN  = 8.0                         -- foil travel, deg, at 500 us
local M, IYY, IXX = 100, 62, 11           -- kg, kg m2
local XF, XR, YF = 0.80, 1.18, 0.42       -- foil positions from the balance point, m
local AF, AR, CLA = 0.0011, 0.0017, 4.2   -- foil areas, lift slope
local VFLY = 122                          -- speed where the air alone would carry the whole boat, m/s
local iz, im, h, last, tl = 0, 0, nil, nil, 0
for i = 0, 2 do SRV_Channels:set_output_pwm(94 + i, 1500) end
local function cl(x, a, b) return math.max(a, math.min(b, x)) end
local function out(i, rad) SRV_Channels:set_output_pwm(94 + i, math.floor(1500 + 500 * cl(math.deg(rad) / SPAN, -1, 1) + .5)) end
local function update()
  local vel, w = ahrs:get_velocity_NED(), ahrs:get_gyro(); if not vel or not w then return update, 20 end
  local now = micros():tofloat() * 1e-6; local dt = cl(now - tl, .001, .02); tl = now
  local pit, rol = ahrs:get_pitch_rad(), ahrs:get_roll_rad()
  local v = math.max(8, math.sqrt(vel:x() ^ 2 + vel:y() ^ 2)); local up = -vel:z()
  -- height of the balance point over the water: the lidar sits 1.3 m ahead of it and 5 cm below. Between two lidar readings use the climb speed
  local lid = rangefinder:distance_orient(25); local z = lid * math.cos(pit) * math.cos(rol) - 1.3 * math.sin(pit) + .05
  h = h and h + up * dt or z; if lid ~= last then h = h + .35 * (z - h); last = lid end
  local ez = HULL + .17 - h
  if arming:is_armed() and v > 30 and h < .62 then iz = cl(iz + ez * 4000 * dt, -300, 300); im = cl(im - pit * 9000 * dt, -400, 400) else iz, im = 0, 0 end
  local thr = cl(SRV_Channels:get_output_scaled(70) / 100, 0, 1)
  local Fz = M * (160 * ez - 20 * up) + iz + M * 9.81 * (1 - math.min(1, (v / VFLY) ^ 2))      -- lift needed from the foils, N
  local My = IYY * (-350 * pit - 32 * w:y()) + im + .16 * 1570 * thr                            -- nose up moment needed, the last part answers the jet's push
  local Mx = IXX * (-220 * rol - 22 * w:x())
  local front = (My + XR * Fz) / (XF + XR); local rear = Fz - front; local roll = Mx / (2 * YF)
  local q = 500 * v * v * CLA; local flow = -pit + up / v                                       -- the angle the water already meets the foils at
  out(0, (front / 2 + roll) / (q * AF) + flow); out(1, (front / 2 - roll) / (q * AF) + flow); out(2, rear / (q * AR) + flow)
  return update, 4
end
return update, 2000
