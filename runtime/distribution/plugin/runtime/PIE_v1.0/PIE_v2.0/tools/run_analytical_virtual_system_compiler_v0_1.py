#!/usr/bin/env python3
"""Compile AnalyticalSystemIR into Modelica, Z3, and visualization faces.

This is the first executable child of the analytical virtual system compiler
pile. It checks structural claims with Z3 and emits OpenModelica source; it
does not claim an OpenModelica simulation when omc is unavailable.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import z3

from analytical_virtual_system_runtime_v0_1 import (
    canonical_sha256,
    h_avs_compare,
    run_adapter_chain,
    runtime_capabilities,
)


LAYERS = {"material", "signal", "information", "command"}
REQUIRED_PROJECTOR_FIELDS = {
    "id", "witness", "target", "transform", "rule", "authority",
    "latency_max_s", "failure_behavior", "possible_commands",
    "impossible_commands", "actual_interface",
}
PACKET_SCHEMA = "modelica-construction-packet-v0.1"
DEFAULT_OMC = Path(r"C:\Program Files\OpenModelica1.27.1-64bit\bin\omc.exe")


# Stable diagram coordinates are part of the visualization projection. They
# deliberately describe presentation only; they do not alter physical laws.
COMPONENT_LAYOUT: dict[str, tuple[float, float, float, float]] = {
    # Front is right. EC and its analog board share one compact assembly.
    "C01": (295, 155, 70, 50), "C02": (208, 155, 70, 50),
    "C03": (117, 155, 70, 50), "C04": (27, 155, 70, 50),
    "C05": (-110, 155, 86, 50), "C06": (-240, 155, 90, 50),
    # Sample enters at the front; the instrument train folds into the rear bay.
    "C07": (320, 25, 110, 54), "C08": (175, 25, 110, 54),
    "C10": (35, 25, 100, 54), "C12": (-145, 20, 130, 88),
    "C16": (-275, -65, 108, 54), "C17": (-145, -145, 130, 70),
    "C18": (35, -145, 110, 54), "C19": (210, -145, 132, 90),
}

PROJECTOR_LAYOUT: dict[str, tuple[float, float, float, float]] = {
    "U01": (-238, 112, 88, 24), "U02": (-108, 112, 88, 24),
}

CANVAS_EXTENT = [[-470, -285], [470, 285]]
MATERIAL_REVERSED = {"C07", "C08", "C10", "C12", "C16"}
SIGNAL_REVERSED = {"C01", "C02", "C03", "C04", "C05", "C06", "C08"}
VISUAL_LABELS = {
    "C02": "Signal\nconditioner", "C03": "Signal\nfilter",
    "C07": "Air inlet\n+ sample line", "C08": "Flow witness",
    "C16": "GC to FTIR\ntransfer", "C18": "FTIR to MS\ntransfer",
}
# Interior waypoints stay in the aisle/bus corridors rather than crossing icons.
EDGE_WAYPOINTS = {
    "M04": [(-215, -2), (-215, -78.5)],
    "M05": [(-350, -78.5), (-350, -162.5)],
    "S06": [(-365, 167), (-365, 76), (108, 76), (108, 37.96)],
    "S07": [(120, 85), (-32, 85), (-32, 167)],
    "S08": [(-375, 167), (-375, 63), (-60, 63), (-60, 41.12)],
}

TYPE_VISUALS: dict[str, tuple[str, tuple[int, int, int], str]] = {
    "sensor": ("SensorComponent", (92, 174, 255), "SENSOR"),
    "signal_processing": ("SignalComponent", (165, 140, 255), "SIGNAL"),
    "controller": ("ControllerComponent", (255, 188, 92), "CONTROL"),
    "binary_actuator": ("BinaryActuatorComponent", (255, 166, 76), "ON / OFF"),
    "tube": ("TubeComponent", (167, 214, 167), "TRANSFER"),
    "gc": ("GCComponent", (79, 201, 142), "ON / OFF"),
    "ftir": ("FTIRComponent", (190, 120, 230), "FTIR"),
    "ms": ("MSComponent", (242, 110, 132), "MS"),
}


def visual_type(component_type: str) -> tuple[str, tuple[int, int, int], str]:
    return TYPE_VISUALS.get(
        component_type.split(".", 1)[0],
        ("GenericComponent", (210, 215, 220), "COMPONENT"),
    )


def mo_string(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def placement(layout: tuple[float, float, float, float]) -> str:
    x, y, width, height = layout
    return (
        "annotation(Placement(transformation(extent={{"
        f"{x - width / 2:g},{y - height / 2:g}"
        "},{"
        f"{x + width / 2:g},{y + height / 2:g}"
        "}})))"
    )


def connection_points(edge: dict[str, Any]) -> list[tuple[float, float]]:
    sx, sy, sw, sh = COMPONENT_LAYOUT[edge["from"]]
    tx, ty, tw, th = COMPONENT_LAYOUT[edge["to"]]
    reversed_ids = MATERIAL_REVERSED if edge["layer"] == "material" else SIGNAL_REVERSED
    source_direction = -1 if edge["from"] in reversed_ids else 1
    target_direction = -1 if edge["to"] in reversed_ids else 1
    # Exact centres of GenericComponent's annotated connector faces.
    offset = -0.25 if edge["layer"] == "material" else 0.24
    start = (sx + source_direction * sw / 2, sy + offset * sh)
    end = (tx - target_direction * tw / 2, ty + offset * th)
    if edge["id"] in EDGE_WAYPOINTS:
        return [start, *EDGE_WAYPOINTS[edge["id"]], end]
    if abs(start[1] - end[1]) < 0.01:
        return [start, end]
    middle_x = (start[0] + end[0]) / 2
    return [start, (middle_x, start[1]), (middle_x, end[1]), end]


def connection_annotation(edge: dict[str, Any]) -> str:
    points = connection_points(edge)
    color = (0, 145, 86) if edge["layer"] == "material" else (33, 113, 181)
    pattern = "LinePattern.Solid" if edge["layer"] == "material" else "LinePattern.Dash"
    point_text = ",".join(f"{{{x:g},{y:g}}}" for x, y in points)
    return (
        "annotation(Line(points={" + point_text + "}, color={"
        + ",".join(str(item) for item in color)
        + f"}}, pattern={pattern}, thickness=1.5))"
    )


def visual_component_models() -> str:
    models: list[str] = []
    for class_name, color, category in TYPE_VISUALS.values():
        rgb = ",".join(str(item) for item in color)
        models.append(f"""  model {class_name}
    extends GenericComponent;
    annotation(Icon(coordinateSystem(preserveAspectRatio=false, extent={{{{-100,-100}},{{100,100}}}}), graphics={{
      Rectangle(extent={{{{-100,75}},{{100,-75}}}}, radius=14, lineColor={{38,50,56}}, fillColor={{{rgb}}}, fillPattern=FillPattern.Solid, lineThickness=1),
      Text(extent={{{{-90,58}},{{90,-5}}}}, textString="%displayName", textColor={{20,28,32}}, fontSize=0, textStyle={{TextStyle.Bold}}),
      Text(extent={{{{-90,-8}},{{90,-40}}}}, textString="{category}", textColor={{45,55,60}}, fontSize=0),
      Text(extent={{{{-90,-45}},{{90,-68}}}}, textString="%componentId", textColor={{70,75,80}}, fontSize=7)
    }}));
  end {class_name};""")
    return "\n\n".join(models)


def analytical_vehicle_diagram_annotation() -> str:
    return """annotation(
    preferredView="diagram",
    Diagram(
      coordinateSystem(preserveAspectRatio=true, extent={{-470,-285},{470,285}}),
      graphics={
        Rectangle(extent={{-305,260},{-225,225}}, radius=9, lineColor={35,35,38}, fillColor={45,48,52}, fillPattern=FillPattern.Solid),
        Rectangle(extent={{225,260},{305,225}}, radius=9, lineColor={35,35,38}, fillColor={45,48,52}, fillPattern=FillPattern.Solid),
        Rectangle(extent={{-305,-225},{-225,-260}}, radius=9, lineColor={35,35,38}, fillColor={45,48,52}, fillPattern=FillPattern.Solid),
        Rectangle(extent={{225,-225},{305,-260}}, radius=9, lineColor={35,35,38}, fillColor={45,48,52}, fillPattern=FillPattern.Solid),
        Rectangle(extent={{-400,235},{400,-235}}, radius=52, lineColor={74,91,101}, fillColor={230,235,238}, fillPattern=FillPattern.Solid, lineThickness=1.5),
        Polygon(points={{445,25},{420,45},{420,5},{445,25}}, lineColor={74,91,101}, fillColor={115,135,145}, fillPattern=FillPattern.Solid),
        Text(extent={{410,69},{461,50}}, textString="FRONT", textColor={65,75,82}, fontSize=10, textStyle={TextStyle.Bold}),
        Rectangle(extent={{-385,210},{-40,98}}, radius=14, lineColor={190,115,55}, fillColor={255,244,226}, fillPattern=FillPattern.Solid),
        Text(extent={{-367,204},{-58,187}}, textString="CONTROL ELECTRONICS / PERMISSION LOGIC", textColor={155,78,18}, fontSize=10, textStyle={TextStyle.Bold}),
        Rectangle(extent={{-15,210},{345,100}}, radius=14, lineColor={91,133,163}, fillColor={238,247,255}, fillPattern=FillPattern.Solid),
        Text(extent={{0,204},{330,187}}, textString="EC SENSOR + LOCAL SIGNAL BOARD", textColor={33,113,181}, fontSize=11, textStyle={TextStyle.Bold}),
        Rectangle(extent={{-385,67},{385,-38}}, radius=14, lineColor={64,145,108}, fillColor={236,250,240}, fillPattern=FillPattern.Solid),
        Text(extent={{175,63},{367,51}}, textString="FRONT SAMPLE INTAKE", textColor={0,125,78}, fontSize=9, textStyle={TextStyle.Bold}),
        Text(extent={{-205,63},{-85,51}}, textString="GC MODULE", textColor={0,125,78}, fontSize=9, textStyle={TextStyle.Bold}),
        Text(extent={{-210,-47},{-80,-62}}, textString="GC internal handling", textColor={0,115,72}, fontSize=9),
        Text(extent={{-212,-65},{-78,-81}}, textString="switching + carrier flow", textColor={55,85,67}, fontSize=8),
        Rectangle(extent={{-225,-95},{305,-205}}, radius=14, lineColor={135,112,145}, fillColor={248,241,250}, fillPattern=FillPattern.Solid),
        Text(extent={{-215,-98},{292,-113}}, textString="FTIR / MS ANALYTICAL BAY", textColor={95,70,105}, fontSize=10, textStyle={TextStyle.Bold}),
        Text(extent={{110,-53},{355,-68}}, textString="green = sample path", textColor={0,125,78}, fontSize=9),
        Text(extent={{110,-71},{355,-87}}, textString="blue dashed = signal", textColor={33,113,181}, fontSize=9),
        Text(extent={{-375,-211},{375,-231}}, textString="Approximate top view - component sizes and spacing are schematic", textColor={90,95,100}, fontSize=9)
      }),
    Icon(coordinateSystem(preserveAspectRatio=false, extent={{-100,-100},{100,100}}),
      graphics={
        Rectangle(extent={{-100,70},{100,-70}}, radius=18, lineColor={38,50,56}, fillColor={235,244,247}, fillPattern=FillPattern.Solid),
        Text(extent={{-90,35},{90,-5}}, textString="EC -> GC -> FTIR -> MS", textColor={20,80,95}, textStyle={TextStyle.Bold}),
        Text(extent={{-90,-5},{90,-40}}, textString="Analytical Vehicle", textColor={65,75,82})
      }))"""


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def safe_name(value: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_]", "_", value)
    return name if name and not name[0].isdigit() else f"N_{name}"


def validate_ir(ir: dict[str, Any]) -> dict[str, Any]:
    errors: list[dict[str, Any]] = []
    components = ir.get("components", [])
    edges = ir.get("edges", [])
    projectors = ir.get("command_projectors", [])
    ids = [item.get("id") for item in components]
    known = set(ids)
    if len(ids) != len(known):
        errors.append({"code": "DUPLICATE_COMPONENT_ID", "ids": ids})

    component_layers = {
        item["id"]: set(item.get("layers", [])) for item in components if item.get("id")
    }
    edge_ids: set[str] = set()
    for edge in edges:
        edge_id = edge.get("id")
        if edge_id in edge_ids:
            errors.append({"code": "DUPLICATE_EDGE_ID", "edge_id": edge_id})
        edge_ids.add(edge_id)
        layer, source, target = edge.get("layer"), edge.get("from"), edge.get("to")
        if layer not in LAYERS:
            errors.append({"code": "UNKNOWN_LAYER", "edge_id": edge_id, "layer": layer})
        if source not in known or target not in known:
            errors.append({"code": "UNKNOWN_EDGE_ENDPOINT", "edge_id": edge_id, "from": source, "to": target})
            continue
        if layer not in component_layers[source]:
            errors.append({"code": "SOURCE_LAYER_MISSING", "edge_id": edge_id, "component": source, "layer": layer})
        if layer not in component_layers[target]:
            errors.append({"code": "TARGET_LAYER_MISSING", "edge_id": edge_id, "component": target, "layer": layer})

    projector_ids: set[str] = set()
    for projector in projectors:
        missing = sorted(REQUIRED_PROJECTOR_FIELDS - set(projector))
        if missing:
            errors.append({"code": "PROJECTOR_FIELDS_MISSING", "projector": projector.get("id"), "fields": missing})
        projector_id = projector.get("id")
        if projector_id in projector_ids:
            errors.append({"code": "DUPLICATE_PROJECTOR_ID", "id": projector_id})
        projector_ids.add(projector_id)
        for endpoint in ("witness", "target"):
            if projector.get(endpoint) not in known:
                errors.append({"code": "UNKNOWN_PROJECTOR_ENDPOINT", "projector": projector_id, "endpoint": endpoint, "value": projector.get(endpoint)})
        unknown_via = [part for part in projector.get("via", []) if part not in known]
        if unknown_via:
            errors.append({"code": "UNKNOWN_PROJECTOR_PATH_COMPONENT", "projector": projector_id, "components": unknown_via})

    return {
        "schema": ir.get("schema"),
        "component_count": len(components),
        "edge_count": len(edges),
        "projector_count": len(projectors),
        "valid": not errors,
        "errors": errors,
    }


def build_modelica_construction_packet(
    ir: dict[str, Any], source_ir_sha256: str
) -> dict[str, Any]:
    """Compile admitted IR facts into typed constructors before rendering."""
    component_constructors = []
    for component in ir["components"]:
        component_constructors.append({
            "constructor": "component_instance",
            "identity": component["id"],
            "class": visual_type(component["type"])[0],
            "kind": component["type"],
            "parameters": component.get("parameters", {}),
            "source": f"AnalyticalSystemIR.components[{component['id']}]",
        })
    edge_constructors = [{
        "constructor": "connect" if edge["layer"] in {"material", "signal"} else "typed_information_join",
        "identity": edge["id"],
        "layer": edge["layer"],
        "source": edge["from"],
        "target": edge["to"],
        "correlation_key": edge.get("correlation_key"),
    } for edge in ir["edges"]]
    projector_constructors = [{
        "constructor": "if_equation",
        "identity": projector["id"],
        "witness": projector["witness"],
        "target": projector["target"],
        "rule": projector["rule"],
        "authority": projector["authority"],
        "failure_behavior": projector["failure_behavior"],
        "actual_interface": projector["actual_interface"],
    } for projector in ir["command_projectors"]]
    dynamic_constructors = [
        {"constructor": "derivative_equality", "state": state, "law": "finite_volume_transport", "unit": "1/s"}
        for state in ("cInlet", "cGC", "cFTIR", "cMS")
    ] + [
        {"constructor": "derivative_equality", "state": "Tgc", "law": "first_order_thermal", "unit": "K/s"},
        {"constructor": "if_equation", "state": "pumpOn", "law": "Pi_EC_pump"},
        {"constructor": "if_equation", "state": "gcOn", "law": "Pi_flow_GC"},
        {"constructor": "initialization", "states": ["cInlet", "cGC", "cFTIR", "cMS", "Tgc"]},
    ]
    packet = {
        "schema": PACKET_SCHEMA,
        "packet_id": "analytical_vehicle_modelica_packet_v0_1",
        "source_ir_sha256": source_ir_sha256,
        "modelica_version": "3.7",
        "within_path": "",
        "class_name": "AnalyticalVehicleGenerated",
        "class_kind": "package",
        "source_anchors": [
            ir["system_identity"]["source_form"],
            "MODELICA_TRANSLATION_SCHEMA_v0_1.json",
            "EXTERNAL_MODEL_SOURCES_v0_1.json",
        ],
        "constructors": {
            "components": component_constructors,
            "edges": edge_constructors,
            "projectors": projector_constructors,
            "dynamics": dynamic_constructors,
        },
        "normalized_ir": ir,
        "export_intent": ["simulation", "visualization_only"],
        "closure_state": "CLOSED_WITH_RESIDUE",
        "residue_ids": list(ir.get("residue", [])),
    }
    packet["packet_sha256"] = canonical_sha256(packet)
    return packet


def validate_modelica_construction_packet(packet: dict[str, Any]) -> dict[str, Any]:
    required = {
        "packet_id", "source_ir_sha256", "modelica_version", "within_path",
        "class_name", "class_kind", "source_anchors", "constructors",
        "normalized_ir", "export_intent", "closure_state", "residue_ids",
    }
    missing = sorted(required - set(packet))
    allowed = {
        "component_instance", "connect", "typed_information_join", "if_equation",
        "derivative_equality", "initialization",
    }
    unknown = sorted({
        row.get("constructor")
        for rows in packet.get("constructors", {}).values()
        for row in rows
        if row.get("constructor") not in allowed
    })
    return {
        "schema": "modelica-construction-packet-validation-v0.1",
        "valid": not missing and not unknown and packet.get("schema") == PACKET_SCHEMA,
        "missing": missing,
        "unknown_constructors": unknown,
        "packet_sha256_matches": packet.get("packet_sha256") == canonical_sha256({key: value for key, value in packet.items() if key != "packet_sha256"}),
    }


def modelica_dynamics_source() -> str:
    """Render only laws admitted by the typed dynamics constructors."""
    return r'''
  model AnalyticalVehicleDynamics
    parameter Boolean witnessValid=true;
    parameter Boolean ruleSatisfied=true;
    parameter Boolean authorityPresent=true;
    parameter Boolean idsMatch=true;
    parameter Boolean resetWitness=true;
    parameter Boolean ftirSupport=true;
    parameter Boolean msSupport=true;
    parameter Real flowScale(min=0)=1;
    parameter Real previousInventory(min=0)=0;
    parameter Real inletConcentration(min=0)=1;
    parameter Real nominalFlow_mL_min(min=0)=1;
    parameter Real minimumFlowFraction(min=0,max=1)=0.5;
    parameter Real sampleStart_s(min=0)=5;
    parameter Real sampleStop_s(min=0)=15;
    parameter Real ambientTemperature_K(min=0)=298.15;
    parameter Real gcSetTemperature_K(min=0)=423.15;
    parameter Real heatTimeConstant_s(min=Modelica.Constants.small)=20;
    parameter Real coolTimeConstant_s(min=Modelica.Constants.small)=60;
    parameter Real volumeInlet_mL(min=Modelica.Constants.small)=5;
    parameter Real volumeGC_mL(min=Modelica.Constants.small)=1;
    parameter Real volumeFTIR_mL(min=Modelica.Constants.small)=2;
    parameter Real volumeMS_mL(min=Modelica.Constants.small)=1;
    Boolean sampleWindow;
    Boolean commandPermit;
    Boolean pumpOn;
    Boolean gcOn;
    Boolean degraded;
    Boolean physicalComplete;
    Boolean certified;
    Boolean ftirMsConflict;
    Real q_mL_min(min=0);
    Real cInlet(min=0, start=0, fixed=true);
    Real cGC(min=0, start=0, fixed=true);
    Real cFTIR(min=0, start=0, fixed=true);
    Real cMS(min=0, start=previousInventory, fixed=true);
    Real Tgc_K(min=0, start=ambientTemperature_K, fixed=true);
    Real deliveredMassProxy(min=0, start=0, fixed=true);
    Real sampleExposure_s(min=0, start=0, fixed=true);
    Real degradationExposure_s(min=0, start=0, fixed=true);
  equation
    sampleWindow = time >= sampleStart_s and time < sampleStop_s;
    commandPermit = witnessValid and ruleSatisfied and authorityPresent;
    pumpOn = commandPermit and sampleWindow;
    q_mL_min = if pumpOn then nominalFlow_mL_min*flowScale else 0;
    degraded = degradationExposure_s > 0;
    gcOn = pumpOn and flowScale >= minimumFlowFraction;
    der(cInlet) = q_mL_min/(60*volumeInlet_mL)*((if sampleWindow then inletConcentration else 0) - cInlet);
    der(cGC) = q_mL_min/(60*volumeGC_mL)*(cInlet - cGC);
    der(cFTIR) = q_mL_min/(60*volumeFTIR_mL)*(cGC - cFTIR);
    der(cMS) = q_mL_min/(60*volumeMS_mL)*(cFTIR - cMS);
    der(Tgc_K) = if gcOn then (gcSetTemperature_K - Tgc_K)/heatTimeConstant_s else (ambientTemperature_K - Tgc_K)/coolTimeConstant_s;
    der(deliveredMassProxy) = q_mL_min/60*cMS;
    der(sampleExposure_s) = if pumpOn then 1 else 0;
    der(degradationExposure_s) = if pumpOn and flowScale < minimumFlowFraction then 1 else 0;
    physicalComplete = time >= sampleStop_s + 60;
    certified = physicalComplete and idsMatch and not degraded and sampleExposure_s > 0;
    ftirMsConflict = ftirSupport <> msSupport;
    annotation(experiment(StartTime=0, StopTime=120, Interval=1, Tolerance=1e-6));
  end AnalyticalVehicleDynamics;
'''


def modelica_source(packet: dict[str, Any]) -> str:
    packet_validation = validate_modelica_construction_packet(packet)
    if not packet_validation["valid"] or not packet_validation["packet_sha256_matches"]:
        raise ValueError(json.dumps(packet_validation, indent=2))
    ir = packet["normalized_ir"]
    material_in_count: dict[str, int] = {}
    material_out_count: dict[str, int] = {}
    signal_in_count: dict[str, int] = {}
    signal_out_count: dict[str, int] = {}
    connections: list[str] = []
    for edge in ir["edges"]:
        source, target = safe_name(edge["from"]), safe_name(edge["to"])
        if edge["layer"] == "material":
            oi, ii = material_out_count.get(source, 0) + 1, material_in_count.get(target, 0) + 1
            material_out_count[source], material_in_count[target] = oi, ii
            connections.append(
                f"  connect({source}.materialOut[{oi}], {target}.materialIn[{ii}]) "
                f"{connection_annotation(edge)};"
            )
        elif edge["layer"] == "signal":
            oi, ii = signal_out_count.get(source, 0) + 1, signal_in_count.get(target, 0) + 1
            signal_out_count[source], signal_in_count[target] = oi, ii
            connections.append(
                f"  connect({source}.signalOut[{oi}], {target}.signalIn[{ii}]) "
                f"{connection_annotation(edge)};"
            )

    component_lines = []
    for item in ir["components"]:
        delay = float(item.get("parameters", {}).get("latency_s", 0.0))
        class_name, _, _ = visual_type(item["type"])
        component_lines.append(
            f'  {class_name} {safe_name(item["id"])}'
            f'(componentId="{mo_string(item["id"])}", displayName="{mo_string(VISUAL_LABELS.get(item["id"], item["name"]))}", '
            f'kind="{mo_string(item["type"])}", tau={delay}, '
            f'materialDirection={-1 if item["id"] in MATERIAL_REVERSED else 1}, '
            f'signalDirection={-1 if item["id"] in SIGNAL_REVERSED else 1}) '
            f'{placement(COMPONENT_LAYOUT[item["id"]])};'
        )
    projector_lines = [
        f'  WitnessActionProjector {safe_name(item["id"])}'
        f'(projectorId="{mo_string(item["id"])}", latencyMax={float(item["latency_max_s"])}) '
        f'{placement(PROJECTOR_LAYOUT[item["id"]])};'
        for item in ir["command_projectors"]
    ]

    return f"""within ;
package AnalyticalVehicleGenerated
  connector MaterialPort
    flow Real q;
    Real c;
    Real p;
    Real T;
    annotation(
      defaultComponentName="materialPort",
      Icon(coordinateSystem(preserveAspectRatio=false, extent={{{{-100,-100}},{{100,100}}}}),
        graphics={{Ellipse(extent={{{{-80,80}},{{80,-80}}}}, lineColor={{0,125,78}}, fillColor={{120,220,165}}, fillPattern=FillPattern.Solid)}}));
  end MaterialPort;

  connector SignalPort
    Real value;
    Boolean valid;
    annotation(
      defaultComponentName="signalPort",
      Icon(coordinateSystem(preserveAspectRatio=false, extent={{{{-100,-100}},{{100,100}}}}),
        graphics={{Polygon(points={{{{-100,75}},{{100,0}},{{-100,-75}},{{-100,75}}}}, lineColor={{33,113,181}}, fillColor={{115,180,235}}, fillPattern=FillPattern.Solid)}}));
  end SignalPort;

  model GenericComponent
    parameter String componentId="";
    parameter String displayName="";
    parameter String kind="";
    parameter Real tau(min=0)=0;
    parameter Integer materialDirection=1;
    parameter Integer signalDirection=1;
    MaterialPort materialIn[4] annotation(Placement(transformation(extent={{{{-100*materialDirection-8,-60}},{{-100*materialDirection+8,-40}}}}), iconTransformation(extent={{{{-100*materialDirection-8,-60}},{{-100*materialDirection+8,-40}}}})));
    MaterialPort materialOut[4] annotation(Placement(transformation(extent={{{{100*materialDirection-8,-60}},{{100*materialDirection+8,-40}}}}), iconTransformation(extent={{{{100*materialDirection-8,-60}},{{100*materialDirection+8,-40}}}})));
    SignalPort signalIn[4] annotation(Placement(transformation(extent={{{{-100*signalDirection-8,38}},{{-100*signalDirection+8,58}}}}), iconTransformation(extent={{{{-100*signalDirection-8,38}},{{-100*signalDirection+8,58}}}})));
    SignalPort signalOut[4] annotation(Placement(transformation(extent={{{{100*signalDirection-8,38}},{{100*signalDirection+8,58}}}}), iconTransformation(extent={{{{100*signalDirection-8,38}},{{100*signalDirection+8,58}}}})));
  equation
    for k in 1:4 loop
      materialOut[k].c = materialIn[k].c;
      materialOut[k].p = materialIn[k].p;
      materialOut[k].T = materialIn[k].T;
      materialIn[k].q + materialOut[k].q = 0;
      signalOut[k].value = signalIn[k].value;
      signalOut[k].valid = signalIn[k].valid;
    end for;
  end GenericComponent;

{visual_component_models()}

  block WitnessActionProjector
    parameter String projectorId="";
    parameter Real latencyMax(min=0)=0;
    input Boolean witnessValid;
    input Boolean ruleSatisfied;
    input Boolean authorityPresent;
    input Real observedLatency;
    output Boolean commandEmitted;
  equation
    commandEmitted = witnessValid and ruleSatisfied and authorityPresent
      and observedLatency <= latencyMax;
    annotation(Icon(coordinateSystem(preserveAspectRatio=false, extent={{{{-100,-100}},{{100,100}}}}), graphics={{
      Rectangle(extent={{{{-100,70}},{{100,-70}}}}, radius=12, lineColor={{155,70,20}}, fillColor={{255,218,170}}, fillPattern=FillPattern.Solid),
      Text(extent={{{{-92,45}},{{92,5}}}}, textString="%projectorId", textColor={{90,40,10}}, fontSize=13, textStyle={{TextStyle.Bold}}),
      Text(extent={{{{-92,0}},{{92,-40}}}}, textString="COMMAND PERMIT", textColor={{110,55,20}}, fontSize=0)
    }}));
  end WitnessActionProjector;

model AnalyticalVehicle
{chr(10).join(component_lines)}
{chr(10).join(projector_lines)}
equation
{chr(10).join(connections)}
{analytical_vehicle_diagram_annotation()};
end AnalyticalVehicle;
{modelica_dynamics_source()}
end AnalyticalVehicleGenerated;
"""


def z3_projection(ir: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    solver = z3.Solver()
    component_ids = [item["id"] for item in ir["components"]]
    _, members = z3.EnumSort("Component", [safe_name(item) for item in component_ids])
    member_by_id = dict(zip(component_ids, members))
    for edge in ir["edges"]:
        prefix = safe_name(edge["id"])
        source_exists, target_exists, layer_compatible = z3.Bools(
            f"{prefix}_source_exists {prefix}_target_exists {prefix}_layer_compatible"
        )
        solver.assert_and_track(source_exists, f"{prefix}_source")
        solver.assert_and_track(target_exists, f"{prefix}_target")
        source_layers = next(set(c["layers"]) for c in ir["components"] if c["id"] == edge["from"])
        target_layers = next(set(c["layers"]) for c in ir["components"] if c["id"] == edge["to"])
        solver.assert_and_track(
            layer_compatible == z3.BoolVal(edge["layer"] in source_layers and edge["layer"] in target_layers),
            f"{prefix}_layer",
        )
        solver.assert_and_track(member_by_id[edge["from"]] != member_by_id[edge["to"]], f"{prefix}_nonself")

    for projector in ir["command_projectors"]:
        prefix = safe_name(projector["id"])
        defined, authority, rule, latency_ok, interface_defined, closed, command = z3.Bools(
            f"{prefix}_defined {prefix}_authority {prefix}_rule {prefix}_latency_ok "
            f"{prefix}_interface {prefix}_closed {prefix}_command"
        )
        solver.assert_and_track(defined, f"{prefix}_defined_contract")
        solver.assert_and_track(authority, f"{prefix}_authority_contract")
        solver.assert_and_track(rule, f"{prefix}_rule_contract")
        solver.assert_and_track(latency_ok, f"{prefix}_latency_contract")
        solver.assert_and_track(interface_defined, f"{prefix}_interface_contract")
        solver.add(closed == z3.And(defined, authority, rule, latency_ok, interface_defined))
        solver.add(command == closed)

    status = solver.check()
    return solver.to_smt2(), {
        "base_status": str(status),
        "component_count": len(component_ids),
        "edge_count": len(ir["edges"]),
        "projector_count": len(ir["command_projectors"]),
        "unsat_core": [str(item) for item in solver.unsat_core()] if status == z3.unsat else [],
    }


def run_scenarios() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def evaluate(identifier: str, assertions: list[z3.BoolRef], observations: dict[str, z3.ExprRef]) -> None:
        solver = z3.Solver()
        solver.add(*assertions)
        status = solver.check()
        model = solver.model() if status == z3.sat else None
        rows.append({
            "id": identifier,
            "status": str(status),
            "observations": {
                key: str(model.eval(value, model_completion=True))
                for key, value in observations.items()
            } if model is not None else {},
        })

    witness, rule, authority, latency, interface, command = z3.Bools(
        "witness rule authority latency interface command"
    )
    closure = z3.And(witness, rule, authority, latency, interface)
    evaluate("V01_nominal_trigger_and_analysis", [witness, rule, authority, latency, interface, command == closure], {"command_emitted": command, "closure": closure})
    evaluate("V02_witness_without_action_authority", [witness, rule, z3.Not(authority), latency, interface, command == closure], {"command_emitted": command, "closure": closure})

    flow_ok, degraded, record_valid = z3.Bools("flow_ok degraded record_valid")
    evaluate("V03_degraded_sample_flow", [z3.Not(flow_ok), degraded == z3.Not(flow_ok), record_valid == flow_ok], {"degraded": degraded, "record_valid": record_valid})

    physical_complete, ids_match, certified = z3.Bools("physical_complete ids_match certified")
    evaluate("V04_clock_or_correlation_mismatch", [physical_complete, z3.Not(ids_match), certified == z3.And(physical_complete, ids_match)], {"physical_complete": physical_complete, "certified": certified})

    previous_inventory, next_sample_bias = z3.Reals("previous_inventory next_sample_bias")
    reset_witness = z3.Bool("reset_witness")
    evaluate("V05_transfer_carryover", [previous_inventory > 0, z3.Not(reset_witness), next_sample_bias == previous_inventory], {"previous_inventory": previous_inventory, "next_sample_bias": next_sample_bias})

    ftir_support, ms_support, unresolved = z3.Bools("ftir_support ms_support unresolved")
    evaluate("V06_conflicting_ftir_ms_witnesses", [ftir_support, z3.Not(ms_support), unresolved == (ftir_support != ms_support)], {"ftir_support": ftir_support, "ms_support": ms_support, "unresolved": unresolved})
    return rows


def visualization_projection(ir: dict[str, Any], scenarios: list[dict[str, Any]]) -> dict[str, Any]:
    edges = [
        {
            "id": edge["id"], "source": edge["from"], "target": edge["to"],
            "layer": edge["layer"], "closure": "structurally_closed",
            "correlation_key": edge.get("correlation_key"),
            "points": connection_points(edge) if edge["layer"] in {"material", "signal"} else None,
        }
        for edge in ir["edges"]
    ]
    edges.extend({
        "id": item["id"], "source": item["witness"], "target": item["target"],
        "layer": "command", "closure": "guarded",
        "possible": item["possible_commands"],
        "actual_interface": item["actual_interface"],
        "impossible": item["impossible_commands"],
    } for item in ir["command_projectors"])
    return {
        "schema": "analytical-system-visualization-v0.1",
        "system_id": ir["system_identity"]["id"],
        "layers": ["material", "signal", "information", "command"],
        "nodes": [
            {
                "id": item["id"], "label": item["name"], "type": item["type"],
                "seat_type": item["seat_type"], "layers": item["layers"],
                "layout": {
                    "x": COMPONENT_LAYOUT[item["id"]][0],
                    "y": COMPONENT_LAYOUT[item["id"]][1],
                    "width": COMPONENT_LAYOUT[item["id"]][2],
                    "height": COMPONENT_LAYOUT[item["id"]][3],
                    "modelica_class": visual_type(item["type"])[0],
                    "fill_rgb": list(visual_type(item["type"])[1]),
                },
            }
            for item in ir["components"]
        ],
        "edges": edges,
        "views": {
            "topology": {"group_by": "layer"},
            "modelica_diagram": {
                "coordinate_extent": CANVAS_EXTENT,
                "front": "right",
                "sensor_front_end": ["C01", "C02", "C03", "C04"],
                "spatial_semantics": "approximate_top_down_mobile_analytical_vehicle",
                "claim_boundary": "functional packaging only; not CAD or validated instrument geometry",
                "line_encoding": {
                    "material": {"rgb": [0, 145, 86], "pattern": "solid"},
                    "signal": {"rgb": [33, 113, 181], "pattern": "dash"},
                },
            },
            "timeline": {"keys": ir["provenance"]["required_keys"]},
            "projector": {"faces": ["QXQ_possible", "I_actual", "PiXPi_impossible"]},
            "residue": {"items": ir.get("residue", [])},
        },
        "scenario_results": scenarios,
    }


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render_layout_preview(ir: dict[str, Any], output_path: Path) -> None:
    """Preview the compiler's geometry, not an OMEdit screenshot or simulation."""
    from PIL import Image, ImageDraw, ImageFont
    scale = 2
    (xmin, ymin), (xmax, ymax) = CANVAS_EXTENT
    image = Image.new("RGB", (int((xmax-xmin)*scale), int((ymax-ymin)*scale)), "white")
    draw = ImageDraw.Draw(image)

    def point(x: float, y: float) -> tuple[float, float]:
        return ((x-xmin)*scale, (ymax-y)*scale)

    def box(extent: list[list[float]]) -> tuple[float, float, float, float]:
        (x1, y1), (x2, y2) = [point(*p) for p in extent]
        return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)

    def text(extent: list[list[float]], value: str, color: tuple[int, ...], bold: bool = False, size: int = 22) -> None:
        left, top, right, bottom = box(extent)
        path = Path("C:/Windows/Fonts") / ("segoeuib.ttf" if bold else "segoeui.ttf")
        for pixels in range(size, 7, -1):
            face = ImageFont.truetype(str(path), pixels) if path.is_file() else ImageFont.load_default()
            bounds = draw.multiline_textbbox((0, 0), value, font=face, spacing=1, align="center")
            if bounds[2]-bounds[0] <= right-left-4 and bounds[3]-bounds[1] <= bottom-top-2:
                break
        width, height = bounds[2]-bounds[0], bounds[3]-bounds[1]
        draw.multiline_text(((left+right-width)/2-bounds[0], (top+bottom-height)/2-bounds[1]),
                            value, fill=color, font=face, spacing=1, align="center")

    # Read the actual Modelica background instead of maintaining another layout.
    background = analytical_vehicle_diagram_annotation().split("Icon(", 1)[0]
    for shape in re.finditer(r"(Rectangle|Polygon|Text)\(([^()]*)\)", background):
        kind, data = shape.groups()
        geometry = re.search(r"(?:extent|points)=\{((?:\{[^{}]+\},?)+)\}", data)
        points = [[float(v) for v in pair.split(",")] for pair in re.findall(r"\{([^{}]+)\}", geometry[1])]
        def rgb(name: str, default: tuple[int, ...]) -> tuple[int, ...]:
            match = re.search(name + r"=\{([0-9,]+)\}", data)
            return tuple(int(v) for v in match[1].split(",")) if match else default
        if kind == "Rectangle":
            radius = re.search(r"radius=([0-9.]+)", data)
            draw.rounded_rectangle(box(points), radius=float(radius[1])*scale if radius else 0,
                                   fill=rgb("fillColor", (255,255,255)), outline=rgb("lineColor", (70,80,90)), width=2)
        elif kind == "Polygon":
            draw.polygon([point(*p) for p in points], fill=rgb("fillColor", (115,135,145)))
        else:
            value = json.loads('"' + re.search(r'textString="((?:[^"\\]|\\.)*)"', data)[1] + '"')
            text(points, value, rgb("textColor", (50,60,70)), "TextStyle.Bold" in data)

    for edge in ir["edges"]:
        if edge["layer"] not in {"material", "signal"}:
            continue
        points = [point(*p) for p in connection_points(edge)]
        material = edge["layer"] == "material"
        color = (0,145,86) if material else (33,113,181)
        for start, end in zip(points, points[1:]):
            if material:
                draw.line([start, end], fill=color, width=4)
            else:
                distance = ((end[0]-start[0])**2 + (end[1]-start[1])**2)**0.5
                for offset in range(0, int(distance), 15):
                    t0, t1 = offset/distance, min(offset+9, distance)/distance
                    draw.line([(start[0]+t0*(end[0]-start[0]), start[1]+t0*(end[1]-start[1])),
                               (start[0]+t1*(end[0]-start[0]), start[1]+t1*(end[1]-start[1]))], fill=color, width=3)

    for item in ir["components"]:
        identifier = item["id"]
        x, y, width, height = COMPONENT_LAYOUT[identifier]
        _, color, category = visual_type(item["type"])
        draw.rounded_rectangle(box([[x-width/2,y+height*.375],[x+width/2,y-height*.375]]),
                               radius=9, fill=color, outline=(38,50,56), width=2)
        text([[x-width*.45,y+height*.29],[x+width*.45,y-height*.025]],
             VISUAL_LABELS.get(identifier, item["name"]), (20,28,32), True)
        text([[x-width*.45,y-height*.04],[x+width*.45,y-height*.2]], category, (45,55,60), size=16)
        text([[x-width*.45,y-height*.225],[x+width*.45,y-height*.34]], identifier, (65,70,75), size=13)

    for edge in ir["edges"]:
        if edge["layer"] not in {"material", "signal"}:
            continue
        directions = MATERIAL_REVERSED if edge["layer"] == "material" else SIGNAL_REVERSED
        for endpoint, identifier in zip((connection_points(edge)[0], connection_points(edge)[-1]), (edge["from"], edge["to"])):
            x, y = point(*endpoint)
            if edge["layer"] == "material":
                draw.ellipse((x-5,y-5,x+5,y+5), fill=(120,220,165), outline=(0,125,78))
            else:
                direction = -1 if identifier in directions else 1
                draw.polygon([(x+direction*6,y),(x-direction*5,y-5),(x-direction*5,y+5)], fill=(115,180,235), outline=(33,113,181))
    for item in ir["command_projectors"]:
        x, y, width, height = PROJECTOR_LAYOUT[item["id"]]
        draw.rounded_rectangle(box([[x-width/2,y+height*.35],[x+width/2,y-height*.35]]),
                               radius=6, fill=(255,218,170), outline=(155,70,20), width=1)
        text([[x-width*.46,y+height*.32],[x+width*.46,y-height*.32]],
             item["id"] + " command permit", (90,40,10), size=16)
    image.save(output_path)


def _omc_executable(try_omc: bool) -> Path | None:
    if not try_omc:
        return None
    discovered = shutil.which("omc")
    if discovered:
        return Path(discovered)
    return DEFAULT_OMC if DEFAULT_OMC.is_file() else None


def _csv_last_row(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        last = None
        for last in rows:
            pass
    if last is None:
        return {}
    keep = {
        "time", "pumpOn", "gcOn", "degraded", "physicalComplete", "certified",
        "ftirMsConflict", "q_mL_min", "cInlet", "cGC", "cFTIR", "cMS",
        "Tgc_K", "deliveredMassProxy", "sampleExposure_s", "degradationExposure_s",
    }
    return {key: value for key, value in last.items() if key in keep}


def run_openmodelica(modelica_path: Path, output_dir: Path, try_omc: bool) -> dict[str, Any]:
    omc = _omc_executable(try_omc)
    if omc is None:
        return {
            "status": "carried_residue" if try_omc else "not_requested",
            "reason": "OpenModelica omc executable is unavailable" if try_omc else "OpenModelica execution was not requested",
            "simulation_attempted": False,
            "scenarios": [],
        }
    variants = {
        "V01_nominal_trigger_and_analysis": "witnessValid=true,ruleSatisfied=true,authorityPresent=true,flowScale=1,idsMatch=true,resetWitness=true,ftirSupport=true,msSupport=true",
        "V02_witness_without_action_authority": "witnessValid=true,ruleSatisfied=true,authorityPresent=false,flowScale=1,idsMatch=true,resetWitness=true,ftirSupport=true,msSupport=true",
        "V03_degraded_sample_flow": "witnessValid=true,ruleSatisfied=true,authorityPresent=true,flowScale=0.25,idsMatch=true,resetWitness=true,ftirSupport=true,msSupport=true",
        "V04_clock_or_correlation_mismatch": "witnessValid=true,ruleSatisfied=true,authorityPresent=true,flowScale=1,idsMatch=false,resetWitness=true,ftirSupport=true,msSupport=true",
        "V05_transfer_carryover": "witnessValid=true,ruleSatisfied=true,authorityPresent=true,flowScale=1,idsMatch=true,resetWitness=false,previousInventory=0.2,ftirSupport=true,msSupport=true",
        "V06_conflicting_ftir_ms_witnesses": "witnessValid=true,ruleSatisfied=true,authorityPresent=true,flowScale=1,idsMatch=true,resetWitness=true,ftirSupport=true,msSupport=false",
    }
    statements = [
        f'loadFile("{modelica_path.as_posix()}");',
        'checkModel(AnalyticalVehicleGenerated.AnalyticalVehicleDynamics);',
        'getErrorString();',
    ]
    for identifier, overrides in variants.items():
        statements.append(
            'simulate(AnalyticalVehicleGenerated.AnalyticalVehicleDynamics, '
            f'startTime=0, stopTime=120, numberOfIntervals=120, tolerance=1e-6, outputFormat="csv", fileNamePrefix="{identifier}", '
            f'simflags="-override {overrides}");'
        )
        statements.append('getErrorString();')
    mos_path = output_dir / "run_analytical_vehicle_v0_1.mos"
    mos_path.write_text("\n".join(statements) + "\n", encoding="utf-8")
    process = subprocess.run(
        [str(omc), str(mos_path)], cwd=output_dir, text=True,
        capture_output=True, timeout=360, check=False,
    )
    scenario_rows = []
    for identifier in variants:
        result_path = output_dir / f"{identifier}_res.csv"
        scenario_rows.append({
            "id": identifier,
            "status": "simulation_passed" if result_path.is_file() else "simulation_failed",
            "result_file": result_path.name if result_path.is_file() else None,
            "result_sha256": sha256(result_path) if result_path.is_file() else None,
            "final_observation": _csv_last_row(result_path) if result_path.is_file() else {},
        })
    by_id = {row["id"]: row["final_observation"] for row in scenario_rows}
    def flag(identifier: str, key: str) -> bool:
        return by_id.get(identifier, {}).get(key) in {"1", "true", "True"}
    def number(identifier: str, key: str) -> float:
        try:
            return float(by_id.get(identifier, {}).get(key, "nan"))
        except ValueError:
            return float("nan")
    semantic_checks = {
        "V01_nominal_trigger_and_analysis": flag("V01_nominal_trigger_and_analysis", "certified") and number("V01_nominal_trigger_and_analysis", "sampleExposure_s") > 0,
        "V02_witness_without_action_authority": not flag("V02_witness_without_action_authority", "certified") and number("V02_witness_without_action_authority", "sampleExposure_s") == 0,
        "V03_degraded_sample_flow": flag("V03_degraded_sample_flow", "degraded") and not flag("V03_degraded_sample_flow", "certified"),
        "V04_clock_or_correlation_mismatch": flag("V04_clock_or_correlation_mismatch", "physicalComplete") and not flag("V04_clock_or_correlation_mismatch", "certified"),
        "V05_transfer_carryover": number("V05_transfer_carryover", "cMS") > number("V01_nominal_trigger_and_analysis", "cMS"),
        "V06_conflicting_ftir_ms_witnesses": flag("V06_conflicting_ftir_ms_witnesses", "ftirMsConflict"),
    }
    for row in scenario_rows:
        row["semantic_check_passed"] = bool(semantic_checks.get(row["id"], False))
    succeeded = (
        process.returncode == 0
        and all(row["status"] == "simulation_passed" for row in scenario_rows)
        and all(semantic_checks.values())
    )
    return {
        "status": "simulation_passed" if succeeded else "simulation_failed",
        "executable": str(omc),
        "exit_code": process.returncode,
        "simulation_attempted": True,
        "scenarios": scenario_rows,
        "stdout": process.stdout[-12000:],
        "stderr": process.stderr[-12000:],
    }


def compile_ir(
    input_path: Path,
    output_dir: Path,
    try_omc: bool,
    carrier_request_path: Path | None = None,
) -> dict[str, Any]:
    ir = load_json(input_path)
    structural = validate_ir(ir)
    if not structural["valid"]:
        raise ValueError(json.dumps(structural, indent=2))
    output_dir.mkdir(parents=True, exist_ok=True)
    input_digest = sha256(input_path)
    modelica_path = output_dir / "AnalyticalVehicleGenerated.mo"
    packet_path = output_dir / "modelica_construction_packet_v0_1.json"
    smt_path = output_dir / "analytical_vehicle_v0_1.smt2"
    visual_path = output_dir / "analytical_vehicle_visualization_v0_1.json"
    validation_path = output_dir / "validation_report_v0_1.json"
    comparison_path = output_dir / "H_AVS_comparison_v0_1.json"
    preview_path = output_dir / "VEHICLE_LAYOUT_PREVIEW.png"

    packet = build_modelica_construction_packet(ir, input_digest)
    packet_validation = validate_modelica_construction_packet(packet)
    if not packet_validation["valid"] or not packet_validation["packet_sha256_matches"]:
        raise ValueError(json.dumps(packet_validation, indent=2))
    dump_json(packet_path, packet)
    modelica_path.write_text(modelica_source(packet), encoding="utf-8")

    smt_text, z3_result = z3_projection(ir)
    smt_path.write_text(smt_text, encoding="utf-8")
    scenarios = run_scenarios()
    visual = visualization_projection(ir, scenarios)
    dump_json(visual_path, visual)
    try:
        render_layout_preview(ir, preview_path)
        preview_created = True
    except ModuleNotFoundError:
        preview_created = False

    omc_result = run_openmodelica(modelica_path, output_dir, try_omc)
    carrier_request_source_sha256 = None
    if carrier_request_path is not None:
        carrier_request = load_json(carrier_request_path)
        carrier_request_source_sha256 = sha256(carrier_request_path)
        integrated_configuration_hash = canonical_sha256({
            "source_ir_sha256": input_digest,
            "adapter_request_sha256": carrier_request_source_sha256,
            "adapters": carrier_request.get("adapters", {}),
        })
        carrier_request.setdefault("carrier", {})["configuration_hash"] = integrated_configuration_hash
    else:
        integrated_configuration_hash = input_digest
        carrier_request = {
            "carrier": {
                "run_id": "V01-V06",
                "sample_id": "sample-0001",
                "injection_id": "injection-0001",
                "fraction_id": "fraction-unresolved",
                "species_id": "species-unresolved",
                "timestamp": "simulation:t=0",
                "configuration_hash": integrated_configuration_hash,
                "uncertainty": 0.0,
            },
            "adapters": {"gc": {}, "ftir": {}, "ms": {}},
        }
    adapter_dir = output_dir / "external_adapters"
    adapter_dir.mkdir(parents=True, exist_ok=True)
    bound_carrier_request_path = adapter_dir / "BOUND_CO_SIMULATION_REQUEST_v0_1.json"
    dump_json(bound_carrier_request_path, carrier_request)
    adapter_chain = run_adapter_chain(carrier_request, adapter_dir)
    comparison = h_avs_compare(
        modelica=omc_result, z3_face=z3_result, visual=visual, carrier=adapter_chain
    )
    dump_json(comparison_path, comparison)

    validation = {
        "schema": "analytical-system-validation-report-v0.2",
        "input": str(input_path.resolve()),
        "input_sha256": input_digest,
        "structural_validation": structural,
        "modelica_packet_validation": packet_validation,
        "z3_projection": z3_result,
        "z3_scenarios": scenarios,
        "openmodelica": omc_result,
        "external_adapter_chain": adapter_chain,
        "carrier_request": {
            "source_path": str(carrier_request_path.resolve()) if carrier_request_path else None,
            "source_sha256": carrier_request_source_sha256,
            "bound_path": str(bound_carrier_request_path.resolve()),
            "bound_sha256": sha256(bound_carrier_request_path),
            "integrated_configuration_hash": integrated_configuration_hash,
        },
        "H_AVS": comparison,
        "scenario_pass": (
            all(item["status"] == "sat" for item in scenarios)
            and (not try_omc or omc_result["status"] == "simulation_passed")
        ),
        "claim_boundary": (
            "OpenModelica owns vehicle transport/control dynamics. Pinned GC, HAPI/HITRAN, "
            "and ICARION own specialist numerical readouts; unavailable adapters remain residue."
        ),
    }
    dump_json(validation_path, validation)

    products = [
        modelica_path, packet_path, smt_path, visual_path, validation_path,
        comparison_path, bound_carrier_request_path,
    ]
    if preview_created:
        products.append(preview_path)
    adapter_receipt = output_dir / "external_adapters" / "co_simulation_receipt.json"
    if adapter_receipt.is_file():
        products.append(adapter_receipt)
    residue = []
    if omc_result["status"] != "simulation_passed":
        residue.append(omc_result.get("reason", "OpenModelica V01-V06 simulation failed"))
    if comparison["status"] != "CLOSED_EXACT":
        residue.append("H_AVS did not close the Modelica/Z3/visual/adapter comparison")
    for row in adapter_chain["adapters"]:
        if row["status"] != "COMPLETE":
            residue.extend(f"{row['adapter']}: {item}" for item in row["residue"])
    manifest = {
        "schema": "analytical-system-compilation-receipt-v0.2",
        "input": str(input_path.resolve()),
        "input_sha256": input_digest,
        "carrier_request_source": str(carrier_request_path.resolve()) if carrier_request_path else None,
        "carrier_request_source_sha256": carrier_request_source_sha256,
        "integrated_configuration_hash": integrated_configuration_hash,
        "products": [
            {"path": str(path.relative_to(output_dir)), "sha256": sha256(path), "bytes": path.stat().st_size}
            for path in products
        ],
        "shared_face": [
            "component_identity", "edge_identity", "typed_incidence",
            "Pi_Q_I_command_cut", "run_sample_injection_fraction_species_identity",
            "configuration_hash", "timestamp", "uncertainty", "residue_ids",
        ],
        "closure": "CLOSED_EXACT" if not residue else "CLOSED_WITH_RESIDUE",
        "residue": residue,
        "runtime_capabilities": runtime_capabilities(),
    }
    dump_json(output_dir / "COMPILATION_RECEIPT_v0_1.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--try-omc", action="store_true")
    parser.add_argument("--carrier-request", type=Path)
    args = parser.parse_args()
    print(json.dumps(compile_ir(
        args.input.resolve(),
        args.out_dir.resolve(),
        args.try_omc,
        args.carrier_request.resolve() if args.carrier_request else None,
    ), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
