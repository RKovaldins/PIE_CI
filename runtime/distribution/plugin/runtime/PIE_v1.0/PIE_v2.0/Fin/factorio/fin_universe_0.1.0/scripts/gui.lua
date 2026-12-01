local state = require("scripts.state")
local topology = require("scripts.topology")
local gui = {}

local function nearest_record(player)
  local best, best_distance
  for _, record in pairs(state.current().terminals) do
    if record.surface_index == player.surface.index then
      local dx = record.position.x - player.position.x
      local dy = record.position.y - player.position.y
      local distance = dx * dx + dy * dy
      if not best_distance or distance < best_distance then best, best_distance = record, distance end
    end
  end
  return best
end

function gui.ensure(player)
  if not player.gui.top.fin_observer_toggle then
    player.gui.top.add{type = "button", name = "fin_observer_toggle", caption = "Fin"}
  end
end

function gui.render(player)
  local frame = player.gui.screen.fin_observer
  if not frame then return end
  local record = nearest_record(player)
  if not record then
    frame.fin_status.caption = "No aperture terminal on this surface."
    frame.fin_lineage.caption = "Build a Fin aperture terminal to establish a bounded carrier."
    return
  end
  local observation, problem = topology.observe(record)
  if not observation then
    frame.fin_status.caption = problem
    return
  end
  frame.fin_status.caption = string.format(
    "Aperture %d | %s | generation %d | %d entities | %d structures | %d lawful edges | %d carrier flux | %d pending",
    observation.terminal_unit, state.current().session and "PIE LINKED" or "PIE OFFLINE", observation.generation,
    observation.entity_count,
    #observation.structures, observation.predestined_edge_count, observation.carrier_flux or 0,
    observation.pending_structures or 0)
  local lines = {}
  local edge_rows = {}
  for kind, count in pairs(observation.topology_edge_counts or {}) do
    edge_rows[#edge_rows + 1] = kind .. "=" .. count
  end
  table.sort(edge_rows)
  lines[#lines + 1] = "Relations: " .. (#edge_rows > 0 and table.concat(edge_rows, ", ") or "none")
  for index = 1, math.min(12, #observation.structures) do
    local row = observation.structures[index]
    lines[#lines + 1] = string.format("%s  age %d  mass %d  diversity %d  flow %d",
      row.structure_id, row.age_scans, row.mass, row.diversity, row.flow_items)
  end
  if #lines == 0 then lines[1] = "No ecology yet. Start Fermentation to let lawful structures accumulate." end
  local reservoir_count = 0
  for _, stack in pairs(observation.reservoir) do reservoir_count = reservoir_count + stack.count end
  lines[#lines + 1] = string.format("Reservoir: %d items", reservoir_count)
  for _, pending in pairs(observation.pending or {}) do
    if pending.phase == "PREVIEW" then
      local remaining = math.max(0, (pending.preview_until_tick or game.tick) - game.tick)
      lines[#lines + 1] = string.format("Blueprint visible: %s | preview %.1fs before carrier release",
        pending.blueprint_name or pending.proposal_id, remaining / 60)
    elseif pending.phase then
      lines[#lines + 1] = string.format("Blueprint: %s | %s",
        pending.blueprint_name or pending.proposal_id, pending.phase)
    end
  end
  if record.last_ferment then
    lines[#lines + 1] = string.format("Last close: %s | %s%s", record.last_ferment.decision,
      record.last_ferment.action or "none",
      record.last_ferment.reason and (" | " .. record.last_ferment.reason) or "")
  end
  frame.fin_lineage.caption = table.concat(lines, "\n")
end

function gui.toggle(player)
  local screen = player.gui.screen
  if screen.fin_observer then
    screen.fin_observer.destroy()
    return
  end
  local frame = screen.add{type = "frame", name = "fin_observer", direction = "vertical", caption = "Fin | structure observer"}
  frame.auto_center = true
  local status = frame.add{type = "label", name = "fin_status", caption = ""}
  status.style.single_line = false
  status.style.width = 720
  frame.add{type = "line"}
  local lineage = frame.add{type = "label", name = "fin_lineage", caption = ""}
  lineage.style.single_line = false
  lineage.style.width = 720
  frame.add{type = "label", caption = "These are persistent factory structures, not declared agents."}
  local buttons = frame.add{type = "flow", name = "fin_buttons", direction = "horizontal"}
  buttons.add{type = "button", name = "fin_observer_refresh", caption = "Scan now"}
  buttons.add{type = "button", name = "fin_observer_close", caption = "Close"}
  player.opened = frame
  gui.render(player)
end

function gui.on_click(event)
  local element = event.element
  if not element or not element.valid then return end
  local player = game.get_player(event.player_index)
  if not player then return end
  if element.name == "fin_observer_toggle" or element.name == "fin_observer_refresh" then
    if element.name == "fin_observer_toggle" then gui.toggle(player) else gui.render(player) end
  elseif element.name == "fin_observer_close" then
    if player.gui.screen.fin_observer then player.gui.screen.fin_observer.destroy() end
    player.opened = nil
  end
end

return gui
