-- A glass of water stands on the plane's back. WTR_GO 1: a plain aileron roll (roll rate only).
-- WTR_GO 2: a barrel roll. It pulls up first, then pitch and yaw rates keep the push pointing down through
-- the floor of the plane all the way round. WTR_N of them in a row. WTR_GO 0: hand back to the flight mode.
local K = 113
assert(param:add_table(K, 'WTR_', 10))
local function P(i, n, d) assert(param:add_param(K, i, n, d)); return Parameter('WTR_' .. n) end
local GO, T, N, UP, PG, THR = P(1,'GO',0), P(2,'T',3), P(3,'N',1), P(4,'UP',30), P(5,'PG',10), P(6,'THR',60)
local KY = P(7,'KY',6)
local G = 9.80665
local stage, t0, phi, last, n, axi, az = 0, 0, 0, nil, 0, 0, nil
local function clamp(x, a, b) return math.max(a, math.min(b, x)) end
local function say(s) gcs:send_text(6, '@' .. s) end
local thr, wl = 60, 1
local SL = P(8,'SL',5)
function update()
  local go = GO:get()
  if go == 0 or not arming:is_armed() then stage = 0; return update, 20 end
  if not vehicle:nav_scripting_enable(vehicle:get_mode()) then return update, 20 end
  local now = micros():tofloat() * 1e-6
  local dt = last and clamp(now - last, 0.001, 0.05) or 0.01; last = now
  local gy = ahrs:get_gyro(); local acc = ahrs:get_accel() or Vector3f()
  local r, p = ahrs:get_roll_rad(), ahrs:get_pitch_rad()
  local V = math.max(ahrs:airspeed_EAS() or 25, 12)
  local a0 = -acc:z(); az = az and az + (a0 - az) * 0.3 or a0
  -- the g the glass should feel this moment, and the roll rate
  local want, rate = 1.0, 0
  if stage == 0 then stage = 1; t0 = now; n = 0; axi = 0; wl = 1; thr = THR:get(); stage = 5 end
  local vz = ahrs:get_velocity_NED(); vz = vz and -vz:z() or 0
  if stage == 5 then            -- fly level for a moment so everything settles
    want = clamp(1 - 0.10 * vz, 0.7, 1.4); rate = clamp(-math.deg(r) * 3, -60, 60)
    if now - t0 > 2 then t0 = now; stage = 1; say('pull')
      if go == 1 then stage = 2; phi = 0; say('roll') end end
  end
  if stage == 1 then            -- nose up
    want = 2.0
    if math.deg(p) > UP:get() - 4 then stage = 2; t0 = now; phi = 0; say('roll') end
  elseif stage == 2 then        -- all the way round
    local w = 360 / T:get(); local k = clamp((now - t0) / 0.35, 0, 1)
    local left = 360 - phi; rate = w * k * clamp(left / 45, 0.25, 1)
    phi = phi + math.deg(gy:x()) * dt
    if phi > 352 then if go == 1 then n = N:get(); stage = 4; t0 = now; say('level') else stage = 3; end t0 = now; say('out') end
  elseif stage == 3 then        -- pull out of the dive
    want = 2.0; rate = clamp(-math.deg(r) * 3, -60, 60)
    if math.deg(p) > (n + 1 < N:get() and UP:get() - 4 or -2) then
      n = n + 1
      if n < N:get() then stage = 2; t0 = now; phi = 0; say('roll')
      else stage = 4; t0 = now; say('level') end
    end
  end
  if stage == 4 then            -- and level again
    want = clamp(1 - 0.06 * vz, 0.8, 1.25); rate = clamp(-math.deg(r) * 3, -90, 90)
    if now - t0 > 6 then say('done'); GO:set(0); stage = 0; return update, 20 end
  end
  local q, yr
  if go == 1 and stage == 2 then want = math.cos(r) end
  if stage == 3 then want = (n + 1 < N:get()) and 1.8 or clamp(1 - 0.07 * math.deg(p), 1, 1.8) end
  wl = wl + clamp(want - wl, -SL:get() * dt, SL:get() * dt); want = wl   -- never a sudden change
  do
    q = math.deg(G / V * (want - math.cos(p) * math.cos(r))) + PG:get() * (want - az / G)
    yr = math.deg(G / V * math.cos(p) * math.sin(r)) - KY:get() * acc:y()
    if go == 1 then yr = 0 end
    axi = clamp(axi - acc:x() * 14 * dt, -60, 60)
    thr = clamp(THR:get() - acc:x() * 9 + axi, 0, 100)
    vehicle:set_target_throttle_rate_rpy(thr, rate, clamp(q, -90, 90), yr)
  end
  return update, 10
end
return update, 500
