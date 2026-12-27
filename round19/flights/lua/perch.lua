-- Parks a plane on a wall. The rangefinder in the nose looks forward.
-- At SCR_USER1 metres from the wall: throttle off, nose up to 92 degrees, the whole wing is the brake. Then a bit of throttle to hang on, touch, motor off.
-- SCR_USER2: seconds to stay parked (0 = stay). SCR_USER3: throttle (0..1) while it hangs on. SCR_USER4: height of the roof (m above home).
-- After the break: full throttle straight up the wall, and over the roof the autopilot gets the plane back.
local AIL, ELE, THR, RUD = 0, 1, 2, 3
local AILS, RUDS = -1, -1
local st, t0, stamp = 0, 0, 0
local function clamp(x, a, b) return math.max(a, math.min(b, x)) end
local function out(ch, x) SRV_Channels:set_output_pwm_chan_timeout(ch, math.floor(1500 + 500*clamp(x, -1, 1)), 60) end
local function go(n, txt) st = n; t0 = millis(); gcs:send_text(5, txt) end
local function update()
  local trig = param:get('SCR_USER1') or 0
  if trig <= 0 or not arming:is_armed() then return update, 100 end
  local d = rangefinder:distance_orient(0)
  local down, north = Vector3f(), Vector3f(); down:z(1); north:x(1)
  local g, nb, w = ahrs:earth_to_body(down), ahrs:earth_to_body(north), ahrs:get_gyro()
  local pit = math.atan(-g:x(), g:z())                     -- nose angle all the way round, 90 degrees = straight up
  local h = -(ahrs:get_relative_position_D_home() or 0)
  local dt = (millis() - t0):tofloat()/1000
  local want, thr = nil, 0
  if st == 0 then
    if d > 0.5 and d < trig and vehicle:get_mode() == 10 then go(1, string.format('Wall in %.1f m, pulling up', d)) end
  end
  if st == 1 then
    want = math.rad(92); if pit > math.rad(55) then thr = param:get('SCR_USER3') end
    if dt > 0.9 and w:length() < 0.12 and math.abs(pit - math.rad(90)) < 0.12 then stamp = stamp + 1 else stamp = 0 end
    if stamp > 60 then go(2, 'Parked, motor off') end
  elseif st == 2 then
    want = nil; thr = 0
    local stay = param:get('SCR_USER2')
    if stay > 0 and dt > stay then go(3, 'Break is over') end
  elseif st == 3 then
    want = math.rad(93); thr = 1
    if h > param:get('SCR_USER4') + 1.2 then go(4, 'Over the roof') end
  elseif st == 4 then
    want = math.rad(93 - 85*math.min(1, dt/0.9)); thr = 0.8
    if dt > 1.6 then go(5, 'Autopilot has the plane') end
  end
  if st >= 1 and st <= 4 then
    out(ELE, want and clamp(2.2*(want - pit) - 0.34*w:y(), -1, 1) or 0)
    SRV_Channels:set_output_pwm_chan_timeout(THR, math.floor(1000 + 1000*thr), 60)
    local up = clamp((math.deg(pit) - 35)/25, 0, 1)        -- hanging on the propeller: belly to the wall with the ailerons, upright with the rudder
    out(AIL, st == 2 and 0 or (1 - up)*(-1.2*g:y() - 0.12*w:x()) + up*(1.0*nb:y()*AILS - 0.15*w:x()))
    out(RUD, st == 2 and 0 or up*(1.0*g:y()*RUDS - 0.15*w:z()))
    logger:write('PRCH', 'S,Pit,D,H,Thr', 'Bffff', st, math.deg(pit), d, h, thr)
  end
  return update, 5
end
return update, 1000
