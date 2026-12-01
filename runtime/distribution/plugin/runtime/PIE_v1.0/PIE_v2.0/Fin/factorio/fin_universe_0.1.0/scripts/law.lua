local state = require("scripts.state")
local topology = require("scripts.topology")
local catalog = require("scripts.catalog")
local law = {}
local deepcopy = require("util").table.deepcopy

local PLACEABLE = {
  ["transport-belt"] = "transport-belt",
  ["underground-belt"] = "underground-belt",
  ["splitter"] = "splitter",
  ["inserter"] = "inserter",
  ["long-handed-inserter"] = "long-handed-inserter",
  ["fast-inserter"] = "fast-inserter",
  ["burner-inserter"] = "burner-inserter",
  ["wooden-chest"] = "wooden-chest",
  ["iron-chest"] = "iron-chest",
  ["steel-chest"] = "steel-chest",
  ["small-electric-pole"] = "small-electric-pole",
  ["medium-electric-pole"] = "medium-electric-pole",
  ["big-electric-pole"] = "big-electric-pole",
  ["pipe"] = "pipe",
  ["pipe-to-ground"] = "pipe-to-ground",
  ["assembling-machine-1"] = "assembling-machine-1",
  ["assembling-machine-2"] = "assembling-machine-2",
  ["stone-furnace"] = "stone-furnace",
  ["steel-furnace"] = "steel-furnace",
  ["electric-mining-drill"] = "electric-mining-drill",
  ["burner-mining-drill"] = "burner-mining-drill",
  ["lab"] = "lab"
}

local ROTATABLE = {
  ["transport-belt"] = true,
  ["underground-belt"] = true,
  ["splitter"] = true,
  ["inserter"] = true,
  ["assembling-machine"] = true,
  ["furnace"] = true,
  ["mining-drill"] = true,
  ["pipe-to-ground"] = true
}

local DIRECTIONS = {
  defines.direction.north,
  defines.direction.east,
  defines.direction.south,
  defines.direction.west
}

local BLUEPRINTS = {
  {
    name = "belt-line",
    cells = {
      {name = "transport-belt", x = 0, y = 0, direction = defines.direction.east},
      {name = "transport-belt", x = 1, y = 0, direction = defines.direction.east},
      {name = "transport-belt", x = 2, y = 0, direction = defines.direction.east},
      {name = "transport-belt", x = 3, y = 0, direction = defines.direction.east},
      {name = "transport-belt", x = 4, y = 0, direction = defines.direction.east}
    }
  },
  {
    name = "transfer-cell",
    cells = {
      {name = "wooden-chest", x = 0, y = 0, direction = defines.direction.north},
      {name = "inserter", x = 1, y = 0, direction = defines.direction.east},
      {name = "transport-belt", x = 2, y = 0, direction = defines.direction.east},
      {name = "transport-belt", x = 3, y = 0, direction = defines.direction.east}
    }
  }
}

local function finite(value)
  return type(value) == "number" and value == value and value > -1e9 and value < 1e9
end

local function within(record, position)
  if not position or not finite(position.x) or not finite(position.y) then return false end
  local radius = state.aperture_half_extent()
  local dx = position.x - record.position.x
  local dy = position.y - record.position.y
  return math.max(math.abs(dx), math.abs(dy)) <= radius
end

local function position_key(position)
  return string.format("%.3f:%.3f", position.x, position.y)
end

local function add_action(actions, seen, action, limit)
  if #actions >= limit or seen[action.action_id] then return end
  seen[action.action_id] = true
  actions[#actions + 1] = action
end

local function inventory_counts(inventory)
  local result = {}
  if not inventory or not inventory.valid then return result end
  -- Enumerating prototype names is slower than serializing get_contents(), but
  -- it is stable across Factorio's quality-aware inventory return shapes.
  for item_name in pairs(prototypes.item) do
    local count = inventory.get_item_count(item_name)
    if count > 0 then result[item_name] = count end
  end
  return result
end

local function frontier_positions(record, entity_index)
  local positions = {}
  local seen = {}
  local function add(origin, distance)
    local candidates = {
      {x = origin.x, y = origin.y - distance},
      {x = origin.x + distance, y = origin.y},
      {x = origin.x, y = origin.y + distance},
      {x = origin.x - distance, y = origin.y}
    }
    for _, position in pairs(candidates) do
      local key = position_key(position)
      if not seen[key] and within(record, position) then
        seen[key] = true
        positions[#positions + 1] = position
      end
    end
  end
  add(record.position, 2)
  for _, component in pairs(record.components or {}) do
    for _, unit in pairs(component.member_units or {}) do
      local entity = entity_index[unit]
      if entity then add(entity.position, 1) end
      if #positions >= 512 then return positions end
    end
  end
  table.sort(positions, function(a, b) return position_key(a) < position_key(b) end)
  return positions
end

local function blueprint_action(record, terminal, template, anchor)
  local cells = {}
  for _, source in pairs(template.cells) do
    local position = {x = anchor.x + source.x, y = anchor.y + source.y}
    local specification = {name = source.name, position = position, direction = source.direction, force = terminal.force}
    if not within(record, position) or not terminal.surface.can_place_entity(specification) then return nil end
    local item_name = catalog.item_for_entity(source.name)
    if not item_name then return nil end
    cells[#cells + 1] = {
      entity_name = source.name,
      position = position,
      direction = source.direction,
      item_name = item_name
    }
  end
  return {
    action_id = string.format("g%d:blueprint:%s:%s", record.generation, template.name, position_key(anchor)),
    kind = "BLUEPRINT",
    blueprint_name = template.name,
    cells = cells
  }
end

function law.cat(record)
  local scanned, problem = topology.scan(record, true)
  if not scanned then return nil, problem end
  local terminal = state.terminal_entity(scanned)
  if not terminal then return nil, "aperture terminal no longer exists" end
  local limit = settings.global["fin-cat-limit"].value
  local actions, seen = {}, {}
  local entity_index = topology.entity_index(scanned)

  add_action(actions, seen, {
    action_id = string.format("g%d:yield", scanned.generation),
    kind = "YIELD"
  }, limit)

  if next(scanned.pending or {}) ~= nil then
    return {
      protocol = state.PROTOCOL,
      law = {cat = 3, ferment = 7, hidden_return = 11},
      terminal_unit = scanned.unit_number,
      generation = scanned.generation,
      tick = game.tick,
      actions = actions,
      truncated = false,
      pending = true,
      authority = "materialization is pending; no new structure may enter this aperture"
    }
  end

  local anchors = frontier_positions(scanned, entity_index)
  for index = 1, math.min(12, #anchors) do
    for _, template in pairs(BLUEPRINTS) do
      local action = blueprint_action(scanned, terminal, template, anchors[index])
      if action then add_action(actions, seen, action, limit) end
    end
  end

  for _, component in pairs(scanned.components or {}) do
    for _, unit in pairs(component.member_units or {}) do
      local entity = entity_index[unit]
      if entity and ROTATABLE[entity.type] then
        for _, direction in pairs(DIRECTIONS) do
          if direction ~= entity.direction then
            add_action(actions, seen, {
              action_id = string.format("g%d:rotate:%d:%d", scanned.generation, unit, direction),
              kind = "ROTATE",
              unit_number = unit,
              direction = direction
            }, limit)
          end
        end
      end
    end
  end

  local inventory = terminal.get_inventory(defines.inventory.chest)
  local contents = inventory_counts(inventory)
  local item_names = {}
  for item_name, count in pairs(contents) do
    local item = count > 0 and prototypes.item[item_name]
    if item and item.place_result then item_names[#item_names + 1] = item_name end
  end
  table.sort(item_names)
  local surface = terminal.surface
  for _, position in pairs(frontier_positions(scanned, entity_index)) do
    for _, item_name in pairs(item_names) do
      local item = prototypes.item[item_name]
      local entity_name = item and item.place_result and item.place_result.name
      for _, direction in pairs(DIRECTIONS) do
        local specification = {
          name = entity_name,
          position = position,
          direction = direction,
          force = terminal.force
        }
        if surface.can_place_entity(specification) then
          add_action(actions, seen, {
            action_id = string.format("g%d:place:%s:%s:%d", scanned.generation, item_name, position_key(position), direction),
            kind = "PLACE",
            item_name = item_name,
            entity_name = entity_name,
            position = {x = position.x, y = position.y},
            direction = direction
          }, limit)
        end
      end
    end
  end

  table.sort(actions, function(a, b) return a.action_id < b.action_id end)
  return {
    protocol = state.PROTOCOL,
    law = {cat = 3, ferment = 7, hidden_return = 11},
    terminal_unit = scanned.unit_number,
    generation = scanned.generation,
    tick = game.tick,
    actions = actions,
    truncated = #actions >= limit,
    authority = "select one action_id only; this surface is generated by the carrier"
  }
end

local function find_action(cat, action_id)
  for _, action in pairs(cat.actions) do
    if action.action_id == action_id then return action end
  end
  return nil
end

local function execute_place(record, terminal, action)
  local inventory = terminal.get_inventory(defines.inventory.chest)
  if not inventory or inventory.get_item_count(action.item_name) < 1 then return nil, "reservoir item unavailable" end
  local specification = {
    name = action.entity_name,
    position = action.position,
    direction = action.direction,
    force = terminal.force,
    raise_built = true
  }
  if not within(record, action.position) or not terminal.surface.can_place_entity(specification) then
    return nil, "place face no longer legal"
  end
  if inventory.remove{name = action.item_name, count = 1} ~= 1 then return nil, "reservoir debit failed" end
  local entity = terminal.surface.create_entity(specification)
  if not entity or not entity.valid then
    inventory.insert{name = action.item_name, count = 1}
    return nil, "entity creation failed"
  end
  local rollback = function()
    if entity.valid then entity.destroy{raise_destroy = true} end
    if terminal.valid then inventory.insert{name = action.item_name, count = 1} end
  end
  return {
    entity = entity,
    rollback = rollback,
    audit = function()
      return entity.valid and entity.name == action.entity_name and within(record, entity.position)
    end,
    effect = {kind = "PLACE", unit_number = entity.unit_number, entity_name = entity.name, position = entity.position}
  }
end

local function execute_rotate(record, action)
  local entity = topology.entity_by_unit(record, action.unit_number)
  if not entity or not entity.valid or not ROTATABLE[entity.type] then return nil, "rotate target unavailable" end
  local before = entity.direction
  entity.direction = action.direction
  local rollback = function() if entity.valid then entity.direction = before end end
  return {
    entity = entity,
    rollback = rollback,
    audit = function() return entity.valid and entity.direction == action.direction end,
    effect = {kind = "ROTATE", unit_number = entity.unit_number, before = before, after = action.direction}
  }
end

local function execute_blueprint(record, terminal, action, proposal_id)
  if next(record.pending or {}) ~= nil then return nil, "an earlier structure is still materializing" end
  local field, problem = state.ensure_carrier_field(record)
  if not field then return nil, problem end
  local planning_force = state.planning_force(terminal.force)
  if not planning_force then return nil, "planning force unavailable" end
  local ghosts = {}
  local projected_cells = {}
  local ancestor_units = {}
  local ancestor_count = 0
  for unit_number in pairs(topology.entity_index(record)) do
    ancestor_units[tostring(unit_number)] = true
    ancestor_count = ancestor_count + 1
  end
  local structure_count_before = 0
  for _ in pairs(record.components or {}) do structure_count_before = structure_count_before + 1 end
  for _, cell in pairs(action.cells or {}) do
    local specification = {
      name = "entity-ghost",
      inner_name = cell.entity_name,
      position = cell.position,
      direction = cell.direction,
      force = planning_force,
      expires = false,
      raise_built = true
    }
    if not within(record, cell.position) or not terminal.surface.can_place_entity{
      name = cell.entity_name, position = cell.position, direction = cell.direction, force = terminal.force
    } then
      for _, ghost in pairs(ghosts) do if ghost.valid then ghost.destroy{raise_destroy = true} end end
      return nil, "blueprint face no longer legal"
    end
    local ghost = terminal.surface.create_entity(specification)
    if not ghost then
      for _, made in pairs(ghosts) do if made.valid then made.destroy{raise_destroy = true} end end
      return nil, "ghost projection failed"
    end
    ghosts[#ghosts + 1] = ghost
    -- Factorio canonicalizes entity centers according to each prototype's tile
    -- geometry (for example an integer request can become x+.5/y+.5). The
    -- materialization audit must therefore follow the position that the engine
    -- actually seated, not the observer's pre-projection coordinate.
    projected_cells[#projected_cells + 1] = {
      entity_name = cell.entity_name,
      item_name = cell.item_name,
      position = {x = ghost.position.x, y = ghost.position.y},
      direction = ghost.direction,
      recipe = cell.recipe
    }
  end
  -- The observer exports the provider and recovery/storage chests as one
  -- recoverable reservoir, and construction robots can draw from both faces
  -- of that logistic network.  The world gate must audit that same object;
  -- checking only the provider made recovered matter visible to Lane B but
  -- falsely absent in Lane A.
  local supply_inventories = {}
  for _, chest in pairs({field.reservoir, field.recovery}) do
    local inventory = chest and chest.valid and chest.get_inventory(defines.inventory.chest) or nil
    if inventory and inventory.valid then supply_inventories[#supply_inventories + 1] = inventory end
  end
  local requirements, unavailable = {}, {}
  for _, cell in pairs(projected_cells) do requirements[cell.item_name] = (requirements[cell.item_name] or 0) + 1 end
  for item_name, count in pairs(requirements) do
    local present = 0
    for _, inventory in pairs(supply_inventories) do
      present = present + inventory.get_item_count(item_name)
    end
    if present < count then unavailable[#unavailable + 1] = {name = item_name, required = count, available = present} end
  end
  table.sort(unavailable, function(a, b) return a.name < b.name end)
  local preview_until = game.tick + settings.global["fin-blueprint-preview-ticks"].value
  record.pending = record.pending or {}
  record.pending[proposal_id] = {
    proposal_id = proposal_id,
    blueprint_name = action.blueprint_name,
    action_id = action.action_id,
    opened_tick = game.tick,
    phase = "PREVIEW",
    preview_force_name = planning_force.name,
    preview_until_tick = preview_until,
    deadline_tick = preview_until + settings.global["fin-close-budget"].value,
    material_requirements = requirements,
    unavailable_materials = unavailable,
    ancestor_units = ancestor_units,
    ancestor_count = ancestor_count,
    structure_count_before = structure_count_before,
    growth_intent = action.growth_intent,
    cells = projected_cells
  }
  state.receipt("FERMENT_OPEN", {
    terminal_unit = record.unit_number,
    proposal_id = proposal_id,
    blueprint_name = action.blueprint_name,
    ghost_count = #ghosts,
    phase = "PREVIEW",
    preview_until_tick = preview_until,
    unavailable_materials = unavailable
  })
  return {
    pending = true,
    effect = {
      kind = "BLUEPRINT", blueprint_name = action.blueprint_name,
      ghosts = #ghosts, projected_cells = projected_cells,
      phase = "PREVIEW", preview_until_tick = preview_until,
      unavailable_materials = unavailable
    }
  }
end

local function release_preview(record, terminal, pending)
  local preview_force = game.forces[pending.preview_force_name or ""]
  local next_cells = {}
  for _, cell in pairs(pending.cells) do
    if preview_force then
      for _, ghost in pairs(terminal.surface.find_entities_filtered{
        type = "entity-ghost", position = cell.position, radius = 0.2, force = preview_force
      }) do
        if ghost.valid then ghost.destroy{raise_destroy = true} end
      end
    end
    local ghost = terminal.surface.create_entity{
      name = "entity-ghost", inner_name = cell.entity_name,
      position = cell.position, direction = cell.direction,
      force = terminal.force, expires = false, raise_built = true
    }
    if not ghost then return nil, "materialization ghost projection failed" end
    next_cells[#next_cells + 1] = {
      entity_name = cell.entity_name, item_name = cell.item_name,
      position = {x = ghost.position.x, y = ghost.position.y},
      direction = ghost.direction, recipe = cell.recipe
    }
  end
  pending.cells = next_cells
  pending.phase = "MATERIALIZING"
  pending.released_tick = game.tick
  state.receipt("FERMENT_RELEASE", {
    terminal_unit = record.unit_number, proposal_id = pending.proposal_id,
    blueprint_name = pending.blueprint_name, ghost_count = #next_cells,
    preview_duration = game.tick - pending.opened_tick
  })
  return true
end

local function built_cell(terminal, cell)
  local entities = terminal.surface.find_entities_filtered{
    name = cell.entity_name, position = cell.position, radius = 0.2, force = terminal.force
  }
  local entity = entities[1]
  if not entity then return nil end
  if cell.recipe then
    local okay = pcall(function() entity.set_recipe(cell.recipe) end)
    if not okay then return nil end
    local recipe = entity.get_recipe()
    if not recipe or recipe.name ~= cell.recipe then return nil end
  end
  return entity
end

local function connected_close(record, candidate_entities, pending)
  topology.scan(record, true)
  local containing
  for _, component in pairs(record.components or {}) do
    local carries_all = true
    for _, entity in pairs(candidate_entities) do
      if not component.member_set[tostring(entity.unit_number)] then carries_all = false break end
    end
    if carries_all then containing = component break end
  end
  if not containing then return false, "candidate cells did not form one interaction component" end
  if (pending.ancestor_count or 0) > 0 then
    local attached = false
    for unit in pairs(pending.ancestor_units or {}) do
      if containing.member_set[unit] then attached = true break end
    end
    if not attached then return false, "candidate did not attach to the existing factory" end
  end
  local structures_after = 0
  for _ in pairs(record.components or {}) do structures_after = structures_after + 1 end
  if pending.growth_intent == "CONNECT_COMPONENTS"
    and (pending.structure_count_before or 0) > 1
    and structures_after >= pending.structure_count_before then
    return false, "bridge work did not reduce disconnected structure count"
  end
  if structures_after > math.max(1, pending.structure_count_before or 0) then
    return false, "candidate increased disconnected structure count"
  end
  return true
end

local function clear_proposal_ghosts(terminal, pending)
  local cleared = 0
  for _, cell in pairs(pending.cells or {}) do
    for _, force in pairs({terminal.force, game.forces[pending.preview_force_name or ""]}) do
      if force then
        for _, ghost in pairs(terminal.surface.find_entities_filtered{
          type = "entity-ghost", position = cell.position, radius = 0.2, force = force
        }) do
          if ghost.valid then
            ghost.destroy{raise_destroy = true}
            cleared = cleared + 1
          end
        end
      end
    end
  end
  return cleared
end

local function refresh_experiment_horizon(record)
  local horizon = settings.global["fin-experiment-horizon"].value
  local sequence = record.experiment_sequence or 0
  for _, ownership in pairs(record.authored_units or {}) do
    local experiment_index = ownership.experiment_index
    if experiment_index then
      ownership.evaluation_after_experiment = experiment_index + horizon
      ownership.evaluation_state = sequence >= ownership.evaluation_after_experiment
        and "READY_FOR_REVIEW" or "OBSERVING"
    else
      -- Work created before the cohort law has no time-separated witness.  It
      -- is protected rather than retroactively pretending that it was tested.
      ownership.evaluation_state = ownership.evaluation_state or "LEGACY_PROTECTED"
    end
  end
end

local function seat_experiment(record, pending, candidate_entities, built, expected, outcome, connected, connection_problem)
  record.experiment_sequence = (record.experiment_sequence or 0) + 1
  local experiment_index = record.experiment_sequence
  local built_units = {}
  record.authored_units = record.authored_units or {}
  for _, entity in pairs(candidate_entities) do
    built_units[#built_units + 1] = entity.unit_number
    record.authored_units[tostring(entity.unit_number)] = {
      proposal_id = pending.proposal_id,
      blueprint_name = pending.blueprint_name,
      seated_tick = game.tick,
      experiment_index = experiment_index,
      evaluation_state = "OBSERVING",
      construction_outcome = outcome,
      structurally_connected_at_seat = connected,
      structural_residue = connection_problem
    }
  end
  table.sort(built_units)
  refresh_experiment_horizon(record)
  record.pending[pending.proposal_id] = nil
  record.dirty = true
  topology.scan(record, true)
  state.receipt("CLOSE_EXPERIMENT_SEAT", {
    terminal_unit = record.unit_number, proposal_id = pending.proposal_id,
    selected_action_id = pending.action_id, blueprint_name = pending.blueprint_name,
    resulting_generation = record.generation, built = built, expected = expected,
    built_units = built_units, experiment_index = experiment_index,
    evaluation_after_experiment = experiment_index + settings.global["fin-experiment-horizon"].value,
    construction_outcome = outcome, structurally_connected = connected,
    structural_residue = connection_problem,
    reason = "materialized work retained for time-separated experimental evaluation"
  })
  record.last_ferment = {
    decision = "SEATED", action = "BLUEPRINT", blueprint_name = pending.blueprint_name,
    proposal_id = pending.proposal_id, built_units = built_units, tick = game.tick,
    experiment_index = experiment_index, evaluation_state = "OBSERVING",
    construction_outcome = outcome, structurally_connected = connected,
    structural_residue = connection_problem
  }
end

function law.audit_pending(record)
  local terminal = state.terminal_entity(record)
  if not terminal then return end
  for proposal_id, pending in pairs(record.pending or {}) do
    local phase = pending.phase or "MATERIALIZING"
    if phase == "PREVIEW" and game.tick >= (pending.preview_until_tick or game.tick) then
      if #(pending.unavailable_materials or {}) > 0 then
        pending.phase = "MATERIALIZATION_FAILED"
        pending.deadline_tick = game.tick
        pending.release_problem = "required construction material unavailable after visible preview"
      else
        local released, release_problem = release_preview(record, terminal, pending)
        if not released then
          pending.phase = "MATERIALIZATION_FAILED"
          pending.deadline_tick = game.tick
          pending.release_problem = release_problem
        end
      end
      phase = pending.phase
    end
    local built = 0
    local candidate_entities = {}
    if phase ~= "PREVIEW" then
      for _, cell in pairs(pending.cells) do
        local entity = built_cell(terminal, cell)
        if entity then
          built = built + 1
          candidate_entities[#candidate_entities + 1] = entity
        end
      end
    end
    local connected = false
    local connection_problem
    if phase ~= "PREVIEW" and built == #pending.cells then
      connected, connection_problem = connected_close(record, candidate_entities, pending)
    end
    if phase ~= "PREVIEW" and built == #pending.cells then
      -- Geometry/materialization close is not a verdict on the usefulness of a
      -- young hypothesis.  Retain even disconnected work; its mismatch is the
      -- evidence that later cohorts and deconstruction can act on.
      seat_experiment(record, pending, candidate_entities, built, #pending.cells,
        "COMPLETE", connected, connection_problem)
    elseif phase ~= "PREVIEW" and game.tick >= pending.deadline_tick then
      local cleared_ghosts = clear_proposal_ghosts(terminal, pending)
      if built > 0 then
        local partial_connected, partial_problem = connected_close(record, candidate_entities, pending)
        seat_experiment(record, pending, candidate_entities, built, #pending.cells,
          "PARTIAL", partial_connected, partial_problem or pending.release_problem)
      else
        -- With no materialized world change there is no experiment to retain.
        -- This is the only construction-time pullback.
        record.pending[proposal_id] = nil
        state.receipt("CLOSE_PULLBACK", {
          terminal_unit = record.unit_number, proposal_id = proposal_id,
          selected_action_id = pending.action_id, blueprint_name = pending.blueprint_name,
          built = 0, cleared_ghosts = cleared_ghosts, expected = #pending.cells,
          reason = pending.release_problem or "no blueprint cell materialized within close budget"
        })
        record.last_ferment = {
          decision = "PULLED_BACK", action = "BLUEPRINT", blueprint_name = pending.blueprint_name,
          proposal_id = proposal_id,
          reason = pending.release_problem or "no blueprint cell materialized", tick = game.tick
        }
      end
    end
  end
end

function law.deconstruct(record, request)
  if record.task then return nil, "task deconstruction requires an implemented native operation contract" end
  local scanned, problem = topology.scan(record, true)
  if not scanned then return nil, problem end
  if request.expected_generation ~= scanned.generation then return nil, "stale generation" end
  if next(scanned.pending or {}) ~= nil then return nil, "construction is still materializing" end
  if next(scanned.deconstruction_pending or {}) ~= nil then return nil, "an earlier deconstruction is still materializing" end
  if type(request.proposal_id) ~= "string" or #request.proposal_id < 1 or #request.proposal_id > 128 then
    return nil, "invalid proposal identity"
  end
  if type(request.unit_numbers) ~= "table" or #request.unit_numbers < 1 or #request.unit_numbers > 64 then
    return nil, "deconstruction requires 1..64 unit numbers"
  end
  local terminal = state.terminal_entity(scanned)
  if not terminal then return nil, "aperture terminal no longer exists" end
  local field
  field, problem = state.ensure_carrier_field(scanned)
  if not field then return nil, problem end
  local targets, seen = {}, {}
  for _, raw_unit in ipairs(request.unit_numbers) do
    local unit = tonumber(raw_unit)
    local ownership = unit and (scanned.authored_units or {})[tostring(unit)] or nil
    if not ownership then return nil, "deconstruction target is not Fin-authored" end
    if seen[unit] then return nil, "duplicate deconstruction target" end
    seen[unit] = true
    local entity = topology.entity_by_unit(scanned, unit)
    if not entity or not entity.valid then return nil, "deconstruction target unavailable" end
    targets[#targets + 1] = entity
  end
  local ordered = {}
  for _, entity in pairs(targets) do
    local okay, accepted = pcall(function() return entity.order_deconstruction(terminal.force) end)
    if not okay or accepted == false then
      for _, prior in pairs(ordered) do
        if prior.valid then pcall(function() prior.cancel_deconstruction(terminal.force) end) end
      end
      return nil, "Factorio rejected deconstruction order"
    end
    ordered[#ordered + 1] = entity
  end
  local units = {}
  for _, entity in pairs(ordered) do units[#units + 1] = entity.unit_number end
  table.sort(units)
  scanned.deconstruction_pending = scanned.deconstruction_pending or {}
  scanned.deconstruction_pending[request.proposal_id] = {
    proposal_id = request.proposal_id,
    unit_numbers = units,
    reason = tostring(request.reason or "REPLACE_FAILED_DESCENDANT"):sub(1, 256),
    opened_tick = game.tick,
    deadline_tick = game.tick + settings.global["fin-close-budget"].value
  }
  state.receipt("DECONSTRUCTION_OPEN", {
    terminal_unit = scanned.unit_number, proposal_id = request.proposal_id,
    unit_numbers = units, reason = scanned.deconstruction_pending[request.proposal_id].reason
  })
  return {
    protocol = state.PROTOCOL, proposal_id = request.proposal_id,
    admitted = true, decision = "PENDING", generation = scanned.generation,
    effect = {kind = "DECONSTRUCT", unit_numbers = units, carrier = "construction-robots"}
  }
end

function law.audit_deconstruction(record)
  local terminal = state.terminal_entity(record)
  if not terminal then return end
  for proposal_id, pending in pairs(record.deconstruction_pending or {}) do
    local remaining = {}
    for _, unit in pairs(pending.unit_numbers or {}) do
      local entity = topology.entity_by_unit(record, unit)
      if entity and entity.valid then remaining[#remaining + 1] = entity end
    end
    if #remaining == 0 then
      local authored = record.authored_units or {}
      record.authored_units = authored
      for _, unit in pairs(pending.unit_numbers or {}) do
        authored[tostring(unit)] = nil
      end
      record.deconstruction_pending[proposal_id] = nil
      record.dirty = true
      topology.scan(record, true)
      state.receipt("DECONSTRUCTION_CLOSE_SEAT", {
        terminal_unit = record.unit_number, proposal_id = proposal_id,
        removed_units = pending.unit_numbers, reason = pending.reason,
        resulting_generation = record.generation
      })
      record.last_ferment = {
        decision = "SEATED", action = "DECONSTRUCT", proposal_id = proposal_id,
        removed_units = pending.unit_numbers, reason = pending.reason, tick = game.tick
      }
    elseif game.tick >= (pending.deadline_tick or game.tick) then
      for _, entity in pairs(remaining) do
        if entity.valid then pcall(function() entity.cancel_deconstruction(terminal.force) end) end
      end
      record.deconstruction_pending[proposal_id] = nil
      state.receipt("DECONSTRUCTION_CLOSE_PULLBACK", {
        terminal_unit = record.unit_number, proposal_id = proposal_id,
        remaining = #remaining, reason = "carrier deconstruction exceeded close budget"
      })
      record.last_ferment = {
        decision = "PULLED_BACK", action = "DECONSTRUCT", proposal_id = proposal_id,
        reason = "deconstruction timeout", tick = game.tick
      }
    end
  end
end

function law.start_research(record, request)
  if record.task then return nil, "task research requires an implemented native operation contract" end
  local terminal = state.terminal_entity(record)
  if not terminal then return nil, "aperture terminal no longer exists" end
  local name = type(request.technology) == "string" and request.technology or ""
  if name == "" or #name > 256 then return nil, "invalid technology" end
  local technology = terminal.force.technologies[name]
  if not technology or not technology.enabled then return nil, "technology is unavailable to this force" end
  if technology.researched then
    return {
      protocol = state.PROTOCOL, admitted = true, decision = "ALREADY_SEATED",
      technology = name, tick = game.tick
    }
  end
  for _, prerequisite in pairs(technology.prerequisites or {}) do
    if not prerequisite.researched then return nil, "technology prerequisites are not seated" end
  end
  local okay, admitted = pcall(function() return terminal.force.add_research(technology) end)
  if not okay or admitted == false then return nil, "Factorio rejected research selection" end
  state.receipt("RESEARCH_SELECT", {
    terminal_unit = record.unit_number, technology = name, tick = game.tick,
    authority = "same force technology tree and science consumption as the player"
  })
  return {
    protocol = state.PROTOCOL, admitted = true, decision = "SEATED",
    technology = name, tick = game.tick
  }
end

local same

function law.project_blueprint(record, request)
  if record.task then
    local operation = (record.operations or {})[request.operation_id or ""]
    if not operation or record.active_operation ~= request.operation_id
        or not same((operation.steps[operation.cursor] or {}).blueprint, request.blueprint) then
      return nil, "task construction requires a checked native operation"
    end
  end
  local scanned, problem = topology.scan(record, true)
  if not scanned then return nil, problem end
  if request.expected_generation ~= scanned.generation then return nil, "stale generation" end
  if type(request.proposal_id) ~= "string" or #request.proposal_id < 1 or #request.proposal_id > 128 then
    return nil, "invalid proposal identity"
  end
  local blueprint = request.blueprint
  if type(blueprint) ~= "table" or type(blueprint.cells) ~= "table" then return nil, "invalid blueprint" end
  if #blueprint.cells < 1 or #blueprint.cells > 64 then return nil, "blueprint must contain 1..64 cells" end
  local terminal = state.terminal_entity(record)
  if not terminal then return nil, "aperture terminal no longer exists" end
  local seen = {}
  local cells = {}
  for _, source in ipairs(blueprint.cells) do
    local entity_name = type(source.entity_name) == "string" and source.entity_name or ""
    local position = source.position
    local direction = tonumber(source.direction) or defines.direction.north
    local item_name, placement = catalog.item_for_entity(entity_name, source.item_name)
    if not item_name then return nil, "blueprint entity has no lawful placement item: " .. tostring(placement) end
    local recipe = type(source.recipe) == "string" and source.recipe or nil
    if recipe then
      local force_recipe = terminal.force.recipes[recipe]
      if not force_recipe or not force_recipe.enabled then return nil, "blueprint recipe is unavailable to this force" end
    end
    if not within(record, position) then return nil, "blueprint cell outside aperture" end
    local key = position_key(position)
    if seen[key] then return nil, "blueprint cells overlap" end
    seen[key] = true
    if not terminal.surface.can_place_entity{name = entity_name, position = position, direction = direction, force = terminal.force} then
      return nil, "blueprint conflicts with current world"
    end
    cells[#cells + 1] = {
      entity_name = entity_name,
      item_name = item_name,
      position = {x = position.x, y = position.y},
      direction = direction,
      recipe = recipe
    }
  end
  local action = {
    action_id = "observer:" .. request.proposal_id,
    kind = "BLUEPRINT",
    blueprint_name = tostring(blueprint.name or "generated-structure"):sub(1, 128),
    growth_intent = tostring(blueprint.growth_intent or "EXTEND_CONNECTED_FACTORY"):sub(1, 128),
    cells = cells
  }
  local transaction
  transaction, problem = execute_blueprint(record, terminal, action, request.proposal_id)
  if not transaction then return nil, problem end
  return {
    protocol = state.PROTOCOL,
    proposal_id = request.proposal_id,
    admitted = true,
    decision = "PENDING",
    generation = scanned.generation,
    effect = transaction.effect
  }
end

function law.ferment_close(record, request)
  if record.task then return nil, "task action requires a checked native operation" end
  local cat, problem = law.cat(record)
  if not cat then return nil, problem end
  if request.expected_generation ~= cat.generation then return nil, "stale generation" end
  if type(request.proposal_id) ~= "string" or #request.proposal_id < 1 or #request.proposal_id > 128 then
    return nil, "invalid proposal identity"
  end
  if type(request.action_id) ~= "string" or #request.action_id > 512 then return nil, "invalid action identity" end
  local action = find_action(cat, request.action_id)
  if not action then return nil, "action is not on the current Cat surface" end
  local terminal = state.terminal_entity(record)
  if not terminal then return nil, "aperture terminal no longer exists" end

  local transaction
  if action.kind == "BLUEPRINT" then
    transaction, problem = execute_blueprint(record, terminal, action, request.proposal_id)
    if transaction then
      return {
        protocol = state.PROTOCOL, proposal_id = request.proposal_id, admitted = true,
        decision = "PENDING", generation = record.generation, effect = transaction.effect
      }
    end
  elseif action.kind == "PLACE" then transaction, problem = execute_place(record, terminal, action)
  elseif action.kind == "ROTATE" then transaction, problem = execute_rotate(record, action)
  elseif action.kind == "YIELD" then
    transaction = {rollback = function() end, audit = function() return true end, effect = {kind = "YIELD"}}
  else problem = "unknown carrier action" end

  local admitted = transaction ~= nil and transaction.audit()
  if transaction and not admitted then transaction.rollback() end
  record.dirty = true
  topology.scan(record, true)
  local receipt = state.receipt(admitted and "CLOSE_SEAT" or "CLOSE_PULLBACK", {
    terminal_unit = record.unit_number,
    proposal_id = request.proposal_id,
    selected_action_id = action.action_id,
    selected_from_generation = cat.generation,
    resulting_generation = record.generation,
    effect = transaction and transaction.effect or nil,
    reason = admitted and "carrier postcondition verified" or (problem or "carrier postcondition failed"),
    audits = {
      selected_from_cat = true,
      generation_current = request.expected_generation == cat.generation,
      bounded_by_aperture = action.position == nil or within(record, action.position),
      resource_debit_or_no_debit = transaction ~= nil,
      postcondition = admitted
    }
  })
  return {
    protocol = state.PROTOCOL,
    proposal_id = request.proposal_id,
    admitted = admitted,
    decision = admitted and "SEATED" or "PULLED_BACK",
    generation = record.generation,
    receipt = receipt
  }
end

same = function(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not same(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end
law.same_configuration = same

function law.configuration_face(entity)
  local okay, recipe = pcall(function() return entity.get_recipe() end)
  local active_okay, active = pcall(function() return entity.active end)
  local face = {unit_number = entity.unit_number, name = entity.name, direction = entity.direction,
    position = {x = entity.position.x, y = entity.position.y}, recipe = okay and recipe and recipe.name or false,
    active = active_okay and active or false}
  local point_okay, point = pcall(function() return entity.get_logistic_point(defines.logistic_member_index.logistic_container) end)
  if point_okay and point then
    face.logistic_sections = {}
    for _, section in pairs(point.sections) do
      face.logistic_sections[#face.logistic_sections + 1] = {index = section.index, active = section.active,
        group = section.group, multiplier = section.multiplier, filters = section.filters}
    end
  end
  return face
end

local function operation_result(record, row)
  return {protocol = state.PROTOCOL, operation_id = row.operation_id, task_id = row.task_id,
    decision = row.status, completed_steps = row.completed_steps, before_images = row.before_images,
    reason = row.reason, generation = record.generation, tick = game.tick}
end

local function operation_preflight(record, row)
  local task = record.task
  if not task or task.task_id ~= row.task_id or task.status ~= "ACTIVE" then return nil, "task not active" end
  if record.task_owner ~= row.owner then return nil, "operation owner changed" end
  local scanned, scan_problem = topology.scan(record, false)
  if not scanned then return nil, scan_problem end
  for _, read in ipairs(row.read_set) do
    local entity = topology.entity_by_unit(record, read.unit_number)
    if not entity or not entity.valid or not same(law.configuration_face(entity), read.configuration) then
      return nil, "affected entity changed: " .. tostring(read.unit_number)
    end
    if read.minimum_items then
      for name, count in pairs(read.minimum_items) do
        if entity.get_item_count(name) < count then return nil, "dynamic stock precondition failed: " .. name end
      end
    end
  end
  return true
end

function law.advance_operation(record, row)
  if row.status ~= "OPEN" and row.status ~= "PENDING" then return operation_result(record, row) end
  local okay, problem = operation_preflight(record, row)
  if not okay then
    row.status, row.reason = "CONFLICT", problem
    record.active_operation = nil
    return operation_result(record, row)
  end
  while row.cursor <= #row.steps do
    local step = row.steps[row.cursor]
    local completed = row.completed_steps[row.cursor]
    if step.kind == "BLUEPRINT" then
      local proposal_id = row.operation_id .. "::" .. tostring(row.cursor)
      if not completed then
        local request = {expected_generation = record.generation, proposal_id = proposal_id,
          blueprint = step.blueprint, operation_id = row.operation_id}
        local result
        result, problem = law.project_blueprint(record, request)
        if not result then break end
        completed = {kind = step.kind, proposal_id = proposal_id, result = result, status = "PENDING"}
        row.completed_steps[row.cursor] = completed
      end
      if (record.pending or {})[proposal_id] then row.status = "PENDING"; return operation_result(record, row) end
      local close = record.last_ferment
      if not close or close.proposal_id ~= proposal_id or close.decision ~= "SEATED" then
        problem = "construction did not close exactly; retained partial progress"; break
      end
      completed.status, completed.close = "SEATED", close
    elseif step.kind == "REQUEST_ITEMS" then
      local entity = step.unit_number and topology.entity_by_unit(record, step.unit_number) or nil
      if not entity and step.position then
        local terminal = state.terminal_entity(record)
        entity = terminal.surface.find_entity(step.entity_name, step.position)
        local ownership = entity and (record.authored_units or {})[tostring(entity.unit_number)]
        if not ownership or not ownership.proposal_id or ownership.proposal_id:sub(1, #row.operation_id + 2) ~= row.operation_id .. "::" then entity = nil end
      end
      if not entity or not entity.valid or entity.type ~= "logistic-container" then problem = "requester interface unavailable"; break end
      local network = entity.logistic_network
      if not network or network.available_logistic_robots < 1 then problem = "PREREQUISITE: connected logistic network and available logistic robots"; break end
      local point = entity.get_logistic_point(defines.logistic_member_index.logistic_container)
      if not point or (point.mode ~= defines.logistic_mode.requester and point.mode ~= defines.logistic_mode.buffer) then
        problem = "interface is not a requester or buffer; no wooden chest substitution"; break
      end
      row.before_images[row.cursor] = law.configuration_face(entity)
      local section = point.add_section()
      if not section then problem = "request section unavailable"; break end
      section.active = true
      completed = {kind = step.kind, unit_number = entity.unit_number, section_index = section.index, requests = {}}
      row.completed_steps[row.cursor] = completed
      for index, request in ipairs(step.requests) do
        section.set_slot(index, {value = {type = "item", name = request.name, quality = request.quality or "normal"}, min = request.count})
        local actual = section.get_slot(index)
        if not actual.value or actual.value.name ~= request.name or actual.min ~= request.count then
          problem = "request slot readback failed"; break
        end
        completed.requests[index] = actual
      end
      if problem then break end
      completed.status = "SEATED"
      for _, read in ipairs(row.read_set) do
        if read.unit_number == entity.unit_number then read.configuration = law.configuration_face(entity) end
      end
      record.configuration_revision = (record.configuration_revision or 0) + 1
    else problem = "unsupported native operation step"; break end
    row.cursor = row.cursor + 1
    row.status = "OPEN"
  end
  row.status = problem and "PARTIAL_OR_REFUSED" or "CONFIGURED"
  row.reason = problem
  record.active_operation = nil
  state.receipt("BOUNDED_OPERATION_RETURN", operation_result(record, row))
  record.operation_returns = record.operation_returns or {}
  record.operation_returns[row.operation_id] = operation_result(record, row)
  return operation_result(record, row)
end

function law.execute_operation(record, request)
  local operation = request.operation
  if type(operation) ~= "table" or operation.schema ~= "fin-bounded-operation-v0.1"
      or type(operation.operation_id) ~= "string" or #operation.operation_id < 1 or #operation.operation_id > 96 then
    return nil, "invalid bounded operation"
  end
  local task = record.task
  if not task or task.task_id ~= operation.task_id or task.status ~= "ACTIVE" then return nil, "bind active task first" end
  if request.session ~= record.task_owner then return nil, "task owned by another bridge" end
  record.operations = record.operations or {}
  local prior = record.operations[operation.operation_id]
  if prior then
    if not same(prior.input, operation) then return nil, "operation identity reused with different input" end
    return law.advance_operation(record, prior)
  end
  if record.active_operation or next(record.pending or {}) or next(record.deconstruction_pending or {}) then
    return nil, "return prior world operation first"
  end
  local count = (record.task_actions or {})[task.task_id] or 0
  if count >= task.max_actions then return nil, "task action budget exhausted" end
  if type(operation.steps) ~= "table" or #operation.steps < 1 or #operation.steps > 16
      or type(operation.read_set) ~= "table" or #operation.read_set < 1 then return nil, "bounded steps and exact read_set required" end
  local reads = {}
  for _, read in ipairs(operation.read_set) do
    if type(read.configuration) ~= "table" or read.configuration.unit_number ~= read.unit_number then return nil, "exact configuration precondition required" end
    reads[read.unit_number] = true
  end
  local index = topology.entity_index(record)
  local target_count = 0
  local purpose_observed = false
  local selected_recipes = {}
  for _, unit in ipairs(operation.assist_target_units or {}) do
    local entity, author = index[unit], (record.player_entities or {})[tostring(unit)]
    local admitted = false
    for _, target in ipairs(task.target_units or {}) do if target == unit then admitted = true end end
    for _, player in ipairs(task.player_indexes or {}) do if author and author.player_index == player then admitted = true end end
    if not admitted or not entity or not reads[unit] then return nil, "exact admitted player target required" end
    if entity.active == false then return nil, "intentionally idle player target" end
    local recipe = entity.get_recipe()
    if not recipe then return nil, "player target requires explicit function binding" end
    selected_recipes[recipe.name] = true
    if operation.assist_purpose == "CONNECT_SUPPLY" then
      for _, ingredient in pairs(recipe.ingredients) do
        if ingredient.type == "item" and entity.get_item_count(ingredient.name) < ingredient.amount then purpose_observed = true end
      end
    elseif operation.assist_purpose == "CONNECT_POWER" then
      purpose_observed = purpose_observed or entity.status == defines.entity_status.no_power
        or entity.status == defines.entity_status.low_power
    elseif operation.assist_purpose == "CONNECT_OUTPUT" then
      purpose_observed = purpose_observed or entity.status == defines.entity_status.full_output
        or entity.status == defines.entity_status.item_production_overload
    end
    target_count = target_count + 1
  end
  if target_count == 0 then return nil, "assistance target required" end
  if not purpose_observed then return nil, "assistance purpose is not currently witnessed on the target" end
  if operation.assist_purpose ~= "CONNECT_SUPPLY" and operation.assist_purpose ~= "CONNECT_POWER" and operation.assist_purpose ~= "CONNECT_OUTPUT" then
    return nil, "unsupported assistance obligation"
  end
  for _, step in ipairs(operation.steps) do
    if step.kind == "BLUEPRINT" then
      if not task.authority.build then return nil, "build authority absent" end
      if not step.blueprint or not step.blueprint.cells then return nil, "blueprint cells required" end
      for _, cell in ipairs(step.blueprint.cells) do
        if selected_recipes[cell.recipe or ""] and cell.entity_name:find("^assembling%-machine") then return nil, "duplicate player line refused" end
      end
    elseif step.kind == "REQUEST_ITEMS" then
      if not task.authority.configure then return nil, "configuration authority absent" end
      if step.unit_number and not reads[step.unit_number] then return nil, "write target absent from read_set" end
      if type(step.requests) ~= "table" or #step.requests < 1 or #step.requests > 32 then return nil, "bounded requests required" end
      for _, item in ipairs(step.requests) do
        if not prototypes.item[item.name or ""] or not finite(item.count) or item.count < 1 or item.count % 1 ~= 0 then return nil, "invalid request item/count" end
      end
    else return nil, "unsupported native operation step" end
  end
  local row = {operation_id = operation.operation_id, task_id = task.task_id, owner = request.session,
    input = operation, read_set = deepcopy(operation.read_set), steps = operation.steps,
    cursor = 1, status = "OPEN", completed_steps = {}, before_images = {}, opened_tick = game.tick}
  local okay, problem = operation_preflight(record, row)
  if not okay then return nil, problem end
  record.operations[row.operation_id] = row
  record.active_operation = row.operation_id
  record.task_actions[task.task_id] = count + 1
  state.receipt("BOUNDED_OPERATION_BEGIN", {terminal_unit = record.unit_number, operation_id = row.operation_id, task_id = task.task_id})
  return law.advance_operation(record, row)
end

-- Bind the export interface during control.lua parsing. Factorio prohibits
-- runtime require(), and law/topology already share a cyclic execution edge.
topology.configuration_face = law.configuration_face

function law.operation_status(record, request)
  local row = (record.operations or {})[request.operation_id or ""]
  if not row then return nil, "unknown operation" end
  if request.session ~= row.owner then return nil, "operation owned by another bridge" end
  return law.advance_operation(record, row)
end

return law
