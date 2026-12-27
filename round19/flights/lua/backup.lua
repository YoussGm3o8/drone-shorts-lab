-- Backs up a tractor with 1 to 6 trailers along a line, in GUIDED.
-- Each hitch has an angle sensor, read as a rangefinder: metres = 5 + 2 x radians.
-- The gains (one row per number of trailers) come from the linear quadratic regulator in lib/train.py.
-- SCR_USER1: number of trailers. SCR_USER2: side of the line (m east of the door). The line runs south, the barn is at its end. SCR_USER3: stop at this many m north.
local K = {
  { -0.2236, 1.4111, -1.6160 },
  { 0.2236, -1.8032, 3.5141, -2.0187 },
  { -0.2236, 2.2086, -6.9111, 5.7805, -2.2339 },
  { 0.2236, -2.6234, 12.8087, -14.3718, 7.7305, -2.3478 },
  { -0.2236, 3.0457, -22.8782, 32.7328, -22.8440, 9.2818, -2.4077 },
  { 0.2236, -3.4738, 39.9107, -70.2692, 60.7733, -31.3417, 10.4618, -2.4392 },
}
local WB, HT, LT, HK, SMAX = 2.35, 0.95, 3.0, 0.55, math.rad(38)
local function wrap(a) while a > math.pi do a = a - 2*math.pi end; while a < -math.pi do a = a + 2*math.pi end; return a end
local DOOR = Location(); DOOR:lat(-353632610); DOOR:lng(1491652300)   -- the middle of the barn door
local on = false
local function update()
  local n = math.floor(param:get('SCR_USER1') or 0)
  if n < 1 or not arming:is_armed() or vehicle:get_mode() ~= 15 then on = false; return update, 20 end
  local loc, yaw = ahrs:get_location(), ahrs:get_yaw_rad()
  if not loc then return update, 20 end
  local p = DOOR:get_distance_NE(loc)
  if not on then on = true; gcs:send_text(5, string.format('Backing up %d trailer%s', n, n > 1 and 's' or '')) end
  -- hitch angles, front to back, and from them where the last trailer is and where it points
  local h, x, y, a = {}, p:x() - HT*math.cos(yaw), p:y() - HT*math.sin(yaw), yaw
  for i = 1, n do
    h[i] = (rangefinder:get_backend(i-1):distance() - 5) / 2; a = a - h[i]
    x, y = x - LT*math.cos(a), y - LT*math.sin(a)
    if i < n then x, y = x - HK*math.cos(a), y - HK*math.sin(a) end
  end
  if x < param:get('SCR_USER3') then vehicle:set_steering_and_throttle(0, 0); return update, 20 end
  local g, e = K[n], y - param:get('SCR_USER2')
  local lim = n > 3 and 1.6 or 2.4                                       -- a long train needs a gentle turn
  local u = g[1]*math.max(-lim, math.min(lim, e)) + g[2]*wrap(a)
  for i = 1, n do u = u + g[2+i]*h[n+1-i] end
  u = u / SMAX           -- not -u: with the throttle in reverse the motors library flips the steering by itself
  vehicle:set_steering_and_throttle(math.max(-1, math.min(1, u)), -0.36)
  logger:write('HTCH', 'N,Y,A,H1,H2,H3,H4,H5,H6', 'Bffffffff', n, e, math.deg(wrap(a)), math.deg(h[1]), math.deg(h[2] or 0), math.deg(h[3] or 0), math.deg(h[4] or 0), math.deg(h[5] or 0), math.deg(h[6] or 0))
  return update, 20
end
return update, 1000
