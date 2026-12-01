#!/usr/bin/env julia
using TOML
using CSV
using DataFrames
using GasChromatographySimulator

length(ARGS) == 2 || error("usage: run_gcs_adapter_v0_1.jl REQUEST.toml PEAKLIST.csv")
cfg = TOML.parsefile(ARGS[1])

column = GasChromatographySimulator.Column(
    cfg["column_length_m"], cfg["column_diameter_m"], cfg["film_thickness_m"],
    cfg["stationary_phase"], cfg["carrier_gas"]
)
analytes = String.(cfg["analytes"])
database_path = cfg["database_path"]
substances = GasChromatographySimulator.load_solute_database(
    dirname(database_path), basename(database_path), column.sp, column.gas,
    analytes, zeros(length(analytes)), zeros(length(analytes))
)
options = GasChromatographySimulator.Options(abstol=1e-8, reltol=1e-5, ng=true, vis="Blumberg")
temperature_program = cfg["temperature_program_conventional"]
time_steps, temperature_steps = GasChromatographySimulator.conventional_program(temperature_program; time_unit="s")
inlet = fill(cfg["inlet_pressure_pa"], length(time_steps))
outlet = fill(cfg["outlet_pressure_pa"], length(time_steps))
program = GasChromatographySimulator.Program(time_steps, temperature_steps, inlet, outlet, column.L)
parameters = GasChromatographySimulator.Parameters(column, program, substances, options)
peaklist, _solution = GasChromatographySimulator.simulate(parameters)
CSV.write(ARGS[2], peaklist)
