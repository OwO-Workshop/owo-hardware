// Pure decision engine for OwO Helper: maps a key press and world snapshot to one Effect.
// Kept free of disk, socket, clock, and AppKit dependencies so tests.swift can exercise every branch directly.
import Foundation

/// Supported fallback terminal bundle identifiers in deterministic cycle order.
let terminals = ["com.googlecode.iterm2", "com.mitchellh.ghostty"]

/// Canonical user-facing config paths used in error diagnostics.
let actionsDisplayPath = "~/.config/owo/actions.json"
let hotkeysDisplayPath = "~/.config/owo/hotkeys.json"

/// Supported keypad profiles selectable in Setup Step 2 and persisted in UserDefaults.
enum KeypadProfile: String, CaseIterable, Equatable {
    case owoPad
    case wootingUwu
    case custom

    static let defaultsKey = "keypadProfile"

    var title: String {
        switch self {
        case .owoPad: return "OwO Pad (3-key)"
        case .wootingUwu: return "Wooting UwU (6-key)"
        case .custom: return "Custom Keypad"
        }
    }

    var shortTitle: String {
        switch self {
        case .owoPad: return "OwO Pad"
        case .wootingUwu: return "Wooting UwU"
        case .custom: return "Custom"
        }
    }
}

/// Parses a persisted keypad profile value, defaulting to `.owoPad` when absent or unknown.
func parseKeypadProfile(_ raw: String?) -> KeypadProfile {
    guard let raw, let parsed = KeypadProfile(rawValue: raw) else { return .owoPad }
    return parsed
}

/// macOS Carbon HIToolbox virtual keycodes (`kVK_F1`..`kVK_F20`) kept in Foundation-only core for unit testing.
private let supportedVirtualKeyCodes: [String: UInt32] = [
    "F1": 122, "F2": 120, "F3": 99, "F4": 118,
    "F5": 96, "F6": 97, "F7": 98, "F8": 100,
    "F9": 101, "F10": 109, "F11": 103, "F12": 111,
    "F13": 105, "F14": 107, "F15": 113, "F16": 106,
    "F17": 64, "F18": 79, "F19": 80, "F20": 90,
]

/// Selectable hotkey names in UI picker order (extended function keys first to avoid macOS shortcut conflicts).
let selectableHotkeyNames: [String] = [
    "F13", "F14", "F15", "F16", "F17", "F18", "F19", "F20",
    "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12",
]

/// Resolves a normalized function key name (`F1`..`F20`) to its macOS Carbon virtual keycode.
func virtualKeyCode(for keyName: String) -> UInt32? {
    let normalized = keyName.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
    return supportedVirtualKeyCodes[normalized]
}

/// Configurable global hotkeys loaded from optional `~/.config/owo/hotkeys.json`.
struct HotkeyConfig: Equatable {
    var hop: String
    var macros: [String]

    static let `default` = HotkeyConfig(hop: "F13", macros: ["F16", "F17", "F18"])
}

/// Strips control characters and bounds untrusted tokens before interpolation into logs or UI diagnostics.
private func sanitizeDiagnosticToken(_ text: String, maxChars: Int = 24) -> String {
    let cleaned = String(text.unicodeScalars.map { ($0.value < 0x20 || $0.value == 0x7F) ? " " : Character($0) })
        .trimmingCharacters(in: .whitespacesAndNewlines)
    if cleaned.count <= maxChars { return cleaned }
    return String(cleaned.prefix(maxChars)) + "…"
}

/// Typed validation errors for `~/.config/owo/hotkeys.json` (PROG-069).
enum HotkeyConfigError: Equatable, Error, CustomStringConvertible {
    case invalidJSON
    case missingOrInvalidHop
    case invalidMacrosCount
    case unknownKeyName(String)
    case duplicateBindings([String])

    var description: String {
        switch self {
        case .invalidJSON:
            return "hotkeys.json must be a JSON object like {\"hop\": \"F13\", \"macros\": [\"F16\", \"F17\", \"F18\"]}"
        case .missingOrInvalidHop:
            return "hotkeys.json is missing a string \"hop\" key"
        case .invalidMacrosCount:
            return "hotkeys.json \"macros\" must be an array of 3 key names"
        case .unknownKeyName(let key):
            return "unsupported hotkey \"\(sanitizeDiagnosticToken(key))\" (use F1-F20)"
        case .duplicateBindings(let keys):
            return "duplicate hotkey binding: \(keys.joined(separator: ", "))"
        }
    }
}

/// Validates and normalizes a `HotkeyConfig`, rejecting unknown keys and collisions across Hop and Macro 1-3.
func validateHotkeyConfig(_ config: HotkeyConfig) -> Result<HotkeyConfig, HotkeyConfigError> {
    let hop = config.hop.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
    guard !hop.isEmpty else { return .failure(.missingOrInvalidHop) }
    guard virtualKeyCode(for: hop) != nil else { return .failure(.unknownKeyName(hop)) }

    guard config.macros.count == 3 else { return .failure(.invalidMacrosCount) }
    var normalizedMacros: [String] = []
    for raw in config.macros {
        let name = raw.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
        guard virtualKeyCode(for: name) != nil else { return .failure(.unknownKeyName(name)) }
        normalizedMacros.append(name)
    }

    var seen = Set<String>()
    var duplicates: [String] = []
    for key in [hop] + normalizedMacros {
        if !seen.insert(key).inserted, !duplicates.contains(key) {
            duplicates.append(key)
        }
    }
    if !duplicates.isEmpty {
        return .failure(.duplicateBindings(duplicates))
    }
    return .success(HotkeyConfig(hop: hop, macros: normalizedMacros))
}

/// Parses optional `~/.config/owo/hotkeys.json`; `nil` (missing file) defaults cleanly to `F13` + `F16-F18`.
func parseHotkeyConfig(_ text: String?) -> Result<HotkeyConfig, HotkeyConfigError> {
    guard let text else { return .success(.default) }
    guard let root = (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? [String: Any] else {
        return .failure(.invalidJSON)
    }
    guard let hop = root["hop"] as? String else {
        return .failure(.missingOrInvalidHop)
    }
    guard let macros = root["macros"] as? [String], macros.count == 3 else {
        return .failure(.invalidMacrosCount)
    }
    return validateHotkeyConfig(HotkeyConfig(hop: hop, macros: macros))
}

/// Formats a `HotkeyConfig` into deterministic JSON suitable for `~/.config/owo/hotkeys.json`.
func formatHotkeyConfig(_ config: HotkeyConfig) -> String {
    let macroItems = config.macros.map { compact($0) }.joined(separator: ", ")
    return "{\n  \"hop\": \(compact(config.hop)),\n  \"macros\": [\(macroItems)]\n}\n"
}

/// Resolves a `HotkeyConfig` into ordered Carbon hotkey registrations; returns `nil` if invalid.
func resolveCarbonHotkeys(_ config: HotkeyConfig) -> [(code: UInt32, name: String, key: Key)]? {
    guard case .success(let valid) = validateHotkeyConfig(config),
          let hopCode = virtualKeyCode(for: valid.hop) else {
        return nil
    }
    var bindings: [(code: UInt32, name: String, key: Key)] = [(hopCode, valid.hop, .cycle)]
    for (index, macroName) in valid.macros.enumerated() {
        guard let macroCode = virtualKeyCode(for: macroName) else { return nil }
        bindings.append((macroCode, macroName, .action(index + 1)))
    }
    return bindings
}

/// Maximum accepted size for a single JSON-RPC response payload from OwO Mux (1 MiB).
let maxOwoMuxResponseBytes = 1_048_576

/// Unmodified legacy example script paths rewritten during ~/.config/uwu -> ~/.config/owo migration.
private let legacyScriptMigrations: [String: String] = [
    "examples/new-claude-session.sh": "examples/new-agent-session.sh", // legacy migrate
    "examples/scratch-claude.sh": "examples/scratch-agent.sh", // legacy migrate
    "examples/new-claude-session.applescript": "examples/new-agent-session.applescript", // legacy migrate
]

/// Hotkeys handled by OwO Helper: `.cycle` is the Hop key (F13), `.action(1..3)` are the Macro keys (F16-F18).
enum Key: Equatable, CustomStringConvertible {
    case cycle
    case action(Int)

    var description: String {
        switch self {
        case .cycle: return "Hop key"
        case .action(let n): return "Macro key \(n)"
        }
    }
}

/// Minimal file state needed to decide how to execute a script macro.
enum File { case missing, plain, executable }

/// Immutable snapshot of external state passed into `decide(_:_:)`.
struct World {
    var actions: String? = nil
    var owoMuxLive: Bool = false
    var owoMuxHasAttention: Bool = false
    var listings: [String: String] = [:]
    var frontmost: String? = nil
    var lastTerminal: String? = nil
    var folder = ""
    var home = ""
    var file: (String) -> File = { _ in .missing }
}

/// Single side effect returned by `decide(_:_:)` for the AppKit shell to execute.
enum Effect: Equatable {
    case type(String)
    case run(String)
    case script(runner: String?, path: String)
    case owoMuxNextAttention
    case owoMuxCycleNext
    case focus(app: String, session: String)
    case activate(String)
    case nothing(String)
}

/// Decides the single effect to run for `key` given `world`.
func decide(_ key: Key, _ world: World) -> Effect {
    switch key {
    case .cycle:
        return cycle(world)
    case .action(let n):
        guard let text = world.actions else {
            return .nothing("no Actions file at \(actionsDisplayPath)")
        }
        guard let list = (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? [Any] else {
            return .nothing("actions.json isn't a JSON list, look for a typo")
        }
        guard n >= 1, list.indices.contains(n - 1) else {
            return .nothing("actions.json has no entry \(n)")
        }
        let item = entry(list[n - 1])
        switch item.kind {
        case .type: return .type(item.text)
        case .run: return .run(item.text)
        case .script: return script(item.text, world)
        case .odd: return .nothing(#"entry \#(n) in actions.json must be {"type": "..."}, {"run": "..."} or {"script": "..."}"#)
        }
    }
}

/// Parsed macro entry from `actions.json`; unknown shapes are kept as `.odd` so saving preserves them verbatim.
struct Entry: Equatable {
    enum Kind: String { case type, run, script, odd }
    var kind: Kind
    var text: String
}

/// Parses one entry strictly: objects must hold exactly one valid key (`type`, `run`, or `script`).
func entry(_ any: Any) -> Entry {
    if let pair = any as? [String: String], pair.count == 1, let only = pair.first,
       let kind = Entry.Kind(rawValue: only.key), kind != .odd {
        return Entry(kind: kind, text: only.value)
    }
    return Entry(kind: .odd, text: compact(any))
}

/// Loads `actions.json` into at least three editable entries; returns `nil` if the file isn't a JSON list.
func entries(_ text: String?) -> [Entry]? {
    let blank = Entry(kind: .type, text: "")
    guard let text else { return [blank, blank, blank] }
    guard let list = (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? [Any] else { return nil }
    return list.map(entry) + Array(repeating: blank, count: max(0, 3 - list.count))
}

/// Formats entries into deterministic, diff-friendly JSON with one entry per line.
func json(_ entries: [Entry]) -> String {
    let lines = entries.map { $0.kind == .odd ? $0.text : "{\(compact($0.kind.rawValue)): \(compact($0.text))}" }
    return "[\n  " + lines.joined(separator: ",\n  ") + "\n]\n"
}

/// Serializes one JSON value compactly with sorted keys and unescaped slashes.
func compact(_ any: Any) -> String {
    (try? JSONSerialization.data(withJSONObject: any, options: [.fragmentsAllowed, .sortedKeys, .withoutEscapingSlashes]))
        .flatMap { String(data: $0, encoding: .utf8) } ?? "null"
}

/// Rewrites unmodified legacy default example script paths during first-launch migration from ~/.config/uwu.
func migrateLegacyActionsText(_ text: String) -> String {
    guard let list = (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? [Any] else {
        return text
    }
    var changed = false
    let updated: [Entry] = list.map { raw in
        let parsed = entry(raw)
        if parsed.kind == .script, let replacement = legacyScriptMigrations[parsed.text] {
            changed = true
            return Entry(kind: .script, text: replacement)
        }
        return parsed
    }
    return changed ? json(updated) : text
}

/// Extracts a validated JSON-RPC 2.0 `result` object from an OwO Mux `control.sock` response.
func parseOwoMuxResult(_ data: Data, expectedId: Int = 1) -> [String: Any]? {
    guard !data.isEmpty, data.count <= maxOwoMuxResponseBytes else { return nil }
    guard let root = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
          root["jsonrpc"] as? String == "2.0",
          root["error"] == nil,
          let id = root["id"] as? Int, id == expectedId,
          let result = root["result"] as? [String: Any] else {
        return nil
    }
    return result
}

/// Parses a JSON-RPC 2.0 `list_sessions` reply from OwO Mux `control.sock`.
/// Returns `live: true` only when OwO Mux responded validly and has at least one open session to hop across.
func parseOwoMuxSessionsResponse(_ data: Data, expectedId: Int = 1) -> (live: Bool, hasAttention: Bool) {
    guard let result = parseOwoMuxResult(data, expectedId: expectedId),
          let sessions = result["sessions"] as? [[String: Any]],
          !sessions.isEmpty else {
        return (false, false)
    }
    let hasAttention = sessions.contains { ($0["status"] as? String) == "needs_attention" }
    return (true, hasAttention)
}

/// Parses a JSON-RPC 2.0 `focus_next_attention` reply from OwO Mux `control.sock`.
func parseOwoMuxFocusResult(_ data: Data, expectedId: Int = 1) -> Bool {
    guard let result = parseOwoMuxResult(data, expectedId: expectedId),
          let focused = result["focused"] as? Bool else {
        return false
    }
    return focused
}

/// Shortens an absolute script path to the shortest form `script(_:_:)` resolves back to the same file.
func shorten(_ path: String, _ world: World) -> String {
    if !world.folder.isEmpty, path.hasPrefix(world.folder + "/") { return String(path.dropFirst(world.folder.count + 1)) }
    if !world.home.isEmpty, path.hasPrefix(world.home + "/") { return "~" + path.dropFirst(world.home.count) }
    return path
}

/// Resolves a script macro path, rejecting empty paths, control characters, and `..` traversal components.
func script(_ path: String, _ world: World) -> Effect {
    guard !path.isEmpty else { return .nothing("empty script path") }
    if path.unicodeScalars.contains(where: { $0.value < 0x20 || $0.value == 0x7F }) {
        return .nothing("invalid control character in script path")
    }
    if path.split(separator: "/").contains("..") {
        return .nothing("path traversal ('..') is not allowed in script path")
    }
    let full = path.hasPrefix("/") ? path : path.hasPrefix("~/") ? world.home + path.dropFirst() : world.folder + "/" + path
    let file = world.file(full)
    if file == .missing { return .nothing("no script at \(full)") }
    if ["applescript", "scpt"].contains((full as NSString).pathExtension.lowercased()) {
        return .script(runner: "/usr/bin/osascript", path: full)
    }
    return file == .executable ? .script(runner: nil, path: full) : .script(runner: "/bin/sh", path: full)
}

/// Routes Hop to OwO Mux first when live (`next-attention` -> `cycle next`), else falls back to iTerm2 / Ghostty.
func cycle(_ world: World) -> Effect {
    if world.owoMuxLive {
        return world.owoMuxHasAttention ? .owoMuxNextAttention : .owoMuxCycleNext
    }
    var sessions: [(app: String, id: String)] = []
    var current: String?
    for app in terminals {
        var mine: [(window: String, tab: Int, pane: Int, id: String)] = []
        for line in (world.listings[app] ?? "").split(whereSeparator: \.isNewline) {
            let field = line.split(separator: "\t", omittingEmptySubsequences: false).map(String.init)
            if field.count == 2, field[0] == "current", app == world.frontmost { current = field[1] }
            if field.count == 6, field[0] == "session", let tab = Int(field[2]), let pane = Int(field[3]),
               !field[5].split(separator: " ").contains(where: { $0 == "minimized" || $0 == "dropdown" }) {
                mine.append((field[1], tab, pane, field[4]))
            }
        }
        // Sort by window id rather than AppleScript's front-to-back order, which reshuffles on every focus.
        mine.sort { a, b in
            a.window != b.window ? a.window.compare(b.window, options: .numeric) == .orderedAscending : (a.tab, a.pane) < (b.tab, b.pane)
        }
        sessions += mine.map { (app, $0.id) }
    }
    guard let first = sessions.first else { return .nothing("no Sessions to cycle through") }
    if let frontmost = world.frontmost, terminals.contains(frontmost) {
        guard let i = sessions.firstIndex(where: { $0.app == frontmost && $0.id == current }) else {
            return .focus(app: first.app, session: first.id)
        }
        let next = sessions[(i + 1) % sessions.count]
        return .focus(app: next.app, session: next.id)
    }
    if let last = world.lastTerminal, sessions.contains(where: { $0.app == last }) { return .activate(last) }
    return .focus(app: first.app, session: first.id)
}
