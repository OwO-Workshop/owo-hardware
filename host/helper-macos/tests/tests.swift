// Unit tests for OwO Helper's pure decision engine (`core.swift`).
// Run via `./install.sh test`; exits non-zero on any failure.
import Foundation

@main
enum Tests {
    static var failed = 0

    static func expect<T: Equatable>(_ name: String, _ got: T, _ want: T) {
        var ok = got == want
        if case .nothing(let why)? = got as? Effect, case .nothing? = want as? Effect {
            ok = !why.isEmpty && !why.contains("\n")
        }
        if !ok { failed += 1 }
        print(ok ? "ok    \(name)" : "FAIL  \(name): got \(got), want \(want)")
    }

    static func main() {
        guard CommandLine.arguments.count > 1 else {
            fputs("usage: tests <actions.json>\n", stderr)
            exit(2)
        }
        let actionsPath = CommandLine.arguments[1]
        let nothing = Effect.nothing("")

        let disk: (String) -> File = { path in
            var isDir: ObjCBool = false
            guard FileManager.default.fileExists(atPath: path, isDirectory: &isDir), !isDir.boolValue else {
                return .missing
            }
            return FileManager.default.isExecutableFile(atPath: path) ? .executable : .plain
        }
        let defaults = World(actions: try? String(contentsOfFile: actionsPath, encoding: .utf8), folder: ".", file: disk)
        expect("default Action 1 starts a new agent session", decide(.action(1), defaults),
               .script(runner: nil, path: "./examples/new-agent-session.sh"))
        expect("default Action 2 types yes, no Return", decide(.action(2), defaults), .type("yes"))
        expect("default Action 3 types no, no Return", decide(.action(3), defaults), .type("no"))

        // Custom actions
        let mine = World(actions: #"[{"run": "say owo"}, {"type": "ünïcödé ok"}, {"type": ""}, {"type": "a fourth one is ignored"}]"#)
        expect("run", decide(.action(1), mine), .run("say owo"))
        expect("type arrives exactly", decide(.action(2), mine), .type("ünïcödé ok"))
        expect("type nothing at all", decide(.action(3), mine), .type(""))

        // Script actions on a fake disk
        let files: [String: File] = [
            "/h/.config/owo/examples/new.sh": .executable,
            "/h/code/plain.sh": .plain,
            "/opt/hi.applescript": .plain,
            "/h/.config/owo/hi.scpt": .plain,
            "/h/.config/owo/LOUD.SCPT": .plain,
            "/h/bin/x.applescript": .executable,
            "/h/bin/tool": .executable,
        ]
        func script(_ path: String) -> Effect {
            decide(.action(1), World(actions: #"[{"script": "\#(path)"}]"#, folder: "/h/.config/owo", home: "/h", file: { files[$0] ?? .missing }))
        }
        expect("script: relative from config folder", script("examples/new.sh"), .script(runner: nil, path: "/h/.config/owo/examples/new.sh"))
        expect("script: ~/ resolves to home", script("~/code/plain.sh"), .script(runner: "/bin/sh", path: "/h/code/plain.sh"))
        expect("script: absolute", script("/opt/hi.applescript"), .script(runner: "/usr/bin/osascript", path: "/opt/hi.applescript"))
        expect("script: non-executable runs with sh", script("/h/code/plain.sh"), .script(runner: "/bin/sh", path: "/h/code/plain.sh"))
        expect("script: executable runs directly", script("~/bin/tool"), .script(runner: nil, path: "/h/bin/tool"))
        expect("script: .scpt runs with osascript", script("hi.scpt"), .script(runner: "/usr/bin/osascript", path: "/h/.config/owo/hi.scpt"))
        expect("script: .SCPT runs with osascript", script("LOUD.SCPT"), .script(runner: "/usr/bin/osascript", path: "/h/.config/owo/LOUD.SCPT"))
        expect("script: executable .applescript still runs with osascript", script("~/bin/x.applescript"),
               .script(runner: "/usr/bin/osascript", path: "/h/bin/x.applescript"))
        expect("script: missing file", script("examples/gone.sh"), nothing)
        expect("script: missing absolute file", script("/nope.sh"), nothing)
        expect("script: ~someone/ is treated as relative", script("~h/code/plain.sh"), nothing)
        expect("script: empty path", script(""), nothing)
        expect("script: rejects path traversal", script("../secret.sh"), nothing)
        expect("script: rejects embedded traversal", script("examples/../../secret.sh"), nothing)
        expect("script: rejects NUL byte", decide(.action(1), World(actions: #"[{"script": "a\u0000b.sh"}]"#, folder: "/h/.config/owo", home: "/h", file: { _ in .executable })), nothing)
        expect("script: rejects newline in path", decide(.action(1), World(actions: #"[{"script": "a\nb.sh"}]"#, folder: "/h/.config/owo", home: "/h", file: { _ in .executable })), nothing)

        // Missing file message points to ~/.config/owo/actions.json
        let missingEffect = decide(.action(1), World(actions: nil))
        expect("missing Actions file", missingEffect, nothing)
        if case .nothing(let reason) = missingEffect {
            expect("missing Actions message names ~/.config/owo/actions.json", reason.contains("~/.config/owo/actions.json"), true)
        } else {
            failed += 1
            print("FAIL  missing Actions message check: expected .nothing")
        }

        // Malformed files
        for (name, text) in [
            ("empty file", ""),
            ("not JSON", "yes please"),
            ("missing bracket", #"[{"type": "yes"}"#),
            ("object instead of a list", #"{"type": "yes"}"#),
            ("just a string", #""yes""#),
        ] {
            expect("malformed: \(name)", decide(.action(1), World(actions: text)), nothing)
        }

        // Malformed entries
        for (name, text) in [
            ("number instead of text", #"[{"type": 1}]"#),
            ("unknown key", #"[{"say": "hi"}]"#),
            ("both type and run", #"[{"type": "a", "run": "b"}]"#),
            ("both run and script", #"[{"run": "a", "script": "b"}]"#),
            ("script that's a list", #"[{"script": ["a.sh"]}]"#),
            ("plain string", #"["yes"]"#),
            ("null", "[null]"),
            ("empty object", "[{}]"),
        ] {
            expect("malformed entry: \(name)", decide(.action(1), World(actions: text)), nothing)
        }

        // Out of range
        let one = World(actions: #"[{"type": "yes"}]"#)
        expect("only one entry, Action 1 still works", decide(.action(1), one), .type("yes"))
        expect("only one entry, Action 2 does nothing", decide(.action(2), one), nothing)
        expect("only one entry, Action 3 does nothing", decide(.action(3), one), nothing)
        expect("empty list", decide(.action(1), World(actions: "[]")), nothing)
        expect("Action 0 does nothing", decide(.action(0), defaults), nothing)

        // Round-trip serialization for the Configure keys window
        func type(_ text: String) -> Entry { Entry(kind: .type, text: text) }
        func run(_ command: String) -> Entry { Entry(kind: .run, text: command) }
        func odd(_ json: String) -> Entry { Entry(kind: .odd, text: json) }
        let blank = type("")
        let shipped = try? String(contentsOfFile: actionsPath, encoding: .utf8)
        expect("shipped Actions file round-trips byte for byte", entries(shipped).map(json), shipped)

        let quoted = #"""
            [
              {"run": "\"$HOME/code/owo-hardware/scripts/one.sh\""},
              {"run": "\"$HOME/code/owo-hardware/scripts/two.sh\""},
              {"run": "\"$HOME/code/owo-hardware/scripts/three.sh\""}
            ]

            """#
        expect("quoted run paths load as typed", entries(quoted),
               [run(#""$HOME/code/owo-hardware/scripts/one.sh""#), run(#""$HOME/code/owo-hardware/scripts/two.sh""#),
                run(#""$HOME/code/owo-hardware/scripts/three.sh""#)])
        expect("quoted run paths round-trip byte for byte", entries(quoted).map(json), quoted)
        expect("quoted run paths still execute identically after save", decide(.action(3), World(actions: entries(quoted).map(json))),
               .run(#""$HOME/code/owo-hardware/scripts/three.sh""#))

        let kinds = [type("ünïcödé \"quotes\" back\\slash\ttab\nnew line"), run(#"say "owo" && echo 'hi' | tr a-z A-Z"#),
                     Entry(kind: .script, text: "~/code/my scripts/x.applescript")]
        expect("type, run and script round trip", entries(json(kinds)), kinds)
        let saved = World(actions: json(kinds), folder: "/h/.config/owo", home: "/h", file: { _ in .plain })
        expect("saved type types exact string", decide(.action(1), saved), .type(kinds[0].text))
        expect("saved run runs exact command", decide(.action(2), saved), .run(kinds[1].text))
        expect("saved script finds its file", decide(.action(3), saved), .script(runner: "/usr/bin/osascript", path: "/h/code/my scripts/x.applescript"))
        expect("pretty formatting keeps slashes unescaped", json([type("a/b"), run("ls"), Entry(kind: .script, text: "x.sh")]),
               "[\n  {\"type\": \"a/b\"},\n  {\"run\": \"ls\"},\n  {\"script\": \"x.sh\"}\n]\n")

        // Odd entries are preserved untouched
        let odds = #"[{"say": "hi"}, {"type": "a", "run": "b"}, null, {"odd": "x"}, {"type": 1}, "yes", {"script": ["a.sh"]}]"#
        let oddEntries = [odd(#"{"say":"hi"}"#), odd(#"{"run":"b","type":"a"}"#), odd("null"), odd(#"{"odd":"x"}"#),
                          odd(#"{"type":1}"#), odd(#""yes""#), odd(#"{"script":["a.sh"]}"#)]
        expect("odd entries load as odd", entries(odds), oddEntries)
        expect("odd entries survive a save", entries(entries(odds).map(json)), oddEntries)
        for n in 1...3 { expect("odd entry \(n) still does nothing after save", decide(.action(n), World(actions: json(oddEntries))), nothing) }

        // Short, long, missing, and broken files
        expect("one entry pads to three keys", entries(#"[{"type": "yes"}]"#), [type("yes"), blank, blank])
        expect("empty list pads to three blank keys", entries("[]"), [blank, blank, blank])
        expect("fourth entry is preserved", entries(#"[{"type": "1"}, {"type": "2"}, {"type": "3"}, {"run": "4"}]"#),
               [type("1"), type("2"), type("3"), run("4")])
        expect("no file gives three blank keys", entries(nil), [blank, blank, blank])
        for (name, text) in [("empty file", ""), ("not JSON", "yes please"), ("missing bracket", #"[{"type": "yes"}"#), ("an object", #"{"type": "yes"}"#)] {
            expect("broken file leaves hands off: \(name)", entries(text), nil)
        }

        // shorten() matches script()
        let picked = World(folder: "/h/.config/owo", home: "/h", file: { _ in .executable })
        for (path, short) in [("/h/.config/owo/scripts/a.sh", "scripts/a.sh"), ("/h/code/b.sh", "~/code/b.sh"), ("/opt/c.sh", "/opt/c.sh"),
                              ("/h/.config/owo-old/d.sh", "~/.config/owo-old/d.sh")] {
            expect("picked \(path) shortens to \(short)", shorten(path, picked), short)
            var world = picked
            world.actions = json([Entry(kind: .script, text: shorten(path, picked))])
            expect("picked \(path) runs from shortened form", decide(.action(1), world), .script(runner: nil, path: path))
        }

        // Non-destructive legacy actions.json migration
        let legacyDefault = "[\n  {\"script\": \"examples/new-claude-session.sh\"},\n  {\"type\": \"yes\"},\n  {\"type\": \"no\"}\n]\n"
        let migratedDefault = migrateLegacyActionsText(legacyDefault)
        expect("migration rewrites unmodified new-claude-session.sh", migratedDefault,
               "[\n  {\"script\": \"examples/new-agent-session.sh\"},\n  {\"type\": \"yes\"},\n  {\"type\": \"no\"}\n]\n")
        let legacyMixed = "[\n  {\"script\": \"examples/scratch-claude.sh\"},\n  {\"script\": \"examples/new-claude-session.applescript\"},\n  {\"script\": \"scripts/custom.sh\"}\n]\n"
        expect("migration rewrites shipped examples and keeps custom scripts", migrateLegacyActionsText(legacyMixed),
               "[\n  {\"script\": \"examples/scratch-agent.sh\"},\n  {\"script\": \"examples/new-agent-session.applescript\"},\n  {\"script\": \"scripts/custom.sh\"}\n]\n")
        let malformedLegacy = "not valid json {"
        expect("migration leaves malformed JSON untouched", migrateLegacyActionsText(malformedLegacy), malformedLegacy)

        // OwO Mux JSON-RPC 2.0 response parsing
        let muxWithAttention = Data(#"{"jsonrpc":"2.0","id":1,"result":{"active_session_id":"s1","sessions":[{"session_id":"s1","status":"running"},{"session_id":"s2","status":"needs_attention"}]}}"#.utf8)
        let parsedAttention = parseOwoMuxSessionsResponse(muxWithAttention)
        expect("owo-mux probe detects live with attention", parsedAttention.live && parsedAttention.hasAttention, true)

        let muxWithError = Data(#"{"jsonrpc":"2.0","id":1,"result":{"active_session_id":"s1","sessions":[{"session_id":"s1","status":"running"},{"session_id":"s2","status":"error"}]}}"#.utf8)
        let parsedRedError = parseOwoMuxSessionsResponse(muxWithError)
        expect("owo-mux probe detects live with error (red) attention", parsedRedError.live && parsedRedError.hasAttention, true)

        let muxRunningAndStopped = Data(#"{"jsonrpc":"2.0","id":1,"result":{"active_session_id":"s1","sessions":[{"session_id":"s1","status":"running"},{"session_id":"s2","status":"stopped"}]}}"#.utf8)
        let parsedRunningStopped = parseOwoMuxSessionsResponse(muxRunningAndStopped)
        expect("owo-mux probe flags false attention for running/stopped only", parsedRunningStopped.live && !parsedRunningStopped.hasAttention, true)

        let muxRunningOnly = Data(#"{"jsonrpc":"2.0","id":1,"result":{"active_session_id":"s1","sessions":[{"session_id":"s1","status":"running"}]}}"#.utf8)
        let parsedRunning = parseOwoMuxSessionsResponse(muxRunningOnly)
        expect("owo-mux probe detects live without attention", parsedRunning.live && !parsedRunning.hasAttention, true)

        let muxEmpty = Data(#"{"jsonrpc":"2.0","id":1,"result":{"active_session_id":null,"sessions":[]}}"#.utf8)
        let parsedEmpty = parseOwoMuxSessionsResponse(muxEmpty)
        expect("owo-mux probe with zero sessions falls back to other terminals", !parsedEmpty.live && !parsedEmpty.hasAttention, true)

        let muxError = Data(#"{"jsonrpc":"2.0","id":1,"error":{"code":-32603,"message":"boom"}}"#.utf8)
        let parsedError = parseOwoMuxSessionsResponse(muxError)
        expect("owo-mux probe rejects JSON-RPC error", !parsedError.live && !parsedError.hasAttention, true)

        let muxWrongId = Data(#"{"jsonrpc":"2.0","id":99,"result":{"sessions":[{"status":"needs_attention"}]}}"#.utf8)
        let parsedWrongId = parseOwoMuxSessionsResponse(muxWrongId)
        expect("owo-mux probe rejects mismatched id", !parsedWrongId.live && !parsedWrongId.hasAttention, true)

        expect("owo-mux focus result true", parseOwoMuxFocusResult(Data(#"{"jsonrpc":"2.0","id":1,"result":{"focused":true}}"#.utf8)), true)
        expect("owo-mux focus result false", parseOwoMuxFocusResult(Data(#"{"jsonrpc":"2.0","id":1,"result":{"focused":false}}"#.utf8)), false)
        expect("owo-mux focus result malformed", parseOwoMuxFocusResult(Data("bad".utf8)), false)
        expect("owo-mux generic result accepts valid cycle_session reply",
               parseOwoMuxResult(Data(#"{"jsonrpc":"2.0","id":1,"result":{"focused":true,"direction":"next"}}"#.utf8)) != nil, true)
        expect("owo-mux generic result rejects JSON-RPC error reply",
               parseOwoMuxResult(Data(#"{"jsonrpc":"2.0","id":1,"error":{"code":-32603,"message":"no sessions open to cycle"}}"#.utf8)) == nil, true)

        // Hop: OwO Mux-first routing and fallback to iTerm2 / Ghostty
        let iterm = "com.googlecode.iterm2", ghostty = "com.mitchellh.ghostty", safari = "com.apple.Safari"
        func focus(_ id: String) -> Effect { .focus(app: iterm, session: id) }
        func ghost(_ id: String) -> Effect { .focus(app: ghostty, session: id) }
        func session(_ window: String, _ tab: Int, _ pane: Int, _ id: String, _ flags: String = "") -> String {
            ["session", window, "\(tab)", "\(pane)", id, flags].joined(separator: "\t")
        }
        func listing(_ lines: [String], current: String? = nil) -> String {
            (lines + (current.map { ["current\t\($0)"] } ?? [])).joined(separator: "\n")
        }
        let windows = [
            session("30", 0, 1, "E"),
            session("7", 1, 1, "C"),
            session("7", 0, 1, "A"),
            session("7", 0, 2, "B"),
            session("12", 0, 1, "D"),
        ]

        expect("Hop targets owo-mux next-attention when live with attention",
               decide(.cycle, World(owoMuxLive: true, owoMuxHasAttention: true, listings: [iterm: listing(windows, current: "A")], frontmost: iterm)),
               .owoMuxNextAttention)
        expect("Hop targets owo-mux cycle-next when live without attention",
               decide(.cycle, World(owoMuxLive: true, owoMuxHasAttention: false, listings: [iterm: listing(windows, current: "A")], frontmost: iterm)),
               .owoMuxCycleNext)
        expect("Hop targets owo-mux even when no iTerm2/Ghostty listings exist",
               decide(.cycle, World(owoMuxLive: true, owoMuxHasAttention: false)),
               .owoMuxCycleNext)
        expect("Hop falls back to iTerm2 when owoMuxLive is false even if owoMuxHasAttention is true",
               decide(.cycle, World(owoMuxLive: false, owoMuxHasAttention: true, listings: [iterm: listing(windows, current: "A")], frontmost: iterm)),
               focus("B"))

        func cycle(_ lines: [String], current: String? = nil, frontmost: String? = iterm, last: String? = nil) -> Effect {
            decide(.cycle, World(listings: [iterm: listing(lines, current: current)], frontmost: frontmost, lastTerminal: last))
        }

        for (order, lines) in [("front to back", windows), ("reshuffled", windows.reversed())] {
            for (from, to) in [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E")] {
                expect("\(order): \(from) to \(to)", cycle(lines, current: from), focus(to))
            }
            expect("\(order): wraps from E back to A", cycle(lines, current: "E"), focus("A"))
        }
        expect("current Session missing from listing", cycle(windows, current: "gone"), focus("A"))
        expect("no current Session at all", cycle(windows), focus("A"))

        let skipped = [
            session("1", 0, 1, "M", "minimized"),
            session("2", 0, 1, "H", " dropdown"),
            session("3", 0, 1, "MH", "minimized dropdown"),
            session("5", 0, 1, "X"),
            session("5", 0, 2, "Y"),
        ]
        expect("minimized and hotkey windows skipped", cycle(skipped, frontmost: safari), focus("X"))
        expect("wraps past skipped windows", cycle(skipped, current: "Y"), focus("X"))
        expect("from hotkey window to first Session", cycle(skipped, current: "H"), focus("X"))

        expect("back to last terminal app", cycle(windows, current: "C", frontmost: safari, last: iterm), .activate(iterm))
        expect("no last terminal app, first Session", cycle(windows, current: "C", frontmost: safari), focus("A"))
        expect("last terminal app not running anymore, first Session",
               cycle(windows, current: "C", frontmost: safari, last: ghostty), focus("A"))
        expect("no frontmost app at all, first Session", cycle(windows, frontmost: nil), focus("A"))

        expect("no Sessions", cycle([], frontmost: safari, last: iterm), nothing)
        expect("no Sessions while in iTerm2", cycle([]), nothing)
        expect("only skipped Sessions", cycle(Array(skipped.prefix(3)), current: "H"), nothing)
        expect("iTerm2 not running", decide(.cycle, World(frontmost: safari, lastTerminal: iterm)), nothing)
        expect("junk listing", cycle(["execution error: not authorized", "session\t1\tx\t1\tA\t"]), nothing)

        let ghosts = [
            session("window-6000037b2c80", 1, 1, "G4"),
            session("tab-group-600003a1e540", 2, 1, "G3"),
            session("tab-group-600003a1e540", 1, 2, "G2"),
            session("tab-group-600003a1e540", 1, 1, "G1"),
        ]
        func both(frontmost: String?, last: String? = nil, itermCurrent: String? = "C", ghosttyCurrent: String? = "G3") -> Effect {
            decide(.cycle, World(listings: [iterm: listing(windows, current: itermCurrent), ghostty: listing(ghosts, current: ghosttyCurrent)],
                                 frontmost: frontmost, lastTerminal: last))
        }

        for (order, lines) in [("front to back", ghosts), ("reshuffled", ghosts.reversed())] {
            for (from, to) in [("G1", "G2"), ("G2", "G3"), ("G3", "G4"), ("G4", "G1")] {
                expect("only ghostty, \(order): \(from) to \(to)",
                       decide(.cycle, World(listings: [ghostty: listing(lines, current: from)], frontmost: ghostty)), ghost(to))
            }
        }
        expect("only ghostty, from a browser, first ghostty Session",
               decide(.cycle, World(listings: [ghostty: listing(ghosts, current: "G3")], frontmost: safari)), ghost("G1"))

        expect("both, in iTerm2: C to D", both(frontmost: iterm), focus("D"))
        expect("both, in iTerm2: last iTerm2 Session E on to ghostty G1", both(frontmost: iterm, itermCurrent: "E"), ghost("G1"))
        expect("both, in ghostty: G3 to G4", both(frontmost: ghostty), ghost("G4"))
        expect("both, in ghostty: wraps from G4 back to iTerm2 A", both(frontmost: ghostty, ghosttyCurrent: "G4"), focus("A"))
        expect("both, in ghostty with no current Session, first Session", both(frontmost: ghostty, ghosttyCurrent: nil), focus("A"))

        expect("both, from a browser, back to ghostty", both(frontmost: safari, last: ghostty), .activate(ghostty))
        expect("both, from a browser, back to iTerm2", both(frontmost: safari, last: iterm), .activate(iterm))
        expect("ghostty was last but has no Sessions now, first iTerm2 Session",
               decide(.cycle, World(listings: [iterm: listing(windows), ghostty: ""], frontmost: safari, lastTerminal: ghostty)), focus("A"))
        expect("ghostty frontmost with no Sessions, first iTerm2 Session",
               decide(.cycle, World(listings: [iterm: listing(windows, current: "C"), ghostty: ""], frontmost: ghostty)), focus("A"))
        expect("both running, no Sessions anywhere",
               decide(.cycle, World(listings: [iterm: "", ghostty: ""], frontmost: safari, lastTerminal: ghostty)), nothing)

        // Keypad profiles (OwO Pad 3-key default, Wooting UwU 6-key, Custom Keypad)
        expect("keypadProfile defaults to owoPad when nil", parseKeypadProfile(nil), .owoPad)
        expect("keypadProfile defaults to owoPad on unknown value", parseKeypadProfile("mystery"), .owoPad)
        expect("keypadProfile parses owoPad", parseKeypadProfile("owoPad"), .owoPad)
        expect("keypadProfile parses wootingUwu", parseKeypadProfile("wootingUwu"), .wootingUwu)
        expect("keypadProfile parses custom", parseKeypadProfile("custom"), .custom)
        expect("keypadProfile has all 3 cases", KeypadProfile.allCases, [.owoPad, .wootingUwu, .custom])

        // Configurable hotkeys (~/.config/owo/hotkeys.json)
        expect("default hotkeys are F13 + F16-F18", HotkeyConfig.default,
               HotkeyConfig(hop: "F13", macros: ["F16", "F17", "F18"]))
        expect("missing hotkeys.json defaults cleanly", parseHotkeyConfig(nil), .success(.default))

        let customHotkeysJSON = #"{"hop": "F14", "macros": ["F17", "F18", "F19"]}"#
        let expectedCustom = HotkeyConfig(hop: "F14", macros: ["F17", "F18", "F19"])
        expect("valid custom hotkeys.json parses", parseHotkeyConfig(customHotkeysJSON), .success(expectedCustom))
        expect("custom hotkeys round-trip via formatHotkeyConfig",
               parseHotkeyConfig(formatHotkeyConfig(expectedCustom)), .success(expectedCustom))
        expect("hotkeys normalize whitespace and lowercase",
               parseHotkeyConfig(#"{"hop": " f15 ", "macros": ["f16", "F19", " f20 "]}"#),
               .success(HotkeyConfig(hop: "F15", macros: ["F16", "F19", "F20"])))

        // Hotkey fail-closed validation (PROG-019 / PROG-020)
        expect("hotkeys rejects empty text", parseHotkeyConfig(""), .failure(.invalidJSON))
        expect("hotkeys rejects JSON array", parseHotkeyConfig(#"["F13"]"#), .failure(.invalidJSON))
        expect("hotkeys rejects missing hop", parseHotkeyConfig(#"{"macros": ["F16", "F17", "F18"]}"#),
               .failure(.missingOrInvalidHop))
        expect("hotkeys rejects 2 macros (below boundary)", parseHotkeyConfig(#"{"hop": "F13", "macros": ["F16", "F17"]}"#),
               .failure(.invalidMacrosCount))
        expect("hotkeys rejects 4 macros (above boundary)",
               parseHotkeyConfig(#"{"hop": "F13", "macros": ["F16", "F17", "F18", "F19"]}"#),
               .failure(.invalidMacrosCount))
        expect("hotkeys rejects unknown hop key", parseHotkeyConfig(#"{"hop": "F21", "macros": ["F16", "F17", "F18"]}"#),
               .failure(.unknownKeyName("F21")))
        expect("hotkeys rejects unknown macro key", parseHotkeyConfig(#"{"hop": "F13", "macros": ["F16", "F0", "F18"]}"#),
               .failure(.unknownKeyName("F0")))
        let longUnknownDesc = HotkeyConfigError.unknownKeyName("LINE1\nLINE2_" + String(repeating: "X", count: 40)).description
        expect("unknownKeyName error strips newlines and truncates oversized tokens",
               !longUnknownDesc.contains("\n") && longUnknownDesc.contains("…") && longUnknownDesc.count < 80, true)
        expect("hotkeys rejects hop/macro collision", parseHotkeyConfig(#"{"hop": "F16", "macros": ["F16", "F17", "F18"]}"#),
               .failure(.duplicateBindings(["F16"])))
        expect("hotkeys rejects duplicate macro keys case-insensitively",
               parseHotkeyConfig(#"{"hop": "F13", "macros": ["f17", "F17", "F18"]}"#),
               .failure(.duplicateBindings(["F17"])))

        // Virtual keycode table boundaries (kVK_F1..kVK_F20) & Carbon resolution
        expect("virtualKeyCode F1 boundary", virtualKeyCode(for: "F1"), UInt32(122))
        expect("virtualKeyCode F12 boundary", virtualKeyCode(for: "F12"), UInt32(111))
        expect("virtualKeyCode F13", virtualKeyCode(for: "F13"), UInt32(105))
        expect("virtualKeyCode F16", virtualKeyCode(for: "F16"), UInt32(106))
        expect("virtualKeyCode F17", virtualKeyCode(for: "F17"), UInt32(64))
        expect("virtualKeyCode F18", virtualKeyCode(for: "F18"), UInt32(79))
        expect("virtualKeyCode F19", virtualKeyCode(for: "F19"), UInt32(80))
        expect("virtualKeyCode F20 boundary", virtualKeyCode(for: "F20"), UInt32(90))
        expect("virtualKeyCode rejects F0", virtualKeyCode(for: "F0"), nil)
        expect("virtualKeyCode rejects F21", virtualKeyCode(for: "F21"), nil)

        let resolvedDefault = resolveCarbonHotkeys(.default)
        expect("resolveCarbonHotkeys returns 4 bindings for default", resolvedDefault?.count, 4)
        expect("resolveCarbonHotkeys maps default Hop to kVK_F13 (105)", resolvedDefault?[0].code, UInt32(105))
        expect("resolveCarbonHotkeys maps default Macro 1 to kVK_F16 (106)", resolvedDefault?[1].code, UInt32(106))
        expect("resolveCarbonHotkeys maps default Macro 2 to kVK_F17 (64)", resolvedDefault?[2].code, UInt32(64))
        expect("resolveCarbonHotkeys maps default Macro 3 to kVK_F18 (79)", resolvedDefault?[3].code, UInt32(79))
        expect("resolveCarbonHotkeys rejects duplicate config",
               resolveCarbonHotkeys(HotkeyConfig(hop: "F13", macros: ["F13", "F17", "F18"])) == nil, true)

        // Built-in mux.focus_next_attention action in actions.json
        let builtInActionJSON = "[\n  {\"action\": \"mux.focus_next_attention\"},\n  {\"type\": \"yes\"},\n  {\"type\": \"no\"}\n]\n"
        let parsedBuiltIn = entries(builtInActionJSON)
        expect("actions.json parses mux.focus_next_attention into .action",
               parsedBuiltIn,
               [Entry(kind: .action, text: "mux.focus_next_attention"), type("yes"), type("no")])
        expect("mux.focus_next_attention round-trips byte for byte via json(_:)",
               parsedBuiltIn.map(json), builtInActionJSON)
        expect("decide(.action(1)) returns .owoMuxNextAttention for mux.focus_next_attention",
               decide(.action(1), World(actions: builtInActionJSON)),
               .owoMuxNextAttention)
        let unknownActionJSON = #"[{"action": "mux.unknown_action"}]"#
        expect("unknown built-in action parses as .odd",
               entries(unknownActionJSON)?.first,
               odd(#"{"action":"mux.unknown_action"}"#))
        expect("unknown built-in action survives round-trip",
               entries(entries(unknownActionJSON).map(json))?.first,
               odd(#"{"action":"mux.unknown_action"}"#))
        expect("unknown built-in action does nothing on decide",
               decide(.action(1), World(actions: unknownActionJSON)),
               nothing)

        // dock-window CLI argument parser
        expect("parseDockWindowArgs accepts --pid and --session-id",
               parseDockWindowArgs(["--pid", "4242", "--session-id", "7"]),
               .success(DockWindowArgs(pid: 4242, sessionId: "7", muxSocket: nil)))
        expect("parseDockWindowArgs accepts equals syntax and optional --mux-socket",
               parseDockWindowArgs(["--pid=101", "--session-id=session-12", "--mux-socket=/opt/owo/control.sock"]),
               .success(DockWindowArgs(pid: 101, sessionId: "session-12", muxSocket: "/opt/owo/control.sock")))
        expect("parseDockWindowArgs rejects missing --pid",
               parseDockWindowArgs(["--session-id", "7"]),
               .failure(.missingPid))
        expect("parseDockWindowArgs rejects missing --session-id",
               parseDockWindowArgs(["--pid", "42"]),
               .failure(.missingSessionId))
        expect("parseDockWindowArgs rejects pid == 0",
               parseDockWindowArgs(["--pid", "0", "--session-id", "7"]),
               .failure(.invalidPid("0")))
        expect("parseDockWindowArgs rejects negative pid",
               parseDockWindowArgs(["--pid", "-5", "--session-id", "7"]),
               .failure(.invalidPid("-5")))
        expect("parseDockWindowArgs rejects non-numeric pid",
               parseDockWindowArgs(["--pid", "abc", "--session-id", "7"]),
               .failure(.invalidPid("abc")))
        expect("parseDockWindowArgs rejects whitespace in --session-id",
               parseDockWindowArgs(["--pid", "42", "--session-id", "bad id"]),
               .failure(.invalidSessionId("bad id")))
        expect("parseDockWindowArgs rejects control char in --session-id",
               parseDockWindowArgs(["--pid", "42", "--session-id", "s1\n2"]),
               .failure(.invalidSessionId("s1\n2")))
        expect("parseDockWindowArgs rejects path traversal in --mux-socket",
               parseDockWindowArgs(["--pid", "42", "--session-id", "7", "--mux-socket", "/opt/../etc/control.sock"]),
               .failure(.invalidMuxSocket("/opt/../etc/control.sock")))
        let overlongSocket = "/" + String(repeating: "a", count: 104)
        expect("parseDockWindowArgs rejects oversized sun_path --mux-socket",
               parseDockWindowArgs(["--pid", "42", "--session-id", "7", "--mux-socket", overlongSocket]),
               .failure(.invalidMuxSocket(overlongSocket)))
        expect("parseDockWindowArgs rejects unknown flag",
               parseDockWindowArgs(["--pid", "42", "--session-id", "7", "--bogus"]),
               .failure(.unknownArgument("--bogus")))

        // ctl/watch_stage JSON-RPC request encoding
        expect("encodeWatchStageRequest encodes numeric session id as integer",
               encodeWatchStageRequest(sessionId: "42"),
               #"{"id":1,"jsonrpc":"2.0","method":"ctl/watch_stage","params":{"session_id":42}}"#)
        expect("encodeWatchStageRequest encodes prefixed session id as string",
               encodeWatchStageRequest(sessionId: "session-42"),
               #"{"id":1,"jsonrpc":"2.0","method":"ctl/watch_stage","params":{"session_id":"session-42"}}"#)

        // StageEvent NDJSON parsing & AppKit -> AX coordinate conversion
        let muxWireLine = #"{"height":720,"mux_frontmost":true,"mux_visible":true,"native_fullscreen":false,"selected":true,"session_id":42,"width":960,"x":240,"y":28}"#
        expect("parseStageEvent parses canonical OwO Mux StageRectSnapshot",
               parseStageEvent(muxWireLine),
               .success(StageEvent(
                   rect: StageRect(x: 240, y: 28, width: 960, height: 720),
                   visible: true,
                   focused: true,
                   nativeFullscreen: false
               )))

        let muxUnselected = #"{"height":720,"mux_frontmost":true,"mux_visible":true,"native_fullscreen":false,"selected":false,"session_id":42,"width":960,"x":240,"y":28}"#
        expect("parseStageEvent maps unselected OwO Mux session to visible=false",
               parseStageEvent(muxUnselected),
               .success(StageEvent(
                   rect: StageRect(x: 240, y: 28, width: 960, height: 720),
                   visible: false,
                   focused: false,
                   nativeFullscreen: false
               )))

        let muxBackground = #"{"height":720,"mux_frontmost":false,"mux_visible":true,"native_fullscreen":false,"selected":true,"session_id":42,"width":960,"x":240,"y":28}"#
        expect("parseStageEvent maps non-frontmost OwO Mux to visible=true, focused=false",
               parseStageEvent(muxBackground),
               .success(StageEvent(
                   rect: StageRect(x: 240, y: 28, width: 960, height: 720),
                   visible: true,
                   focused: false,
                   nativeFullscreen: false
               )))

        let appKitLine = #"{"x":240,"y":152,"width":960,"height":720,"screen_height":900,"visible":true,"focused":true,"native_fullscreen":false}"#
        expect("parseStageEvent converts AppKit bottom-left rect via screen_height to AX top-left",
               parseStageEvent(appKitLine),
               .success(StageEvent(
                   rect: StageRect(x: 240, y: 28, width: 960, height: 720),
                   visible: true,
                   focused: true,
                   nativeFullscreen: false
               )))

        let scaledAppKitLine = #"{"x":480,"y":304,"width":1920,"height":1440,"screen_height":1800,"scale":2,"visible":true,"focused":false}"#
        expect("parseStageEvent applies scale and screen_height for AppKit -> AX conversion",
               parseStageEvent(scaledAppKitLine),
               .success(StageEvent(
                   rect: StageRect(x: 240, y: 28, width: 960, height: 720),
                   visible: true,
                   focused: false,
                   nativeFullscreen: false
               )))

        expect("appKitRectToAXTopLeft rejects NaN",
               appKitRectToAXTopLeft(x: .nan, y: 10, width: 100, height: 100, screenHeight: 900), nil)
        expect("appKitRectToAXTopLeft rejects infinity",
               appKitRectToAXTopLeft(x: 10, y: .infinity, width: 100, height: 100, screenHeight: 900), nil)
        expect("appKitRectToAXTopLeft rejects non-positive width",
               appKitRectToAXTopLeft(x: 10, y: 10, width: 0, height: 100, screenHeight: 900), nil)

        expect("parseStageEvent rejects malformed JSON", parseStageEvent("{not-json"), .failure(.invalidJSON))
        expect("parseStageEvent surfaces JSON-RPC error envelope",
               parseStageEvent(#"{"jsonrpc":"2.0","id":1,"error":{"code":-32004,"message":"unknown session 99"}}"#),
               .failure(.rpcError("unknown session 99")))
        expect("parseStageEvent rejects zero width",
               parseStageEvent(#"{"x":0,"y":0,"width":0,"height":400,"visible":true}"#),
               .failure(.invalidDimensions))
        expect("parseStageEvent rejects negative height",
               parseStageEvent(#"{"x":0,"y":0,"width":400,"height":-10,"visible":true}"#),
               .failure(.invalidDimensions))
        expect("parseStageEvent rejects boolean masquerading as number",
               parseStageEvent(#"{"x":true,"y":0,"width":400,"height":300}"#),
               .failure(.missingOrInvalidField("x")))
        expect("parseStageEvent rejects scale overflow to infinity",
               parseStageEvent(#"{"x":1e308,"y":0,"width":1e308,"height":100,"scale":1e-308}"#),
               .failure(.invalidDimensions))

        // StageDockerPlanner reducer, deduplicator, and native_fullscreen fallback
        var planner = StageDockerPlanner()
        let rectA = StageRect(x: 240, y: 28, width: 960, height: 720)
        let rectB = StageRect(x: 260, y: 28, width: 1000, height: 720)
        let frameA = StageEvent(rect: rectA, visible: true, focused: true, nativeFullscreen: false)
        let frameAUnfocused = StageEvent(rect: rectA, visible: true, focused: false, nativeFullscreen: false)
        let frameB = StageEvent(rect: rectB, visible: true, focused: true, nativeFullscreen: false)
        let frameHidden = StageEvent(rect: rectB, visible: false, focused: false, nativeFullscreen: false)
        let frameFullscreen = StageEvent(rect: rectA, visible: true, focused: true, nativeFullscreen: true)

        expect("planner emits .applyFrame(raise: true) on first visible+focused frame",
               planner.plan(next: frameA), .applyFrame(rectA, raise: true))
        expect("planner deduplicates identical consecutive frame to .noop",
               planner.plan(next: frameA), .noop)
        expect("planner does not rewrite frame or steal focus when focus drops",
               planner.plan(next: frameAUnfocused), .noop)
        expect("planner emits .raise when focus returns on unchanged rect",
               planner.plan(next: frameA), .raise)
        expect("planner emits .applyFrame on rect change",
               planner.plan(next: frameB), .applyFrame(rectB, raise: true))
        expect("planner emits .hide when visibility turns false",
               planner.plan(next: frameHidden), .hide)
        expect("planner deduplicates repeated hidden frames to .noop",
               planner.plan(next: StageEvent(rect: rectA, visible: false, focused: false, nativeFullscreen: false)), .noop)
        expect("planner restores frame when visibility returns",
               planner.plan(next: frameA), .applyFrame(rectA, raise: true))
        expect("planner emits one-shot .fallbackNativeFullscreen on native_fullscreen=true",
               planner.plan(next: frameFullscreen), .fallbackNativeFullscreen)
        expect("planner suppresses repeat fallback notices and AX writes while native_fullscreen stays true",
               planner.plan(next: StageEvent(rect: rectB, visible: true, focused: true, nativeFullscreen: true)), .noop)
        expect("planner resumes normal positioning when native_fullscreen returns to false",
               planner.plan(next: frameA), .applyFrame(rectA, raise: true))
        expect("planner also honors target window AXFullScreen fallback",
               planner.plan(next: frameA, targetWindowFullScreen: true), .fallbackNativeFullscreen)
        expect("planner resumes after target window exits AXFullScreen",
               planner.plan(next: frameA, targetWindowFullScreen: false), .applyFrame(rectA, raise: true))

        print(failed == 0 ? "all good" : "\(failed) FAILED")
        exit(failed == 0 ? 0 : 1)
    }
}
