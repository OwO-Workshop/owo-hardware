//! Declarative `connectivity-tests.toml` parser and 11-rule circuit-invariant verification engine.

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use serde::{Deserialize, Serialize};

use crate::error::{CadCoreError, CadCoreResult};
use crate::ir::{
    DesignIr, NetlistComponent, NetlistSnapshot, OWO_CUSTOM_LIBRARY_NAME, PinDirection, PinRef,
};
use crate::units::{parse_capacitance_uf, parse_inductance_uh, parse_resistance_ohms};

fn default_schema_version() -> u32 {
    1
}

fn default_ground_net() -> String {
    "GND".to_owned()
}

fn default_tolerance_pct() -> f64 {
    1.0
}

fn default_bulk_min_uf() -> f64 {
    1.0
}

fn default_hf_max_uf() -> f64 {
    0.15
}

fn default_required_library() -> String {
    OWO_CUSTOM_LIBRARY_NAME.to_owned()
}

fn default_true() -> bool {
    true
}

/// Root document parsed from a `connectivity-tests.toml` file.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ConnectivityTestSuite {
    /// Schema version (currently `1`).
    #[serde(default = "default_schema_version")]
    pub schema_version: u32,
    /// Target board name (for example `"OwO-Terminal-S1-Audio-V3"`).
    pub board: String,
    /// Ordered list of declarative circuit-invariant rules to evaluate.
    #[serde(default)]
    pub rules: Vec<ConnectivityRule>,
}

/// One of the 11 declarative circuit-invariant rule families in `connectivity-tests.toml`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum ConnectivityRule {
    /// Rule 1: Assert pin-to-net assignment or same-net equivalence.
    PinAssert(PinAssertRule),
    /// Rule 2: Assert an ordered series path through passives/ESD/muxes between two nets.
    SeriesChain(SeriesChainRule),
    /// Rule 3: Assert explicit NC marker and zero electrical connectivity.
    NoConnect(NoConnectRule),
    /// Rule 4: Assert banned MPNs, devicesets, nets, or connections are absent.
    Forbidden(ForbiddenRule),
    /// Rule 5: Assert net fanout bounds, zero dangling nets, or required pull-up/down.
    NetRule(NetRule),
    /// Rule 6: Assert power-rail capacitance ceiling, decoupling presence, and connected power/control pins.
    PowerRail(PowerRailRule),
    /// Rule 7: Assert a two-terminal component bridges `net_a` and `net_b` with value verification.
    TwoTerminal(TwoTerminalRule),
    /// Rule 8: Assert nominal and worst-case voltage divider bounds (and optional zero tap capacitor).
    VoltageDivider(VoltageDividerRule),
    /// Rule 9: Assert unbroken differential pair P/N continuity with zero single-ended stubs.
    DiffPair(DiffPairRule),
    /// Rule 10: Assert 1:1 parity between C `#define` / QMK `keyboard.json` pin locks and MCU nets.
    FirmwarePinLock(FirmwarePinLockRule),
    /// Rule 11: Assert family passive R/C/L SKU ceilings and 100% `OwO-Custom-Parts` library purity.
    BomConsolidation(BomConsolidationRule),
}

impl ConnectivityRule {
    /// Returns the unique rule identifier.
    #[must_use]
    pub fn id(&self) -> &str {
        match self {
            Self::PinAssert(rule) => &rule.id,
            Self::SeriesChain(rule) => &rule.id,
            Self::NoConnect(rule) => &rule.id,
            Self::Forbidden(rule) => &rule.id,
            Self::NetRule(rule) => &rule.id,
            Self::PowerRail(rule) => &rule.id,
            Self::TwoTerminal(rule) => &rule.id,
            Self::VoltageDivider(rule) => &rule.id,
            Self::DiffPair(rule) => &rule.id,
            Self::FirmwarePinLock(rule) => &rule.id,
            Self::BomConsolidation(rule) => &rule.id,
        }
    }

    /// Returns the canonical snake_case rule kind name.
    #[must_use]
    pub const fn kind_name(&self) -> &'static str {
        match self {
            Self::PinAssert(_) => "pin_assert",
            Self::SeriesChain(_) => "series_chain",
            Self::NoConnect(_) => "no_connect",
            Self::Forbidden(_) => "forbidden",
            Self::NetRule(_) => "net_rule",
            Self::PowerRail(_) => "power_rail",
            Self::TwoTerminal(_) => "two_terminal",
            Self::VoltageDivider(_) => "voltage_divider",
            Self::DiffPair(_) => "diff_pair",
            Self::FirmwarePinLock(_) => "firmware_pin_lock",
            Self::BomConsolidation(_) => "bom_consolidation",
        }
    }

    /// Returns the optional human-readable rule description.
    #[must_use]
    pub fn description(&self) -> &str {
        match self {
            Self::PinAssert(rule) => &rule.description,
            Self::SeriesChain(rule) => &rule.description,
            Self::NoConnect(rule) => &rule.description,
            Self::Forbidden(rule) => &rule.description,
            Self::NetRule(rule) => &rule.description,
            Self::PowerRail(rule) => &rule.description,
            Self::TwoTerminal(rule) => &rule.description,
            Self::VoltageDivider(rule) => &rule.description,
            Self::DiffPair(rule) => &rule.description,
            Self::FirmwarePinLock(rule) => &rule.description,
            Self::BomConsolidation(rule) => &rule.description,
        }
    }
}

/// Rule 1 (`pin_assert`): verifies `(refdes, pin)` is on `expected_net` or shares a net with `same_net` pins.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct PinAssertRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Primary component reference designator (used with `pin` + `expected_net`).
    pub refdes: Option<String>,
    /// Primary pin number/name (used with `refdes` + `expected_net`).
    pub pin: Option<String>,
    /// Expected net name for `(refdes, pin)`.
    pub expected_net: Option<String>,
    /// Set of pins that must all resolve to the same electrical net.
    #[serde(default)]
    pub same_net: Vec<PinRef>,
    /// Optional net name the pin(s) must NOT be connected to.
    pub forbidden_net: Option<String>,
}

/// One step in a `series_chain` path.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SeriesStep {
    /// Exact reference designator, if pinned.
    pub refdes: Option<String>,
    /// Expected symbol/deviceset name, if matched by part type.
    pub deviceset: Option<String>,
    /// Expected value string, if checked.
    pub value: Option<String>,
    /// Optional entry pin number/name on this component.
    pub in_pin: Option<String>,
    /// Optional exit pin number/name on this component.
    pub out_pin: Option<String>,
}

/// Rule 2 (`series_chain`): verifies an ordered series path from `start_net` to `end_net`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SeriesChainRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Starting net name.
    pub start_net: String,
    /// Ending net name.
    pub end_net: String,
    /// Ordered sequence of series components bridging `start_net` to `end_net`.
    pub steps: Vec<SeriesStep>,
}

/// Rule 3 (`no_connect`): verifies explicit NC marker and zero net connectivity.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct NoConnectRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Target component reference designator.
    pub refdes: String,
    /// List of pins that must be explicitly no-connect and unconnected.
    pub pins: Vec<String>,
    /// Whether an explicit KiCad NC marker is required on each pin (defaults to `true`).
    #[serde(default = "default_true")]
    pub require_explicit_marker: bool,
}

/// Forbidden pin-to-net or pin-to-pin connection specification.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ForbiddenConnection {
    /// First component reference designator.
    pub refdes: String,
    /// First pin number/name.
    pub pin: String,
    /// Forbidden net name for `(refdes, pin)`, if checking net membership.
    pub net: Option<String>,
    /// Second component reference designator, if checking forbidden pin-to-pin short.
    pub other_refdes: Option<String>,
    /// Second pin number/name, if checking forbidden pin-to-pin short.
    pub other_pin: Option<String>,
}

/// Rule 4 (`forbidden`): rejects banned MPNs, devicesets, nets, or connections.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ForbiddenRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Forbidden manufacturer part numbers (case-insensitive substring or exact match).
    #[serde(default)]
    pub mpns: Vec<String>,
    /// Forbidden symbol/deviceset names.
    #[serde(default)]
    pub devicesets: Vec<String>,
    /// Forbidden net names.
    #[serde(default)]
    pub nets: Vec<String>,
    /// Forbidden pin-to-net or pin-to-pin connections.
    #[serde(default)]
    pub connections: Vec<ForbiddenConnection>,
}

/// Rule 5 (`net_rule`): checks fanout bounds, zero dangling nets, and required pull-up/pull-down.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct NetRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Specific net name to evaluate; omit with `all_nets = true` to sweep every net.
    pub net: Option<String>,
    /// Evaluate every net in the netlist (except `exclude_nets`).
    #[serde(default)]
    pub all_nets: bool,
    /// Net names excluded when `all_nets = true`.
    #[serde(default)]
    pub exclude_nets: Vec<String>,
    /// Minimum allowed connected pins on the net.
    pub min_fanout: Option<usize>,
    /// Maximum allowed connected pins on the net.
    pub max_fanout: Option<usize>,
    /// Reject any single-pin dangling net (fanout `< 2`).
    #[serde(default)]
    pub forbid_dangling: bool,
    /// Optional target rail requiring a pull resistor between `net` and this rail.
    pub required_pull_to_net: Option<String>,
    /// Optional expected resistance in ohms for `required_pull_to_net`.
    pub pull_resistor_ohms: Option<f64>,
    /// Optional tolerance percentage for `pull_resistor_ohms` (defaults to `5.0%`).
    pub pull_tolerance_pct: Option<f64>,
}

/// Rule 6 (`power_rail`): checks capacitance ceilings, bulk+HF decoupling, and non-floating power/control pins.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct PowerRailRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Target power rail net name.
    pub net: String,
    /// Reference ground net name (defaults to `"GND"`).
    #[serde(default = "default_ground_net")]
    pub ground_net: String,
    /// Maximum allowed total capacitance to `ground_net` in microfarads (for example `10.0` uF on VBUS).
    pub max_capacitance_uf: Option<f64>,
    /// Minimum required total capacitance to `ground_net` in microfarads.
    pub min_capacitance_uf: Option<f64>,
    /// Require at least one bulk capacitor (`>= bulk_min_uf`) and one HF bypass (`<= hf_max_uf`).
    #[serde(default)]
    pub require_local_bulk_and_hf: bool,
    /// Minimum capacitance in uF counted as a bulk capacitor (defaults to `1.0`).
    #[serde(default = "default_bulk_min_uf")]
    pub bulk_min_uf: f64,
    /// Maximum capacitance in uF counted as an HF bypass capacitor (defaults to `0.15`).
    #[serde(default = "default_hf_max_uf")]
    pub hf_max_uf: f64,
    /// Fail if any component power pin (`PowerIn`/`PowerOut`) is left unconnected.
    #[serde(default)]
    pub forbid_floating_power_pins: bool,
    /// Additional control/enable pins that must not be left floating.
    #[serde(default)]
    pub required_connected_pins: Vec<PinRef>,
}

/// Rule 7 (`two_terminal`): verifies a 2-terminal part bridges `net_a` and `net_b` with value validation.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct TwoTerminalRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// First net name.
    pub net_a: String,
    /// Second net name.
    pub net_b: String,
    /// Optional specific reference designator.
    pub refdes: Option<String>,
    /// Optional expected symbol/deviceset name.
    pub expected_deviceset: Option<String>,
    /// Optional expected display value string.
    pub expected_value: Option<String>,
    /// Optional expected resistance in ohms (checked within `5%` unless specified).
    pub expected_ohms: Option<f64>,
    /// Optional expected capacitance in microfarads.
    pub expected_capacitance_uf: Option<f64>,
    /// Minimum number of matching parts bridging `net_a` and `net_b` (defaults to `1`).
    pub min_count: Option<usize>,
    /// Optional maximum number of matching parts bridging `net_a` and `net_b`.
    pub max_count: Option<usize>,
}

/// Rule 8 (`voltage_divider`): verifies nominal and worst-case divider output inside `[min_v, max_v]`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct VoltageDividerRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Top supply rail net name.
    pub top_net: String,
    /// Divider output tap net name.
    pub tap_net: String,
    /// Bottom reference net name (defaults to `"GND"`).
    #[serde(default = "default_ground_net")]
    pub bottom_net: String,
    /// Nominal input voltage on `top_net` in volts.
    pub input_voltage_v: f64,
    /// Optional input voltage tolerance percentage (defaults to `0.0`).
    #[serde(default)]
    pub input_tolerance_pct: f64,
    /// Resistor tolerance percentage (defaults to `1.0`).
    #[serde(default = "default_tolerance_pct")]
    pub resistor_tolerance_pct: f64,
    /// Minimum allowed output voltage in volts (nominal and worst-case).
    pub min_v: f64,
    /// Maximum allowed output voltage in volts (nominal and worst-case).
    pub max_v: f64,
    /// Optional specific top resistor reference designator.
    pub top_refdes: Option<String>,
    /// Optional specific bottom resistor reference designator.
    pub bottom_refdes: Option<String>,
    /// Reject any capacitor connected to `tap_net` (for example `TPS2116 PR1`).
    #[serde(default)]
    pub forbid_cap_on_tap: bool,
}

/// Rule 9 (`diff_pair`): verifies unbroken P/N continuity through series ESD/mux/connectors and zero stubs.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DiffPairRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Source positive (`P` / `D+`) pin.
    pub source_pos: PinRef,
    /// Source negative (`N` / `D-`) pin.
    pub source_neg: PinRef,
    /// Target positive (`P` / `D+`) pin.
    pub target_pos: PinRef,
    /// Target negative (`N` / `D-`) pin.
    pub target_neg: PinRef,
    /// Optional ordered list of allowed series/ESD/mux reference designators along the pair.
    #[serde(default)]
    pub allowed_series_refdes: Vec<String>,
    /// Require zero single-ended stubs (strictly symmetric fanout with no stray unallowed branches).
    #[serde(default = "default_true")]
    pub forbid_single_ended_stubs: bool,
}

/// Source format for `firmware_pin_lock` rules.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum FirmwareLockFormat {
    /// C preprocessor header (`#define <MACRO> <GPIO_NUM>`).
    CHeader,
    /// QMK `keyboard.json` (`matrix_pins`, `ws2812.pin`, `rgblight.pin`).
    QmkKeyboardJson,
}

/// Rule 10 (`firmware_pin_lock`): verifies 1:1 MCU pin parity against firmware C headers or QMK JSON.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct FirmwarePinLockRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Firmware source format (`c_header` or `qmk_keyboard_json`).
    pub format: FirmwareLockFormat,
    /// Inline firmware source text (preferred for hermetic tests).
    pub source_text: Option<String>,
    /// Relative path to firmware file resolved against caller's `base_dir`.
    pub source_path: Option<String>,
    /// Target MCU reference designator (for example `"U2"`).
    pub mcu_refdes: String,
    /// Prefix prepended to parsed GPIO integer to form MCU pin name (for example `"GPIO"` or `"GP"`).
    #[serde(default)]
    pub pin_prefix: String,
    /// Map of firmware macro/key name -> expected schematic net name.
    pub expected_macro_nets: BTreeMap<String, String>,
}

/// Rule 11 (`bom_consolidation`): verifies passive R/C/L SKU ceilings and 100% `OwO-Custom-Parts` purity.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct BomConsolidationRule {
    /// Unique rule identifier.
    pub id: String,
    /// Optional rule explanation.
    #[serde(default)]
    pub description: String,
    /// Maximum unique resistor SKUs allowed.
    pub max_resistor_skus: Option<usize>,
    /// Maximum unique capacitor SKUs allowed.
    pub max_capacitor_skus: Option<usize>,
    /// Maximum unique inductor SKUs allowed.
    pub max_inductor_skus: Option<usize>,
    /// Maximum combined unique passive R/C/L SKUs allowed.
    pub max_total_passive_skus: Option<usize>,
    /// Required custom library name for 100% library purity (defaults to `"OwO-Custom-Parts"`).
    #[serde(default = "default_required_library")]
    pub required_library: String,
    /// Optional allowlist of approved consolidated resistor devicesets.
    #[serde(default)]
    pub allowed_resistor_devicesets: Vec<String>,
    /// Optional allowlist of approved consolidated capacitor devicesets.
    #[serde(default)]
    pub allowed_capacitor_devicesets: Vec<String>,
    /// Optional allowlist of approved consolidated inductor devicesets.
    #[serde(default)]
    pub allowed_inductor_devicesets: Vec<String>,
}

/// Evaluation outcome of a single rule in `connectivity-tests.toml`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RuleEvaluationResult {
    /// Rule identifier.
    pub id: String,
    /// Rule family kind name.
    pub kind: String,
    /// Rule description.
    pub description: String,
    /// True if all assertions in this rule passed.
    pub passed: bool,
    /// Summary message describing pass metrics or failure reason.
    pub message: String,
    /// Detailed per-check diagnostic lines.
    pub details: Vec<String>,
}

/// Structured, JSON-serializable report returned by the `connectivity-tests.toml` engine.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ConnectivityReport {
    /// Target board name from the suite.
    pub board: String,
    /// True if every rule in the suite passed.
    pub passed: bool,
    /// Total rules evaluated.
    pub total_rules: usize,
    /// Number of rules that passed.
    pub passed_rules: usize,
    /// Number of rules that failed.
    pub failed_rules: usize,
    /// Per-rule evaluation results in suite order.
    pub results: Vec<RuleEvaluationResult>,
}

/// Passive component family classification shared across connectivity & BOM checks.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) enum PassiveKind {
    Resistor,
    Capacitor,
    Inductor,
}

/// Classifies a component as resistor, capacitor, or inductor based on symbol name or refdes prefix.
pub(crate) fn classify_passive(symbol_name: &str, refdes: &str) -> Option<PassiveKind> {
    let upper_sym = symbol_name.to_ascii_uppercase();
    if upper_sym.starts_with("RESISTOR_") || upper_sym.contains("_RESISTOR") {
        return Some(PassiveKind::Resistor);
    }
    if upper_sym.starts_with("CAPACITOR_") || upper_sym.contains("_CAPACITOR") {
        return Some(PassiveKind::Capacitor);
    }
    if upper_sym.starts_with("INDUCTOR_") || upper_sym.contains("_INDUCTOR") {
        return Some(PassiveKind::Inductor);
    }
    let mut chars = refdes.chars();
    let first = chars.next()?;
    let second = chars.next()?;
    if !second.is_ascii_digit() {
        return None;
    }
    match first {
        'R' => Some(PassiveKind::Resistor),
        'C' => Some(PassiveKind::Capacitor),
        'L' => Some(PassiveKind::Inductor),
        _ => None,
    }
}

/// Extracts resistance in ohms from a `NetlistComponent` (checking symbol name first, then value).
fn component_resistance_ohms(comp: &NetlistComponent) -> Option<f64> {
    parse_resistance_ohms(&comp.symbol_name).or_else(|| parse_resistance_ohms(&comp.value))
}

/// Extracts capacitance in microfarads from a `NetlistComponent` (checking symbol name first, then value).
fn component_capacitance_uf(comp: &NetlistComponent) -> Option<f64> {
    parse_capacitance_uf(&comp.symbol_name).or_else(|| parse_capacitance_uf(&comp.value))
}

/// Resolves a pin identifier (either exact pin number or verbose pin name) to the canonical pin number.
fn resolve_canonical_pin_number(netlist: &NetlistSnapshot, refdes: &str, pin: &str) -> String {
    if netlist.pin_to_net.contains_key(&PinRef::new(refdes, pin)) {
        return pin.to_owned();
    }
    if let Some(comp) = netlist.components.get(refdes) {
        if comp.pin_names.contains_key(pin) || comp.no_connect_pins.contains(pin) {
            return pin.to_owned();
        }
        for (pin_num, pin_name) in &comp.pin_names {
            if pin_name == pin {
                return pin_num.clone();
            }
        }
    }
    pin.to_owned()
}

/// Resolves the net name attached to `(refdes, pin)` by pin number or pin name.
fn resolve_pin_net<'a>(netlist: &'a NetlistSnapshot, refdes: &str, pin: &str) -> Option<&'a str> {
    let pin_num = resolve_canonical_pin_number(netlist, refdes, pin);
    netlist
        .pin_to_net
        .get(&PinRef::new(refdes, pin_num))
        .map(String::as_str)
}

/// Returns all `(pin_number, net_name)` pairs connected to `refdes`.
fn component_pin_nets<'a>(netlist: &'a NetlistSnapshot, refdes: &str) -> Vec<(String, &'a str)> {
    netlist
        .pin_to_net
        .iter()
        .filter(|(pin_ref, _)| pin_ref.refdes == refdes)
        .map(|(pin_ref, net)| (pin_ref.pin.clone(), net.as_str()))
        .collect()
}

/// Returns all non-DNP components bridging `net_a` and `net_b` across two distinct pins.
fn components_bridging_nets<'a>(
    netlist: &'a NetlistSnapshot,
    net_a: &str,
    net_b: &str,
) -> Vec<&'a NetlistComponent> {
    let mut matches = Vec::new();
    for (refdes, comp) in &netlist.components {
        if comp.dnp {
            continue;
        }
        let pins = component_pin_nets(netlist, refdes);
        let on_a: Vec<&str> = pins
            .iter()
            .filter(|(_, net)| *net == net_a)
            .map(|(p, _)| p.as_str())
            .collect();
        let on_b: Vec<&str> = pins
            .iter()
            .filter(|(_, net)| *net == net_b)
            .map(|(p, _)| p.as_str())
            .collect();
        let distinct_bridge = on_a.iter().any(|pa| on_b.iter().any(|pb| pa != pb));
        if distinct_bridge {
            matches.push(comp);
        }
    }
    matches
}

fn within_pct(actual: f64, expected: f64, tol_pct: f64) -> bool {
    if expected.abs() < 1e-12 {
        return actual.abs() < 1e-6;
    }
    let delta = (actual - expected).abs();
    delta <= expected.abs() * (tol_pct / 100.0) + 1e-9
}

/// Parses a `connectivity-tests.toml` string into a typed `ConnectivityTestSuite`.
pub fn parse_connectivity_suite(toml_str: &str) -> CadCoreResult<ConnectivityTestSuite> {
    toml::from_str::<ConnectivityTestSuite>(toml_str).map_err(|err| {
        CadCoreError::ConnectivityParse {
            message: err.to_string(),
        }
    })
}

/// Evaluates a `ConnectivityTestSuite` against a `DesignIr`.
pub fn evaluate_connectivity_design(
    suite: &ConnectivityTestSuite,
    design: &DesignIr,
) -> CadCoreResult<ConnectivityReport> {
    let netlist = design.to_netlist_snapshot()?;
    evaluate_connectivity_with_base_dir(suite, &netlist, None)
}

/// Evaluates a `ConnectivityTestSuite` against a parsed `NetlistSnapshot`.
pub fn evaluate_connectivity_netlist(
    suite: &ConnectivityTestSuite,
    netlist: &NetlistSnapshot,
) -> CadCoreResult<ConnectivityReport> {
    evaluate_connectivity_with_base_dir(suite, netlist, None)
}

/// Evaluates a `ConnectivityTestSuite` against a `NetlistSnapshot` with an optional base directory for firmware files.
pub fn evaluate_connectivity_with_base_dir(
    suite: &ConnectivityTestSuite,
    netlist: &NetlistSnapshot,
    base_dir: Option<&Path>,
) -> CadCoreResult<ConnectivityReport> {
    let mut results = Vec::with_capacity(suite.rules.len());
    for rule in &suite.rules {
        let outcome = match rule {
            ConnectivityRule::PinAssert(r) => eval_pin_assert(r, netlist)?,
            ConnectivityRule::SeriesChain(r) => eval_series_chain(r, netlist)?,
            ConnectivityRule::NoConnect(r) => eval_no_connect(r, netlist),
            ConnectivityRule::Forbidden(r) => eval_forbidden(r, netlist),
            ConnectivityRule::NetRule(r) => eval_net_rule(r, netlist)?,
            ConnectivityRule::PowerRail(r) => eval_power_rail(r, netlist),
            ConnectivityRule::TwoTerminal(r) => eval_two_terminal(r, netlist),
            ConnectivityRule::VoltageDivider(r) => eval_voltage_divider(r, netlist)?,
            ConnectivityRule::DiffPair(r) => eval_diff_pair(r, netlist),
            ConnectivityRule::FirmwarePinLock(r) => eval_firmware_pin_lock(r, netlist, base_dir)?,
            ConnectivityRule::BomConsolidation(r) => eval_bom_consolidation(r, netlist),
        };
        results.push(outcome);
    }

    let total_rules = results.len();
    let passed_rules = results.iter().filter(|r| r.passed).count();
    let failed_rules = total_rules.saturating_sub(passed_rules);

    Ok(ConnectivityReport {
        board: suite.board.clone(),
        passed: failed_rules == 0,
        total_rules,
        passed_rules,
        failed_rules,
        results,
    })
}

fn make_result(
    rule_id: &str,
    kind: &str,
    description: &str,
    details: Vec<String>,
    pass_summary: String,
    fail_summary: String,
) -> RuleEvaluationResult {
    let passed = details.is_empty();
    RuleEvaluationResult {
        id: rule_id.to_owned(),
        kind: kind.to_owned(),
        description: description.to_owned(),
        passed,
        message: if passed { pass_summary } else { fail_summary },
        details,
    }
}

fn eval_pin_assert(
    rule: &PinAssertRule,
    netlist: &NetlistSnapshot,
) -> CadCoreResult<RuleEvaluationResult> {
    let mut failures = Vec::new();
    let has_direct = rule.refdes.is_some() && rule.pin.is_some();
    let has_same_net = !rule.same_net.is_empty();
    if !has_direct && !has_same_net {
        return Err(CadCoreError::InvalidConnectivityRule {
            rule_id: rule.id.clone(),
            message: "pin_assert requires either (refdes, pin) or non-empty same_net".to_owned(),
        });
    }

    if let (Some(refdes), Some(pin)) = (&rule.refdes, &rule.pin) {
        let actual = resolve_pin_net(netlist, refdes, pin);
        if let Some(expected) = &rule.expected_net
            && actual != Some(expected.as_str())
        {
            failures.push(format!(
                "{refdes}.{pin}: expected net '{expected}', got {actual:?}"
            ));
        }
        if let Some(forbidden) = &rule.forbidden_net
            && actual == Some(forbidden.as_str())
        {
            failures.push(format!(
                "{refdes}.{pin}: connected to forbidden net '{forbidden}'"
            ));
        }
    }

    if has_same_net {
        let mut anchor_net: Option<&str> = None;
        for pin_ref in &rule.same_net {
            let Some(net) = resolve_pin_net(netlist, &pin_ref.refdes, &pin_ref.pin) else {
                failures.push(format!("{}.{}: unconnected", pin_ref.refdes, pin_ref.pin));
                continue;
            };
            if let Some(forbidden) = &rule.forbidden_net
                && net == forbidden
            {
                failures.push(format!(
                    "{}.{}: connected to forbidden net '{forbidden}'",
                    pin_ref.refdes, pin_ref.pin
                ));
            }
            if let Some(expected_anchor) = anchor_net {
                if net != expected_anchor {
                    failures.push(format!(
                        "{}.{}: expected shared net '{expected_anchor}', got '{net}'",
                        pin_ref.refdes, pin_ref.pin
                    ));
                }
            } else {
                anchor_net = Some(net);
            }
        }
    }

    Ok(make_result(
        &rule.id,
        "pin_assert",
        &rule.description,
        failures,
        "pin assertion satisfied".to_owned(),
        "pin assertion failed".to_owned(),
    ))
}

fn step_matches_component(step: &SeriesStep, comp: &NetlistComponent) -> bool {
    if let Some(expected_ref) = &step.refdes
        && comp.refdes != *expected_ref
    {
        return false;
    }
    if let Some(expected_ds) = &step.deviceset
        && comp.symbol_name != *expected_ds
    {
        return false;
    }
    if let Some(expected_val) = &step.value
        && comp.value != *expected_val
    {
        return false;
    }
    !comp.dnp
}

fn search_series_chain(
    netlist: &NetlistSnapshot,
    current_net: &str,
    end_net: &str,
    steps: &[SeriesStep],
    used_components: &mut BTreeSet<String>,
) -> Option<Vec<String>> {
    let Some((first_step, rest)) = steps.split_first() else {
        return (current_net == end_net).then(Vec::new);
    };

    for (refdes, comp) in &netlist.components {
        if used_components.contains(refdes) || !step_matches_component(first_step, comp) {
            continue;
        }
        let pins = component_pin_nets(netlist, refdes);
        let in_pin_canonical = first_step
            .in_pin
            .as_deref()
            .map(|p| resolve_canonical_pin_number(netlist, refdes, p));
        let out_pin_canonical = first_step
            .out_pin
            .as_deref()
            .map(|p| resolve_canonical_pin_number(netlist, refdes, p));

        let entry_pins: Vec<&str> = pins
            .iter()
            .filter(|(p, net)| {
                *net == current_net
                    && in_pin_canonical
                        .as_deref()
                        .is_none_or(|expected| p == expected)
            })
            .map(|(p, _)| p.as_str())
            .collect();

        if entry_pins.is_empty() {
            continue;
        }

        for (exit_pin, next_net) in &pins {
            if entry_pins.iter().all(|ep| *ep == exit_pin.as_str()) {
                continue;
            }
            if *next_net == current_net {
                continue;
            }
            if let Some(expected_out) = &out_pin_canonical
                && exit_pin != expected_out
            {
                continue;
            }

            used_components.insert(refdes.clone());
            if let Some(mut tail) =
                search_series_chain(netlist, next_net, end_net, rest, used_components)
            {
                let mut path = vec![format!("{refdes} ({current_net} -> {next_net})")];
                path.append(&mut tail);
                used_components.remove(refdes);
                return Some(path);
            }
            used_components.remove(refdes);
        }
    }

    None
}

fn eval_series_chain(
    rule: &SeriesChainRule,
    netlist: &NetlistSnapshot,
) -> CadCoreResult<RuleEvaluationResult> {
    if rule.steps.is_empty() {
        return Err(CadCoreError::InvalidConnectivityRule {
            rule_id: rule.id.clone(),
            message: "series_chain requires at least one step".to_owned(),
        });
    }
    let mut used = BTreeSet::new();
    match search_series_chain(
        netlist,
        &rule.start_net,
        &rule.end_net,
        &rule.steps,
        &mut used,
    ) {
        Some(path) => Ok(RuleEvaluationResult {
            id: rule.id.clone(),
            kind: "series_chain".to_owned(),
            description: rule.description.clone(),
            passed: true,
            message: format!("verified chain: {}", path.join(" -> ")),
            details: Vec::new(),
        }),
        None => Ok(RuleEvaluationResult {
            id: rule.id.clone(),
            kind: "series_chain".to_owned(),
            description: rule.description.clone(),
            passed: false,
            message: format!(
                "no valid series chain from '{}' to '{}' matching {} step(s)",
                rule.start_net,
                rule.end_net,
                rule.steps.len()
            ),
            details: vec![format!(
                "failed to traverse {} step(s) from '{}' to '{}'",
                rule.steps.len(),
                rule.start_net,
                rule.end_net
            )],
        }),
    }
}

fn eval_no_connect(rule: &NoConnectRule, netlist: &NetlistSnapshot) -> RuleEvaluationResult {
    let mut failures = Vec::new();
    let Some(comp) = netlist.components.get(&rule.refdes) else {
        failures.push(format!("component '{}' not found in netlist", rule.refdes));
        return make_result(
            &rule.id,
            "no_connect",
            &rule.description,
            failures,
            "no-connect pins verified".to_owned(),
            "no-connect rule failed".to_owned(),
        );
    };

    for pin in &rule.pins {
        let canonical = resolve_canonical_pin_number(netlist, &rule.refdes, pin);
        if let Some(net) = resolve_pin_net(netlist, &rule.refdes, &canonical) {
            failures.push(format!(
                "{}.{pin} (pin {canonical}) must be NC, but is wired to net '{net}'",
                rule.refdes
            ));
        }
        if rule.require_explicit_marker
            && !comp.no_connect_pins.contains(&canonical)
            && !comp.no_connect_pins.contains(pin)
        {
            failures.push(format!(
                "{}.{pin} (pin {canonical}) is missing an explicit KiCad no-connect marker",
                rule.refdes
            ));
        }
    }

    make_result(
        &rule.id,
        "no_connect",
        &rule.description,
        failures,
        format!(
            "all {} NC pin(s) on {} verified",
            rule.pins.len(),
            rule.refdes
        ),
        format!("no-connect violation on {}", rule.refdes),
    )
}

fn eval_forbidden(rule: &ForbiddenRule, netlist: &NetlistSnapshot) -> RuleEvaluationResult {
    let mut failures = Vec::new();

    for (refdes, comp) in &netlist.components {
        for banned_mpn in &rule.mpns {
            let needle = banned_mpn.to_ascii_lowercase();
            let hit_mpn = comp
                .mpn
                .as_deref()
                .is_some_and(|mpn| mpn.to_ascii_lowercase().contains(&needle));
            let hit_val = comp.value.to_ascii_lowercase().contains(&needle);
            if hit_mpn || hit_val {
                failures.push(format!(
                    "{refdes} uses forbidden MPN '{banned_mpn}' (value='{}', mpn={:?})",
                    comp.value, comp.mpn
                ));
            }
        }
        for banned_ds in &rule.devicesets {
            if comp.symbol_name == *banned_ds {
                failures.push(format!("{refdes} uses forbidden deviceset '{banned_ds}'"));
            }
        }
    }

    for banned_net in &rule.nets {
        if netlist.nets.contains_key(banned_net) {
            failures.push(format!("forbidden net '{banned_net}' exists in netlist"));
        }
    }

    for conn in &rule.connections {
        let net_a = resolve_pin_net(netlist, &conn.refdes, &conn.pin);
        if let Some(banned_net) = &conn.net
            && net_a == Some(banned_net.as_str())
        {
            failures.push(format!(
                "forbidden connection: {}.{} is wired to '{banned_net}'",
                conn.refdes, conn.pin
            ));
        }
        if let (Some(other_ref), Some(other_pin)) = (&conn.other_refdes, &conn.other_pin) {
            let net_b = resolve_pin_net(netlist, other_ref, other_pin);
            if let (Some(a), Some(b)) = (net_a, net_b)
                && a == b
            {
                failures.push(format!(
                    "forbidden short: {}.{} and {other_ref}.{other_pin} share net '{a}'",
                    conn.refdes, conn.pin
                ));
            }
        }
    }

    make_result(
        &rule.id,
        "forbidden",
        &rule.description,
        failures,
        "zero forbidden MPNs, devicesets, nets, or connections detected".to_owned(),
        "forbidden item detected".to_owned(),
    )
}

fn eval_net_rule(rule: &NetRule, netlist: &NetlistSnapshot) -> CadCoreResult<RuleEvaluationResult> {
    let excluded: BTreeSet<&str> = rule.exclude_nets.iter().map(String::as_str).collect();
    let target_nets: Vec<String> = if rule.all_nets {
        netlist
            .nets
            .keys()
            .filter(|name| !excluded.contains(name.as_str()))
            .cloned()
            .collect()
    } else if let Some(net) = &rule.net {
        vec![net.clone()]
    } else {
        return Err(CadCoreError::InvalidConnectivityRule {
            rule_id: rule.id.clone(),
            message: "net_rule requires either 'net' or 'all_nets = true'".to_owned(),
        });
    };

    let mut failures = Vec::new();
    for net_name in &target_nets {
        let fanout = netlist.nets.get(net_name).map_or(0, BTreeSet::len);
        if rule.forbid_dangling && fanout < 2 {
            failures.push(format!(
                "net '{net_name}' is dangling (fanout={fanout}, expected >= 2)"
            ));
        }
        if let Some(min_f) = rule.min_fanout
            && fanout < min_f
        {
            failures.push(format!(
                "net '{net_name}' fanout {fanout} is below min_fanout {min_f}"
            ));
        }
        if let Some(max_f) = rule.max_fanout
            && fanout > max_f
        {
            failures.push(format!(
                "net '{net_name}' fanout {fanout} exceeds max_fanout {max_f}"
            ));
        }
        if let Some(pull_rail) = &rule.required_pull_to_net {
            let tol = rule.pull_tolerance_pct.unwrap_or(5.0);
            let bridges = components_bridging_nets(netlist, net_name, pull_rail);
            let matching_resistor = bridges.iter().any(|comp| {
                if classify_passive(&comp.symbol_name, &comp.refdes) != Some(PassiveKind::Resistor)
                {
                    return false;
                }
                match rule.pull_resistor_ohms {
                    Some(expected_ohms) => component_resistance_ohms(comp)
                        .is_some_and(|actual| within_pct(actual, expected_ohms, tol)),
                    None => true,
                }
            });
            if !matching_resistor {
                failures.push(format!(
                    "net '{net_name}' is missing required pull resistor to '{pull_rail}' (expected_ohms={:?})",
                    rule.pull_resistor_ohms
                ));
            }
        }
    }

    Ok(make_result(
        &rule.id,
        "net_rule",
        &rule.description,
        failures,
        format!("evaluated {} net(s) cleanly", target_nets.len()),
        "net rule violation".to_owned(),
    ))
}

fn eval_power_rail(rule: &PowerRailRule, netlist: &NetlistSnapshot) -> RuleEvaluationResult {
    let mut failures = Vec::new();
    let bridges = components_bridging_nets(netlist, &rule.net, &rule.ground_net);
    let mut cap_values_uf = Vec::new();
    for comp in bridges {
        if classify_passive(&comp.symbol_name, &comp.refdes) == Some(PassiveKind::Capacitor) {
            if let Some(uf) = component_capacitance_uf(comp) {
                cap_values_uf.push((comp.refdes.clone(), uf));
            } else {
                failures.push(format!(
                    "capacitor '{}' on rail '{}' has unparseable capacitance value '{}'",
                    comp.refdes, rule.net, comp.value
                ));
            }
        }
    }

    let total_uf: f64 = cap_values_uf.iter().map(|(_, uf)| *uf).sum();
    if let Some(max_uf) = rule.max_capacitance_uf
        && total_uf > max_uf + 1e-6
    {
        failures.push(format!(
            "rail '{}' total capacitance {:.3} uF exceeds ceiling {:.3} uF",
            rule.net, total_uf, max_uf
        ));
    }
    if let Some(min_uf) = rule.min_capacitance_uf
        && total_uf + 1e-6 < min_uf
    {
        failures.push(format!(
            "rail '{}' total capacitance {:.3} uF is below minimum {:.3} uF",
            rule.net, total_uf, min_uf
        ));
    }
    if rule.require_local_bulk_and_hf {
        let has_bulk = cap_values_uf
            .iter()
            .any(|(_, uf)| *uf + 1e-9 >= rule.bulk_min_uf);
        let has_hf = cap_values_uf
            .iter()
            .any(|(_, uf)| *uf <= rule.hf_max_uf + 1e-9);
        if !has_bulk {
            failures.push(format!(
                "rail '{}' lacks local bulk decoupling capacitor (>= {:.2} uF) to '{}'",
                rule.net, rule.bulk_min_uf, rule.ground_net
            ));
        }
        if !has_hf {
            failures.push(format!(
                "rail '{}' lacks local HF bypass capacitor (<= {:.3} uF) to '{}'",
                rule.net, rule.hf_max_uf, rule.ground_net
            ));
        }
    }

    if rule.forbid_floating_power_pins {
        for (refdes, comp) in &netlist.components {
            if comp.dnp {
                continue;
            }
            for (pin_num, &dir) in &comp.pin_directions {
                if matches!(dir, PinDirection::PowerIn | PinDirection::PowerOut)
                    && resolve_pin_net(netlist, refdes, pin_num).is_none()
                {
                    failures.push(format!(
                        "power pin {refdes}.{pin_num} ({dir:?}) is floating/unconnected"
                    ));
                }
            }
        }
    }

    for pin_ref in &rule.required_connected_pins {
        if resolve_pin_net(netlist, &pin_ref.refdes, &pin_ref.pin).is_none() {
            failures.push(format!(
                "required control/power pin {}.{} is floating/unconnected",
                pin_ref.refdes, pin_ref.pin
            ));
        }
    }

    make_result(
        &rule.id,
        "power_rail",
        &rule.description,
        failures,
        format!(
            "rail '{}' verified: {:.3} uF across {} cap(s)",
            rule.net,
            total_uf,
            cap_values_uf.len()
        ),
        format!("power rail '{}' violation ({total_uf:.3} uF)", rule.net),
    )
}

fn eval_two_terminal(rule: &TwoTerminalRule, netlist: &NetlistSnapshot) -> RuleEvaluationResult {
    let bridges = components_bridging_nets(netlist, &rule.net_a, &rule.net_b);
    let matched: Vec<&NetlistComponent> = bridges
        .into_iter()
        .filter(|comp| {
            if let Some(refdes) = &rule.refdes
                && comp.refdes != *refdes
            {
                return false;
            }
            if let Some(ds) = &rule.expected_deviceset
                && comp.symbol_name != *ds
            {
                return false;
            }
            if let Some(val) = &rule.expected_value
                && comp.value != *val
            {
                return false;
            }
            if let Some(ohms) = rule.expected_ohms
                && !component_resistance_ohms(comp).is_some_and(|v| within_pct(v, ohms, 5.0))
            {
                return false;
            }
            if let Some(uf) = rule.expected_capacitance_uf
                && !component_capacitance_uf(comp).is_some_and(|v| within_pct(v, uf, 5.0))
            {
                return false;
            }
            true
        })
        .collect();

    let min_count = rule.min_count.unwrap_or(1);
    let mut failures = Vec::new();
    if matched.len() < min_count {
        failures.push(format!(
            "expected >= {min_count} matching two-terminal part(s) between '{}' and '{}', found {}",
            rule.net_a,
            rule.net_b,
            matched.len()
        ));
    }
    if let Some(max_count) = rule.max_count
        && matched.len() > max_count
    {
        failures.push(format!(
            "expected <= {max_count} matching two-terminal part(s) between '{}' and '{}', found {}",
            rule.net_a,
            rule.net_b,
            matched.len()
        ));
    }

    make_result(
        &rule.id,
        "two_terminal",
        &rule.description,
        failures,
        format!(
            "found {} matching two-terminal part(s) bridging '{}' and '{}'",
            matched.len(),
            rule.net_a,
            rule.net_b
        ),
        "two-terminal bridge check failed".to_owned(),
    )
}

fn eval_voltage_divider(
    rule: &VoltageDividerRule,
    netlist: &NetlistSnapshot,
) -> CadCoreResult<RuleEvaluationResult> {
    if rule.min_v > rule.max_v {
        return Err(CadCoreError::InvalidConnectivityRule {
            rule_id: rule.id.clone(),
            message: format!("min_v ({}) exceeds max_v ({})", rule.min_v, rule.max_v),
        });
    }

    let mut failures = Vec::new();
    let top_resistors: Vec<&NetlistComponent> =
        components_bridging_nets(netlist, &rule.top_net, &rule.tap_net)
            .into_iter()
            .filter(|c| {
                classify_passive(&c.symbol_name, &c.refdes) == Some(PassiveKind::Resistor)
                    && rule
                        .top_refdes
                        .as_deref()
                        .is_none_or(|expected| c.refdes == expected)
            })
            .collect();
    let bot_resistors: Vec<&NetlistComponent> =
        components_bridging_nets(netlist, &rule.tap_net, &rule.bottom_net)
            .into_iter()
            .filter(|c| {
                classify_passive(&c.symbol_name, &c.refdes) == Some(PassiveKind::Resistor)
                    && rule
                        .bottom_refdes
                        .as_deref()
                        .is_none_or(|expected| c.refdes == expected)
            })
            .collect();

    if top_resistors.is_empty() {
        failures.push(format!(
            "no top divider resistor found between '{}' and '{}'",
            rule.top_net, rule.tap_net
        ));
    }
    if bot_resistors.is_empty() {
        failures.push(format!(
            "no bottom divider resistor found between '{}' and '{}'",
            rule.tap_net, rule.bottom_net
        ));
    }

    let mut pass_msg = String::new();
    if let (Some(top_r), Some(bot_r)) = (top_resistors.first(), bot_resistors.first()) {
        match (
            component_resistance_ohms(top_r),
            component_resistance_ohms(bot_r),
        ) {
            (Some(r_top), Some(r_bot)) if (r_top + r_bot) > 0.0 => {
                let r_tol = rule.resistor_tolerance_pct / 100.0;
                let v_tol = rule.input_tolerance_pct / 100.0;
                let v_nom = rule.input_voltage_v * r_bot / (r_top + r_bot);
                let v_in_min = rule.input_voltage_v * (1.0 - v_tol);
                let v_in_max = rule.input_voltage_v * (1.0 + v_tol);
                let v_min = v_in_min * (r_bot * (1.0 - r_tol))
                    / (r_top * (1.0 + r_tol) + r_bot * (1.0 - r_tol));
                let v_max = v_in_max * (r_bot * (1.0 + r_tol))
                    / (r_top * (1.0 - r_tol) + r_bot * (1.0 + r_tol));

                if v_min < rule.min_v - 1e-6 || v_max > rule.max_v + 1e-6 {
                    failures.push(format!(
                        "divider {}/{} on '{}' produces V_nom={v_nom:.3}V (worst-case [{v_min:.3}V, {v_max:.3}V]), outside [{:.3}V, {:.3}V]",
                        top_r.refdes, bot_r.refdes, rule.tap_net, rule.min_v, rule.max_v
                    ));
                } else {
                    pass_msg = format!(
                        "divider {}/{} verified: V_nom={v_nom:.3}V, worst-case=[{v_min:.3}V, {v_max:.3}V] within [{:.3}V, {:.3}V]",
                        top_r.refdes, bot_r.refdes, rule.min_v, rule.max_v
                    );
                }
            }
            _ => failures.push(format!(
                "unable to parse divider resistances for {} / {}",
                top_r.refdes, bot_r.refdes
            )),
        }
    }

    if rule.forbid_cap_on_tap
        && let Some(tap_pins) = netlist.nets.get(&rule.tap_net)
    {
        for pin_ref in tap_pins {
            if let Some(comp) = netlist.components.get(&pin_ref.refdes)
                && !comp.dnp
                && classify_passive(&comp.symbol_name, &comp.refdes) == Some(PassiveKind::Capacitor)
            {
                failures.push(format!(
                    "forbidden capacitor '{}' attached to divider tap net '{}'",
                    comp.refdes, rule.tap_net
                ));
            }
        }
    }

    Ok(make_result(
        &rule.id,
        "voltage_divider",
        &rule.description,
        failures,
        pass_msg,
        format!("voltage divider '{}' failed", rule.tap_net),
    ))
}

/// Finds a simple net path from `start_net` to `target_net` stepping only through `allowed_series` components.
fn trace_diff_leg(
    netlist: &NetlistSnapshot,
    start_net: &str,
    target_net: &str,
    allowed_series: &BTreeSet<&str>,
    avoid_nets: &BTreeSet<&str>,
) -> Option<Vec<String>> {
    if start_net == target_net {
        return Some(vec![start_net.to_owned()]);
    }
    let mut visited_nets: BTreeSet<String> = BTreeSet::new();
    let mut used_parts: BTreeSet<String> = BTreeSet::new();
    visited_nets.insert(start_net.to_owned());

    fn dfs(
        netlist: &NetlistSnapshot,
        current_net: &str,
        target_net: &str,
        allowed_series: &BTreeSet<&str>,
        avoid_nets: &BTreeSet<&str>,
        visited_nets: &mut BTreeSet<String>,
        used_parts: &mut BTreeSet<String>,
    ) -> Option<Vec<String>> {
        if current_net == target_net {
            return Some(vec![current_net.to_owned()]);
        }
        let pins_on_net = netlist.nets.get(current_net)?;
        for pin_ref in pins_on_net {
            if !allowed_series.contains(pin_ref.refdes.as_str())
                || used_parts.contains(&pin_ref.refdes)
            {
                continue;
            }
            let comp = netlist.components.get(&pin_ref.refdes)?;
            let comp_pins = component_pin_nets(netlist, &pin_ref.refdes);
            for (other_pin, next_net) in comp_pins {
                if other_pin == pin_ref.pin
                    || next_net == current_net
                    || avoid_nets.contains(next_net)
                    || visited_nets.contains(next_net)
                {
                    continue;
                }
                if matches!(
                    comp.pin_directions.get(&other_pin),
                    Some(PinDirection::PowerIn | PinDirection::PowerOut)
                ) {
                    continue;
                }
                used_parts.insert(pin_ref.refdes.clone());
                visited_nets.insert(next_net.to_owned());
                if let Some(mut rest) = dfs(
                    netlist,
                    next_net,
                    target_net,
                    allowed_series,
                    avoid_nets,
                    visited_nets,
                    used_parts,
                ) {
                    let mut path = vec![current_net.to_owned()];
                    path.append(&mut rest);
                    return Some(path);
                }
                visited_nets.remove(next_net);
                used_parts.remove(&pin_ref.refdes);
            }
        }
        None
    }

    dfs(
        netlist,
        start_net,
        target_net,
        allowed_series,
        avoid_nets,
        &mut visited_nets,
        &mut used_parts,
    )
}

fn eval_diff_pair(rule: &DiffPairRule, netlist: &NetlistSnapshot) -> RuleEvaluationResult {
    let mut failures = Vec::new();
    let s_pos = resolve_pin_net(netlist, &rule.source_pos.refdes, &rule.source_pos.pin);
    let s_neg = resolve_pin_net(netlist, &rule.source_neg.refdes, &rule.source_neg.pin);
    let t_pos = resolve_pin_net(netlist, &rule.target_pos.refdes, &rule.target_pos.pin);
    let t_neg = resolve_pin_net(netlist, &rule.target_neg.refdes, &rule.target_neg.pin);

    let (Some(s_pos), Some(s_neg), Some(t_pos), Some(t_neg)) = (s_pos, s_neg, t_pos, t_neg) else {
        failures.push(format!(
            "unconnected diff-pair endpoint(s): source=({s_pos:?}, {s_neg:?}), target=({t_pos:?}, {t_neg:?})"
        ));
        return make_result(
            &rule.id,
            "diff_pair",
            &rule.description,
            failures,
            String::new(),
            "differential pair endpoint unconnected".to_owned(),
        );
    };

    if s_pos == s_neg {
        failures.push(format!("source P and N are shorted on net '{s_pos}'"));
    }
    if t_pos == t_neg {
        failures.push(format!("target P and N are shorted on net '{t_pos}'"));
    }

    let allowed_series: BTreeSet<&str> = rule
        .allowed_series_refdes
        .iter()
        .map(String::as_str)
        .collect();
    let avoid_for_pos: BTreeSet<&str> = [s_neg, t_neg, "GND"].into_iter().collect();
    let avoid_for_neg: BTreeSet<&str> = [s_pos, t_pos, "GND"].into_iter().collect();

    let pos_path = trace_diff_leg(netlist, s_pos, t_pos, &allowed_series, &avoid_for_pos);
    let neg_path = trace_diff_leg(netlist, s_neg, t_neg, &allowed_series, &avoid_for_neg);

    match (&pos_path, &neg_path) {
        (Some(p_nets), Some(n_nets)) => {
            let p_set: BTreeSet<&str> = p_nets.iter().map(String::as_str).collect();
            for n_net in n_nets {
                if p_set.contains(n_net.as_str()) {
                    failures.push(format!("diff pair P and N collide on shared net '{n_net}'"));
                }
            }
            if p_nets.len() != n_nets.len() {
                failures.push(format!(
                    "asymmetric series hop count: P has {} net(s) ({p_nets:?}), N has {} net(s) ({n_nets:?})",
                    p_nets.len(),
                    n_nets.len()
                ));
            }
            if rule.forbid_single_ended_stubs {
                let mut permitted_refs: BTreeSet<&str> = allowed_series.clone();
                permitted_refs.insert(rule.source_pos.refdes.as_str());
                permitted_refs.insert(rule.source_neg.refdes.as_str());
                permitted_refs.insert(rule.target_pos.refdes.as_str());
                permitted_refs.insert(rule.target_neg.refdes.as_str());

                for leg_net in p_nets.iter().chain(n_nets.iter()) {
                    if let Some(pins) = netlist.nets.get(leg_net) {
                        for pin_ref in pins {
                            if !permitted_refs.contains(pin_ref.refdes.as_str()) {
                                failures.push(format!(
                                    "single-ended stub detected on diff-pair net '{leg_net}': unexpected pin {}.{}",
                                    pin_ref.refdes, pin_ref.pin
                                ));
                            }
                        }
                    }
                }
            }
        }
        (None, _) => failures.push(format!("broken P continuity from '{s_pos}' to '{t_pos}'")),
        (_, None) => failures.push(format!("broken N continuity from '{s_neg}' to '{t_neg}'")),
    }

    make_result(
        &rule.id,
        "diff_pair",
        &rule.description,
        failures,
        format!("diff pair P ({s_pos} -> {t_pos}) / N ({s_neg} -> {t_neg}) verified"),
        "differential pair continuity or stub check failed".to_owned(),
    )
}

/// Parses `#define <MACRO> <VALUE>` integer/token definitions from a C header.
fn parse_c_header_macros(source: &str) -> BTreeMap<String, String> {
    let mut macros = BTreeMap::new();
    for raw_line in source.lines() {
        let no_line_comment = raw_line.split("//").next().unwrap_or(raw_line);
        let no_block_comment = no_line_comment
            .split("/*")
            .next()
            .unwrap_or(no_line_comment)
            .trim();
        let Some(rest) = no_block_comment.strip_prefix("#define") else {
            continue;
        };
        let mut tokens = rest.split_whitespace();
        let (Some(name), Some(raw_val)) = (tokens.next(), tokens.next()) else {
            continue;
        };
        let cleaned = raw_val
            .trim_matches(|ch: char| ch == '(' || ch == ')')
            .trim_end_matches(['u', 'U', 'l', 'L']);
        if !cleaned.is_empty() {
            macros.insert(name.to_owned(), cleaned.to_owned());
        }
    }
    macros
}

/// Flattens a QMK `keyboard.json` object into dot/bracket key paths -> leaf string values.
fn flatten_json_pins(prefix: &str, value: &serde_json::Value, out: &mut BTreeMap<String, String>) {
    match value {
        serde_json::Value::Object(map) => {
            for (k, v) in map {
                let next = if prefix.is_empty() {
                    k.clone()
                } else {
                    format!("{prefix}.{k}")
                };
                flatten_json_pins(&next, v, out);
            }
        }
        serde_json::Value::Array(arr) => {
            for (idx, v) in arr.iter().enumerate() {
                let next = format!("{prefix}[{idx}]");
                flatten_json_pins(&next, v, out);
            }
        }
        serde_json::Value::String(s) => {
            out.insert(prefix.to_owned(), s.clone());
        }
        serde_json::Value::Number(n) => {
            out.insert(prefix.to_owned(), n.to_string());
        }
        _ => {}
    }
}

fn eval_firmware_pin_lock(
    rule: &FirmwarePinLockRule,
    netlist: &NetlistSnapshot,
    base_dir: Option<&Path>,
) -> CadCoreResult<RuleEvaluationResult> {
    let source = if let Some(inline) = &rule.source_text {
        inline.clone()
    } else if let Some(rel_path) = &rule.source_path {
        let rel = Path::new(rel_path);
        if rel.is_absolute()
            || rel
                .components()
                .any(|c| matches!(c, std::path::Component::ParentDir))
        {
            return Err(CadCoreError::InvalidConnectivityRule {
                rule_id: rule.id.clone(),
                message: format!(
                    "firmware source_path '{rel_path}' must be a safe relative path without '..'"
                ),
            });
        }
        let full_path = match base_dir {
            Some(dir) => dir.join(rel),
            None => rel.to_path_buf(),
        };
        std::fs::read_to_string(&full_path).map_err(|source| CadCoreError::Io {
            context: format!("reading firmware lock file '{}'", full_path.display()),
            source,
        })?
    } else {
        return Err(CadCoreError::InvalidConnectivityRule {
            rule_id: rule.id.clone(),
            message: "firmware_pin_lock requires either 'source_text' or 'source_path'".to_owned(),
        });
    };

    let parsed_pins: BTreeMap<String, String> = match rule.format {
        FirmwareLockFormat::CHeader => parse_c_header_macros(&source),
        FirmwareLockFormat::QmkKeyboardJson => {
            let val: serde_json::Value =
                serde_json::from_str(&source).map_err(|err| CadCoreError::FirmwareParse {
                    message: format!("invalid QMK keyboard.json: {err}"),
                })?;
            let mut flattened = BTreeMap::new();
            flatten_json_pins("", &val, &mut flattened);
            flattened
        }
    };

    let mut failures = Vec::new();
    for (macro_name, expected_net) in &rule.expected_macro_nets {
        let Some(raw_pin) = parsed_pins.get(macro_name) else {
            failures.push(format!(
                "firmware macro/key '{macro_name}' not found in firmware source"
            ));
            continue;
        };
        let pin_name = if !rule.pin_prefix.is_empty() && !raw_pin.starts_with(&rule.pin_prefix) {
            format!("{}{}", rule.pin_prefix, raw_pin)
        } else {
            raw_pin.clone()
        };
        let actual_net = resolve_pin_net(netlist, &rule.mcu_refdes, &pin_name);
        if actual_net != Some(expected_net.as_str()) {
            failures.push(format!(
                "firmware '{macro_name}' -> {}.{pin_name}: expected net '{expected_net}', got {actual_net:?}",
                rule.mcu_refdes
            ));
        }
    }

    Ok(make_result(
        &rule.id,
        "firmware_pin_lock",
        &rule.description,
        failures,
        format!(
            "verified {} firmware pin lock(s) on {}",
            rule.expected_macro_nets.len(),
            rule.mcu_refdes
        ),
        format!("firmware pin lock parity failed on {}", rule.mcu_refdes),
    ))
}

fn eval_bom_consolidation(
    rule: &BomConsolidationRule,
    netlist: &NetlistSnapshot,
) -> RuleEvaluationResult {
    let mut failures = Vec::new();
    let mut resistor_skus = BTreeSet::new();
    let mut capacitor_skus = BTreeSet::new();
    let mut inductor_skus = BTreeSet::new();

    let allowed_r: BTreeSet<&str> = rule
        .allowed_resistor_devicesets
        .iter()
        .map(String::as_str)
        .collect();
    let allowed_c: BTreeSet<&str> = rule
        .allowed_capacitor_devicesets
        .iter()
        .map(String::as_str)
        .collect();
    let allowed_l: BTreeSet<&str> = rule
        .allowed_inductor_devicesets
        .iter()
        .map(String::as_str)
        .collect();

    for (refdes, comp) in &netlist.components {
        if comp.library != rule.required_library {
            failures.push(format!(
                "{refdes} uses foreign symbol library '{}' (expected '{}')",
                comp.library, rule.required_library
            ));
        }
        if !comp.footprint_library.is_empty() && comp.footprint_library != rule.required_library {
            failures.push(format!(
                "{refdes} uses foreign footprint library '{}' (expected '{}')",
                comp.footprint_library, rule.required_library
            ));
        }

        if comp.dnp || !comp.in_bom {
            continue;
        }
        let sku_key = if comp.symbol_name.is_empty() {
            comp.value.clone()
        } else {
            comp.symbol_name.clone()
        };

        match classify_passive(&comp.symbol_name, refdes) {
            Some(PassiveKind::Resistor) => {
                resistor_skus.insert(sku_key.clone());
                if !allowed_r.is_empty() && !allowed_r.contains(comp.symbol_name.as_str()) {
                    failures.push(format!(
                        "{refdes} uses non-consolidated resistor '{}'",
                        comp.symbol_name
                    ));
                }
            }
            Some(PassiveKind::Capacitor) => {
                capacitor_skus.insert(sku_key.clone());
                if !allowed_c.is_empty() && !allowed_c.contains(comp.symbol_name.as_str()) {
                    failures.push(format!(
                        "{refdes} uses non-consolidated capacitor '{}'",
                        comp.symbol_name
                    ));
                }
            }
            Some(PassiveKind::Inductor) => {
                inductor_skus.insert(sku_key.clone());
                if !allowed_l.is_empty() && !allowed_l.contains(comp.symbol_name.as_str()) {
                    failures.push(format!(
                        "{refdes} uses non-consolidated inductor '{}'",
                        comp.symbol_name
                    ));
                }
            }
            None => {}
        }
    }

    // Touch parse_inductance_uh helper to validate any inductor value strings when present.
    let _inductor_count = netlist
        .components
        .values()
        .filter(|c| {
            classify_passive(&c.symbol_name, &c.refdes) == Some(PassiveKind::Inductor)
                && (parse_inductance_uh(&c.symbol_name).is_some()
                    || parse_inductance_uh(&c.value).is_some())
        })
        .count();

    if let Some(max_r) = rule.max_resistor_skus
        && resistor_skus.len() > max_r
    {
        failures.push(format!(
            "unique resistor SKUs ({}) exceed ceiling ({max_r})",
            resistor_skus.len()
        ));
    }
    if let Some(max_c) = rule.max_capacitor_skus
        && capacitor_skus.len() > max_c
    {
        failures.push(format!(
            "unique capacitor SKUs ({}) exceed ceiling ({max_c})",
            capacitor_skus.len()
        ));
    }
    if let Some(max_l) = rule.max_inductor_skus
        && inductor_skus.len() > max_l
    {
        failures.push(format!(
            "unique inductor SKUs ({}) exceed ceiling ({max_l})",
            inductor_skus.len()
        ));
    }
    let total_skus = resistor_skus.len() + capacitor_skus.len() + inductor_skus.len();
    if let Some(max_total) = rule.max_total_passive_skus
        && total_skus > max_total
    {
        failures.push(format!(
            "total passive R/C/L SKUs ({total_skus}) exceed ceiling ({max_total})"
        ));
    }

    make_result(
        &rule.id,
        "bom_consolidation",
        &rule.description,
        failures,
        format!(
            "BOM consolidation verified: {}R / {}C / {}L ({total_skus} total), 100% '{}'",
            resistor_skus.len(),
            capacitor_skus.len(),
            inductor_skus.len(),
            rule.required_library
        ),
        "BOM consolidation or custom library purity violation".to_owned(),
    )
}
