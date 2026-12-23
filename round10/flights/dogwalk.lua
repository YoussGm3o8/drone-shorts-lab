-- Walking script for a robot dog with its legs under the body. Runs inside ArduPilot Rover, based on the idea and the servo layout of
-- libraries/AP_Scripting/examples/quadruped.lua by Ashvath: Rover decides throttle and steering, this turns them into twelve servo angles.
-- What is different: dog legs (hip roll, thigh, shin) instead of sprawled ones, paws that stay planted while they push,
-- and a side step when something shoves the dog.
-- Outputs 1 to 12: hip, thigh, shin for front right, front left, back left, back right

local HX, HY, D, L1, L2 = 0.5, 0.2, 0.1, 0.4, 0.45 -- metres: hips from the middle, hip to leg, thigh, shin
local STAND = 0.60                                  -- hip height above the paw centre
local LIE = 0.42         -- hip height lying down, m
local LIFT = 0.17                                   -- how high a paw swings
local PERIOD = 0.60                                 -- seconds for one full stride
local DUTY = 0.58                                   -- share of the stride a paw is on the ground
local V_MAX, W_MAX = 1.1, 0.9                       -- m/s at full throttle, rad/s at full steering
local K_CATCH = 0.22                                -- extra step per m/s of unwanted speed
local X_SIGN = {1, 1, -1, -1}
local Y_SIGN = {-1, 1, 1, -1}
local PHASE = {0, 0.5, 0, 0.5}                      -- trot: diagonal legs together
local SERVO = {1, -1, 1,  1, 1, -1,  1, -1, 1,  1, 1, -1}

local foot, from, swinging = {}, {}, {}
for i = 1, 4 do foot[i] = {0, 0, 0}; from[i] = {0, 0}; swinging[i] = false end
local phase, vx, vy, wz, up, last = 0, 0, 0, 0, 0, nil

local function clamp(x, a, b) return math.max(a, math.min(b, x)) end
local function slew(x, to, d) return x + clamp(to - x, -d, d) end

-- paw position relative to its hip (x forward, y left, z up) to three joint angles
local function leg_ik(x, y, z, side)
    local h = math.sqrt(math.max(y * y + z * z - D * D, 0.01))
    local roll = math.atan(z, y) - math.atan(-h, side * D)
    if roll > math.pi then roll = roll - 2 * math.pi elseif roll < -math.pi then roll = roll + 2 * math.pi end
    local r = clamp(math.sqrt(x * x + h * h), 0.2, L1 + L2 - 0.004)
    local knee = -math.acos(clamp((r * r - L1 * L1 - L2 * L2) / (2 * L1 * L2), -1, 1))
    local thigh = math.atan(-x, h) + math.acos(clamp((L1 * L1 + r * r - L2 * L2) / (2 * L1 * r), -1, 1))
    return roll, thigh, knee
end

local function update()
    local now = micros():tofloat() * 1e-6
    local dt = clamp(now - (last or now), 0, 0.05)
    last = now
    local armed = arming:is_armed()
    up = slew(up, armed and 1 or 0, dt / 1.2)                                   -- lies down when disarmed, stands up when armed
    local thr = armed and vehicle:get_control_output(3) or 0
    local str = armed and vehicle:get_control_output(4) or 0
    vx = slew(vx, thr * V_MAX, 1.2 * dt)
    wz = slew(wz, -str * W_MAX, 2 * dt)                                         -- positive turns left

    -- how fast the body really moves, in its own frame
    local vel, ex, ey = ahrs:get_velocity_NED(), 0, 0
    if vel then
        local yaw = ahrs:get_yaw_rad()
        local c, s = math.cos(yaw), math.sin(yaw)
        ex = vel:x() * c + vel:y() * s - vx
        ey = -(-vel:x() * s + vel:y() * c) - vy
    end
    local roll, pitch, gyro = ahrs:get_roll_rad(), ahrs:get_pitch_rad(), ahrs:get_gyro()

    local walk = up > 0.99 and (math.abs(thr) > 0.03 or math.abs(str) > 0.05 or math.abs(ey) > 0.25 or math.abs(ex) > 0.4)
    local any = false
    for i = 1, 4 do any = any or swinging[i] end
    if walk or any then phase = (phase + dt / PERIOD) % 1 else phase = 0 end

    for i = 1, 4 do
        local hx, hy = X_SIGN[i] * HX, Y_SIGN[i] * (HY + D)
        local f, p = foot[i], (phase + PHASE[i]) % 1
        if (walk or any) and p >= DUTY and (swinging[i] or walk) then
            if not swinging[i] then swinging[i] = true; from[i][1], from[i][2] = f[1], f[2] end
            local u = (p - DUTY) / (1 - DUTY)
            -- land half a stance ahead of the hip, plus a catch step towards wherever the body is being pushed
            local half = DUTY * PERIOD * 0.5
            local tx = clamp((vx - wz * hy) * half + K_CATCH * ex, -0.3, 0.3)
            local ty = clamp((vy + wz * hx) * half + K_CATCH * ey, -0.32, 0.32)
            local e = u * u * (3 - 2 * u)
            f[1], f[2] = from[i][1] + (tx - from[i][1]) * e, from[i][2] + (ty - from[i][2]) * e
            f[3] = LIFT * math.sin(math.pi * u) ^ 1.0
        else
            swinging[i] = false
            f[3] = 0
            if walk or any then     -- planted: the paw goes back exactly as fast as the body goes forward
                f[1] = clamp(f[1] - (vx - wz * (hy + f[2])) * dt, -0.36, 0.36)
                f[2] = clamp(f[2] - (vy + wz * (hx + f[1])) * dt, -0.36, 0.36)
            end
        end
        local h = LIE + (STAND - LIE) * up * up * (3 - 2 * up)
        local z = -h + f[3]
        if up > 0.99 and not swinging[i] then z = z + 0.25 * (roll + 0.12 * gyro:x()) * hy + 0.25 * (pitch + 0.12 * gyro:y()) * hx end
        local a, b, c = leg_ik(f[1], Y_SIGN[i] * D + f[2], z, Y_SIGN[i])
        local q = {a, b, c}
        for k = 1, 3 do
            local n = (i - 1) * 3 + k
            SRV_Channels:set_output_pwm_chan_timeout(n - 1, math.floor(1500.5 + math.deg(q[k]) * SERVO[n] * 1000 / 90), 1000)
        end
    end
    return update, 5
end

param:set_and_save('ARMING_RUDDER', 0)
gcs:send_text(6, 'robot dog script running')
return update()
