// Pure decision engine for OwO Helper: maps a key press and world snapshot to one Effect.
// Kept free of disk, socket, clock, and AppKit dependencies so tests.swift can exercise every branch directly.
import Foundation

/// Supported fallback terminal bundle identifiers in deterministic cycle order.
let terminals = ["com.googlecode.iterm2", "com.mitchellh.ghostty"]

/// Canonical user-facing config path used in error diagnostics.
let actionsDisplayPath = "~/.config/owo/actions.json"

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

/// Parses a JSON-RPC 2.0 `list_sessions` reply from OwO Mux `control.sock`.
/// Returns `live: true` only when OwO Mux responded validly and has at least one open session to hop across.
func parseOwoMuxSessionsResponse(_ data: Data, expectedId: Int = 1) -> (live: Bool, hasAttention: Bool) {
    guard !data.isEmpty, data.count <= maxOwoMuxResponseBytes else { return (false, false) }
    guard let root = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
          root["jsonrpc"] as? String == "2.0",
          root["error"] == nil,
          let id = root["id"] as? Int, id == expectedId,
          let result = root["result"] as? [String: Any],
          let sessions = result["sessions"] as? [[String: Any]],
          !sessions.isEmpty else {
        return (false, false)
    }
    let hasAttention = sessions.contains { ($0["status"] as? String) == "needs_attention" }
    return (true, hasAttention)
}

/// Parses a JSON-RPC 2.0 `focus_next_attention` reply from OwO Mux `control.sock`.
func parseOwoMuxFocusResult(_ data: Data, expectedId: Int = 1) -> Bool {
    guard !data.isEmpty, data.count <= maxOwoMuxResponseBytes else { return false }
    guard let root = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
          root["jsonrpc"] as? String == "2.0",
          root["error"] == nil,
          let id = root["id"] as? Int, id == expectedId,
          let result = root["result"] as? [String: Any],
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
