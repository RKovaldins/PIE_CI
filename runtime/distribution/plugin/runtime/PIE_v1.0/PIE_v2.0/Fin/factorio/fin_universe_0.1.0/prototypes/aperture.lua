local terminal = table.deepcopy(data.raw.container["steel-chest"])
terminal.name = "fin-aperture-terminal"
terminal.icon = "__base__/graphics/icons/steel-chest.png"
terminal.minable = {mining_time = 0.2, result = "fin-aperture-terminal"}
terminal.inventory_size = 48
terminal.max_health = 500

local item = {
  type = "item",
  name = "fin-aperture-terminal",
  icon = "__base__/graphics/icons/steel-chest.png",
  subgroup = "circuit-network",
  order = "c[combinators]-z[fin-aperture-terminal]",
  place_result = "fin-aperture-terminal",
  stack_size = 20
}

local recipe = {
  type = "recipe",
  name = "fin-aperture-terminal",
  enabled = true,
  energy_required = 1,
  ingredients = {
    {type = "item", name = "steel-chest", amount = 1},
    {type = "item", name = "electronic-circuit", amount = 5}
  },
  results = {{type = "item", name = "fin-aperture-terminal", amount = 1}}
}

data:extend({terminal, item, recipe})
