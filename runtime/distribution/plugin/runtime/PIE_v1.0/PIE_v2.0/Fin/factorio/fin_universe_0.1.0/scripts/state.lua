local state = {}

state.PROTOCOL = "fin-factorio-v0.1"
state.SCHEMA = 4
state.BOOTSTRAP_STOCK_VERSION = 2
state.RUNTIME_TUNING_VERSION = 4

function state.aperture_half_extent()
  -- Existing saves retain their old runtime-global value when a prototype
  -- default changes. Fin 0.4.4+ makes 128 the minimum effective half-extent;
  -- the setting can still enlarge the square up to 512.
  return math.max(128, settings.global["fin-aperture-radius"].value)
end

local function root()
  storage.fin_universe = storage.fin_universe or {
    schema = state.SCHEMA,
    session = nil,
    sessions = {},
    terminals = {},
    receipt_sequence = 0,
    demonstration_sequence = 0,
    next_structure = 1
  }
  return storage.fin_universe
end

function state.init()
  local current = root()
  current.schema = state.SCHEMA
  current.terminals = current.terminals or {}
  current.sessions = current.sessions or {}
  current.receipt_sequence = current.receipt_sequence or 0
  current.demonstration_sequence = current.demonstration_sequence or 0
  current.next_structure = current.next_structure or 1
  current.runtime_tuning_version = current.runtime_tuning_version or 0
  if current.runtime_tuning_version < state.RUNTIME_TUNING_VERSION then
    settings.global["fin-aperture-radius"].value = 128
    settings.global["fin-blueprint-preview-ticks"].value = 120
    settings.global["fin-close-budget"].value = 600
    settings.global["fin-experiment-horizon"].value = 3
    current.runtime_tuning_version = state.RUNTIME_TUNING_VERSION
  end
end

function state.current()
  return root()
end

function state.terminal_key(unit_number)
  return tostring(unit_number)
end

function state.register_terminal(entity)
  if not entity or not entity.valid or entity.name ~= "fin-aperture-terminal" then return nil end
  local current = root()
  local key = state.terminal_key(entity.unit_number)
  local record = current.terminals[key]
  if not record then
    record = {
      unit_number = entity.unit_number,
      surface_index = entity.surface.index,
      position = {x = entity.position.x, y = entity.position.y},
      force_name = entity.force.name,
      generation = 0,
      scan_count = 0,
      topology_digest = "",
      components = {},
      last_events = {},
      fermenting = false,
      ferment_sequence = 0,
      experiment_sequence = 0,
      chance_state = entity.unit_number,
      last_ferment = nil,
      pending = {},
      deconstruction_pending = {},
      authored_units = {},
      demonstration_batches = {},
      demonstrations = {},
      bootstrap_stock_version = 0,
      dirty = true
    }
    current.terminals[key] = record
    state.receipt("APERTURE_OPEN", {terminal_unit = entity.unit_number, surface_index = entity.surface.index})
  else
    record.position = {x = entity.position.x, y = entity.position.y}
    record.surface_index = entity.surface.index
    record.force_name = entity.force.name
    record.demonstration_batches = record.demonstration_batches or {}
    record.demonstrations = record.demonstrations or {}
    record.deconstruction_pending = record.deconstruction_pending or {}
    record.authored_units = record.authored_units or {}
    record.experiment_sequence = record.experiment_sequence or 0
    record.dirty = true
  end
  return record
end

local FIELD_STOCK = {
  {name = "transport-belt", count = 200},
  {name = "inserter", count = 40},
  {name = "wooden-chest", count = 30},
  {name = "small-electric-pole", count = 40},
  {name = "burner-mining-drill", count = 8},
  {name = "electric-mining-drill", count = 8},
  {name = "stone-furnace", count = 12},
  {name = "assembling-machine-1", count = 8},
  {name = "solar-panel", count = 24},
  {name = "accumulator", count = 8}
}

local METABOLIC_MIGRATION_STOCK = {
  {name = "burner-mining-drill", count = 8},
  {name = "electric-mining-drill", count = 8},
  {name = "stone-furnace", count = 12},
  {name = "assembling-machine-1", count = 8},
  {name = "solar-panel", count = 24},
  {name = "accumulator", count = 8},
  {name = "small-electric-pole", count = 10}
}

function state.planning_force(owner_force)
  if not owner_force then return nil end
  local name = "fin-planning-" .. owner_force.index
  local planning = game.forces[name] or game.create_force(name)
  owner_force.set_friend(planning, true)
  planning.set_friend(owner_force, true)
  owner_force.set_cease_fire(planning, true)
  planning.set_cease_fire(owner_force, true)
  return planning
end

function state.ensure_carrier_field(record)
  local terminal = state.terminal_entity(record)
  if not terminal then return nil, "aperture terminal no longer exists" end
  local surface = terminal.surface
  local function recover(name, saved_unit)
    if saved_unit then
      for _, entity in pairs(surface.find_entities_filtered{name = name}) do
        if entity.valid and entity.unit_number == saved_unit then return entity end
      end
    end
  end
  local field = recover("fin-carrier-field", record.field_unit)
  if not field then
    local position = surface.find_non_colliding_position("fin-carrier-field", {record.position.x + 6, record.position.y}, 12, 0.5)
    if not position then return nil, "no space for carrier field" end
    field = surface.create_entity{name = "fin-carrier-field", position = position, force = terminal.force, raise_built = true}
    if not field then return nil, "carrier field creation failed" end
    record.field_unit = field.unit_number
  end
  field.energy = 100000000

  local reservoir = recover("fin-carrier-reservoir", record.reservoir_unit)
  if not reservoir then
    local position = surface.find_non_colliding_position("fin-carrier-reservoir", {field.position.x + 3, field.position.y}, 8, 0.5)
    if not position then return nil, "no space for carrier reservoir" end
    reservoir = surface.create_entity{name = "fin-carrier-reservoir", position = position, force = terminal.force, raise_built = true}
    if not reservoir then return nil, "carrier reservoir creation failed" end
    record.reservoir_unit = reservoir.unit_number
    local inventory = reservoir.get_inventory(defines.inventory.chest)
    for _, stack in pairs(FIELD_STOCK) do inventory.insert(stack) end
    record.bootstrap_stock_version = state.BOOTSTRAP_STOCK_VERSION
  elseif (record.bootstrap_stock_version or 0) < state.BOOTSTRAP_STOCK_VERSION then
    -- Versioned one-time migration.  This supplies the missing initial alphabet
    -- to existing worlds without refilling consumed matter on every load.
    local inventory = reservoir.get_inventory(defines.inventory.chest)
    for _, stack in pairs(METABOLIC_MIGRATION_STOCK) do inventory.insert(stack) end
    record.bootstrap_stock_version = state.BOOTSTRAP_STOCK_VERSION
    state.receipt("BOOTSTRAP_ALPHABET_MIGRATED", {
      terminal_unit = record.unit_number,
      stock_version = state.BOOTSTRAP_STOCK_VERSION,
      classes = {"mining", "smelting", "assembly", "power"}
    })
  end

  local recovery = recover("fin-carrier-recovery", record.recovery_unit)
  if not recovery then
    local position = surface.find_non_colliding_position("fin-carrier-recovery", {field.position.x + 3, field.position.y + 2}, 8, 0.5)
    if not position then return nil, "no space for carrier recovery" end
    recovery = surface.create_entity{name = "fin-carrier-recovery", position = position, force = terminal.force, raise_built = true}
    if not recovery then return nil, "carrier recovery creation failed" end
    record.recovery_unit = recovery.unit_number
  end

  local robots = field.get_inventory(defines.inventory.roboport_robot)
  if robots and robots.get_item_count("construction-robot") < 20 then
    robots.insert{name = "construction-robot", count = 20 - robots.get_item_count("construction-robot")}
  end
  return {field = field, reservoir = reservoir, recovery = recovery}
end

function state.seed_reservoir(entity)
  if not entity or not entity.valid then return 0 end
  local inventory = entity.get_inventory(defines.inventory.chest)
  if not inventory or not inventory.valid or not inventory.is_empty() then return 0 end
  local inserted = 0
  for _, stack in pairs({
    {name = "transport-belt", count = 48},
    {name = "inserter", count = 12},
    {name = "wooden-chest", count = 8},
    {name = "small-electric-pole", count = 8}
  }) do
    inserted = inserted + inventory.insert(stack)
  end
  return inserted
end

function state.remove_terminal(unit_number)
  local current = root()
  local key = state.terminal_key(unit_number)
  if current.terminals[key] then
    current.terminals[key] = nil
    state.receipt("APERTURE_CLOSE", {terminal_unit = unit_number})
  end
end

function state.terminal_record(unit_number)
  return root().terminals[state.terminal_key(unit_number)]
end

function state.terminal_entity(record)
  if not record then return nil end
  local surface = game.surfaces[record.surface_index]
  if not surface then return nil end
  local entities = surface.find_entities_filtered{
    name = "fin-aperture-terminal",
    position = record.position,
    radius = 0.2,
    force = record.force_name
  }
  for _, entity in pairs(entities) do
    if entity.valid and entity.unit_number == record.unit_number then return entity end
  end
  return nil
end

function state.allocate_structure_id()
  local current = root()
  local id = string.format("S%08d", current.next_structure)
  current.next_structure = current.next_structure + 1
  return id
end

function state.receipt(kind, payload)
  local current = root()
  current.receipt_sequence = current.receipt_sequence + 1
  local row = {
    protocol = state.PROTOCOL,
    sequence = current.receipt_sequence,
    previous_sequence = current.receipt_sequence - 1,
    tick = game and game.tick or 0,
    kind = kind,
    payload = payload or {}
  }
  if game then
    helpers.write_file("fin-universe/receipts.jsonl", helpers.table_to_json(row) .. "\n", true)
  end
  return row
end

function state.mark_nearby_dirty(entity)
  if not entity or not entity.valid then return end
  local radius = state.aperture_half_extent()
  for _, record in pairs(root().terminals) do
    if record.surface_index == entity.surface.index then
      local dx = record.position.x - entity.position.x
      local dy = record.position.y - entity.position.y
      if math.max(math.abs(dx), math.abs(dy)) <= radius then record.dirty = true end
    end
  end
end

return state
