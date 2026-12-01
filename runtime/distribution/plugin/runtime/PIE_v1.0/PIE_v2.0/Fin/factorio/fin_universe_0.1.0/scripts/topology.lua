local state = require("scripts.state")
local deepcopy = require("util").table.deepcopy
local topology = {}

local CARRIER_TYPES = {
  ["transport-belt"] = true,
  ["underground-belt"] = true,
  ["splitter"] = true,
  ["loader"] = true,
  ["loader-1x1"] = true,
  ["inserter"] = true,
  ["assembling-machine"] = true,
  ["furnace"] = true,
  ["mining-drill"] = true,
  ["container"] = true,
  ["logistic-container"] = true,
  ["electric-pole"] = true,
  ["generator"] = true,
  ["boiler"] = true,
  ["reactor"] = true,
  ["lab"] = true,
  ["pump"] = true,
  ["offshore-pump"] = true,
  ["pipe"] = true,
  ["pipe-to-ground"] = true,
  ["storage-tank"] = true,
  ["constant-combinator"] = true,
  ["arithmetic-combinator"] = true,
  ["decider-combinator"] = true,
  ["selector-combinator"] = true,
  ["rail"] = true,
  ["straight-rail"] = true,
  ["curved-rail-a"] = true,
  ["curved-rail-b"] = true,
  ["half-diagonal-rail"] = true,
  ["elevated-straight-rail"] = true,
  ["elevated-curved-rail-a"] = true,
  ["elevated-curved-rail-b"] = true,
  ["elevated-half-diagonal-rail"] = true,
  ["rail-signal"] = true,
  ["rail-chain-signal"] = true,
  ["train-stop"] = true,
  ["roboport"] = true,
  ["beacon"] = true,
  ["solar-panel"] = true,
  ["accumulator"] = true,
  ["locomotive"] = true,
  ["cargo-wagon"] = true,
  ["fluid-wagon"] = true,
  ["artillery-wagon"] = true,
  ["rocket-silo"] = true
}

local function rounded(value)
  return math.floor(value * 100 + 0.5) / 100
end

local function safe_value(read)
  local okay, value = pcall(read)
  if okay then return value end
  return nil
end

local function enum_name(enum, value)
  for name, candidate in pairs(enum or {}) do
    if candidate == value then return name end
  end
  return nil
end

local function append_contents(rows, contents, inventory_index)
  if type(contents) ~= "table" then return end
  for key, value in pairs(contents) do
    local name, count, quality
    if type(value) == "table" then
      name = value.name
      count = value.count or value.amount
      quality = value.quality
      if type(quality) == "table" then quality = quality.name end
    elseif type(key) == "string" then
      name = key
      count = value
    end
    count = tonumber(count) or 0
    if name and count ~= 0 then
      rows[#rows + 1] = {
        name = tostring(name), count = count,
        quality = quality and tostring(quality) or "normal",
        inventory_index = inventory_index
      }
    end
  end
end

local function inventory_faces(entity)
  local rows = {}
  local maximum = safe_value(function() return entity.get_max_inventory_index() end) or 0
  for index = 1, maximum do
    local inventory = safe_value(function() return entity.get_inventory(index) end)
    if inventory and inventory.valid then
      append_contents(rows, safe_value(function() return inventory.get_contents() end), index)
    end
  end
  table.sort(rows, function(a, b)
    return (a.inventory_index .. ":" .. a.name) < (b.inventory_index .. ":" .. b.name)
  end)
  return rows
end

local function transport_faces(entity)
  local lines = {}
  local maximum = safe_value(function() return entity.get_max_transport_line_index() end) or 0
  for index = 1, maximum do
    local line = safe_value(function() return entity.get_transport_line(index) end)
    if line and line.valid then
      local contents = {}
      append_contents(contents, safe_value(function() return line.get_contents() end), nil)
      lines[#lines + 1] = {
        line_index = index,
        item_count = safe_value(function() return line.get_item_count() end) or 0,
        contents = contents
      }
    end
  end
  return lines
end

local function fluid_faces(entity)
  local rows = {}
  local contents = safe_value(function() return entity.get_fluid_contents() end)
  if type(contents) == "table" then
    for name, amount in pairs(contents) do
      if type(name) == "string" and tonumber(amount) then
        rows[#rows + 1] = {name = name, amount = tonumber(amount)}
      end
    end
  end
  table.sort(rows, function(a, b) return a.name < b.name end)
  return rows
end

local function eligible(entity, terminal_unit)
  -- Apertures bound and observe an ecology; they are not members of it.  Exclude
  -- every aperture, not only the aperture currently doing the scan.
  return entity.valid
    and entity.unit_number
    and entity.unit_number ~= terminal_unit
    and entity.name ~= "fin-aperture-terminal"
    and entity.name ~= "fin-carrier-field"
    and entity.name ~= "fin-carrier-reservoir"
    and entity.name ~= "fin-carrier-recovery"
    and CARRIER_TYPES[entity.type] == true
end

local function gather(record)
  local terminal = state.terminal_entity(record)
  if not terminal then return {}, nil end
  local radius = state.aperture_half_extent()
  local area = {
    {record.position.x - radius, record.position.y - radius},
    {record.position.x + radius, record.position.y + radius}
  }
  local entities = {}
  for _, entity in pairs(terminal.surface.find_entities_filtered{area = area, force = terminal.force}) do
    if eligible(entity, terminal.unit_number) then
      local dx = entity.position.x - record.position.x
      local dy = entity.position.y - record.position.y
      if math.max(math.abs(dx), math.abs(dy)) <= radius then entities[#entities + 1] = entity end
    end
  end
  table.sort(entities, function(a, b) return a.unit_number < b.unit_number end)
  return entities, terminal
end

local BELT_TYPES = {
  ["transport-belt"] = true,
  ["underground-belt"] = true,
  ["splitter"] = true,
  ["loader"] = true,
  ["loader-1x1"] = true
}

local DIRECTION_VECTOR = {
  [defines.direction.north] = {x = 0, y = -1},
  [defines.direction.east] = {x = 1, y = 0},
  [defines.direction.south] = {x = 0, y = 1},
  [defines.direction.west] = {x = -1, y = 0}
}

local function point_reaches(entity, point)
  if not point then return false end
  local box = entity.bounding_box
  local gap = 0.2
  return point.x >= box.left_top.x - gap and point.x <= box.right_bottom.x + gap
    and point.y >= box.left_top.y - gap and point.y <= box.right_bottom.y + gap
end

local function position_matches(left, right)
  return math.abs(left.x - right.x) <= 0.25 and math.abs(left.y - right.y) <= 0.25
end

local function connected_components(entities)
  local neighbors = {}
  local edges = {}
  local spatial, checks = {}, 0
  local function spatial_key(x, y) return tostring(math.floor(x)) .. ":" .. tostring(math.floor(y)) end
  for index, entity in ipairs(entities) do
    local box = entity.bounding_box
    for x = math.floor(box.left_top.x - 0.25), math.floor(box.right_bottom.x + 0.25) do
      for y = math.floor(box.left_top.y - 0.25), math.floor(box.right_bottom.y + 0.25) do
        local key = spatial_key(x, y)
        spatial[key] = spatial[key] or {}
        spatial[key][#spatial[key] + 1] = index
      end
    end
  end
  local function candidates(point)
    if not point then return {} end
    local rows = spatial[spatial_key(point.x, point.y)] or {}
    checks = checks + #rows
    return rows
  end
  for index = 1, #entities do neighbors[index] = {} end
  local edge_seen = {}
  local function add_edge(left, right, kind)
    if left == right then return end
    local low, high = math.min(left, right), math.max(left, right)
    local key = low .. ":" .. high .. ":" .. kind
    if edge_seen[key] then return end
    edge_seen[key] = true
    neighbors[left][#neighbors[left] + 1] = right
    neighbors[right][#neighbors[right] + 1] = left
    edges[#edges + 1] = {from = entities[low].unit_number, to = entities[high].unit_number, kind = kind}
  end

  -- Material relations follow Factorio's actual pickup, drop and belt
  -- directions. Static proximity by itself is not a factory relation.
  for left = 1, #entities do
    local entity = entities[left]
    if entity.type == "inserter" then
      local pickup = safe_value(function() return entity.pickup_position end)
      local drop = safe_value(function() return entity.drop_position end)
      for _, right in ipairs(candidates(pickup)) do
        if right ~= left and point_reaches(entities[right], pickup) then add_edge(left, right, "material-pickup") end
      end
      for _, right in ipairs(candidates(drop)) do
        if right ~= left and point_reaches(entities[right], drop) then add_edge(left, right, "material-drop") end
      end
    elseif entity.type == "mining-drill" then
      local drop = safe_value(function() return entity.drop_position end)
      for _, right in ipairs(candidates(drop)) do
        if right ~= left and point_reaches(entities[right], drop) then add_edge(left, right, "material-extraction") end
      end
    elseif BELT_TYPES[entity.type] then
      local vector = DIRECTION_VECTOR[entity.direction]
      if vector then
        local output = {x = entity.position.x + vector.x, y = entity.position.y + vector.y}
        for _, right in ipairs(candidates(output)) do
          if right ~= left and BELT_TYPES[entities[right].type] and position_matches(output, entities[right].position) then
            add_edge(left, right, "material-belt")
          end
        end
      end
    end
  end

  -- Electricity is a real non-local relation supplied by Factorio. A minimal
  -- spanning chain per electric network is enough to express connectivity;
  -- stopped production and clogged lanes do not erase the relation.
  local power_networks = {}
  for index, entity in ipairs(entities) do
    local network = safe_value(function() return entity.electric_network_id end)
    if network and network ~= 0 then
      local key = tostring(network)
      power_networks[key] = power_networks[key] or {}
      power_networks[key][#power_networks[key] + 1] = index
    end
  end
  for _, members in pairs(power_networks) do
    table.sort(members, function(a, b) return entities[a].unit_number < entities[b].unit_number end)
    for index = 2, #members do add_edge(members[index - 1], members[index], "power-network") end
  end
  local visited = {}
  local components = {}
  for seed = 1, #entities do
    if not visited[seed] then
      local queue = {seed}
      local cursor = 1
      visited[seed] = true
      local members = {}
      while cursor <= #queue do
        local index = queue[cursor]
        cursor = cursor + 1
        members[#members + 1] = entities[index]
        for _, neighbor in pairs(neighbors[index]) do
          if not visited[neighbor] then
            visited[neighbor] = true
            queue[#queue + 1] = neighbor
          end
        end
      end
      table.sort(members, function(a, b) return a.unit_number < b.unit_number end)
      components[#components + 1] = members
    end
  end
  return components, edges, {candidate_checks = checks, indexed_entities = #entities}
end

local function component_face(members)
  local ids, names, types = {}, {}, {}
  local min_x, min_y, max_x, max_y = nil, nil, nil, nil
  local flow_items = 0
  for _, entity in pairs(members) do
    ids[#ids + 1] = entity.unit_number
    names[entity.name] = (names[entity.name] or 0) + 1
    types[entity.type] = true
    min_x = min_x and math.min(min_x, entity.bounding_box.left_top.x) or entity.bounding_box.left_top.x
    min_y = min_y and math.min(min_y, entity.bounding_box.left_top.y) or entity.bounding_box.left_top.y
    max_x = max_x and math.max(max_x, entity.bounding_box.right_bottom.x) or entity.bounding_box.right_bottom.x
    max_y = max_y and math.max(max_y, entity.bounding_box.right_bottom.y) or entity.bounding_box.right_bottom.y
    if entity.type == "transport-belt" or entity.type == "underground-belt" or entity.type == "splitter" then
      local okay, count = pcall(function()
        local total = 0
        local maximum = entity.get_max_transport_line_index()
        for lane = 1, maximum do total = total + entity.get_transport_line(lane).get_item_count() end
        return total
      end)
      if okay then flow_items = flow_items + count end
    end
  end
  local name_rows = {}
  for name, count in pairs(names) do name_rows[#name_rows + 1] = name .. "=" .. count end
  table.sort(name_rows)
  local diversity = 0
  for _ in pairs(types) do diversity = diversity + 1 end
  return {
    member_units = ids,
    member_set = (function() local result = {}; for _, id in pairs(ids) do result[tostring(id)] = true end; return result end)(),
    fingerprint = table.concat(ids, ",") .. "|" .. table.concat(name_rows, ","),
    mass = #ids,
    diversity = diversity,
    flow_items = flow_items,
    boundary = {left = rounded(min_x), top = rounded(min_y), right = rounded(max_x), bottom = rounded(max_y)},
    prototype_counts = names
  }
end

local function overlaps(face, old)
  for _, unit in pairs(face.member_units) do
    if old.member_set and old.member_set[tostring(unit)] then return true end
  end
  return false
end

local function recover_lineage(record, raw_components)
  local old = record.components or {}
  local candidates = {}
  local children_by_parent = {}
  for _, members in pairs(raw_components) do
    local face = component_face(members)
    face.parents = {}
    for old_id, previous in pairs(old) do
      if overlaps(face, previous) then
        face.parents[#face.parents + 1] = old_id
        children_by_parent[old_id] = (children_by_parent[old_id] or 0) + 1
      end
    end
    table.sort(face.parents)
    candidates[#candidates + 1] = face
  end

  local next_components = {}
  local events = {}
  local inherited = {}
  for _, face in pairs(candidates) do
    local kind
    if #face.parents == 1 and children_by_parent[face.parents[1]] == 1 then
      face.structure_id = face.parents[1]
      face.age_scans = (old[face.structure_id].age_scans or 0) + 1
      inherited[face.structure_id] = true
      kind = "CONTINUATION"
    else
      face.structure_id = state.allocate_structure_id()
      face.age_scans = 1
      if #face.parents == 0 then kind = "BIRTH"
      elseif #face.parents > 1 then kind = "FUSION"
      else kind = "SPLIT" end
    end
    next_components[face.structure_id] = face
    if kind ~= "CONTINUATION" or old[face.structure_id].fingerprint ~= face.fingerprint then
      events[#events + 1] = {kind = kind, structure_id = face.structure_id, parents = face.parents, mass = face.mass}
    end
  end
  for old_id, previous in pairs(old) do
    if not inherited[old_id] and not children_by_parent[old_id] then
      events[#events + 1] = {kind = "DISSOLUTION", structure_id = old_id, mass = previous.mass}
    end
  end
  table.sort(events, function(a, b) return (a.kind .. a.structure_id) < (b.kind .. b.structure_id) end)
  return next_components, events
end

local function digest(components)
  local rows = {}
  for id, component in pairs(components) do rows[#rows + 1] = id .. ":" .. component.fingerprint end
  table.sort(rows)
  return table.concat(rows, ";")
end

local function reconcile_authored_units(record, entities)
  -- Ownership is an inferred ancestry index; the Factorio world is the
  -- authoritative carrier. A player may mine or destroy a Fin descendant, or
  -- a save may recover to a point before it existed. Carry that mismatch as a
  -- removal syndrome instead of exporting phantom authored structure forever.
  local live = {}
  for _, entity in pairs(entities) do
    if entity.unit_number then live[tostring(entity.unit_number)] = true end
  end
  local missing = {}
  for unit, ownership in pairs(record.authored_units or {}) do
    if not live[tostring(unit)] then
      missing[#missing + 1] = {
        unit_number = tonumber(unit),
        proposal_id = ownership.proposal_id,
        blueprint_name = ownership.blueprint_name
      }
    end
  end
  table.sort(missing, function(a, b) return (a.unit_number or 0) < (b.unit_number or 0) end)
  if #missing == 0 then return end
  record.authored_units = record.authored_units or {}
  for _, row in pairs(missing) do record.authored_units[tostring(row.unit_number)] = nil end
  state.receipt("AUTHORED_UNIT_WORLD_DIVERGENCE", {
    terminal_unit = record.unit_number,
    missing = missing,
    correction = "OWNERSHIP_RECONCILED_TO_AUTHORITATIVE_WORLD",
    training_authority = "NONE_WORLD_OR_PLAYER_REMOVAL_IS_NOT_CANDIDATE_EVIDENCE"
  })
end

function topology.scan(record, force)
  if not record then return nil, "unknown aperture" end
  if not force and not record.dirty then return record end
  local entities, terminal = gather(record)
  if not terminal then return nil, "aperture terminal no longer exists" end
  reconcile_authored_units(record, entities)
  local raw, edges, metrics = connected_components(entities)
  record.topology_metrics = metrics
  local components, events = recover_lineage(record, raw)
  local next_digest = digest(components)
  local changed = next_digest ~= record.topology_digest
  if changed then record.generation = record.generation + 1 end
  record.topology_digest = next_digest
  record.components = components
  record.last_events = events
  record.predestined_edges = edges
  record.topology_edge_counts = {}
  for _, edge in pairs(edges) do
    record.topology_edge_counts[edge.kind] = (record.topology_edge_counts[edge.kind] or 0) + 1
  end
  record.entity_count = #entities
  record.scan_count = (record.scan_count or 0) + 1
  record.last_scan_tick = game.tick
  record.dirty = false
  if changed then
    state.receipt("TOPOLOGY_CLOSE", {
      terminal_unit = record.unit_number,
      generation = record.generation,
      entity_count = #entities,
      structure_count = #raw,
      predestined_edge_count = #edges,
      lineage_events = events
    })
  end
  return record
end

function topology.entity_by_unit(record, unit_number)
  local entities = gather(record)
  for _, entity in pairs(entities) do
    if entity.unit_number == unit_number then return entity end
  end
  return nil
end

function topology.entity_index(record)
  local entities = gather(record)
  local result = {}
  for _, entity in pairs(entities) do result[entity.unit_number] = entity end
  return result
end

function topology.observe(record)
  local scanned, problem = topology.scan(record, false)
  if not scanned then return nil, problem end
  local structures = {}
  for id, component in pairs(scanned.components) do
    structures[#structures + 1] = {
      structure_id = id,
      parents = component.parents,
      age_scans = component.age_scans,
      mass = component.mass,
      diversity = component.diversity,
      flow_items = component.flow_items,
      boundary = component.boundary,
      prototype_counts = component.prototype_counts,
      member_units = component.member_units
    }
  end
  table.sort(structures, function(a, b) return a.structure_id < b.structure_id end)
  local terminal = state.terminal_entity(scanned)
  local world_entities = {}
  local world_entity_export_errors = {}
  for _, entity in pairs(gather(scanned)) do
    -- Some Space Age entity classes expose a version-sensitive direction
    -- accessor. One unreadable entity must become typed observer residue, not a
    -- fatal GUI/world event.
    local okay, row = pcall(function()
      local recipe = safe_value(function() return entity.get_recipe() end)
      local ingredients, products = {}, {}
      if recipe then
        for _, ingredient in pairs(recipe.ingredients or {}) do
          ingredients[#ingredients + 1] = {name = ingredient.name, amount = ingredient.amount, type = ingredient.type}
        end
        for _, product in pairs(recipe.products or {}) do
          products[#products + 1] = {name = product.name, amount = product.amount, type = product.type}
        end
      end
      local mining_target = safe_value(function() return entity.mining_target end)
      local logistic_network = safe_value(function() return entity.logistic_network end)
      local train = safe_value(function() return entity.train end)
      local entity_status = safe_value(function() return entity.status end)
      return {
        unit_number = entity.unit_number,
        name = entity.name,
        type = entity.type,
        position = {x = rounded(entity.position.x), y = rounded(entity.position.y)},
        bounding_box = {
          left = rounded(entity.bounding_box.left_top.x),
          top = rounded(entity.bounding_box.left_top.y),
          right = rounded(entity.bounding_box.right_bottom.x),
          bottom = rounded(entity.bounding_box.right_bottom.y)
        },
        direction = entity.direction,
        active = safe_value(function() return entity.active end),
        player_authorship = (scanned.player_entities or {})[tostring(entity.unit_number)],
        configuration = topology.configuration_face(entity),
        recipe = recipe and recipe.name or nil,
        recipe_ingredients = ingredients,
        recipe_products = products,
        source_resource = mining_target and mining_target.name or nil,
        electric_network_id = safe_value(function() return entity.electric_network_id end),
        pickup_position = safe_value(function() return entity.pickup_position end),
        drop_position = safe_value(function() return entity.drop_position end),
        status = entity_status,
        status_name = enum_name(defines.entity_status, entity_status),
        crafting_progress = safe_value(function() return entity.crafting_progress end),
        mining_progress = safe_value(function() return entity.mining_progress end),
        products_finished = safe_value(function() return entity.products_finished end),
        energy = safe_value(function() return entity.energy end),
        inventories = inventory_faces(entity),
        transport_lines = transport_faces(entity),
        fluids = fluid_faces(entity),
        logistic_network = logistic_network and {
          network_id = safe_value(function() return logistic_network.network_id end),
          all_logistic_robots = safe_value(function() return logistic_network.all_logistic_robots end),
          available_logistic_robots = safe_value(function() return logistic_network.available_logistic_robots end),
          all_construction_robots = safe_value(function() return logistic_network.all_construction_robots end),
          available_construction_robots = safe_value(function() return logistic_network.available_construction_robots end)
        } or nil,
        train = train and {
          id = safe_value(function() return train.id end),
          state = safe_value(function() return train.state end),
          manual_mode = safe_value(function() return train.manual_mode end)
        } or nil
      }
    end)
    if okay then
      world_entities[#world_entities + 1] = row
    else
      world_entity_export_errors[#world_entity_export_errors + 1] = {
        unit_number = entity.unit_number,
        name = entity.name,
        reason = tostring(row)
      }
    end
  end
  local reservoir = {}
  local field_state = state.ensure_carrier_field(scanned)
  if field_state then
    for _, carrier_chest in pairs({field_state.reservoir, field_state.recovery}) do
      local inventory = carrier_chest and carrier_chest.valid
        and carrier_chest.get_inventory(defines.inventory.chest) or nil
      if inventory then
      -- Export every material the world actually holds.  The observer lane may
      -- not already understand a newly available item; hiding it here would
      -- prevent that unresolved encounter from ever reaching reasoning.
      local names = {}
      for name in pairs(prototypes.item) do names[#names + 1] = name end
      table.sort(names)
        for _, name in ipairs(names) do
          local count = inventory.get_item_count(name)
          if count > 0 then
            local found
            for _, row in pairs(reservoir) do
              if row.name == name then found = row break end
            end
            if found then found.count = found.count + count
            else reservoir[#reservoir + 1] = {name = name, count = count, quality = "normal"} end
          end
        end
      end
    end
  end
  table.sort(reservoir, function(a, b) return a.name < b.name end)
  local carrier_flux = 0
  if field_state and field_state.field and field_state.field.valid then
    local network = field_state.field.logistic_network
    if network then
      carrier_flux = tonumber(network.all_construction_robots) or 0
    end
  end
  return {
    protocol = state.PROTOCOL,
    terminal_unit = scanned.unit_number,
    surface = game.surfaces[scanned.surface_index].name,
    position = scanned.position,
    radius = state.aperture_half_extent(),
    tick = game.tick,
    generation = scanned.generation,
    scan_count = scanned.scan_count,
    entity_count = scanned.entity_count or 0,
    structures = structures,
    predestined_edge_count = #(scanned.predestined_edges or {}),
    topology_edges = scanned.predestined_edges or {},
    topology_edge_counts = scanned.topology_edge_counts or {},
    topology_metrics = scanned.topology_metrics or {},
    lineage_events = scanned.last_events or {},
    world_entities = world_entities,
    world_entity_export_errors = world_entity_export_errors,
    reservoir = reservoir,
    carrier_flux = carrier_flux,
    pending_structures = (function()
      local count = 0
      for _ in pairs(scanned.pending or {}) do count = count + 1 end
      for _ in pairs(scanned.deconstruction_pending or {}) do count = count + 1 end
      return count
    end)(),
    pending = scanned.pending or {},
    pending_deconstructions = scanned.deconstruction_pending or {},
    authored_units = scanned.authored_units or {},
    player_demonstrations = scanned.demonstrations or {},
    task = scanned.task,
    player_entities = scanned.player_entities or {},
    player_events = scanned.player_events or {},
    player_event_sequence = scanned.player_event_sequence or 0,
    configuration_revision = scanned.configuration_revision or 0,
    operation_returns = scanned.operation_returns or {},
    last_ferment = scanned.last_ferment,
    interpretation = "structures only; agenthood is neither assigned nor tested by the carrier"
  }
end

local function equal(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not equal(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

function topology.observe_frame(record, request)
  local current, problem = topology.observe(record)
  if not current then return nil, problem end
  local previous = record.observation_frame
  local old_head = record.observation_head
  record.observation_head = (old_head or 0) + 1
  local result = {protocol = state.PROTOCOL, schema = "fin-observation-frame-v0.1", head = record.observation_head}
  if previous and request.parent_head == old_head then
    result.mode, result.parent_head = "DELTA", old_head
    result.changed, result.removed = {}, {}
    for key, value in pairs(current) do
      if key ~= "world_entities" and not equal(value, previous[key]) then result.changed[key] = value end
    end
    for key in pairs(previous) do if current[key] == nil then result.removed[#result.removed + 1] = key end end
    local index, seen = {}, {}
    for _, entity in ipairs(previous.world_entities) do index[entity.unit_number] = entity end
    result.entity_upserts, result.entity_removals = {}, {}
    for _, entity in ipairs(current.world_entities) do
      seen[entity.unit_number] = true
      if not equal(entity, index[entity.unit_number]) then result.entity_upserts[#result.entity_upserts + 1] = entity end
    end
    for unit in pairs(index) do if not seen[unit] then result.entity_removals[#result.entity_removals + 1] = unit end end
  else
    result.mode, result.frame = "FULL", current
    result.resync_reason = previous and "PARENT_HEAD_MISMATCH" or "COLD_START"
  end
  record.observation_frame = deepcopy(current)
  return result
end

return topology
