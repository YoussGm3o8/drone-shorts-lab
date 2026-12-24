-- One drone of a light show. The whole path sits on the drone as show.csv (time, position, velocity, acceleration, 10 rows a second), so nothing has to be streamed from the ground.
-- Same idea as Skybrush, much simpler. SITL only.
local START, END = 62.0, 112.0
local R, st, last = {}, 0, -99
local f = assert(io.open('scripts/show.csv', 'r'), 'no show.csv')
function load_rows()      -- a few rows at a time, a script only gets so much time per loop
  for _ = 1, 12 do local l = f:read('l'); if not l then f:close(); gcs:send_text(6, 'show: ' .. #R .. ' rows'); return update, 20 end
    local r = {}; for x in string.gmatch(l, '[^,]+') do r[#r + 1] = tonumber(x) end; if #r == 9 then R[#R + 1] = r end end
  return load_rows, 20
end
local function vec(a, b, k, j) local v = Vector3f(); v:x(a[j] + (b[j] - a[j]) * k); v:y(a[j + 1] + (b[j + 1] - a[j + 1]) * k); v:z(a[j + 2] + (b[j + 2] - a[j + 2]) * k); return v end
function update()
  local t = millis():tofloat() / 1000 - START
  if st == 0 and t > -12 and t - last > 1 then last = t; if vehicle:get_mode() ~= 4 then vehicle:set_mode(4) elseif arming:is_armed() then st = 1 else arming:arm() end
  elseif st == 1 and vehicle:start_takeoff(1.5) then st = 2
  elseif st == 2 and t >= 0 then st = 3 end
  if st == 3 then
    if t > END then vehicle:set_mode(9); st = 4; return end
    local x = t * 10; local i = math.min(math.floor(x), #R - 2); local a, b = R[i + 1], R[i + 2]
    vehicle:set_target_posvelaccel_NED(vec(a, b, x - i, 1), vec(a, b, x - i, 4), vec(a, b, x - i, 7), false, 0, false, 0, false)
  end
  return update, 20
end
return load_rows, 1000
