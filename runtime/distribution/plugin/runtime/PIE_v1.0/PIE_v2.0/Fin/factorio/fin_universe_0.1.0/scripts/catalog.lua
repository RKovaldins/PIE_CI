local state = require("scripts.state")
local catalog = {}

local function sorted_keys(source)
  local result = {}
  for name in pairs(source or {}) do result[#result + 1] = name end
  table.sort(result)
  return result
end


local function safe_value(read)
  local okay, value = pcall(read)
  if okay then return value end
  return nil
end

local function bounded_names(request)
  local names, seen = {}, {}
  for _, name in ipairs(request.names or {}) do
    if type(name) == "string" and #name > 0 and #name <= 200 and not seen[name] then
      seen[name] = true
      names[#names + 1] = name
      if #names >= 64 then break end
    end
  end
  table.sort(names)
  return names, seen
end

local function placement_face(item_name, item)
  local okay, result = pcall(function()
    local placed = item.place_result
    if not placed then return nil end
    local crafting_categories = sorted_keys(safe_value(function() return placed.crafting_categories end))
    local resource_categories = sorted_keys(safe_value(function() return placed.resource_categories end))
    local output_vector = safe_value(function() return placed.vector_to_place_result end)
    local maximum_energy = safe_value(function() return placed.get_max_energy_usage() end)
    return {
      item_name = item_name,
      entity_name = placed.name,
      entity_type = placed.type,
      tile_width = placed.tile_width,
      tile_height = placed.tile_height,
      stack_size = item.stack_size,
      crafting_categories = crafting_categories,
      crafting_speed = safe_value(function() return placed.crafting_speed end),
      resource_categories = resource_categories,
      mining_speed = safe_value(function() return placed.mining_speed end),
      mining_radius = safe_value(function() return placed.mining_drill_radius end),
      vector_to_place_result = output_vector,
      maximum_energy_usage = maximum_energy
    }
  end)
  return okay and result or nil
end

local function product_row(product)
  return {
    type = product.type,
    name = product.name,
    amount = product.amount,
    amount_min = product.amount_min,
    amount_max = product.amount_max,
    probability = product.probability
  }
end

local function ingredient_row(ingredient)
  return {
    type = ingredient.type,
    name = ingredient.name,
    amount = ingredient.amount
  }
end

local function recipe_face(name, recipe)
  local okay, row = pcall(function()
    local ingredients, products = {}, {}
    for _, ingredient in pairs(recipe.ingredients or {}) do
      ingredients[#ingredients + 1] = ingredient_row(ingredient)
    end
    for _, product in pairs(recipe.products or {}) do
      products[#products + 1] = product_row(product)
    end
    return {
      name = name,
      enabled = recipe.enabled,
      category = recipe.category,
      energy = recipe.energy,
      ingredients = ingredients,
      products = products
    }
  end)
  return okay and row or nil
end

local function resource_law_face(name, prototype)
  local okay, row = pcall(function()
    local mineable = prototype.mineable_properties or {}
    local products = {}
    for _, product in pairs(mineable.products or {}) do
      products[#products + 1] = product_row(product)
    end
    return {
      name = name,
      category = prototype.resource_category,
      mining_time = mineable.mining_time,
      products = products
    }
  end)
  return okay and row or nil
end

local function technology_face(name, technology)
  local okay, row = pcall(function()
    local prerequisites = sorted_keys(technology.prerequisites)
    local unlocks = {}
    for _, effect in pairs(technology.prototype.effects or {}) do
      if effect.type == "unlock-recipe" then unlocks[#unlocks + 1] = effect.recipe end
    end
    table.sort(unlocks)
    local science = {}
    for _, ingredient in pairs(technology.research_unit_ingredients or {}) do
      science[#science + 1] = {name = ingredient.name, amount = ingredient.amount}
    end
    local ready = technology.enabled and not technology.researched
    for _, prerequisite in pairs(technology.prerequisites or {}) do
      if not prerequisite.researched then ready = false break end
    end
    return {
      name = name,
      enabled = technology.enabled,
      researched = technology.researched,
      ready = ready,
      prerequisites = prerequisites,
      unlocks = unlocks,
      research_unit_count = technology.research_unit_count,
      research_unit_energy = technology.research_unit_energy,
      science_ingredients = science,
      saved_progress = technology.saved_progress
    }
  end)
  return okay and row or nil
end

function catalog.item_for_entity(entity_name, requested_item)
  if requested_item then
    local item = prototypes.item[requested_item]
    local face = item and placement_face(requested_item, item) or nil
    if face and face.entity_name == entity_name then return requested_item, face end
    return nil, "item does not place requested entity"
  end
  local names = {}
  for name in pairs(prototypes.item) do names[#names + 1] = name end
  table.sort(names)
  for _, name in ipairs(names) do
    local face = placement_face(name, prototypes.item[name])
    if face and face.entity_name == entity_name then return name, face end
  end
  return nil, "no item prototype places requested entity"
end

function catalog.snapshot(record, request)
  local terminal = state.terminal_entity(record)
  if not terminal then return nil, "aperture terminal no longer exists" end
  local requested, requested_set = bounded_names(request or {})
  local placeables = {}
  local item_names = {}
  for name in pairs(prototypes.item) do item_names[#item_names + 1] = name end
  table.sort(item_names)
  for _, item_name in ipairs(item_names) do
    local face = placement_face(item_name, prototypes.item[item_name])
    if face and (#requested == 0 or requested_set[item_name] or requested_set[face.entity_name]) then
      placeables[#placeables + 1] = face
    end
  end

  local recipes = {}
  local included_recipes = {}
  local recipe_names = {}
  for name in pairs(terminal.force.recipes) do recipe_names[#recipe_names + 1] = name end
  -- Bounded transport must not make Fin blind to ordinary production recipes
  -- merely because Space Age contributes hundreds of alphabetically earlier
  -- recycling recipes. Carry enabled production first, then the remaining law.
  table.sort(recipe_names, function(a, b)
    local left, right = terminal.force.recipes[a], terminal.force.recipes[b]
    local function priority(recipe)
      local recycling = tostring(recipe.category):find("recycling", 1, true) ~= nil
      if recipe.enabled and not recycling then return 0 end
      if recipe.enabled then return 1 end
      if not recycling then return 2 end
      return 3
    end
    local lp, rp = priority(left), priority(right)
    if lp ~= rp then return lp < rp end
    return a < b
  end)
  for _, recipe_name in ipairs(recipe_names) do
    local face = recipe_face(recipe_name, terminal.force.recipes[recipe_name])
    local relevant = #requested == 0 or requested_set[recipe_name]
    if face and not relevant then
      for _, product in pairs(face.products) do
        if requested_set[product.name] then relevant = true break end
      end
    end
    if face and relevant then
      recipes[#recipes + 1] = face
      included_recipes[face.name] = true
    end
  end

  local resource_laws = {}
  local resource_law_by_name = {}
  for _, entity_name in ipairs(sorted_keys(prototypes.entity)) do
    local prototype = prototypes.entity[entity_name]
    if prototype.type == "resource" then
      local face = resource_law_face(entity_name, prototype)
      if face then
        resource_laws[#resource_laws + 1] = face
        resource_law_by_name[entity_name] = face
      end
    end
  end

  local radius = state.aperture_half_extent()
  local resources_by_name = {}
  for _, resource in pairs(terminal.surface.find_entities_filtered{
    type = "resource",
    area = {
      {record.position.x - radius, record.position.y - radius},
      {record.position.x + radius, record.position.y + radius}
    }
  }) do
    local dx = resource.position.x - record.position.x
    local dy = resource.position.y - record.position.y
    if math.max(math.abs(dx), math.abs(dy)) <= radius then
      local row = resources_by_name[resource.name]
      if not row then
        local resource_law = resource_law_by_name[resource.name] or {}
        row = {
          name = resource.name,
          category = resource_law.category,
          mining_time = resource_law.mining_time,
          products = resource_law.products or {},
          entity_count = 0,
          amount = 0,
          samples = {}
        }
        resources_by_name[resource.name] = row
      end
      row.entity_count = row.entity_count + 1
      row.amount = row.amount + (tonumber(resource.amount) or 0)
      if #row.samples < 16 then
        row.samples[#row.samples + 1] = {x = resource.position.x, y = resource.position.y}
      end
    end
  end
  local resources = {}
  for _, row in pairs(resources_by_name) do resources[#resources + 1] = row end
  table.sort(resources, function(a, b) return a.name < b.name end)

  local technologies = {}
  for _, technology_name in ipairs(sorted_keys(terminal.force.technologies)) do
    local face = technology_face(technology_name, terminal.force.technologies[technology_name])
    local relevant = #requested == 0 or (face and face.ready)
    if face and not relevant then
      for _, recipe_name in pairs(face.unlocks) do
        if included_recipes[recipe_name] or requested_set[recipe_name] then relevant = true break end
      end
    end
    if face and relevant then technologies[#technologies + 1] = face end
  end
  local current_research = terminal.force.current_research

  return {
    protocol = state.PROTOCOL,
    definition_identity = script.active_mods,
    terminal_unit = record.unit_number,
    tick = game.tick,
    requested_names = requested,
    placeables = placeables,
    recipes = recipes,
    technologies = technologies,
    research = {
      current = current_research and current_research.name or nil,
      progress = current_research and terminal.force.research_progress or 0,
      enabled = terminal.force.research_enabled
    },
    resources = resources,
    resource_laws = resource_laws,
    authority = "observed Factorio prototype, force-recipe, and resource law; interpretation remains outside the world lane"
  }
end

function catalog.dynamic_state(record)
  local terminal = state.terminal_entity(record)
  if not terminal then return nil, "aperture terminal no longer exists" end
  local force = terminal.force
  local recipes, technologies = {}, {}
  for name, recipe in pairs(force.recipes) do recipes[name] = recipe.enabled end
  for name, technology in pairs(force.technologies) do
    technologies[name] = {enabled = technology.enabled, researched = technology.researched, level = technology.level}
  end
  return {protocol = state.PROTOCOL, definition_identity = script.active_mods,
    tick = game.tick, recipe_enabled = recipes, technology_state = technologies,
    research = {current = force.current_research and force.current_research.name or nil,
      progress = force.current_research and force.research_progress or 0, enabled = force.research_enabled}}
end

return catalog
