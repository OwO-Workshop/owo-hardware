// OwO Helper menu bar OwO template icon and Configure Keys window.
import AppKit
import SwiftUI

let scriptsFolder = owoFolder + "/scripts"
let keyGray = Color(red: 148.0 / 255.0, green: 148.0 / 255.0, blue: 148.0 / 255.0) // #949494
let brassAccent = Color(red: 200.0 / 255.0, green: 168.0 / 255.0, blue: 107.0 / 255.0) // #C8A86B
let anodizedSurface = Color(red: 16.0 / 255.0, green: 17.0 / 255.0, blue: 19.0 / 255.0) // #101113
let sides = ["left", "middle", "right"]

final class MenuBar: NSObject, ObservableObject, NSWindowDelegate {
    static let shared = MenuBar()
    @Published var rows: [Entry] = []
    @Published private(set) var saved: [Entry]?
    @Published var note = ""
    @Published var trusted = AXIsProcessTrusted()
    @Published var counting: (row: Int, left: Int)?
    @Published var keypadProfile: KeypadProfile = parseKeypadProfile(UserDefaults.standard.string(forKey: KeypadProfile.defaultsKey))
    @Published var hotkeys: HotkeyConfig = .default
    @Published var hotkeyDraft: HotkeyConfig = .default
    @Published var hotkeyNote = ""
    private var fileState: ActionsFileRead = .missing
    private var item: NSStatusItem?
    private var window: NSWindow?

    var dirty: Bool { saved != nil && rows != saved }
    var canSave: Bool { saved != nil && (dirty || fileState == .missing) }
    var hotkeysDirty: Bool { hotkeyDraft != hotkeys }
    var macroNames: [String] { hotkeys.macros.count == 3 ? hotkeys.macros : HotkeyConfig.default.macros }

    func setKeypadProfile(_ profile: KeypadProfile) {
        keypadProfile = profile
        UserDefaults.standard.set(profile.rawValue, forKey: KeypadProfile.defaultsKey)
    }

    func syncHotkeys(_ config: HotkeyConfig, note: String = "") {
        let previous = hotkeys
        hotkeys = config
        hotkeyDraft = config
        hotkeyNote = note
        Setup.shared.clearSeenForHotkeysChange(from: previous, to: config)
    }

    func saveHotkeys() {
        switch saveAndReloadHotkeys(hotkeyDraft) {
        case .success:
            break
        case .failure(let error):
            hotkeyNote = error.localizedDescription
        }
    }

    func resetHotkeys() {
        // Checks before effects (PROG-064): if already on defaults, just clear unsaved draft without disk/Carbon churn.
        if hotkeys == .default {
            hotkeyDraft = .default
            hotkeyNote = ""
            return
        }
        switch saveAndReloadHotkeys(.default) {
        case .success:
            break
        case .failure(let error):
            hotkeyNote = error.localizedDescription
        }
    }

    func macroDraftBinding(_ index: Int) -> Binding<String> {
        Binding(
            get: { self.hotkeyDraft.macros.indices.contains(index) ? self.hotkeyDraft.macros[index] : HotkeyConfig.default.macros[index] },
            set: { newValue in
                if self.hotkeyDraft.macros.indices.contains(index) {
                    self.hotkeyDraft.macros[index] = newValue
                }
            }
        )
    }

    func menuBar() {
        item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        item?.button?.image = face()
        item?.button?.toolTip = "OwO Helper"
        let menu = NSMenu()
        menu.addItem(withTitle: "Configure keys…", action: #selector(show), keyEquivalent: "").target = self
        menu.addItem(withTitle: "Run setup…", action: #selector(setup), keyEquivalent: "").target = self
        menu.addItem(.separator())
        menu.addItem(withTitle: "Open scripts folder", action: #selector(openScripts), keyEquivalent: "").target = self
        menu.addItem(withTitle: "Open actions.json", action: #selector(openActions), keyEquivalent: "").target = self
        menu.addItem(.separator())
        menu.addItem(withTitle: "Quit OwO Helper", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        item?.menu = menu

        // Minimal main menu so Cmd+C / Cmd+V / Cmd+Z work in text fields inside an LSUIElement app.
        let app = NSMenu(), edit = NSMenu(title: "Edit")
        app.addItem(withTitle: "Close Window", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        app.addItem(withTitle: "Quit OwO Helper", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        for (title, action, key) in [("Undo", "undo:", "z"), ("Redo", "redo:", "Z"), ("Cut", "cut:", "x"),
                                     ("Copy", "copy:", "c"), ("Paste", "paste:", "v"), ("Select All", "selectAll:", "a")] {
            edit.addItem(withTitle: title, action: Selector((action)), keyEquivalent: key)
        }
        let bar = NSMenu()
        for sub in [app, edit] {
            let top = NSMenuItem(title: sub.title, action: nil, keyEquivalent: "")
            top.submenu = sub
            bar.addItem(top)
        }
        NSApp.mainMenu = bar
    }

    @objc func show() {
        if window?.isVisible != true { load() }
        if window == nil {
            window = NSWindow(contentViewController: NSHostingController(rootView: MenuBarWindow(bar: self)))
            window?.title = "OwO Helper"
            window?.styleMask = [.titled, .closable]
            window?.isReleasedWhenClosed = false
            window?.delegate = self
            window?.center()
        }
        trusted = AXIsProcessTrusted()
        NSApp.activate(ignoringOtherApps: true)
        window?.makeKeyAndOrderFront(nil)
    }

    func load() {
        let state = readBoundedFile()
        fileState = state
        switch state {
        case .missing:
            saved = entries(nil)
            rows = saved ?? []
            note = "no actions.json yet, Save creates one at ~/.config/owo/actions.json"
        case .loaded(let content):
            saved = entries(content)
            rows = saved ?? []
            note = saved == nil ? "actions.json isn't a JSON list" : ""
        case .unusable(let reason):
            saved = nil
            rows = []
            note = reason
        }
        if !hotkeysDirty {
            reloadHotkeysFromDiskIfChanged()
        }
    }

    func save() {
        guard saved != nil else { return }
        guard readBoundedFile() == fileState else {
            note = "actions.json changed since I read it; Revert loads the file on disk"
            return
        }
        let newText = json(rows)
        do {
            try writePrivateFile(newText, to: actionsFile)
            fileState = .loaded(newText)
            saved = rows
            note = "saved, hotkeys use it immediately"
            log("saved actions.json from the OwO Helper window")
        } catch {
            note = "couldn't save - \(error.localizedDescription)"
        }
    }

    func pick(_ kind: Entry.Kind, _ i: Int) {
        guard rows.indices.contains(i) else { return }
        if kind == .odd, let old = saved, old.indices.contains(i) { rows[i] = old[i] }
        else if kind == .action {
            let value = BuiltInAction(rawValue: rows[i].text)?.rawValue ?? BuiltInAction.focusNextAttention.rawValue
            rows[i] = Entry(kind: .action, text: value)
        }
        else if rows[i].kind == .odd || rows[i].kind == .action { rows[i] = Entry(kind: kind, text: "") }
        else { rows[i].kind = kind }
    }

    func test(_ i: Int) {
        let key = Key.action(i + 1)
        let effect = decide(key, actionWorld(json(rows)))
        guard case .type = effect else {
            act(effect, key)
            if case .nothing(let why) = effect { note = "did nothing - \(why)" } else { note = "started it" }
            return
        }
        guard AXIsProcessTrusted() else { note = "typing needs Accessibility first, see below"; return }
        counting = (i, 3)
        note = "click where it should type"
        Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] timer in
            guard let self else { timer.invalidate(); return }
            if let left = self.counting?.left, left > 1 { self.counting?.left = left - 1; return }
            timer.invalidate()
            self.counting = nil
            if NSApp.isActive {
                self.note = "you stayed in OwO Helper, so I typed nothing"
            } else {
                act(effect, key)
                self.note = "typed it"
            }
        }
    }

    func choose(_ i: Int) {
        guard let window, rows.indices.contains(i) else { return }
        do { try ensurePrivateDirectory(scriptsFolder) } catch { log("couldn't create scripts folder: \(error)") }
        let panel = NSOpenPanel()
        panel.directoryURL = URL(fileURLWithPath: scriptsFolder)
        panel.message = "Pick a bash or AppleScript file for the \(sides[i]) Macro key"
        panel.prompt = "Choose"
        panel.beginSheetModal(for: window) { [weak self] answer in
            guard let self, answer == .OK, let url = panel.url, self.rows.indices.contains(i) else { return }
            self.rows[i].text = shorten(url.path, actionWorld(nil))
        }
    }

    @objc func setup() {
        window?.close()
        Setup.shared.step = .welcome
        Setup.shared.show()
    }

    @objc func openScripts() {
        do { try ensurePrivateDirectory(scriptsFolder) } catch { log("couldn't create scripts folder: \(error)") }
        NSWorkspace.shared.open(URL(fileURLWithPath: scriptsFolder))
    }

    func openExamples() {
        let examples = owoFolder + "/examples"
        NSWorkspace.shared.open(URL(fileURLWithPath: FileManager.default.fileExists(atPath: examples) ? examples : owoFolder))
    }

    @objc func openActions() { Setup.shared.openActions() }

    func windowDidBecomeKey(_ n: Notification) {
        trusted = AXIsProcessTrusted()
        if !dirty, readBoundedFile() != fileState { load() }
        if !hotkeysDirty { reloadHotkeysFromDiskIfChanged() }
    }

    func windowWillReturnFieldEditor(_ sender: NSWindow, to client: Any?) -> Any? { editor }
    private lazy var editor: NSTextView = {
        let editor = NSTextView()
        editor.isFieldEditor = true
        editor.allowsUndo = true
        editor.isAutomaticQuoteSubstitutionEnabled = false
        editor.isAutomaticDashSubstitutionEnabled = false
        editor.isAutomaticTextReplacementEnabled = false
        editor.isAutomaticSpellingCorrectionEnabled = false
        return editor
    }()
}

// 18x18 pt monochrome OwO menu bar icon (isTemplate = true so macOS tints cleanly in Light and Dark mode).
func face() -> NSImage {
    let image = NSImage(size: NSSize(width: 18, height: 18), flipped: false) { _ in
        guard let ctx = NSGraphicsContext.current?.cgContext else { return false }
        ctx.translateBy(x: 9, y: 9)
        ctx.addEllipse(in: CGRect(x: -8, y: -8, width: 16, height: 16))
        ctx.fillPath()
        ctx.setBlendMode(.clear)
        ctx.setLineWidth(1.4)
        ctx.setLineCap(.round)
        ctx.setLineJoin(.round)
        // Open O eyes
        for side: CGFloat in [-1, 1] {
            ctx.addEllipse(in: CGRect(x: side * 3.5 - 1.5, y: 0.4, width: 3.0, height: 3.4))
        }
        // Clean w mouth
        ctx.move(to: CGPoint(x: -3.0, y: -2.3))
        ctx.addArc(center: CGPoint(x: -1.5, y: -2.3), radius: 1.5, startAngle: .pi, endAngle: 0, clockwise: false)
        ctx.addArc(center: CGPoint(x: 1.5, y: -2.3), radius: 1.5, startAngle: .pi, endAngle: 0, clockwise: false)
        ctx.strokePath()
        return true
    }
    image.isTemplate = true
    image.accessibilityDescription = "OwO Helper"
    return image
}

struct MenuBarWindow: View {
    @ObservedObject var bar: MenuBar

    private var macroNames: [String] { bar.macroNames }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            loop
            Divider()
            actionKeys
            Divider()
            hotkeyBindings
            Divider()
            HStack(alignment: .top, spacing: 24) {
                folders.frame(maxWidth: .infinity, alignment: .leading)
                accessibility.frame(maxWidth: .infinity, alignment: .leading)
            }
            Divider()
            HStack(spacing: 12) {
                Button("Run setup again") { bar.setup() }
                Text("walk through keypad, Accessibility, OwO Mux, and macros").foregroundStyle(.secondary)
            }
        }
        .padding(24)
        .frame(width: 720)
    }

    var loop: some View {
        HStack(alignment: .top, spacing: 24) {
            VStack(alignment: .leading, spacing: 8) {
                VStack(spacing: 8) {
                    if bar.keypadProfile == .wootingUwu {
                        HStack(spacing: 10) {
                            miniMacroCap("M1", macroNames[0])
                            miniMacroCap("M2", macroNames[1])
                            miniMacroCap("M3", macroNames[2])
                        }
                    }
                    HStack(spacing: 10) {
                        keycap("talk.", "Right Ctrl")
                        keycap("hop.", bar.hotkeys.hop)
                        keycap("confirm.", "Return")
                    }
                }
                .padding(12)
                .background(
                    RoundedRectangle(cornerRadius: 22, style: .continuous)
                        .fill(anodizedSurface)
                        .overlay(
                            RoundedRectangle(cornerRadius: 22, style: .continuous)
                                .strokeBorder(brassAccent.opacity(0.34), lineWidth: 1)
                        )
                )
                HStack(alignment: .top, spacing: 10) {
                    caption("Talk key", "hold to talk")
                    caption("Hop key", "OwO Mux / term")
                    caption("Confirm key", "approve")
                }
                .padding(.horizontal, 12)
            }
            VStack(alignment: .leading, spacing: 8) {
                Picker("Keypad profile", selection: Binding(
                    get: { bar.keypadProfile },
                    set: { bar.setKeypadProfile($0) }
                )) {
                    ForEach(KeypadProfile.allCases, id: \.self) { profile in
                        Text(profile.shortTitle).tag(profile)
                    }
                }
                .pickerStyle(.segmented)
                .labelsHidden()

                switch bar.keypadProfile {
                case .owoPad:
                    Text("OwO Pad (3-key): Hold Hop + Left/Right for \(macroNames[0])/\(macroNames[1]); Hold Confirm + Left for \(macroNames[2]).")
                        .fixedSize(horizontal: false, vertical: true)
                    Button("Open OwO Studio (#pad)") { Setup.shared.openOwOStudio() }
                case .wootingUwu:
                    Text("Wooting UwU (6-key): hardware keycodes live in wootility onboard slot 1.")
                        .fixedSize(horizontal: false, vertical: true)
                    Button("Open wootility") { Setup.shared.openWootility() }
                case .custom:
                    Text("Custom keypad: map Right Ctrl (Talk), \(bar.hotkeys.hop) (Hop), Return (Confirm), and \(macroNames.joined(separator: ", ")) (Macros 1-3).")
                        .fixedSize(horizontal: false, vertical: true)
                }

                Text("Hop targets OwO Mux first, then falls back to iTerm2 and Ghostty.")
                    .font(.callout)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .padding(.top, 2)
        }
    }

    func miniMacroCap(_ legend: String, _ sends: String) -> some View {
        HStack(spacing: 4) {
            Text(legend).font(.system(size: 11, weight: .semibold, design: .rounded))
            Text(sends).font(.system(size: 10, weight: .medium, design: .rounded)).opacity(0.65)
        }
        .foregroundColor(.black)
        .frame(width: 92, height: 24)
        .background(RoundedRectangle(cornerRadius: 8, style: .continuous).fill(keyGray.opacity(0.9)))
    }

    func keycap(_ legend: String, _ sends: String) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(legend).font(.system(size: 17, weight: .semibold, design: .rounded))
            Spacer(minLength: 0)
            Text(sends).font(.system(size: 10, weight: .medium, design: .rounded)).opacity(0.6)
        }
        .foregroundColor(.black)
        .padding(.horizontal, 10)
        .padding(.vertical, 8)
        .frame(width: 92, height: 68, alignment: .leading)
        .background(RoundedRectangle(cornerRadius: 14, style: .continuous).fill(keyGray))
    }

    func caption(_ name: String, _ does: String) -> some View {
        VStack(spacing: 1) {
            Text(name).font(.callout.weight(.medium))
            Text(does).font(.callout).foregroundStyle(.secondary)
        }
        .frame(width: 92)
    }

    var actionKeys: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                Text("Macro keys").font(.headline)
                Text("\(macroNames.joined(separator: ", ")) — left to right").foregroundStyle(.secondary)
            }
            if bar.saved == nil {
                Text(bar.note.isEmpty
                    ? "Your ~/.config/owo/actions.json isn't a JSON list, so OwO Helper won't overwrite it. Fix it by hand, then come back."
                    : "\(bar.note). OwO Helper won't overwrite it — fix it by hand, then come back.")
                Button("Open actions.json") { bar.openActions() }
            } else {
                ForEach(0..<3, id: \.self) { row($0) }
                HStack(spacing: 8) {
                    Text(bar.note).foregroundStyle(.secondary).lineLimit(1).truncationMode(.middle)
                    Spacer()
                    Button("Revert") { bar.load() }.disabled(!bar.dirty)
                    Button("Save") { bar.save() }.keyboardShortcut("s").buttonStyle(.borderedProminent).disabled(!bar.canSave)
                }
            }
        }
    }

    func row(_ i: Int) -> some View {
        let kind = bar.rows.indices.contains(i) ? bar.rows[i].kind : .type
        let testLabel: String
        if let counting = bar.counting, counting.row == i {
            testLabel = "\(counting.left)…"
        } else {
            testLabel = "Test"
        }
        return HStack(spacing: 10) {
            position(i)
            Picker("", selection: Binding(
                get: { bar.rows.indices.contains(i) ? bar.rows[i].kind : .type },
                set: { bar.pick($0, i) }
            )) {
                Text("Type").tag(Entry.Kind.type)
                Text("Run").tag(Entry.Kind.run)
                Text("Script").tag(Entry.Kind.script)
                Text("Action").tag(Entry.Kind.action)
                if let saved = bar.saved, saved.indices.contains(i), saved[i].kind == .odd {
                    Text("As is").tag(Entry.Kind.odd)
                }
            }
            .pickerStyle(.segmented)
            .labelsHidden()
            .fixedSize()
            if kind == .action {
                Picker("", selection: Binding(
                    get: {
                        let current = bar.rows.indices.contains(i) ? bar.rows[i].text : ""
                        return BuiltInAction(rawValue: current)?.rawValue ?? BuiltInAction.focusNextAttention.rawValue
                    },
                    set: { if bar.rows.indices.contains(i) { bar.rows[i].text = $0 } }
                )) {
                    ForEach(BuiltInAction.allCases, id: \.rawValue) { builtIn in
                        Text(builtIn.title).tag(builtIn.rawValue)
                    }
                }
                .labelsHidden()
                .frame(maxWidth: .infinity, alignment: .leading)
            } else {
                TextField(hint(kind), text: Binding(
                    get: { bar.rows.indices.contains(i) ? bar.rows[i].text : "" },
                    set: { if bar.rows.indices.contains(i) { bar.rows[i].text = $0 } }
                ))
                    .textFieldStyle(.roundedBorder)
                    .font(kind == .type ? .body : .callout.monospaced())
                    .truncationMode(.head)
                    .disabled(kind == .odd)
                    .help(kind == .odd ? "Unknown entry shape; preserved verbatim on save" : "")
            }
            if kind == .script { Button("Choose…") { bar.choose(i) } }
            Button(testLabel) { bar.test(i) }
                .frame(minWidth: 52)
                .disabled(bar.counting != nil || kind == .odd)
        }
    }

    func hint(_ kind: Entry.Kind) -> String {
        switch kind {
        case .type: return "text to type, never a Return"
        case .run: return "a shell command"
        case .script: return "a bash or AppleScript file"
        case .action: return "built-in OwO Helper action"
        case .odd: return ""
        }
    }

    var hotkeyBindings: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                Text("Global hotkeys").font(.headline)
                Text("optional \(hotkeysDisplayPath)").foregroundStyle(.secondary)
            }
            HStack(spacing: 12) {
                hotkeyPicker("Hop", selection: Binding(
                    get: { bar.hotkeyDraft.hop },
                    set: { bar.hotkeyDraft.hop = $0 }
                ))
                hotkeyPicker("Macro 1", selection: bar.macroDraftBinding(0))
                hotkeyPicker("Macro 2", selection: bar.macroDraftBinding(1))
                hotkeyPicker("Macro 3", selection: bar.macroDraftBinding(2))
            }
            HStack(spacing: 8) {
                Text(bar.hotkeyNote).font(.callout).foregroundStyle(.secondary).lineLimit(1).truncationMode(.middle)
                Spacer()
                Button("Reset") { bar.resetHotkeys() }
                    .disabled(bar.hotkeys == .default && bar.hotkeyDraft == .default)
                Button("Apply hotkeys") { bar.saveHotkeys() }
                    .disabled(!bar.hotkeysDirty)
            }
        }
    }

    func position(_ i: Int) -> some View {
        let keyName = macroNames.indices.contains(i) ? macroNames[i] : "F\(16 + i)"
        return HStack(spacing: 3) {
            ForEach(0..<3, id: \.self) { k in
                RoundedRectangle(cornerRadius: 2, style: .continuous)
                    .strokeBorder(keyGray, lineWidth: 1)
                    .background(RoundedRectangle(cornerRadius: 2, style: .continuous).fill(k == i ? keyGray : .clear))
                    .frame(width: 9, height: 7)
            }
        }
        .padding(5)
        .background(RoundedRectangle(cornerRadius: 5, style: .continuous).fill(anodizedSurface))
        .help("\(sides[i]) Macro key (\(keyName))")
    }

    var folders: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Folders (~/.config/owo)").font(.headline)
            HStack {
                Button("Scripts") { bar.openScripts() }
                Button("Examples") { bar.openExamples() }
                Button("actions.json") { bar.openActions() }
            }
            Text("Scripts is for your own macros; Choose… starts there.").font(.callout).foregroundStyle(.secondary)
        }
    }

    var accessibility: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Accessibility").font(.headline)
            Label(bar.trusted ? "On, Macro keys can type" : "Off, Macro keys can't type",
                  systemImage: bar.trusted ? "checkmark.circle.fill" : "exclamationmark.circle")
                .foregroundStyle(bar.trusted ? Color.green : Color.orange)
            Button("Open Accessibility settings") { Setup.shared.openAccessibility() }
        }
    }
}
