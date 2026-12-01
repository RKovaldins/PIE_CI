local field = table.deepcopy(data.raw.roboport["roboport"])
field.name = "fin-carrier-field"
field.localised_name = {"entity-name.fin-carrier-field"}
field.minable = nil
field.logistics_radius = 128
field.construction_radius = 144
field.robot_slots_count = 4
field.material_slots_count = 4
field.energy_usage = "50kW"
field.recharge_minimum = "1MJ"

local reservoir = table.deepcopy(data.raw["logistic-container"]["passive-provider-chest"])
reservoir.name = "fin-carrier-reservoir"
reservoir.localised_name = {"entity-name.fin-carrier-reservoir"}
reservoir.minable = nil
reservoir.inventory_size = 96

-- Construction robots cannot return removed entities to a passive provider.
-- This storage face makes deconstruction a real, reversible carrier operation
-- rather than script deletion. It remains inside the aperture field.
local recovery = table.deepcopy(data.raw["logistic-container"]["storage-chest"])
recovery.name = "fin-carrier-recovery"
recovery.localised_name = {"entity-name.fin-carrier-recovery"}
recovery.minable = nil
recovery.inventory_size = 96

data:extend({field, reservoir, recovery})
