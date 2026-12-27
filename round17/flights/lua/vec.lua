-- Shared part: fly any acceleration. acc(ax,ay,az) in m/s/s, north east down, on top of gravity. The plane rolls its lift that way and pulls.
local G = 9.80665
local function clamp(x, a, b) return math.max(a, math.min(b, x)) end
local function say(s) gcs:send_text(6, '@' .. s) end
local function v3(x, y, z) local v = Vector3f(); v:x(x); v:y(y); v:z(z); return v end
local NZ, KR, PG, KY, RMAX = 12, 6, 6, 3, 300
local thr = 0
local azf = nil
local function acc(ax, ay, az, bank)
  local f = ahrs:earth_to_body(v3(ax, ay, az - G)); local m = ahrs:get_accel() or v3(0, 0, -G); local V = math.max(ahrs:airspeed_EAS() or 15, 6)
  local r, p = ahrs:get_roll_rad(), ahrs:get_pitch_rad()
  local e = math.atan(f:y(), -f:z()); local n = clamp(math.sqrt(f:y() ^ 2 + f:z() ^ 2), 0, NZ * G)
  if f:z() > 0 and math.abs(f:y()) < 3 then n = -clamp(f:z(), 0, .3 * G); e = 0 end
  if bank then e = clamp(e, -bank - r, bank - r) end
  n = n * math.max(0, math.cos(e)) + (n < 0 and n or 0)
  local mz = -m:z(); azf = azf and azf + (mz - azf) * .35 or mz
  local q = math.deg((n - G * math.cos(p) * math.cos(r)) / V) + PG * (n - azf) / G * math.min(3, 15 / V * 3)
  local y = math.deg(G / V * math.cos(p) * math.sin(r)) + KY * m:y()
  vehicle:set_target_throttle_rate_rpy(thr, clamp(math.deg(e) * KR, -RMAX, RMAX), clamp(q, -150, 150), clamp(y, -60, 60))
  return n / G, e
end
