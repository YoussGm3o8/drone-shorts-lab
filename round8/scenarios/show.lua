-- show.lua: a linked freestyle routine in GUIDED, built the way Andy Piper describes it in
-- "Learning to Fly Freestyle" (ArduPilot DevCon 2026, slides: andyp1per.github.io/presentations):
--   * lines fly on position / velocity targets
--   * figures fly on body rate + throttle, with angle boost off (ATC_ANGLE_BOOST 0)
--   * over the top of a loop the throttle drops to idle and gravity turns it (the float)
--   * every figure checks its height before it starts, and a started figure is always finished
-- Andy's own flight code (AutoAcro) is not public. This is our sim version of the method.
-- The flips in the show are flown by ArduPilot's own example script Flip_Mode.lua (mode 100, "Flip 2"),
-- loaded unmodified next to this one: we hand it the sticks and the mode, it flies the flip and hands back.
-- SCR_USER1 = 1 starts the show. It writes "show done" at the end.

local START = Parameter('SCR_USER1')
local BOOST = Parameter('ATC_ANGLE_BOOST')
local HOVER = Parameter('MOT_THST_HOVER')

local GUIDED, ALT_HOLD, FLIP2 = 4, 2, 100
local G = 9.81
local MIN_ALT = 7.0

local rc_thr = rc:get_channel(math.floor(param:get('RCMAP_THROTTLE')))
local rc_roll = rc:get_channel(math.floor(param:get('RCMAP_ROLL')))
local rc_pitch = rc:get_channel(math.floor(param:get('RCMAP_PITCH')))

local function now() return millis():tofloat() * 0.001 end
local function say(s) gcs:send_text(6, s) end
local function pos() return ahrs:get_relative_position_NED_home() end
local function vel() return ahrs:get_velocity_NED() end
local function alt() local p = pos(); return p and -p:z() or 0 end
local function v3(x, y, z) local v = Vector3f(); v:x(x); v:y(y); v:z(z); return v end
local EXPO = Parameter('MOT_THST_EXPO')
local function thrust_frac(u) local e = EXPO:get(); return (1 - e) * u + e * u * u end
local function thr_for(accel) -- body thrust in m/s/s -> throttle, through the motor thrust curve
  local e = EXPO:get()
  local f = math.max(0, accel / G) * thrust_frac(HOVER:get())   -- fraction of full thrust
  local u = f
  if e > 0.01 then u = (-(1 - e) + math.sqrt((1 - e) ^ 2 + 4 * e * f)) / (2 * e) end
  return math.max(0.0, math.min(1.0, u))
end
local dbg_t = 0
local function wrap(a) while a > 180 do a = a - 360 end while a < -180 do a = a + 360 end return a end

-- the routine: each step is {kind, args}
local SHOW = {
  {'goto', n = 0,   e = 0, d = -14, t = 3.0},
  {'toss', name = 'Toss and float flip'},
  {'goto', n = 0,   e = 0, d = -14, t = 3.0},
  {'flip', name = 'Flip 2: roll flip', roll = 1700, pitch = 1500},
  {'goto', n = -30, e = 0, d = -14, t = 7.0},
  {'runin', speed = 12.0, t = 3.0},
  {'loop', name = 'Float loop', R = 5.0, powered_to = 110},
  {'goto_here', d = -14, t = 3.5},
  {'flip', name = 'Flip 2: front flip', roll = 1500, pitch = 1300},
  {'goto_here', d = -14, t = 3.0},
  {'runin', speed = 8.0, t = 2.5},
  {'roll', name = 'Axial roll'},
  {'goto_here', d = -14, t = 3.0},
  {'flip', name = 'Flip 2: back flip', roll = 1500, pitch = 1700},
  {'goto_here', d = -12, t = 4.0},
}

local step, st, t0, last, phi, fig = 0, 'idle', 0, 0, 0, 0
local hold = nil
local gamu = 0
local rel_alt = 0

local function begin(k)
  step = k; t0 = now(); last = t0; phi = 0; st = 'run'; hold = nil
  local s = SHOW[step]
  if s and s.name then fig = fig + 1; say(string.format('fig %d %s start', fig, s.name)) end
end
local function finish()
  local s = SHOW[step]
  if s and s.name then say(string.format('fig %d done', fig)) end
  BOOST:set(1)
  if step >= #SHOW then st = 'idle'; START:set(0); say('show done'); return end
  begin(step + 1)
end

local function release_sticks()
  rc_thr:set_override(0); rc_roll:set_override(0); rc_pitch:set_override(0)
end

function update()
  local t = now(); local dt = t - last; last = t
  if st == 'idle' then
    if START:get() > 0.5 and arming:is_armed() and vehicle:get_mode() == GUIDED then
      say('show start'); fig = 0; begin(1)
    end
    return update, 10
  end
  if not arming:is_armed() then st = 'idle'; release_sticks(); return update, 10 end
  local s = SHOW[step]
  local k = s[1]
  local mode = vehicle:get_mode()
  local gy = ahrs:get_gyro()

  if k == 'goto' or k == 'goto_here' then
    if mode ~= GUIDED then vehicle:set_mode(GUIDED) end
    if not hold then
      if k == 'goto' then hold = v3(s.n, s.e, s.d)
      else local p = pos(); hold = v3(p:x(), p:y(), s.d) end
    end
    vehicle:set_target_pos_NED(hold, true, 0, false, 0, false, false)
    if t - t0 > s.t then finish() end

  elseif k == 'runin' then
    -- a line: build speed north on velocity targets, level at the gate
    -- lean the quad in to make speed, hold height, then level at the gate
    local v = vel(); local sp = v and v:x() or 0
    if st == 'run' then
      vehicle:set_target_angle_and_climbrate(0, -40, 0, 0, false, 0)
      if sp >= s.speed or t - t0 > s.t then st = 'gate'; t0 = t end
    elseif st == 'gate' then
      vehicle:set_target_angle_and_climbrate(0, 0, 0, 0, false, 0)
      if t - t0 > 0.35 then finish() end
    end

  elseif k == 'toss' then
    -- throw it like a ball: punch up, cut to idle, flip while weightless, catch it
    if st == 'run' then
      if alt() < MIN_ALT then say('fig skipped, low'); finish(); return update, 10 end
      BOOST:set(0); st = 'punch'; t0 = t
    end
    if st == 'punch' then
      vehicle:set_target_rate_and_throttle(0, 0, 0, 0.30)
      if t - t0 > 0.30 then st = 'float'; t0 = t; phi = 0 end
    elseif st == 'float' then
      phi = phi + math.deg(gy:y()) * dt
      local left = 360 - math.abs(phi)
      local r = 720
      if left < 100 then r = 720 * math.max(0.3, left / 100) end
      vehicle:set_target_rate_and_throttle(0, -r, 0, 0.0)
      if left < 20 or t - t0 > 2.0 then st = 'catch'; t0 = t end
    elseif st == 'catch' then
      vehicle:set_target_angle_and_climbrate(0, 0, 0, 0, false, 0)
      if t - t0 > 0.7 then finish() end
    end

  elseif k == 'flip' then
    -- ArduPilot's Flip_Mode.lua flies this one. It only enters from ALT_HOLD or STABILIZE,
    -- reads its direction from the sticks, and drops back to the mode it came from when level.
    if st == 'run' then
      if alt() < MIN_ALT then say('fig skipped, low'); finish(); return update, 10 end
      rc_thr:set_override(1500); rc_roll:set_override(1500); rc_pitch:set_override(1500)
      vehicle:set_mode(ALT_HOLD); st = 'arm_flip'; t0 = t
    elseif st == 'arm_flip' then
      if t - t0 > 0.4 then
        rc_roll:set_override(s.roll); rc_pitch:set_override(s.pitch)
        local ok = vehicle:set_mode(FLIP2)
        say(string.format('flip2 entry %s mode %d', tostring(ok), vehicle:get_mode()))
        if ok then st = 'flipping' else st = 'back' end
        t0 = t
      end
    elseif st == 'flipping' then
      if t - t0 > 0.15 then rc_roll:set_override(1500); rc_pitch:set_override(1500) end
      if vehicle:get_mode() ~= FLIP2 and t - t0 > 0.2 then st = 'back'; t0 = t end
      if t - t0 > 3.0 then st = 'back'; t0 = t end
    elseif st == 'back' then
      if t - t0 > 0.5 then release_sticks(); vehicle:set_mode(GUIDED); finish() end
    end

  elseif k == 'loop' then
    -- rate and thrust fly the pull; idle over the top; rate and thrust pull it out
    if st == 'run' then
      if alt() < MIN_ALT then say('fig skipped, low'); finish(); return update, 10 end
      BOOST:set(0); st = 'pull'; phi = 0; t0 = t; gamu = 0
    end
    local v = vel(); local sp = v and v:length() or 0
    phi = phi + math.deg(gy:y()) * dt
    local c = math.cos(math.rad(phi))
    if st == 'pull' then
      gamu = math.deg(math.atan(-v:z(), v:x()))
      local rate = math.deg(sp / s.R)
      vehicle:set_target_rate_and_throttle(0, rate, 0, thr_for(sp * sp / s.R + G * c))
      if gamu >= s.powered_to then st = 'float'; t0 = t; rel_alt = alt(); say('loop float') end
    elseif st == 'float' then
      -- thrust off: the path is a parabola, keep the nose on the flight path
      local gam = math.deg(math.atan(-v:z(), v:x()))   -- path angle, 0 level north, 90 up
      gamu = gamu + wrap(gam - gamu)
      vehicle:set_target_rate_and_throttle(0, math.max(20, 5.0 * (gamu - phi)), 0, 0.0)
      -- mirror of the pull: start pulling out when the dive gets back down to the release height
      if (gamu > 200 and alt() <= rel_alt) or gamu >= 360 - s.powered_to then st = 'out'; t0 = t; say('loop pull out') end
    elseif st == 'out' then
      local rate = math.deg(sp / s.R)
      gamu = gamu + wrap(math.deg(math.atan(-v:z(), v:x())) - gamu)
      vehicle:set_target_rate_and_throttle(0, math.max(60, rate + 3.0 * (gamu - phi)), 0, thr_for(sp * sp / s.R + G * c))
      if gamu >= 352 or phi >= 355 then st = 'level'; t0 = t end
    elseif st == 'level' then
      vehicle:set_target_angle_and_climbrate(0, 0, 0, 0, false, 0)
      if t - t0 > 0.8 then finish() end
    end
    if t - dbg_t > 0.1 then
      dbg_t = t
      say(string.format('L %s v%.1f phi%.0f gam%.0f alt%.1f', st, sp, phi, gamu, alt()))
    end
    if t - t0 > 4.0 and st ~= 'level' then st = 'level'; t0 = t end

  elseif k == 'roll' then
    -- one axial roll on the line: thrust only counts while the props face up, so pulse it then
    if st == 'run' then
      if alt() < MIN_ALT then say('fig skipped, low'); finish(); return update, 10 end
      BOOST:set(0); st = 'roll'; phi = 0; t0 = t
    end
    if st == 'roll' then
      phi = phi + math.deg(gy:x()) * dt
      local up = math.cos(math.rad(phi))
      local th = up > 0.3 and thr_for(G / up * 1.25) or 0.06
      local left = 360 - phi
      local r = 600
      if left < 80 then r = 600 * math.max(0.3, left / 80) end
      vehicle:set_target_rate_and_throttle(r, 0, 0, th)
      if left < 15 or t - t0 > 2.0 then st = 'level'; t0 = t end
    elseif st == 'level' then
      vehicle:set_target_angle_and_climbrate(0, 0, 0, 0, false, 0)
      if t - t0 > 0.7 then finish() end
    end
  end
  return update, 5
end

say('show.lua loaded')
return update, 100
