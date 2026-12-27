-- Keeps a car level in the air with nothing but its own wheels.
-- In a jump the accelerometer reads almost nothing. That is the sign that the wheels are off the ground.
-- Then: throttle spins the wheels up, and the car turns the other way, nose up. Brake stops them, nose down.
-- SCR_USER1: 1 = on. SCR_USER2: top wheel speed (rad/s) at full throttle.
local THR, t0, air = 3, nil, false
local function update()
  if (param:get('SCR_USER1') or 0) < 1 or not arming:is_armed() then return update, 100 end
  local a = ahrs:get_accel():length()
  if a < 3.5 then t0 = t0 or millis() elseif a > 7 then t0 = nil end
  if t0 and (millis() - t0):toint() > 30 then
    if not air then air = true; gcs:send_text(5, 'In the air') end
    local v = ahrs:get_velocity_NED()
    local want = (v and v:z() > 1.0) and -5 or 5                         -- nose up a bit on the way up, down a bit before the landing
    local pitch, rate = math.deg(ahrs:get_pitch_rad()), math.deg(ahrs:get_gyro():y())
    local hold = (v and v:length() or 0) / 0.062 / 380                   -- throttle that keeps the wheels at the speed they have
    local u = math.max(-1, math.min(1, hold + 0.055*(want - pitch) - 0.011*rate))
    SRV_Channels:set_output_pwm_chan_timeout(THR - 1, math.floor(1500 + 500*u), 40)
    logger:write('JUMP', 'Pit,Rate,Thr', 'fff', pitch, rate, u)
  elseif air then air = false; gcs:send_text(5, 'Landed') end
  return update, 4
end
return update, 1000
