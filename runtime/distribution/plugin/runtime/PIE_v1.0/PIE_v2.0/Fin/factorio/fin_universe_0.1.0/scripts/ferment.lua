local law = require("scripts.law")
local ferment = {}

local function next_chance(record, count)
  -- Stored deterministic chance: synchronized and reproducible in a save while
  -- still allowing different apertures and histories to diverge.
  local value = record.chance_state or record.unit_number or 1
  value = (value * 48271) % 2147483647
  record.chance_state = value
  return (value % count) + 1
end

function ferment.step(record)
  local cat, problem = law.cat(record)
  if not cat then
    record.last_ferment = {decision = "BLOCKED", reason = problem, tick = game.tick}
    return nil, problem
  end

  local candidates = {}
  for _, action in pairs(cat.actions) do
    if action.kind == "BLUEPRINT" then candidates[#candidates + 1] = action end
  end
  if #candidates == 0 then
    for _, action in pairs(cat.actions) do
      if action.kind ~= "YIELD" then candidates[#candidates + 1] = action end
    end
  end
  if #candidates == 0 then
    record.last_ferment = {
      decision = "YIELD",
      reason = "no actionable Cat faces; put supported construction items in this aperture",
      tick = game.tick
    }
    return record.last_ferment
  end

  record.ferment_sequence = (record.ferment_sequence or 0) + 1
  local selected = candidates[next_chance(record, #candidates)]
  local result
  result, problem = law.ferment_close(record, {
    expected_generation = cat.generation,
    proposal_id = string.format("carrier-%d-%d", record.unit_number, record.ferment_sequence),
    action_id = selected.action_id
  })
  record.last_ferment = {
    decision = result and result.decision or "BLOCKED",
    action = selected.kind,
    blueprint_name = selected.blueprint_name,
    action_id = selected.action_id,
    reason = problem,
    tick = game.tick
  }
  return result, problem
end

return ferment
