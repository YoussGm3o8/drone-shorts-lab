-- Fly along a line at a set height and hold any roll angle on the way. In knife edge the side of the body does the lifting.
local K = 115; assert(param:add_table(K, 'DOR_', 12))
local function P(i, n, d) assert(param:add_param(K, i, n, d)); return Parameter('DOR_' .. n) end
local GO, E0, H, ROLL, TH, X1, X2, KA, KB, AS = P(1,'GO',0), P(2,'E',0), P(3,'H',4), P(4,'ROLL',0), P(5,'THR',60), P(6,'X1',0), P(7,'X2',9999), P(8,'KA',5.2), P(9,'KB',1.35), P(10,'AS',21)
local function dot(a, b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
local function cross(a, b) return {a[2]*b[3]-a[3]*b[2], a[3]*b[1]-a[1]*b[3], a[1]*b[2]-a[2]*b[1]} end
local function nrm(a) local l = math.sqrt(dot(a, a)); return {a[1]/l, a[2]/l, a[3]/l} end
local phi, last, ih, ie, it = 0, nil, 0, 0, 0
function update()
  if GO:get() < 1 or not arming:is_armed() then last = nil; return update, 20 end
  if not vehicle:nav_scripting_enable(vehicle:get_mode()) then return update, 20 end
  local p, v = ahrs:get_relative_position_NED_home(), ahrs:get_velocity_NED(); if not p or not v then return update, 5 end
  local now = micros():tofloat() * 1e-6; local dt = last and clamp(now - last, .001, .05) or .005; last = now
  local want = (p:x() > X1:get() and p:x() < X2:get()) and math.rad(ROLL:get()) or 0
  vehicle:set_rudder_offset(0, true)
  phi = phi + clamp(want - phi, -5.2 * dt, 5.2 * dt)
  local V = math.max(ahrs:airspeed_EAS() or 20, 10); local q = .6 * V * V
  local eh, ee = -p:z() - H:get() - (p:x() > X2:get() - 2 and 5 or 0), p:y() - E0:get(); local vh, ve = -v:z(), v:y()
  local kn = math.sin(phi) ^ 2
  if math.abs(eh) < 1.2 and kn < .05 then ih = clamp(ih - eh * 2.0 * dt, -4, 4) end; ie = clamp(ie - ee * (.6 + 2.4 * kn) * dt, -3, 3)
  local au = 9.81 + clamp(-3.2 * eh, -13, 8) - 3.4 * vh + ih              -- push wanted up and to the side
  local as = clamp(-(2.4 + 3 * kn) * ee, -6, 6) - (2.6 + 1.8 * kn) * ve + ie
  -- along the lift direction (-z body) and along the right wing (+y body)
  local s, c = math.sin(phi), math.cos(phi)
  local bank = kn < .05 and clamp(math.atan(as, 9.81), -.6, .6) or 0; local ph = phi + bank; s, c = math.sin(ph), math.cos(ph)
  local fl, fs = au * c + as * s, -au * s + as * c
  local al, be = fl * 2.8 / (q * .5 * KA:get()) - .035, fs * 2.8 / (q * .5 * KB:get() + TH:get() * .2)    -- nose off the airflow, that way
  if kn < .05 then be = 0 end
  local up, rt = al * c - be * s + vh / V, al * s + be * c + ve / V
  local x = nrm({1, rt, -up}); local down = {0, -s, c}; local yb = nrm(cross(down, x)); local zb = cross(x, yb)
  local cx, cy, cz = ahrs:body_to_earth(v3(1,0,0)), ahrs:body_to_earth(v3(0,1,0)), ahrs:body_to_earth(v3(0,0,1)); local function T(a) return {a:x(), a:y(), a:z()} end
  local e1, e2, e3 = cross(T(cx), x), cross(T(cy), yb), cross(T(cz), zb); local e = v3((e1[1]+e2[1]+e3[1])/2, (e1[2]+e2[2]+e3[2])/2, (e1[3]+e2[3]+e3[3])/2)
  local b = ahrs:earth_to_body(e); it = clamp(it + (AS:get() - V) * 3 * dt, -30, 30)
  vehicle:set_target_throttle_rate_rpy(clamp(TH:get() + (AS:get() - V) * 12 + it, 0, 100), clamp(math.deg(b:x()) * 6, -240, 240), clamp(math.deg(b:y()) * (5 + 4 * kn), -120, 120), clamp(math.deg(b:z()) * (5 + 3 * kn), -150, 150))
  return update, 5
end
return update, 500
