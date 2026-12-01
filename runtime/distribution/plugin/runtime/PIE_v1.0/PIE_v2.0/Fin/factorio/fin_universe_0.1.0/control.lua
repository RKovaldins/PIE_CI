local state = require("scripts.state")
local topology = require("scripts.topology")
local gui = require("scripts.gui")
local law = require("scripts.law")
local demonstration = require("scripts.demonstration")
require("scripts.protocol")

-- This remains an ordinary playable Factorio world. Fin is another builder in
-- it, constrained by the same world topology, recipes, research and material
-- consequences; the sandbox kit only supplies the declared initial alphabet.
local function grant_sandbox(player)
  if not player or not player.valid then return end
  player.cheat_mode = true
  local inventory = player.get_main_inventory()
  local carried = inventory and inventory.get_item_count("fin-aperture-terminal") or 0
  local seated = player.surface
    and #player.surface.find_entities_filtered{name = "fin-aperture-terminal", limit = 1} > 0
  if carried == 0 and not seated then
    player.insert{name = "fin-aperture-terminal", count = 5}
  end

  -- Carrier starter kit: the field (roboports), the bosons (construction/logistic
  -- bots), and the logistic chests -- red passive-provider, yellow storage, blue
  -- requester. Given once per load while un-kitted; cheat mode lets you make more.
  if inventory and inventory.get_item_count("roboport") == 0 then
    for _, stack in pairs({
      {name = "roboport", count = 5},
      {name = "construction-robot", count = 20},
      {name = "logistic-robot", count = 20},
      {name = "passive-provider-chest", count = 20},
      {name = "storage-chest", count = 20},
      {name = "requester-chest", count = 20}
    }) do
      player.insert(stack)
    end
  end
end

local function discover_terminals()
  for _, surface in pairs(game.surfaces) do
    for _, entity in pairs(surface.find_entities_filtered{name = "fin-aperture-terminal"}) do
      local record = state.register_terminal(entity)
      record.fermenting = false
      state.seed_reservoir(entity)
    end
  end
end

local function initialize()
  state.init()
  discover_terminals()
  for _, player in pairs(game.players) do gui.ensure(player) end
end

script.on_init(initialize)
script.on_configuration_changed(initialize)

local function built(event)
  local entity = event.created_entity or event.entity or event.destination
  if not entity or not entity.valid then return end
  if entity.name == "fin-aperture-terminal" then
    state.register_terminal(entity)
    state.seed_reservoir(entity)
  end
  if event.name == defines.events.on_built_entity and event.player_index then
    demonstration.capture_player_build(event, entity)
  end
  demonstration.capture_edit(event, entity, "BUILT")
  state.mark_nearby_dirty(entity)
end

local function removed(event)
  local entity = event.entity
  if not entity then return end
  demonstration.capture_edit(event, entity, "REMOVED")
  if entity.name == "fin-aperture-terminal" and entity.unit_number then
    state.remove_terminal(entity.unit_number)
  elseif entity.valid then
    state.mark_nearby_dirty(entity)
  else
    for _, record in pairs(state.current().terminals) do record.dirty = true end
  end
end

script.on_event({
  defines.events.on_built_entity,
  defines.events.on_robot_built_entity,
  defines.events.script_raised_built,
  defines.events.script_raised_revive,
  defines.events.on_space_platform_built_entity
}, built)

script.on_event({
  defines.events.on_player_mined_entity,
  defines.events.on_robot_mined_entity,
  defines.events.on_entity_died,
  defines.events.script_raised_destroy,
  defines.events.on_space_platform_mined_entity
}, removed)

local function edited(event)
  local entity = event.entity or event.destination
  if not entity or not entity.valid then return end
  demonstration.capture_edit(event, entity, "CONFIGURED")
  state.mark_nearby_dirty(entity)
end

script.on_event(defines.events.on_player_rotated_entity, edited)
script.on_event(defines.events.on_entity_settings_pasted, edited)
script.on_event(defines.events.on_entity_logistic_slot_changed, edited)
script.on_event(defines.events.on_gui_closed, function(event)
  if event.entity then edited(event) end
end)

script.on_event(defines.events.on_player_created, function(event)
  local player = game.get_player(event.player_index)
  if player then gui.ensure(player); grant_sandbox(player) end
end)

script.on_event(defines.events.on_player_joined_game, function(event)
  local player = game.get_player(event.player_index)
  if player then gui.ensure(player); grant_sandbox(player) end
end)

script.on_event(defines.events.on_gui_click, gui.on_click)
script.on_event("fin-toggle-observer", function(event)
  local player = game.get_player(event.player_index)
  if player then gui.toggle(player) end
end)

script.on_nth_tick(30, function()
  demonstration.flush()
  local scan_period = settings.global["fin-scan-period"].value
  local missing = {}
  for key, record in pairs(state.current().terminals) do
    if state.terminal_entity(record) then
      state.ensure_carrier_field(record)
      law.audit_pending(record)
      law.audit_deconstruction(record)
      if game.tick % scan_period == 0 then
        record.dirty = true
        topology.scan(record, true)
      end
    else
      missing[#missing + 1] = key
    end
  end
  for _, key in pairs(missing) do state.current().terminals[key] = nil end
  for _, player in pairs(game.connected_players) do
    if player.gui.screen.fin_observer then gui.render(player) end
  end
end)

script.on_event(defines.events.on_runtime_mod_setting_changed, function(event)
  if event.setting:find("^fin%-") then
    for _, record in pairs(state.current().terminals) do record.dirty = true end
  end
end)
