-- Stops motors one after another in flight, for testing. Same method as ArduPilot's motor_failure_test.lua applet
-- (override the output with a 15 ms timeout, refresh every 10 ms), extended to 32 motors and a fixed order.
local KEY = 91
assert(param:add_table(KEY, "KILL_", 2), "kill table"); assert(param:add_param(KEY, 1, "N", 0), "kill param")
local N = Parameter(); assert(N:init("KILL_N"), "KILL_N")
local ORDER = { --ORDER-- }
local last = 0
function update()
  local n = math.min(math.floor(N:get()), #ORDER)
  for i = 1, n do SRV_Channels:set_output_pwm_chan_timeout(ORDER[i] - 1, 1000, 25) end
  if n > last then for i = last + 1, n do gcs:send_text(4, string.format("Motor %u stopped, %u left", ORDER[i], #ORDER - i)) end; last = n end
  return update, 10
end
return update()
