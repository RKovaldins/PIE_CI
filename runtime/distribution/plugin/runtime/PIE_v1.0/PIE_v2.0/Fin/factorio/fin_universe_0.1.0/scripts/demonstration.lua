local state = require("scripts.state")
local demonstration = {}

local function within(record, position)
  local radius = state.aperture_half_extent()
  local dx = position.x - record.position.x
  local dy = position.y - record.position.y
  return math.max(math.abs(dx), math.abs(dy)) <= radius
end

local function entity_face(entity)
  local okay, face = pcall(function()
    local entity_name = entity.type == "entity-ghost" and entity.ghost_name or entity.name
    local recipe
    local recipe_okay, read_recipe = pcall(function() return entity.get_recipe() end)
    if recipe_okay and read_recipe then recipe = read_recipe.name end
    return {
      entity_name = entity_name,
      position = {x = entity.position.x, y = entity.position.y},
      direction = entity.direction,
      recipe = recipe
    }
  end)
  return okay and face or nil
end

function demonstration.capture_player_build(event, entity)
  if not event.player_index or not entity or not entity.valid then return end
  if entity.name == "fin-aperture-terminal" then return end
  local face = entity_face(entity)
  if not face then return end
  for _, record in pairs(state.current().terminals) do
    if record.surface_index == entity.surface.index
      and record.force_name == entity.force.name
      and within(record, entity.position) then
      record.demonstration_batches = record.demonstration_batches or {}
      local key = tostring(event.player_index) .. ":" .. tostring(event.tick)
      local batch = record.demonstration_batches[key]
      if not batch then
        batch = {player_index = event.player_index, tick = event.tick, cells = {}}
        record.demonstration_batches[key] = batch
      end
      batch.cells[#batch.cells + 1] = face
    end
  end
end

-- A single gradual edit is continuity even when it is not a multi-cell demo.
function demonstration.capture_edit(event, entity, kind)
  if not entity or not entity.valid or not entity.unit_number then return end
  local face = entity_face(entity)
  if not face then return end
  for _, record in pairs(state.current().terminals) do
    if record.surface_index == entity.surface.index and record.force_name == entity.force.name
        and within(record, entity.position) then
      record.player_entities = record.player_entities or {}
      record.player_events = record.player_events or {}
      record.player_event_sequence = (record.player_event_sequence or 0) + 1
      local key = tostring(entity.unit_number)
      local previous = record.player_entities[key]
      local row = {
        sequence = record.player_event_sequence, tick = game.tick, kind = kind,
        unit_number = entity.unit_number, player_index = event.player_index,
        actor = event.player_index and "PLAYER" or "ROBOT_OR_SCRIPT", face = face,
      }
      record.player_events[#record.player_events + 1] = row
      if #record.player_events > 256 then table.remove(record.player_events, 1) end
      record.player_entities[key] = {
        player_index = previous and previous.player_index or event.player_index,
        last_editor = event.player_index, event_sequence = row.sequence,
        last_event = kind, tick = game.tick, removed = kind == "REMOVED",
      }
      record.configuration_revision = (record.configuration_revision or 0) + 1
      record.dirty = true
      state.receipt("WORLD_ENTITY_EDIT", {terminal_unit = record.unit_number, event = row})
    end
  end
end

local function close_batch(record, key, batch)
  record.demonstration_batches[key] = nil
  if #batch.cells < 2 then return end
  local min_x, min_y
  local seen, cells = {}, {}
  for _, cell in pairs(batch.cells) do
    min_x = min_x and math.min(min_x, cell.position.x) or cell.position.x
    min_y = min_y and math.min(min_y, cell.position.y) or cell.position.y
  end
  table.sort(batch.cells, function(a, b)
    local left = a.entity_name .. ":" .. a.position.x .. ":" .. a.position.y
    local right = b.entity_name .. ":" .. b.position.x .. ":" .. b.position.y
    return left < right
  end)
  for _, cell in pairs(batch.cells) do
    local cell_key = cell.entity_name .. ":" .. cell.position.x .. ":" .. cell.position.y
    if not seen[cell_key] then
      seen[cell_key] = true
      cells[#cells + 1] = {
        entity_name = cell.entity_name,
        x = cell.position.x - min_x,
        y = cell.position.y - min_y,
        direction = cell.direction,
        recipe = cell.recipe
      }
    end
  end
  if #cells < 2 then return end
  local current = state.current()
  current.demonstration_sequence = current.demonstration_sequence + 1
  local row = {
    demonstration_id = string.format("D%08d", current.demonstration_sequence),
    player_index = batch.player_index,
    captured_tick = batch.tick,
    anchor = {x = min_x, y = min_y},
    cells = cells
  }
  record.demonstrations = record.demonstrations or {}
  record.demonstrations[#record.demonstrations + 1] = row
  if #record.demonstrations > 128 then table.remove(record.demonstrations, 1) end
  state.receipt("PLAYER_BLUEPRINT_LEARNED", {
    terminal_unit = record.unit_number,
    demonstration_id = row.demonstration_id,
    player_index = row.player_index,
    cell_count = #cells,
    interpretation = "example admitted to ancestry; not promoted to universal law"
  })
end

function demonstration.flush()
  for _, record in pairs(state.current().terminals) do
    for key, batch in pairs(record.demonstration_batches or {}) do
      if batch.tick <= game.tick - 15 then close_batch(record, key, batch) end
    end
  end
end

return demonstration
