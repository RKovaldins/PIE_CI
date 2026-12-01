data:extend({
  {
    type = "int-setting",
    name = "fin-aperture-radius",
    setting_type = "runtime-global",
    default_value = 128,
    minimum_value = 8,
    maximum_value = 512,
    order = "fin-a"
  },
  {
    type = "int-setting",
    name = "fin-scan-period",
    setting_type = "runtime-global",
    default_value = 120,
    minimum_value = 30,
    maximum_value = 3600,
    order = "fin-b"
  },
  {
    type = "int-setting",
    name = "fin-cat-limit",
    setting_type = "runtime-global",
    default_value = 256,
    minimum_value = 16,
    maximum_value = 2048,
    order = "fin-c"
  },
  {
    type = "int-setting",
    name = "fin-ferment-period",
    setting_type = "runtime-global",
    default_value = 120,
    minimum_value = 30,
    maximum_value = 3600,
    order = "fin-d"
  },
  {
    type = "int-setting",
    name = "fin-close-budget",
    setting_type = "runtime-global",
    default_value = 600,
    minimum_value = 300,
    maximum_value = 18000,
    order = "fin-e"
  },
  {
    type = "int-setting",
    name = "fin-blueprint-preview-ticks",
    setting_type = "runtime-global",
    default_value = 120,
    minimum_value = 120,
    maximum_value = 3600,
    order = "fin-f"
  },
  {
    type = "int-setting",
    name = "fin-experiment-horizon",
    setting_type = "runtime-global",
    default_value = 3,
    minimum_value = 2,
    maximum_value = 32,
    order = "fin-g"
  }
})
