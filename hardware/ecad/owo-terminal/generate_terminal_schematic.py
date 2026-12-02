"""Deterministic generator for the OwO Terminal S1-Audio (V3) 4-sheet Fusion Electronics schematic.

Generates:
  - hardware/ecad/owo-terminal/OwO-Terminal-S1-Audio-V3.sch (EAGLE 9.6.2 / Fusion Electronics XML)
  - hardware/ecad/owo-terminal/schematic-verification-report.md (auto-derived BOM and electrical audit)

All placed components are embedded verbatim from hardware/ecad/libraries/OwO-Custom-Parts.lbr.
"""

from __future__ import annotations

import collections
import copy
import dataclasses
import hashlib
import json
import math
import pathlib
import xml.etree.ElementTree as ET


REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[3]
LIBRARY_PATH = REPOSITORY_ROOT / "hardware" / "ecad" / "libraries" / "OwO-Custom-Parts.lbr"
OUTPUT_DIRECTORY = pathlib.Path(__file__).resolve().parent
SCHEMATIC_OUTPUT_PATH = OUTPUT_DIRECTORY / "OwO-Terminal-S1-Audio-V3.sch"
REPORT_OUTPUT_PATH = OUTPUT_DIRECTORY / "schematic-verification-report.md"
FUSION_SIGNOFF_PATH = OUTPUT_DIRECTORY / "fusion-signoff.json"

SUPPLY_NET_BY_DEVICESET: dict[str, str] = {
    "SUPPLY_GROUND_GND": "GND",
    "SUPPLY_USB_HOST_5V_VBUS": "USB_HOST_5V_VBUS",
    "SUPPLY_SYSTEM_3V3": "SYSTEM_3V3",
    "SUPPLY_USB_PORT1_5V_VBUS": "USB_PORT1_5V_VBUS",
    "SUPPLY_POGO_DOCK_PORT4_5V_VBUS": "POGO_DOCK_PORT4_5V_VBUS",
    "SUPPLY_DISPLAY_LOGIC_3V3": "DISPLAY_LOGIC_3V3",
    "SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD": "DISPLAY_POSITIVE_3V6_ELVDD",
    "SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS": "DISPLAY_NEGATIVE_3V6_ELVSS",
    "SUPPLY_AUDIO_AMPLIFIER_5V": "AUDIO_AMPLIFIER_5V",
}

CAPACITOR_MICROFARAD_BY_DEVICESET: dict[str, float] = {
    "CAPACITOR_0603_15PF": 0.000015,
    "CAPACITOR_0603_27PF": 0.000027,
    "CAPACITOR_0603_100NF": 0.1,
    "CAPACITOR_0603_1UF": 1.0,
    "CAPACITOR_0603_2UF2": 2.2,
    "CAPACITOR_0603_4UF7": 4.7,
    "CAPACITOR_0603_10UF": 10.0,
    "CAPACITOR_0805_22UF": 22.0,
}

NET_CLASS_DEFAULT = 0
NET_CLASS_POWER = 1
NET_CLASS_USB_DIFF = 2
NET_CLASS_QSPI = 3
NET_CLASS_AUDIO = 4


@dataclasses.dataclass
class PartRecord:
    """Schematic part definition referencing an OwO-Custom-Parts deviceset."""

    name: str
    deviceset: str
    value: str | None = None


@dataclasses.dataclass
class NetData:
    """Per-sheet net class assignment and segment elements."""

    net_class: int
    segments: list[ET.Element] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class SheetData:
    """Container for one modular schematic sheet."""

    title: str
    subtitle: str
    plain: list[ET.Element] = dataclasses.field(default_factory=list)
    instances: list[ET.Element] = dataclasses.field(default_factory=list)
    nets: collections.OrderedDict[str, NetData] = dataclasses.field(default_factory=collections.OrderedDict)


def format_millimeters(value: float) -> str:
    """Format finite schematic coordinates on the mm grid without trailing zeros."""
    if not math.isfinite(value):
        raise ValueError(f"Schematic coordinate must be finite, got {value!r}")
    rounded = round(value, 4)
    if abs(rounded) < 1e-6:
        return "0"
    return f"{rounded:.4f}".rstrip("0").rstrip(".")


def rotate_xy(x: float, y: float, rotation: str) -> tuple[float, float]:
    """Apply EAGLE orthogonal rotation (R0, R90, R180, R270) to local symbol coordinates."""
    if rotation == "R0":
        return (x, y)
    if rotation == "R90":
        return (-y, x)
    if rotation == "R180":
        return (-x, -y)
    if rotation == "R270":
        return (y, -x)
    raise ValueError(f"Unsupported EAGLE rotation: {rotation!r}")


def base_outward_vector(pin_rotation: str) -> tuple[float, float]:
    """Return unit vector pointing away from the symbol body at a pin connection point."""
    vectors = {
        "R0": (-1.0, 0.0),
        "R180": (1.0, 0.0),
        "R90": (0.0, -1.0),
        "R270": (0.0, 1.0),
    }
    if pin_rotation not in vectors:
        raise ValueError(f"Unsupported EAGLE pin rotation: {pin_rotation!r}")
    return vectors[pin_rotation]


def supply_rotation_for_outward_vector(supply_deviceset: str, dx: float, dy: float) -> str:
    """Return instance rotation so the supply symbol stem extends strictly outward along (dx, dy)."""
    is_ground = supply_deviceset == "SUPPLY_GROUND_GND"
    if dx < -0.5:
        return "R270" if is_ground else "R90"
    if dx > 0.5:
        return "R90" if is_ground else "R270"
    if dy < -0.5:
        return "R0" if is_ground else "R180"
    if dy > 0.5:
        return "R180" if is_ground else "R0"
    raise ValueError(f"Invalid outward unit vector for supply symbol: ({dx}, {dy})")


class SchematicBuilder:
    """Deterministic EAGLE 9.6.2 / Fusion Electronics 4-sheet schematic builder backed by OwO-Custom-Parts.lbr."""

    def __init__(self, library_path: pathlib.Path, sheet_specs: list[tuple[str, str]]) -> None:
        self.library_tree = ET.parse(library_path)
        self.library_root = self.library_tree.getroot()
        library_element = self.library_root.find("./drawing/library")
        if library_element is None:
            raise RuntimeError(f"Invalid EAGLE library XML (missing drawing/library): {library_path}")
        self.library_element = library_element

        self.packages_by_name = {
            package.attrib["name"]: package for package in self.library_element.findall("./packages/package")
        }
        self.symbols_by_name = {
            symbol.attrib["name"]: symbol for symbol in self.library_element.findall("./symbols/symbol")
        }
        self.devicesets_by_name = {
            deviceset.attrib["name"]: deviceset for deviceset in self.library_element.findall("./devicesets/deviceset")
        }

        self.used_devicesets: set[str] = set()
        self.parts: list[PartRecord] = []
        self.deviceset_by_part: dict[str, str] = {}
        self.sheets: list[SheetData] = [SheetData(title=title, subtitle=subtitle) for title, subtitle in sheet_specs]
        self.instance_pose: dict[tuple[int, str], tuple[float, float, str]] = {}
        self.supply_counter = 0

        for index, (title, subtitle) in enumerate(sheet_specs):
            self._add_sheet_frame(index, index + 1, len(sheet_specs), title, subtitle)

    def _add_sheet_frame(
        self, sheet_index: int, sheet_number: int, total_sheets: int, title: str, subtitle: str
    ) -> None:
        plain = self.sheets[sheet_index].plain
        width_mm, height_mm = 419.1, 297.18
        for x1, y1, x2, y2 in [
            (0.0, 0.0, width_mm, 0.0),
            (width_mm, 0.0, width_mm, height_mm),
            (width_mm, height_mm, 0.0, height_mm),
            (0.0, height_mm, 0.0, 0.0),
        ]:
            plain.append(
                ET.Element(
                    "wire",
                    {
                        "x1": format_millimeters(x1),
                        "y1": format_millimeters(y1),
                        "x2": format_millimeters(x2),
                        "y2": format_millimeters(y2),
                        "width": "0.254",
                        "layer": "97",
                    },
                )
            )
        block_x1, block_y1, block_x2, block_y2 = 289.56, 0.0, width_mm, 25.4
        for x1, y1, x2, y2 in [
            (block_x1, block_y1, block_x1, block_y2),
            (block_x1, block_y2, block_x2, block_y2),
            (block_x1, 12.7, block_x2, 12.7),
        ]:
            plain.append(
                ET.Element(
                    "wire",
                    {
                        "x1": format_millimeters(x1),
                        "y1": format_millimeters(y1),
                        "x2": format_millimeters(x2),
                        "y2": format_millimeters(y2),
                        "width": "0.2032",
                        "layer": "97",
                    },
                )
            )
        self._add_text(
            sheet_index,
            block_x1 + 2.54,
            17.78,
            f"OwO Terminal S1-Audio (V3) — Sheet {sheet_number}/{total_sheets}",
            2.54,
        )
        self._add_text(sheet_index, block_x1 + 2.54, 7.62, title, 2.032)
        self._add_text(sheet_index, block_x1 + 2.54, 2.54, subtitle, 1.524)

    def _add_text(self, sheet_index: int, x: float, y: float, content: str, size: float = 1.778) -> None:
        text_element = ET.Element(
            "text",
            {
                "x": format_millimeters(x),
                "y": format_millimeters(y),
                "size": format_millimeters(size),
                "layer": "97",
            },
        )
        text_element.text = content
        self.sheets[sheet_index].plain.append(text_element)

    def add_subblock_frame(
        self, sheet_index: int, x1: float, y1: float, x2: float, y2: float, title: str
    ) -> None:
        """Draw a dashed functional sub-block outline and heading on layer 97 Info."""
        plain = self.sheets[sheet_index].plain
        for a, b, c, d in [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]:
            plain.append(
                ET.Element(
                    "wire",
                    {
                        "x1": format_millimeters(a),
                        "y1": format_millimeters(b),
                        "x2": format_millimeters(c),
                        "y2": format_millimeters(d),
                        "width": "0.1524",
                        "layer": "97",
                        "style": "shortdash",
                    },
                )
            )
        self._add_text(sheet_index, x1 + 2.54, y2 - 3.81, title, 2.032)

    def add_note(self, sheet_index: int, x: float, y: float, note: str) -> None:
        """Place a schematic engineering note on layer 97 Info."""
        self._add_text(sheet_index, x, y, note, 1.524)

    def add_part(
        self,
        refdes: str,
        deviceset: str,
        sheet_index: int,
        x: float,
        y: float,
        rotation: str = "R0",
        value: str | None = None,
    ) -> str:
        """Place a component instance from OwO-Custom-Parts on the specified sheet."""
        if deviceset not in self.devicesets_by_name:
            raise KeyError(f"Unknown deviceset in OwO-Custom-Parts.lbr: {deviceset}")
        if refdes in self.deviceset_by_part:
            raise ValueError(f"Duplicate RefDes: {refdes}")
        self.used_devicesets.add(deviceset)
        self.deviceset_by_part[refdes] = deviceset
        self.parts.append(PartRecord(name=refdes, deviceset=deviceset, value=value))

        instance_attributes = {
            "part": refdes,
            "gate": "G$1",
            "x": format_millimeters(x),
            "y": format_millimeters(y),
        }
        if rotation != "R0":
            instance_attributes["rot"] = rotation
        self.sheets[sheet_index].instances.append(ET.Element("instance", instance_attributes))
        self.instance_pose[(sheet_index, refdes)] = (x, y, rotation)
        return refdes

    def pin_world_pose(self, sheet_index: int, part_name: str, pin_name: str) -> tuple[float, float, float, float]:
        """Return (world_x, world_y, outward_dx, outward_dy) for a placed part pin."""
        instance_x, instance_y, instance_rotation = self.instance_pose[(sheet_index, part_name)]
        deviceset_name = self.deviceset_by_part[part_name]
        deviceset_element = self.devicesets_by_name[deviceset_name]
        gate = deviceset_element.find("./gates/gate")
        if gate is None:
            raise RuntimeError(f"Deviceset {deviceset_name} in OwO-Custom-Parts.lbr has no gate element")
        symbol_element = self.symbols_by_name[gate.attrib["symbol"]]
        for pin in symbol_element.findall("./pin"):
            if pin.attrib["name"] == pin_name:
                pin_x = float(pin.attrib["x"])
                pin_y = float(pin.attrib["y"])
                pin_rotation = pin.attrib.get("rot", "R0")
                rotated_x, rotated_y = rotate_xy(pin_x, pin_y, instance_rotation)
                base_dx, base_dy = base_outward_vector(pin_rotation)
                outward_dx, outward_dy = rotate_xy(base_dx, base_dy, instance_rotation)
                return (round(instance_x + rotated_x, 4), round(instance_y + rotated_y, 4), outward_dx, outward_dy)
        raise KeyError(f"Pin {pin_name} not found on {part_name} ({deviceset_name})")

    def _get_or_create_net(self, sheet_index: int, net_name: str, net_class: int) -> NetData:
        nets = self.sheets[sheet_index].nets
        if net_name not in nets:
            nets[net_name] = NetData(net_class=net_class)
            return nets[net_name]
        existing = nets[net_name]
        if existing.net_class == NET_CLASS_DEFAULT and net_class != NET_CLASS_DEFAULT:
            existing.net_class = net_class
        elif net_class != NET_CLASS_DEFAULT and existing.net_class != net_class:
            raise ValueError(
                f"Conflicting net classes on sheet {sheet_index + 1} net {net_name}: "
                f"{existing.net_class} vs {net_class}"
            )
        return existing

    def add_segment(
        self,
        sheet_index: int,
        net_name: str,
        net_class: int,
        pinrefs: list[tuple[str, str]],
        wires: list[tuple[float, float, float, float]],
        label: tuple[float, float, bool] | None = None,
        junctions: list[tuple[float, float]] | None = None,
    ) -> None:
        """Append one wired net segment with pinrefs, optional junctions, and optional net label."""
        segment = ET.Element("segment")
        for part_name, pin_name in pinrefs:
            segment.append(ET.Element("pinref", {"part": part_name, "gate": "G$1", "pin": pin_name}))
        for x1, y1, x2, y2 in wires:
            if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
                continue
            segment.append(
                ET.Element(
                    "wire",
                    {
                        "x1": format_millimeters(x1),
                        "y1": format_millimeters(y1),
                        "x2": format_millimeters(x2),
                        "y2": format_millimeters(y2),
                        "width": "0.1524",
                        "layer": "91",
                    },
                )
            )
        if junctions:
            for junction_x, junction_y in junctions:
                segment.append(
                    ET.Element(
                        "junction",
                        {"x": format_millimeters(junction_x), "y": format_millimeters(junction_y)},
                    )
                )
        if label is not None:
            label_x, label_y, is_xref = label
            label_attributes = {
                "x": format_millimeters(label_x),
                "y": format_millimeters(label_y),
                "size": "1.27",
                "layer": "95",
            }
            if is_xref:
                label_attributes["xref"] = "yes"
            segment.append(ET.Element("label", label_attributes))
        self._get_or_create_net(sheet_index, net_name, net_class).segments.append(segment)

    def attach_supply(
        self,
        sheet_index: int,
        part_name: str,
        pin_name: str,
        supply_deviceset: str,
        stub_length: float = 5.08,
    ) -> None:
        """Attach a dedicated supply symbol along the pin's outward axis with zero vertical jog."""
        net_name = SUPPLY_NET_BY_DEVICESET[supply_deviceset]
        world_x, world_y, outward_dx, outward_dy = self.pin_world_pose(sheet_index, part_name, pin_name)
        self.supply_counter += 1
        supply_refdes = f"SUP{self.supply_counter}"

        supply_x = round(world_x + outward_dx * stub_length, 4)
        supply_y = round(world_y + outward_dy * stub_length, 4)
        rotation = supply_rotation_for_outward_vector(supply_deviceset, outward_dx, outward_dy)
        self.add_part(supply_refdes, supply_deviceset, sheet_index, supply_x, supply_y, rotation=rotation)
        self.add_segment(
            sheet_index,
            net_name,
            NET_CLASS_POWER,
            [(part_name, pin_name), (supply_refdes, net_name)],
            [(world_x, world_y, supply_x, supply_y)],
        )

    def attach_supply_to_pins(
        self,
        sheet_index: int,
        pins: list[tuple[str, str]],
        supply_deviceset: str,
        stub_length: float = 5.08,
    ) -> None:
        """Attach a shared bus wire and outward-pointing supply symbol within the pins' vertical span."""
        if not pins:
            raise ValueError("attach_supply_to_pins requires at least one (part, pin) pair")
        if len(pins) == 1:
            self.attach_supply(sheet_index, pins[0][0], pins[0][1], supply_deviceset, stub_length)
            return
        net_name = SUPPLY_NET_BY_DEVICESET[supply_deviceset]
        poses = [self.pin_world_pose(sheet_index, part_name, pin_name) for part_name, pin_name in pins]
        first_x, _, first_dx, _ = poses[0]
        if abs(first_dx) < 0.5:
            raise ValueError(f"attach_supply_to_pins expects horizontal pins, got outward_dx={first_dx}")
        for (part_name, pin_name), (world_x, _, outward_dx, _) in zip(pins, poses):
            if abs(world_x - first_x) > 1e-3 or abs(outward_dx - first_dx) > 1e-3:
                raise ValueError(
                    f"Pin {part_name}.{pin_name} does not share vertical column/direction with {pins[0]}"
                )

        bus_x = round(first_x + first_dx * stub_length, 4)
        pin_ys = [pose[1] for pose in poses]
        y_min, y_max = min(pin_ys), max(pin_ys)
        tap_y = y_min if supply_deviceset == "SUPPLY_GROUND_GND" else y_max
        supply_x = round(bus_x + first_dx * 2.54, 4)
        rotation = supply_rotation_for_outward_vector(supply_deviceset, first_dx, 0.0)

        self.supply_counter += 1
        supply_refdes = f"SUP{self.supply_counter}"
        self.add_part(supply_refdes, supply_deviceset, sheet_index, supply_x, tap_y, rotation=rotation)

        # Keep vertical bus wire first so branch endpoints land on it cleanly when replayed into Fusion.
        wires: list[tuple[float, float, float, float]] = [(bus_x, y_min, bus_x, y_max)]
        junctions: list[tuple[float, float]] = [(bus_x, tap_y)]
        for world_x, world_y, _, _ in poses:
            wires.append((world_x, world_y, bus_x, world_y))
            if y_min + 1e-3 < world_y < y_max - 1e-3:
                junctions.append((bus_x, world_y))
        wires.append((bus_x, tap_y, supply_x, tap_y))
        pinrefs = list(pins) + [(supply_refdes, net_name)]
        self.add_segment(sheet_index, net_name, NET_CLASS_POWER, pinrefs, wires, junctions=junctions)

    def stub_net(
        self,
        sheet_index: int,
        part_name: str,
        pin_name: str,
        net_name: str,
        net_class: int = NET_CLASS_DEFAULT,
        stub_length: float = 7.62,
        xref: bool = False,
    ) -> None:
        """Connect a pin to a named signal net with an outward stub wire and net label."""
        world_x, world_y, outward_dx, outward_dy = self.pin_world_pose(sheet_index, part_name, pin_name)
        end_x = round(world_x + outward_dx * stub_length, 4)
        end_y = round(world_y + outward_dy * stub_length, 4)
        label_x = min(world_x, end_x) + 1.27 if abs(outward_dx) > 0.5 else end_x + 0.635
        label_y = end_y + 0.635 if abs(outward_dx) > 0.5 else min(world_y, end_y) + 1.27
        self.add_segment(
            sheet_index,
            net_name,
            net_class,
            [(part_name, pin_name)],
            [(world_x, world_y, end_x, end_y)],
            label=(label_x, label_y, xref),
        )

    def place_shunt_passive(
        self,
        sheet_index: int,
        refdes: str,
        deviceset: str,
        x: float,
        y: float,
        top_net: str,
        bottom_net: str = "GND",
        top_supply: str | None = None,
        bottom_supply: str | None = "SUPPLY_GROUND_GND",
        net_class: int = NET_CLASS_DEFAULT,
        top_xref: bool = False,
    ) -> None:
        """Place a vertical (R270) shunt capacitor or resistor (TERMINAL_1 top, TERMINAL_2 bottom)."""
        self.add_part(refdes, deviceset, sheet_index, x, y, rotation="R270")
        if top_supply is not None:
            self.attach_supply(sheet_index, refdes, "TERMINAL_1", top_supply, stub_length=2.54)
        else:
            self.stub_net(
                sheet_index, refdes, "TERMINAL_1", top_net, net_class=net_class, stub_length=5.08, xref=top_xref
            )
        if bottom_supply is not None:
            self.attach_supply(sheet_index, refdes, "TERMINAL_2", bottom_supply, stub_length=2.54)
        else:
            self.stub_net(sheet_index, refdes, "TERMINAL_2", bottom_net, net_class=net_class, stub_length=5.08)

    def place_series_passive(
        self,
        sheet_index: int,
        refdes: str,
        deviceset: str,
        x: float,
        y: float,
        left_net: str,
        right_net: str,
        right_supply: str | None = None,
        net_class: int = NET_CLASS_DEFAULT,
        left_xref: bool = False,
        right_xref: bool = False,
        pin1: str = "TERMINAL_1",
        pin2: str = "TERMINAL_2",
    ) -> None:
        """Place a horizontal (R0) series resistor, capacitor, or inductor."""
        self.add_part(refdes, deviceset, sheet_index, x, y, rotation="R0")
        self.stub_net(sheet_index, refdes, pin1, left_net, net_class=net_class, stub_length=5.08, xref=left_xref)
        if right_supply is not None:
            self.attach_supply(sheet_index, refdes, pin2, right_supply, stub_length=2.54)
        else:
            self.stub_net(
                sheet_index, refdes, pin2, right_net, net_class=net_class, stub_length=5.08, xref=right_xref
            )

    def _validate_cross_sheet_net_classes(self) -> None:
        seen_classes: dict[str, int] = {}
        for sheet_data in self.sheets:
            for net_name, net_data in sheet_data.nets.items():
                if net_name not in seen_classes:
                    seen_classes[net_name] = net_data.net_class
                elif seen_classes[net_name] != net_data.net_class:
                    raise ValueError(
                        f"Cross-sheet net class mismatch for {net_name}: "
                        f"{seen_classes[net_name]} vs {net_data.net_class}"
                    )

    def build_xml(self) -> ET.ElementTree:
        """Serialize the 4-sheet schematic and embedded OwO-Custom-Parts definitions to EAGLE 9.6.2 XML."""
        self._validate_cross_sheet_net_classes()

        eagle = ET.Element("eagle", {"version": "9.6.2"})
        drawing = ET.SubElement(eagle, "drawing")
        settings = ET.SubElement(drawing, "settings")
        ET.SubElement(settings, "setting", {"alwaysvectorfont": "no"})
        ET.SubElement(settings, "setting", {"verticaltext": "up"})
        ET.SubElement(
            drawing,
            "grid",
            {
                "distance": "0.1",
                "unitdist": "inch",
                "unit": "inch",
                "style": "lines",
                "multiple": "1",
                "display": "yes",
                "altdistance": "0.01",
                "altunitdist": "inch",
                "altunit": "inch",
            },
        )
        layers_source = self.library_root.find("./drawing/layers")
        if layers_source is None:
            raise RuntimeError("Invalid EAGLE library XML (missing drawing/layers)")
        drawing.append(copy.deepcopy(layers_source))

        schematic = ET.SubElement(
            drawing,
            "schematic",
            {"xreflabel": "%F%N/%S.%C%R", "xrefpart": "/%S.%C%R"},
        )
        libraries = ET.SubElement(schematic, "libraries")
        library_output = ET.SubElement(libraries, "library", {"name": "OwO-Custom-Parts"})
        description_source = self.library_element.find("./description")
        if description_source is not None:
            library_output.append(copy.deepcopy(description_source))

        used_packages: set[str] = set()
        used_symbols: set[str] = set()
        for deviceset_name in sorted(self.used_devicesets):
            deviceset_element = self.devicesets_by_name[deviceset_name]
            for gate in deviceset_element.findall("./gates/gate"):
                used_symbols.add(gate.attrib["symbol"])
            for device in deviceset_element.findall("./devices/device"):
                package_name = device.attrib.get("package", "")
                if package_name:
                    used_packages.add(package_name)

        packages_output = ET.SubElement(library_output, "packages")
        for package_name in sorted(used_packages):
            packages_output.append(copy.deepcopy(self.packages_by_name[package_name]))

        symbols_output = ET.SubElement(library_output, "symbols")
        for symbol_name in sorted(used_symbols):
            symbols_output.append(copy.deepcopy(self.symbols_by_name[symbol_name]))

        devicesets_output = ET.SubElement(library_output, "devicesets")
        for deviceset_name in sorted(self.used_devicesets):
            devicesets_output.append(copy.deepcopy(self.devicesets_by_name[deviceset_name]))

        ET.SubElement(schematic, "attributes")
        ET.SubElement(schematic, "variantdefs")
        classes = ET.SubElement(schematic, "classes")
        ET.SubElement(classes, "class", {"number": "0", "name": "default", "width": "0.2", "drill": "0.3"})
        power_class = ET.SubElement(
            classes, "class", {"number": "1", "name": "POWER_5V_AND_3V3", "width": "0.5", "drill": "0.3"}
        )
        ET.SubElement(power_class, "clearance", {"class": "1", "value": "0.2"})
        usb_class = ET.SubElement(
            classes, "class", {"number": "2", "name": "USB2_DIFFERENTIAL_90_OHM", "width": "0.24", "drill": "0.3"}
        )
        ET.SubElement(usb_class, "clearance", {"class": "2", "value": "0.15"})
        qspi_class = ET.SubElement(
            classes, "class", {"number": "3", "name": "DISPLAY_QSPI_50_OHM", "width": "0.31", "drill": "0.3"}
        )
        ET.SubElement(qspi_class, "clearance", {"class": "3", "value": "0.2"})
        audio_class = ET.SubElement(
            classes, "class", {"number": "4", "name": "AUDIO_CLASS_D_SPEAKER", "width": "0.5", "drill": "0.3"}
        )
        ET.SubElement(audio_class, "clearance", {"class": "4", "value": "0.25"})

        parts_output = ET.SubElement(schematic, "parts")
        for part_record in self.parts:
            part_attributes = {
                "name": part_record.name,
                "library": "OwO-Custom-Parts",
                "deviceset": part_record.deviceset,
                "device": "",
            }
            if part_record.value is not None:
                part_attributes["value"] = part_record.value
            ET.SubElement(parts_output, "part", part_attributes)

        sheets_output = ET.SubElement(schematic, "sheets")
        for sheet_data in self.sheets:
            sheet_element = ET.SubElement(sheets_output, "sheet")
            description = ET.SubElement(sheet_element, "description")
            description.text = f"{sheet_data.title} — {sheet_data.subtitle}"
            plain_output = ET.SubElement(sheet_element, "plain")
            for plain_element in sheet_data.plain:
                plain_output.append(plain_element)
            instances_output = ET.SubElement(sheet_element, "instances")
            for instance_element in sheet_data.instances:
                instances_output.append(instance_element)
            ET.SubElement(sheet_element, "busses")
            nets_output = ET.SubElement(sheet_element, "nets")
            for net_name, net_data in sheet_data.nets.items():
                net_element = ET.SubElement(
                    nets_output, "net", {"name": net_name, "class": str(net_data.net_class)}
                )
                for segment in net_data.segments:
                    net_element.append(segment)

        ET.indent(eagle, space="  ")
        return ET.ElementTree(eagle)


def build_owo_terminal_v3_schematic() -> SchematicBuilder:
    """Construct all 4 modular sheets of the OwO Terminal S1-Audio (V3) Single Motherboard."""
    builder = SchematicBuilder(
        LIBRARY_PATH,
        [
            (
                "POWER_USB_HUB_AND_DOCK_IO",
                "Host USB-C (<=10uF VBUS), TPS562201 3.3V Buck, USB2514B Hub, Port 1 USB-C, Port 4 5-Pin Pogo (ADR-0012)",
            ),
            (
                "ESP32_S3_MCU_AND_USB_UART_BRIDGE",
                "ESP32-S3-WROOM-1-N16R8 (GPIO35-37 NC), CP2102N QFN-24 (33k/49.9k VBUS), 2x MMBT3904 Auto-Reset, Recovery Pads",
            ),
            (
                "AMOLED_DISPLAY_AND_POWER_RAILS",
                "Hirose FH35C 45-Pin QSPI AMOLED (Pin-1 Dry-Fit Gate #22), TI LM27762 (+/-3.6V), TI TPS7A2033 (+3.3V)",
            ),
            (
                "REAR_AUDIO_AND_AMBIENT_RGB",
                "3rd TPS2553 Soft-Start -> 2x22uF -> MAX98357A (6dB) -> JST SM02B-GHS-TB; SN74LV1T34 -> 6x SK6812MINI-E",
            ),
        ],
    )

    # Sheet 1: POWER_USB_HUB_AND_DOCK_IO
    sheet_power = 0
    builder.add_subblock_frame(sheet_power, 5.08, 172.72, 162.56, 292.10, "1.1 HOST UPSTREAM USB-C (J1) & ESD (U10)")
    builder.add_subblock_frame(
        sheet_power, 5.08, 35.56, 162.56, 167.64, "1.2 5V -> 3.302V SYNCHRONOUS BUCK (U4 TPS562201 + L1 SPM4020T)"
    )
    builder.add_subblock_frame(
        sheet_power, 167.64, 106.68, 314.96, 292.10, "1.3 4-PORT USB 2.0 HUB (U2 USB2514B-AEZC + Y1 24MHz)"
    )
    builder.add_subblock_frame(sheet_power, 320.04, 162.56, 414.02, 292.10, "1.4 PORT 1 REAR USB-C (U5, U11, J2)")
    builder.add_subblock_frame(
        sheet_power, 167.64, 30.48, 414.02, 101.60, "1.5 PORT 4 FRONT 5-PIN MAGNETIC POGO DOCK (ADR-0012: U6, U12, J3)"
    )
    builder.add_subblock_frame(
        sheet_power, 5.08, 5.08, 162.56, 30.48, "1.6 MECHANICAL MOUNTING HOLES & 7x OPTICAL FIDUCIALS"
    )

    # 1.1 Host Upstream USB-C (J1) & ESD (U10)
    builder.add_part("J1", "GCT_USB4105_USB_C_RECEPTACLE", sheet_power, 43.18, 254.00)
    builder.attach_supply_to_pins(
        sheet_power, [("J1", "USB_VBUS_POWER_A4_B9"), ("J1", "USB_VBUS_POWER_B4_A9")], "SUPPLY_USB_HOST_5V_VBUS"
    )
    builder.attach_supply_to_pins(
        sheet_power,
        [("J1", "GROUND_A1_B12"), ("J1", "GROUND_B1_A12"), ("J1", "CHASSIS_SHIELD_GROUND")],
        "SUPPLY_GROUND_GND",
    )
    builder.stub_net(
        sheet_power, "J1", "USB_DATA_POSITIVE_DP1_A6", "USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "J1", "USB_DATA_POSITIVE_DP2_B6", "USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "J1", "USB_DATA_NEGATIVE_DN1_A7", "USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "J1", "USB_DATA_NEGATIVE_DN2_B7", "USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(sheet_power, "J1", "CONFIG_CHANNEL_CC1_A5", "USB_UPSTREAM_HOST_CC1")
    builder.stub_net(sheet_power, "J1", "CONFIG_CHANNEL_CC2_B5", "USB_UPSTREAM_HOST_CC2")

    builder.place_shunt_passive(sheet_power, "R1", "RESISTOR_0603_5K1", 93.98, 266.70, "USB_UPSTREAM_HOST_CC1")
    builder.place_shunt_passive(sheet_power, "R2", "RESISTOR_0603_5K1", 111.76, 266.70, "USB_UPSTREAM_HOST_CC2")

    builder.add_part("U10", "ST_USBLC6_2SC6_USB2_ESD_PROTECTION", sheet_power, 55.88, 200.66)
    builder.stub_net(
        sheet_power, "U10", "DATA_LINE_1_CONNECTOR_SIDE", "USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U10", "DATA_LINE_2_CONNECTOR_SIDE", "USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U10", "DATA_LINE_1_CONTROLLER_SIDE", "USB_UPSTREAM_HUB_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U10", "DATA_LINE_2_CONTROLLER_SIDE", "USB_UPSTREAM_HUB_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.attach_supply(sheet_power, "U10", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_power, "U10", "VBUS_CLAMP_RAIL", "SUPPLY_USB_HOST_5V_VBUS")
    builder.place_shunt_passive(
        sheet_power,
        "C1",
        "CAPACITOR_0603_100NF",
        121.92,
        200.66,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )

    # 1.2 5V -> 3.302V Synchronous Buck Regulator (U4 TPS562201 + L1 SPM4020T)
    builder.add_part("U4", "TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR", sheet_power, 66.04, 121.92)
    builder.attach_supply(sheet_power, "U4", "POWER_INPUT_5V_VIN", "SUPPLY_USB_HOST_5V_VBUS")
    builder.stub_net(sheet_power, "U4", "ENABLE_ACTIVE_HIGH_EN", "SYSTEM_BUCK_REGULATOR_ENABLE")
    builder.attach_supply(sheet_power, "U4", "GROUND", "SUPPLY_GROUND_GND")
    builder.stub_net(sheet_power, "U4", "SWITCH_NODE_OUTPUT_SW", "SYSTEM_BUCK_SWITCH_NODE", NET_CLASS_POWER)
    builder.stub_net(sheet_power, "U4", "BOOTSTRAP_GATE_DRIVE_VBST", "SYSTEM_BUCK_BOOTSTRAP_NODE")
    builder.stub_net(sheet_power, "U4", "OUTPUT_VOLTAGE_FEEDBACK_VFB", "SYSTEM_BUCK_FEEDBACK_NODE")

    builder.place_shunt_passive(
        sheet_power,
        "C2",
        "CAPACITOR_0603_4UF7",
        17.78,
        134.62,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "C3",
        "CAPACITOR_0603_100NF",
        27.94,
        134.62,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "R3",
        "RESISTOR_0603_100K",
        17.78,
        91.44,
        "USB_HOST_5V_VBUS",
        bottom_net="SYSTEM_BUCK_REGULATOR_ENABLE",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        bottom_supply=None,
    )

    builder.place_series_passive(
        sheet_power,
        "L1",
        "TDK_SPM4020T_3R3M_POWER_INDUCTOR",
        121.92,
        137.16,
        "SYSTEM_BUCK_SWITCH_NODE",
        "SYSTEM_3V3",
        right_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
        pin1="WINDING_1",
        pin2="WINDING_2",
    )
    builder.place_series_passive(
        sheet_power,
        "C4",
        "CAPACITOR_0603_100NF",
        121.92,
        119.38,
        "SYSTEM_BUCK_BOOTSTRAP_NODE",
        "SYSTEM_BUCK_SWITCH_NODE",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "R4",
        "RESISTOR_0603_33K",
        111.76,
        86.36,
        "SYSTEM_3V3",
        bottom_net="SYSTEM_BUCK_FEEDBACK_NODE",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(sheet_power, "R5", "RESISTOR_0603_10K", 111.76, 55.88, "SYSTEM_BUCK_FEEDBACK_NODE")

    builder.place_shunt_passive(
        sheet_power,
        "C5",
        "CAPACITOR_0805_22UF",
        132.08,
        68.58,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "C6",
        "CAPACITOR_0805_22UF",
        142.24,
        68.58,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "C7",
        "CAPACITOR_0603_100NF",
        152.40,
        68.58,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )

    # 1.3 4-Port USB 2.0 Hub (U2 USB2514B-AEZC + Y1 24 MHz)
    builder.add_part("U2", "MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB", sheet_power, 241.30, 226.06)
    builder.stub_net(
        sheet_power, "U2", "USB_UPSTREAM_D_NEGATIVE_USBDM_UP", "USB_UPSTREAM_HUB_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U2", "USB_UPSTREAM_D_POSITIVE_USBDP_UP", "USB_UPSTREAM_HUB_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(sheet_power, "U2", "USB_UPSTREAM_VBUS_DETECT", "USB_HUB_VBUS_DETECT_NODE")
    builder.stub_net(sheet_power, "U2", "CRYSTAL_24MHZ_INPUT_XTALIN", "USB_HUB_CRYSTAL_24MHZ_IN")
    builder.stub_net(sheet_power, "U2", "CRYSTAL_24MHZ_OUTPUT_XTALOUT", "USB_HUB_CRYSTAL_24MHZ_OUT")
    builder.stub_net(sheet_power, "U2", "HUB_RESET_ACTIVE_LOW_RESET_N", "USB_HUB_RESET_ACTIVE_LOW_N")
    builder.stub_net(sheet_power, "U2", "TRANSCEIVER_BIAS_RESISTOR_RBIAS", "USB_HUB_RBIAS_NODE")
    builder.stub_net(sheet_power, "U2", "CORE_REGULATOR_FILTER_CRFILT", "USB_HUB_CORE_REGULATOR_FILTER")
    builder.stub_net(sheet_power, "U2", "PLL_REGULATOR_FILTER_PLLFILT", "USB_HUB_PLL_REGULATOR_FILTER")
    builder.stub_net(sheet_power, "U2", "STRAP_SDA_NON_REMOVABLE_1", "USB_HUB_STRAP_NON_REMOVABLE_1")
    builder.stub_net(sheet_power, "U2", "STRAP_SCL_CONFIG_SELECT_0", "USB_HUB_STRAP_CONFIG_SELECT_0")
    builder.stub_net(sheet_power, "U2", "STRAP_HS_IND_CONFIG_SELECT_1", "USB_HUB_STRAP_CONFIG_SELECT_1")
    builder.stub_net(sheet_power, "U2", "STRAP_SUSP_IND_NON_REMOVABLE_0", "USB_HUB_STRAP_NON_REMOVABLE_0")
    builder.attach_supply(sheet_power, "U2", "FACTORY_TEST_TIE_TO_GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply_to_pins(
        sheet_power,
        [
            ("U2", "ANALOG_POWER_3V3_VDDA33_P5"),
            ("U2", "ANALOG_POWER_3V3_VDDA33_P10"),
            ("U2", "ANALOG_POWER_3V3_VDDA33_P29"),
            ("U2", "ANALOG_POWER_3V3_VDDA33_P36"),
            ("U2", "DIGITAL_POWER_3V3_VDD33_P15"),
            ("U2", "DIGITAL_POWER_3V3_VDD33_P23"),
        ],
        "SUPPLY_SYSTEM_3V3",
    )
    builder.attach_supply(sheet_power, "U2", "GROUND_EXPOSED_THERMAL_PAD", "SUPPLY_GROUND_GND")

    builder.stub_net(
        sheet_power, "U2", "PORT1_DOWNSTREAM_D_NEGATIVE", "USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U2", "PORT1_DOWNSTREAM_D_POSITIVE", "USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(sheet_power, "U2", "PORT1_POWER_ENABLE_PRTPWR1", "USB_DOWNSTREAM_PORT1_POWER_ENABLE")
    builder.stub_net(sheet_power, "U2", "PORT1_OVERCURRENT_SENSE_OCS_N1", "USB_DOWNSTREAM_PORT1_OVERCURRENT_N")

    builder.stub_net(
        sheet_power,
        "U2",
        "PORT2_DOWNSTREAM_D_NEGATIVE",
        "USB_PORT2_ESP32_NATIVE_D_NEGATIVE",
        NET_CLASS_USB_DIFF,
        xref=True,
    )
    builder.stub_net(
        sheet_power,
        "U2",
        "PORT2_DOWNSTREAM_D_POSITIVE",
        "USB_PORT2_ESP32_NATIVE_D_POSITIVE",
        NET_CLASS_USB_DIFF,
        xref=True,
    )
    builder.stub_net(sheet_power, "U2", "PORT2_OVERCURRENT_SENSE_OCS_N2", "USB_PORT2_ESP32_OVERCURRENT_N")

    builder.stub_net(
        sheet_power,
        "U2",
        "PORT3_DOWNSTREAM_D_NEGATIVE",
        "USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE",
        NET_CLASS_USB_DIFF,
        xref=True,
    )
    builder.stub_net(
        sheet_power,
        "U2",
        "PORT3_DOWNSTREAM_D_POSITIVE",
        "USB_PORT3_CP2102N_BRIDGE_D_POSITIVE",
        NET_CLASS_USB_DIFF,
        xref=True,
    )
    builder.stub_net(sheet_power, "U2", "PORT3_OVERCURRENT_SENSE_OCS_N3", "USB_PORT3_CP2102N_OVERCURRENT_N")

    builder.stub_net(
        sheet_power, "U2", "PORT4_DOWNSTREAM_D_NEGATIVE", "USB_PORT4_POGO_HUB_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U2", "PORT4_DOWNSTREAM_D_POSITIVE", "USB_PORT4_POGO_HUB_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U2", "PORT4_OVERCURRENT_SENSE_OCS_N4", "POGO_DOCK_PORT4_OVERCURRENT_N", xref=True
    )

    builder.add_part("Y1", "ABRACON_ABM8_24MHZ_CRYSTAL", sheet_power, 208.28, 175.26)
    builder.stub_net(sheet_power, "Y1", "CRYSTAL_TERMINAL_1_XTAL1", "USB_HUB_CRYSTAL_24MHZ_IN")
    builder.stub_net(sheet_power, "Y1", "CRYSTAL_TERMINAL_2_XTAL2", "USB_HUB_CRYSTAL_24MHZ_OUT")
    builder.attach_supply(sheet_power, "Y1", "CASE_SHIELD_GROUND_PIN2", "SUPPLY_GROUND_GND", stub_length=2.54)
    builder.attach_supply(sheet_power, "Y1", "CASE_SHIELD_GROUND_PIN4", "SUPPLY_GROUND_GND", stub_length=2.54)
    builder.place_shunt_passive(sheet_power, "C8", "CAPACITOR_0603_27PF", 182.88, 152.40, "USB_HUB_CRYSTAL_24MHZ_IN")
    builder.place_shunt_passive(sheet_power, "C9", "CAPACITOR_0603_27PF", 195.58, 152.40, "USB_HUB_CRYSTAL_24MHZ_OUT")

    # USB2514B support passives: CRFILT (C11) and PLLFILT (C12) are <=0.1 uF per DS00001692E Table 3-2.
    builder.place_shunt_passive(
        sheet_power,
        "R6",
        "RESISTOR_0603_100K",
        177.80,
        127.00,
        "USB_HOST_5V_VBUS",
        bottom_net="USB_HUB_VBUS_DETECT_NODE",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        bottom_supply=None,
    )
    builder.place_shunt_passive(sheet_power, "R7", "RESISTOR_0603_100K", 190.50, 127.00, "USB_HUB_VBUS_DETECT_NODE")
    builder.place_shunt_passive(
        sheet_power,
        "R8",
        "RESISTOR_0603_10K",
        203.20,
        127.00,
        "SYSTEM_3V3",
        bottom_net="USB_HUB_RESET_ACTIVE_LOW_N",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(sheet_power, "C10", "CAPACITOR_0603_1UF", 213.36, 127.00, "USB_HUB_RESET_ACTIVE_LOW_N")
    builder.place_shunt_passive(sheet_power, "R9", "RESISTOR_0603_12K", 223.52, 127.00, "USB_HUB_RBIAS_NODE")
    builder.place_shunt_passive(
        sheet_power, "C11", "CAPACITOR_0603_100NF", 233.68, 127.00, "USB_HUB_CORE_REGULATOR_FILTER"
    )
    builder.place_shunt_passive(
        sheet_power, "C12", "CAPACITOR_0603_100NF", 243.84, 127.00, "USB_HUB_PLL_REGULATOR_FILTER"
    )

    builder.place_shunt_passive(sheet_power, "R10", "RESISTOR_0603_100K", 254.00, 127.00, "USB_HUB_STRAP_NON_REMOVABLE_1")
    builder.place_shunt_passive(sheet_power, "R11", "RESISTOR_0603_100K", 264.16, 127.00, "USB_HUB_STRAP_CONFIG_SELECT_0")
    builder.place_shunt_passive(sheet_power, "R12", "RESISTOR_0603_100K", 274.32, 127.00, "USB_HUB_STRAP_CONFIG_SELECT_1")
    builder.place_shunt_passive(sheet_power, "R13", "RESISTOR_0603_100K", 284.48, 127.00, "USB_HUB_STRAP_NON_REMOVABLE_0")

    builder.place_shunt_passive(
        sheet_power,
        "R14",
        "RESISTOR_0603_10K",
        213.36,
        152.40,
        "SYSTEM_3V3",
        bottom_net="USB_DOWNSTREAM_PORT1_OVERCURRENT_N",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_power,
        "R15",
        "RESISTOR_0603_10K",
        226.06,
        152.40,
        "SYSTEM_3V3",
        bottom_net="USB_PORT2_ESP32_OVERCURRENT_N",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_power,
        "R16",
        "RESISTOR_0603_10K",
        238.76,
        152.40,
        "SYSTEM_3V3",
        bottom_net="USB_PORT3_CP2102N_OVERCURRENT_N",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_power,
        "R17",
        "RESISTOR_0603_10K",
        251.46,
        152.40,
        "SYSTEM_3V3",
        bottom_net="POGO_DOCK_PORT4_OVERCURRENT_N",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )

    builder.place_shunt_passive(
        sheet_power,
        "C13",
        "CAPACITOR_0603_4UF7",
        264.16,
        152.40,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )
    for cap_index, cap_x in enumerate([271.78, 279.40, 287.02, 294.64, 302.26, 309.88], start=14):
        builder.place_shunt_passive(
            sheet_power,
            f"C{cap_index}",
            "CAPACITOR_0603_100NF",
            cap_x,
            152.40,
            "SYSTEM_3V3",
            top_supply="SUPPLY_SYSTEM_3V3",
            net_class=NET_CLASS_POWER,
        )

    # 1.4 Port 1 Rear Downstream USB-C (U5 TPS2553 + U11 USBLC6 + J2 USB4105)
    builder.add_part("U5", "TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH", sheet_power, 365.76, 269.24)
    builder.attach_supply(sheet_power, "U5", "POWER_INPUT_IN", "SUPPLY_USB_HOST_5V_VBUS")
    builder.stub_net(sheet_power, "U5", "ENABLE_ACTIVE_HIGH", "USB_DOWNSTREAM_PORT1_POWER_ENABLE")
    builder.attach_supply(sheet_power, "U5", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_power, "U5", "POWER_OUTPUT_OUT", "SUPPLY_USB_PORT1_5V_VBUS")
    builder.stub_net(sheet_power, "U5", "OVERCURRENT_FAULT_N", "USB_DOWNSTREAM_PORT1_OVERCURRENT_N")
    builder.stub_net(sheet_power, "U5", "CURRENT_LIMIT_SET_ILIM", "USB_PORT1_SWITCH_ILIM_NODE")

    builder.place_shunt_passive(
        sheet_power,
        "C20",
        "CAPACITOR_0603_100NF",
        330.20,
        241.30,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power, "R18", "RESISTOR_0603_100K", 342.90, 241.30, "USB_DOWNSTREAM_PORT1_POWER_ENABLE"
    )
    builder.place_shunt_passive(sheet_power, "R19", "RESISTOR_0603_49K9", 355.60, 241.30, "USB_PORT1_SWITCH_ILIM_NODE")
    builder.place_shunt_passive(
        sheet_power,
        "C21",
        "CAPACITOR_0805_22UF",
        368.30,
        241.30,
        "USB_PORT1_5V_VBUS",
        top_supply="SUPPLY_USB_PORT1_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "C22",
        "CAPACITOR_0603_100NF",
        381.00,
        241.30,
        "USB_PORT1_5V_VBUS",
        top_supply="SUPPLY_USB_PORT1_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "C23",
        "CAPACITOR_0603_100NF",
        393.70,
        241.30,
        "USB_PORT1_5V_VBUS",
        top_supply="SUPPLY_USB_PORT1_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )

    builder.add_part("U11", "ST_USBLC6_2SC6_USB2_ESD_PROTECTION", sheet_power, 365.76, 215.90)
    builder.stub_net(
        sheet_power, "U11", "DATA_LINE_1_CONTROLLER_SIDE", "USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U11", "DATA_LINE_2_CONTROLLER_SIDE", "USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power,
        "U11",
        "DATA_LINE_1_CONNECTOR_SIDE",
        "USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE",
        NET_CLASS_USB_DIFF,
    )
    builder.stub_net(
        sheet_power,
        "U11",
        "DATA_LINE_2_CONNECTOR_SIDE",
        "USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE",
        NET_CLASS_USB_DIFF,
    )
    builder.attach_supply(sheet_power, "U11", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_power, "U11", "VBUS_CLAMP_RAIL", "SUPPLY_USB_PORT1_5V_VBUS")

    builder.add_part("J2", "GCT_USB4105_USB_C_RECEPTACLE", sheet_power, 365.76, 182.88)
    builder.attach_supply_to_pins(
        sheet_power, [("J2", "USB_VBUS_POWER_A4_B9"), ("J2", "USB_VBUS_POWER_B4_A9")], "SUPPLY_USB_PORT1_5V_VBUS"
    )
    builder.attach_supply_to_pins(
        sheet_power,
        [("J2", "GROUND_A1_B12"), ("J2", "GROUND_B1_A12"), ("J2", "CHASSIS_SHIELD_GROUND")],
        "SUPPLY_GROUND_GND",
    )
    builder.stub_net(
        sheet_power, "J2", "USB_DATA_POSITIVE_DP1_A6", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "J2", "USB_DATA_POSITIVE_DP2_B6", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "J2", "USB_DATA_NEGATIVE_DN1_A7", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "J2", "USB_DATA_NEGATIVE_DN2_B7", "USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(sheet_power, "J2", "CONFIG_CHANNEL_CC1_A5", "USB_DOWNSTREAM_PORT1_CC1")
    builder.stub_net(sheet_power, "J2", "CONFIG_CHANNEL_CC2_B5", "USB_DOWNSTREAM_PORT1_CC2")

    builder.place_shunt_passive(
        sheet_power,
        "R20",
        "RESISTOR_0603_56K",
        403.86,
        241.30,
        "USB_PORT1_5V_VBUS",
        bottom_net="USB_DOWNSTREAM_PORT1_CC1",
        top_supply="SUPPLY_USB_PORT1_5V_VBUS",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_power,
        "R21",
        "RESISTOR_0603_56K",
        403.86,
        200.66,
        "USB_PORT1_5V_VBUS",
        bottom_net="USB_DOWNSTREAM_PORT1_CC2",
        top_supply="SUPPLY_USB_PORT1_5V_VBUS",
        bottom_supply=None,
    )

    # 1.5 Port 4 Front 5-Pin Magnetic Pogo Dock (ADR-0012: U6, U12, J3, R22-R25, C24-C28)
    builder.add_part("U6", "TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH", sheet_power, 208.28, 76.20)
    builder.attach_supply(sheet_power, "U6", "POWER_INPUT_IN", "SUPPLY_USB_HOST_5V_VBUS")
    builder.stub_net(sheet_power, "U6", "ENABLE_ACTIVE_HIGH", "POGO_DOCK_POWER_ENABLE", xref=True)
    builder.attach_supply(sheet_power, "U6", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_power, "U6", "POWER_OUTPUT_OUT", "SUPPLY_POGO_DOCK_PORT4_5V_VBUS")
    builder.stub_net(sheet_power, "U6", "OVERCURRENT_FAULT_N", "POGO_DOCK_PORT4_OVERCURRENT_N", xref=True)
    builder.stub_net(sheet_power, "U6", "CURRENT_LIMIT_SET_ILIM", "POGO_DOCK_PORT4_SWITCH_ILIM_NODE")

    builder.place_shunt_passive(
        sheet_power,
        "C24",
        "CAPACITOR_0603_100NF",
        177.80,
        48.26,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(sheet_power, "R22", "RESISTOR_0603_10K", 190.50, 48.26, "POGO_DOCK_POWER_ENABLE")
    builder.place_shunt_passive(
        sheet_power, "R23", "RESISTOR_0603_49K9", 203.20, 48.26, "POGO_DOCK_PORT4_SWITCH_ILIM_NODE"
    )
    builder.place_shunt_passive(
        sheet_power,
        "C25",
        "CAPACITOR_0603_10UF",
        215.90,
        48.26,
        "POGO_DOCK_PORT4_5V_VBUS",
        top_supply="SUPPLY_POGO_DOCK_PORT4_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "C26",
        "CAPACITOR_0603_100NF",
        228.60,
        48.26,
        "POGO_DOCK_PORT4_5V_VBUS",
        top_supply="SUPPLY_POGO_DOCK_PORT4_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_power,
        "C27",
        "CAPACITOR_0603_100NF",
        241.30,
        48.26,
        "POGO_DOCK_PORT4_5V_VBUS",
        top_supply="SUPPLY_POGO_DOCK_PORT4_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )

    builder.add_part("U12", "ST_USBLC6_2SC6_USB2_ESD_PROTECTION", sheet_power, 297.18, 76.20)
    builder.stub_net(
        sheet_power, "U12", "DATA_LINE_1_CONTROLLER_SIDE", "USB_PORT4_POGO_HUB_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U12", "DATA_LINE_2_CONTROLLER_SIDE", "USB_PORT4_POGO_HUB_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U12", "DATA_LINE_1_CONNECTOR_SIDE", "POGO_DOCK_CONNECTOR_D_POSITIVE", NET_CLASS_USB_DIFF
    )
    builder.stub_net(
        sheet_power, "U12", "DATA_LINE_2_CONNECTOR_SIDE", "POGO_DOCK_CONNECTOR_D_NEGATIVE", NET_CLASS_USB_DIFF
    )
    builder.attach_supply(sheet_power, "U12", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_power, "U12", "VBUS_CLAMP_RAIL", "SUPPLY_POGO_DOCK_PORT4_5V_VBUS")

    builder.add_part("J3", "MILL_MAX_829_5PIN_SPRING_POGO_HEADER", sheet_power, 381.00, 76.20)
    builder.attach_supply(sheet_power, "J3", "PIN1_POWER_5V_VBUS", "SUPPLY_POGO_DOCK_PORT4_5V_VBUS")
    builder.stub_net(sheet_power, "J3", "PIN2_USB_D_MINUS", "POGO_DOCK_CONNECTOR_D_NEGATIVE", NET_CLASS_USB_DIFF)
    builder.stub_net(sheet_power, "J3", "PIN3_USB_D_PLUS", "POGO_DOCK_CONNECTOR_D_POSITIVE", NET_CLASS_USB_DIFF)
    builder.attach_supply(sheet_power, "J3", "PIN4_GROUND", "SUPPLY_GROUND_GND")
    builder.stub_net(sheet_power, "J3", "PIN5_POGO_DOCK_ID", "POGO_DOCK_ID_PIN5_RAW")

    builder.place_shunt_passive(
        sheet_power,
        "R24",
        "RESISTOR_0603_10K",
        266.70,
        48.26,
        "SYSTEM_3V3",
        bottom_net="POGO_DOCK_ID_PIN5_RAW",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_series_passive(
        sheet_power, "R25", "RESISTOR_0603_10K", 304.80, 48.26, "POGO_DOCK_ID_PIN5_RAW", "POGO_DOCK_ID_ADC", right_xref=True
    )
    builder.place_shunt_passive(
        sheet_power, "C28", "CAPACITOR_0603_100NF", 342.90, 48.26, "POGO_DOCK_ID_ADC", top_xref=True
    )

    # 1.6 Mechanical Mounting Holes (4x M2.5 NPTH) & 7x Optical Fiducials (3 global + 2 USB2514B + 2 FH35C)
    for hole_index, hole_x in enumerate([17.78, 30.48, 43.18, 55.88], start=1):
        builder.add_part(f"H{hole_index}", "MOUNTING_HOLE_M2_5_NPTH", sheet_power, hole_x, 15.24)
    for fiducial_index, fiducial_x in enumerate(
        [73.66, 86.36, 99.06, 111.76, 124.46, 137.16, 149.86], start=1
    ):
        builder.add_part(f"FID{fiducial_index}", "OPTICAL_FIDUCIAL_MARK_1MM", sheet_power, fiducial_x, 15.24)

    # Sheet 2: ESP32_S3_MCU_AND_USB_UART_BRIDGE
    sheet_mcu = 1
    builder.add_subblock_frame(
        sheet_mcu, 5.08, 40.64, 198.12, 292.10, "2.1 MAIN MCU: ESP32-S3-WROOM-1-N16R8 (U1 — GPIO35-37 STRICTLY NC)"
    )
    builder.add_subblock_frame(
        sheet_mcu, 203.20, 121.92, 414.02, 292.10, "2.2 UNBRICKABLE USB-UART0 BRIDGE: CP2102N-A02-GQFN24R (U3)"
    )
    builder.add_subblock_frame(
        sheet_mcu, 203.20, 35.56, 414.02, 116.84, "2.3 DUAL-MMBT3904 AUTO-RESET (Q1, Q2) & BENCH RECOVERY PADS (TP1-TP3)"
    )

    builder.add_part("U1", "ESP32_S3_WROOM_1_N16R8_MCU", sheet_mcu, 101.60, 195.58)
    builder.attach_supply(sheet_mcu, "U1", "GROUND_PIN1", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_mcu, "U1", "POWER_3V3_INPUT", "SUPPLY_SYSTEM_3V3")
    builder.stub_net(sheet_mcu, "U1", "CHIP_ENABLE_EN", "ESP32_CHIP_ENABLE_EN")
    builder.stub_net(sheet_mcu, "U1", "GPIO4_AMBIENT_RGB_DATA", "AMBIENT_RGB_DATA_3V3", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO5_POGO_DOCK_ID_ADC_SENSE", "POGO_DOCK_ID_ADC", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO6_AUDIO_I2S_BCLK", "AUDIO_I2S_BIT_CLOCK", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO7_AUDIO_I2S_LRCLK", "AUDIO_I2S_WORD_SELECT_LRCLK", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO15_AUDIO_I2S_DIN", "AUDIO_I2S_SERIAL_DATA_IN", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO16_AUDIO_AMP_SD_MODE", "AUDIO_AMPLIFIER_SD_MODE", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO17_DISPLAY_VDD_ENABLE", "DISPLAY_VDD_POWER_ENABLE", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO18_DISPLAY_EL_ENABLE", "DISPLAY_EL_BIPOLAR_ENABLE", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO8_DISPLAY_RESET_N", "DISPLAY_RESET_ACTIVE_LOW_N", xref=True)
    builder.stub_net(
        sheet_mcu, "U1", "GPIO19_NATIVE_USB_D_NEGATIVE", "USB_PORT2_ESP32_NATIVE_D_NEGATIVE", NET_CLASS_USB_DIFF, xref=True
    )
    builder.stub_net(
        sheet_mcu, "U1", "GPIO20_NATIVE_USB_D_POSITIVE", "USB_PORT2_ESP32_NATIVE_D_POSITIVE", NET_CLASS_USB_DIFF, xref=True
    )
    builder.stub_net(sheet_mcu, "U1", "GPIO9_DISPLAY_QSPI_DATA3", "DISPLAY_QSPI_DATA3", NET_CLASS_QSPI, xref=True)
    builder.stub_net(
        sheet_mcu, "U1", "GPIO10_DISPLAY_QSPI_CHIP_SELECT_N", "DISPLAY_QSPI_CHIP_SELECT_N", NET_CLASS_QSPI, xref=True
    )
    builder.stub_net(sheet_mcu, "U1", "GPIO11_DISPLAY_QSPI_DATA0", "DISPLAY_QSPI_DATA0", NET_CLASS_QSPI, xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO12_DISPLAY_QSPI_CLOCK", "DISPLAY_QSPI_CLOCK", NET_CLASS_QSPI, xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO13_DISPLAY_QSPI_DATA1", "DISPLAY_QSPI_DATA1", NET_CLASS_QSPI, xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO14_DISPLAY_QSPI_DATA2", "DISPLAY_QSPI_DATA2", NET_CLASS_QSPI, xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO21_DISPLAY_TEARING_EFFECT", "DISPLAY_TEARING_EFFECT_VSYNC", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO0_BOOT_MODE_STRAPPING", "ESP32_BOOT_MODE_GPIO0")
    builder.stub_net(sheet_mcu, "U1", "GPIO38_AUDIO_POWER_ENABLE", "AUDIO_POWER_ENABLE", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO44_UART0_RECEIVE_RXD0", "ESP32_UART0_RX_MCU")
    builder.stub_net(sheet_mcu, "U1", "GPIO43_UART0_TRANSMIT_TXD0", "ESP32_UART0_TX_MCU")
    builder.stub_net(sheet_mcu, "U1", "GPIO1_SPARE", "POGO_DOCK_POWER_ENABLE", xref=True)
    builder.stub_net(sheet_mcu, "U1", "GPIO2_SPARE", "POGO_DOCK_PORT4_OVERCURRENT_N", xref=True)
    builder.attach_supply_to_pins(sheet_mcu, [("U1", "GROUND_PIN40"), ("U1", "GROUND_THERMAL_PAD_41")], "SUPPLY_GROUND_GND")

    builder.place_shunt_passive(
        sheet_mcu,
        "C29",
        "CAPACITOR_0603_10UF",
        25.40,
        86.36,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_mcu,
        "C30",
        "CAPACITOR_0603_100NF",
        40.64,
        86.36,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_mcu,
        "R26",
        "RESISTOR_0603_10K",
        60.96,
        86.36,
        "SYSTEM_3V3",
        bottom_net="ESP32_CHIP_ENABLE_EN",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(sheet_mcu, "C31", "CAPACITOR_0603_1UF", 81.28, 86.36, "ESP32_CHIP_ENABLE_EN")
    builder.place_shunt_passive(
        sheet_mcu,
        "R27",
        "RESISTOR_0603_10K",
        101.60,
        86.36,
        "SYSTEM_3V3",
        bottom_net="ESP32_BOOT_MODE_GPIO0",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.add_note(
        sheet_mcu,
        12.70,
        50.80,
        "LOCK: GPIO35-37 strictly NC (Octal PSRAM). GPIO3/45/46 strapping floating. GPIO1=POGO_DOCK_POWER_ENABLE, GPIO2=POGO_DOCK_PORT4_OVERCURRENT_N.",
    )

    # 2.2 CP2102N-A02-GQFN24R (U3)
    builder.add_part("U3", "SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE", sheet_mcu, 304.80, 223.52)
    builder.stub_net(
        sheet_mcu, "U3", "USB_DATA_POSITIVE_DP", "USB_PORT3_CP2102N_BRIDGE_D_POSITIVE", NET_CLASS_USB_DIFF, xref=True
    )
    builder.stub_net(
        sheet_mcu, "U3", "USB_DATA_NEGATIVE_DN", "USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE", NET_CLASS_USB_DIFF, xref=True
    )
    builder.stub_net(sheet_mcu, "U3", "USB_VBUS_SENSE_DIVIDER_INPUT", "CP2102N_VBUS_SENSE_DIVIDER_NODE")
    builder.attach_supply_to_pins(
        sheet_mcu,
        [("U3", "REGULATOR_INPUT_VREGIN"), ("U3", "DIGITAL_SUPPLY_VDD"), ("U3", "IO_SUPPLY_VIO")],
        "SUPPLY_SYSTEM_3V3",
    )
    builder.stub_net(sheet_mcu, "U3", "RESET_ACTIVE_LOW_RSTB", "CP2102N_RESET_ACTIVE_LOW_N")
    builder.attach_supply_to_pins(
        sheet_mcu, [("U3", "GROUND_PIN2"), ("U3", "GROUND_EXPOSED_THERMAL_PAD")], "SUPPLY_GROUND_GND"
    )
    builder.stub_net(sheet_mcu, "U3", "UART_TRANSMIT_TXD", "CP2102N_UART0_TRANSMIT_TXD")
    builder.stub_net(sheet_mcu, "U3", "UART_RECEIVE_RXD", "CP2102N_UART0_RECEIVE_RXD")
    builder.stub_net(sheet_mcu, "U3", "UART_REQUEST_TO_SEND_RTS", "CP2102N_AUTO_RESET_RTS_N")
    builder.stub_net(sheet_mcu, "U3", "UART_DATA_TERMINAL_READY_DTR", "CP2102N_AUTO_RESET_DTR_N")

    # CP2102N Fig 2.3 decoupling (4.7 uF + 100 nF on SYSTEM_3V3) and 1.0 kOhm RSTb pull-up.
    builder.place_series_passive(
        sheet_mcu, "R28", "RESISTOR_0603_1K0", 243.84, 165.10, "ESP32_UART0_TX_MCU", "CP2102N_UART0_RECEIVE_RXD"
    )
    builder.place_series_passive(
        sheet_mcu, "R29", "RESISTOR_0603_1K0", 243.84, 144.78, "CP2102N_UART0_TRANSMIT_TXD", "ESP32_UART0_RX_MCU"
    )
    builder.place_shunt_passive(
        sheet_mcu,
        "R30",
        "RESISTOR_0603_33K",
        289.56,
        152.40,
        "USB_HOST_5V_VBUS",
        bottom_net="CP2102N_VBUS_SENSE_DIVIDER_NODE",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        bottom_supply=None,
    )
    builder.place_shunt_passive(sheet_mcu, "R31", "RESISTOR_0603_49K9", 304.80, 152.40, "CP2102N_VBUS_SENSE_DIVIDER_NODE")
    builder.place_shunt_passive(
        sheet_mcu,
        "R32",
        "RESISTOR_0603_1K0",
        322.58,
        152.40,
        "SYSTEM_3V3",
        bottom_net="CP2102N_RESET_ACTIVE_LOW_N",
        top_supply="SUPPLY_SYSTEM_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_mcu,
        "C32",
        "CAPACITOR_0603_4UF7",
        342.90,
        152.40,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_mcu,
        "C33",
        "CAPACITOR_0603_100NF",
        358.14,
        152.40,
        "SYSTEM_3V3",
        top_supply="SUPPLY_SYSTEM_3V3",
        net_class=NET_CLASS_POWER,
    )
    builder.add_note(
        sheet_mcu,
        208.28,
        127.00,
        "CP2102N unused modem inputs (CTS, DSR, DCD) have internal weak pull-ups (Table 4.1) and carry Fusion ERC unconnectMarks.",
    )

    # 2.3 Espressif DevKitC Dual-MMBT3904 Auto-Reset (Q1=EN via DTR_N base/RTS_N emitter; Q2=GPIO0 via RTS_N base/DTR_N emitter)
    builder.add_part("Q1", "ONSEMI_MMBT3904_NPN_TRANSISTOR", sheet_mcu, 279.40, 88.90)
    builder.stub_net(sheet_mcu, "Q1", "BASE", "CP2102N_AUTO_RESET_Q1_BASE")
    builder.stub_net(sheet_mcu, "Q1", "COLLECTOR", "ESP32_CHIP_ENABLE_EN")
    builder.stub_net(sheet_mcu, "Q1", "EMITTER", "CP2102N_AUTO_RESET_RTS_N")
    builder.place_series_passive(
        sheet_mcu, "R50", "RESISTOR_0603_10K", 233.68, 91.44, "CP2102N_AUTO_RESET_DTR_N", "CP2102N_AUTO_RESET_Q1_BASE"
    )

    builder.add_part("Q2", "ONSEMI_MMBT3904_NPN_TRANSISTOR", sheet_mcu, 279.40, 58.42)
    builder.stub_net(sheet_mcu, "Q2", "BASE", "CP2102N_AUTO_RESET_Q2_BASE")
    builder.stub_net(sheet_mcu, "Q2", "COLLECTOR", "ESP32_BOOT_MODE_GPIO0")
    builder.stub_net(sheet_mcu, "Q2", "EMITTER", "CP2102N_AUTO_RESET_DTR_N")
    builder.place_series_passive(
        sheet_mcu, "R51", "RESISTOR_0603_10K", 233.68, 60.96, "CP2102N_AUTO_RESET_RTS_N", "CP2102N_AUTO_RESET_Q2_BASE"
    )

    builder.add_part("TP1", "BENCH_RECOVERY_TEST_PAD_DNP", sheet_mcu, 375.92, 91.44, value="TEST_POINT_BENCH_RECOVERY_GND")
    builder.attach_supply(sheet_mcu, "TP1", "TEST_POINT", "SUPPLY_GROUND_GND", stub_length=5.08)
    builder.add_part(
        "TP2", "BENCH_RECOVERY_TEST_PAD_DNP", sheet_mcu, 375.92, 71.12, value="TEST_POINT_BENCH_RECOVERY_ESP32_ENABLE"
    )
    builder.stub_net(sheet_mcu, "TP2", "TEST_POINT", "ESP32_CHIP_ENABLE_EN")
    builder.add_part(
        "TP3",
        "BENCH_RECOVERY_TEST_PAD_DNP",
        sheet_mcu,
        375.92,
        50.80,
        value="TEST_POINT_BENCH_RECOVERY_ESP32_BOOT_GPIO0",
    )
    builder.stub_net(sheet_mcu, "TP3", "TEST_POINT", "ESP32_BOOT_MODE_GPIO0")

    # Sheet 3: AMOLED_DISPLAY_AND_POWER_RAILS
    sheet_display = 2
    builder.add_subblock_frame(
        sheet_display, 5.08, 129.54, 198.12, 292.10, "3.1 BIPOLAR AMOLED PMIC: TI LM27762DSSR (U7: +3.60V / -3.66V)"
    )
    builder.add_subblock_frame(
        sheet_display, 5.08, 30.48, 198.12, 124.46, "3.2 CLEAN DISPLAY LOGIC 3.3V LDO: TI TPS7A2033PDBVR (U8)"
    )
    builder.add_subblock_frame(
        sheet_display, 203.20, 30.48, 414.02, 292.10, "3.3 2.41-INCH RM690B0 AMOLED ZIF: HIROSE FH35C-45S (J4 — PIN-1 GATE #22)"
    )

    # 3.1 LM27762DSSR (U7)
    builder.add_part("U7", "TI_LM27762_BIPOLAR_AMOLED_PMIC", sheet_display, 96.52, 241.30)
    builder.attach_supply(sheet_display, "U7", "POWER_INPUT_5V_VIN", "SUPPLY_USB_HOST_5V_VBUS")
    builder.stub_net(sheet_display, "U7", "POSITIVE_LDO_ENABLE_EN_POS", "DISPLAY_EL_BIPOLAR_ENABLE", xref=True)
    builder.stub_net(sheet_display, "U7", "NEGATIVE_LDO_ENABLE_EN_NEG", "DISPLAY_EL_BIPOLAR_ENABLE", xref=True)
    builder.stub_net(sheet_display, "U7", "FLYING_CAPACITOR_POSITIVE_C1P", "DISPLAY_PMIC_FLYING_CAPACITOR_POSITIVE")
    builder.stub_net(sheet_display, "U7", "FLYING_CAPACITOR_NEGATIVE_C1N", "DISPLAY_PMIC_FLYING_CAPACITOR_NEGATIVE")
    builder.attach_supply_to_pins(
        sheet_display, [("U7", "GROUND_PIN4"), ("U7", "GROUND_EXPOSED_THERMAL_PAD")], "SUPPLY_GROUND_GND"
    )
    builder.attach_supply(sheet_display, "U7", "POSITIVE_REGULATED_OUTPUT_ELVDD", "SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD")
    builder.stub_net(sheet_display, "U7", "POSITIVE_FEEDBACK_INPUT_FB_POS", "DISPLAY_PMIC_POSITIVE_FEEDBACK")
    builder.attach_supply(sheet_display, "U7", "NEGATIVE_REGULATED_OUTPUT_ELVSS", "SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS")
    builder.stub_net(sheet_display, "U7", "NEGATIVE_FEEDBACK_INPUT_FB_NEG", "DISPLAY_PMIC_NEGATIVE_FEEDBACK")
    builder.stub_net(sheet_display, "U7", "CHARGE_PUMP_RESERVOIR_CP", "DISPLAY_PMIC_CHARGE_PUMP_CP")
    builder.attach_supply(sheet_display, "U7", "POWER_GOOD_OPEN_DRAIN_PGOOD", "SUPPLY_GROUND_GND")

    builder.place_shunt_passive(
        sheet_display,
        "C34",
        "CAPACITOR_0603_2UF2",
        20.32,
        165.10,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_display,
        "C35",
        "CAPACITOR_0603_100NF",
        33.02,
        165.10,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(sheet_display, "R40", "RESISTOR_0603_10K", 48.26, 165.10, "DISPLAY_EL_BIPOLAR_ENABLE")
    builder.place_series_passive(
        sheet_display,
        "C36",
        "CAPACITOR_0603_1UF",
        76.20,
        185.42,
        "DISPLAY_PMIC_FLYING_CAPACITOR_POSITIVE",
        "DISPLAY_PMIC_FLYING_CAPACITOR_NEGATIVE",
    )
    builder.place_shunt_passive(sheet_display, "C37", "CAPACITOR_0603_2UF2", 76.20, 152.40, "DISPLAY_PMIC_CHARGE_PUMP_CP")
    builder.place_shunt_passive(
        sheet_display,
        "C38",
        "CAPACITOR_0603_10UF",
        96.52,
        152.40,
        "DISPLAY_POSITIVE_3V6_ELVDD",
        top_supply="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_display,
        "C40",
        "CAPACITOR_0603_10UF",
        111.76,
        152.40,
        "DISPLAY_NEGATIVE_3V6_ELVSS",
        top_supply="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_display,
        "R41",
        "RESISTOR_0603_200K",
        132.08,
        177.80,
        "DISPLAY_POSITIVE_3V6_ELVDD",
        bottom_net="DISPLAY_PMIC_POSITIVE_FEEDBACK",
        top_supply="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_display, "R42", "RESISTOR_0603_100K", 132.08, 149.86, "DISPLAY_PMIC_POSITIVE_FEEDBACK"
    )
    builder.place_shunt_passive(
        sheet_display,
        "R43",
        "RESISTOR_0603_200K",
        162.56,
        177.80,
        "DISPLAY_NEGATIVE_3V6_ELVSS",
        bottom_net="DISPLAY_PMIC_NEGATIVE_FEEDBACK",
        top_supply="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_display, "R44", "RESISTOR_0603_100K", 162.56, 149.86, "DISPLAY_PMIC_NEGATIVE_FEEDBACK"
    )

    # 3.2 TPS7A2033PDBVR (U8)
    builder.add_part("U8", "TI_TPS7A2033_LOW_NOISE_3V3_LDO", sheet_display, 96.52, 91.44)
    builder.attach_supply(sheet_display, "U8", "POWER_INPUT_IN", "SUPPLY_USB_HOST_5V_VBUS")
    builder.stub_net(sheet_display, "U8", "ENABLE_ACTIVE_HIGH_EN", "DISPLAY_VDD_POWER_ENABLE", xref=True)
    builder.attach_supply(sheet_display, "U8", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_display, "U8", "REGULATED_3V3_OUTPUT_OUT", "SUPPLY_DISPLAY_LOGIC_3V3")

    builder.place_shunt_passive(
        sheet_display,
        "C42",
        "CAPACITOR_0603_1UF",
        25.40,
        58.42,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(sheet_display, "R45", "RESISTOR_0603_10K", 48.26, 58.42, "DISPLAY_VDD_POWER_ENABLE")
    builder.place_shunt_passive(
        sheet_display,
        "C43",
        "CAPACITOR_0603_10UF",
        142.24,
        58.42,
        "DISPLAY_LOGIC_3V3",
        top_supply="SUPPLY_DISPLAY_LOGIC_3V3",
        net_class=NET_CLASS_POWER,
    )

    # 3.3 Hirose FH35C-45S-0.3SHW(50) (J4) + 7x 33 Ohm QSPI/RST damping + local FPC caps
    builder.add_part("J4", "HIROSE_FH35C_45PIN_DISPLAY_ZIF", sheet_display, 330.20, 208.28)
    for ground_pin in [
        "PIN01_GROUND",
        "PIN02_GROUND",
        "PIN05_GROUND",
        "PIN08_GROUND",
        "PIN10_GROUND",
        "PIN12_GROUND",
        "PIN17_GROUND",
        "PIN30_GROUND",
        "PIN33_GROUND",
        "PIN34_GROUND",
        "PIN37_GROUND",
        "PIN38_GROUND",
        "PIN41_GROUND",
        "PIN42_GROUND",
        "PIN44_GROUND",
        "PIN45_GROUND",
        "PIN46_MECHANICAL_RETENTION_TAB_LEFT",
        "PIN47_MECHANICAL_RETENTION_TAB_RIGHT",
    ]:
        builder.attach_supply(sheet_display, "J4", ground_pin, "SUPPLY_GROUND_GND", stub_length=5.08)
    builder.attach_supply_to_pins(
        sheet_display,
        [("J4", "PIN03_DISPLAY_NEGATIVE_3V6_ELVSS"), ("J4", "PIN04_DISPLAY_NEGATIVE_3V6_ELVSS")],
        "SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS",
    )
    builder.attach_supply_to_pins(
        sheet_display,
        [("J4", "PIN06_DISPLAY_POSITIVE_3V6_ELVDD"), ("J4", "PIN07_DISPLAY_POSITIVE_3V6_ELVDD")],
        "SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD",
    )
    builder.attach_supply(sheet_display, "J4", "PIN09_DISPLAY_ANALOG_3V3_VCI", "SUPPLY_DISPLAY_LOGIC_3V3")
    builder.attach_supply(sheet_display, "J4", "PIN11_DISPLAY_LOGIC_3V3_VDDIO", "SUPPLY_DISPLAY_LOGIC_3V3")
    builder.stub_net(sheet_display, "J4", "PIN15_DISPLAY_TEARING_EFFECT_TE", "DISPLAY_TEARING_EFFECT_VSYNC", xref=True)
    builder.stub_net(sheet_display, "J4", "PIN16_DISPLAY_RESET_ACTIVE_LOW_RESX", "DISPLAY_RESET_FPC_DAMPED_N")
    builder.stub_net(sheet_display, "J4", "PIN18_DISPLAY_QSPI_DATA0_SDI", "DISPLAY_QSPI_DATA0_FPC", NET_CLASS_QSPI)
    builder.stub_net(sheet_display, "J4", "PIN19_DISPLAY_QSPI_DATA1_DCX", "DISPLAY_QSPI_DATA1_FPC", NET_CLASS_QSPI)
    builder.stub_net(sheet_display, "J4", "PIN20_DISPLAY_QSPI_CLOCK_SCL", "DISPLAY_QSPI_CLOCK_FPC", NET_CLASS_QSPI)
    builder.stub_net(
        sheet_display, "J4", "PIN21_DISPLAY_QSPI_CHIP_SELECT_CSX", "DISPLAY_QSPI_CHIP_SELECT_FPC_N", NET_CLASS_QSPI
    )
    builder.stub_net(sheet_display, "J4", "PIN22_DISPLAY_QSPI_DATA2_D0", "DISPLAY_QSPI_DATA2_FPC", NET_CLASS_QSPI)
    builder.stub_net(sheet_display, "J4", "PIN23_DISPLAY_QSPI_DATA3_D1", "DISPLAY_QSPI_DATA3_FPC", NET_CLASS_QSPI)
    builder.stub_net(sheet_display, "J4", "PIN31_INTERFACE_MODE_IM1_HIGH", "DISPLAY_INTERFACE_MODE_IM1")
    builder.attach_supply(sheet_display, "J4", "PIN32_INTERFACE_MODE_IM0_LOW", "SUPPLY_GROUND_GND")

    qspi_series_resistors = [
        ("R33", "DISPLAY_QSPI_CHIP_SELECT_N", "DISPLAY_QSPI_CHIP_SELECT_FPC_N", NET_CLASS_QSPI),
        ("R34", "DISPLAY_QSPI_CLOCK", "DISPLAY_QSPI_CLOCK_FPC", NET_CLASS_QSPI),
        ("R35", "DISPLAY_QSPI_DATA0", "DISPLAY_QSPI_DATA0_FPC", NET_CLASS_QSPI),
        ("R36", "DISPLAY_QSPI_DATA1", "DISPLAY_QSPI_DATA1_FPC", NET_CLASS_QSPI),
        ("R37", "DISPLAY_QSPI_DATA2", "DISPLAY_QSPI_DATA2_FPC", NET_CLASS_QSPI),
        ("R38", "DISPLAY_QSPI_DATA3", "DISPLAY_QSPI_DATA3_FPC", NET_CLASS_QSPI),
        ("R39", "DISPLAY_RESET_ACTIVE_LOW_N", "DISPLAY_RESET_FPC_DAMPED_N", NET_CLASS_DEFAULT),
    ]
    for row_index, (resistor_refdes, source_net, destination_net, net_class) in enumerate(qspi_series_resistors):
        builder.place_series_passive(
            sheet_display,
            resistor_refdes,
            "RESISTOR_0603_33R",
            236.22,
            248.92 - row_index * 15.24,
            source_net,
            destination_net,
            net_class=net_class,
            left_xref=True,
        )

    builder.place_shunt_passive(
        sheet_display,
        "C39",
        "CAPACITOR_0603_100NF",
        220.98,
        76.20,
        "DISPLAY_POSITIVE_3V6_ELVDD",
        top_supply="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_display,
        "C41",
        "CAPACITOR_0603_100NF",
        243.84,
        76.20,
        "DISPLAY_NEGATIVE_3V6_ELVSS",
        top_supply="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_display,
        "C44",
        "CAPACITOR_0603_100NF",
        266.70,
        76.20,
        "DISPLAY_LOGIC_3V3",
        top_supply="SUPPLY_DISPLAY_LOGIC_3V3",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_display,
        "R46",
        "RESISTOR_0603_10K",
        304.80,
        76.20,
        "DISPLAY_LOGIC_3V3",
        bottom_net="DISPLAY_RESET_FPC_DAMPED_N",
        top_supply="SUPPLY_DISPLAY_LOGIC_3V3",
        bottom_supply=None,
    )
    builder.place_shunt_passive(
        sheet_display,
        "R47",
        "RESISTOR_0603_10K",
        335.28,
        76.20,
        "DISPLAY_LOGIC_3V3",
        bottom_net="DISPLAY_INTERFACE_MODE_IM1",
        top_supply="SUPPLY_DISPLAY_LOGIC_3V3",
        bottom_supply=None,
    )
    builder.add_note(
        sheet_display,
        210.82,
        40.64,
        "DRY-FIT GATE (#22): Confirm physical Pin-1 orientation of FH35C-45S against bare RM690B0 FPC prior to #7 Gerber freeze.",
    )

    # Sheet 4: REAR_AUDIO_AND_AMBIENT_RGB
    sheet_audio_rgb = 3
    builder.add_subblock_frame(
        sheet_audio_rgb,
        5.08,
        152.40,
        414.02,
        292.10,
        "4.1 REAR-FIRING CLASS-D AUDIO (ADR-0011 V3: 3rd TPS2553 U14 -> MAX98357A U13 -> JST J5)",
    )
    builder.add_subblock_frame(
        sheet_audio_rgb,
        5.08,
        30.48,
        414.02,
        147.32,
        "4.2 COPLANAR Z=4.5-6.7mm AMBIENT RGB (U9 SN74LV1T34 -> 6x SK6812MINI-E D1-D6)",
    )

    # 4.1 3rd TPS2553 Soft-Start (U14) -> MAX98357A (U13) -> JST SM02B-GHS-TB (J5)
    builder.add_part("U14", "TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH", sheet_audio_rgb, 58.42, 246.38)
    builder.attach_supply(sheet_audio_rgb, "U14", "POWER_INPUT_IN", "SUPPLY_USB_HOST_5V_VBUS")
    builder.stub_net(sheet_audio_rgb, "U14", "ENABLE_ACTIVE_HIGH", "AUDIO_POWER_ENABLE", xref=True)
    builder.attach_supply(sheet_audio_rgb, "U14", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_audio_rgb, "U14", "POWER_OUTPUT_OUT", "SUPPLY_AUDIO_AMPLIFIER_5V")
    builder.stub_net(sheet_audio_rgb, "U14", "CURRENT_LIMIT_SET_ILIM", "AUDIO_POWER_SWITCH_ILIM_NODE")

    builder.place_shunt_passive(
        sheet_audio_rgb,
        "C45",
        "CAPACITOR_0603_100NF",
        20.32,
        187.96,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(sheet_audio_rgb, "R48", "RESISTOR_0603_10K", 35.56, 187.96, "AUDIO_POWER_ENABLE")
    builder.place_shunt_passive(
        sheet_audio_rgb, "R49", "RESISTOR_0603_49K9", 50.80, 187.96, "AUDIO_POWER_SWITCH_ILIM_NODE"
    )
    builder.place_shunt_passive(
        sheet_audio_rgb,
        "C46",
        "CAPACITOR_0805_22UF",
        76.20,
        187.96,
        "AUDIO_AMPLIFIER_5V",
        top_supply="SUPPLY_AUDIO_AMPLIFIER_5V",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_audio_rgb,
        "C47",
        "CAPACITOR_0805_22UF",
        91.44,
        187.96,
        "AUDIO_AMPLIFIER_5V",
        top_supply="SUPPLY_AUDIO_AMPLIFIER_5V",
        net_class=NET_CLASS_POWER,
    )
    builder.place_shunt_passive(
        sheet_audio_rgb,
        "C48",
        "CAPACITOR_0603_100NF",
        106.68,
        187.96,
        "AUDIO_AMPLIFIER_5V",
        top_supply="SUPPLY_AUDIO_AMPLIFIER_5V",
        net_class=NET_CLASS_POWER,
    )

    builder.add_part("U13", "ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER", sheet_audio_rgb, 213.36, 236.22)
    builder.stub_net(sheet_audio_rgb, "U13", "I2S_SERIAL_DATA_INPUT_DIN", "AUDIO_I2S_SERIAL_DATA_IN", xref=True)
    builder.stub_net(sheet_audio_rgb, "U13", "I2S_BIT_CLOCK_BCLK", "AUDIO_I2S_BIT_CLOCK", xref=True)
    builder.stub_net(
        sheet_audio_rgb, "U13", "I2S_LEFT_RIGHT_CLOCK_LRCLK", "AUDIO_I2S_WORD_SELECT_LRCLK", xref=True
    )
    builder.stub_net(sheet_audio_rgb, "U13", "SHUTDOWN_AND_CHANNEL_SD_MODE", "AUDIO_AMPLIFIER_SD_MODE_PIN")
    builder.stub_net(sheet_audio_rgb, "U13", "GAIN_AND_TDM_SLOT_SELECT", "AUDIO_AMPLIFIER_GAIN_SELECT")
    builder.attach_supply_to_pins(
        sheet_audio_rgb,
        [("U13", "POWER_SUPPLY_5V_VDD_P7"), ("U13", "POWER_SUPPLY_5V_VDD_P8")],
        "SUPPLY_AUDIO_AMPLIFIER_5V",
    )
    builder.attach_supply_to_pins(
        sheet_audio_rgb, [("U13", "GROUND_PIN3"), ("U13", "GROUND_PIN11")], "SUPPLY_GROUND_GND"
    )
    builder.attach_supply_to_pins(
        sheet_audio_rgb, [("U13", "GROUND_PIN15"), ("U13", "GROUND_EXPOSED_THERMAL_PAD")], "SUPPLY_GROUND_GND"
    )
    builder.stub_net(
        sheet_audio_rgb, "U13", "SPEAKER_CLASS_D_OUTPUT_POSITIVE", "AUDIO_SPEAKER_OUTPUT_POSITIVE", NET_CLASS_AUDIO
    )
    builder.stub_net(
        sheet_audio_rgb, "U13", "SPEAKER_CLASS_D_OUTPUT_NEGATIVE", "AUDIO_SPEAKER_OUTPUT_NEGATIVE", NET_CLASS_AUDIO
    )

    # Series 1.0 kOhm R56 protects MAX98357A SD_MODE clamp diode (VDD+0.3V abs-max) when U14 audio rail is off.
    builder.place_series_passive(
        sheet_audio_rgb,
        "R56",
        "RESISTOR_0603_1K0",
        142.24,
        215.90,
        "AUDIO_AMPLIFIER_SD_MODE",
        "AUDIO_AMPLIFIER_SD_MODE_PIN",
        left_xref=True,
    )
    builder.place_shunt_passive(
        sheet_audio_rgb, "R52", "RESISTOR_0603_10K", 142.24, 187.96, "AUDIO_AMPLIFIER_SD_MODE_PIN"
    )
    builder.place_shunt_passive(
        sheet_audio_rgb,
        "R53",
        "RESISTOR_0603_0R",
        167.64,
        187.96,
        "AUDIO_AMPLIFIER_5V",
        bottom_net="AUDIO_AMPLIFIER_GAIN_SELECT",
        top_supply="SUPPLY_AUDIO_AMPLIFIER_5V",
        bottom_supply=None,
    )

    builder.add_part("J5", "JST_SM02B_GHS_TB_SPEAKER_HEADER", sheet_audio_rgb, 345.44, 241.30)
    builder.stub_net(sheet_audio_rgb, "J5", "SPEAKER_POSITIVE_PIN1", "AUDIO_SPEAKER_OUTPUT_POSITIVE", NET_CLASS_AUDIO)
    builder.stub_net(sheet_audio_rgb, "J5", "SPEAKER_NEGATIVE_PIN2", "AUDIO_SPEAKER_OUTPUT_NEGATIVE", NET_CLASS_AUDIO)
    builder.attach_supply_to_pins(
        sheet_audio_rgb, [("J5", "MOUNTING_TAB_LEFT_M1"), ("J5", "MOUNTING_TAB_RIGHT_M2")], "SUPPLY_GROUND_GND"
    )
    builder.add_note(
        sheet_audio_rgb,
        266.70,
        187.96,
        "Speaker: Same Sky CES-693118-34L200 (4 Ohm, 300 Hz F0, factory-sealed) + 300 Hz 2nd-order FW HPF.",
    )

    # 4.2 Coplanar Ambient RGB (U9 SN74LV1T34 -> 6x SK6812MINI-E D1-D6)
    builder.add_part("U9", "TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER", sheet_audio_rgb, 58.42, 109.22)
    builder.stub_net(sheet_audio_rgb, "U9", "LOGIC_INPUT_3V3_A", "AMBIENT_RGB_DATA_3V3", xref=True)
    builder.attach_supply(sheet_audio_rgb, "U9", "GROUND", "SUPPLY_GROUND_GND")
    builder.attach_supply(sheet_audio_rgb, "U9", "SUPPLY_VOLTAGE_5V_VCC", "SUPPLY_USB_HOST_5V_VBUS")
    builder.stub_net(sheet_audio_rgb, "U9", "LEVEL_SHIFTED_OUTPUT_5V_Y", "AMBIENT_RGB_LEVEL_SHIFTER_OUT")

    builder.place_shunt_passive(sheet_audio_rgb, "R54", "RESISTOR_0603_10K", 20.32, 60.96, "AMBIENT_RGB_DATA_3V3")
    builder.place_shunt_passive(
        sheet_audio_rgb,
        "C49",
        "CAPACITOR_0603_100NF",
        40.64,
        60.96,
        "USB_HOST_5V_VBUS",
        top_supply="SUPPLY_USB_HOST_5V_VBUS",
        net_class=NET_CLASS_POWER,
    )
    builder.place_series_passive(
        sheet_audio_rgb, "R55", "RESISTOR_0603_220R", 86.36, 60.96, "AMBIENT_RGB_LEVEL_SHIFTER_OUT", "AMBIENT_RGB_DATA_5V"
    )

    led_positions = [
        ("D1", "C50", 167.64, 114.30),
        ("D2", "C51", 254.00, 114.30),
        ("D3", "C52", 340.36, 114.30),
        ("D4", "C53", 167.64, 60.96),
        ("D5", "C54", 254.00, 60.96),
        ("D6", "C55", 340.36, 60.96),
    ]
    chain_nets = [
        "AMBIENT_RGB_DATA_5V",
        "AMBIENT_RGB_CHAIN_LED1_TO_LED2",
        "AMBIENT_RGB_CHAIN_LED2_TO_LED3",
        "AMBIENT_RGB_CHAIN_LED3_TO_LED4",
        "AMBIENT_RGB_CHAIN_LED4_TO_LED5",
        "AMBIENT_RGB_CHAIN_LED5_TO_LED6",
    ]
    for led_index, (led_refdes, capacitor_refdes, led_x, led_y) in enumerate(led_positions):
        builder.add_part(led_refdes, "OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED", sheet_audio_rgb, led_x, led_y)
        builder.attach_supply(sheet_audio_rgb, led_refdes, "POWER_5V_VDD", "SUPPLY_USB_HOST_5V_VBUS", stub_length=2.54)
        builder.attach_supply(sheet_audio_rgb, led_refdes, "GROUND_CHAMFER_PIN3", "SUPPLY_GROUND_GND", stub_length=2.54)
        builder.stub_net(sheet_audio_rgb, led_refdes, "DATA_INPUT_DIN", chain_nets[led_index], stub_length=5.08)
        if led_index < 5:
            builder.stub_net(sheet_audio_rgb, led_refdes, "DATA_OUTPUT_DOUT", chain_nets[led_index + 1], stub_length=5.08)
        builder.place_shunt_passive(
            sheet_audio_rgb,
            capacitor_refdes,
            "CAPACITOR_0603_100NF",
            led_x + 35.56,
            led_y - 5.08,
            "USB_HOST_5V_VBUS",
            top_supply="SUPPLY_USB_HOST_5V_VBUS",
            net_class=NET_CLASS_POWER,
        )

    return builder


def _load_matching_fusion_signoff(schematic_sha256: str) -> dict[str, object] | None:
    if not FUSION_SIGNOFF_PATH.exists():
        return None
    signoff = json.loads(FUSION_SIGNOFF_PATH.read_text(encoding="utf-8"))
    if signoff.get("schematic_sha256") != schematic_sha256:
        return None
    return signoff


def generate_verification_report(tree: ET.ElementTree, schematic_sha256: str) -> str:
    """Auto-derive BOM, netlist, unswitched VBUS capacitance, GPIO locks, and SHA-256-verified Fusion status."""
    root = tree.getroot()
    all_parts = root.findall("./drawing/schematic/parts/part")
    board_parts = [part for part in all_parts if not part.attrib["deviceset"].startswith("SUPPLY_")]

    deviceset_metadata: dict[str, dict[str, str]] = {}
    for deviceset in root.findall("./drawing/schematic/libraries/library/devicesets/deviceset"):
        technology = deviceset.find("./devices/device/technologies/technology")
        attributes = (
            {attr.attrib["name"]: attr.attrib.get("value", "") for attr in technology.findall("attribute")}
            if technology is not None
            else {}
        )
        deviceset_metadata[deviceset.attrib["name"]] = attributes

    bom_groups: dict[str, list[str]] = collections.defaultdict(list)
    for part in board_parts:
        bom_groups[part.attrib["deviceset"]].append(part.attrib["name"])

    merged_nets: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    for sheet in root.findall("./drawing/schematic/sheets/sheet"):
        for net in sheet.findall("./nets/net"):
            for pinref in net.findall("./segment/pinref"):
                merged_nets[net.attrib["name"]].append((pinref.attrib["part"], pinref.attrib["pin"]))

    dangling_nets = sorted(net_name for net_name, connections in merged_nets.items() if len(connections) < 2)
    pin_to_net = {(part_name, pin_name): net_name for net_name, connections in merged_nets.items() for part_name, pin_name in connections}

    vbus_capacitors: list[tuple[str, str, float]] = []
    for part in board_parts:
        deviceset_name = part.attrib["deviceset"]
        if not deviceset_name.startswith("CAPACITOR_"):
            continue
        if deviceset_name not in CAPACITOR_MICROFARAD_BY_DEVICESET:
            raise KeyError(f"Unmapped capacitor deviceset in VBUS capacitance audit: {deviceset_name}")
        refdes = part.attrib["name"]
        net_one = pin_to_net.get((refdes, "TERMINAL_1"))
        net_two = pin_to_net.get((refdes, "TERMINAL_2"))
        if {net_one, net_two} == {"USB_HOST_5V_VBUS", "GND"}:
            vbus_capacitors.append((refdes, deviceset_name, CAPACITOR_MICROFARAD_BY_DEVICESET[deviceset_name]))
    total_vbus_microfarads = sum(item[2] for item in vbus_capacitors)
    vbus_status = "PASS" if 1.0 <= total_vbus_microfarads <= 10.0 else "FAIL"

    forbidden_esp32_pins = [
        "DO_NOT_CONNECT_OCTAL_PSRAM_IO35",
        "DO_NOT_CONNECT_OCTAL_PSRAM_IO36",
        "DO_NOT_CONNECT_OCTAL_PSRAM_IO37",
        "GPIO3_STRAPPING_JTAG",
        "GPIO45_STRAPPING_VDD_SPI",
        "GPIO46_STRAPPING_BOOT_LOG",
    ]
    wired_forbidden = [pin for pin in forbidden_esp32_pins if ("U1", pin) in pin_to_net]
    psram_lock_text = "**`NC` (unconnected)**" if not wired_forbidden else f"**VIOLATION: {', '.join(wired_forbidden)}**"

    lines: list[str] = [
        "# OwO Terminal S1-Audio (V3) — Schematic Verification & BOM Report",
        "",
        "- **Canonical Schematic:** [`OwO-Terminal-S1-Audio-V3.sch`](./OwO-Terminal-S1-Audio-V3.sch)",
        f"- **Canonical Schematic SHA-256:** `{schematic_sha256}`",
        "- **Fusion Cloud Target:** `OwO/OwO Terminal/OwO-Terminal-S1-Audio-V3`",
        "- **Library Source:** `OwO-Custom-Parts` (`100%` project-dedicated custom library; `0` generic/community parts)",
        "- **Governing Specs:** `ADR-0011` (`V3` Rear Audio & P0 Locks), `ADR-0012` (5-Pin Resistive `POGO_DOCK_ID`), `AGENTS.md` ECAD Rules 1–7, `firmware/components/owo_core/include/owo_pins.h`",
        "",
        "## 1. Summary Metrics",
        "",
        "- **Modular Sheets:** `4` (`POWER_USB_HUB_AND_DOCK_IO`, `ESP32_S3_MCU_AND_USB_UART_BRIDGE`, `AMOLED_DISPLAY_AND_POWER_RAILS`, `REAR_AUDIO_AND_AMBIENT_RGB`)",
        f"- **Placed Board Components (excl. schematic supply symbols):** `{len(board_parts)}`",
        f"- **Unique BOM SKUs:** `{len(bom_groups)}` (`100%` from `OwO-Custom-Parts.lbr`)",
        f"- **Merged Electrical Nets:** `{len(merged_nets)}` (`{len(dangling_nets)}` single-pin dangling nets)",
        f"- **Unswitched `USB_HOST_5V_VBUS` Capacitance:** **`{total_vbus_microfarads:.2f} µF` nominal** (`≤ 10.0 µF` USB 2.0 §7.2.4.1 **{vbus_status}**)",
        "",
        "## 2. Unswitched `USB_HOST_5V_VBUS` Capacitance Audit (USB 2.0 §7.2.4.1)",
        "",
        "| RefDes | Deviceset | Capacitance (µF) |",
        "|---|---|---:|",
    ]
    for refdes, deviceset_name, capacitance_uf in sorted(vbus_capacitors, key=lambda item: int(item[0][1:])):
        lines.append(f"| `{refdes}` | `{deviceset_name}` | `{capacitance_uf:.2f}` |")
    lines.append(
        f"| **TOTAL** | **`{len(vbus_capacitors)}` capacitors** | **`{total_vbus_microfarads:.2f} µF` (`≤ 10.00 µF` {vbus_status})** |"
    )

    lines.extend([
        "",
        "## 3. ESP32-S3-WROOM-1-N16R8 GPIO Lock Table (`U1` vs `owo_pins.h` & `ADR-0012`)",
        "",
        "| Symbol Pin | Assigned Net | Notes |",
        "|---|---|---|",
    ])
    esp32_gpio_pins = sorted(
        [(pin_name, net_name) for (part_name, pin_name), net_name in pin_to_net.items() if part_name == "U1" and pin_name.startswith("GPIO")],
        key=lambda item: int(item[0].split("_")[0].replace("GPIO", "")),
    )
    for pin_name, net_name in esp32_gpio_pins:
        if pin_name == "GPIO1_SPARE":
            note = "ADR-0012 Port 4 TPS2553 EN (10k PD, high-Z at reset)"
        elif pin_name == "GPIO2_SPARE":
            note = "ADR-0012 Port 4 TPS2553 active-LOW overcurrent fault sense (10k PU)"
        else:
            note = "Locked to owo_pins.h / OwO-Custom-Parts"
        lines.append(f"| `{pin_name}` | `{net_name}` | {note} |")
    lines.append(f"| `DO_NOT_CONNECT_OCTAL_PSRAM_IO35..37` / `GPIO3,45,46` | {psram_lock_text} | Verified against parsed netlist |")

    lines.extend([
        "",
        "## 4. `ADR-0012` 5-Pin Resistive `POGO_DOCK_ID` Safety Truth Table",
        "",
        "| Physical State | Pin 5 Resistance to `GND` | `POGO_DOCK_ID_ADC` (`GPIO5`) | `POGO_DOCK_POWER_ENABLE` (`GPIO1`) | Front `5V` (`J3.1`) |",
        "|---|---|---:|---|---|",
        "| Reset / Bootloader | Any | Ignored | `LOW` (`R22 = 10 kΩ` PD) | **`0.00 V` OFF** |",
        "| Undocked (Open) | `∞` | `3.30 V` (`> 2.8 V`) | `LOW` | **`0.00 V` OFF** |",
        "| Short / Paperclip / Bezel | `~0 Ω` | `0.00 V` (`< 0.5 V`) | `LOW` (Rejected) | **`0.00 V` OFF** |",
        "| Valid `OwO Pad` Docked | `10.0 kΩ` ±1% | `1.65 V` (`1.35–1.95 V`) | `HIGH` (drops `LOW` if `GPIO2` `OCS_N4` asserts) | **`+5.00 V` ON (`U6` `TPS2553`)** |",
        "",
        "## 5. Consolidated Bill of Materials (`OwO-Custom-Parts`)",
        "",
        "| Qty | Deviceset | Manufacturer | MPN | RefDes |",
        "|---:|---|---|---|---|",
    ])
    for deviceset_name in sorted(bom_groups):
        refdes_list = sorted(bom_groups[deviceset_name])
        metadata = deviceset_metadata.get(deviceset_name, {})
        manufacturer = metadata.get("MANUFACTURER", "")
        mpn = metadata.get("MPN", "")
        lines.append(f"| {len(refdes_list)} | `{deviceset_name}` | `{manufacturer}` | `{mpn}` | `{', '.join(refdes_list)}` |")

    signoff = _load_matching_fusion_signoff(schematic_sha256)
    lines.extend(["", "## 6. Live Autodesk Fusion Electronics Verification & Export Sign-Off", ""])
    if signoff is None:
        lines.append(
            "- **Status:** `PENDING LIVE FUSION VERIFICATION` (no `fusion-signoff.json` matching current `.sch` SHA-256)."
        )
    else:
        lines.extend([
            f"- **Fusion Cloud Design:** `{signoff['fusion_design']}` (`v{signoff['fusion_version']}`, saved & closed cleanly; `0` modified documents).",
            f"  - Project (`.fprj`): `{signoff['fprj_urn']}`",
            f"  - Schematic (`.fsch`): `{signoff['fsch_urn']}`",
            f"  - Linked Board (`.fbrd`): `{signoff['fbrd_urn']}`",
            f"  - Library Link (`OwO/Libraries/OwO-Custom-Parts`, `v1`): `{signoff['library_urn']}` (`100%` of `{signoff['total_instances']}` schematic instances — `{signoff['board_parts']}` board components + `{signoff['supply_parts']}` supply symbols).",
            f"- **Live Fusion `run_erc`:** **`{signoff['erc_errors']}` ERC errors** (`0` 200-series errors; `0` overlap/short/dangling/close-wire warnings); `{signoff['erc_code_104_warnings']}` expected benign `code 104` warnings (`POWER pin <verbose_name> connected to <rail>` under `AGENTS.md` ECAD Rule 5). Unused `CP2102N` (`U3`) modem inputs (`CTS`, `DSR`, `DCD`) carry explicit Fusion `unconnectMarks`.",
            f"- **Live Fusion `review_schematic`:** **`{signoff['review_errors']}` errors**, `{signoff['review_warnings']}` intentional `unconnected_pin` warnings, `{signoff['review_info']}` info (`missing_jlc_code` + `NOT-CONNECTED-PINS` marker net).",
            f"- **1:1 Netlist Parity:** Fusion-exported `.sch` matches canonical `OwO-Terminal-S1-Audio-V3.sch` 100% (`{signoff['board_parts']}` board parts, `{signoff['merged_nets']}` merged nets).",
            "- **Local Committed Fusion Outputs:** [`OwO-Terminal-S1-Audio-V3.fsch`](./OwO-Terminal-S1-Audio-V3.fsch), [`OwO-Terminal-S1-Audio-V3.fbrd`](./OwO-Terminal-S1-Audio-V3.fbrd), [`OwO-Terminal-S1-Audio-V3.fprj`](./OwO-Terminal-S1-Audio-V3.fprj), [`OwO-Terminal-S1-Audio-V3.pdf`](./OwO-Terminal-S1-Audio-V3.pdf) (`4` landscape sheets), [`OwO-Terminal-S1-Audio-V3-bom.csv`](./OwO-Terminal-S1-Audio-V3-bom.csv), and [`fusion-signoff.json`](./fusion-signoff.json). (`OwO/Libraries/OwO-Custom-Parts` native `.flbr` archive is confirmed available in Fusion's local cache for follow-up export outside `#23`.)",
        ])

    lines.extend([
        "",
        "## 7. Open Manufacturing Dry-Fit Gate & Logged Decisions",
        "",
        "- **`Hirose FH35C-45S-0.3SHW(50)` (`J4`):** Physical Pin-1 orientation against bare `BOE B024JMV-N50-6DP0` / `American Bright AB-J240-A800R` AMOLED FPC remains gated by `#22` physical sample dry-fit prior to `#7` PCBWay Gerber freeze.",
        "- **Logged `RULE-011` Calls (`GPIO1` & `GPIO2`):** `ADR-0012` `POGO_DOCK_POWER_ENABLE` is assigned to clean non-strapping, non-PSRAM, non-JTAG `ESP32-S3` `GPIO1` (`GPIO1_SPARE`, high-Z at reset, `R22 = 10 kΩ` pull-down) and `POGO_DOCK_PORT4_OVERCURRENT_N` is routed to `GPIO2` (`GPIO2_SPARE`, `R17 = 10 kΩ` pull-up) so firmware immediately shuts off Port 4 on overcurrent. Updating `firmware/components/owo_core/include/owo_pins.h` for `ADR-0012` is logged as a follow-up finding outside `#23`.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    """Generate OwO-Terminal-S1-Audio-V3.sch and schematic-verification-report.md."""
    builder = build_owo_terminal_v3_schematic()
    tree = builder.build_xml()
    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    xml_body = ET.tostring(tree.getroot(), encoding="unicode")
    full_xml = '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE eagle SYSTEM "eagle.dtd">\n' + xml_body + "\n"
    SCHEMATIC_OUTPUT_PATH.write_text(full_xml, encoding="utf-8")
    schematic_sha256 = hashlib.sha256(full_xml.encode("utf-8")).hexdigest()
    REPORT_OUTPUT_PATH.write_text(generate_verification_report(tree, schematic_sha256), encoding="utf-8")
    print(f"Wrote {SCHEMATIC_OUTPUT_PATH} ({len(full_xml)} bytes, sha256={schematic_sha256[:12]}) and {REPORT_OUTPUT_PATH}")


if __name__ == "__main__":
    main()
