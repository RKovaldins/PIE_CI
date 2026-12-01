local state = require("scripts.state")
local topology = require("scripts.topology")
local law = require("scripts.law")
local catalog = require("scripts.catalog")
local protocol = {}
local deepcopy = require("util").table.deepcopy

local function positive_integer(value)
  return type(value) == "number" and value >= 1 and value % 1 == 0
end

local function validate_task(task, record)
  if type(task) ~= "table" or task.schema ~= "fin-player-assist-task-v0.1"
      or task.mode ~= "FINISH_AND_IMPROVE_PLAYER_STRUCTURES" then error("unsupported assistance task") end
  if type(task.task_id) ~= "string" or #task.task_id < 1 or #task.task_id > 128 then error("invalid task_id") end
  local terminal = state.terminal_entity(record)
  if not task.world or task.world.terminal_unit ~= record.unit_number
      or not terminal or task.world.surface ~= terminal.surface.name then error("task world mismatch") end
  local count = 0
  for _, key in ipairs({"player_indexes", "target_units"}) do
    if task[key] ~= nil and type(task[key]) ~= "table" then error("invalid " .. key) end
    for _, identity in ipairs(task[key] or {}) do
      if not positive_integer(identity) then error("invalid " .. key) end
      count = count + 1
    end
  end
  if count == 0 then error("bind player_indexes or target_units") end
  if not task.completion or type(task.completion.output_item) ~= "string" or #task.completion.output_item == 0
      or not positive_integer(task.completion.minimum_output_count)
      or not positive_integer(task.completion.observation_ticks) then error("invalid completion contract") end
  if type(task.authority) ~= "table" then error("explicit authority required") end
  for _, permission in pairs(task.authority) do
    if type(permission) ~= "boolean" then error("authority values must be boolean") end
  end
  if not positive_integer(task.max_actions) then error("invalid max_actions") end
  if task.allow_expansion ~= nil and type(task.allow_expansion) ~= "boolean" then error("invalid allow_expansion") end
  if task.status ~= nil and task.status ~= "ACTIVE" and task.status ~= "SUSPENDED" then error("invalid task status") end
  task.status = task.status or "ACTIVE"
  task.allow_expansion = task.allow_expansion == true
  return task
end

local function session_valid(value)
  return type(value) == "string" and #value == 32 and not value:find("[^a-f0-9]")
end

local function terminal_record(request)
  if type(request.terminal_unit) ~= "number" then return nil, "terminal_unit must be a number" end
  local record = state.terminal_record(request.terminal_unit)
  if not record then return nil, "unknown aperture terminal" end
  return record
end

local function apertures()
  local rows = {}
  for _, record in pairs(state.current().terminals) do
    local terminal = state.terminal_entity(record)
    if terminal then
      rows[#rows + 1] = {
        terminal_unit = record.unit_number,
        surface = terminal.surface.name,
        position = record.position,
        generation = record.generation
      }
    end
  end
  table.sort(rows, function(a, b) return a.terminal_unit < b.terminal_unit end)
  return rows
end

function protocol.dispatch(request)
  if type(request) ~= "table" or type(request.op) ~= "string" then error("invalid request schema") end
  local current = state.current()
  if request.op == "connect" then
    if not session_valid(request.session) then error("invalid session") end
    current.session = request.session
    current.sessions = current.sessions or {}
    current.sessions[request.session] = game.tick
    return {protocol = state.PROTOCOL, connected = true, session = request.session, apertures = apertures()}
  end
  if not session_valid(request.session) or not (current.sessions and current.sessions[request.session]) then error("session mismatch") end
  current.sessions[request.session] = game.tick
  if request.op == "apertures" then
    return {protocol = state.PROTOCOL, apertures = apertures(), tick = game.tick}
  end
  local record, problem = terminal_record(request)
  if not record then error(problem) end
  if request.op == "bind_task" then
    local task = validate_task(request.task, record)
    if record.task and record.task.task_id == task.task_id then
      local old, new = deepcopy(record.task), deepcopy(task)
      old.status, new.status = nil, nil
      if not law.same_configuration(old, new) then error("task identity is immutable; use successor with parent_task_id") end
      if record.task_owner == request.session and record.task.status == task.status then
        return {protocol = state.PROTOCOL, task = record.task, tick = game.tick}
      end
    end
    if record.task_owner and record.task_owner ~= request.session and record.task and record.task.status == "ACTIVE" then
      error("task owned by another bridge; suspend it before takeover")
    end
    if record.task and record.task.task_id ~= task.task_id and task.parent_task_id ~= record.task.task_id then
      error("replacement task must retain parent_task_id")
    end
    if next(record.pending or {}) or record.active_operation then error("return pending world operation before rebinding") end
    record.task = task
    record.task_owner = request.session
    record.task_actions = record.task_actions or {}
    record.task_actions[task.task_id] = record.task_actions[task.task_id] or 0
    return {protocol = state.PROTOCOL, task = record.task, tick = game.tick}
  end
  if request.op == "task_status" then
    return {protocol = state.PROTOCOL, task = record.task, tick = game.tick,
      actions = record.task and (record.task_actions or {})[record.task.task_id] or 0}
  end
  if request.op == "operation" or request.op == "operation_status" then
    local result
    if request.op == "operation" then result, problem = law.execute_operation(record, request)
    else result, problem = law.operation_status(record, request) end
    if not result then error(problem or "native operation refused") end
    return result
  end
  if request.op == "suspend_task" then
    if not record.task or record.task.task_id ~= request.task_id then error("unknown task") end
    if record.task_owner ~= request.session then error("task owned by another bridge") end
    record.task.status = "SUSPENDED"
    return {protocol = state.PROTOCOL, task = record.task, tick = game.tick}
  end
  if request.op == "observe" then
    local result
    result, problem = topology.observe(record)
    if not result then error(problem) end
    result.task = record.task
    return result
  end
  if request.op == "observe_frame" then
    local result
    result, problem = topology.observe_frame(record, request)
    if not result then error(problem) end
    return result
  end
  if request.op == "cat" then
    local result
    result, problem = law.cat(record)
    if not result then error(problem) end
    return result
  end
  if request.op == "catalog" then
    local result
    result, problem = catalog.snapshot(record, request)
    if not result then error(problem) end
    return result
  end
  if request.op == "catalog_state" then
    local result
    result, problem = catalog.dynamic_state(record)
    if not result then error(problem) end
    return result
  end
  if request.op == "propose" then
    local result
    result, problem = law.ferment_close(record, request)
    if not result then error(problem) end
    return result
  end
  if request.op == "blueprint" then
    local result
    result, problem = law.project_blueprint(record, request)
    if not result then error(problem) end
    return result
  end
  if request.op == "deconstruct" then
    local result
    result, problem = law.deconstruct(record, request)
    if not result then error(problem) end
    return result
  end
  if request.op == "research" then
    local result
    result, problem = law.start_research(record, request)
    if not result then error(problem) end
    return result
  end
  error("unknown operation")
end

commands.add_command("fin-sync", "Fin RCON response boundary.", function(command)
  if not command.player_index then rcon.print("SYNC") end
end)

commands.add_command("fin-universe", "Fin carrier RPC; RCON only.", function(command)
  if command.player_index then return end
  local okay, result = pcall(function()
    if not command.parameter or #command.parameter > 32768 then error("invalid request size") end
    return protocol.dispatch(helpers.json_to_table(command.parameter))
  end)
  rcon.print(helpers.table_to_json(okay and result or {protocol = state.PROTOCOL, error = tostring(result)}))
end)

remote.add_interface("fin_universe", {
  protocol = function() return state.PROTOCOL end,
  apertures = apertures,
  observe = function(unit_number)
    local record = state.terminal_record(unit_number)
    if not record then return {error = "unknown aperture terminal"} end
    local result, problem = topology.observe(record)
    return result or {error = problem}
  end,
  cat = function(unit_number)
    local record = state.terminal_record(unit_number)
    if not record then return {error = "unknown aperture terminal"} end
    local result, problem = law.cat(record)
    return result or {error = problem}
  end,
  catalog = function(request)
    local record = request and state.terminal_record(request.terminal_unit)
    if not record then return {error = "unknown aperture terminal"} end
    local result, problem = catalog.snapshot(record, request)
    return result or {error = problem}
  end,
  propose = function(request)
    local record = request and state.terminal_record(request.terminal_unit)
    if not record then return {error = "unknown aperture terminal"} end
    local result, problem = law.ferment_close(record, request)
    return result or {error = problem}
  end,
  blueprint = function(request)
    local record = request and state.terminal_record(request.terminal_unit)
    if not record then return {error = "unknown aperture terminal"} end
    local result, problem = law.project_blueprint(record, request)
    return result or {error = problem}
  end,
  deconstruct = function(request)
    local record = request and state.terminal_record(request.terminal_unit)
    if not record then return {error = "unknown aperture terminal"} end
    local result, problem = law.deconstruct(record, request)
    return result or {error = problem}
  end,
  research = function(request)
    local record = request and state.terminal_record(request.terminal_unit)
    if not record then return {error = "unknown aperture terminal"} end
    local result, problem = law.start_research(record, request)
    return result or {error = problem}
  end,
  set_fermenting = function(unit_number, enabled)
    local record = state.terminal_record(unit_number)
    if not record then return {error = "unknown aperture terminal"} end
    record.fermenting = enabled == true
    return {terminal_unit = unit_number, fermenting = record.fermenting}
  end
})

return protocol
