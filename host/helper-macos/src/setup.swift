// OwO Helper Setup wizard: guides first-run configuration with keypad profiles and live key checks.
import AppKit
import Carbon.HIToolbox
import SwiftUI

enum Step: Int, CaseIterable { case welcome, keypad, accessibility, talk, terminals, actions, done }

let owoStudioPadURL = "https://owo-workshop.github.io/owo-hardware/#pad"
let wootingShareCode = "a46ba44bd158495dd0ec9fb415c21197da11"
let appNames = ["com.googlecode.iterm2": "iTerm2", "com.mitchellh.ghostty": "Ghostty"]

func openSettings(_ pane: String) {
    guard let url = URL(string: "x-apple.systempreferences:" + pane) else { return }
    NSWorkspace.shared.open(url)
}

func openWebURLInChromiumPreferred(_ urlString: String) {
    guard let url = URL(string: urlString) else { return }
    if let chrome = NSWorkspace.shared.urlForApplication(withBundleIdentifier: "com.google.Chrome") {
        NSWorkspace.shared.open([url], withApplicationAt: chrome, configuration: NSWorkspace.OpenConfiguration())
    } else {
        NSWorkspace.shared.open(url)
    }
}

func dragMeFirst() -> Never {
    NSApplication.shared.activate(ignoringOtherApps: true)
    let alert = NSAlert()
    alert.messageText = "Drag OwO Helper into Applications first"
    alert.informativeText = "OwO Helper is still running from inside the disk image or a temporary location. Drag OwO Helper into Applications, then open it from Applications."
    alert.runModal()
    exit(0)
}

final class Setup: NSObject, ObservableObject, NSApplicationDelegate, NSWindowDelegate {
    static let shared = Setup()
    @Published var step = Step.welcome
    @Published var seen: Set<String> = []
    @Published var trusted = AXIsProcessTrusted()
    @Published var swoosh = true
    @Published var asked: [String: String] = [:]
    @Published var keypadProfile: KeypadProfile = parseKeypadProfile(UserDefaults.standard.string(forKey: KeypadProfile.defaultsKey))
    @Published var hotkeys: HotkeyConfig = .default
    @Published var hotkeyDraft: HotkeyConfig = .default
    @Published var hotkeyNote: String = ""
    var done: Bool { UserDefaults.standard.bool(forKey: "setupDone") }
    var isOpen: Bool { window?.isVisible == true }
    private var window: NSWindow?
    private var local: Any?, global: Any?, timer: Timer?

    func applicationDidFinishLaunching(_ note: Notification) {
        MenuBar.shared.menuBar()
        if !done { show() }
    }

    func applicationShouldHandleReopen(_ app: NSApplication, hasVisibleWindows: Bool) -> Bool {
        if done { MenuBar.shared.show() } else { show() }
        return false
    }

    func setKeypadProfile(_ profile: KeypadProfile) {
        keypadProfile = profile
        UserDefaults.standard.set(profile.rawValue, forKey: KeypadProfile.defaultsKey)
        if MenuBar.shared.keypadProfile != profile {
            MenuBar.shared.keypadProfile = profile
        }
    }

    func syncHotkeys(_ config: HotkeyConfig) {
        hotkeys = config
        hotkeyDraft = config
    }

    func saveHotkeyDraft() {
        switch saveAndReloadHotkeys(hotkeyDraft) {
        case .success(let saved):
            hotkeyNote = "Saved \(saved.hop) + \(saved.macros.joined(separator: ", ")) to \(hotkeysDisplayPath)"
        case .failure(let error):
            hotkeyNote = error.localizedDescription
        }
    }

    func resetHotkeyDraft() {
        hotkeyDraft = .default
        saveHotkeyDraft()
    }

    func show() {
        if window == nil {
            window = NSWindow(contentViewController: NSHostingController(rootView: SetupView(setup: self)))
            window?.title = "OwO Helper"
            window?.styleMask = [.titled, .closable]
            window?.isReleasedWhenClosed = false
            window?.delegate = self
            window?.center()
        }
        if step == .done { step = .welcome }
        if !isOpen { watch() }
        NSApp.activate(ignoringOtherApps: true)
        window?.makeKeyAndOrderFront(nil)
    }

    func close() { window?.close() }

    func windowWillClose(_ note: Notification) {
        if step == .done { UserDefaults.standard.set(true, forKey: "setupDone") }
        [local, global].compactMap { $0 }.forEach(NSEvent.removeMonitor)
        local = nil
        global = nil
        timer?.invalidate()
        timer = nil
    }

    func saw(_ check: String) { seen.insert(check) }

    private func watch() {
        local = NSEvent.addLocalMonitorForEvents(matching: [.keyDown, .flagsChanged]) { [weak self] event in
            guard let self else { return event }
            if event.type == .flagsChanged { self.talk(event); return event }
            guard [kVK_Return, kVK_ANSI_KeypadEnter].contains(Int(event.keyCode)) else { return event }
            self.saw("Confirm key")
            return nil
        }
        listen()
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in self?.poll() }
        poll()
    }

    private func listen() {
        if let global { NSEvent.removeMonitor(global) }
        global = NSEvent.addGlobalMonitorForEvents(matching: .flagsChanged) { [weak self] in self?.talk($0) }
    }

    private func talk(_ event: NSEvent) {
        if [kVK_RightControl, kVK_RightOption].contains(Int(event.keyCode)) { saw("Talk key") }
    }

    private func poll() {
        let now = AXIsProcessTrusted()
        if now != trusted { trusted = now; if now { listen() } }
        CFPreferencesAppSynchronize("com.apple.dock" as CFString)
        let on = CFPreferencesCopyAppValue("workspaces-auto-swoosh" as CFString, "com.apple.dock" as CFString) as? Bool ?? true
        if on != swoosh { swoosh = on }
    }

    func openAccessibility() {
        AXIsProcessTrustedWithOptions([kAXTrustedCheckOptionPrompt.takeUnretainedValue(): true] as CFDictionary)
        openSettings("com.apple.preference.security?Privacy_Accessibility")
    }

    func ask() {
        for app in terminals { asked[app] = "asking, click Allow when macOS prompts" }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { [weak self] in
            guard let self else { return }
            for app in terminals {
                if NSRunningApplication.runningApplications(withBundleIdentifier: app).isEmpty {
                    self.asked[app] = "not running; open it and ask again"
                } else if let spec = scripts[app], let listing = applescript(spec.list, timeout: 60) {
                    self.asked[app] = "allowed, \(listing.split(separator: "\n").filter { $0.hasPrefix("session") }.count) Sessions"
                } else {
                    self.asked[app] = "not allowed; enable under Automation (Ghostty needs 1.3+)"
                }
            }
        }
    }

    func openOwOStudio() { openWebURLInChromiumPreferred(owoStudioPadURL) }

    func openWootility() { openWebURLInChromiumPreferred("https://wootility.io") }

    func openActions() {
        let file = URL(fileURLWithPath: actionsFile)
        let editor = NSWorkspace.shared.urlForApplication(toOpen: file) ?? URL(fileURLWithPath: "/System/Applications/TextEdit.app")
        NSWorkspace.shared.open([file], withApplicationAt: editor, configuration: NSWorkspace.OpenConfiguration())
    }
}

struct SetupView: View {
    @ObservedObject var setup: Setup
    @State private var copied = false

    private var macro1Name: String { setup.hotkeys.macros.indices.contains(0) ? setup.hotkeys.macros[0] : "F16" }
    private var macro2Name: String { setup.hotkeys.macros.indices.contains(1) ? setup.hotkeys.macros[1] : "F17" }
    private var macro3Name: String { setup.hotkeys.macros.indices.contains(2) ? setup.hotkeys.macros[2] : "F18" }

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack(alignment: .top, spacing: 16) {
                Image(nsImage: NSApp.applicationIconImage).resizable().frame(width: 64, height: 64)
                VStack(alignment: .leading, spacing: 10) { page }.fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 0)
            HStack {
                Text("step \(setup.step.rawValue + 1) of \(Step.allCases.count)").foregroundStyle(.secondary)
                Spacer()
                if setup.step != .welcome, let prev = Step(rawValue: setup.step.rawValue - 1) {
                    Button("Back") { setup.step = prev }
                }
                if setup.step == .done {
                    Button("Done") { setup.close() }
                } else if let next = Step(rawValue: setup.step.rawValue + 1) {
                    Button("Next") { setup.step = next }
                }
            }
        }
        .padding(24)
        .frame(width: 580, height: 490)
    }

    @ViewBuilder var page: some View {
        switch setup.step {
        case .welcome:
            heading("talk. hop. confirm.")
            Text("Welcome to OwO Helper — the lightweight, zero-network Apple Silicon companion for OwO Pad, Wooting UwU, or any macro keypad. Hold Talk to dictate, tap Hop to jump across OwO Mux (or iTerm2/Ghostty), and tap Confirm to approve.")
            Text("The three Macro keys (\(macro1Name)-\(macro3Name)) run any local script or command for any coding agent. Plug in your keypad and click Next.")
        case .keypad:
            heading("Your keypad")
            Picker("Keypad profile", selection: Binding(
                get: { setup.keypadProfile },
                set: { setup.setKeypadProfile($0) }
            )) {
                ForEach(KeypadProfile.allCases, id: \.self) { profile in
                    Text(profile.title).tag(profile)
                }
            }
            .pickerStyle(.segmented)
            .labelsHidden()

            switch setup.keypadProfile {
            case .owoPad:
                Text("OwO Pad (3-key) ships with Talk (Right Ctrl), Hop (\(setup.hotkeys.hop)), and Confirm (Return) on Layer 0. Need to restore or flash the layout? Use OwO Studio's 1-click Talk / Hop / Confirm preset:")
                HStack {
                    Button("Open OwO Studio (#pad)") { setup.openOwOStudio() }
                    Text("Chromium WebHID — zero install").font(.callout).foregroundStyle(.secondary)
                }
                Text("Hold-layer macros: Hold Hop + Left = \(macro1Name), Hold Hop + Right = \(macro2Name), Hold Confirm + Left = \(macro3Name).")
                    .font(.callout)
                    .foregroundStyle(.secondary)
                check("Talk key (Right Ctrl)", setup.seen.contains("Talk key"))
                check("Hop key (\(setup.hotkeys.hop))", setup.seen.contains("Hop key"))
                check("Confirm key (Return) with this window in front", setup.seen.contains("Confirm key"))
            case .wootingUwu:
                Text("Import the 6-key profile in wootility:")
                HStack {
                    Text(wootingShareCode).font(.body.monospaced()).textSelection(.enabled)
                    Button(copied ? "Copied" : "Copy") {
                        NSPasteboard.general.clearContents()
                        NSPasteboard.general.setString(wootingShareCode, forType: .string)
                        copied = true
                    }
                    Button("Open wootility") { setup.openWootility() }
                }
                Text("On Wooting UwU, drag the imported profile onto onboard slot 1.").bold()
                check("Press the Confirm key (Return) with this window in front", setup.seen.contains("Confirm key"))
            case .custom:
                Text("Map any keypad or keyboard to these 6 keycodes: Right Ctrl (Talk), \(setup.hotkeys.hop) (Hop), Return (Confirm), and \(macro1Name) / \(macro2Name) / \(macro3Name) (Macros 1-3).")
                HStack(spacing: 8) {
                    hotkeyPicker("Hop", selection: Binding(
                        get: { setup.hotkeyDraft.hop },
                        set: { setup.hotkeyDraft.hop = $0 }
                    ))
                    hotkeyPicker("M1", selection: macroDraftBinding(0))
                    hotkeyPicker("M2", selection: macroDraftBinding(1))
                    hotkeyPicker("M3", selection: macroDraftBinding(2))
                }
                HStack(spacing: 8) {
                    Button("Save hotkeys") { setup.saveHotkeyDraft() }
                        .disabled(setup.hotkeyDraft == setup.hotkeys)
                    Button("Reset defaults") { setup.resetHotkeyDraft() }
                        .disabled(setup.hotkeys == .default && setup.hotkeyDraft == .default)
                    if !setup.hotkeyNote.isEmpty {
                        Text(setup.hotkeyNote).font(.callout).foregroundStyle(.secondary).lineLimit(1).truncationMode(.middle)
                    }
                }
                check("Talk key (Right Ctrl)", setup.seen.contains("Talk key"))
                check("Hop key (\(setup.hotkeys.hop))", setup.seen.contains("Hop key"))
                check("Confirm key (Return) with this window in front", setup.seen.contains("Confirm key"))
            }
        case .accessibility:
            heading("Accessibility")
            Text("Typing macros need macOS Accessibility permission. Click the button below and enable OwO Helper.")
            Text("Ad-hoc local rebuilds reset Accessibility; if the toggle is already on while this says off, remove OwO Helper with - and add it again.")
            Button("Open Accessibility settings") { setup.openAccessibility() }
            check(setup.trusted ? "Accessibility is on" : "Accessibility is off", setup.trusted)
        case .talk:
            heading("The Talk key")
            Text("Bind Right Ctrl (or Right Option) as push-to-talk in OwO Speak, Wispr Flow, or macOS Dictation.")
            Text("If shortcuts stop responding inside iTerm2, disable iTerm2 > Secure Keyboard Entry.")
                .foregroundStyle(.secondary)
            check("Talk key (Right Ctrl), press it", setup.seen.contains("Talk key"))
        case .terminals:
            heading("OwO Mux & terminals")
            Text("Hop (\(setup.hotkeys.hop)) targets OwO Mux first over its local control socket (focusing needs-attention sessions first, then cycling next). When OwO Mux isn't running, Hop falls back to iTerm2 and Ghostty.")
            HStack {
                Button("Ask iTerm2 and Ghostty") { setup.ask() }
                Button("Automation settings") { openSettings("com.apple.preference.security?Privacy_Automation") }
            }
            ForEach(terminals, id: \.self) { app in
                if let how = setup.asked[app] {
                    Text("\(appNames[app] ?? app): \(how)").foregroundStyle(.secondary)
                }
            }
            check(setup.swoosh ? "Spaces: macOS follows you there" : "Spaces: off, enable \"switch to a Space with open windows\"", setup.swoosh)
            Button("Open Desktop & Dock") { openSettings("com.apple.Desktop-Settings.extension") }
            check("Hop key (\(setup.hotkeys.hop)), press it", setup.seen.contains("Hop key"))
            Text("While Setup is open, Hop and Macro keys only tick checkboxes here.").foregroundStyle(.secondary)
        case .actions:
            heading("The Macro keys")
            Text("\(macro1Name), \(macro2Name), \(macro3Name) default to launching a new agent session (OwO Mux first), typing yes, and typing no. Press each one:")
            if setup.keypadProfile == .owoPad {
                check("Macro 1 (\(macro1Name) — Hold Hop + Left)", setup.seen.contains("Macro key 1"))
                check("Macro 2 (\(macro2Name) — Hold Hop + Right)", setup.seen.contains("Macro key 2"))
                check("Macro 3 (\(macro3Name) — Hold Confirm + Left)", setup.seen.contains("Macro key 3"))
            } else {
                check("Macro 1 (\(macro1Name))", setup.seen.contains("Macro key 1"))
                check("Macro 2 (\(macro2Name))", setup.seen.contains("Macro key 2"))
                check("Macro 3 (\(macro3Name))", setup.seen.contains("Macro key 3"))
            }
            Text("Customize them anytime from the menu bar icon or `~/.config/owo/actions.json`. Example scripts live in `~/.config/owo/examples/`.")
            Button("Open actions.json") { setup.openActions() }
        case .done:
            heading("All set!")
            Text("Close this window and the keys are yours: talk, hop, confirm. OwO Helper starts at login and stays out of your Dock.")
            Text("Find the monochrome OwO face in your menu bar to edit macros, switch keypad profiles, or remap hotkeys.")
        }
    }

    private func macroDraftBinding(_ index: Int) -> Binding<String> {
        Binding(
            get: { setup.hotkeyDraft.macros.indices.contains(index) ? setup.hotkeyDraft.macros[index] : HotkeyConfig.default.macros[index] },
            set: { newValue in
                if setup.hotkeyDraft.macros.indices.contains(index) {
                    setup.hotkeyDraft.macros[index] = newValue
                }
            }
        )
    }

    private func hotkeyPicker(_ label: String, selection: Binding<String>) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Picker(label, selection: selection) {
                ForEach(selectableHotkeyNames, id: \.self) { name in
                    Text(name).tag(name)
                }
            }
            .labelsHidden()
            .frame(width: 82)
        }
    }

    func heading(_ text: String) -> some View { Text(text).font(.title2.bold()) }

    func check(_ label: String, _ ok: Bool) -> some View {
        Label(label, systemImage: ok ? "checkmark.circle.fill" : "circle").foregroundStyle(ok ? Color.green : Color.secondary)
    }
}
