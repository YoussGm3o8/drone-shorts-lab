-- Plays a tune with the motors of an octocopter. Four motors sing the tune, the other four sing whatever note keeps the total lift the same.
-- Pitch of a two blade propeller = 2 x motor revolutions per second, and lift goes with the square of that. So throttle factor = (pitch / hover pitch)^2.
local F0 = 333.6                       -- hover pitch, Hz
local N = {{0,1},{1,-1},{2,1},{3,-1},{4,1},{5,-1},{6,1},{7,-1}}
local TUNE = {[0]=true,[1]=true,[4]=true,[5]=true}
local f = motor_factor_table()
for i = 0, 7 do
  local a = math.rad(22.5 + 45*i)
  Motors_dynamic:add_motor(i, i+1)
  f:roll(i, -math.sin(a)*0.5); f:pitch(i, math.cos(a)*0.5); f:yaw(i, N[i+1][2]*0.5); f:throttle(i, 1)
end
Motors_dynamic:load_factors(f)
assert(Motors_dynamic:init(8), 'motors')
motors:set_frame_string('Singing octo')
local BEAT = 60000/126                 -- ms
-- pitch (Hz), beats. Ode to Joy
local C,D,E,FF,G,Glow = 261.63,293.66,329.63,349.23,392.0,261.63
local T = {{E,1},{E,1},{FF,1},{G,1},{G,1},{FF,1},{E,1},{D,1},{C,1},{C,1},{D,1},{E,1},{E,1.5},{D,.5},{D,2},
           {E,1},{E,1},{FF,1},{G,1},{G,1},{FF,1},{E,1},{D,1},{C,1},{C,1},{D,1},{E,1},{D,1.5},{C,.5},{C,2.5}}
local t0, on = 0, false
local function set(fm)
  local k = (fm/F0)^2
  for i = 0, 7 do f:throttle(i, TUNE[i] and k or 2-k) end
  Motors_dynamic:load_factors(f)
end
local function update()
  local go = rc:get_pwm(7) > 1700
  if go and not on then on = true; t0 = millis():tofloat(); gcs:send_text(6, '@tune') end
  if on then
    local t, a = millis():tofloat()-t0, 0
    for i = 1, #T do
      local d = T[i][2]*BEAT
      if t < a+d then
        local same = T[i+1] and T[i+1][1] == T[i][1]
        if same and t > a+d-75 then set((T[i][1]+2*F0)/3*0.93) else set(T[i][1]) end      -- a short dip, so that you hear two notes and not one long one
        break
      end
      a = a+d
      if i == #T then set(F0); if not go then on = false end end
    end
  end
  return update, 5
end
return update, 1000
